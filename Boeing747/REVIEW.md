# N473EV — review decisions

## Source-comparison rebuild: accepted for digital release (candidate 12)

The user rejected candidate 10 (`35379e5`) as low quality, with messy windows, and asked for passenger windows along the body. We compared it side by side with same-airframe photographs of N473EV and *Die Hard 2* film stills. The references were used locally and are not redistributed here.

**Passenger windows.** N473EV was a 747-121(A/SF) freighter conversion. The photographs and the film stills show a plain main deck with no passenger window row. All three reviewers agreed to follow the source. A main-deck window row is available as an explicit, non-accurate variant if requested.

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
