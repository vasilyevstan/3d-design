# Margaret revision 2: review log

Coordinates are model mm. The bow points +X, port is +Y, and the design waterline (DWL) is z = 0. The model is 200.0 mm long overall: the stern platform lip is at x = −100 and the tip of the bow roller is at x = +100.

## Step 0: critiques of draft 1

Three reviewers critiqued draft 1, each on a different model:

| Reviewer | Model |
|---|---|
| Naval / look | Claude Opus 5.5 |
| Printability | GPT-6.2 Sol |
| Design | Grok 4.7 |

All three agreed on these root causes:

- **Faceted hull.** The hull was built from 7 waterline rings joined by flat strips, with 3 height rows in the topsides, so it creases at every row. Smooth shading hid this in renders, but the STL keeps the facets.
- **Wrong proportions.** The sheer was flat at a freeboard of 10 mm, about half of scale. The sections were dish-shaped, flaring 29–34°. The stem was a knife edge.
- **Stern.** The transom raked the conventional way, with a glued-on slab and raised teak tiles on it. This was the "weird platform".
- **Deck joint.** The deck landing ring stuck out 0.2–0.37 mm through the topsides, and the deck sat 1.45 mm inside the hull edge, like a bathtub lid.
- **Coachroof.** It was a 12-sided polygon with a flat roof. Each side had four separate window slabs standing proud, and the coamings were boxes.
- **Keel.** The fin was flat-sided with a blunt trailing edge and a shoulder plate. The shoe was a bathtub shape with a 66° overhang.
- **Rig.** The mast socket was 3.7 mm deep. The forestay went to the pulpit, the shrouds to cleats 29 mm aft of the mast, and a single backstay to the starboard cleat.
- **Pipeline.** `model.py` silently reused MCP seed objects, so fixes could miss the STL.

## Step 0 synthesis: decisions for revision 2, open to challenge

### D1. Hull surface

- **Method.** Parametric Bézier sections (`hullform.py`), with every parameter a C2 spline along x. Use 170 stations, packed closer at the ends, and 72 points per half-section spaced by arc length.
- **Colour line.** An exact vertex row at the colour line.
- **Inner skin.** A true section-normal offset.
- **No smoothing modifiers.** No Subdivision Surface on the hull.
- **Checks.** Measure the largest angle between adjacent faces and run a zebra-stripe render.

### D2. Lines (`hull_params_v3.json`)

These follow Opus and Grok, slightly fuller.

- **Freeboard and sheer.** Freeboard is 18.5 at the bow, 14.5 amidships and 14.0–14.3 at the stern, against Opus 17/13.8/13.6 and Grok 18/14.5/13.6. The sheer rises 4.5 mm to the bow.
- **Beam.** Maximum beam is 63.4 mm at x ≈ −15, and the transom is about 48 mm wide at the deck.
- **Flare and bilge.** Topsides flare 11–13.5°. The bilge is firm amidships, and the aft sections are wide and flat.
- **Stem.** Straight, raked 19°. The forefoot blends into the keel line through a tangent arc of R 9 mm, avoiding a knuckle. The stem face is 1.8 mm wide.
- **Hydrostatics.**
  - Canoe-body volume 52.1 cm³ (draft 1: 52.2).
  - Waterline length 183.7 mm.
  - Waterline beam 55.2 mm.
  - Canoe-body draft 12.3 mm.
- **Transom.** Reverse transom. The lower edge (knuckle) is at x −97.5, z +1.2. The deck edge is at x −92.5, z 14.3. That is about 21° of reverse rake.

### D3. Print orientation and part split (my proposal; the critics didn't raise it)

- **Hull upside down.** Draft 1 printed the hull upright, so the whole shallow blue bottom (deadrise 5–15°) needed supports and would have printed rough. Revision 2 prints the hull **upside down on its sheer rim**:
  - The outer bottom and topsides then have no support contact at all.
  - The supports needed under the bottom are inside the hull. They stand on the plate inside the open deck opening and are removed through it.
- **Toe rail moves to the deck.** Because the hull rim is the build-plate face, the toe rail can't be the hull wall carried up, as Opus proposed.
  - The deck part overlaps the full rim.
  - A half-round rubbing strake on the deck edge, 0.35 mm proud, covers the seam on the sheer line.
  - A deck skirt drops 2.0 mm inside the hull, giving alignment, glue area and a seal. The deck prints upright with hidden supports underneath.
- **Rim deviation.** The sheer is not flat, so the hull is tilted to fit the plate best. The rim then deviates by up to about 1–1.5 mm, which needs short supports under parts of the rim. The rim is a hidden glue face.
- **Outward-facing up surfaces.** Every up-facing outer surface of the hull would face down when inverted. The only ones are the stern steps, so they move to a small separate **step insert**:
  - The insert prints upright with no supports and has teak inlays on the tread tops.
  - It glues into a sealed rectangular **walk-through well** in the hull, 20 mm wide.
  - The well floor is above the DWL, so the hull stays watertight on its own.
- **Inside features.** Overhangs inside the hull get auto-supports, and they're hidden. The mast tube and rudder tube rise to the rim plane, so they start on the plate.

### D4. Stern

- **Layout.** A centre walk-through 20 mm wide (|y| ≤ 10). Platform at z 2.6 from x −100 to −92.5; it projects 2.5 mm aft of the knuckle and its lip sets the length overall. Steps at z 6.3 and 10.0. Deck level forward of x −85.5.
- **Teak.** Flush tan tops, 2 layers thick.
- **Transom.** No name on the transom; the name goes on the bow, as the owner asked.
- **Wheels.** Twin wheels at x −80, y ±11, lined up with the walk-through.

### D5. Keel and bulb (Opus geometry, GPT print rules)

- **Fin.**
  - NACA 0013 trapezoid.
  - Root at z −12.3: chord 27, leading edge x +9, trailing edge x −18.
  - Tip at z −41.5: chord 19.5, leading edge x +2.5, trailing edge x −17.
  - Trailing edge 0.5 mm thick.
  - A tenon 18 × 3.2 × 5 into an 18.4 × 3.6 hull socket, set in a small flat root boss blended into the hull. The fin is glued into the hull permanently.
- **Bulb.**
  - NACA-thickness radius law, thickest at 30–35% of length.
  - 58 long, 15 wide, 12.5 high. Top at −41.5, widest line (the split) at −45, bottom at −54, so the draft is 54.
  - Elliptical cross-sections: flat-topped, with a full belly.
  - Nose at about x +15, tail at about −43. The position is fine-tuned by the hydrostatics script.
- **Cap and fin.** The cap is the bulb above the split, solid and part of the fin. It prints mating face down with the fin vertical, so the foil sections print crisp.
- **Cup.**
  - The cup is the bulb below the split, the **detachable weight part**.
  - Wall 1.1 mm, with solid nose and tail blocks.
  - It prints rim down, with no outer overhang.
  - The cavity is open to the plate, so any internal support comes out.
- **Joint.**
  - Full-rim glue face, plus two 1.75 mm filament dowels in Ø1.95 × 3.5 holes in the solid end blocks.
  - Tape or a rubber band holds the cup during float trials.
  - After trials, fix the lead with epoxy and epoxy the rim. Lead position inside the cup also trims the boat fore and aft.
- **Fillets.** 2 mm at the fin–bulb join; 1.5 mm at the root boss.
- **Estimated mass budget.**

  | Item | Mass (g) |
  |---|---|
  | Hull | ~24.5 |
  | Deck | ~15 |
  | Fin and cap | ~4 |
  | Cup | ~3 |
  | Mast and boom | ~2.7 |
  | Rudder | ~0.8 |
  | Step insert | ~1 |
  | Sail, thread and glue | ~1.5 |
  | **Total** | **~53** |

  Displacement is about 59, leaving **about 6–9 g of lead**: about 40–55 balls of 3 mm. The cavity holds 15 g or more, so there is margin. GM is about 15 mm, dominated by form stability. Recompute from the sliced masses.

### D6. Coachroof and deck

- **Coachroof.**
  - A smooth spline wedge from x −38 to the front of the roof at +46. Half-width 18.5 from x −30 to −5, narrowing to 10 at +40.
  - Roof at z ≈ 19.8 aft, 18.8 forward.
  - Windscreen raked about 57°, roof camber 0.8, sides leaning in 12°.
  - Edges softened by the dense loft, not by subdivision.
- **Windows.** One flush ink band per side, 0.5 mm deep, from x −31 to +30. It is 2.2 tall aft and tapers to 1.3, with two white mullions. Three flush ink windscreen windows.
- **Hatches.** Flush smoke-ink hatch tops with raised frames 0.3 mm high: one on the foredeck and two on the coachroof.
- **Deck.** Camber 1.1 mm. The cockpit well has seats and a sole with teak tops.
- **Coamings.** They run aft from the coachroof sides and step down to 2.5 above the deck by x −70. Two primary winches sit on the coamings and two on the coachroof.
- **Cleats.** Bow, spring and stern cleats with overhanging horns.
- **Toe rail.** A 0.8 × 0.7 rib along the deck edge.
- **Wheels.** 11 mm diameter with thin rims, set in floor slots so their lower arcs are hidden and need no support.
- **Left out.** Pulpit, pushpit, stanchions and lifelines are below printable size at 1:66 (the tube would be 0.4 mm), so they are omitted. That is stated in the README.
- **Hull ports.** Two slim flush ink ports per side (8 × 1.8 mm) at x 5–35, sharing colour-change layers with the bow name.

### D7. Bow name "Margaret"

- **Placement.** Both sides, as a flush ink inlay 0.45 mm deep, behind which the hull wall is locally thickened inward to 1.5 mm. Port and starboard are built separately so neither reads backwards.
- **Font.** Georgia Bold Italic, cap height about 3.8 mm. Upright strokes must be ≥ 0.6 mm; this is checked.
- **Position.** It starts about 18 mm aft of the stem, with the baseline parallel to the sheer, about 7 mm below it.

### D8. Rig: functional thread stays (answers the owner's question)

- **Mast.**
  - The mast stands by itself in a **blind, sealed tube** in the hull, rising from the floor to the rim, plus a collar through the coachroof. That gives about 30 mm of grip.
  - The tube is a rounded rectangle, so the mast can't rotate.
  - The mast prints lying on its leading face, so the spreaders lie flat.
- **Stays.**
  - Thread does real work: it keeps the mast straight and carries sail load to the hull.
  - Use 0.15–0.25 mm braided polyethylene fishing line.
  - Forestay to a stem fitting on the bow roller at x ≈ +97.
  - Two shrouds over the spreaders (z ≈ 95, reaching y ±16, swept aft 12°) to chainplate eyes at x +4, y ±26.5.
  - Split backstay to eyes at x −90, y ±18.
  - The masthead crane is 4.4 mm wide with two Ø1.4 holes. Deck eyes have Ø1.4 holes with ≥ 1.0 mm of material around them.
  - Tension: just taut.
- **Sail.** Paper main with 8 mm of roach and panel lines, tied at head, tack and clew.
- **Rudder.** NACA 0012, root chord 15, tip 10.5, elliptical tip, 8° sweep, 1.75 mm filament stock in a blind, sealed Ø1.95 hull tube.

### D9. Colours and colour changes

- **Four slots.** White, antifouling blue, ink (navy-black) and teak.
- **Waterline.** Blue up to z +0.6, then an ink boot stripe from z 0.6 to 1.4.
- **No cove stripe.** The rubbing strake defines the sheer.
- **Change count.** Colour changes are inherent on a single mixed plate. Keep the extra ink and teak bands thin.

### D10. Pipeline

- `model.py` rebuilds everything from parameters; no reused seed objects.
- Automated checks: manifold, minimum wall, largest angle between faces, volume and centre of buoyancy, length overall 200.0, colour line flat.

## Step 0 challenge/defend: print (GPT-6.2-sol challenger)

| # | Challenge | Verdict | Resulting change |
|---|---|---|---|
| 1 | Tilted sprung rim is not a reliable first layer (midships 1.8 mm off bed) | **Accept** | Planar hull/deck split at **z = 13.0** (horizontal, DWL parallel to bed). Hull prints inverted on a flat rim with a 6 mm brim. The lid carries the sprung sheer band (1.0–5.5 mm). |
| 2 | Straight skirt jams on the flared hull | **Accept** (by removal) | No skirt. Flat-to-flat joint with a 1.8 mm glue land (both parts thicken inward at the seam) and 1.75 mm filament dowels in Ø2.15 holes in rim lugs, mast tube and keel box for registration. Seam gets 0.3 mm chamfers on both edges: a deliberate fine shadow line. |
| 3 | One-plate not demonstrated for 8 parts | **Accept** | Delivery gate: reslice all parts on one plate, report model-only mass, swaps, first layer. |
| 4 | Budget supports 6.5 g not 9 g | **Accept** | Target sealed empty mass ≤ 52 g; report ballast from the slice. |
| 5 | Tilt widens the colour band | **Accept** | No tilt; colours as registered volumes. |
| 6 | GM alone doesn't prove sailing | **Accept** | Sail template gets a ≤ 30 cm² light-air outline; README: start ≤ 1.5 m/s, check 20° recovery; stern well drains aft, hull stays sealed. |
| 7 | Supports may trap around tubes / well floor | **Accept** | Cockpit + stern well floors are hull overhangs supported from the bed; their visible faces are covered by a separate **cockpit/stern insert** (teak sole, steps, platform, pedestals) printed upright and glued in, which hides the scars. All tubes/lugs grow from the bed (no hanging ends). Inspect removal lanes in slice. |
| 8 | Cup cavity roof sags rim-down | **Accept** | Cavity roof ≥ 45°, final bridge ≤ 4 mm; verify ball count by packing. |
| 9 | Dowel holes close at first layer | **Accept** | Ø2.15 bores, 0.4 mm chamfers, 5–6 mm pins; tape/wrap retention for float trials. |
| 10 | Collar preload; forestay at roller peels | **Accept** | Two keyed bearing lands 20 mm apart in the hull tube; deck/coachroof hole floats 0.5 mm/side. Forestay eye 4 mm aft of roller tip on a backed stem fitting; 0.20–0.25 mm braided line; proof-pull 0.5 N. |
| 11 | Fin root is a layer-adhesion test | **Accept** | ≥ 1.2 mm closed wall round the blind socket, solid tenon, README proof-load. |
| 12 | Terraces on low-deadrise bottom | **Accept** | 0.12 mm layers for the plate. |

Defended: inverted hull orientation itself (challenger agrees it is right once the rim is planar).

## Step 0 challenge/defend: look (Grok challenger)

| # | Challenge | Verdict | Resulting change |
|---|---|---|---|
| 1 | Stem too plumb/blunt for a 2001 Lombard hull; suggests ~16° rake | **Partly accept** | Rake 20° (see the Sonnet conflict below); stem deck point (97.6, 20.2). |
| 2 | Transom should be reverse-raked with an open walk-through | **Accept** | Transom 15° reverse rake, central walk-through with rounded cutters, step down to an integral platform. |
| 3 | Sheer too flat | **Accept** | More sheer spring: about 14.5 aft rising to 20.2 at the stem. |
| 4 | Rig proportions | **Accept** | Mast x 26, masthead z 250, two V spreader pairs (z 118 ±14, z 172 ±8), chainplates x 8 y ±30, split backstay to x −85 y ±21, forestay eye on the stem fitting, 0.20–0.25 mm braided line. |
| 5 | Deck detail | **Accept (next step)** | Twin Ø13.5 wheels x −66 y ±13.5 (printed separately, pin in the pedestal); pulpit/pushpit printed separately, stanchions about 0.9 mm, thread lifelines. |
| 6 | Bulb shape | **Accept (bulb step)** | Bulb about 50–52 × 12.5–13 × 10, bottom about z −34, fin chord about 26. |

## Seam pivot (designer, after the Step 0 print review)

The z = 13 split put a horizontal seam line across the visible topsides. Moved the seam to **z = 2.5**, the top of the boot stripe, where the colour change already draws a line. The lower tray (blue, white, ink bands) prints inverted on its flat rim; the upper body prints upright on its flat z 2.5 bottom. The 1.8 mm glue land and Ø2.15 lug pins are kept. The trade-off: the seam is now wet at heel, so the README requires an epoxy seal and a leak test.

## Step 1 challenge/defend: hull lines (Sonnet 5.5 challenger on v3)

No blockers. Proposed refinements and verdicts:

