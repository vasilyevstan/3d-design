# MERIDIAN 380 — design review log

Four independent reviewers judge each candidate on the same artifacts:
- the **lead** (binding ruler);
- the **challenger** (deposited paths, supports, fits, costs and gate logic);
- the **shape critic** (contours and likeness at matched scale);
- the **defender** (likeness gained against print cost).

A builder implements each binding correction with a gate and a negative control. The process is described in [aircraft-experts/PROCESS.md](../aircraft-experts/PROCESS.md). Newest candidate first.

## Release candidate N2 / kit-09: nose, nose gear, and the gear moving on the stand

Owner's request: "the nose and the front gear are not what they should be, also the model is not on the stand, it should be on a stand with rear gear moving."

| Artifact | SHA-256 |
| --- | --- |
| [AirbusA380-P2S.3mf](AirbusA380-P2S.3mf): P1 body, P2 flying surfaces, P3 powerplants, P6 rotors, P7 stand | `3d498d6cea60256b9aac84c2b6558a71f18ee7c99d529d020be2a54b489cfa3b` |
| [AirbusA380-gear-P2S.3mf](AirbusA380-gear-P2S.3mf): P4 white gear and doors, P5 gear legs | `1f9e34738e10607a65cbd291f6a9dd027f18a72b6a6b298595fe80ff7878f411` |
| [AirbusA380.blend](AirbusA380.blend), the inspection scene | `885100092ff340b83398b3aaf6d70525d3bb77a8201b77bc959afd88ecdb072b` |

Totals: 16:59:30 and 223.81 g including purge (caps 20:45 and 271 g). Airframe and stand take 16:16:56 / 222.40 g; gear and rotors 0:42:34 / 1.41 g. Kit-09 re-sliced both projects. Body P1: 9:46:37, 139.84 g, 197 colour changes, 0 isolated starts.

### What changed

| | Before (kit-07) | Now (kit-09) | Evidence |
| --- | --- | --- | --- |
| Nose skin | A separate nose host cut the radome and cheeks, leaving cheek scars, black socket cavities and wide belly seams (critic N02); 19,034 skin samples were more than 0.10 mm off. | The bay is cut from the belly only, at X 2.94–14.60 mm and \|Y\| ≤ 3.11 mm. The host part is gone; the leg's pivot pins snap into sockets in the body. | 58,342 samples within 0.076 mm. The export has 0 crossings, bowties and zero-area faces in all four colour volumes. |
| Nose leg and wheels | A flat rectangular slab leg (critic N03), and 0.438 mm treads on 45° cones with solid hubs (N04). | Leg try1w: 1.8° rake, round main fitting, steering collar, stepped piston, open torque links, a twin-wheel rotor with 3.49 mm tyres. The block is 2.50 mm long and trimmed to R ≤ 1.60 mm. | Block R 1.511 mm, 0.235 mm inside the tyre. Tyre-to-leg clearance over 360° of roll: 0.160 mm, ≥ 0.222 mm at the piston step with ±0.15 mm float, 0 penetrations. |
| Nose doors | Two large clamshell doors hung open like mandibles with the gear down (critic N01). | Two forward doors (open 62° for the fold, closed with the gear down) and two aft doors (open 69.2° beside the leg). | Open doors clear the whole gear sweep by 0.302 / 0.304 mm (0.152 / 0.154 mm after 0.15 mm hinge play). Closed doors clear the stowed gear by 1.637 / 0.817 mm. With the gear down, the aft doors clear it by 0.460 mm. Control: doors open only 45° fail (−0.252 mm). |
| On the stand | No evidence that the rear gear could move with the aircraft on the stand. | The body gear folds and unfolds by hand with the aircraft on the stand ([GIF](views/stand-gear-motion.gif)). | Over the whole arc, with ±0.174 mm peg play and the inboard doors at −85…−95°: ≥ 0.153 mm to the stand. Control: roof-stand-04 gives 0.000 mm. |
| Table stance | The nose rotor's 0.10 mm print flat faced down, so the nose pair floated 0.104 mm. | Rotors are posed tread-down; the flat-down case is disclosed. | 11 pairs within 0.05 mm, tread-down digital pose (largest gap 0.004 mm); centre of gravity 13.61 mm inside the contact polygon. |
| Kit gate | Reference plates were compared by move count. | Deposits are always compared per feature and tool (length, volume, width); move count is only a diagnostic. | Controls fail on every plate: deleted bead, half-width bead, wrong-tool bead, layer-41 walls shifted 0.03 mm, support moved 0.2 mm (N/A where a plate has no supports). |

