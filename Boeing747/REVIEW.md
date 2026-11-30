# N473EV — review decisions

## Issue #1 follow-up: straight windscreen and detailed gear, accepted for digital release (candidate 17)

After candidate 16 the user wrote on issue #1: "the main cockpit windows are still different, they are skewed and wrong. also the landing gear are just bricks, should be more detail." Matched-camera renders against the issue photographs confirmed both points:
- **Windscreen.** The panes and the visor were both Blue black, so they merged into one dark patch with no visible sill. The curved No. 1 edges and No. 2's rising head read as skewed panes; N473EV's panes are light, straight-edged and level-headed, framed by a thin light sill line above the dark mask.
- **Gear.** Each main leg carried a flat door slab and a "door keel" box that filled the bay between the tyres, and every hub was flat. The strut, piston and torque link were hidden.

**Process.** As for candidate 16: **Claude Opus 5.5** led and gave every binding ruling, **GPT-6.2 Sol** challenged and **GPT-6.1 Sol** defended. All three reviewed the plan before implementation. The photographs are compared locally and are not redistributed.

| Round | Outcome |
| --- | --- |
| Critique (Opus lead) | Proposals L1–L12: alloy glass, straight level pane lines, a porcelain sill strip, a mask wedge under it, no keels, new doors, recessed hub cones. |
| Challenge (GPT-6.2 Sol) and defence (GPT-6.1 Sol) | C1–C15 and D1–D15: cost of the alloy glass, the lip and R4 behaviour of the new mask, door heights, the strength of the gates. |
| Ruling (Opus) | Straight level panes in alloy, a 0.52 mm sill strip, the mask as a wedge under it ending at the candidate 16 lip point; keels deleted, a small high body door, a large raked wing door, hub cones; one gate and one control per new feature. Lamps, brace extension and tyre detail deferred. |
| Plan review (all three) | Both GPT reviews found blockers: the ruled visor sampling failed R4 (−0.002 floor), and the proposed cone gate passed the flat candidate 16 hubs. Opus found the strip gate's radius too tight and recounted the transition baseline as 257 / 134. Opus issued a binding final ruling with an interpolated march end, a width-aware cone gate including supports, and an open-bay gate on asserted slice planes. |
| Cost amendment (Opus) | The slice came in 75 s over the 17:39:59 time cap (see below). Ruled: raise the time cap to 17:45:00, keep the filament and transition caps, record it here and report it to the user as vetoable. |
| Build validation (Opus) | **ACCEPT**, no material fixes (render and preview measurements below). |

### Decisions

- **Panes.** Straight lines: No. 1 sill (11.20, 0.32) → (12.11, 2.75), head (13.00, 0.32) → (13.53, 1.90); side sill level at z 23.80 and head at 24.95. No. 2 is 1.15 mm tall at both ends (pinned in the build). No. 3 is (15.25, 23.80), (15.25, 24.95), (16.00, 24.95), (16.20, 23.80). Posts unchanged: centre 0.64, No. 1/No. 2 0.60, No. 2/No. 3 0.55.
- **Glass colour.** All three panes per side are Alloy (slot 3); the mask stays Blue black. No glass-only darkening in renders.
- **Sill strip.** Porcelain, 0.52 mm true skin width below the whole sill line, from the centreline to x 16.20 (built 0.520 everywhere; asserted in [0.50, 0.60]).
- **Mask.** Lower edge computed from the sill line as in candidate 16, so the lip is kept: tip x 8.296, lip z 22.282 at x 10.3. Aft of No. 1 the total width tapers to a 0.85 mm tail; the march's last step is interpolated so it ends exactly at x 16.20 (R4 −0.00052). R1–R6 pass.
- **Gear.** The four keels are deleted. Body door 3.13 × 1.40 mm high on the leg on two webs; wing door from (x−3.85, 4.00) to the wing underside with an 11.7° raked aft edge, so the strut, piston and torque link show behind it. Each outboard (bed) hub face gets a 45° cone recess, ≥ 0.30 mm deep on the mains and 0.22 mm on the nose.
- **Gates.** Removed openly with the features they checked: G1 sill abutment (the visor no longer touches the panes), the anti-glare/pane lap filter in G2, and the door-keel gear feature (14 gear features remain, asserted by name). New, each with an inline control:
  - **G1′ sill strip:** porcelain (any non-support tool-1 path) within 0.45 mm (0.60 on the first layer) of the strip midline, coverage ≥ 0.90, longest gap ≤ 0.30 mm. Control: deleting those paths within 0.55 mm of mid-No. 1 must fail there.
  - **G3 panes** now look for alloy paths; the visor tail still for dark ones.
  - **Hub cones:** width-aware clearance of every path, supports included, from the nine bed-hub centres: ≥ 0.08 / 0.04 mm on the mains' first two layers and 0.04 on the nose. Control: a 0.42 mm support bead 0.21 from a hub centre.
  - **Open bay:** no gear path within 0.20 mm of the bay on three asserted slice planes; the alloy piston ≥ 80% present on ≥ 2 of 3 layers. Control: an injected keel bead.
  - **Door mesh:** spans, heights, rake and volume from the STL. Controls: the candidate 16 body door and a 5° wing door.
  - **Print cost** (in `slice.py`): filament changes ≤ 281 / 141 / 0, time ≤ 17:45:00, filament ≤ 251.05 g.

