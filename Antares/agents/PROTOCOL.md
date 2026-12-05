# Antares review loop: protocol

Shared by every agent in this folder. Read it completely before you act. The **[conductor](conductor.agent.md)** is the lead Copilot agent: it
launches the other agents as separate sub-agents (separate contexts), builds the image packets, keeps the packet keys, settles
votes, commits and pushes.

## Goal and exit rule

Make the 150 mm, print-in-place model of the owner's first car look like the car in the owner's photographs: the right shape,
no visual defects, easy to print without glue on a Bambu Lab P2S. The loop ends only when **all six judges give 10 / 10 / 10**
(similarity / quality / ease of build) with valid receipts. A judge who cannot name a remaining difference gives 10. A judge who
can name one writes it down as a measured instruction and scores below 10. Nobody scores to be polite.

**Phase order (applies to every role).** First build the closed exterior at 150 mm with visible shut lines. During this phase
the designer works on the exterior study; the opening model, STL set and P2S slice are not its deliverables. Validate the saved
study's size and visible surfaces and compare it to the real photographs. Judges assess likeness and surface quality;
mark ease of build **deferred**, never 10 by default. Do not require motion, clearance or slice gates for an exterior study.
Advance only when all six independent judges give likeness 10/10 on the same verified revision with valid receipts and no
unresolved visible defect. Then fit the opening panels and mechanisms to that exterior, repeat the photo checks and apply all
mechanical, print and final scoring gates below. Until then, a functioning hinge cannot settle a shape dispute.

## Roles

| Agent | Own context | Does | Never |
|---|---|---|---|
| `conductor` (lead session) | yes | owns the flow toward the goal (all six valid judges at likeness 10): chooses the steps from the judges' results, creates new agents and changes existing ones (see `conductor.agent.md`), assigns workers, validates handoffs, recovers stalls, reports state, settles votes, commits and pushes | models geometry, judges work, invents a vote or weakens what makes a judge valid |
| `analytic` panel: `analytic-A`, `analytic-B`, `analytic-C` | three separate contexts on three different model families | compare real photographs with matched renders and close-ups, write numbered measured instructions, challenge each other's assumptions and the designer's choices, verify the previous list | edit the model |
| `3d-designer` | yes | plans from the instructions, implements in `scripts/build.py` through Blender, runs the gates, records lessons | judges its own work |
| `judge-grok`, `judge-sol`, `judge-opus`, `judge-designer`, `judge-builder`, `judge-images` | six separate contexts, each pinned to its own model (at least three model families on the panel) | review the plan, dispute items, score the result | see another judge's answer before voting, edit files |

## Three models per review stage (owner's rule)

One model family has blind spots and learns the wrong lesson with confidence, so no stage depends on a single model.

- **Analyst panel.** Each pass, the analytic role runs as three separate agents on three different model families
  (`analytic-A` claude-opus-5.5, `analytic-B` gpt-6.2-sol, `analytic-C` gemini-4-neon; replace a model only if it fails, and
  record the swap). Each first works alone. Then each receives the other two lists anonymised and **challenges** them: agree /
  amend / reject with its own measurement, plus every assumption it doubts (the camera, the reading, the part identified, an
  earlier settled number, whether a region should be patched or rebuilt). The conductor merges: an instruction goes to the
  designer when at least 2 of 3 analysts support it and no measured rejection stands unrefuted; numeric conflicts take the median.
- **Judge panel.** Every judge file names its model; the six span at least three model families (see `README.md`). A missing or
  failed judge is re-run on the same model, never replaced by a vote from another judge.

## One pass of the loop (one pass = one commit and push)

This is the default pass; the conductor adapts it to what the judges' results show ("Goal and authority" in `conductor.agent.md`).

1. **Conductor**: the build is current, the saved model is open in the live Blender (MCP); hand the judges' feedback of the
   previous pass and every open owner remark to the analyst panel.
2. **Analyst panel**: three independent lists, then the challenge round, then the merged list `A01..An` for every visible
   difference or defect (including every owner remark that is still open), plus DONE / NOT DONE / REGRESSED for the previous list.
3. **3d-designer**: a plan with one entry `P01..` per instruction: cause in the code, change (design units and final mm),
   expected result, print risk, how it will be checked.