### Final validation

| Reviewer | Verdict | Basis |
| --- | --- | --- |
| Shape critic | ACCEPT N02, N03, N04 | N03 on try1w: block R 1.511 mm, crisp 0.484 mm piston, open torque-link triangle, clean stowed fold 1.430 mm above the belly line. N02 and N04 accepted (pair width 3.260 mm). N01 (chin seam) and the aft-door hang are disclosed (E1, E2). |
| Challenger | Doors, stance and stand PASS; body and kit gate FAIL, resolved | The body findings (rim drops, pins starting on supports) were ruled by the lead as exceptions E3 and E4. Its kit-gate finding (a count-preserving deletion could pass; half-width and wrong-tool beads were missed) is fixed in `c3_kit.py` with the controls above. |
| Defender | ACCEPT after documentation fix | The geometry earns release: rounded tyres, recessed hubs, a stepped, raked leg and no clamshell doors; the cheeks within 0.076 mm against 19,034 samples over 0.10 mm before; 13:34 faster than kit-07 for +0.59 g. Its only objection was documentation (E1 0.42 mm², E3 1.12 mm printed seam, E4 wording), now fixed. |
| Lead | **ACCEPT** (binding), with exceptions E1–E6 | All three release conditions hold on the SHAs above: kit.json records the fair-08n body, the c3a/c3h doors and the try1w leg, and every gate passes on them; the challenger's fix is in place with its controls failing; README discloses E1–E5 below. |

**Exceptions accepted by the lead and disclosed in [README.md](README.md):**
- **E1:** with the forward doors closed, a chin gap 0.54 mm tall at X 2.90–3.60 mm (0.18–0.42 mm² of side daylight, depending on the sight-line band; 0.42 mm² is the larger) and a 0.56 mm slit at X 9.60 mm.
- **E2:** aft doors open to \|Y\| 2.288 mm exposed / 2.365 mm overall against 2.25 mm; they hang 0.55–0.71 mm against the real 1.9–2.1 mm.
- **E3:** the slicer drops 0.20 mm of the hinge rim at X 4.90 mm (layer 45) and 0.38 mm at X 4.43 mm (layer 48); the rim is 0.064 mm. The printed hinge seam therefore reaches up to 1.12 mm (0.739 + 0.38) locally, on one layer over a 0.2 mm band. Pins, webs and bores keep walls ≥ 0.448 mm over ≥ 274° (body pin/web and the door-side bore, c3h CAD).
- **E4:** support-anchored sacrificial pins; physical snip access unverified. Five Ø0.8 mm pins in the nose bay start on the tree supports across the normal 0.24 mm support interface, at (6.89, ±2.07), (7.44, ±1.21) and (2.71, 0); 0 isolated starts, and each connects to the body above. Four deposit 0.458 mm², the fifth 0.128 mm² at layer 42.
- **E5:** the leg block is 2.50 mm long against the ruled 2.10 mm, because at 2.10 mm the slicer drops the fork walls.
- **E6:** the reproducibility path tolerance is 0.025 mm when length, volume and width all match. Bambu re-plans one charcoal outer-wall seam on P1 layer 41 by 0.0213 mm on each slice; a 0.03 mm wall shift still fails.

Other disclosures: hinge seams 0.739 / 0.733 mm; nose tyre pair 3.260 mm wide against 4.139 mm, with a 0.860 mm gap against 1.488 mm; piston 1.20 × 0.54 mm; charcoal hubs. N05 (crown and brow dents) and N06 (window 1–2 pillar) are deferred. The lead's next candidates: the chin seam (E1), then the aft-door hang, the tyre-pair width, and N05/N06.