**One-time negatives on candidate 16** (published 3MF and geometry, scratch script):

| Gate | Candidate 16 | Required |
| --- | --- | --- |
| G1′ coverage on each sill (L and R) | 0.049 / 0.046 / 0.300 | ≤ 0.40 |
| Hub cones | 9 of 9 fail (−0.035 mm on layer 0.20) | all fail |
| Open bay | 4 of 4 filled on all three planes; piston passes 4 of 4 | bay fails, piston passes |

**Cost trade (vetoable).** Candidate 16 printed in 17 h 09 m 59 s and 241.05 g, with 257 / 134 / 0 filament changes. Candidate 17 takes 17 h 41 m 14 s (+31 m 15 s) and 246.55 g, with 278 / 134 / 0. Plate 1 (the fuselage halves with the alloy glass) is +1821 s and +8.94 g of Alloy; plate 2 (new doors and cones) +54 s. The ruled time cap of 17:39:59 was exceeded by 75 s; Opus raised it to 17:45:00 by explicit amendment rather than revert the glass for one minute. If the user prefers the shorter print, fallback F5 restores the all-dark glazing and recovers about 30 minutes.

### Final digital evidence (candidate 17)

- All build asserts, `paths.py` gates and controls, and the `--suppress-gear-features` run pass. G1′: 100% coverage, no gap (control gap 1.0 mm). Hub cones: 0.47 / 0.15 mm (mains), 0.22 mm (nose). Doors: body 3.13 × 1.40, z ≥ 4.69; wing 4.05 × 7.56, nothing below 10.59 within 0.5 mm forward of the leg.
- **Opus render validation:** strip 4.75–5.93 px across No. 1 head-on (floor 4, ceiling CAD + 2 = 7.81), 6.4–8.6 px along No. 2 / No. 3 in side view (floor 6); no column where mask touches glass; head and sill level within 0.8 px. Glass at least mask + 54 and darker than the skin in every view. The panes read straight and un-skewed against the N473EV nose photograph; the wing gear shows the strut, piston and torque link aft of the raked door; the outboard hubs show a silver ring with a dark centre.
- **Door–web contact in the plate 2 G-code:** from layer 0.44 (0.65 mm wing, 2.0 mm body), 1.7–6.6 mm on layer 0.56; each door is one piece.

**Accepted deviations.**
- Glass luminance misses "porcelain − 30" in 2 of 7 views: the head-on presentation view by exposure only (glass/skin ratio 0.76, as in the passing views) and a grazing view where the metallic glass reflects the sky. The only remedy would be render-only darkening, which the ruling forbids.
- The web starts at bed z 0.295, so door–web contact begins at layer 0.44, not 0.32 as the criterion assumed. A hidden wedge of at most 0.35 × 2.4 mm on one layer is unprinted on the inner face of the wing door's aft edge.
- About 2 mm of support per layer (layers 0.80–1.16) stands on each door's hidden inner face, under the braces. Leave it in place.

**Residuals.** The white sill line reads heavier than in the photographs because 0.5 mm is the printable floor, and the visor's tail at x 16.2 is blunt.

## Superseded: issue #1 photo comparison (candidate 16)

In issue #1 the user put a candidate 15 render next to four photographs of real 747s, including N473EV, and asked "Does it look the same?". Matched-camera renders and an exact-scale overlay on a side photo of N473EV showed three differences:
- the upper-deck hump was about 1.7 mm too tall;
- the upper-deck lights sat about 1.8 mm too high;
- the flight deck read as a cartoon face: separate dark panes ("eyes") above a separate anti-glare panel ("mouth") in a porcelain frame. On N473EV the mask meets the glazing as one dark visor.

**Process.** **Claude Opus 5.5** led and gave every binding ruling. **GPT-6.2 Sol** challenged independently and **GPT-6.1 Sol** defended and deliberated. The same three models then reviewed the plan before implementation. The photographs and the side-by-side sheets were compared locally and are not redistributed.

| Round | Outcome |
| --- | --- |
| Critique (Opus lead, GPT-6.2 Sol challenge, in parallel) | Both confirmed the hump, light and "face" findings, with different targets (hump peak 27.69 vs 28.10; light centre 23.55 vs 23.75; mask lapped vs a 0.58 mm sill). |
| Deliberation (GPT-6.1 Sol) | Sided with Opus on hump, lights and abutment; kept the candidate 15 pane registration and the window row; asked for stronger gates. |
| Ruling (Opus) | Decisions D1–D18 (below). |
| Plan review (all three) | Both GPT reviews found blockers: an impossible whole-edge rise test, stale targets, and weak gate attribution. Opus issued an amended final ruling, with every number recomputed by `build.py`'s own helpers and the gate code dry-run on candidate 15 artefacts. |
| Build validation (Opus) | **NOT PASS, one fix.** The visor's lower edge sagged 0.33 mm along No. 2 ("mustache" head-on, a shoulder in 3/4). Fixed and re-shot. |
| Final | **PASS** on Opus's pre-stated rebuild acceptance values; all gates and controls pass. |