| # | Challenge | Verdict | Resulting change (v4) |
|---|---|---|---|
| 1 | Forefoot reads as a hook; curvature jumps | **Accept** | G2 clothoid-pair forefoot, R_min 11, solved tangent to the keel line: R ∞→194→51→…→11.8→…→85→straight. |
| 2 | Aft buttock has an inflection | **Accept** | Keel (−95, 1.38), (−89, 0.62); buttock R −405→−128, monotone. |
| 3 | Keel ridge too sharp amidships | **Accept** | Centreline round 1.5 mm amidships. |
| 4 | Waterline shoulders slightly hollow | **Accept** | Half-beam (55, 24.5), (75, 15.3), (90, 5.4): convex waterline. |
| 5 | Stem rake 24° from LWL/overhang data (conflicts with Grok's 16°) | **Compromise** | 20°: overhang and LWL stay within 1 mm of the reference, and the profile still reads modern. |
| 6 | Hydro: Cp 0.60, LCB −4.3, GM about 17–20; all-up CG must sit within ±2 mm of the LCB | **Accept** | v4: canoe 52.0 cm³, LCB +0.47. Fin x gets re-solved in the bulb step. |

Fairness gates (v4 outer): topsides max dihedral 3.82° (≤ 6), bottom 3.44° (≤ 8), centreline round 10.75° (tessellation of the 0.5–0.7 mm radius, not a crease). The slope-aware stem rounding fixed a 31.5° crease at x 95.5.

## Step 2: v4 assembly build

`build_v4.py` produces 7 manifold colour bodies: lower tray 10.27 cm³ and upper body 20.30 cm³, plus 0.25 cm³ of window panes, for 30.8 cm³ of PLA. Fixes made during the build:

- **Collection-operand booleans** produced non-manifold cavities, so all booleans are now sequential.
- **The cavity self-intersected at x 90**: the 1.8 mm glue-land inset is wider than the stem there. The cavity now ends at x 89, leaving the bow tip solid.
- **Colour bodies** are cut from shared tool solids, not from each other.
- **Lug holes** are placed adaptively, keeping at least 0.9 mm of outer skin.

Zebra renders are continuous over the topsides and bow.

## Step 2b — GPT-6.2-sol challenge of v4 (stern/cockpit) — defend/settle

| # | Challenge | Verdict | Outcome |
|---|---|---|---|
| 1 | Platform reads as slab/diving board | ACCEPT | Integral scoop: tread x −96.2..−88.5 z 4.8, half-width 12.5→10, R3, 1.4 lip, cheeks, underside blended to seam; no hinge |
| 2/3 | Cockpit = maze of rectangles | ACCEPT | yz-profile cutters: benches z 14.8, footwell 20 wide z 10.3, leaning backs, rolled shoulders, helm pocket, wheels (−67.5,±14,20) |
| 4 | Vertical coachroof aft block | ACCEPT | Raked aft face −38.5→−34, crown 23.0, half-width 18.5, lean 10°, R2.2 shoulder |
| 5a | Lift forefoot | DEFEND | G2 clothoid, R min 11.8 intended — conceded |
| 5b | Lower bow sheer 0.9 | DEFEND | 1.33 m / 0.96 m freeboard matches reference spring — conceded |
| 6 | Windows/ports/name proportions | ACCEPT | 3 panes, ports 7×1.8, name cap 3.2 x 54–74 |
| 7 | Toe rail 0.3 proud | SETTLED | 0.8 wide × 0.48 proud (4 layers), tapered ends |
| 8 | Teak overload | SETTLED | Teak only: 12 mm sole runner x −83..−40, bench tops, scoop tread; 0.8 inset; helm pocket white |
| — | Mass | ACCEPT | wall 0.85, deck 0.8, glue land 1.8; target ≤27 cm³ |
| — | LOA | ACCEPT | x-scale 194.4/192.6; bounds check 200.0 overall |
| — | Stem | ACCEPT | stem round 0.9, half-beam 1.0 |
| — | Rudder tube / mast blind bore / deck supports | DEFEND | already sealed/blind; supports through open bottom — conceded |
| — | 0.85 wall = 2 Arachne paths? | OPEN→delivery | Verify in slice at stem and inlays; verify support removal |

## Step 2c — independent v5 hull/cockpit challenge — defend/settle

| # | Challenge | Verdict | Outcome |
|---|---|---|---|
| 1 | Agreed low rolled scoop cheeks were missing | ACCEPT | Added mirrored cheek returns; clipped them 0.15 mm inside the reverse-transom plane so they don't alter its rake or leave a coplanar cap. |
| 2 | Rectangular coamings looked blocky and did not step aft | ACCEPT | Replaced them with swept profiles, 18.5 mm through the cockpit centre and smoothly stepped to 16.0 mm at both ends. |
| 3 | Cavity/color boundary at the narrow bow created a bad triangulated edge | ACCEPT | Cavity now terminates at x=80 (the forward 17.6 mm is solid); this avoids the narrow-stem offset/cap intersection. Blue/white split remains flat at z=0.8 mm. |
| 4 | In-memory manifold counts did not prove exported STL topology | ACCEPT | Triangulate before export, check all seven meshes, then reimport each actual STL: every file has zero non-manifold edges. |
| 5 | 0.85 mm wall needs proof of continuous slicer paths; z=2.5 mm seam is wet when heeled | ACCEPT / delivery gate | Verify stem/inlay wall paths and removal access in Bambu Studio. Epoxy-seal the assembled seam and leak-test before any float trial. |
| — | Hull size and mass | OPEN | Reference hull length is 194.4 mm, canoe displacement 52.95 cm³. Exported part volume is 31.49 cm³, above the 27 cm³ target; recalculate sliced mass and ballast allowance after keel/rig are designed. Bow fitting and scoop lip still need to set 200.0 mm overall. |

Defended: retain the smooth v4-derived hull lines and the z=2.5 mm split. The split is printable after sealing, but is not claimed watertight until physically tested.

## Step 3 — v5 detachable bulb challenge/defend

The NACA fin and bulb now export with the hull as two additional manifold bodies. The fin reaches z −44 mm, overlapping the bulb's upper cap by 2.5 mm; its tenon enters the hull to z −7.3 mm. The bulb is about 53 × 13 × 12.5 mm, with a detachable lower cup split at z −45 mm. The measured cup cavity is 1.291 cm³ after length scaling, estimated to hold 58 3 mm lead spheres (about 9.28 g) at an assumed 64% packing fraction.

| Challenge | Verdict | Outcome |
|---|---|---|
| Fin-to-bulb overlap was only 0.5 mm and concentrated stress at the junction | ACCEPT | Extend the NACA fin tip from z −42 to −44 mm, giving 2.5 mm of overlap into the bulb cap; re-exported fin/cap is manifold. This is a geometric overlap, not a separately modeled fillet. |
| Ballast allowance may be short if the finished boat needs more than 9 g | OPEN | Keep the current cup provisionally. The assembled external displacement is 59.015 cm³ at z=0 and 66.835 cm³ at z=1 mm, including the immersed keel; compare with the complete sliced mass and loaded waterline before freezing the capacity. |
| Pellet capacity assumes idealized uniform lead spheres and 64% packing | ACCEPT / physical gate | Treat 58 balls as a planning estimate only; verify with the actual 3 mm weights and leave room for adhesive. |
| The cup must remain removable for tuning and then be positively attached | ACCEPT / physical gate | Two chamfered pin bores register the seam; use temporary tape for tank trials and epoxy on the final assembly. The pin fit and bond are not physically tested yet. |
| Overall length was below the 200 mm target | ACCEPT | Scale the complete x-axis uniformly about its measured center; exported overall bounds are now 200.0 mm, while hull length is 197.21 mm (about 1.4% longer than the 194.4 mm reference-scaled target). |
| The current shell may leave little ballast reserve after rig and sail are added | OPEN | Exported print-solid volume is 36.212 cm³ (about 44.9 g at 1.24 g/cm³, before mast, boom, rudder, thread, paper and adhesive). Revisit from the actual slicer mass and do not claim stable sailing from this calculation. |

Defended: retain the streamlined bulb and the z −45 mm detachable seam for this iteration. Its 9.28 g estimate is in the earlier 6–9 g target range, and the assembled displacement curve shows room to load to the ink boot stripe; neither pellet packing nor loaded freeboard is proven until sliced and physically tested.

## Step 4 — rig and deck-detail challenge/defend

The current STL set has 14 manifold printable bodies: nine hull/keel colors, mast, boom, rudder and two helm wheels. Five deck stay eyes are fused to the hull; the mast has a head eye and two spreaders. The live Blender assembly also has a preview-only paper mainsail and five thread stays. The sail is 28.5 cm² with a 37 mm foot and 142 mm luff; thread and paper are post-print materials.

| Challenge | Verdict | Outcome |
|---|---|---|
| An upright mast would exceed or nearly fill the 256 mm bed | ACCEPT / plate gate | Keep the 240 mm mast as a separate flat-print part; confirm clearance, brim and prime-tower fit in the actual one-plate slice. |
| Rig lines could be cosmetic and leave the mast unsupported | DEFEND | Five preview stays run from the masthead/spreaders to the forestay, shroud and backstay eyes; specify real 0.20–0.25 mm thread after printing. Do not print the lines as STL. |
| The mainsail area might overpower the small ballast budget | ACCEPT | Reduced the paper-sail outline from about 34 to 28.5 cm². The final template must match the boom and include three tie/punch marks; begin physical trials in controlled light wind. |
| Rudder clearance and free adjustment are unproven | OPEN / fit gate | The printed 1.6 mm stock is paired with an approximately 1.85 mm blind tube and an accessible cockpit tiller. Verify stock fit and steering friction in the slice and dry assembly. |
| Helm wheels, winches, cleats and hatches were missing | ACCEPT | Added twin wheel bodies, six low cleats, four winch drums, two hatch inlays and integrated deck stay eyes. All additions are included in manifold STL validation. |
| Finished mass may leave little reserve at the color line | OPEN / hydro gate | All 14 current printable solids total 37.451 cm³ (about 46.4 g at 1.24 g/cm³, before paper, thread and adhesive). Combined hull-plus-keel displacement is 59.015 cm³ at z=0 and 66.835 cm³ at z=1 mm. Use the actual slicer mass and tank trim to set ballast; do not assume the nominal 9.28 g fill is the required load. |

Defended: use physical thread for the stays rather than fragile printed rigging, and retain the reduced sail. The 200 mm hull, small gear and keel can plausibly share the P2S plate, but the plate layout, mast orientation and material mass are not accepted until a real slice is inspected.

## Step 5 — v6 consultation on user feedback (wheels, mast/sail, teak, hatches)

User (screenshot of live v5): wheels face the wrong way; mast weird, not really carrying a paper sail;
shape good but lacks detail (teak flooring); hatch weird. Consulted independently:
**GPT-6.2 (engineering/printability)** and **Grok-4.7 (likeness)**, both given the six v5 review renders.

| # | Topic | GPT-6.2 | Grok-4.7 | Settlement (challenge → defend/accept) |
|---|---|---|---|---|
| 1 | Mast | 4.0×3.2 hollow box, thread lashings, no spreaders | 2.6×1.8 oval, truck z253, crane, swept spreaders z134/194 | **Compromise**: D-section 3.8×2.8 → 2.5×2.0 (stiff enough for paper + stays, near-scale look). Truck stays z231: a 256 mm spar does not fit the 256 mm bed with the plate. Flat aft face is the print face, so spreaders are unswept and there is no aft crane; masthead cap has a fore-aft thread hole. D-shaped heel keys the socket. |
| 2 | Boom | z44, 37 mm, gooseneck pin | z45, x24→−46, 1.6×1.1 | **Accept** height (both). Boom x24→−46, 1.8×2.2 (thread holes need ≥0.5 mm walls); lashed loop gooseneck on a mast saddle at z43 → swings freely. |
| 3 | Paper sail | 20–28 cm² triangles, lashings | ~70 cm² scale triangle, lashings, trial template | **Both agree lashings** through punched luff holes around the spar. Three templates (full/trial/breeze); render shows full; stability check chooses the recommended start sail. No jib (forestay only; optional rolled paper strip as furled genoa). |
| 4 | Wheels | X axis, 14.5 mm, binnacles in well | X axis, 14 mm, tilted, consoles on helm seats | **Accept X axis, 14 mm, navy, 3 spokes, printed flat with axle stub.** **Defend** binnacles in the wheel well tied to the bench ends: seat consoles put the rim 1 mm above the seat. No tilt keeps the axle bore horizontal-printable. |
| 5 | Teak | grooves only, no navy | navy caulk, sole/benches/helm/platform, white margin | **Accept Grok**: navy flush caulk 0.5 mm. Defend vs GPT purge concern: ink is already printed on those layers (names, ports, rail stripe, windows). v5 bench teak was buried under the deck → benches now real flat seats. Side decks stay white (both). |
| 6 | Hatches | framed 0.48 raised, lens −0.16, slider + garage + washboard | framed 0.7 raised, lens −0.4, delete x−15 sticker, companionway hood | **Framed hatches** raised 0.64 / lens −0.32 (between both). Keep foredeck, forward-roof and saloon hatch (defend: SO43 has saloon hatches; they are framed now). Companionway: smoked slider between rails, garage, navy washboards on the bulkhead. |
| 7 | Rudder trim | slotted stock under cover | delete rod; round tip | **Accept both**: tiller rod removed; Ø2 slotted stock in a navy deck-plate counterbore (friction trim); rudder tip rounded. |
| 8 | Extras | table, coachroof traveller, bow roller, winches; skip rails | non-skid border, genoa tracks, pulpit, 3 ports, cockpit traveller, no table | **Accept** bow roller, visible winches + clutches, genoa tracks, 3 oval ports, name at x≈72. **Defend** coachroof traveller and teak-top table (mid-boom sheet does not cross the cockpit). **Reject** printed pulpit/pushpit (0.9 mm rails snap in handling). |
| 9 | Bulb | refine mesh | "upswept tail looks like a clog" | **Bug found**: v5 NACA bulb was reversed (blunt end aft). Flip, droop ends to the section centre, finer mesh, larger shot cavity. |
| 10 | Fittings | forward fittings outside sheer | — | **Bug found**: v5 bow cleats at y±20 were outside the 15.3 mm half-beam; coaming winches were buried; stay-eye holes were blocked by their pads. All fixed (threadable teardrop padeyes). |

## Step 6 — v6 challenge/defend: engineering (GPT-6.2) and likeness (Opus), then verification

Both reviewers saw the eight v6 review renders, the generator and the exported meshes.

### GPT-6.2 engineering challenge

| # | Finding | Decision |
|---|---|---|
| 1 | Rudder blade crown intersects the hull bottom; Ø2 stock has no friction | **Accept.** Crown follows the hull underside with a 0.7 mm gap (checked 0.678 mm); bore Ø2.1 for friction trim. |
| 2 | Boom jaw binds at ~10° swing | **Accept.** Jaw replaced by a rounded tongue and gooseneck loop on a mast saddle; boom checked clear through ±45° (min gap 0.355 mm). Mainsheet hole gets a flat-sided boss. |
| 3 | Full 63 cm² main has little gust margin; ballast must come from sliced mass | **Accept.** Three paper mains (start 25 / medium 32 / full 63 cm²), start sail recommended; stability now uses the sliced on-board PLA mass. |
| 4 | Mast is a stayed spar, tip holes thin | **Accept.** Ø1.0 holes in larger spreader tips; tension stays only until taut; luff ties kept off the spreader roots. |
| 5 | Bulb posts index but do not retain; cup bottom is a small first layer | **Accept.** Tape for trials, epoxy the full land afterwards; cup printed opening-up, cap split-face down. |
| 6 | One-plate support/purge plan unverified | **Accept.** Real slice done (below). |
| 7 | Sub-line-width colour slivers (caulk ends, deck-plate ring, rail ink, bow flecks) | **Accept.** 0.65 mm white deck-plate ring, rail ink stripe reprofiled, tiny ink/teak islands removed (automated island check passes). |
| 8 | Wheel rim 0.144 mm from binnacle; round bore | **Accept.** Wheels moved aft (gap 0.401 mm), teardrop bores. |

### Opus likeness challenge

| # | Finding | Decision |
|---|---|---|
| 1 | Spreader tips sit inboard of the straight shroud line, so they brace nothing | **Accept.** Padeyes moved inboard to y ±18.5; spreaders now deflect the shrouds outward 3.15 / 2.65 mm; lower shrouds added. |
| 2 | 3-spoke wheels read as a car badge; blocky pedestals | **Accept.** Navy rim + white 6-spoke hub (two colours, printed flat); slim binnacles with navy instrument pods. |
| 3 | No headsail | **Accept (cosmetic).** Optional rolled paper furled genoa on the forestay; no working jib (would add lee helm). |
| 4 | Bare decks | **Accept.** 0.2 mm recessed non-skid panels with smooth margins, teak coachroof handrails, 8 mm teak-top table. |
| 5 | Rectangular rudder | **Accept.** Tapered spade 12 → 7.5 mm chord, 7° swept leading edge, R3 tip. |
| 6 | Blue rudder stock dot in the teak sole | **Accept.** Navy stock cap with a cross slot. |
| 7 | Renders lighter than the print colours | **Accept.** Render materials now equal the four print colours. |
| 8 | Pulpit/pushpit/lifelines | **Defend.** Not printed (0.7–0.9 mm rails snap in handling); documented as an optional wire/thread add-on. |

### Verification and physical-feasibility findings

- Independent verifier (Claude rubber-duck) re-checked all fixes on the v6c renders and exported meshes: **no material issues**.
- Slicing the real one-plate P2S job and the "on-board" mono plate (no support/purge) replaced estimated PLA with sliced mass.
- The first stability run showed the boat **stern-down**: the bulb moved forward (X_BULB −4.0 → −0.6); level-trim lead position now within 0.5 mm of the fill centroid.
- **Discrete packing finding:** a greedy lowest-first sphere deposition of 3 mm balls in the actual cup mesh showed the old cup held only **69–70 balls (≈11.2 g)** below the glue plane — the 62 % continuum estimate (18 g) was wrong for a narrow, tapered cup — while 13.1 g was needed. **Bulb enlarged** (L/half-width/half-height 58/7.5/7.2 → 64/8.6/8.0 mm, centre 1 mm lower). New result: needs **14.6 g = 92 balls**, holds **113 balls (18.1 g)**, ≈23 % spare.
- Final clearance checks: rudder gap 0.678 mm, cup∩cap 0 mm³, keel and mast clear of the hull, boom ≥0.355 mm through ±45°, wheel rim 0.401 mm, shroud deflection 3.15 / 2.65 mm, no tiny colour islands, all parts manifold.
- Final slice (P2S 0.4, 4 AMS colours): 12 h 26 min, 196.95 g incl. purge/support (white 84.9, blue 43.1, navy 53.0, teak 16.0 g), 297 colour changes, nothing outside the bed. On-board printed mass 46.06 g.
- **Bulb-enlargement challenge** (same verifier, scoped re-review): **no material issues** — bulb still proportionate to fin and hull; 113 vs 92 balls (21 spare ≈ 3.4 g); the 0.5 mm ballast-centroid offset moves the whole-boat CG only ~0.12 mm; 0.9 mm walls/floor intact, zero cup–cap interference; slice confirmed. Packing remains a simulation until a physical fill test.

## Step 7 — v7 consultation on user feedback (keel gap, float, paper sail, open stern, proportions, teak)

User questions: why is there a gap between keel and bulb; is the weight distribution right and will she float; how does a
paper sail go on and still float; open the swim platform properly or close it ("the step into the sea is weird"); check
proportions; is the deck-plan shape right; teak on the side decks and foredeck.

v7 changes: the fin runs down to the split plane with a fading root/tip contour; the bulb tail is rounded; the stern is open
with a full-width integral teak bathing platform, one tread step and a folding ladder in relief; the planform is fuller
forward with a blunter coachroof nose and a bow roller; sprung teak with king and margin planks on the side decks and
foredeck; one-piece 240 mm mast; an independent numpy hydrostatics check on the exported STLs (`hydro_check.py`). That
check found the v6 stability script had an inverted heel bisection and understated stability — corrected.

### Challenge verdicts

| User point | GPT-6.2-sol | Opus 5.5 |
|---|---|---|
| Keel–bulb gap | YES | YES |
| Float / weight distribution | PARTLY — label predictions vs tests; trim 0.7° bow-down with a level pour | PARTLY — move the bulb aft; tilted pours spill and coated balls don't roll |
| Paper sail | PARTLY — needs a rigging view | NO — needs a sheet; full sail only ≤ 1.5 m/s |
| Platform | PARTLY — ladder hinge pads | PARTLY — lost the reverse transom rake; ladder should lie fore-aft |
| Proportions | PARTLY — show the table | — |
| Deck plan | YES | YES |
| Teak | YES — tidy seam tails | YES — nib the bow planks |

### Decisions

| Proposal | Decision |
|---|---|
| Move the bulb aft so a level pour trims | **Accept.** X_BULB −0.6 → −13.0 (12.4 mm aft). |
| Tilted-pour instruction | **Reject.** Replaced by the bulb move; pour level. |
| Mainsheet + rigging diagram; start sail first, full only < 1.5 m/s | **Accept.** Annotated rigging sheet and PDF text. |
| Label calculation vs physical test; verify the slice | **Accept.** Afloat sheet marked "calculated"; real slice + per-object G-code mass. |
| Reverse transom rake | **Accept.** ~8° (1.6 mm over 11.5 mm), padeyes kept on deck. |
| Folding ladder fore-aft with hinge pads | **Accept.** |
| Nibbed bow planks / seam tails | **Accept.** Seams stop 1.2 mm short and close square; runs < 4 mm dropped. |
| Reframe views (masthead cut) | **Accept.** |
| Flat bulb bottom, rudder gap | **Skip** (both reviewers). |
| Widen the transom walk-through; real-boat collage | **Skip.** Collage showed a different model; walk-through already clears. |

### v7b implementation findings

- `upper ∩ (teak − seams)` returned **empty** from the exact boolean solver (teak volume 0 cm³). Fixed by
  `(upper ∩ teak) − seams` with a kept seam tool, non-coplanar nib seams and a teak-volume assert (now 2.20 cm³).
- Two 0.003 mm ink slivers at the coachroof nose → export-time crumb remover (components < 0.05 × 0.1 mm); checks clean.
- Re-slice (P2S 0.16 mm): 12 h 58 min, 235 layers, 320 colour changes; on-board PLA from per-object G-code **45.83 g**.
- Hydro (sliced masses, level pour): all-up 63.97 g with **100 × 3 mm balls (16.0 g)**; trim **0.10° bow-down**
  (was 0.70°); GM 19.0 mm; AVS 141°; deck edge immerses at 31°, cockpit sill at 130°; reserve buoyancy 165 g.
- Stability: CE ahead of CLR 4.0 mm (full) / 12.2 mm (start); heel at 1.5 m/s 6.8° (full) / 2.1° (start).

## Step 7b — defend round on v7b (GPT-6.2-sol and Opus 5.5), fixes shipped as v7c

| Reviewer | Verdict | Fix applied in v7c |
|---|---|---|
| GPT-6.2-sol | Accept keel joint, trim, platform, proportions, deck plan | — |
| GPT-6.2-sol | FIX: teak nib returns spur past the curved coachroof margin seam | `td_lim(x)` follows the true curved margin-seam centreline; nibs end 0.05 mm inside it (spurs gone in the foredeck close-up). |
| GPT-6.2-sol | FIX: rigging sheet must label FULL and explain start/medium; "cockpit eye" is wrong | "FULL SAIL SHOWN" heading, HEAD callout for full vs start/medium, "coachroof eye". |
| GPT-6.2-sol | FIX (blocking): afloat claims overstated | "Sealed hull self-rights to 141° (AVS); a flooded cockpit past 130° is not modelled"; 165 g is labelled full-submersion reserve; caption says the hull sits 0.03 mm deeper; tub leak check added to the physical test. |
| Opus 5.5 | Accept all; paper sail and platform now YES | — |
| Opus 5.5 | FIX: "cockpit eye" → coachroof/traveller eye; header v7 → v7b | Applied. |
| Opus 5.5 | FIX: stability used stale part masses | `stability_v7.py` reads per-object G-code masses via `SLICE_MASS`. |

v7c verification: checks unchanged (no tiny islands, all gaps OK), slice identical (on-board PLA 45.83 g), hydro unchanged
(trim 0.10°, GM 19 mm, AVS 141°), heel slightly lower with corrected masses (full sail 6.7° at 1.5 m/s).

## Step 7d — anchor, transom name and display stand (user requests), challenge round

User asked for an anchor on the bow, the name repeated on the port transom face, and a minimalist table stand.
v7d added a navy delta anchor stowed on the bow roller (printed in the white upper hull, no glue, no new supports:
G-code support moves identical to v7c), "Margaret" inlaid 0.4 mm into the port transom face, and a one-colour stand
(base plank + two cradles whose notches are cut from the real hull sections, 0.3 mm clearance, bulb 3 mm clear of the base).

| Reviewer | Finding | Decision |
|---|---|---|
| GPT-6.2-sol | BLOCKER: the transom name slices into scattered navy | Accepted → Steps 7e/7f |
| GPT-6.2-sol | Chamfer the cradle notch rims 0.4 mm | Accepted (v7e stand) |
| Opus 5.5 | Same transom blocker; strokes 0.32–0.44 mm; gate: no zero-navy layer, ≥1.5 mm navy per layer; fallback 0.8 mm depth | Accepted; gate adopted and tightened |
| Opus 5.5 | Anchor prints well (navy continuous bed z 12.2–19.9) and reads as an anchor | Accepted |
| Opus 5.5 | Stand tips at 30.9° but the boat rolls out of the cradle first; don't widen the base, tell the owner to rig off the stand | Accepted (sheet + README note) |

## Step 7e — first name fix failed the per-layer gate

v7e enlarged the name (cap 3.3 → 3.9) and deepened it to 0.6 mm. Checks and LOA unchanged, but the per-layer navy scan
of the real slice still FAILED: zero-navy layers at bed z 6.28 and 8.36, median 1.09 mm of navy per layer (bow control:
12.87 mm, no zeros). The per-glyph gate missed M 20/34, r 8/11 and g 13/20 strokes, with runs up to 8 layers.

Measured strokes: transom 0.5–0.6 mm wide × 0.62 mm deep; bow 0.6 × 0.45. A ray-cast ruled out ink/white overlap.

## Step 7f — coupon diagnosis, fix, challenge/defend, G-code gates

**Coupon experiment** (same P2S profile, 1.06 mm white wall with the inlaid name, sliced in < 2 s each):

| Variant | Zero-navy layers | Median navy/layer | Result |
|---|---:|---:|---|
| A: 0.6 mm (v7e) | 3 | 1.0 mm | Illegible, reproduces the bug |
| E: A, face rotated 90° | — | same as A | Orientation is not the cause |
| B: 0.8 mm deep | 0 | 6.9 mm | Legible |
| C: through-wall | 0 | 9.5 mm | Legible |
| D/F: Blender text offset bolding | — | — | Corrupts glyphs, rejected |
| G: 0.8 mm + 1.66 mm wall | 0 | 6.9 mm | Same as B |

**Diagnosis:** strokes about as deep as they are wide give Arachne a near-square cross-section per layer and its
medial-axis beads collapse. Depth ≥ 0.8 mm fixes it; wall thickness behind does not matter.

**Fix (v7f):** inlay 0.8 mm, plus a white backing pad unioned inside the transom (0.6 mm beyond the inner face,
chamfered underside so it prints without support). Through-wall was rejected: it would put a navy/white seam through a
wall that the port transom corner dips ~5 mm under at 30° heel. As built: ink depth 0.828 mm, white behind the ink
0.848 mm everywhere, ≥ 5.73 mm void behind; `Upper_white` stays one shell; all other checks identical to v7e.

| Reviewer | Challenge | Defence / decision |
|---|---|---|
| GPT-6.2-sol | Ship after fixes; the pad chamfer may eat the backing under the lowest letters | Refuted: the ramp runs name_min−1.5 → name_min−0.5; measured white behind the ink is 0.848 mm everywhere |
| Opus 5.5 | Ship after fixes; the pad might be coplanar with the wall | Already handled: the pad starts 0.12 mm inside the wall; union is manifold, one shell |
| Both | Add G-code gates: per-glyph stroke continuity (no glyph missing strokes > 2 consecutive layers) and continuous white behind the ink (gaps < 0.1 mm) | Accepted: `coupon/transom_gates.py`, `coupon/namecheck.py` |
| Opus 5.5 | Small counters (a, e, g) may fill in | Accepted as cosmetic; the preview reads cleanly |

**Gate results on the real v7f plate slice:**
- `transom_gates.py`: **PASS**. All 8 glyphs (M a r g a r e t), 0 missed strokes, max run 0; white-behind gap 0.00 mm in
  all 17 layers. (v7e on the same gate: FAIL.) The white gate measures across the letters' own extent, not the whole
  pad, which first produced false 0.39 mm "gaps" beyond the last letter.
- `namecheck.py`: transom 17/17 layers with navy, no zero layers, median 6.49 mm; bow 19/19, median 12.87 mm.
  The face-on G-code preview reads "Margaret".

**Stand (v7f):** 0.4 mm rim chamfer, 0 non-manifold edges, 35.69 cm³, min hull clearance 0.28 mm, 55 min 5 s / 30.87 g.

**v7f pipeline:** slice 13 h 3 m 7 s model time (235 layers, 207.8 g total), on-board PLA 45.91 g (+0.05 g pad),
all-up 64.0 g with 100 balls, trim 0.10° bow-down, GM 19.1 mm, AVS 141°, heel unchanged.

## Step 8 — one-wall stand, rig/sail purpose, optional printed display sail

User: "can the stand be even more simple? with one wall?" and "print the rigging and the sail? alternatively … water
worthy and can sail under wind". Proposal: replace the two-cradle stand with a base plank and ONE wall; keep thread
stays and paper sails for sailing; add an optional printed display mainsail. Two independent challengers.

| Reviewer | Challenge | Defence / decision |
|---|---|---|
| GPT-6.2-sol | One wall cannot hold a boat; where does the weight go? | Redesigned: she stands on her keel. The bulb's printed flat sits in a 0.8 mm locating pocket (0.4 mm offset); the wall (x 23.4, 4 mm) only stops roll and nose-down |
| GPT-6.2-sol | Standing on the bulb loads the glue joint in tension | Refuted from `build_v7.py`: posts stop 0.3 mm short of the hole bottoms, 0.2 mm radial clearance, so the cup rim and split face bear the load in compression. Tape/glue the cup before standing her |
| GPT-6.2-sol | Rocking on a narrow keel flat | Accepted: G margins 18.4 mm aft / 11.3 mm fore of the flat; nose-down blocked by the wall |
| Opus 5.5 | A nose-up rock tips over the plank's aft edge | Accepted: plank extended under the whole bulb tail (+2 mm); the tail lands after 12.3°; nose-up tip now computed about the tail tip: 47.8° full lead / 40.3° no lead |
| Opus 5.5 | Hull might land on the notch floor instead of the keel carrying it | Accepted: notch floor relieved 1 mm over \|y\| ≤ 8 with a compact smooth-max blend (a plain one widened the notch 0.15 mm); floor now 1.3 mm below the keel |
| Opus 5.5 | Drop the pocket for simplicity? | Kept: its forward rim catches the bulb nose slope and is the only aft stop |
| Opus 5.5 | Paper template: labels inside the cut line; plain sail looks toy-like | Accepted: labels moved below the foot; grey cloth detail (seams, battens, tabling, patches); matte tape |
| Opus 5.5 | Printed sail: 0.6 mm sheet is thick, corners curl | Accepted as display-only: 0.52 mm + 0.16/0.32 mm relief, Ø10 × 0.2 mm mouse ears at head/tack/clew on the bed copy only, peel when cool |
| Both | Printed stays or genoa | Rejected: ≥ 1 mm = 66 mm wire at scale, can't be tensioned, fragile |
| Both | Explain the rig plainly | Accepted: README leads with "printed spars; thread = wire, holds the mast; paper sails 0.5 g so she sails; printed sail 4.5 g = display only" |

**Display sail as built:** 0 non-manifold edges (6 found first: patches/battens now clipped to an inset outline, hole
polygons rotated half a step), 66.9 cm², 4.5 g (slice 4.51 g, 9 m 8 s), ears 0.04 g. Afloat it would raise G ≈ 6.9 mm
and cut GM 19.1 → ≈ 12 mm: display only.

**Stand as built:** 83.2 × 56 × 55.7 mm, 24.85 cm³, 0 non-manifold edges, min notch clearance 0.288 mm, notch floor
1.3 mm below the keel, pocket gap ≥ 0.72 mm, slice 43 m 37 s / 20.13 g (two-cradle stand: 55 m / 30.9 g).
Tipping (full lead / no lead / display sail): nose-up 47.8 / 40.3 / 43.6°, assembly sideways 33.8 / 29.3 / 30.5°,
forward 39.4 / 33.3 / 35.8°, aft 49.5 / 45.2 / 45.8°.

## Step 9 — raked-wall stand: deliberation across three models, then built and re-challenged

User: "I was thinking of the stand that has a wall with an angle — deliberate with different models and decide which
stand would suit here better and if you decide — you can revert to the original design." Read as one wall leaning
fore-and-aft in side view (other readings, e.g. diagonal in plan, were put to the judges too). Options: A = original
two-cradle stand (120 × 50 mm), B = upright one-wall stand (Step 8), C1 = one wall raked top-forward, C2 = raked aft,
C3 = diagonal in plan. Three independent judges on different models got the same brief, renders and measurements
(fin leading edge sweeps 11.1°, rudder 8.2°, bulb nose x 16.4).

**Round 1 — pick one option**

| Judge | Pick | Main argument | Borrow |
|---|---|---|---|
| GPT-6.2-sol | C1 at 11.1° | Repeats the fin rake in profile; A's aft cradle hides the rudder, B reads as a bracket; 20–25° grows the plank toward A | A's smooth saddle rim (0.4 mm chamfered lead-ins) — already in B/C |
| Opus 5.5 | C1 at 11.1° | Exactly parallel to the fin reads as deliberate (a third blade); C2 implies a buttress and pinches the fin root; C3 skews the notch | A's "nothing overhangs the base": run the plank under the wall top |
| Grok 4.7 | C1 at 15° | 11° might still look vertical; keep B's keel-bears-weight load path | Appendages are not landing gear: check the rudder on a nose-up rock |

Not revert to A: all three judged two cradles heavier, longer (120 mm) and hiding the rudder. C2 was also killed by
measurement: a −15° prototype put the bulb through the wall on lift-off (226 / 694 vertex hits at 20 / 30 mm).

**Built.** `stand_v7.py` gained `STAND_RAKE_DEG`: the wall is a sheared slab (4 mm square to its faces), the notch is the
vertical-sweep hull + fin + bulb envelope sampled across the inclined slab at every height, and two new gates stop the
build: (1) 13.5k hull / fin / bulb / rudder vertices raised straight up 0–30 mm must never be inside the wall (ray-parity
point-in-solid; a first nearest-normal test gave false hits), (2) the wall must stay ≥ 2 mm from the fin and bulb.
Prototypes 0 / 11 / 11.1 / 15 / 20 / −15° were built and rendered (new port-profile render `stand-5`).

**Round 2 — challenge/defend on the built result**

| Reviewer | Challenge | Defence / decision |
|---|---|---|
| GPT-6.2-sol | Plank 54 mm wide (rounding) costs sideways margin; the bow lead past the wall top is conspicuous | Accepted: width back to 56 mm (`BASE_W_MIN`), lead past the wall top 6 → 3 mm (`FRONT_MARGIN`): 92.3 → 89.3 mm |
| GPT-6.2-sol | Tail-pivot tip angles are calculations, not measured table-tilt margins | Accepted: sheet and README now say "calculated", with a tilted-board check after printing |
| GPT-6.2-sol / Opus 5.5 | Fore-face gap 0.94 mm (B 0.81): cut each face to its own envelope? | Kept: +0.13 mm on B, near FDM tolerance; per-face lofting undercuts the curved hull and would need the lift-off audit redone |
| Opus 5.5 | Rake nearly vanishes in the 3/4 view | Accepted as a presentation point: the sheet adds the port profile as a full-width panel |
| Opus 5.5 | 1.5 mm root fillet against knocks | Declined: the keel carries the load, the wall only stops roll; root is 26 mm wide × 4 mm on a 4 mm plank |
| Grok 4.7 | 15° instead of 11.1° | Built both. 15° opens a diverging 5 → 8 mm V to the fin and has 1 vertex inside the wall at rest (gate fails); 11.1° keeps 5.0 mm at every height and 0 hits. Grok conceded: "Ship 11.1°" |
| Grok 4.7 | Rudder must not land on a nose-up rock | Checked: at the 12.3° tail landing the rudder tip is still ≈ 21 mm above the table |

**Decision: C1, one wall raked 11.1° forward, parallel to the fin leading edge (3 / 3 judges).**

**Stand as built:** 89.3 × 56 × 55.7 mm, 26.09 cm³, 0 non-manifold edges; wall foot x 22.35, top x 32.48; horizontal
gap to the fin and bulb 5.0 mm at every height (3D minimum 4.91 mm); min notch clearance 0.286 mm, visible face gap
0.42 aft / 0.94 fore; notch floor 1.3 mm below the keel; lift-off 0 hits at every step; slice 44 m 47 s / 20.84 g,
no supports. Calculated tipping (full lead / no lead / display sail): nose-up 47.8 / 40.3 / 43.6°, assembly sideways
34.1 / 29.6 / 30.7°, forward 43.8 / 37.7 / 40.1° (upright wall: 39.4 / 33.3 / 35.8°), aft 50.1 / 46.0 / 46.5°.

## Step 10 — swan-neck stand, printed rig, sail markings, separate-looking anchor (v7g)

User: "I was thinking of that kind of a stand [an airplane-model stand: low base, one curved neck] but without a pin
that would go into the model, it should still hold it and the stand must be way lighter and simpler. If we have sails
that we print they should look like real sails and have markings — numbers and codes? Anchor looks like it is a part
of the body of a boat. It should be part of it but look like it is a separate entity. What about the rigging? If we
have it — it should be printable or not to have it at all."

The same three reviewers (GPT-6.2-sol, Opus 5.5, Grok 4.7) got one brief covering all four topics. Their decisions were
synthesised, built as v7g, and the built result went back to all three for a second, challenge/defend round.

**Round 1 — design decisions**

| Topic | Decision | Rejected / why |
|---|---|---|
| Stand | One neck rising **ahead** of the bulb, a fork under the hull: two pads follow the hull bottom either side of the fin and carry her; the fin sits in the slot with 0.4 mm per side; a low saddle under the bulb tail stops her sliding aft; thin bevelled oval base | Grok's aft neck (as in the reference photo): it must arc ~50 mm forward over the bulb while rising ~45 mm, a > 60° overhang. Friction-only hold (all three). GPT's separate keeper (an extra part). A sill on the cheek tops (it would cut into the hull) |
| Rig | Print it: mast + spreaders + cap and lower shrouds as one flat frame, navy, feet dropping into funnel pockets in deck chainplate blocks. A printed furled genoa (display only) hooks over the masthead and drops into a stemhead pocket. Thread holes removed | Backstay (all three): a split Y does not fit the plate, and the masthead is too thin for a clip. A thread rig (the user asked for printable or none) |
| Markings | Sail number **MGT 43** (code for Margaret, not a country), 6.8 mm capitals = RRS 450 mm at 1:66, one set per face, starboard higher; a symmetric two-wave insignia at the head; two reef rows. Same marks on the paper PDF. `SAIL_CODE` / `SAIL_NO` override | Grok's full-thickness number in one place (reads backwards from one side). Telltales, draft stripes, sailmaker logo (clutter at 1:66). A display genoa (the furler is the genoa) |
| Anchor | Real daylight: a 1.0 mm shank between the cheeks with 0.65 mm each side; it touches only the roller and a deck chock via a D-ring shackle; the delta fluke hangs off the stem with a shadow gap and touches only at a toe pad (which starts its print); the crown stands proud | A chain (below the feature floor, and it would collide with the furler foot) |

**Built (v7g).**
- `stand_neck.py` (new) builds the stand from the boat's own geometry and stops if any gate fails: fin-slot and saddle clearances, a lift-off path checked at 615,839 vertex positions, and overhangs ≤ 50°.
- `build_v7.py` adds the shroud frame (1.0 × 0.6 mm strips on the mast's aft print face, one part with the mast), the chainplate blocks and pockets, the stemhead block, the furler and the new anchor. `check_v7.py` measures the furler hook, the drum tab and the shroud feet.
- `sail_marks.py` (new) is shared by `display_sail.py` (navy inlay on the port bed face, 0.16 mm navy relief on starboard, full-thickness insignia) and `presentation_v7.py` (paper PDF).
- Hydro and stability re-run with the frame on board and the furler ashore.

**Round 2 — challenge/defend on the built result**

| Reviewer | Challenge | Defence / decision |
|---|---|---|
| All three | Furler hook clearance 0.126 mm measured (0.15 nominal) between two separately printed flat parts is an interference fit; the 1.0 mm hook stock would crack | **Accepted (must-fix).** Targets: GPT/Opus ≥ 0.25–0.30, Grok ≈ 0.35 and ≤ 0.45 so it still stays on. `HOOK_CLR` 0.15 → 0.375: **0.358 mm measured** |
| Opus 5.5 | Shroud foot to chainplate pocket only 0.155 mm | Accepted: pocket seat +0.1 mm in x, **0.207 mm measured** |
| Grok 4.7 (must-fix), GPT / Opus (nice) | Cut the fork cheeks back so ~8 mm of the fin's leading edge shows below the hull | Challenged by measurement: from the pad lip (x −9.0, z −13.4) to the fin leading edge (x ≈ +5, z ≈ −20) is a **65° overhang** against the 50° rule (stand max 48°). Options put back: (a) keep, (b) a 50° taper that gains ~2 mm and spends the last 2° of margin, (c) shorter pads with G behind them and a zero-gap seat on the glued bulb. **Opus and Grok both chose (a) and withdrew the item**: the hidden fin root is the price of a support-free stand |
| Opus 5.5 / GPT-6.2-sol | A white seam runs through the starboard "43" | Accepted: seams and relief stop 0.6 mm short of each number line (a seam-free panel like a sail-number patch) |
| Opus 5.5 | The views show a blank paper main, so the markings are invisible on the main sheet | Accepted: the paper-sail preview carries the marks (render-only, not printed) |
| Grok 4.7 | The 0.16 mm starboard relief may print faint | Deferred to the proof print: go to 0.24 mm (one more layer) if it is faint; noted in the README |
| GPT-6.2-sol | Check the first anchor-fluke layers in the slice | Defended on geometry: the fluke starts on its toe pad on the stem; Opus and Grok judged it printable |
| All three | Stand load path, neck stress (≈ 0.6–2 MPa against ≥ 15 MPa for PLA), base thickness, saddle (not a pin), marking layout, anchor separation | Defended, no change. The round-1 T3 note had the paper's mirrored side the wrong way round; the build (port lower and normal, starboard higher and mirrored on the paper) is the one all three confirmed |

**As built (v7g).**
- **Boat plate:** 10 parts, 19 colour volumes; 13 h 06 min model time; 209.0 g filament (80.7 / 43.4 / 55.9 / 29.0 g).
- **Mass and float:** 47.0 g printed, 46.4 g on board (the 0.6 g furler stays ashore); 98 balls (15.7 g), all-up 63.9 g. GM 18.7 mm (v7f 19.1); GZ 3.2 / 6.0 / 8.2 mm at 10 / 20 / 30°; AVS 140°.
- **Fits:** furler hook 0.358 mm, shroud feet 0.207 mm, furler drum tab 0.2 mm; no overlaps.
- **Stand:** 74 × 60 × 48 mm, 8.67 cm³, no supports (max overhang 48°); 29 m 28 s, 10.1 g (the raked-wall stand was 44 m 47 s, 20.84 g). G is 5.3 / 7.1 / 5.4 mm inside the aft end of the pads; the assembly tips sideways at 32 / 27 / 29° and forward at 36 / 29 / 32° (full lead / no lead / display sail).
- **Display sail:** 4.53 g, 0 non-manifold edges, 0 mm³ white/navy overlap; 20 m 5 s.

## Step 11 — outboard chainplates, printable railings, visible cleats, a stand from aft (v7h)

User:
* "I think the rigging goes closer from the side of the boat and not closer to the middle."
* "Can we think of simple and able to print railings on the boat perimeter?"
* "We do not have cleats — those will be hard to print but maybe you can think of something."
* "The stand should be from the back of the ship, holding it same way as now, raising from between the steering and
  the kiel and raising the ship up."

The same three reviewers (GPT-6.2-sol, Opus 5.5, Grok 4.7) got one brief for T1–T3 and one for T4. Their decisions
were synthesised and built as v7h, and the built result went back to all three for a second, challenge/defend round.
The full tables are in the session's `review11/DECISIONS.md`. A summary:

**Round 1 — design decisions**

| Topic | Decision | Rejected / why |
|---|---|---|
| T1 Chainplates | All three agreed with the user. The feet at ±17.6 landed beside the coachroof (58 % of the half-beam); real SO43 chainplates sit at ~85–90 %. Moved to **±26.0** (86 %), inboard of the rail line, on a 3.6 × 3.2 pad. The spreaders were widened to 24.0 / 14.5 mm half-span so the cap shroud still bends visibly at the lower tip. The lower spreader is thicker and tapered. | Grok's "keep the short spreaders" (the cap shroud would run straight to the deck, unlike the real rig). Opus's 26 mm lower spreader (no visible bend left) |
| T2 Railings | Flat-printed **navy fences**, 0.68 mm thick: pulpit 10.5, lifelines 9.2 (mid rail 4.7), pushpit 10.0 mm above the deck. They are laid out from the final deck-edge curve, so each strip bends elastically rather than creasing. Each post has a 0.7 mm tab that drops into a slotted pocket in a navy stanchion pad (no hole into the hull), with the slots lengthened for print shrink. The pulpit is split at the bow. Separate transom returns. The rails print on the boat plate. | Rails printed in place on the hull (one snapped post would scrap a 13 h print). Thread lifelines (they sag). Posts only (no lifelines). A closed pulpit bar (fragile, and it would clash with the furler and anchor) |
| T3 Cleats | Root cause: six white 0.9 mm cleats stood on white cut-outs in the teak, so they were invisible. Replaced by **integrated navy horn cleats**, 4.2 × 1.2 mm, with all undersides at 45° or less and daylight under the horns. Bow (79, ±9), midship (−30), stern (−78.6, ±23.5), clear of the rails. | Loose printed cleats (tiny parts). Fairleads and chocks (clutter at 1:66) |
| T4 Stand from aft | The neck root moves aft of the bulb (x −60…−53.5), rises vertically, then leans about 50° forward into a fork that is **closed aft** behind the keel's trailing edge. A saddle under the **bulb nose** is the forward lock. Tree supports go under the fork head only. The egg base is wider under her centre of gravity. To exit: lift, slide forward, lift off. | Opus's support-free wedge (its lowest corner would print in mid-air at (−23.4, −40.5)). Grok's 1.2 mm bead on the pad tips (it rides on the hull or locks nothing) |

**Built (v7h), and what the build itself changed**

* A narrow fork cannot release the boat: after the slide the bulb sits under the prongs, and sliding far enough to
  clear it drives the rudder into the neck. The slot now flares forward to the bulb's plan outline, shifted by the
  slide, so after lift 3 / slide 29 the fin and bulb pass up through the open V. The rear 7 mm keeps the 0.4 mm fin
  fit. Lift-off checked at 729,497 vertex positions: **0 hits**; the rudder ends 2.8 mm from the neck.
* The neck was widened to 8 mm so every unsupported face is ≤ 49.2°. A 0.05 mm inset splits the coplanar faces, giving
  0 non-manifold edges.
* `check_v7.py` measures every railing tab (0.15 mm per side, none buried), the fence gap above the pads and the
  distance to the rig and wheels. The rail print sheet must be manifold, or the build stops.

**Round 2 — challenge/defend on the built result**

| Reviewer | Challenge | Defence / decision |
|---|---|---|
| Grok 4.7 | — | Everything accepted |
| GPT-6.2-sol | The cleat horns read as wedges | **Accepted:** 0.48 mm of straight waist added under the horns (top 2.24 → 2.72 mm) |
| Opus 5.5 | A stray post rises above the pushpit in profile | **Rejected by measurement:** it is the port wheel rim seen edge-on (top z 29.75 at x −74.5). The return panel's top, 26.21, is level with the pushpit corner (26.2). Opus withdrew it |
| Opus 5.5 | Double posts at each stern corner | **Accepted, stronger variant:** the return's outer leg is now a post without a tab. It stands on the side fence's corner pad, flush with the fence's outer face, and is glued along its full height to the corner post's aft face. It reads as one post |
| Opus 5.5 | Midship cleats sit 0.7 mm under the fence | **Accepted:** moved from y ±27.2 to ±25.0, inboard of the fence |
| Opus 5.5 | Bow cleats are hidden by a pulpit leg; move them to x 75 | **Rejected:** the cleat (x 76.9–81.1) is clear of the post at 82, so the overlap is only the camera angle. At 75 it would sit next to the post at 72. Opus withdrew it |
| Opus 5.5 | Stand base 1.8 → 1.4 mm | **Accepted** (the user asked for "way lighter"): 13.7 → 11.0 g finished |
| Opus 5.5 | Report the roll angle in the fork | Answered: the bulb is about 40 mm below the pads and the nose saddle is 0.443 mm clear, so roll stops at about 0.6°. G sits above the pad edges, so the boat rights itself. No change |

Opus confirmed all six items on the rebuilt close-ups, and round 2 is closed.

**As built (v7h)**
- **Boat plate:** 11 parts, 20 colour volumes, 235 layers.
  - 13 h 12 min model time.
  - 209.8 g filament (80.7 / 43.4 / 56.7 / 29.0 g).
- **Mass and float:**
  - 47.9 g printed, 47.3 g on board (the furler stays ashore); 93 balls (14.9 g); all-up 63.9 g.
  - GM 17.7 mm (v7g 18.7); GZ 3.0 / 5.6 / 7.7 mm at 10 / 20 / 30°; AVS 137°.
- **Fits:**
  - railing tabs 0.15 mm per side; fences 2.26 mm above their pads and 1.9 mm from the rig and wheels;
  - shroud feet 0.207 mm; furler hook 0.358 mm; no overlaps.
- **Names:** transom gate PASS; transom 17/17 and bow 19/19 layers carry navy.
- **Stand:**
  - 96.5 × 63.8 × 54.1 mm, base 1.4 mm.
  - 44 m 5 s, 12.7 g with tree supports under the fork head, 11.0 g finished.
  - G is 8.5 / 6.8 / 8.4 mm inside the front end of the pads. The assembly tips sideways at 31 / 27 / 28° and forward at 33 / 28 / 30° (full lead / no lead / display sail).

## Step 12 — railings removed, stand chock removed, stand calculations (v7i)

**User:** "the railing are terrible, if you cannot do better - remove them"; about the bulb-nose saddle on the stand, "do
we need this part? remove it"; and "I hope the stand can keep the construction, hope you did the calculations".

**Round 1, the brief (`review12/BRIEF.md` in the session): Q1 improve or remove the railings; Q2 the stand without the chock**

| Reviewer | Q1 railings | Q2 stand without the chock |
|---|---|---|
| GPT-6.2-sol | **Remove** posts, pads and slots; keep the toe rail, chainplates and cleats | **Accept.** Check on the print that she does not creep at 10° nose-down, with and without lead; lift her off before moving the stand |
| Opus 5.5 | **Remove** everything, including the pads and the gluing step | **Accept.** Friction holds her to about 16°, or against a push of about 0.19 N; update the lift-off note |
| Grok 4.7 | **Remove** everything; the toe rail stays | **Fix:** a 1.2 mm nib on each prong at x 5.6–7.0 |

**Decisions**
* **Railings removed** (3/3). At 1:66 a stanchion is 0.38 mm and a lifeline 0.09 mm. The thinnest post a 0.4 mm nozzle
  prints reliably (1.0 mm) reads as a fence, not wire, so no printable railing can look right. The posts, 20 deck pads
  and pockets, the print strip and the gluing step are gone (`RAILINGS = False` in `build_v7.py`). The teak runs
  unbroken, and the toe rail, cleats and chainplates carry the deck edge.
* **Chock removed** (2 accept). **Grok's nib was rejected on geometry:** at x 5.6–7 the slot flares to 7.7 mm
  half-width so the bulb can pass up through it on lift-off, and the fin there is about 2 mm thick. A 1.2 mm nib never
  touches the fin, and one large enough to catch it blocks the bulb's exit. **Longer prongs** (tips at x 12 instead of
  x 5) were tried and **reverted**: the lift-off sweep hit at slide 8 / lift 3, and the gain was small.
* **Forward hold, calculated** (`stand.json` → `forward_hold`). The hull bottom's low point lies inside the pad span,
  so the pads are a cradle. Moving forward she must rise 0.13 mm by 9.5 mm of slide: 1.37° at rest, 0.78° on average.
  The brief's claim that she *drops* 0.2 mm was wrong, and was corrected by measurement before the build. With μ 0.3,
  using the average slope (conservative), she holds to **17.5° of forward tilt** and needs a **0.20 N** push to start
  sliding. G stays over the pads for 8.45 mm with full lead and 6.65 mm without.
* **Neck strength, calculated** (`stand_strength.py` → `stand_strength.json`). Every 2 mm, `Stand.stl` is cut on a
  horizontal print-layer plane. For each section the script computes area, centroid and I by Green's theorem, then the
  layer-plane stress σ = M·c/I − W/A with M = W·(G.x − x_c). Worst layer, z −39.4 at the start of the lean: **1.42 MPa**
  with the display sail (68 g). That gives SF **10.6** static and **3.5** under a 3 g knock, against a conservative
  15 MPa interlayer strength. The load point sags 0.58 mm, and 1.17 mm allowing a 2× creep factor. Paper sail: 1.33 MPa,
  SF 11.3.

**Round 2 — challenge/defend on the built v7i**

| Reviewer | Verdict | Challenge | Defence / decision |
|---|---|---|---|
| GPT-6.2-sol | ACCEPT | 0.13 mm over 10 mm averages 0.74°, not 1.37°; say where 1.37° applies before quoting 18.1° | **Accepted:** 1.37° is the local slope at rest. The hold and push now use the average slope to the cradle rim (0.78°): 18.1° → **17.5°**, 0.203 → 0.197 N. Both slopes are in `stand.json` |
| Grok 4.7 | ACCEPT | Same slope point; "hold still about 17°" | Same fix. Grok also confirmed the nib rejection: "do not put the peg back" |
| Opus 5.5 | ACCEPT | Nothing material; lead 93 → 98 balls after the rails came off is consistent | — |

**As built (v7i)**
- **Boat plate:** 10 parts, 19 colour volumes, 235 layers, 322 colour changes; 13 h 6 min model time (13 h 13 min total);
  209.1 g filament (80.7 / 43.4 / 56.0 / 29.0 g).
- **Mass and float:**
  - 47.1 g printed, 46.5 g on board; 98 balls (15.7 g); all-up 64.0 g; trim 0.12° bow-down.
  - GM 18.6 mm (v7h 17.7); GZ 3.2 / 5.9 / 8.1 mm at 10 / 20 / 30°; AVS 140°; heel 12° at 2 m/s with the full sail.
- **Checks:** `checks.json` unchanged apart from `railings: removed in rev 12` (navy deck-ink islands 106 → 104).
  Transom gate PASS; transom 17/17 and bow 19/19 layers carry navy.
- **Stand:**
  - 96.5 × 63.8 × 54.1 mm, 9.19 cm³; 0 non-manifold edges; steepest unsupported face 49.2°.
  - 43 m 16 s, 12.3 g with tree supports, 10.6 g finished.
  - Lift-off 0 hits in 729,497 vertex checks. Fin-to-slot 0.40 mm, bulb-to-neck 3.68 mm, fin TE to stop 0.46 mm.
  - Tipping at 31 / 27 / 28° sideways, 33 / 28 / 30° forward.
- **Physical checks still to do:** the base sits flat; at 10° nose-down she does not creep (with and without lead).
  Lift her off before moving the stand.

## Step 13 — thicker underwater hull (v7j)

**User:** "I printed two parts of the boat - the bottom blue part comes out too thin in plastic", and "how do those parts
come together? the bottom and the upper part of the body? using filament?"

**Diagnosis.** The lower hull wall was 0.85 mm everywhere below the 1.7 mm seam land, only two 0.42 mm wall lines.
Assumption (stated to the user): "the bottom blue part" means this shell, not the bulb or fin box.

**Decision: 1.2 mm below the waterline.**
- The change is one `BUMPS` entry in `build_v7.py` (`BOTTOM_WALL = 1.2`). It fades out into the seam land between
  z 0.4 and 1.3.
- The outer hull is unchanged, so hydrostatics and looks are the same.
- **Rejected alternatives:**
  - **1.0 mm:** still prints as two lines, so it gains almost nothing (Opus).
  - **Thicker still:** each extra 0.1 mm costs about 6–7 balls of lead (0.35 mm cost 23).
  - **Slicer-only (more wall loops):** cannot thicken a 0.85 mm wall, because the geometry is the limit.
  - **Thicker topsides as well:** would change the already-printed upper half, so it was offered, not done.

**Boolean fix in the pipeline.** Splitting the new lower half into blue, white and navy bands with Blender's exact
solver silently returned empty bands (Lower_ink 0 cm³). The fault sat near the aft seam lug.
- **Tried and rejected:**
  - `use_self`: left 6 non-manifold edges;
  - triangulating first;
  - dissolving degenerate faces;
  - the float solver: broke the boot stripe.
- **Fix:** the bands are now cut from the whole shell before the seam split. Islands match v7i (Lower_white 3,
  Lower_ink 3), the STL gate passes and every part is manifold.

**Evidence**
- **Section at x = 30** (`views/details/hull-wall-section.png`): bottom wall 0.89 → 1.26 mm.
- **G-code** (`scripts/wall_fill.py`): for each Hull_lower layer, the deposited volume per layer height is compared
  with the STL cross-section area.
  - The ratio is 0.90–0.97 for both v7i and v7j (median 0.97), so the walls are solid with no gaps.
  - At print z 2.9, inner wall plus solid infill rises from 140 to 384 mm² per layer.
  - The one low layer, print z 7.88, is a bridge-only sub-layer between 7.72 and 8.04, which score 0.96 and 0.97.
- **Mating with the printed v7i upper half** (seam slices at z 2.45 and 2.55, x −98 to 80):
  - the outer outline and lug stations are identical to 0.01 mm;
  - only the inside of the wall at x < −70 moves inward by up to 1.2 mm, where the stern is shallow and the thicker
    bottom reaches the seam;
  - Upper_ink and Upper_teak are unchanged.

  So the new lower half takes the old upper half flush, on a wider glue land aft.
- **Joint (answer to the user):** the 4 lug pins only locate the halves. Use 6.5 mm of 2 mm rod; 1.75 mm filament has
  about 0.2 mm of play per side. Slow epoxy on the 1.7 mm seam land holds and seals. Dry-fit and sand off elephant foot
  on both seam faces first.

**Challenge/defend**

| Reviewer | Verdict | Challenge | Defence / decision |
|---|---|---|---|
| GPT-6.2-sol | ACCEPT | Leave the cup and topsides alone; prefer 2 mm pins; prove the bottom prints solid, especially at bow and stern | **Done:** the G-code fill check above; 2 mm rod in the README |
| Opus 5.5 | ACCEPT | 1.0 mm would gain little; 1.75 mm filament is loose; dry-fit and sand elephant foot; quote 75 balls / 12.0 g; ask what "thin" meant | **Done:** README assembly step 2 and ballast. Cup and topside thickening offered, not done |
| Grok 4.7 | ACCEPT (1, 2); CHALLENGE (3) | 1.2 mm is the minimum that adds a line; a 6.5 mm rod in 7 mm of hole sits 0.5 mm shy, so it cannot hold the land open; 1.75 mm filament will not register the boot stripe | **Accepted:** the README now says to align the stripe by eye and tape or clamp while the epoxy cures if filament is used. 2 mm rod stays the first choice |

**As built (v7j)**
- **Parts:**
  - Lower_blue 11.57 cm³ (8.73), Lower_white 0.88, Lower_ink 0.86;
  - Hull_lower 15.9 g (12.2); printed 50.8 g, 50.2 g on board.
- **Plate:** 13 h 10 min model time (13 h 17 min total); 212.2 g filament (80.8 / 46.9 / 55.6 / 28.9 g); 235 layers,
  321 colour changes.
- **Float:**
  - 75 balls (12.0 g, was 98), all-up 64.0 g; trim 0.09° bow-down;
  - GM 16.0 mm (18.6); GZ 2.7 / 5.0 / 6.8 mm at 10 / 20 / 30°; AVS 132° (140°); the cockpit floods at 130°;
  - heel with the full sail at 2 m/s: 14° (12°).
- **Stand:** STL unchanged.
  - Tipping at 30 / 27 / 28° sideways and 32 / 29 / 29° forward;
  - G margins 8.6 / 7.4 / 8.5 mm;
  - neck SF 10.6 static, 3.5 under a 3 g knock.
- **Reprint:** only Hull_lower (Lower_blue, Lower_white, Lower_ink).

## Step 14 — assembly fits measured on the toolpaths (v7k)

**User:** "are you sure the steering fits into the hole in the body?", and "the kiel fitting is a bit loose, validate
and verify the assembly and challenge/defend with models".

**Method.** Every joint was measured twice, for v7j (the print in hand) and v7k:
- **Model:** STL slices (`scripts/review14/fits_stl.py` → `data/fits_v7j.json`, `data/fits_v7k.json`).
- **As printed:** the edge of the sliced toolpaths (`fits_gcode.py` → `data/fits_gcode_*.json`): bead centre ± w/2,
  with w from the extruded volume (Bambu flow model, `w = e·A/L/h + h(1 − π/4)`), G2/G3 arcs sampled.
- **Measurement artifact found and removed:** the width formula explodes on 0.001 mm seam and arc-start stubs. It
  produced a fake bulb-post "blob" (r 1.122 in v7j, 1.203 in v7k) and a fake 0.958 "pinch" in the rudder bore.
  `bore_pinch.py` and `post_detail.py` traced both to single stubs; segments under 0.02 mm are now skipped. The real
  post maximum is r 1.097 and no bore point is under r 1.016.

**Findings (v7j, as printed)**

| Joint | Model | Printed | Per side |
|---|---|---|---|
| Fin tenon in socket | 18.622 × 3.200 in 19.036 × 3.600 | 18.614 × 3.192 in 19.039 × 3.596 | 0.20–0.21 mm → **±4.8° roll, ±2.8 mm at the bulb: the "loose" keel** |
| Bulb post in cap hole | r 1.0 in r 1.2 | r 0.99–1.03 in r 1.17–1.21 | ≈ 0.18 mm |
| Rudder stock in bore | r 1.0 in r 1.05 | stock 2.044 × 1.96 (prints on its side); bore min r 1.016 | 0.03–0.04 mm on the flats; the stock's **first-layer foot reaches r 1.092**, so −0.066 mm interference, plus any seam offset |
| Wheel stub in binnacle | Ø1.6 in r 1.0 teardrop | wall r 0.995; open 0.8 mm past the stub end | 0.2 mm; fits |

So in v7j the rudder is a line-to-line press through 12.5 mm of bore and across the glued seam. It is not certain to
go in without scraping the stock's bed edge. The wheels fit. A GPT claim that the port wheel bore was blocked was
disproved with a wall-distance probe (`wheel_bore.py`); it came from overlapping colour-part boundaries in a
parity test.

**Decisions (v7k).** All in Hull_lower and Ballast_cup, so the printed upper hull, fin and rudder stay usable.
- **Fin socket** 19.0 × 3.6 → 18.83 × 3.4 mm: 0.10 mm per side (printed 0.10 / 0.11), roll about ±2.4° before
  glue. Epoxy fills the rest. Square the fin with a set square while it cures.
- **Rudder bore:** r 1.2 free bore through the lower half and the seam (≥ 0.07 mm past the stock's widest printed
  point; also absorbs seam offset), a cone to r 1.05 at z 2.7–3.0 as a lead-in, then the existing r 1.05 bore for the
  last 7 mm in the upper half, where friction holds the trim. The rudder tube grows from r 1.925 to r 2.1, so the wall
  round the r 1.2 bore stays 0.9 mm (two perimeters) and remains watertight.
- **Bulb posts** r 1.0 → 1.05 (holes stay r 1.2; `CAP_HOLE_R` decoupled from `POST_R`): printed clearance
  0.18 → 0.12 mm.
- Wheels unchanged.

![Joint cross-sections, v7j vs v7k](views/details/assembly-fits.png)

**Challenge/defend**

| Reviewer | Round 1 | Round 2 (on v7k) |
|---|---|---|
| GPT-6.2-sol | Socket 0.10 per side; posts r 1.05; lower bore r 1.15 with tube r 2.1. Claimed the port wheel bore was blocked (**disproved**, see above) | **ACCEPT.** Dry-fit the rudder with the rod pins in, and keep that alignment for the glue-up |
| Opus 5.5 | Socket 0.10; posts r 1.08; lower bore r 1.2. The bind is the stock's first-layer foot, so tell the user to scrape it | **ACCEPT.** Scrape the bed edge first; a Ø2.0 drill only clears a seam lip or blob; Ø2.1 only as a last resort, never 2.2 |
| Grok 4.7 | Socket 0.10; posts r 1.05; lower bore r 1.08 with tube r 2.0; the tube wall must stay ≥ 0.9 mm (two lines) | **ACCEPT.** Waxed 2 mm rod in the bore while the seam cures; glue only the outer seam face round the tube; leak-test |

Chosen: socket 0.10 (unanimous), posts r 1.05 (two of three), lower bore r 1.2 (the largest proposed, because the
measured foot is r 1.092 and seam offset adds to it), tube r 2.1 to keep Grok's two-line wall.

**As built (v7k)**
- **Checks:** `check_v7.py` passes; keel/hull and cup/cap intersection volumes are 0.0 mm³. The name gates pass (bow
  19/19 layers navy; transom PASS).
- **Plate:** 13 h 11 min model time (13 h 18 min total); 212.3 g filament (80.8 / 47.0 / 55.6 / 28.9 g); 235 layers.
  Printed 50.9 g, 50.3 g on board; Hull_lower 16.0 g.
- **Float:** 74 balls (11.8 g), all-up 63.9 g; GM 15.9 mm; GZ 2.7 / 5.0 / 6.8 mm at 10 / 20 / 30°; AVS 132°; cup
  capacity 127 balls.
- **Stand:** fin slot 0.40 mm, bulb to neck 3.7 mm, no lift-off contact; tipping ≥ 26.8°.
- **Reprint from v7j:** Hull_lower (required); Ballast_cup (optional, for the tighter posts). The v7j Hull_upper still
  fits (same r 1.05 bore and 0.7 mm overlapping glue land round the tube).

## Step 15 — the rudder did not fit the printed bore (v7l)

**User:** "the rudder does not fit the hole, I checked".

**What failed.** The parts in hand are v7i/v7j halves with an Ø2.1 bore in both halves. Step 14 predicted a
line-to-line fit from the toolpaths: bore r 1.016–1.056, against a stock 2.044 wide that prints on its side with a
first-layer foot at r 1.092. The real print did not take the stock, so that prediction was too optimistic. The v7k
plan to keep an r 1.05 friction grip in the upper half is **retracted**: it would bind for the same reason.

**Why the toolpath method missed it.** Bead centre ± w/2 is an ideal bead. It cannot see:
- small vertical holes pulling in as the perimeter cools;
- seam blobs and Z-seam scars;
- droop on the underside of a horizontal cylinder (the stock prints lying down);
- first-layer squish on the stock's bed side;
- any step between the glued halves.

New rule for this printer: a vertical printed hole for an Ø2.0 horizontally printed pin is **Ø2.5**. Expect the hole
at about Ø2.25–2.40 and the stock at about Ø2.10–2.18.

**Brief** (`review15/BRIEF.md` in the session): an Ø2.5 free bore through both halves, chamfered seam mouths, tube r 2.2, tape on the
stock for trim, and a hand-drill pass to rescue the halves already printed.

**Challenge/defend**

| Reviewer | Verdict | Corrections taken |
|---|---|---|
| GPT-6.2-sol | **ACCEPT** Ø2.5, no change to the stock. **CHALLENGE** on tape placement | The stock tip sits in the Ø3.2 deck counterbore from z 9.6, so tape goes on a 2 mm band of shank just below it. Ream old halves Ø2.4 first. Align with 2 mm rods |
| Opus 5.5 | **ACCEPT** | PTFE tape (≈ 0.08 mm), not masking tape. Glue the halves first, including the land round the tube (it is the only seal), then drill through in one pass from the deck |
| Grok 4.7 | **ACCEPT** | PTFE only, 1–2 turns. Old tube is r 1.925, so drill those Ø2.4, not 2.5 (breakthrough risk). Glue on 2 mm rod pins. No bottom cone |

**Decisions (v7l).** Only Hull_lower and Hull_upper change, both inside the rudder tube.
- **Rudder bore** r 1.25 (Ø2.5) through both halves, z −30 to 11, with 0.35 mm chamfers to r 1.55 at the seam so a
  small step or squeeze-out cannot catch the stock.
- **Rudder tube** r 2.1 → 2.2, keeping a 0.95 mm wall round the bore (two perimeters, watertight).
- **Trim** comes from 1–2 turns of PTFE tape on the stock, not from the bore. The stock must first turn freely bare.
- **Assembly order:** pin with 2 mm rods, epoxy the whole seam including the ring round the tube, cure, then twist an
  **Ø2.4 drill by hand** down the bore from the deck in one pass. On old Ø2.1 halves this leaves a 0.73 mm wall; on
  v7l halves it only cleans the seam.
- **A v7l lower half fits an old v7i/v7j upper half.** At the seam the glue land overlaps over r 1.55–1.925, and
  epoxy fills the chamfer pocket. The outside, the seam outline and the lugs are unchanged.

![Joint cross-sections, v7j vs v7l](views/details/assembly-fits.png)

**As built (v7l)**
- **Checks:** `check_v7.py` output is identical to v7k (0.0 mm³ keel/hull and cup/cap overlap). Name gates pass
  (bow 19/19 layers navy; transom PASS).
- **Toolpaths** (`data/fits_gcode_v7l.json`): bore r 1.205–1.264 in the lower half and 1.223–1.264 in the upper,
  against a stock half-width of 1.022, so 0.18–0.24 mm per side. Fin socket 3.396 × 18.832 and posts are unchanged
  from v7k.
- **Plate:** 13 h 11 min model time (13 h 18 min total); 212.3 g filament (80.8 / 47.0 / 55.6 / 28.9 g); 235 layers.
  Printed 50.9 g, 50.3 g on board.
- **Float:** unchanged. 74 balls (11.8 g), all-up 63.9 g; GM 15.9 mm; AVS 132°.
- **Stand:** the outer hull is unchanged, so the v7k stand checks still apply; renders refreshed.
- **For the parts in hand, no reprint:** glue with 2 mm rods, Ø2.4 drill pass, scrape the stock's bed ridge if it
  binds, then PTFE tape.

## Step 16 — the furled genoa was too thin to print (v7m)

**User:** "the front sail mast is too thin for the print". That is the printed display furled genoa (the furler).

**What was wrong (v7l, measured).** The furler is 226 mm long and prints flat on the cut face of its D section.
- **Model:** the body was 1.1–2.2 mm wide and 1.3–1.6 mm tall. The section was cut at three quarters of its depth, so
  the face on the bed was only 0.66 × the width. The hook was 1.0 × 1.0 mm.
- **Toolpaths:** 11 layers of outer and inner walls only, with no infill. The first layer touched the bed over
  0.92–1.33 mm, and the upper 120 mm was only 1.1–1.7 mm wide. That is a hair of plastic that lifts, breaks off the
  plate, and snaps at the hook.

**Brief** (`review16/BRIEF.md` in the session): cut the section at half depth, so the bed face is 0.87 × the width.
Make the body about 2–3 mm wide and up to 2.1 mm tall, and the hook 1.3 × 1.7 mm. Keep the tab and the stemhead
pocket. Re-centre the furler in the free band of the plate.

**Challenge/defend, round 1**

| Reviewer | Verdict | Corrections taken |
|---|---|---|
| GPT-6.2-sol | **CHALLENGE** | A 20-point ring loses 19 % of the bed face, so use 24 points. A wider head would hit the masthead cap, so freeze the forestay axis and the hook's inner faces. Gate on height in mm, not on layer count. Remove the part by flexing the plate |
| Opus 5.5 | **CHALLENGE** | Same head clash. Give it a 3.3–3.4 mm belly low down and about 2 mm at the head, so it reads as a furled sail and not a second mast. No brim needed. Weak point: the joint between the white body and the navy drum (a white core through the drum was suggested) |
| Grok 4.7 | **CHALLENGE** | Same head clash. Grow the hook outward only, to 1.6 × 2.2 mm. Body 3.4 × 2.4 mm, start 2.6 mm, at least 2 mm wide everywhere below the head |

**Decisions (v7m).** Only the furler changes.
- **Section:** cut at half depth with 24 points, so the bed face is 0.87 × the width.
- **Body:** 2.6 mm wide at the drum, rising to a 3.4 mm belly from s = 12 to s = 45, then tapering to 2.3 mm at the head.
  Its print height is 2.4 mm at the belly and 2.0 mm at the head.
- **Head neck:** the body is clamped over its last few millimetres to keep ≥ 0.5 mm from the masthead cap; it reads as
  the halyard swivel.
- **Drum:** 3.8 × 2.8 mm, still ≥ 0.5 mm above the stemhead.
- **Hook:** 1.5 mm in-plane × 2.0 mm thick, grown outward only. Its inner faces stay 0.375 mm off the cap, and the
  forestay axis is frozen at v7l, so **the stemhead pocket and the hull are unchanged**.
- **Tab:** 1.1 × 1.1 × 3.4 mm, unchanged.
- **Plate:** the furler is re-centred at y = 150.
- **White core through the drum: not adopted.** It would show a white stripe on the navy drum. The butt joint
  (2.6 × 2.1 mm) is far larger than in v7l, and a drop of CA rejoins it if it ever parts.

**As built (v7m)**
- **Checks:** no overlaps with the hull, mast or drum. The hook clears the mast by 0.388 mm, and the drum and tab clear
  the hull by 0.2 mm. All other `check_v7.py` results are identical to v7l.
- **Other parts:** all 13 other parts are geometrically identical to v7l (triangle sets compared). Hydro and stability
  are identical (the furler stays ashore). Name gates pass: the bow has navy on 19 of 19 layers, and the transom passes.
- **Toolpaths:** 17 layers with a solid infill core (4.3 m of solid infill; v7l had none).
  - Bed contact is 1.85–2.74 mm along the whole length.
  - The widest layer is 3.40 mm at the belly, 2.56 mm at s ≈ 190, and 2.38 mm at the head.
  - The hook is 1.59 mm × 12 layers.
- **Mass:** the furler weighs 1.53 g (0.58 g in v7l).
- **Plate:** 13 h 17 min model time (13 h 24 min total); 214.4 g filament; 235 layers.

**Challenge/defend, round 2 (as built): all GO**

| Reviewer | Verdict | Notes |
|---|---|---|
| GPT-6.2-sol | **GO** | The drum and body form a butt joint, not an overlap: check the seam on the first print |
| Opus 5.5 | **GO** | Steepest overhang about 32°. The hook stock is now the thinnest load path. Optional: a navy UV strip on the top 3 layers if it looks too fat, and a 0.3 mm inner radius on the hook |
| Grok 4.7 | **GO** | Lift it from the drum end, not the hook. The head (2.3 × 2.0 mm) matches the mast top (2.2 × 1.7 mm), so leave it |

The optional notes are recorded but not adopted, because there is no failure and no request behind them.
**To upgrade a v7l print, reprint only the furler.**

![Furled genoa at the masthead and the stemhead: v7l (left) and v7m (right)](views/details/furler.png)

## Step 17 — cleats at the deck edge, the mast that did not go home, one four-plate project (v7n)

**User:** put the cleats in the correct places; run the model past several models to dispute its correctness,
proportions and seaworthiness; put every part in one 3MF split by plates (1 upper hull; 2 lower hull, keel and rudder;
3 masts and wheels; the rest grouped by colour); the keel and ballast show white; "I could not find the model for the
boom and its connection to the body"; "I inserted the mast, but the rigging does not reach its fixing points on the
body".

**What was wrong (v7m, measured)**
- **White fin and ballast cup.** In the v7m 3MF every object was called `assemble_N` and carried its filament only on
  its parts, not on the object. Bambu Studio shows a one-part object with no object filament as filament 1 (white), and
  would print it white if re-sliced in the app. The shipped G-code itself printed them blue; the project did not.
- **Mast did not go home.** The lower hull prints seam-face down, so its blind mast socket (5.8 mm deep) was a cavity
  under a bridged roof, and the slicer filled it with a 2.95 × 1.82 mm support column from z 0.2 to 5.64. With that
  column left in, the heel stops at the seam, about 5.8 mm high, and the shroud-frame feet end about 3.8 mm above
  their chainplates: the user's symptom. The bore was also tight: 0.15 mm per side in the model, about 0.16 as sliced,
  over 30 mm of engagement through a glued seam.
- **Boom.** It was on the plate all along (white, 71.6 × 2.5 × 2.6 mm), but named `assemble_9`. It connects with a
  thread lashing at the gooseneck; README step 7 wrongly said it "sits on the saddle" (the boom nose ends 0.36 mm aft
  of the saddle, so the saddle never carried it).
- **Cleats.** The bow pair stood 9 mm off the centreline of the foredeck, the middle pair 24 mm aft of the widest
  point, and the middle and stern pairs 3–5 mm in from the deck edge, all fore-aft. The real boat has them at the edge.

**Brief** (`review17/BRIEF.md` in the session): cleats at bow, spring and quarter stations just inside the toe rail;
mast bore 0.25 mm per side with support blockers; boom options (keep the thread lashing, name and render it, or a
printed jaw); the four-plate split with object-level filament; and an open dispute of likeness, proportions and
seaworthiness (GM, AVS, CE/CLR, trim, leak paths).

**Challenge/defend, round 1**

| Reviewer | Verdict | Corrections taken |
|---|---|---|
| GPT-6.2-sol | **NO-GO as written** | Keep blockers and a seam chamfer; widen the bore and check the socket roof bridges; give a seating gauge; old prints: clear the column with a 2 mm bit by hand, not past the socket floor. Make the lashing bear on the saddle. Verify colour per object *and* per part after re-slicing. Its own cleat pose (76, ±16.2) collides with the toe rail and was not used |
| Opus 5.5 | **GO with corrections** | Home means the shroud feet on the chainplate blocks and the tabs 0.2 mm above the pocket floors (README said 0.5). Rotate the teak cut-out with each cleat (5.9 mm² of white wedges at the bow otherwise). The lashing must be tight; the saddle only stops the turns sliding. Prove a v7n upper mates with a printed v7m lower. Glue the rudder-tube seam ring and bubble-test it. Add a wind table to 3 m/s; state the deliberate proportion changes |
| Grok 4.7 | **GO** | Gauge 19.8 mm; drill with 2 mm only (the D opening is 2.91 mm wide). The author's cleat poses are right. Name boom hole 4 from aft as the mainsheet. The rudder-tube mouth wets only at 155–159° of heel, not 65–70°. A CE lead of 2–7 % LWL is normal. Don't restyle her toward true scale: the 55.5 mm draft and 81 % rig are why she stands up |

**Decisions (v7n)**
- **Plates:** one Bambu Studio project, four plates, all sliced: 1 upper hull; 2 lower hull, fin with bulb cap, ballast
  cup, rudder; 3 mast with shroud frame, boom, furler, wheels; 4 stand and printed display sail (the old separate
  stand and display-sail projects are removed). The CLI assembles the plates; `patch3mf.py` then gives every object its
  real name, its own filament and its per-object settings, and a second CLI pass slices all plates (each plate needs
  its own wipe-tower position).
- **Mast bore:** 0.25 mm per side in both halves, a 0.45 mm per side relief 0.3 mm either side of the seam (elephant
  foot, glue squeeze-out), a 1.0 mm tube wall, and support blockers over the bore in both halves.
- **Cleats:** bow pair (75, ±15.34) turned 26°, spring pair at the widest point (−6, ±29.54), quarter pair (−80, ±26.06)
  turned 8° (pre-scale coordinates), each 0.42–0.44 mm inside the toe rail; the teak cut-out is the flange outline +
  0.1 mm, rotated with the cleat.
- **Boom:** keep the thread lashing (a printed jaw would bind on the D-section mast). It is named, rendered in a
  close-up with a preview thread, and the rigging sheet numbers the five holes from aft.
- **Not changed:** helm balance (CE 4 mm ahead of CLR with the full sail; Opus reads the same numbers as mild weather
  helm, Grok as normal), the deliberate draft and rig height, and the hull outside the mast socket.

**Bugs found on the way, fixed and gated**
- The first v7n build exported an **empty lower hull**. The seam-local relief cutter, batched with the other bores,
  made the exact boolean solver return empty colour bands. The relief is now cut after the colour split, and the build
  stops if any half or exported part is empty.
- `gcode_mass.py` assigned the first object of plate 2 to tool 1 because its tool regex missed the indented `T1` in
  the start G-code. Fixed (`^\s*T(\d+)\s*$`); totals were unchanged, and fin and cup now read 100 % blue.

**As built (v7n), checked on the G-code**
- **Colour:** every object has its object-level filament in the re-sliced project; per-object G-code: fin cap and
  ballast cup 100 % blue, stand 100 % navy.
- **Mast bore:** the only material inside either bore is a loose first-layer strand at z 0.2 (21.8 mm on plate 1,
  23.3 mm on plate 2); no column (`support_probe.json`). Every bore layer is 4.25 × 3.11 mm against a 3.72 × 2.59 mm
  heel: 0.26 mm per side (`mast_fit_v7n.txt`).
- **Seating gauge:** collar top (z 23.2) to saddle top (z 43.0) is 19.8 mm with the heel 0.3 mm above the socket
  floor, 19.5 mm with it on the floor. Over about 20.3 mm means something blocks the heel. Under the socket floor is the
  solid mast step, 8.7 mm down to the hull skin, so a drill that slightly overshoots does no harm.
- **Compatibility:** v7m and v7n hulls were ray-cast every 0.1 mm (`column_compat.json`). All lower parts, and the
  upper below z 6.5, are identical outside the mast zone (x 19–28, |y| < 4); Lower_ink differs in 22 of 128,630
  columns by ≤ 0.07 mm (re-meshing). A v7n upper mates with a printed v7m lower unless they are already glued.
- **Unchanged parts:** Mast, Shrouds, Boom, Furler, Rudder, Fin_cap, Ballast_cup and both wheels are byte-identical to
  v7m. Joint fits on the toolpaths are identical to v7m (`fits_gcode_v7n.json`).
- **Rudder tube:** a continuous wall from the hull skin to the cockpit sole, with one local 0.45–0.5 mm thin spot at
  z −1.1, just below the waterline (`probe17.json`); hence the glued seam ring and the mandatory bubble test.
- **Names:** transom 17 of 17 layers, bow 19 of 19, `transom_gates.py` PASS.
- **Mass and float:** 50.1 g of PLA sails (+1.8 g extras), lead 12.0 g = 75 balls, all-up 63.9 g; GM 16.0 mm,
  AVS 132°, trim 0.08° bow down, deck edge immerses at 31°.
- **Print:** plates 1–4 take 7 h 08, 2 h 48, 0 h 51 and 1 h 12 (totals as Bambu Studio shows them); the boat is
  10 h 47 and 181 g of filament for 51.7 g of parts.

**Challenge/defend, round 2 (as built)**

| Reviewer | Verdict | Notes |
|---|---|---|
| GPT-6.2-sol | **NO-GO as documented** | Blocking: the lashing preview ran from the boom top down to the turns on the saddle, so a load on the boom nose slackens it. The legs must leave from the underside of the boom, with a stopper above. Also: give the gauge as 19.5–19.8 mm; give drill stops from a named face; a glued hull cannot take an upper-only reprint; one wind limit everywhere; no sail above 3 m/s; separate 51.7 g of parts from 181 g of filament; make the bubble test mandatory |
| Opus 5.5 | **GO** | Gauge 19.5 mm home, up to 19.8 fine, over ~20.3 blocked. Glued hull: stop 26.5 mm below the collar top (the seam is 20.7 mm below it). Scrape the elephant-foot lip on old sockets. Number boom holes 3 and 4 clearly (3.6 mm apart). Use Bambu's total times and list grams per plate. The views sheet still said one plate. Reprint scope: plate 1 only, unless the fin and cup came out white |
| Grok 4.7 | **GO** | Same drill depths; name hole 4 on the sail card; CE lead is 2.3 % LWL; state the 81.5 % luff (188/231). Its "masthead 240/268 = 89.5 %" mixes the sail-plan I with air draft and was not used |

**Round-2 decisions**
- **Lashing (GPT, adopted):** a stopper knot on top of hole 5, the legs down through the hole, forward **under** the
  boom nose, two tight turns round the mast on the saddle top, back under and up through the hole. The boom's moment
  balance needs an upward reaction at the nose; legs leaving the underside tighten when the nose drops, so the boom
  holds level and is drawn against the mast. The preview, the close-up and README step 7 show this.
- **Drill stops:** 5.8 mm below the seam face on a loose lower half; 26.5 mm below the collar top on a glued hull.
  GPT's and Grok's "don't break the 0.3 mm floor" was checked against the model: below the floor is solid plastic, so
  the warning was replaced with "stop there; a small overshoot does no harm".
- **Wind:** the full sail stays "only below about 1.5 m/s" everywhere (14° at 2 m/s is too close to the 31° deck edge
  in gusts); the table gains a 3 m/s column; no sail is prescribed above 3 m/s. Opus's "full main to 2 m/s" was not
  adopted.
- **Sheets:** the views sheet reads "four plates"; the rigging sheet numbers the boom holes 1–5 from aft; the PDF fit
  step names hole 4; `plate_times.py` reports Bambu's total times; README gives a per-plate table with filament and
  finished grams.
- **Reprint scope:** from v7m, plate 1 only; the fin and cup (plate 2) only if they printed white; the lower hull only if
  the halves are already glued and the owner wants the new cleats.

![Cleats on the deck plan](views/details/deck-cleats.png)

![Boom lashing at the gooseneck](views/details/gooseneck.png)

## Step 18 — the furled genoa that would not stay on the mast (v7o)

**User:** "how is head sail connected to the main mast? glue? does not seem to fit" → "no, the head sail and the mast do
not hook, maybe glued" → "okay it hooks into the sail, but not to the mast and then it will be wobbly".

**What was wrong (v7m/v7n, measured on the STLs, `review18/hook_path.py`)**
- The furler's head was an inverted-U hook over the masthead cap: a tunnel open at both sides. Nothing held it
  sideways, and the foot tab allows about ±4.7° of tilt, so the head could swing about **±18 mm**.
- Fitting it down the stay collides; only a sideways slide works.
- With the mast standing **2 mm or more** high, no pose fits at all. The user's v7m print had the slicer's support
  column in the mast socket, which held the mast about 5.8 mm high, so the hook very likely could not reach.

**Brief** (`review18/BRIEF.md`): a keyed tang on the furler head in a slot in the masthead cap, as a forestay tang
sits in a masthead crane; hull plates unchanged, only plate 3 (51 min) reprinted. Rejected: glue only (the mast goes in
vertically and the foot tab along the 16° stay, so a glued furler binds the mast, and it must come off for sailing),
a closed cup over the cap (same 16° conflict), a fork (needs a tine below the print-bed face), a cross pin (slides off
sideways like the hook).

**Challenge/defend, round 1**

| Reviewer | Verdict | Corrections taken |
|---|---|---|
| GPT-6.2-sol | **Adopt with changes** | Enter from the front; centre the cap on the slot; lead-ins on the cheek tops |
| Opus 5.5 | **Adopt with changes** | Chamfer on the tang, 0.3 mm slot lead-in; aft wall sized on whole layers; keep 0.2 mm per side; keep the furler head ≥ 0.6 mm in front of the cap so the mainsail head can still be tied through the masthead hole (knot aft, no turns over the cap); cap edge round ≤ 0.3 mm |
| Grok 4.7 | **Adopt with changes** | An open front holds the head fore-aft only by about **0.2 gf** of gravity moment: a 1.5 mm nudge or a 16° bow-down tilt walks it out. Add a **front lip** (≤ 1.2 mm below the cap top, 0.4 mm chamfer on its inner top edge); 1.0 mm cheeks; size the tang on the real layer stack (0.2 + 5 × 0.16); verify the drop path, the mast standing high, the sliced slot width and the lip bridge |

**The lip dispute.** GPT and Opus wanted an open-front slot (simpler, swing-in fitting); Grok wanted a lip. An
open-front version was built and checked first: it fits, but only gravity holds it fore-aft, and the user's complaint
was "wobbly". **Grok's lip was adopted.**

**Iterations (all built and measured)**
1. Open-front slot: cheeks 0.9 / 0.9 mm, 0.2 mm per side; front entry clear. Rejected: gravity-held only.
2. J-tang + lip, first try: lip top 1.2 mm above the slot floor, chamfers on both bottom corners of the leg. Drop-in
   clear, but a **0.7 mm** lift released it: the two chamfers formed a ramp. Rejected.
3. J-tang + lip, final: lip top 1.2 mm **below the cap top** (1.6 mm high), the leg's front-bottom chamfer removed so
   its square front locks on the lip. Built as v7o.

**As built (v7o)**
- **Mast cap:** 2.65 × 3.5 mm, z 235.0–240.6. Slot 1.5 mm wide, cheeks 1.0 / 1.0 mm, aft wall 0.8 mm, floor 2.8 mm
  below the cap top. Lip 0.6 mm thick, 1.6 mm high, 0.4 mm chamfer on its aft top edge; the slot is open forward above
  it, with a 0.3 mm lead-in on the cheek tops. The masthead tie hole moves down 1.4 mm (z 236.4) to stay under the
  slot floor.
- **Furler:** the hook is replaced by a J-tang 1.0 mm thick (the print-bed face, 6 layers): a 0.85 mm leg drops
  behind the lip; the bridge over the lip joins the head 0.6 mm in front of the cap. Foot tab 4.2 mm, 3.2 mm in the
  stemhead pocket (was 2.4). Furler axis, stemhead pocket and all hull parts unchanged (STLs byte-identical to v7n).

**Evidence (`tang_fit.json`, 0.02 mm raster through the slot; `slot_gcode.json`, plate-3 toolpaths)**
- Seated: overlap 0; gaps 0.18 down, 0.20 aft, 0.22 forward to the lip; 0.25 mm each side.
- Fitting: lowered straight down from 2.0 mm above, clear at every 0.1 mm.
- Holding: no forward motion is possible until the head is lifted **1.1 mm**.
- Let go 1.8 mm up and 0.3 mm forward, gravity alone seats it on the floor against the lip (captive).
- Mast standing high: fits at 0.5–3.0 mm; the foot tab keeps 2.7 / 2.2 / 1.6 / 1.1 / 0.6 / 0.1 mm in its pocket, so
  about 2 mm is the practical limit and a seated mast is well inside it.
- As sliced: slot **1.51 mm** on every layer, cheeks 0.99 mm, aft wall 5 layers (0.84 mm), lip 4 solid bridge layers
  over the 1.5 mm gap, slot open above the lip; tang 6 layers (1.0 mm), leg 0.86 mm.
- Mass: mast 2.37 → 2.38 g, furler 1.53 → 1.49 g; lead, GM and trim unchanged. Plates 1, 2 and 4 slice exactly as in
  v7n (joint fits on the toolpaths identical); names PASS; fin and cup 100 % blue.

**Challenge/defend, round 2 (as built)**

| Reviewer | Verdict | Notes |
|---|---|---|
| GPT-6.2-sol | **Adopt** | No geometry or slicer change. Keep the 0.5 mm total side play (not a press fit). The README must say lift the head *vertically*: pulling along the stay moves the tang ~0.48 mm aft into 0.20 mm of clearance and can jam it |
| Opus 5.5 | **Adopt as built** | Re-ran the G-code check independently (same numbers). The lip answers "wobbly". Seat the mast fully (≤ 1 mm high) before fitting; if the leg binds, one file stroke on the lip's aft face |
| Grok 4.7 | **Adopt** | No change. The square lock face sits below the 45° chamfer, so the leg cannot cam out. Removal needs 1.1 mm of lift, not 1.6. Don't tighten the end gaps or deepen the lip; treat +2.0 mm as the mast-height limit |

**Round-2 decisions:** no geometry change. README Assembly step 8 rewritten: seat the mast, tie the sail head first
(knot aft), foot tab into the pocket, lower the head straight down from about 1.5 mm; to remove, lift straight up
about 1.5 mm (at least 1.1), then forward. Upgrade: reprint plate 3 only.

![The furler's head tang in the masthead slot: seated, lifted, removed](views/details/masthead-joint.png)

## Step 19 — can it be assembled as printed? (v7o rev 19)

**Owner:** "I printed the previous version of a sail and I cannot attach to the mast — validate that it is possible
to assemble the model as they are printed as separate parts." The print was v7m: a U-hook furler, and a lower hull
whose blind mast socket the slicer had filled with a support column.

**Method**
- `scripts/review19/assembly.py` (Blender, headless) moves every printed part along its README assembly path in
  0.05 mm steps and tests for overlap with the parts already fitted. It runs at the nominal size (grow 0) and with
  every part grown by 0.1 mm (allowing for print swell). It also checks the sail tie points against the holes and the
  spreader roots, and runs the furler paths at several mast heights. `ASM_RIG_TAG` loads the rig from another version
  (the v7o rig on the v7m hull).
- `support_pockets.py` reads the sliced G-code and finds support inside blind holes and where a mating part goes;
  `pockets_gcode.py` measures the chainplate and stemhead pockets as printed.

**Results (`data/assembly_v7o.json`, `assembly_v7m.json`, `assembly_v7m_rig_v7o.json`)**
- Hull halves on their lugs, fin, ballast cup, rudder, wheels, and the mast with its shroud frame: all free along
  their paths at grow 0. At grow 0.1 the fin and the cup touch only at the final 0.05 mm step: that is the designed
  shoulder and glue plane.
- Boom and display sail: no overlap where they sit. The masthead hole and all 5 boom holes go right through. The sail
  luff loops have at least 1.54 mm of room and none fall at a spreader root.
- **v7m furler (what you printed):** the tab depth in the stemhead pocket depends on how high the mast stands:

  | Mast above its seat, mm | 0 | 1 | 1.5 | 2 | 3 | 5.8 (the support column) |
  |---|---|---|---|---|---|---|
  | Foot tab in its pocket, mm | 2.40 | 1.44 | 0.96 | 0.48 | −0.48 | **−3.17** |

  With the mast held 5.8 mm high, the tab ends 3.2 mm *above* its pocket, so the furler cannot be attached. Even
  fully seated, the U-hook stops fore-aft (±0.4 mm) but **nothing stops it sideways**: the wobble you saw.
- **v7o furler:** all fitting and removal paths are free at mast heights 0, 1 and 2 mm. Seated, the tab is 3.2 mm
  deep, and the head moves no more than 0.22 mm fore-aft and 0.26 mm sideways.
- **v7o rig on a v7m hull:** free at grow 0 and 0.1 (same mast heel), once the socket is cleared.

**Defect found and fixed: support in the lug holes.** The delivered v7o 3MF filled all 4 lug holes in **both** hull
halves with support up to bed z 3.24 mm, and the 2 mm pins go 3.25 mm deep, so the halves would not close on their
pins. `plate_v7.py` now also blocks support over the 4 lugs and the rudder bore in each half (12 blockers in all,
previously 2). After the re-slice only a first-layer strand (z 0.2) is left at the mouths, which Assembly step 1
already picks out (`data/support_mates.json`). Plate 1 now takes 7 h 08 min, plate 2 2 h 48 min; part masses are unchanged.
Pockets as printed: chainplate pocket ≥ 1.64 mm for a 1.2 mm tab, stemhead pocket ≥ 1.47 mm for a 1.1 mm tab
(`data/pockets_gcode.json`).

![Left: lug-hole section from the G-code before and after the blockers. Right: furler foot tab depth vs. mast height](views/details/assembly-check.png)

**Challenge/defend**

Round 1 (diagnosis and README): all three agreed with the diagnosis. Adopted:
- Use the mast seating gauge (19.5–19.8 mm; above 20.3 mm something blocks the heel) rather than "the heel
  bottoms out".
- Report the seated tab depth, and test the furler from a fully-out start.
- Use a drop of CA, not a turn of thread, on an old U-hook.
- Check blind cavities for support (this found the lug-hole defect).
- Add the rig order: mast → boom → sail → furler last.
- Clear the socket before upgrading.
- Mention the strands at the bore mouths.

Round 2 (as built and re-sliced):

| Reviewer | Verdict | Notes |
|---|---|---|
| GPT-6.2-sol | **Agree** for the re-slice | Blocking only until the repository's 3MF is replaced by the re-sliced one with 12 blockers. Done in this commit |
| Opus 5.5 | **Agree**, nothing blocking | Lug holes clear; pockets ≥ 0.18/0.22 mm per side; plate 3 alone upgrades a v7m. Asked for "keep the foot pressed into its pocket" (added to step 8); the rudder-bore samples are confirmed by the step 4 dry fit |
| Grok 4.7 | **Agree**, nothing blocking | Re-read the G-code: rudder and mast bores only z 0.2, forward lugs empty; the lower-lug samples at z 4.2 lie past the 3.5 mm hole depth. The 0.01 mm minimum is the entry, not a mid-path pop-out |

**Decisions:** no geometry change. Support blockers over the lugs and the rudder bore; the 3MF is re-sliced.
README changes:
- Step 1: strands, and drill the lug holes on older prints (Ø2 mm, 3.5 mm deep).
- Step 8: keep the foot pressed into its pocket.
- Upgrade path: clear the socket, then reprint plate 3.
- Joint table rows for the chainplate and stemhead tabs.

## Step 20 — does her weight bend the stand, and how does she sit on it? (stand v7p)

**Owner:** "consider the weight of the model — everything is printed with PLA, then the model on the stand bends it
down with weight? If you change the stand, still keep it light and minimalistic design", then "besides weight consider
how the model will physically stand on the stand, maybe the forking part of the stand should have a dip".

**Findings on the v7o stand**
- The neck-only beam check (σ = M·c/I − W/A per print layer) passed easily (SF 10.6), but it ignored the base.
  A 3D finite-element model of the whole stand (`scripts/review20/stand_fe.py`) is the real check. It uses 8-node
  bricks with incompatible modes, 3 layers through the 1.4 mm base, a 1.05 mm solid shell over a 15 % core at 5 %
  stiffness and E 2300 MPa. The stand stands loose on a table with one-sided contact, and the boat sits on the actual
  pad cells as a rigid body through compression-only springs.
- Result: at 68 g she pitched **3.02° bow-down**. The base acted as a cantilever from the neck root forward to the
  table under her centre of gravity, and its rear peeled 0.9 mm off the table. The first FE gave 1.84°, but it was
  unconverged (26-iteration contact cap, pads pulling on the hull); the rewrite iterates both contact sets to
  convergence.
- Creep: printed PLA keeps about 0.56× its flexural stiffness after a week under load (Fischbach & Weinberg,
  arXiv 2302.11240). That is ×1.8 after a week and ×3 assumed long-term, so v7o would reach about 5° and 9°.
- Seating: the pads ended 5 mm ahead of the keel, so the "cradle" was 0.13 mm deep over 9.5 mm. She held to 17.5° of
  forward tilt, but her centre of gravity left the pads after 8.6 mm of slide.

**Variants** (FE, h = 1.4 mm, 68 g, bow-down pitch)

| Stand | Pitch | Decision |
|---|---|---|
| v7o | 3.02° | replaced |
| v7p, no spine (dip, neck 6.5 mm) | 2.54° | base still peels |
| 4 mm spine to x −10 | 1.45° | — |
| 4 mm spine, tapered to +10 | 1.23° | — |
| **Spine A**: 4 mm high, full height to x −4, cosine taper to +10, 0.68 cm³ | **0.92°** | **built** |
| Spine B, 6 mm | 0.95° | no better |
| Spine A, solid core | 0.77° | rejected: +1.4 g for 16 % |
| Glued to the table (floor) | 0.68° | — |

At h = 0.7 spine A plateaus at 0.92–1.04°. Its contact set cycles between neighbouring pad nodes there (a residual of
about 3.5 W in alternating table reactions) and never formally converges, so 1.0° is reported, with the band.

**Round 1** (`scripts/review20/BRIEF.md`, GPT-6.2-sol, Opus 5.5, Grok 4.7): all three kept the dip to +25 mm and the
6.5 mm neck. They rejected a lip at the pad tips (it would block the bulb on lift-off) and preferred a spine to a
2.1 mm base. Opus would skip a pre-tilt unless long-term droop passed about 1.5°. Targets: GPT ≤ 1.5° long-term at
69 g and ≤ 2° at 89 g; Opus ≤ 1.5° long-term at 68 g; Grok ≤ 1° after a week. Their shared blocker was the
unconverged first FE, which was rewritten. Grok's "the spine doubles I" was wrong: by the parallel-axis effect it
raises the base's I about 15×.

**Built (v7p)**
- The dip: the pads run to 25 mm ahead of the keel (59 mm long). Slope 5.37° at rest; she must rise 0.97 mm to slide
  12 mm forward; she holds to 21.3° of forward tilt; a 0.24 N push starts her. Her centre of gravity stays over the
  pads for 27 mm.
- Spine A. Neck 8.0 × 5.6 at the root (rear face 1.5 mm further aft), 6.5 mm thick in the lean.
- A **1.0° nose-up pre-tilt** about her centre of gravity, so she is level under load on day one, about 0.8°
  bow-down after a week and about 2.0° in the ×3 case.
- Size 98.0 × 63.8 × 56.5 mm. Volume 10.91 cm³ (base 6.59, neck 2.48, head 1.43, spine 0.68). Sliced 11.87 g
  finished (v7o 10.61 g), 14.85 g with supports. The supports grew from 1.69 to 2.98 g because the longer head
  underside grew from 195 to 288 mm².
- Lift-off: the first run with the pre-tilt pinched the rudder against the neck at the end of the 29 mm slide
  (0.14 mm). The audit now reports the closest point: rudder (−49.56, −0.4, −23.28) against neck (−48.58, −0.32,
  −24.37). The slide is now 27 mm (`STAND_SLIDE`), and the bulb still clears the fork: 827,173 vertex checks, no
  contact, rudder 1.47 mm.
- The lift-off audit's single-ray inside test gave 2 false hits in the empty slot. It is now a majority of 3 rays,
  confirmed with 5 rays (`scripts/review20/inside_check.py`).
- `stand_strength.py` now starts the neck beam at the top of the spine; the spine had produced nonsense rotations.
  Results: 0.83 MPa, SF 18, 0.32° elastic at 68 g; 1.09 MPa, SF 13.7 with the cup full (89 g).
- Tipping is now 26.4–30.3° at minimum across the cases, with her centre of gravity 27.3–31.7 mm inside both pad ends
  (v7o 8.6 mm). Clearances: fin to slot 0.40, bulb to neck 4.0, bulb to base 8.0, rudder at rest 19.3, fin trailing
  edge to the stop 0.40 mm.
- The plate 4 re-slice takes 1 h 20 min (was 1 h 12 min). Plates 1–3 are unchanged.

![The stand alone: spine, neck and the longer fork pads](views/stand/3-stand-alone.png)

**Round 2** (`scripts/review20/BRIEF2.md`, on the built stand and its numbers):

| Reviewer | Verdict | Notes |
|---|---|---|
| GPT-6.2-sol | **Accept** | Keep 1.0°: 1.5° would cut the rudder's lift-off gap from 1.47 to about 0.9 mm to offset creep nobody has measured. Keep the +25 mm tips and the 3 / 27 mm path; don't cut the +1.26 g. The fine-mesh contact has not converged, so run one 7-day test (69.4 g, pass ≤ 1° bow-down at day 7) before calling the droop verified |
| Opus 5.5 | **Accept**, no blocker | 0.9 mm is too tight for a hand-guided slide, so keep 1.0°. Another FE run will not change the decision (the h = 0.7 chatter is the thin base on the table). Print it and measure it: 68 g, 0 h / 24 h / 7 days, pass ≤ 1.0°, fail > 1.5°; that also tests the ×1.8 creep factor. Write 27 mm, not 29 (0.14 mm rudder pinch). Don't trim the base: the furler case is already down to 26.4° of tipping |
| Grok 4.7 | **Accept**, ship it | 1.5° would sit 0.5° nose-up on day one and cut the rudder gap. A spine ending at x −10 leaves 1.45°, which the pre-tilt would no longer level, so keep spine A |

**Decisions:** build v7p as above.
- The README stand section has the new size, dip, spine, pre-tilt, FE droop, creep and heat advice, the 27 mm slide,
  the new masses and the 7-day droop test. The test reads the level top edge of the blue with a ruler instead of
  Opus's phone inclinometer, because a phone laid on her would bend the stand. It is done at her 68 g display trim.
- Rebuild step 7 lists the spine and pre-tilt variables.
- The droop figures stay "calculated" until the 7-day test has been done on a print.

## Step 21 — a black propeller that spins (v7q)

**Owner:** "shall we add a propeller to the boat as well? it can be black, can be simple and rotating".

**Brief** (`scripts/review21/BRIEF.md`): the 2001 Sun Odyssey 43 had a Yanmar 4JH3E on a **shaft**, not a saildrive.
A saildrive leg aft of the keel (x −30 to −45) would also sit in the stand's fork on the 27 mm lift-off slide, so the
model gets a shaft, a strut and an 8 mm three-blade prop just ahead of the rudder. The draft put the shaft, web and
boss into `Lower_blue`, with 0.6 mm blades, a Ø1.95 mm bore in a Ø3.5 mm boss, and a 10 mm filament axle.

**Round 1** (GPT-6.2-sol, Opus 5.5, Grok 4.7; all accept-with-changes):

| Point | Raised by | Decision |
|---|---|---|
| A strut in `Lower_blue` changes plate 2; her lower hull is already printed, maybe glued | GPT, Opus | **Adopted:** a separate black strut, printed on a 0.6 × 2.4 × 14.5 mm saddle pad shaped to the hull bottom (max gap 0.11 mm), epoxied on. Plates 1–4 stay byte-identical |
| 0.6 mm blades slice as one line and snap | Opus, Grok | **Adopted:** 0.9 mm horizontal blade thickness, R_IN 1.7, elliptical tip down to 0.45 mm. The G-code has an outer wall on every blade layer up to 2.6 mm |
| Ø3.5 boss / Ø1.95 bore: 0.78 mm wall, won't take the filament | Grok | **Adopted in part:** boss Ø4.0, blind bore Ø2.0 × 4.8 mm as a truncated teardrop with its roof away from the bed (it prints lying down); ream with Ø1.8 if tight. Prop bore Ø2.2 (vertical hole), hub Ø4.0. Grok's Ø5.0 boss was not needed for a 1.1 mm wall |
| The axle stack does not close (4.5 + 0.4 + 3.0 + 1.9 = 9.8 on 10.0) | all three | **Adopted, differently:** keep 10.0 mm and change the bores: 4.8 in the boss + 3.0 hub + 0.4 end play + 1.8 into a 2.2 mm-deep spinner bore (0.4 mm margin). GPT's 9.6 mm cut and Grok's 13 mm axle with a 0.8 mm spacer are not needed |
| Paper spacer: one sheet is 0.1 mm, not 0.4 | Opus, Grok | **Adopted:** four sheets or a business card |
| Print it navy, not a 5th filament | Opus | **Defended:** the owner asked for black. Plate 5 is one colour (filament 5 `#1E1E1E`), so no purge or prime tower; the README says to map it to navy at send time if the AMS has only four slots |
| Ship the props as a separate single-spool job | GPT | **Defended:** rev 17 asked for every part in one 3MF, so it is plate 5 of the same project, which is a single-spool job anyway |
| Heat-stake both axle ends | Grok | **Defended:** a hot tip next to a 3.8 mm spinner and a 0.4 mm play gap is more likely to weld the prop than epoxy is |
| Don't lock the prop: drag | Grok | **Adopted** in the README: free-spinning, and optional for sailing |

**Built (v7q)**, `scripts/prop_v7.py`:
- Propeller Ø8.0 mm, three helicoidal blades, pitch 21 mm, hub Ø4.0 × 3.0 mm, bore Ø2.2. Spinner cap Ø3.8 × 3.0 mm
  with a Ø1.85 × 2.2 mm bore. The axis rises 10° forward; the hub's forward face is at (−67.6, 0, −10.55).
- Strut: boss Ø4.0 tapering into a teardrop strut, a 0.9 mm fairing web forward to x −55, the saddle pad from
  x −66.8 to −52.3. No strut vertex lies above the hull skin.
- Clearances: blade tips to hull 1.36 mm; spinner to rudder 1.47 mm; prop to rudder 4.06 mm centred, 1.47 / 1.88 mm
  at ±20° and 1.74 / 2.36 mm at ±35°; strut to rudder 6.8 mm.
- Bed contact: strut 34.7 mm² (6.7 mm tall), prop 11.2 mm² (3.0), cap 6.2 mm² (3.0). Volumes 104 / 37.8 / 21 mm³.
- Plate 5: strut, two props, two caps, 2 min 44 s (9 min 46 s with heating), 0.26 g black; 0.19 g goes on board.
  Nothing is laid inside the prop or spinner bores (G-code).
- Stand: the prop is 13.1 mm from the stand at rest and 1.90 mm at the closest point of the lift-off path (end of the
  27 mm slide); 0 hits in 998,568 vertex checks. The stand is byte-identical to v7p.
- Float: lead 75 → 74 balls (11.8 g), all-up 63.94 g, trim 0.08° → 0.04° bow-down, GM 15.97 → 15.90 mm, GZmax
  10.89 → 10.79 mm, AVS 132.2° → 131.9°.

**Bugs found on the way**
- The first chain run silently used the old four-plate layout: `plate_v7.py` had failed, but Blender exits 0 after a
  Python traceback. `run_chain.sh` now stops unless `plate.log` contains `PLATE OK`.
- Exporting to float32 STL welded near-coincident boolean vertices, so `Prop_strut-bed` came out with 6 non-manifold
  edges although the Blender mesh was clean. The script now welds (2e-4 mm) and triangulates before export, then
  re-imports every STL it wrote and fails on any non-manifold edge.
- One blade's union failed where its face was coplanar with the hub face at z = 0; a 0.0137 rad offset fixes it.
- The stand's pre-tilt pivots about the boat's centre of gravity, so the prop's 0.15 mm G shift moved the stand by
  about 0.01 mm. `STAND_PIVOT` pins the v7p pivot; the stand STL stays byte-identical and needs no reprint, while
  the audit uses v7q's real mass and G (minimum tipping 30.2° → 30.1°).

![Propeller: side, three-quarter, from aft and plate 5](views/details/propeller.png)

**Round 2** (`scripts/review21/BRIEF2.md`, on the renders and numbers):

| Reviewer | Verdict | Notes |
|---|---|---|
| GPT-6.2-sol | **Accept-with-changes**, no geometry change | Dry-fit one printed set: hub spins on real filament, spinner grips; measured 0.4 mm shim; 360° at both ends of the travel; spinner survives a gentle tug |
| Opus 5.5 | **Accept**, one change | The strut is placed by hand and the clearances need it within about ±0.5 mm. Asked for a 0.4 mm alignment spine on the saddle, a stated gauge, a thin glue film and a spin check at full rudder lock before the glue cures. Optional: cure the axle before the prop goes on, glue inside the spinner only |
| Grok 4.7 | **Accept-with-changes**, no geometry change | Ream the boss bore Ø1.8 (the lying teardrop prints tight; wall 1.1 mm). Epoxy, not CA, on the pad and the spinner; keep the spacer in until it skins |

**Decisions:** no geometry change; Assembly step 10 in the README takes every assembly point.
- **Opus's spine is defended:** a spine needs a matching groove in the hull, which means reprinting the lower hull,
  and without a groove it lifts the pad. Instead, the strut sits on the sight line between the fin's trailing edge
  and the rudder's leading edge, and a **Ø1.5 mm drill shank** between the spinner tip and the rudder sets it fore
  and aft (designed gap 1.47 mm; the pad's forward end is then 152 mm from the bow tip). The spin check at full lock
  both ways catches any yaw before the epoxy cures.
- GPT's fit check, Grok's ream and epoxy, and Opus's cure-the-axle-first order are all in the step.
- The prop's spin and fit stay "calculated" until a printed set has been assembled.

## Step 22 — one-piece print-in-place propeller (v7r)

User: "do you think we can print the propeller as one piece?" Yes: the propeller now prints **on its own captive pin**,
so the filament axle, the spinner cap and the 0.4 mm spacer are gone and one glue joint (pin into strut) is left.

**Round 1** (`scripts/review22/BRIEF.md`): Proposal A, a print-in-place rotor on a captive pin, printed aft face down
with the strut unchanged; Proposal B, strut plus propeller plus pin all in one piece.

| Reviewer | Verdict | Main points |
|---|---|---|
| GPT-6.2-sol | Modify A, reject B | Print the two units with two different gaps |
| Opus 5.5 | Modify A, reject B | Ø4.4 hub with a Ø3.0 counterbore for the head; at least 1 mm plain neck as a glue barrier |
| Grok 4.7 | Modify A, reject B | Breakaway ties to hold the rotor still while printing; Ø4.8 hub flange |

All three rejected B. A single print needs the strut's saddle pad on the bed while the propeller stands vertical, which needs supports, and any glue mistake ruins the whole part.

**Adopted** (the points the reviewers agreed on):
- Pin Ø1.2 mm in a Ø1.8 mm bore (0.30 mm radial gap). Cone gaps 0.30 mm normal to the surface (0.42 mm along the axis).
- A head ("prop nut") in a counterbore in the hub's aft face.
- A 0.6 mm (now 0.7 mm) first-layer relief.
- The stub flare starts 0.3 mm above the hub.
- Hull and rudder clearances re-checked in every play and tilt position.
- Spin check before the glue cures. Two units on plate 5, plus the old three-part kit as a fallback.

**My addition:**
- A Ø1.9 mm collar on the pin, larger than the Ø1.8 mm rotor bore, so the unit stays together before it is glued.
- The pin's Ø1.7 mm stub bottoms in the strut's 4.8 mm bore and sets the 0.2 mm hub-to-boss gap.

**Defended:**
- **Grok's breakaway ties:** they would leave nubs in the bearing gap. The bore guides the rotor, so it can lean only about 0.3 mm over 3 mm while printing.
- **Grok's Ø4.8 flange:** not needed; the wall is wide enough.
- **Opus's 1 mm plain neck:** it would move the propeller aft or change the strut. The collar dams the glue instead, plus the glue instruction.
- **GPT's two gap variants:** the majority chose 0.30 mm, so both units are identical.

**Bug found by reading the G-code:**
- First build: `gcode_gap.py` (a new script) parses plate 5's G1/G2/G3 moves and gets each bead's width from the extrusion. It found that the rotor's inner walls print undersize: counterbore 1.43 mm radius instead of 1.50 mm, bore 0.87 mm instead of 0.90 mm.
- The narrowest free gap between beads was therefore **0.229 mm** at z 0.52, round the head.
- Fix: head Ø2.4 → Ø2.3 and counterbore Ø3.0 → Ø3.1 (0.40 mm designed radial gap there). The hub grew Ø4.4 → Ø4.6, so the wall at the counterbore is 0.75 mm.

**Results (v7r):**
- Sliced bead-edge gaps by height:

  | z (mm) | 0.20 | 0.36 | 0.52 | 0.68 | 0.84 | 1.00 | 1.16 | 1.32 and up |
  |---|---|---|---|---|---|---|---|---|
  | Gap (mm) | 0.66 | 0.35 | 0.32 | 0.37 | 0.36 | 0.39 | 0.36 | 0.265–0.268 (bore, 0.30 designed) |

  The pin is laid down on all 18 layers of both units (`data/unit_gcode.json`).
- End play 0.42 mm aft and 0.19 mm forward. Tilt ±5.75° (pivot 0.75 mm above the aft face).
- Worst case over 36 rotor angles × {nominal, fully aft, 4 tilts} × rudder 0/±20/±35°:
  - hull 2.08 mm (v7q 1.36 mm);
  - rudder 3.00 mm (v7q 1.47 mm, spinner).

  The gauge between the prop nut and the rudder's leading edge along the shaft is now 5.15 mm (a Ø5 mm drill shank).
- Unit: 5,488 faces, 63.7 mm³, manifold as written and re-imported. Bed contact 11.1 mm², 8.0 mm tall.
- Plate 5: strut, two units, kit propeller and kit cap. 3 min 39 s (10 min 41 s with heating), 0.34 g black; 0.20 g goes on board.
- Stand: byte-identical. The propeller is 13.1 mm from the stand at rest and 1.90 mm at the closest point of the lift-off path.
- Float: unchanged. 74 balls, 63.95 g, trim 0.04° bow-down, GM 15.9 mm.

**Round 2** (`scripts/review22/ROUND2.md`, on the sliced gaps and renders):

| Reviewer | Verdict | Notes |
|---|---|---|
| GPT-6.2-sol | **Accept** | Keep the Ø1.8 bore; 0.264 mm is a reasonable start on a P2S. The 8 mm propeller is 0.53 m at 1:66 (my brief said 1.2 m by mistake). Glue the stub tip only; check 360° at both stops after cure |
| Opus 5.5 | **Accept** | Vertical walls fuse only from blobs or seams, not from sag; 0.25–0.3 mm is fine there, and the overhangs now print at 0.32–0.39 mm. Suggested seam position "Back" |
| Grok 4.7 | **Accept** after a defense | Said the Ø1.9 collar may wedge in the Ø2.0 bore and stop the stub short; asked for a Ø2.2 ream |

**Decisions:** no geometry change.
- **Grok's Ø2.2 ream is defended** (Grok accepted):
  - The collar is part of the fixed pin, not the bearing. A snug collar is a press fit and does not touch the rotor's gaps.
  - If the stub stops 0.1–0.2 mm short, the hub sits 0.3–0.4 mm off the boss, which is only cosmetic.
  - A Ø2.2 ream would leave the Ø1.7 stub 0.25 mm loose per side, and the propeller axis could cock by up to about 3°.
- **Opus's seam setting is not used:** every closed loop has its own seam, including the bore wall, so the setting cannot keep the seam off the bore.
- **Glue instruction:** a thin epoxy film on the front 2 mm of the pin only, not on the collar and not in the bore. Push home; 0.2–0.4 mm off the strut is fine. Spin it while the epoxy skins over, then 360° at both stops after it cures.
- Whether it frees and spins stays "calculated" until a printed unit has been freed. The spare unit and the three-part kit are the fallback.

![Propeller: fitted, and the one-piece unit as printed and in half section](views/details/propeller.png)

## Step 23 — a rig that goes together by hand (v7s)

**Owner's report on the printed v7r rig:**
- The genoa's hook did not really hook into the masthead.
- The main was very hard to glue to the mast, and so was the boom.
- The furled genoa was so thin and small that it was hard to print and fragile.

**Asked for:** guide marks on the mast, and an easy, straightforward assembly. Plan it, challenge the plan with several models, then build it.

**Round 1** (`scripts/review23/BRIEF.md`): GPT-6.2-sol, Opus 5.5 and Grok 4.7 each challenged the concept independently. Merged plan: `scripts/review23/PLAN.md`.

**Plan challenge:**
- GPT showed that "lift straight up" drives the foot tab sideways into its 16° pocket: 1.1 mm across the pocket axis against 0.2 mm of clearance. Removal is therefore head-up-the-pin, with the foot following along the stay.
- GPT also asked for a sweep of the real fit path at nominal and +0.3 mm mast height.

**Built (v7s); hull, keel, rudder, wheels, propeller and stand are unchanged:**
- **Masthead:**
  - The slot, lip and J-tang are gone. The cap is a plain block with two D-pins (Ø1.4, flat on the mast's aft print face, 0.3 mm tip chamfer).
  - The **tall port pin** (8 mm above the cap) carries the furler. The **short starboard pin** (5 mm) carries the printed display main.
  - Why two pins: the furler and the display sail print on opposite faces, so their eye centres cannot share one y.
  - The Ø0.84 paper-sail head-tie hole stays 4.2 mm under the cap. Ray-cast at ±0.2 mm, it is clear.
- **Furler:**
  - Thickened to a 2.6–3.0 mm print height and 2.8 mm at the head.
  - An arm over the cap ends in a round Ø1.8 teardrop eye. The foot tab sets the height: it bottoms in the stemhead pocket with 0.1 mm to the floor.
  - Fit path, swept in 0.1 mm steps: the head slides down the pin while the foot slides 3.9 mm down the stay, with a 0.22–0.29° turn and an eye x-drift of 0.0.
  - Overlap is zero at every step. Pin engagement is 6.2 mm at the start of the drop and ≥ 2.1 mm when seated.
  - Furler mass: 2.0 g (v7r 1.5 g).
- **Gooseneck:**
  - The thread lashing is replaced by a **snap jaw** on the boom nose, which clicks onto a round Ø2.54 neck on the mast between the saddle and a new upper collar.
  - Vertical play 0.55 mm; swing ±45° with no overlaps.
- **Marks:**
  - A navy **home bar** on the mast's aft face. Its lower edge meets the deck collar top when the mast is seated, and it replaces the ruler gauge.
  - Navy luff ticks at z 75, 125 and 190 for tape wraps.
  - Dimples beside clew holes 1–3 (1, 2 and 3 dots).
- **Display main:**
  - A 3 mm head board with an eye block drops over the starboard pin. The luff holes are gone; tack and clew holes stay.
  - Overlap with the Mast, Furler and Shrouds STLs: 0.0 mm³. Mass 4.7 g.
- **Paper sails:**
  - Head as before (masthead hole, or above the upper spreader).
  - Tack: one tie to boom hole 5.
  - Luff: tape at the navy ticks instead of thread loops (template updated).

**G-code gate (failed, then fixed):**
- The first jaw had 0.6 mm tapered tips. Arachne laid them as a single centre line and dropped the tips. The printed mouth was about 2.7 mm, wider than the 2.54 mm neck, so the boom would never snap on.
- Fix: uniform 0.9 mm arms (two full 0.45 walls right to the tip), round tip caps as the lead-in, and a 2.34 mm mouth.
- Re-sliced, the printed throat is 2.36–2.39 mm on every layer (2.55 on the first layer because of elephant-foot compensation), about 0.08 mm of snap per side (`views/details/gooseneck-jaw-gcode.png`).

**Round 2** (`scripts/review23/BRIEF-round2.md`, `ROUND2.md`, on the built v7s with numbers and renders):

| Reviewer | Verdict | Findings |
|---|---|---|
| GPT-6.2-sol | **No-go** → fixed | With the mast and main 0.30 mm high, the furler eye hit the main's eye 0.05 mm before seating (nominal gap 0.20 mm). Raise the furler eye 0.4 mm. The main must go on before the furler |
| Opus 5.5 | **Go** | Same order dependency (the eye blocks overlap 0.6 mm in y): write it down. Lift the mast from the heel end; don't pry at the pins. Confirm the head-tie hole. Snap strain ≈ 1.3 %: right |
| Grok 4.7 | **Go** | No change. Snap ≈ 1.7 % strain is fine; Ø1.4 pin in a Ø1.8 eye is the right gap; leave the first-layer throat |

**Decisions:**
- Furler eye raised 0.4 mm, now z 242.4–244.4: 0.6 mm above the main's eye block.
- Re-check of the display main raised 0 / 0.3 / 0.5 / 0.6 mm against the seated furler (exact boolean): 0.0 mm³ every time. The fit path is still clean.
- Order written into the README, the sheet and the masthead picture: main first, furler last, off in reverse.
- Peel the mast from the heel end.
- Own finding: the dimples were counted 1/2/3 from the start-sail side, but the holes are numbered from aft. They now match: 1 dot = full (hole 1), 3 dots = start (hole 3).

**Result:**
- On-board PLA 50.19 g, all-up 64.0 g with 74 balls (11.84 g lead), GM 15.7 mm, trim 0.05° bow-down. Unchanged within 0.1 g.
- Plate 3: 53 min, 5.0 g of parts. Plate 4 (stand + display sail): 1 h 45 min.
- Whether the jaw clicks firmly and the eyes drop freely stays "calculated" until plate 3 is printed.

![Masthead: tall port pin for the furler, short starboard pin for the display main](views/details/masthead.png)

## Step 24 — transport sled (separate print)

**Asked for:** "as a separate model, design me a simple structure to transport the model — very simple and lightweight".

**Round 1** (`scripts/review24/BRIEF.md`). GPT-6.2-sol, Opus 5.5 and Grok 4.7 each answered on their own:
- **GPT:** a hull-only sled on four pads, two straps, and the rig in a separate sleeve.
- **Opus:** saddles at the turn of the bilge, one band over the coachroof, and grip the spar.
- **Grok:** saddles, one band, and the rig not on the sled.

Merged plan (`scripts/review24/PLAN.md`): the rig lies flat on a ladder floor *under* the boat, exactly as printed, with half-saddles either side of the keel and one band.

**Plan challenge:**
- **GPT (NO-GO):** the hull cages the rig only under the bulb, so add keeper straps. Also, a band from rail-height hooks would stretch 2.2×.
- **Opus (GO with fixes):** the rig is not held down anywhere else, so add retention and a tilt test. A 252 mm sled leaves the masthead pins as the bumper, so make it 255 mm with a guard rib.
- **Grok (NO-GO):** the mast does not fit with a heel block. The band hooks need raising to about z −8.

All three were adopted:
- two keeper bands round the floor, in notches under the rails;
- side and end pegs on every lane;
- a 255.6 mm sled with a 2.4 mm pin-guard rib;
- band ears raised to z −4 at x +8.

**Built** (`scripts/transport_sled.py`; boat and rig unchanged):
- **Floor:** two rails 2.0 × 4 and nine 2.0 × 3 ribs. The rig lanes are the mast plus its frame on the centreline, the furler at y +30..+34 and the boom at y −33..−31.
- **Half-saddles:** 2.0 mm thick at x +40 and x −60, with a 45° underside and a lightening window (20.5 mm bridge). The top edge is the hull bottom minus 0.2 mm over |y| 8..24, taken as the minimum across the plate thickness plus 0.3 mm on each side.
- **Gussets:** after the first renders I added 10 mm 45° fore/aft gussets along the rail at every leg against parallelogram sway (16 mm ones cost 3.7 g, so they were shortened).

**Checks** (`data/sled.json`):
- **Lowering:** from +60 mm down to a 0.1 mm gap, zero overlap with every boat part; 0.4 mm lower she sinks into the hull, so she rests on the saddles.
- **Fore/aft:** 1–2 mm of play forward, 1 mm aft.
- **Rig:** 0 mm³ against the sled and against the seated boat. The bulb is 2.89 mm above the rig. Every spar collides after a 1.6 mm shift along X or a 1.0 mm shift across Y.
- **Band:** 120 mm path, 1.35× stretch on a #33.

**Round 2** (`scripts/review24/round2/BRIEF.md`):
- **Grok:** GO.
- **Opus:** GO, but the 3 × 3 mm ear column sees about 15 MPa while the band is stretched over the horn. It was widened to 5 mm, now about 9 MPa.
- **GPT:** NO-GO, because after 1.5 mm of travel the Ø1.4 masthead pins would be what stops the mast at the guard. A rib and peg pair now catch the wide spreader on its masthead side with a 0.2 mm gap. The mast travels 0.45 mm and then stops, with the pin tips **1.05 mm** clear of the guard.
- **Confirmation:** GPT and Opus both said GO.

**Result:** one navy part, 255.6 × 94 × 69 mm, 17.8 cm³, manifold. Printed flat with no supports, it slices to **21.57 g in 1 h 23 min 54 s** (P2S, 0.16 mm, 3 walls, 15 %). It needs three #33 rubber bands. Files: `Margaret-transport.3mf`, `Margaret-transport.png`, `views/transport/`, `stl/Sled.stl`.

## Step 25 — shaft strut printed on the hull, firmer rudder stock (v7t)

**Asked for:** "on the bottom body currently it is not clear where should be the propeller, maybe we can print the shaft on the blue body? the hole for the rudder is a little bit loose".

**Proposal** (`scripts/review25/BRIEF.md`):
- **P1:** union the same strut (teardrop shaft, Ø4 boss, 0.9 web) into the blue lower hull, without the glue pad. Keep the black glue-on STL for hulls already printed.
- **P2:** make the rudder stock Ø2.3 in the Ø2.5 bore, instead of Ø2.0.

**Round 1:**
- **GPT:** P1 GO. P2 challenged: Ø2.33 printed plus a 0.08 mm wrap gives Ø2.49 in a Ø2.40–2.45 bore, which jams. Dry-fit bare, then add thin tape only.
- **Opus:** P1 GO; check the sled saddle (its ±8 mm opening clears the strut by 4 mm). P2 challenged: the Ø2.4 drill pass makes the bore 2.40, so one wrap is 55 % compression. Use Ø2.25 and make the drill pass mandatory.
- **Grok:** P1 challenged: sinking it 0.8 mm leaves 0.4 mm of wall. P2 challenged: Ø2.3 leaves 0.01 mm a side in a real Ø2.35 hole. Use Ø2.2.

**Decisions:**
- Stock **Ø2.2** (Grok's figure, inside Opus's range).
- Drill pass mandatory; tape added gradually.
- Strut sunk **0.6 mm**. Grok's wall concern was rejected: a union only adds material, so the 1.2 mm wall stays whole. The measured maximum depth into the wall is 0.589 mm.

**Built (v7t):**
- `prop_v7.py` writes `Lower_blue_strut.stl`; `plate_v7.py` uses it for plate 2 and drops the black strut from plate 5.
- `build_v7.py` adds a Ø2.2 journal from the blade root to z 9.3, stepping to the Ø2.0 slotted tip in the deck counterbore. The blade face stays flush with the stock's print face.
- The upper hull is geometrically identical (same volume and faces). Plates 3 and 4 are byte-identical.

**Checks:**
- **Clearances:** propeller to hull 2.08 mm and to rudder ≥ 3.0 mm at ±35° in every play position, unchanged.
- **Plate 2 G-code:** support extrusion identical to v7s (4059 = 4059 mm of filament). One new 0.9 mm bridge at the boss top.
- **Mass:** lower hull 15.88 → 15.99 g; plate 5 drops from 0.34 to 0.22 g.
- **Float:** still 74 lead balls, trim 0.07° bow down.
- **Rudder stock on the toolpaths:** 2.264 mm fore/aft × 2.12 mm across (13 layers). In a drilled Ø2.4 bore that leaves 0.068 mm a side fore/aft (was 0.18) and 0.14 across (was 0.22). The swept corner radius is 1.19, so it turns.
- **Stand and sled:** both audits used the larger black glue-on strut (with its pad), so they remain conservative.

**Round 2:**
- **GPT:** GO. Don't prescribe a full wrap: the swept corner leaves about 0.01 mm, so build the tape up.
- **Opus:** GO. Present tape as the expected fit; across the boat the stock is still 0.14 mm a side.
- **Grok:** GO.

The README now says: start with half a turn of thin PTFE, go up to a full turn only while the rudder still turns, and treat the tape as the normal fit.

## Step 26 — thicker deck (v7u)

Owner: "the upper body of the boat the deck seems thin and fragile check it and consider if needs to be changed".

**Measured on v7t.** `review26/thick.py` ray-casts through all four colour parts, merging each part's solid intervals so coincident colour faces don't read as gaps.
- **Deck and coachroof:** median 0.90 mm, 25th percentile 0.80; 42 % of the area is under 0.85 mm.
- **Foredeck:** 0.35 mm of white under 0.45 mm of teak, 0.8 mm in all, spanning 27 mm unsupported.
- **Aft cockpit sole:** 0.9 mm (0.45 white + 0.45 ink), spanning 41 mm.
- **Topsides:** median 0.93; the coachroof crown is 1.5–2.6 mm.
- **Estimate:** a 20 N thumb press on the foredeck plate gives about 50 MPa, close to printed PLA's strength. The owner is right.

**Proposal.**
- P1: deck 0.8 → 1.12 mm (7 layers of 0.16).
- P2: cockpit soles 0.9 → 1.12 mm.
- Rejected:
  - 0.96 mm: margin only 1.4×.
  - Under-deck beams: need support inside the hull and show through.
  - 1.2 mm: more weight high up for little gain.

**Round 1:** all three GO on P1 + P2 at 1.12.
- GPT: about 26 MPa at 20 N; press-test the unglued print.
- Opus: gates GM ≥ 12, AVS ≥ 120°, ≥ 55 balls.
- Grok: stop only if GM < 12 mm.

**Implementation.**
- **First attempt, abandoned:** setting the cavity loft's drop to 1.12 resampled every section point. That moved the lower hull's inner surfaces by 0.06–0.10 mm, which would have broken compatibility with printed v7t lowers.
- **v7u:** the loft stays at 0.8. A `deck_slab()` (everything above deck_z − 1.12, flat past the sheer) is subtracted from the cavity before the coachroof cavity is added back. The cockpit-sole keep boxes use `SOLE = 1.12`.
- **Drift check (`review26/drift.py`):** v7t → v7u surface drift is 0.000 mm on Lower_blue, Lower_white and Lower_ink, and on Upper_white below z 4.6 (seam and lip). `checks.json` is byte-identical. A v7u upper fits a v7t lower.

**Results (v7u, sliced).**
- **Thickness:** deck and roof under 0.85 mm 42 % → 3.9 %; median 1.12 mm, 25th percentile 1.12. Topsides unchanged.
- **Weight and print time:** upper hull 25.79 → 28.14 g; plate 1 7 h 08 → 7 h 11 min.
- **Ballast:** lead 74 → 59 balls (11.7 → 9.4 g).

| | v7t | v7u |
|---|---|---|
| G | −3.3 | −0.9 |
| GM | 15.7 mm | 13.2 mm |
| AVS | 131° | 123° |
| Trim | 0.07° bow down | 0.13° bow down |
| GZ 10 / 20 / 30° | 2.7 / 4.9 / 6.7 mm | 2.2 / 4.1 / 5.4 mm |

- **Full sail at 3 m/s:** 29° → 34°, past the 31° deck-edge angle. Medium sail 15°, start sail 12°.

**Round 2:** GPT, Opus and Grok all GO. All gates pass.
- GPT and Grok: the full sail is light-air only. The README limits it to about 1.5 m/s and says to reef to the medium sail above that.
- Opus: no lower-hull change was the right call.

Upgrade: reprint plate 1 only.

## Step 27 — seam ring, Windex, furler head, four colours (v7v)

Owner, in four messages:
- "can we think of the wind directors on top of the mast? I also wonder how the head sail will connect nicely to the mast on the top"
- "we need to have 4 colors max in the model, so replace the dark dark blue with black, the stand is white"
- "from experience it is very hard to align and glue together the bottom and the upper part of the boat, does not align correctly even if I put pieces of filament into the holes and apply glue on whole surface, there should be some guides that allow the bottom and the upper part to come together only in a single setting"
- "if you change the thickness of walls - do not change the overall dimensions"

**Round 1** (`review27/BRIEF.md`):
- **T1, seam ring** replacing the 4 lugs. Proposal: a thin ring glued inside the hull across the seam, located in a groove in both halves. It is pointed forward and square aft, so it fits only one way round.
- **T2, Windex** on the tall furler pin.
- **T3, furler head:** a rounder swivel head with the eye height unchanged.
- **T4, colours:** navy becomes black and the stand becomes white.

| | Round-1 position |
|---|---|
| GPT | T1–T3 GO-with-changes, T4 GO. Keep 0.15 mm per side; dry-fit before glue; a skin of at least 0.95 mm at the groove; re-check the ballast (it estimated about 51 balls, below the 55 gate). Windex skirt below the short pin tip; drop the reference tabs. Keep the Ø1.8 teardrop eye at z 242.0–244.4. |
| Opus | T1–T2 GO-with-changes, T3–T4 GO. A two-walled groove in the upper; ring 3.0 mm tall at 0.15 mm per side; gates of 55 balls and AVS ≥ 120°. Windex hub OD 3.4, its bottom at least 0.3 above the short pin. |
| Grok | GO-with-changes. 0.20 mm on the long walls; keep the ring off plate 1 (warp); Windex bore 1.9 with a flat starboard face; furler link at least 1.2 × 1.6; AVS ≥ 120°. |

Decided:
- **T1:** a ring 0.84 × 3.0 mm, 0.15 mm per side on the faces and top. The groove is **one-sided** (outer face only) in both halves, so the ring can flex and forgives shrinkage; this answers Grok's binding concern. It is white and goes on plate 1, standing on its edge with a 4 mm brim.
- **T2:** hub OD 3.5, bore 1.8, resting on the pin tip 0.3 mm above the short pin.
- **T3:** as proposed.
- **T4:** as proposed.

**Implementation (v7v).**
- **Seam ring:**
  - It runs z 0.8–3.8 (1.3 mm into each half across the 2.5 mm seam) and x −73…+77. The transverse ends are backed by 0.85 mm ribs in both halves.
  - Lower half: a vertical socket face at a skin of 0.85 mm and a 45° seat cone 0.7 deep, which needs no support. Upper half: an open 1.6 mm step; the seam land stops the halves.
  - The 4 lugs, their bosses and their support blockers are gone.
- **Windex:** black, three copies on plate 5 (0.05 g each), printed upside down.
- **Furler head:** a slim swivel link and a round eye ring on the same pin, at the same eye height.
- **Colours:** AMS 1 white `#F6F5EE`, 2 blue `#15499D`, 3 black `#1E1E1E`, 4 teak `#BF8A54`. This covers the model, the display-sail marks, the paper PDF, the renders, the sheets and both 3MFs. The stand is re-sliced white and the sled black.

**Bugs found on the way.**
1. **Non-manifold edge:** the upper fill's 45° chamfer passed exactly through the top edge of the socket cut at z 4.1. The chamfer now starts 0.05 mm above it.
2. **Brim counted as mass:** the ring's brim was being counted as onboard mass; it is now excluded.
3. **Support ledge on plate 2:** a support ledge grew under the lower seat (v7u had a long support at plate x 41–63). It was fixed by extending the seat cone; one two-layer, 9 mm strip remains in the open seam face (`review27/diag/p2_zoom.png`).
4. **Coachroof crown (an older bug):** over x −35…+27 the crown was 1.6–2.0 mm thick instead of 1.12, because the window backing solid `WinThick` ran the full beam.
   - It was found when the first v7v failed the gates: 50 balls, GM 11.8.
   - Fix: the cavity roof follows DECK (1.12 mm), and a central strip is cut out of `WinThick`, so the glazing backing is unchanged.
   - Probes read 1.12–1.16 mm; the upper loses 0.61 cm³ (0.75 g at z 22).

**Checks.**
- The ring intersects no part (0.000 mm³); face and top gaps are 0.150 mm; seat contact is 0.
- **Outer skin against v7u:** at most 0.0015 mm over 11,776 rays (owner's item 4: the overall dimensions are unchanged). The skin beside the sockets is at least 0.937 mm (gate 0.85).
- **Windex:** clears everything by 0.513 mm as it sweeps round; its centre of mass is 0.007 mm off the pin.
- **Furler:** the full fit path has zero overlap.
- **3MF:** declares exactly four PLA filaments; all five plates sliced.

**Results (sliced G-code masses).**

| | v7u | v7v | Gate |
|---|---:|---:|---|
| Onboard PLA | 52.66 g | 53.30 g | |
| Upper / lower / ring | 28.14 / 15.99 / – | 27.99 / 15.64 / 1.09 g | |
| Lead to the waterline | 59 balls (9.4 g) | 55 balls (8.8 g) | ≥ 55 |
| GM (small angle) | 13.19 mm | 12.61 mm | ≥ 12 |
| AVS | 123.1° | 121.2° | ≥ 120° |
| GZ 10 / 20 / 30° (hydro) | 2.24 / 4.09 / 5.44 mm | 2.14 / 3.89 / 5.15 mm | |
| Trim, bow-down | 0.13° | 0.17° | |
| Cockpit floods at | 130.4° | 131.1° | |
| Heel at 3 m/s, full / start sail | 34.0 / 11.8° | 35.2 / 12.3° | |
| Plate times 1 / 2 / 3 / 4 / 5 | 7h11 / 2h49 / 53m / 1h45 / 10m | 7h13 / 2h48 / 52m / 1h18 / 11m | |

- **Stand:** STL unchanged. Tipping is at least 25.0° in every case; the neck SF is 16.9 static.
- **Sled:** the furler stop rib moved 0.09 mm for the new head; everything else is unchanged; 21.6 g black.

**Round 2** (`review27/BRIEF2.md`): GPT, Opus and Grok accept T2, T3, the crown fix and T4.
- **GPT, T4 (FIX):** the downloadable 3MF still had five slots with navy. That was the v7u file not yet replaced; the v7v 3MF was verified as four slots, with the ring and three Windexes, before it was copied.
- **GPT, T1 (FIX the instructions, not the geometry):** say "one way round, within 0.15 mm", not "one position"; align the boot stripe, then tape and recheck it; remove the 9 mm support strip before the dry fit. All adopted.
- **Grok, T1:** ACCEPT. A 3.0 mm brimmed ring on plate 1 is not the warp case it feared.
- **Opus, T1:** first FIX — add 6 inner keepers to the upper half, because a loose ring's 150 mm legs give way under well below 1 N.
  - Defended: the ring is epoxied into the lower half and set before the upper goes on. It is then a lip fused to the lower wall all round, so the halves have ±0.15 mm of play in every direction.
  - Keepers would add only a pull-in against outward splay, which the tape already does. They would also bring back the two-sided capture that Grok called a binding risk, and would cost a full re-run of the chain.
  - **Opus accepted** (bond about 100 N per side even at 1 MPa, against a few newtons of hand force), on one condition, adopted in the README: a continuous film of epoxy along the ring's whole outer face, not spots.

**Upgrade.**
- The ring needs sockets in both halves, so v7v halves do not mate with older ones: reprint plates 1 and 2.
- Already-glued boats keep their hull. The Windex (plate 5) and the new furler (plate 3) fit any v7s+ mast.
- The colour change needs no reprint.

## Step 28 — elegant masthead: crown, Windex, display-sail head (v7w)

Owner, with two screenshots: "you need to rework this part [the display sail's head block] it is bulky and out of design of the whole construction, also that [the Windex] should be more elegant"

Diagnosis: everything else on the model is curved or filleted, but these were boxy. The display sail's head was a 3.27 mm rectangular slab, and the masthead cap was a rectangular box. The Windex was a cylinder with flat, square-ended plates.

**Proposal (v7w, built before round 1 so the reviewers judged renders, not words).**
- **H1, display-sail head:** remove the slab and replace it with three parts:
  - a 1.0 mm headboard with rounded corners (R 0.3–0.8) and a 0.25 mm soft outer edge;
  - a gusset that ramps from 2.3 mm at the eye to nothing, so the eye's load passes into the sail without a step;
  - a round eye lug: a 0.8 mm wall round the Ø1.8 eye, with a 0.7 mm peak so it prints without support.
  The eye position, its diameter and the pin fit are unchanged.
- **W1, Windex:**
  - The hub is R 1.7 with a 0.3 mm chamfer; the bore and the height on the pin are the same.
  - The arm is 0.9 mm deep, with rounded outlines (R 0.22): a barbed arrowhead with a notch, a 1.0 mm shaft and a 0.94 mm tail boom.
  - The vane is 0.8 mm thick, swept back and rounded (R 0.45).
  - The pointer's length is found by bisection so that the centre of mass sits on the pin.
- **C, mast crown:** the rectangular cap is replaced by a loft.
  - Between z 233.4 and 238.4 the mast section flares smoothly (a smoothstep) into a rounded crown: nose R 1.2, aft corners R 0.45, a 0.25 mm top chamfer.
  - The forward face, the furler geometry and the stay hole are unchanged.

**Round 1** (`review28/BRIEF.md`, before/after sheets `ba_head.png`, `ba_windex.png`):

| | Sail head | Windex | Crown |
|---|---|---|---|
| GPT | GO | FIX: the hub still dominates from below; trim 0.64 mm off the lower skirt | GO |
| Opus | GO (optional 0.3 mm fillet on the gusset edge) | FIX: taper the solid top above the pin to about D2.4; arrowhead ±1.6 × 2.5 | GO; show it in a 3/4 view |
| Grok | GO | GO: the hub is already at its minimum (0.8 mm walls) | GO |

Decided:
- **Adopted (Opus):** a conical hub roof. The 0.8 mm of solid above the pin tip tapers from R 1.7 to R 1.15. That is 34° from vertical, so it prints upside down on a Ø2.3 disc plus the arm.
- **Adopted, softened:** barbs ±1.45 (2.9 mm wide, was 2.3) and a tip 2.6 mm ahead of the base. GPT and Grok said the old arrow already read clearly.
- **Rejected (GPT), trimming the skirt:**
  - The hub bottom (z 245.9) is fixed 0.3 mm above the short pin's tip, and the two pins are 2.4 mm apart, which is the hub radius plus the pin radius. So the hub cannot come down.
  - Raising its bottom instead would cut the pin engagement from 2.7 to 2.06 mm, which means 31 % more tilt play in the bore.
- **Rejected (Opus, optional), the 0.3 mm gusset fillet:** it is below what a 0.4 mm nozzle resolves, and the ramp is already 37°.
- **Added:** crown 3/4 views (`ba_crown.png`). They show no kink where the flare starts.

**Bugs found on the way.** The first H1 union left 744 non-manifold edges. The headboard, lug, tab and sail all shared the sheet's bed, top and luff planes, and edges lay inside faces. Fixes:
- the headboard starts 0.06 mm inside the luff;
- the lug's outline steps down 0.1 mm aft of the luff;
- the luff tab stops 0.3 mm under the lug top.
Result: 0 non-manifold edges.

**Checks.**
- **Outer skin against v7v:** 0.0 mm over 11,776 rays, so the hull is unchanged.
- **Non-manifold edges:** 0 on every part.
- **Display sail:** clashes with the mast, furler and shrouds 0 mm³.
- **Windex:**
  - centre of mass 0.0 mm off the pin;
  - sweep clearance 0.614 mm at 260° (gate ≥ 0.5; v7v 0.513);
  - overlap with the mast 0 mm³.
- **Stand and sled:** STLs byte-identical to v7v. The stand's tipping angles are within 0.1°.
- All five plates and the display sail sliced.

**Results.**

| | v7v | v7w | Gate |
|---|---:|---:|---|
| Onboard PLA | 53.30 g | 53.27 g | |
| Mast / Windex / display sail | 2.43 / 0.05 / 4.66 g | 2.41 / 0.04 / 4.57 g | |
| Windex length | 13.66 mm | 14.48 mm | |
| Lead to the waterline | 55 balls | 55 balls | ≥ 55 |
| GM (small angle) | 12.61 mm | 12.71 mm | ≥ 12 |
| AVS | 121.2° | 121.6° | ≥ 120° |
| GZ 10 / 20 / 30° (hydro) | 2.14 / 3.89 / 5.15 mm | 2.16 / 3.93 / 5.21 mm | |
| Heel at 2 m/s, full sail | 17.6° | 17.4° | |
| Plate times 1 / 2 / 3 / 4 / 5 | 7h13 / 2h48 / 52m / 1h18 / 11m | unchanged | |

**Round 2:** GO from GPT, Opus and Grok.
- Opus and Grok accepted both rejections.
- GPT asked for two things, both done:
  - publish the 3MF and the STLs together, and check that the released Windex is 14.48 mm;
  - after fitting, spin the Windex once by hand (now in the README).

**Upgrade.**
- Reprint plate 3 for the crowned mast.
- Reprint plate 5 for the Windex. The new Windex also fits a v7v mast.
- Reprint the display sail on plate 4 if you use it.
- Hull, furler, boom and stand are unchanged.

## Step 29 — one-piece hull (v7x)

Owner: "can we think of printing the yacht body as one piece without the bottom and upper part? the kiel, propeller and the rudder can be attached later in assembly, we would need supports, but we ill need them anyway"

Up to v7w the hull printed as two halves split 2.5 mm above the waterline: the lower half upside down, the upper half deck-up, each with bed-only supports taken out through the open seam, then glued round a seam ring. The keel (fin with bulb cap, ballast cup) and the rudder were already separate parts.

**The constraint.** In a closed hull the bed supports can hold the bottom up from outside, but nothing from the bed reaches inside, and the deck, the cockpit soles and the benches still have to be held up while they print. Whatever holds them stays inside for good, high above the lead. Every gram there takes a gram of lead out of the bulb: at about z 10–17 one gram moves G about 1 mm.

**Measuring method (new).** v7x takes each printed object's centre of mass from the sliced toolpaths (`gcode_com.py`: every extrusion's mass at its midpoint, mapped back to model coordinates through `layout.json`), not from the STL volume centroid. A solid STL's centroid is wrong for an infilled part, and so was the old assumption for the hull halves. Re-measured this way, the shipped v7w has GM 13.3 mm (published 12.7) and floats **0.73° stern-down** with the lead poured level (published 0.17° bow-down): the printed upper half carries more of its mass aft than its STL volume suggests.

**Study** (hull only, same outer skin, Bambu CLI, bed-only tree supports; `scripts/review29/op_test.py`):

| Variant | Hull on board | Notes |
|---|---:|---|
| A: solid hull, slicer walls 3, top 7, lightning infill | 52.3 g | 9 h 01 |
| B: solid hull + cavity modifier (0 walls/shells, lightning) | 47.2 g | one white modifier: 226 colour changes; split into the hull's colour bands (blue below z 0.8, black 1.7–2.5, white elsewhere): 166 |
| B, lightning at 5 / 10 / 25 / 50 % | 47.2 g each | density has no effect on lightning |
| B with gyroid, grid, honeycomb or crosshatch at 4–5 % | 52–56 g | |
| C: hollow hull, supports allowed on the model | 42.9 g + ≈ 19 g of support sealed inside | |
| B2: B without the 0.95 g seam glue land | 46.2 g | bottom wall 1.2 mm up to z 2.5 |

**Round 1** (`review29/BRIEF.md`): FIX from all three.
- **Stability blocking** (all): B would cost about 10 lead balls; GM ≥ 12 and AVS ≥ 120° stay the gates.
- GPT: unanchored bridges up to 24.6 mm, wants under 20 mm; leak test before ballast; check elephant foot, the mast stop, stand and sled.
- Opus: 3 interface layers at 0.2 spacing; 3 mm brim and a blocker near the strut; gates for the stand and sled, the mast stop and the fin-slot and rudder-bore roofs. It called the colour-banded modifiers unnecessary: **rejected**, without them the cavity bottom prints solid and the lightning roots reach the bottom.
- Grok: deck bridges of 45–73 mm and designed beams instead of lightning. **The 45–73 mm was disproved:** it measured whole moves, not the unanchored part of each move (`bridge_spans.py`).

**Built (v7x).** `MARGARET_ONEPIECE=solid` in `build_v7.py`: no seam split, no ring, ring sockets or fill, no seam chamfers on the mast and rudder bores, no glue land (the 1.2 mm bottom runs up to z 2.5). The hull's colour bodies export solid and the cavity exports as the three colour-band modifiers (`export_clean`, 0 non-manifold edges). `plate_v7.py`: plate 1 is the hull, with the modifiers, blockers over the fin slot and the rudder bore, tree supports from the bed only, 3 interface layers at 0.25 spacing (rectilinear, top gap 0.16) and a 3 mm brim; plate 2 the fin, cup and rudder. `prop_v7.py` trims the strut boss 0.17 mm flat to the keel flat (it was the lowest point), so both stand on the bed.

First full chain: hull 46.48 g, 49 balls, **GM 10.76 mm, AVS 114.0°: fails both gates.**

**Fixes tried.**
- **Designed transverse frames in a hollow hull (Grok's beams), rejected.** 15 frames, 0.6 mm thick, 12 mm apart, each a 45° pointed arch from the hull sides up to 1.5 mm under the lowest ceiling point: hull **47.46 g**, heavier than lightning. The slicer still bridged *across* the frames (cockpit sole 41.7 mm), and ceiling steps parallel to the frames left 33.7 mm floating perimeters. Lattice frames, extra frames under every step and a forced bridge angle might save 2 g; too much machinery. The code is removed.
- **Slicer tuning, adopted:**

  | Run | Change | Hull | Lightning | Bridge layers | Longest bridge |
  |---|---|---:|---:|---:|---:|
  | L0 | round-1 settings | 46.47 g | 6.15 g | 4.08 g | 24.8 mm |
  | L1 | lightning lines 0.30 mm; no loops under internal bridges | 44.64 g | 4.31 g | 4.07 g | 24.4 mm |
  | L2 | L1 + bridge flow 0.85 | 44.14 g | 4.31 g | 3.29 g | 24.9 mm |

  The loops under internal bridges saved nothing, so they stay at the default. Shipped: 0.30 mm lightning lines in the modifiers and bridge flow 0.85 on the hull.

**Trim.** With the lead poured level, v7x floats 0.65° stern-down; level trim needs the lead's centroid at x +7.6, and level-poured balls sit at x −9.1. `hydro_check.py` now scans nose-down pours too: propped 20° nose-down 0.22°, 30° 0.17°, 40–90° 0.14–0.15° stern-down. Adopted: lock the lead with the cup propped **30° nose-down** (`POUR_TILT=-30`; `stability_v7.py` takes the matching lead height, `LEAD_Z`). The same applies to a v7w boat.

**GM formula.** GM was GZ(5°)/sin 5°. Two slices of the same model gave 12.64 and 12.90 mm with G within 0.01 mm in height: 0.02 mm of sideways offset (port/starboard asymmetry in the sliced masses) put 0.022 mm into GZ(5°). Now (GZ(5°) − GZ(0°))/sin 5°: both slices read 13.06. Re-stated: v7w published 12.58 (was 12.71), v7w by G-code 13.33 (13.44), v7x level pour 13.77 (13.61).

**Round 2** (`review29/BRIEF2.md`, `review29/v7x_tuned_sections.png`): **GO from GPT, Opus and Grok** on all three questions (nothing blocks shipping v7x with v7w tagged; 0.30 mm lightning and 0.85 bridge flow; accept the 20–25 mm internal bridges).
- GPT found the span checker counted a sample as anchored when a previous-layer bead was in a neighbouring 0.6 mm cell, which reaches further than 0.6 mm. `bridge_spans.py` now uses the exact point-to-segment distance. Grok re-ran it and got the same figures.
- Opus: 0.85 bridge flow also helps the short fin-slot (3.4 mm) and rudder-bore (2.5 mm) roofs; the deck loses well under 0.03 mm.

**Checks** (`data/checks.json`, `data/bridge_spans_v7x.txt`, `data/bridge_spans_v7w.txt`):
- Outer skin against v7w: 0.0015 mm over 16,412 rays. No wall thinner than in v7w outside the old seam band (0 rays).
- Mast heel 0.249 mm above the socket floor; keel–hull intersection 0 mm³; rudder blade 0.679 mm from the hull.
- No support inside the fin slot. In the rudder bore's footprint the supports run z −12.1 to −3.5 and the hull starts at −3.0, so none enters the bore. Closest support to the strut wall: 0.576 mm bead centre to bead centre (Grok's 0.04 mm came from the harness without blockers).
- Bridges and floating perimeters on the hull plate, exact distance:

  | | Longest unanchored bridge | Over 20 mm | Over 30 mm | Worst floating perimeter |
  |---|---:|---:|---:|---:|
  | v7w upper half (shipped) | 46.6 mm | 220 | 54 | 36.0 mm |
  | v7x one piece | 25.7 mm | 31 | 0 | 15.1 mm |

- Stand rebuilt from the README command: **byte-identical** to v7w. Tipping (any direction): sailing 29.1°, no lead 26.6°, display sail 26.7°, sail and furler 25.3°, cup full 28.9°. Neck safety factor 19.5 (paper sail), 18.3 (display sail), 12.8 (cup full).
- Sled: hull skin unchanged and the strut only trimmed, so its saddles and clearances stand.
- All five plates sliced; the afloat sheet now states the pour.

**Results.**

| | v7w as published | v7w by G-code | v7x | Gate |
|---|---:|---:|---:|---|
| Hull printed (G-code) | 44.72 g (27.99 + 15.64 + ring 1.09) | same | 44.14 g | |
| Support and interface (thrown away) | 43.6 g | same | 15.3 g | |
| PLA on board / extras | 53.27 / 1.86 g | same | 52.69 / 1.06 g | |
| Lead | 55 balls | 55 | 64 balls (10.24 g) | |
| GM | 12.58 mm | 13.33 mm | 13.05 mm | ≥ 12 |
| AVS | 121.6° | 120.7° | 122.1° | ≥ 120° |
| Trim | 0.17° bow-down (level pour) | 0.73° stern-down (level pour) | 0.17° stern-down (30° nose-down pour) | |
| GZ 10 / 20 / 30° | 2.16 / 3.93 / 5.21 mm | | 2.19 / 4.02 / 5.36 mm | |
| Heel at 2 m/s, full sail | 17.4° | | 17.3° | |
| Plate 1 / boat (plates 1–3, 5) | 7 h 13 / 11 h 02 | | 9 h 17 / 11 h 19 | |
| Filament for the boat | 184.1 g | | 174.9 g | |

**Upgrade.** Nothing must be reprinted: a glued v7w hull is the same boat outside. To switch, print plate 1 (9 h 17). Lock the lead in the front of the cup on any version. The two-piece files are at the tag `margaret-v7w-two-piece`.