## Release candidate C3-SG01 / kit-07

| Artifact | SHA-256 |
| --- | --- |
| [AirbusA380-P2S.3mf](AirbusA380-P2S.3mf): P1 body, P2 flying surfaces, P3 powerplants, P6 rotors, P7 stand | `574417193a2c027513245a464bf475baff71642dd449fc8ea47a5a1463e58d57` |
| [AirbusA380-gear-P2S.3mf](AirbusA380-gear-P2S.3mf): P4 white gear and doors, P5 gear legs | `a4a288e0f51b8e7f896535cf667fdf072e8f5660a5d0329b6ee5cbc16151d588` |
| [AirbusA380.blend](AirbusA380.blend), the inspection scene | `9319e70e8cce1ea28b1b09f87e3f8cc09495f0accb09af8cab3ead4470b483b6` |

Totals: 17:13:04 and 223.22 g including purge. Airframe and stand take 16:18:41 / 220.17 g; gear and rotors 0:54:23 / 3.05 g. The caps are 20:45 and 271 g. Kit-07 re-sliced only the gear project: the airframe project's inputs (every part file, slot and setting) were byte-identical to kit-06, so its 3MF and gates were carried forward unchanged.

### Final validation

All four reviewers accept the kit-07 SHAs above. The lead's ACCEPT is binding.

| Reviewer | Verdict | Basis |
| --- | --- | --- |
| Shape critic | ACCEPT | Kit-06: 0/34 views mismatched, S03, S04 and the spinner closed. Nose-door change: the strut-slot hole is gone in the gear-up belly; the open span grows 0.35 mm; the inner-face relief is a close-up detail. |
| Defender | ACCEPT | D02 and D04 closed; D03 (door pose) disclosed. |
| Challenger | Confirmed after ruling R5e-T | An independent survey of all five wells, gear up, confirms every seam and opening below. P4 G-code: 0 isolated starts, one body per nose part. Open door span \|Y\| 8.7735 mm. Its two rejections were nanometre ties at designed clearances (Ø0.15000590 at the nose host joint, Ø0.25000191 at the body-gear junction); both pass under R5e-T. |
| Lead | **ACCEPT** (binding) | On airframe `57441719…` and gear `a4a288e0…`, with the disclosures in [README.md](README.md). |

**Closing the stowed belly (challenger finding C07).** On kit-06 the challenger looked up through every well with the gear stowed. It found openings at the wing-gear doors (0.28–0.35 mm), a 1.93 mm hole at the aft end of the nose bay, and 0.55–0.77 mm nose seams. The lead's rulings:
- **C07:** designed seams between moving parts and the skin up to 0.25 mm are panel lines; anything else must be ≤ 0.15 mm.
- **R5e:** the nose doors are extended over the strut's fold slot. Covering the slot forces the open span to 17.55 mm (cap 8.78 mm a side). Nose door seams up to 0.65 mm are disclosed, because the hand-swung doors need 0.45 mm play.
- **R5e-F:** door-to-host fold clearance ≥ 0.130 mm and an aft seam ≤ 0.70 mm are accepted and disclosed.
- **R5e-G and R5e-H:** islands removed from the fill must not leave slivers. The one 0.06 mm knife edge left is judged on the print: the slicer drops it except for one attached 0.14 mm wall end.
- **R5e-T:** closure caps compare at 0.001 mm.

### Review round on kit-05