### Decisions (D1–D18, as amended by the final ruling)

- **D1 hump.** Peak 27.69 at x 29, 2.89 mm above the main crown (candidate 15: 4.52). Boeing body data and a perspective-free photo measurement give 2.7–2.8. The hump column of `stations` becomes {23: 3.30, 32: 3.00, 46: 2.25, 54: 1.60, 62: 0.80}; `HUMP_N` stays 1.5 (D9).
- **D2 lights.** Centre z 23.545 (apertures 23.02–24.07), from the light-to-crown ratio of 0.58–0.60 measured in three photographs; the build ratio is 0.592.
- **D3 RH upper-deck door.** z 22.00–25.14, so its top is level with the cockpit head line, as in the photographs.
- **D4–D5 visor.** No porcelain frame: the mask laps 0.08 mm under the panes and runs continuously from the centreline tip (x 8.3) to No. 3's aft corner (x 16.20), with candidate 15's lip under No. 1, a taper to a 0.75 mm skin width and a square end.
- **D6–D8 panes.** Candidate 15 registration kept (No. 1 sill x 11.2, head x 13.0, centre post 0.64). No. 1/No. 2 post stays 0.60. No. 2 ends at x 14.70; No. 3 is (15.25, sill), (15.25, head), (16.00, head), (16.20, sill).
- **D10.** The small crown rise at x 12–15 from the new hump slope is accepted.
- **D11–D12.** The main-deck window row, engine/gear contrast and main-section depth are unchanged and recorded as open items.
- **D13–D17 gates.** The porcelain-frame and seam-strip gates are removed openly, because the feature is deleted; no threshold is lowered. New gates, each with a negative control:
  - **G1 sill abutment:** analytic outer-skin sill samples every 0.05 mm must touch the visor (coverage ≥ 0.90, longest gap ≤ 0.30, No. 3's aft corner covered).
  - **G2 posts:** G-code porcelain at rows derived from geometry on real slice planes (≥ 0.90 centre, ≥ 0.80 others, every row covered); each post's own paths removed must fail.
  - **G3 dark regions:** pane-local dark coverage ≥ 0.60 on ≥ 2 layers, with own-footprint removal failing; visor tail dark in ≥ 0.80 of x-bins on ≥ 2 layers.
  - Mullion presence per layer kept.
- **D18.** Mask and panes stay separate bodies of the same slot; object counts are unchanged.
- **Visor shape gate.** The amended ruling replaced the whole-edge rise with R1–R5 (end rise, band height, no trough, no forward run, tail width). Build validation **withdrew the premise** that a whole-edge rise was unreachable: widening the band (never narrowing it) down to the lower convex hull of its edge restores it. **R6** (droop ≤ 0.01 behind the lowest point) restores candidate 15's monotonic rule. The x 10.3 lower-edge target changed from 22.59 to 22.30, which also matches the photo registration.
- **Overturned or withdrawn:** the 0.62 mm porcelain frame and seam strip; the whole-edge rise "unreachable" premise; the perspective-fit fallback F2; truncating the visor at x 14.7.

**Deviation accepted by Opus.** The G2 post check skips post samples within the visor lap plus 0.05 mm (0.13 mm in plan) of the sill line. The posts end on the visor, so those feet are dark by design. No threshold changed, rows still need ≥ 2 samples, and the controls still fail. Without it, a 2-sample foot row of the No. 2/No. 3 post at layer 5.12 failed.

**Fallback used.** F6, the stand pivot: x 96.86 → 97.09 put the lighter aircraft's CG back on the post axis (offset 0.226 → 0.006 mm).

### Final digital evidence (candidate 16, superseded)

- **Build.** No. 1 head 24.999 → 24.597 and sill 23.977 → 23.803 head-on; visor tip x 8.295, end x 16.200, width 1.513 → 0.750; lower edge at x 10.30 z 22.304; droop 0.0047; glazing depth ≥ 0.51 (panes) and 0.35 (visor tail).
- **Assembly.** 22 swept paths and 18 sectioned fits; all 18 tires at z = 0; nearest hardware to the stand 0.955 mm; neck to belly 0.676 mm.
- **G-code.** G1 1.0 coverage and no gap on all six panes. G2: centre 1.0 (own paths removed 0.25), No. 1/No. 2 1.0 (0.338), No. 2/No. 3 0.90/0.889 (0.022). G3 1.0 behind each pane (0.0 with own paths removed); tail 0.875 of bins on 4 layers. Mullions 0.60/0.55 mm. 359 of 359 gated groove probes pass (the lowered door outline has 2 fewer gated probes per side).
- **Negative controls.** `--suppress-gear-features`: all 18 gear features and 4 mullions fail; 4 posts narrowed to 0.40 mm fail. One-off: candidate 15's anti-glare panel swapped into the candidate 16 output fails G1 (coverage 0.0, gap 3.05 mm); a build without the widening step fails R6. Candidate 15's G-code gives 0 visor-tail bins.
- **Renders.** Hump excess 2.891 (target 2.6–3.15); light ratio 0.592 (0.59 ± 0.03); the crown lies on the N473EV side photo's crown edge in the exact-scale overlay (an edge detector, which picks up the blur halo, reads 0.5–0.7 mm below it; candidate 15 read 0.6–1.3 mm above it); door top 25.14 vs glazing head 25.08; head-on, one visor with a U-shaped lower edge and white posts.
- **Stand.** Aircraft 57.05 g, stand 16.34 g; CG 0.006 mm from the post axis; margin 45.99 mm; tip angle 38.8°.
- **Slice.** 17 h 09 m 59 s and 241.05 g over three plates (candidate 15: 17 h 10 m 35 s, 241.33 g). 3MF SHA-256: `dd3c3c0816074898cee37c369e6aff6eba196a106fe0e80fc10804bae34d4160`.

Nothing has been physically printed.

## Superseded: nose, flight deck and minimal stand (candidate 15)

After candidate 14 (`043668e`) the user asked for a "minimalistic, big lower and light" stand inspired by the Margaret project, and more realism. They said the cockpit, front fuselage and nose did "not seem right". The close-up they sent showed three problems:
- a grey seam ring that made the radome look like a separate cap;
- the bands bending and converging at the radome tip;
- a notch on the crown centreline.

This round was led by **Claude Opus 5.5**, who wrote the critique and gave every binding ruling. **GPT-6.2 Sol** defended the builder's proposals. The renders were compared locally with N473EV photographs and *Die Hard 2* stills; the references are not redistributed.

| Round | Outcome |
| --- | --- |
| Plan (Opus critique, GPT defence, Opus ruling) | Accepted removing the radome seam and a fuller nose hump. Modified the bands, windshield, anti-glare panel and stand to the measured targets below. Added a belly nose-gear door outline and no other new detail: the remaining candidates are below printable scale or were banned in earlier rounds (flag, louvres, beacons, aerials, plaque, text). |
| Build validation (Opus) | **PASS WITH FIXES.** The No. 2 pane read as a triangle in side view, and the end of the anti-glare panel drooped into a knob. Conditions: prove the anti-glare frame survives in the G-code; prove inlay depth along the skin normal is at least 0.3 mm; add negative controls. |
| Final (Opus) | **PASS**, no further fixes. |

### What changed

- **Nose.** The radome seam is gone, and the crown runs smoothly from the tip into a fuller hump. The tip is more finely tessellated so it shades without a pole.
- **Bands.** They are level along the forward fuselage, as in the photographs: dark 15.30–17.75 mm, white 14.60–15.30 mm and green 12.30–14.60 mm. The upper edges stay level to x 166 and the green lower edge to x 170, then they blend into the candidate 14 tail values by x 189. The window rows are centred at 16.5 mm.
- **Windshield.**
  - The No. 1 pane runs from x 11.2 at the sill to x 13.0 at the head on the centre line, either side of a 0.64 mm centre post.
  - It is followed by No. 2 (aft edge at x 14.8) and No. 3 (x 15.35–16.2), all four-sided.
  - Head-on, the arch rises less than 1 mm towards the outer corners, with no "eyebrow" panes.
- **Anti-glare panel.**
  - It points forward to x 8.3 on the centre line and rises outboard in a U.
  - It ends in a rounded cap at No. 1's outer corner (x 11.46, |y| 3.36), inside a 0.62 mm porcelain frame.
- **Belly.** An engraved forward nose-gear door outline, 0.48 mm wide, runs from x 14.6 to x 19.0, 0.63 mm clear of the gear well.
- **Stand.**
  - A thin 124 × 92 × 1.4 mm ellipse with a top bevel and a bottom chamfer.
  - One straight post, 60 mm high: Ø6 at a filleted root, tapering to a Ø4.4 neck that passes between the body bogies.
  - The candidate 14 keyed peg and belly socket are kept.
  - It prints with the default three walls and 15% infill. It weighs 16.34 g, down from 26.07 g, and is steadier: the tip angle rises from 34.5° to 38.8°.

**Accepted deviations from the first ruling (all approved by Opus):**
- **Anti-glare panel.** It ends at No. 1's outer corner rather than at x 14.0: running it on under No. 2 would have broken the 0.55 mm porcelain frame.
- **Belly door.** The outline ends at x 19.0, because the nose-gear well starts at x 19.635.
- **No. 1 pane.** The centre post is a parallel 0.60 mm No. 1/No. 2 post. No. 1's outer edge leans from |y| 2.75 at the sill to 2.20 at the head; a 2.35 mm head gave a post only 34.9° from horizontal.
- **Windshield stations.** No. 2's aft edge sits at x 14.8 and No. 3 at x 15.35–16.2, so that both stay four-sided.
- **Frame and stand pivot.** The anti-glare frame is set at 0.62 mm in plan, which gives a true 3D gap of 0.62 mm. The panes and the anti-glare panel are cut vertically, so plan clearance equals 3D clearance. The stand pivot moved to x 96.86, so the deposited aircraft CG sits on the post axis.

### Final digital evidence (candidate 15)

- **Assembly:**
  - 22 swept paths and 18 sectioned fits;
  - all 18 tires at z = 0.000;
  - the nearest hardware to the stand is 1.00 mm away; the neck clears the belly by 0.67 mm.
- **G-code:**
  - 72/81 window regions, all four fans with 12 vane clusters, 18 dark tire walls and 18/18 gear features;
  - wall crossings at the wing tongue (3), pylon necks (2 each), main oleo (3), nose oleo (4) and stand neck (6).
- **Flight deck:**
  - the 0.60 mm and 0.55 mm mullions print porcelain walls on 13 and 21 layers;
  - the 0.62 mm anti-glare frame prints at least 13 porcelain wall segments on both seam layers;
  - the glazing inlays are at least 0.50 mm deep along the skin normal.
- **Negative controls.** The gear features, cockpit mullions and anti-glare frames each fail when their own paths are removed. Each post fails when narrowed to 0.40 mm.
- **Groove gate.** 363 of 363 gated probes pass. It excludes 418 of 781, including the belly nose-gear door outline, which faces sideways on the bed. Those lines exist in the mesh but are **not proven to survive slicing**.
- **Stand.** Aircraft CG 0.014 mm from the post axis; base margin 45.99 mm; tip angle 38.8°; neck stress estimate 0.17 MPa.
- **Slice.** 17 h 10 m 35 s and 241.33 g over three plates. 3MF SHA-256: `48726963c48f6e24928996518daa3e47089aa87130bfc39331e5a3166fde0709`.

**First-print checks (from the final ruling):**
- The stand base's unloaded edge lifts no more than 0.3 mm.
- The 0.32 mm centre half-posts and the 0.55 mm No. 2/No. 3 mullions print without gaps.

Nothing has been physically printed.

## Superseded: high-detail rebuild (candidates 13 and 14)

The user rejected candidate 12 (`456617d`) as "very basic" and asked for "the level of detail that it looks like a real plane and not a toy", displayed on a one-legged takeoff stand. A new comparison with the film stills overturned candidate 12's "no passenger windows" decision: a *Die Hard 2* still shows a continuous main-deck window row in the dark band. Candidate 13 therefore rebuilt the aircraft with the following detail:
- **Body:** main-deck windows (72 port, 81 starboard); engraved passenger, cargo and bulk door outlines; the radome seam and tail-cone joint.
- **Wings and tail:** control-surface breaks; four flap-track canoes per wing; rudder and elevator lines.
- **Engines:** JT9D nacelles with separate fan inserts.
- **Gear:** detailed legs with torque links, braces, doors and hubs.
- **Stand:** a 15° pedestal takeoff stand.

The same three models reviewed the plan, then the build: GPT-6.2 Sol as challenger, Claude Opus 5.5 as defender and GPT-6.1 Sol as deliberator.

| Round | Challenger (GPT-6.2 Sol) | Defender (Claude Opus 5.5) | Binding deliberation (GPT-6.1 Sol) |
| --- | --- | --- | --- |
| Plan | Required:<br>• exact per-run window verification;<br>• a fan lead-in and stop;<br>• assembly sweeps that move the new part families;<br>• doors specific to this aircraft, with the bulk door at x = 137.8;<br>• root lights and dark well mouths;<br>• a 2.59 mm nose track;<br>• 8–10 fan vanes, not 16.<br>Also flagged a canoe straddling the wing split and trapped gear supports, and asked to drop louvres, aerials and the plaque. | Conceded most points. Proposed:<br>• digital gates instead of a coupon print;<br>• cores between the paired tires;<br>• gear printed so the doors lie on the bed;<br>• the canoes grouped into one object per wing, for 23 objects;<br>• engine color bands along the axis. | Adopted the windows, doors, canoes, fans and gear detail. Rejected louvres, beacons, aerials and the plaque. Set these gates:<br>• manifold export;<br>• 4 slots;<br>• fewer than 30 objects;<br>• details survive in the G-code;<br>• sections of at least 0.8 mm;<br>• all 18 tires on the ground plane. |
| Candidate 13 renders | Design, likeness and assembly PASS; detail FAIL. Called out dumbbell-like tires, pinwheel fans, door frames below the inlay minimum, a pylon moat and thin canoes. | Amended the tire fix to an alloy brake sleeve with a 45° start, and the fan to 6 long + 6 short vanes. Added three gaps: a deeper intake, tilted wing trucks and gear-well liners. | Adopted the five fixes and the deeper intake. Rejected tilted trucks to keep the 18-contact gate, and deferred well liners. Added a fan gate (12 clusters on two consecutive layers) and named groove gates for the engraved door outlines. |
| Candidate 14 acceptance | **ACCEPT.** Non-blocking notes: square ends on the short fan vanes, a pylon highlight, a stale README. | **ACCEPT WITH FIXES.** Blocking regression: classic walls on the gear dropped the thin torque links (nose link 33 → 0 segments, main links 40 → 20). | **ACCEPT WITH REQUIRED FIXES:** thicken the torque links, add feature-local gear gates with a negative control, taper the fan vanes, rewrite the docs and disclose the groove-gate exclusions. |
| Fan taper conflict | — | — | Builder evidence showed the specified taper loses the short vanes after one layer. **Ruling: keep candidate 14's square-ended vanes; withdraw the taper.** The ≥ 0.45 mm gap rule was not waived. |

### Gear slicing fix

Bambu Studio (2.9.1.70) aborted plate 2 with "negative extrusion width 0.0257522" on the main-gear frames.
- **Bisect.** It came down to one layer of `Gear_R_Wing`'s frame alone. The mesh section at that layer has no region thinner than 0.1 mm.
- **Variants.** Eight Arachne and support variants all crashed with the same width. Two settings removed the crash:
  - `wall_generator=classic`: this was candidate 14's first fix, which dropped the torque links;
  - `detect_overhang_wall=0` with Arachne kept.
- **Final fix.** All five gears now use Arachne with overhang-wall detection off. They are supported, so overhang walls add nothing.

Other changes for the ruling:
- The main torque-link arms are now 0.598 mm wide, measured perpendicular to each arm.
- The nose link is a solid web, because 0.55 mm arms would have closed its scissor opening anyway.
- The full three-plate slice completes.
- `paths.py` checks 18 gear features in the G-code, sampled from the build's own centreline rows:
  - both torque-link arms on all five gears;
  - the side-brace rod and door keel on the four main gears.
- **Every feature has 100% coverage.** The nose arms span 4 layers; the main arms span 5.
- A negative control (`--suppress-gear-features`) removes each feature's own extrusions. All 18 then fail with 0% coverage.

### Final digital evidence (candidate 14)

- **Assembly:**
  - 22 swept paths and 18 sectioned fits;
  - all 18 tires at z = 0.000;
  - the nearest hardware to the stand is 0.87 mm away; the neck clears the belly by 0.69 mm.
- **G-code:**
  - 72/81 window regions, all four fans with 12 vane clusters, 18 dark tire walls;
  - wall crossings at the wing tongue (3), pylon necks (2 each), main oleo (3), nose oleo (4) and stand neck (8);
  - 18/18 gear features.
- **Groove gate.** All 348 gated probes have walls inside the groove. The gate counts only probes facing up on the bed (normal z ≥ 0.98) and at least 0.2 mm deep, so it excludes 469 of 817:
  - 390 probes on curved or vertical skin, including most of the door outlines, the radome seam, the tail-cone joint and the elevator hinges;
  - 46 on the fuselage centre seam;
  - 12 elevator-hinge probes shallower than 0.2 mm;
  - all 21 upper-deck door-outline probes, which face sideways.

  These lines exist in the mesh but are **not proven to survive slicing**.
- **Stand.** Deposited aircraft CG is 0.049 mm from the post axis; base margin 43.98 mm; tip angle 34.5°; neck stress estimate 0.16 MPa.
- **Slice.** 18 h 18 m 53 s and 250.28 g over three plates. 3MF SHA-256: `d6436cbea256ddd5a8b6650b40b477034e8bf6c22f70978add071edab2628c18`.

Every review covers the exported meshes, renders and digital slice only. Nothing has been physically printed; color bleed, thin-feature survival on a real printer, fit and stand strength remain untested.

## Superseded: source-comparison rebuild (candidate 12)

The user rejected candidate 10 (`35379e5`) as low quality, with messy windows, and asked for passenger windows along the body. We compared it side by side with same-airframe photographs of N473EV and *Die Hard 2* film stills. The references were used locally and are not redistributed here.

**Passenger windows.** N473EV was a 747-121(A/SF) freighter conversion. The photographs and the film stills show a plain main deck with no passenger window row. All three reviewers agreed to follow the source at the time. Candidates 13 and 14 above reversed this after a film still showed the main-deck window row.

| Reviewer | Role | Candidate 11 position | Candidate 12 verification |
| --- | --- | --- | --- |
| GPT-6.2 Sol | Challenger | Cockpit messy, with a detached dark crescent; bands pinch out at the nose; fin curve missing; docs stale | Cockpit PASS, bands PASS. Fin FAIL because the arc opened downward; redrawn as a bowl beneath the stripes. Docs FAIL; updated here |
| Claude Opus 5.5 | Defender | Conceded the windshield and fin; asked for an optional wider green band | PASS on all three fixes; noted the fin arc was small and should be enlarged, which the bowl redraw does |
| GPT-6.1 Sol | Deliberator | Binding ruling: wrap windshield to a centre post with anti-glare beneath; continuous radome bands; text-free fin return; re-slice and document. Rejected flag inlay, wider green band and passenger windows | Geometry accepted after the fin redraw; publication was held until this documentation was complete |

The candidate 12 changes are as follows:
- **Windshield.** The No. 1 windshield is one pane per side, wrapping from a 0.64 mm assembled centre post over the nose shoulder. It is followed by two framed side panes. Each mullion has a 0.55 mm gap filled with porcelain paths.
- **Anti-glare panel.** It follows the windshield sill, 0.548 mm below it on the centreline, and porcelain wall paths fill that frame.
- **Fuselage bands.** The dark upper band, white cheatline and green lower band run unbroken across the radome, over a white belly.
- **Fin.** Two dark and two green diagonal stripes, and a dark ring that dips beneath them and curls back up.

Three geometry fixes were needed along the way:
- Overlapping band cutters, to remove a zero-thickness sheet.
- Twin-face removal at export.
- Splitting four-face edges at export.

The model passes the full rebuild, the assembly sweep, a fresh two-plate P2S slice and the G-code path checks.

The slicer estimate is 16 h 07 m and 233.94 g. The final 3MF SHA-256 is `24e588040856e89172c97c3a7774d2c70adffb6565dfa23dfa1fa79936a9ceeb`. These reviews cover the digital model only; nothing has been physically printed.

## Superseded repair review: candidate 10

The original model published at `cc3edb7` failed the likeness review below. Candidate 10 repairs the cockpit glazing and livery details without changing the 200 mm scale, four-color palette, validated joints, stand or non-fuselage geometry. The Blender geometry exports manifoldly and the final two-plate P2S project passes the assembly and G-code checks. This is a digital acceptance, not a physical-print claim.

| Reviewer | Role | Decision |
| --- | --- | --- |
| GPT-6.2 Sol | Challenger | Approved candidate 10; the anti-glare patch is separate from the three cockpit panes on each side. |
| Claude Opus 5.5 | Defender | Approved candidate 10; confirmed the measured mesh separation, deposited porcelain frame and visible views. |
| GPT-6.1 Sol | Deliberator | Accepted for digital release; found no remaining material blocker. |

Candidate 8 initially appeared to close the panel-to-windshield gap, but both reviewers found that the crown patch overlapped and visually merged with the first cockpit pane. Candidate 10 moves the patch forward of the glazing. Its exported bounds are x=8.398–9.897 mm; the first pane begins at x=10.549–10.552 mm. The independent mesh review measured a 1.255 mm minimum 3D separation. The slice-aware gate records a 0.652–0.655 mm projected gap filled by 65/67 porcelain outer-wall segments across 22/24 layers. Each half retains four slot-4 centerline paths over four layers, with the nearest segment 0.20 mm from the seam. The adjacent cockpit mullions retain 0.797 and 0.750 mm mesh gaps and actual porcelain paths.

The final project remains 200.0 × 168.802 × 54.3 mm, with 17 named print objects, 65 color-body STL meshes and four filament slots. All 37 non-fuselage meshes, the joint definitions and palette match the previously validated candidate. The final 3MF SHA-256 is `b227d0317c33fc78c8a0f3de27cad6987c2af37581cc676b1ef5772dc7cf4514`. See the [repaired cockpit renders](views/glazing-validation.png), [final deposited-path evidence](data/paths.json), [print instructions](README.md) and source.

All three reviews concern the exported meshes, renders and digital slice only. Physical color bleed, seam appearance, adhesion, fit and stand strength remain untested.

## Historical visual review: original shipped model failed — superseded by candidates 10 and 12

The model and P2S project published at `cc3edb7` did **not** meet the requested likeness of the *Die Hard 2* getaway aircraft. The earlier fit, plate and material-presence results below were not evidence of visual accuracy. This finding applies to that original revision; the repair and final approval are recorded above.

![Original failed cockpit geometry and slice evidence](views/glazing-failure-before.png)

| Priority | Finding | Correction and release check |
| --- | --- | --- |
| Blocking: cockpit | On **both** sides, the forward windscreen joins the next pane without a light frame. The head-on view shows two hooked shapes. In side projection, the three intended cockpit panes make only **two substantial dark regions per side** in both the actual mesh and the replayed plate-1 toolpaths. The defect exists before slicing. | Rebuild the panes as one surface-aligned layout with a center post, continuous light frames between adjacent panes, and a distinct anti-glare panel below the glass. Check the original exterior and the final slice head-on, from each side and at the film angle. Require three distinguishable panes per side; target two local extrusion lines where a frame would otherwise disappear, documenting any scale compromise. |
| Blocking: upper deck | All three apertures on each side survive, so adding windows or changing the slicer alone is not the answer. They read as nearly square dots (about 1.3 × 1.4 mm in side projection) clustered too close to the cockpit. From the aft cockpit edge to the first light is 6.06 mm, only **1.64 times** the 3.70 mm upper-window spacing. The same gap in the [film exterior](https://impdb.org/index.php?title=File:2016-01-03_03h58_51.jpg) is roughly **five spacings**. The [period starboard photograph](https://commons.wikimedia.org/wiki/File:Evergreen_International_Airlines_Boeing_747-121_N473EV.jpg) also shows a door outline in this interval. | Reposition and reshape the three lights using the photographed nose, nose gear and hump as landmarks. Check the fore/aft gap and aperture contours in a camera-matched overlay. The five-spacing observation is an oblique image ratio, **not** a dimension to apply blindly. Resolve the door separately for each side; do not mirror the photographed starboard detail onto port without evidence. |
| Additional mismatch: paint | The [hangar front view](https://impdb.org/index.php?title=File:2016-01-03_03h54_43.jpg) and period photo show the dark nose panel beneath the framed glass. The model omits it. The aircraft photo shows dark above white above green; the model puts green **above** its narrow blue-black lower line. In the film exterior, the two broad bands and the flag below the upper lights are visible. | Match the film's band order, widths, wrap and major identifying marks within the four slots. Use the period photo for geometry, not to restore titles removed for filming or to infer exact film shades under night lighting. There is no basis here for adding a generic row of black passenger windows to the main deck. |

**What was measured.** The delivered `.blend` was reopened in a separate background Blender, without rebuilding it. First-hit side rays sampled the actual color bodies on a 0.025 mm grid. Independently, the deposited paths from the hash-identified 3MF below were replayed in layer order, including arcs, using declared tool and line width on the same grid. Ignoring specks below 0.12 mm², each side has five forward dark islands in **both** representations: two cockpit and three upper-deck. The front and adjacent glazing body IDs meet on the visible skin on each side. The G-code image estimates exposed color; it is not a photograph or a guarantee about filament bleed.

**Why the original review missed it.** The original forward windscreen was cut from a plan-view prism while adjacent panes were cut from separate side-view prisms. The curved skin received their intersections, not a common system of frames. The original path check marked a selected detail seen after one matching extrusion midpoint. Two touching black panes could both pass. Material presence alone is not a sign-off for shape, white-frame continuity, placement or livery.

**Challenge / defence / deliberation.** GPT-6.2 Sol challenged the merged glass and the missing surrounding cues. Claude Opus 5.5 agreed the join is in the model and challenged deriving window stations directly from one oblique photo. GPT-6.1 Sol rejected the original revision for likeness: the film establishes screen appearance; the exact-airframe photo supplements it where the film is unclear. The earlier fit evidence stands in its narrower scope. Candidate 10's later approval and remaining physical-print uncertainty are recorded above.

References inspected directly: the two linked film views in [IMPDb's 747-121(A/SF) entry](https://impdb.org/index.php/Die_Hard_2) and Alan McKnight's linked early-1990s N473EV photo at Prestwick (not a film still). The historical illustration contains only original model renders and a reconstruction of the originally shipped toolpaths. This original failure was corrected by candidate 10 above.

## Original digital assembly and slice review

Scope: a 200 mm N473EV display kit for a P2S/0.4 mm nozzle, maximum four filaments, static extended gear and a removable fuselage-bearing stand. The three reviews used GPT-6.2 Sol as challenger, Claude Opus 5.5 as defender and GPT-6.1 Sol for deliberation. No physical print was claimed.

| Checkpoint | Challenge and defence | Resolution |
| --- | --- | --- |
| Plan | Fewer pieces can weaken a root or pylon, a clean CAD socket can receive slicer support, and a round fuselage can roll in a saddle. Opus defended low part count only as a tie-breaker, conceding that load-bearing splits need representative slices before detailing. Its initial broad run timed out; only its subsequent scoped rebuttal counted. | Deliberation accepted early structural slices, one ordered cleanup/assembly simulation, a deposited-detail gate including 18 tires, and positive anti-roll geometry without a friction assumption. Physical testing is separate. |
| Shape and structure | The challenger identified a dorsal fin root too far aft and an abrupt wing/belly transition. The defender agreed on moving the visible crown intersection, not simply shifting a buried station; taper the correction to preserve tip and trailing edge. Both supported the sagittal body split and separate wings, pylons and gear. | Extended and faired the low fin stations, blended the belly, retained the split and 4.2 mm engagement. The exported fin first rises above the crown threshold at 150.2 mm (75.1% of length). See the [station comparison](views/reference-stations.png). |
| Actual fitting | A pylon pocket initially cut into the leading-edge skin; moving it aft resolved the mesh defect. Then the ordered sweeps found a pylon-front interference before seating and a wing tongue occupying part of a wing-gear socket. | Cut a longer pylon lead-in, supported the shallow outer socket with a small underside fairing, and moved each wing tongue/mortise 2.4 mm forward without shortening it. All 16 nominal placement paths now clear to the documented stop distance. |
| Final digital kit | The challenger accepted the digital evidence but required that sectional tolerance checks not be described as worst-case full-path sweeps, that sampled gaps not be described as guaranteed minimums, and that support removal, exact names and glue order be explicit. The defender concurred. | The deliberator accepted those qualifications and froze the printable geometry and two-plate slice. The [instructions](README.md#dry-fit-and-assembly) give the mapping and sequence. |

The structural sections cross 3 wing-tongue, 4 inboard-pylon, 4 outboard-pylon, 6 main-oleo and 5 nose-oleo wall paths. These counts establish deposited material at the probes, not a breaking load. G-code support occurs on the five gear groups only. Six direct saddle probes close at nominal seat height; the 17.93 mm stand margin after uncertainty is calculated rather than measured on a print.

Evidence: [mesh/path assembly checks](data/assembly.json), [sliced sections, fit and stand estimates](data/paths.json), [per-object mass](data/mass.json), [plate estimates](data/times.json). The exact delivered 3MF was reopened and re-sliced with matching named objects and filament assignments/grams on both plates.

`Boeing747-P2S.3mf` SHA-256: `439c259d88f9f7944811f27d7884ef5a2bf822502b216b6b13707f23e4e1a146`.