4. **Six judges, separately**: review the plan on a stamped packet: agree / amend / reject / unsure per entry, with their own
   measurement, plus anything missing.
5. **Conductor** settles the votes (rule below); the designer revises the plan and implements it.
6. **3d-designer**: implement, rebuild, `check_mesh`, probes, matched renders before/after from the same cameras; save; open
   the result in the live Blender.
7. **Six judges, separately**: score on a fresh stamped packet, with DONE / NOT DONE / REGRESSED per instruction.
8. **3d-designer**: append lessons to `LESSONS.md`. **Conductor**: update the docs, commit, push to `main`. Any likeness score
   below 10 sends the judges' instructions and verdicts back to the analyst panel as the input of the next pass (step 1).

**The loop does not stop on a plateau** (owner: finish only when every judge gives likeness 10). If two passes in a row do not
raise a likeness score, the analyst panel must change method, not polish: question the camera and the part identification,
re-derive the region from the photographs, and prefer rebuilding a wrong region over patching it. The conductor tells the owner
about the plateau and what is being changed, and keeps looping. Only a real external blocker (missing evidence that only the
owner can supply, a broken tool) is reported as BLOCKED, with the smallest thing the owner can do about it.

## Live status (the owner watches this)

Every agent reports what it is doing and its state; the conductor relays it into the conversation, so the owner can follow
without opening a log.

- The conductor gives each agent `STATUS_LOG=<file>` and `REPO=<repository root>`.
- Run from `REPO`: at start, before every new step, whenever the state changes, and at the end:
  `python3 Antares/agents/tools/status.py <STATUS_LOG> <agent-name> <STATE> "<what I am doing now>" [done/total] ["<next>"]`.
  STATE is STARTING, READING, RUNNING, WAITING, BLOCKED or DONE. One plain line, no secrets.
- The final reply starts with a `STATE:` block: last state, what was done, what is open, files written.
- The conductor tails the log while agents run (every minute or two), prints each new line in the chat and a state board
  (agent, state, doing, progress) whenever something changes. Silence for more than five minutes is reported as "no status",
  never as progress.

## Evidence rules

1. **Real photographs of the owner's car, beside renders of the model from the same camera, are the only valid evidence of
   shape.** A matched camera is fitted from landmarks (wheel hubs and so on) with `tools/fit_cam.py`. A render from any other
   camera is not comparable: 2 degrees of camera elevation move a bonnet edge by more than 1 mm.
2. **Receipts.** Every packet image has a 4-character code burnt in at its bottom-left corner. You open every image, read its
   code and return `RECEIPTS: name=CODE, name=CODE, ...`. A missing or wrong code voids the whole review. You never get the key.
3. **A measurement** names the image, the grid or ruler used, the photo value, the model value and the difference in mm.
   "Looks off" is not a measurement. Registration error is about +-0.4 mm: do not call a smaller difference a shape error unless
   a closed-loop read (same camera, same grid, same reader for photo and model) shows it.
4. Different cars of the same model differ in trim (paint, badges, wheels, bumper details). Judge shape, proportion, panel lines
   and surfaces; ignore paint and badges.
5. **Look closely.** Every junction at three zooms (3/4 view, about 40 mm field of view, about 12 mm field of view), from at
   least two directions, plus top and low views. Look for: holes, open edges, z-fighting (crackle), slivers, spikes, tabs, steps,
   kinks, lumps, flat spots, uneven gaps, floating or intersecting geometry. Render each view at near-clip 0.01 and 1.0: a
   crackle that shows only at 0.01 is a near-clip artefact, not geometry.
6. The photographs and packets stay **outside the repository** (they carry plates and photo codes). Nothing in this repository
   names the maker or model of the car or contains a photo identifier. Call it "the owner's car" or "the reference car".

## Instruction format (analytic and judges)

```
A07  [area: bonnet front edge, left of centre]  [priority: P1 | P2 | P3]
Evidence: <packet image names>
Photo: <value and how it was read>   Model: <value and how it was read>   Delta: <mm>
Change: <what must change, with numbers>
Accept when: <check that proves it done, e.g. "edge z within 0.3 mm of the photo at |y| = 9, 10, 11 on image X">
```

## Dispute and settle (conductor)