| Reviewer | Verdict | Main findings |
| --- | --- | --- |
| Challenger | REJECT for release | C01: 14 engine starts in mid-air (spinner tips, core cowl at L72). C02: with the gear down, the stand neck sat 0.073 mm from the body-gear inboard doors, less than the 0.174 mm peg play. C03: a wing trailing-edge start at L492. C04: reproducibility not shown. C05/C06: documentation. C07: an internal nose roof relief. |
| Shape critic | ACCEPT WITH FIXES | S01: the nose doors read as "mandibles" with the gear down (17.2 mm span, ears to Z 13.49). S02: boxy bogies and the wing-strut kink. S03: the body-door hinge rod 0.259 mm proud. S04: the wing leg proud when stowed. S05: windshield-brow dents. S06: the nacelle 1.49 mm long. |
| Defender | ACCEPT WITH FIXES | Back the floating starts, give the neck clearance and pose the nose doors properly. Do not redesign the trucks: the risk to the journals and snaps is high for a gain seen only in close-ups. |
| Lead | ACCEPT WITH FIXES (binding) | Corrections R1–R6 below. S02 and S05 were rejected for this round, and S06 was deferred; all three are recorded as remaining differences. |

### Binding corrections and results

| | Correction | Result | Gate (delivered G-code or posed parts) | Negative control (fails as required) |
| --- | --- | --- | --- | --- |
| R1 | Nose doors: confine them to the belly aperture and hang them flat | **Fallback B: doors kept, disclosed** | The 2.40 mm hinge cap was infeasible, because the nose wheel envelope needs the hinge at y ≥ 2.97. The lead's amended R1-b variant (hinge at y 3.00) failed three ways: the door swing cut 2.03 mm³ of fixed skin, the R0.45 sockets broke the skin by 0.18–0.19 mm, and the open door reached X 2.205 mm against a 2.50 mm limit. The ruled fallback B applies. | The doors6 door at 90° fails the tighter bounds (X 1.548, \|Y\| 8.601). |
| R2 | Back the engine starts | PASS | P3 has 0 isolated starts and one body per engine. Each spinner is flattened to Ø0.6 at Z 1.43 and carried by a Ø0.8 white pin from the bed. A white tube (r 2.686, wall 0.5, Z 3.69–9.0) carries the core cowl down to the fan, in the white slot already printing on those layers. Cost: 3:58:47 / 54.27 g / 114 changes (was 4:00:10 / 55.14 g / 116). | Unbacked inlet: 0.408 mm² at L12, and 1.00 mm² at L72. |
| R3 | Gear-down stand clearance | PASS | Neck relieved by the swept inboard doors + 0.45 mm. At nine peg-play offsets × door angles −85/−90/−95°, the minimum gap is 0.170 mm (≥ 0.15). The neck section keeps 92.3 %, and the stand weighs 12.28 g. | Unrelieved stand: 0.000 mm. |
| R4 | Wing trailing-edge start | PASS | A 0.30 mm ramp (0.18 mm³) under the outboard canoe. P2 has 0 starts. | Run 7 wing: 0.218 mm² at L492. |
| R5a | Wing leg proud when stowed | PASS | The leg sits 0.065 mm inside the wing outer skin, with section 0.830 mm (≥ 0.8). | Run 7 leg: −0.003 mm. |
| R5b | Body-door hinge rod proud | Fallback | Raising the hinge recessed the keel edge by up to 0.90 mm. Instead the rod's underside is flattened flush: 0.000 mm proud and 0.000 mm³ outside the skin on 28,528 rays. The section is 0.498 mm and the bearing arc 208°. | Run 9c door: 0.296 mm proud. |
| R5c | Wing-gear door seams (C07) | PASS | The door's end faces are cut flat to a 0.20 mm gap, and the hinge relief is kept off the end walls. Every wing-door seam is 0.200 mm. The 0.18 mm strips along the leg slot equal the fold clearance and are ruled a designed seam. The blind fold recess (Ø2.09 mm, about 2.6 mm deep) is disclosed. Only the door part changed. | Run 8 door: 0.350 / 0.303 / 0.280 mm. |
| R5d/R5e | Nose bay open from below when stowed (C07) | PASS with disclosures | The doors are extended aft to X 14.75 mm over the strut slot, and the host bay is filled. The x 15.97 hole is filled and fill islands are removed by cutting columns from the fill. Openings that are not seams: 0.150 mm. Seams: aft 0.673, side 0.645, front 0.485, hinge 0.438 and centre 0.200 mm. Fold clearance after play: door to host 0.229 / 0.198 / 0.229 mm; gear to fill 0.174 mm; stowed gear to closed door 0.146 mm (disclosed). Flush 0.000 mm. Insertion passes. P4 has 0 isolated starts. | doors6 (Ø1.93), doors trimmed to the old span (Ø1.92), doors ending at X 14.25 (Ø0.57), fill deleted (Ø0.60), the try3e islands (2 at L45). |
| R6 | Documentation | Done | [README.md](README.md) gives the kit-07 totals and SHA-256s, the status "digitally validated; not physically printed", the compromises and the checks not performed. P1's "−2.495 mm" is a move statistic: both plates place the body at Y 120. | — |