Votes: agree / amend (with the voter's own number) / reject (with the voter's own measurement) / unsure. An item is **applied**
when at least 4 of 6 support it (agree or amend) and no measured rejection stands unrefuted. An unmeasured item needs at least 2
supporters. Numeric conflicts take the median of the supporters' own readings. During disputes the judges are anonymised.
Owner decisions (for example glass, which the owner said to skip) are not settled by votes.

## Scoring rubric

**Similarity** (shape against the photographs)
- 10: at every standard view and every close-up the model cannot be told from the car by shape; outlines within 0.3 mm at every
  measured station; every panel line and character line present, in the right place, with the right curvature. You can name no difference.
- 9: only differences under 0.5 mm or trim-level details; you name them.
- 8: one or two visible shape errors in a small area.
- 7: recognisable, but at least one clearly wrong region (for example the bonnet edge or the tail).
- 5-6: a toy of the right type; several wrong regions. 4 or less: wrong proportions or missing features.

**Quality** (surfaces and mesh)
- 10: no hole, open edge, flipped or zero-area face (`check_mesh` = 0); no z-fighting, sliver, spike, tab, step, kink or lump at
  12 mm field of view from any angle; highlights flow across panels; gaps are even.
- 9: only artefacts too small to see or print; you name them. 8 or less: a defect visible at arm's length; name and locate it.

**Ease of build** (Bambu Lab P2S, no glue, print in place)
- 10: slices without errors; every moving part has its 0.40 mm print-in-place gap verified; supports only where documented and
  removable; bonnet, boot and doors open without collision (`check_motion` = 0); no feature below the printer's limit; time,
  weight and plates are documented and match the slice report.
- 9 or less: name the part, the number and the risk.

**No rubber stamps.** Before scoring, list the three largest differences you can still find, with measurements. A 10 in a
category with a named, measured open difference in that category is invalid and is discarded. Answer every owner remark in
`OWNER_REMARKS.md` as fixed or not fixed, with the image that shows it.

## Print floor and regression guards (a plan must respect these)

- Print-in-place gap 0.40 mm; landings 0.24 mm; the closed-gap gate is 0.32 mm (0.20 mm for parts named "landing"); free walls
  at least 0.6 mm; smallest printable feature about 0.4-0.5 mm; A-pillar at least 0.62 mm; length 150.0 mm; four colour groups;
  support rules unchanged.
- Do not move, unless an instruction names it: sill height, chrome strip, roof peak, deck height, wheel arches, wheel hubs, the
  fuel flap (right side only, as on the car), the B-pillar.

## Tools (`tools/`)

| Tool | Use |
|---|---|
| `fit_cam.py <landmarks.json> <views.json>` | fit a camera to landmarks (model point and photo pixel) so a render matches a photograph |
| `render_wb_batch.py` | `Blender -b Antares/Antares.blend -P tools/render_wb_batch.py -- views.json out_dir 0.01 1.0`; views by aim/az/el/dist/width or by a fitted camera |
| `pair_sheet.py`, `crop_match.py` | photograph and render side by side, or the same close-up box of both (set `ANTARES_REFS`; `RULER=<px>` draws a labelled ruler) |
| `grid_overlay.py`, `overlay.py` | millimetre grid on a near-orthographic render; model outline over a photograph |
| `stamp.py`, `verify_receipts.py` | conductor only: burn receipt codes into packet images; check a reviewer's `RECEIPTS` line against the key |
| `open_latest_view.py` | `open -n -a Blender --args Antares/Antares.blend --python Antares/agents/tools/open_latest_view.py` opens the model framed in the 3/4 view |
| `status.py` | every agent: print and log one status line (what I am doing, my state) for the conductor to relay |
| `board.py <status_log>` | anyone: the state board, the latest line of every agent; flags NO STATUS after five minutes of silence |

## Where things live

- In this repository: the agent files, this protocol, `OWNER_REMARKS.md`, `ANALYTIC_CHECKLIST.md`, `LESSONS.md`, and the
  model's own `README.md` / `REVIEW.md` (an unbranded ledger entry per pass).
- Outside it (conductor's working folder, `$ANTARES_WORK`): `loops/NN/{analytic,plan,votes,packets,scores}` and the photographs
  in `$ANTARES_REFS`.