**Reproducibility (lead ruling with addendum Repro-b).** Every plate gate runs on the G-code packed in the delivered project. Each project is then reopened and re-sliced; the result must meet three conditions:
- identical time and grams;
- deposits that match layer by layer: a footprint symmetric difference ≤ 0.01 mm², or paths within 0.02 mm of each other (two-way per-feature Hausdorff) with path breaks on the original lines;
- per-feature lengths within 0.01 mm.

Where the moves differ, the strict gates are re-run. Kit-06 passes on all 7 plates, with P1 at 0.0054 mm² and P4 at 0.0001 mm²; kit-07's re-sliced gear project passes with P4 at 0.0010 mm². Deleting a bead, or moving a support bead by 0.2 mm, fails as required. On plates without support beads (P2, P3, P6, P7) the moved-support control does not apply and is recorded as N/A. In the kit-06a pre-run, one P1 layer differed by 0.25 mm², but its paths moved by only 0.011 mm; that case is why Repro-b was ruled.

### Remaining differences (ranked by visibility)

1. **Nose doors.** Gear down: a 17.55 mm span, ends on the radome cheeks to Z 13.47 mm, 0.72 mm ahead of the bay; the nose bay is open. Gear up: seams up to 0.673 mm. There is a faceted relief about 0.3 mm deep on the doors' inner face, and the stowed gear clears the closed doors by 0.146 mm after play. A 0.06 mm fill knife edge inside the bay prints as one 0.14 mm wall end.
2. **Gear shape.** The trucks read boxy and the wing strut has a 1.24 mm kink. The inboard body-gear doors hang below the belly with the gear down. The bogies have no airborne tilt.
3. **Nacelles and tail.** The GP7270 nacelles are 1.49 mm long, and the tail cone has a 16.5° crease.
4. **Surface.** Windshield-brow dents, visible in the grey close-ups only.
5. **Wing-gear recess.** A blind recess (Ø2.09 mm, about 2.6 mm deep) beside each stowed wing leg.

## Development history (summary)

- **Candidates 1–2: split body and complex gear.** A two-half fuselage with captive sliding covers, cartridges and multi-part nose locks. The deposited-path checks rejected one mechanism after another: starts in mid-air, supports trapped in journals, covers that lost their guides, a 13-part nose unit. The owner ruled them overcomplicated.
- **Candidate 3: one-piece body.** One continuous 200 mm four-colour body on tree supports replaced the halves.
  - The faired skins (fair-01 to fair-07b) removed the wavy bands, the transverse trough at the wing root and the forehead peak; the trough's peak turn fell from 34.4° to 11.1°.
  - The C11 nose fixed the windshield, the cheeks and the lower-nose seam.
- **SG01 simple gear.** Each unit was cut to one fixed host, one leg with integral pins and a flexure detent, snap-in twin-wheel rotors and at most two doors. Each unit was built and gated by its own builder, with fold sweeps, insertion, detent strain and a strict slice.
- **Stand.** A roof-keyed swan-neck stand, sliced to a 0.15–0.25 mm peg fit and relieved locally for the gear-down doors.

The working records (briefs, every review and ruling, rejected runs and diagnostics) are kept outside the repository. Only the accepted kit and its evidence are published.
