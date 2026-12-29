# Car model process

The rules below were ruled binding by the lead in round 18 (P1-P10) and apply to every candidate.

## Round 21 loop: coarse to fine (supersedes round 20 rules 6 and 8 where they conflict)
Adopted after the owner's "half a millimetre changes do not change anything; talk in centimetres, then finetune"
(Antares r65). Steps 165–174 each moved ≤ 0.8 mm through a chain of eight local warps and the owner saw no change.
1. **Size floor per cycle.** The first cycle on an owner remark changes the form by ≥ 1 mm model (≈ 3 cm real) or
   changes a surface class (a radius ×2 or more, crease ↔ roll, curved ↔ straight). Changes under 0.5 mm wait for a
   fine cycle, which starts only after the owner confirms the form. Every finding and every change is stated in model
   mm **and** real cm.
2. **Coarse to fine, in this order:** silhouette and sections → surface class (radii, flats, creases) → lines (shuts,
   edges) → trim and lamps → finish. A later stage never compensates for an earlier one.
3. **One script per region, no chains.** A region is owned by one script that regenerates it from its curves and
   sections. The next change edits those curves and re-runs the same script. A second script that moves the same
   faces is not allowed. A region already carrying a chain is collapsed into one region script before any new
   change. Normal edits are never used to hide a shape fault.
4. **Highlight-based review.** Every comparison uses one fixed glossy studio look (the same on both sides) and one
   neutral grey. Reviewers judge the highlight flow (roll, shoulder, flats) at whole-car size before any number.
   Outline and line gates certify position only, never a surface.
5. **Time box.** A cycle runs ≤ 6 h from ruling to owner preview. The owner sees a labelled photo | before | after
   sheet every 2–3 h while a cycle builds, and a visible result in ≤ 6 h. If a cycle has produced nothing visible at
   6 h, it stops, is reported, and the approach changes.
6. **Owner decides ties.** Blind A/B (null tie, must-lose loses) stays the shipping test. A coarse candidate that
   ties blind but hits its measured targets in two registered photographs is not reverted. It goes to the owner as a
   named variant next to the previous one, by SHA, and his choice wins. A blind rule must not select for the
   invisible.
7. **Panel economy.** The panel deliberates once per owner remark. The rest is lead ruling → builders → lead and one
   reviewer validation, each phase ≤ 30 min. Two builders may work in parallel only on disjoint write sets named in the
   ruling.
8. **References and inspiration.** Each owner remark may add up to five free-licence references to the run's
   `refs/` with `SOURCES.md`. Illustrations and other cars are proportions and shape only: unregistered, never
   dimension targets, never votes on equipment. The owner's own photographs win.
9. **Owner questions first.** A large visible element no owner photograph resolves (for example a raised wing against
   a rolled lid) goes to the owner as one question with the crops before anyone builds it.

## Round 20 loop: design first (Phase A; supersedes the round-19 loop, gates and scores below)
Adopted after a five-model review of round 19 (Antares REVIEW.md, Step 60). Round 19 drew a station table, then
designed the shape through 37 Blender builds on a cage fitted to traces. Round 20 finishes the design in 2D first and
builds it once.
1. **References.**
   - Registered cameras for every usable photograph (residual stated).
   - Points triangulated from several photographs of the same body (kept only at a residual of ≤ 0.3 mm).
   - The factory dimension drawings and studio views.
   - Photographs, brochures and drawings stay outside the repository.
2. **Design stage (2D, plain Python, no Blender).**
   - About 13 B-splines (≤ 10 control points each) in one design file, every line typed (crease, shut, step, inset,
     proud) and sourced.
   - Four sheets with one pass mark each (M2 = two-sided p90 line distance on the registered views):
     - body curves ≤ 0.5 mm;
     - line layout ≤ 0.5 mm;
     - face at 4:1 ≤ 0.4 mm;
     - tail at 4:1 ≤ 0.5 mm.
   - The previous model's curves must fail each sheet (the sheet's control).
   - Each sheet's required rows are frozen in a roster outside the candidate. A sheet fails when one is missing, not
     finite or demoted to "shown only".
   - Judged traces are checked once on a raw crop, and tied to an independent witness, such as a triangulated point,
     where one exists. A trace that runs on past its line is judged on a declared span, both ways, with no distance
     cut-off.
   - No 3D until all four pass. The sheets are published as a design book without waiting for the owner; his word
     reopens a sheet.
3. **Build stage.**
   - **The body:** one mirrored, regular subdivision cage (spacing ≤ 1.3:1), fitted to the design curves themselves.
     - A least-squares fit with a bending penalty, switched off across declared creases, steps and shuts.
     - Never interpolated through targets generated between the curves.
     - No fitting to traces, no Booleans, no decals.
   - **Rejection test first:** before any full build, fit the bare skin alone (minutes, not hours).
     - It must be fair, keep every curve and protected row, and have 0 crossings.
     - A curve the fit cannot honour is a contradiction in the sheet: fix it there.
   - **Insets in the same skin:** shut lines 0.45 × 0.25 mm, strips +0.30, lenses −0.25, grille −0.6, all cut as edge
     loops of the mesh.
   - **Holes:** arches and the open windows are holes in the cage.
   - **Separate parts** (keyed 0.2 mm): wheels, mirrors, handles, exhaust.
   - **Fallback:** a region that fails twice becomes a panel from the same curves, jointed inside a shut groove.
     - Grafting another model's panel is allowed only after the joint step has been measured at ≤ 0.20 mm along the
       whole joint, before any graft code is written.
   - **A 3D fault is fixed in its sheet.**
4. **Checks (fixed list).**
   - M2 to the design;
   - third difference along grid lines ≤ 0.03 mm;
   - zebra continuity across joins;
   - 0 crossings and 0 open edges;
   - dimensions and track per axle;
   - trim-to-host gap ≤ 0.05 mm.
   - Print gates wait for Phase B.
5. **Evidence per cycle and STILL-WRONG.**
   - Photo | best | candidate at side and front three-quarter (neutral grey, then dark green), a zebra crop of the
     worst join and one numbers line.
   - The challenger ends every round with STILL-WRONG: the worst view, the three largest residuals in mm (never
     "none"), what was NOT JUDGED, and which owner remarks are still visible.
   - No ratings. Only the owner says 10/10 or done.
6. **Ship and growth rules.**
   - Ship only a change visible at whole-car distance with no protected cue lost: commit, push to `main`,
     fast-forward the owner's checkout, reload his Blender (`tools/show-blend.sh FILE`; never a second Blender app).
     Otherwise revert.
   - Two cycles without a visible gain change the approach (back to the sheet, or the region fallback). Never answer
     with a new gate, a new metric or a dispute under 0.3 mm.
   - One builder and one challenger per round. The full panel only at the first design-book exit, the first build,
     each owner remark and every fifth cycle.
7. **One loop per car.**
   - Before dispatching a packet, read `git log` on `main` and the latest REVIEW Step's STILL-WRONG list. If another
     session is already working on that region, or has it next, pick a different one.
   - Build each packet as a script that runs on any base. Before publishing, re-run it on whatever `main` holds.
   - Stop a packet as soon as it is overtaken. Also stop it once the change it can still make is below what a
     control-valid blind reviewer can see.
8. **Admission before a builder.**
   - A shape item needs the same 3D cause in two registered photographs, measured on the outer contour.
   - A forecast at whole-car size must clear the visibility floor with margin (connected pixels at |ΔL| > 15).
   - Find which rows or material own the fault. If it sits on pinned feature rows, run a read-only diagnostic
     first, not a fairing packet.

## Round 19 loop (Phase A; superseded by round 20; it superseded the round-18 loop and region rebuilds below)
Adopted after five models deliberated the owner's "more skewed and way worse" (Antares REVIEW.md, Step 50). It is the
aircraft method applied to a car:
1. **Orthographic truth first.** A blueprint at final scale in side, top, front and rear views:
   - from the factory dimensions, free period drawings of the same body, and the photographs projected through
     their registered cameras;
   - plus a **station table**: for each x, the heights of sill, belt, shoulder, window line, roof, bonnet and deck,
     their half-widths, and the crease lines as 3D polylines.
2. **One shell.**
   - One continuous, mirrored quad subdivision surface, with no separate body pieces.
   - Feature lines are edge loops with crease supports, placed from the table by script. Tweaks happen inside the
     table, not by hand.
   - Trim, lamps and wheels are separate objects only where the real part is separate.
3. **Each iteration:**
   - automatic checks: exact symmetry, dimensions within 0.3 mm, wheel axis, manifold;
   - one fixed whole-car contact sheet: the photo pairs with outline overlays, the ortho views against the
     blueprint, and the owner's viewpoints;
   - **one** rotating vision reviewer, who says better or worse than the best so far and names up to three
     differences.

   Worse means revert. Better means commit, push to main and reload the owner's Blender.
4. **Stage exits** (blueprint, clay, surfaces, details, polish): a short three-model look. The owner is told but not
   waited for (R36).

~~Dropped: crop millimetre gates, negative controls, per-candidate gate scripts and long rulings.~~ Superseded for
Phase A by the review37 lead ruling (Antares REVIEW.md, Step 57): see "Round 19 gates, scores and acceptance" below.

## Round 19 gates, scores and acceptance (review37 ruling §§3-6; superseded by round 20)
- **Gates with negative controls.** `Antares/scripts/checks.py` + `gates.py`, run by `iter.sh` (fail-closed: fresh
  folder, `--python-exit-code 1` on every Blender call, hashes). S1 strict render self-crossings (whole <= 234, may
  only go down; 0 in each packet box), S2 non-feature chord departure (two orthogonal 2 mm chords, <= 0.25), S3 seat
  air at designed attachments (<= 0.10), S4 path continuity (step <= 0.30, shared endpoints <= 0.02), S5 trim/host
  crossings (0), S6 near-coplanar visible pairs (0), plus the item gates of each packet. Each gate's first negative
  control is iteration 37, which fails it; the C21 controls (`CHECKS_CONTROL=noskins|axle1y|nolens|allflat|proxy|
  bfenotch`) each fail their own row. `GATES_SCOPE=<packet>` makes that packet hard; other failing rows are OPEN and
  fail only when worse than `agents/ref/gates-37.json`.
- **Evidence.** `Antares/scripts/rig.py`: photo | previous | candidate at >= 2000 px per panel, 1:1 crops of each
  packet box, a neutral geometry pass (one grey gloss, no cabin tub), a flat-normal pass, zebra and rake per box.
  Thumbnails are not scored.
- **Scores (two axes, per view).** Likeness L and integrity I separately, in each of the 4 photo views and each
  affected owner camera. Anchor: the owner scored iteration 24 at 4/10. Scale: 0 unusable; 3 a car of this class with
  many cracks, kinks and floating parts; 4 = iteration 24 as the owner sees it; 5 recognisably the owner's car with
  obvious wrong features or joins at whole-car distance; 7 convincing, differences visible on inspection; 9
  differences only in close-ups or deliberate choices; 10 indistinguishable at whole-car distance and in 1:1 crops and
  free of surface and interface defects.
  - Every score above 4 lists the concrete misses (with locations) holding it below the next point; a score with no
    misses is void. A move of more than +1.0 in one candidate must cite a measured change, else it is void.
  - No means: report the per-view table and the worst view.
  - A critical gate (S1-S6) failing in a region visible in a view caps I in that view at 4. L above 6 needs the
    outline within the registration residual in that view.
  - Reviewers state registration residuals, other-car or reference limits and what they did not inspect.
- **A/B is separate from scores.** Blind, randomised and counterbalanced X/Y pairs (whole views and box crops) by at
  least two reviewers of two lineages, never shown their own earlier scores. A null pair (two renders of the same
  blend) must tie and a bad control (iteration 37 with the boot shut path lifted 2 mm) must be judged worse, else the
  run is void. A/B is never converted into a score.
- **Iteration BETTER** (commit, push, reload) needs all five: in-scope gates PASS (S1-S6 in its boxes); no inherited
  OPEN row worse; no protected-cue (P01-P12) regression in before/after pairs; the blind A/B above prefers the
  candidate in the packet's views and is not worse elsewhere; the lead names the visible change in mm. SAME is not
  shipped; WORSE reverts. Scores never decide acceptance.
- **Only the owner declares 10/10 or a finished exterior.** While any critical gate fails anywhere, no report calls the
  model near-final, 7+ or finished. The round-19 scores 7.3-8.3 (iterations 35-37) are void as absolute likeness: they
  were relative A/B thumbnail scores.

## Panel (P1)
- Four reviewer contexts from two model lineages: lead, challenger, defender, shape critic. The main session is the
  builder. Independence is per context, not per model family.
- Every claim carries an image and its location, or a probe number with its method.

## The loop (P2-P4)
1. **Brief / ruling** (lead). A binding plan for one candidate: 2-6 numbered items, each with a target read from a named
   photograph, exact numbers, the file and function, a gate with negative controls, and ordered fallbacks.
2. **Plan challenge.** Reviewers vote per item `AGREE | AMEND | REJECT | UNSURE` and name what is MISSING.
3. **Final ruling** (lead). Settles every AMEND and REJECT with a number. This is the spec.
4. **Build** (builder). Implement the spec exactly in the build script, build headless, run every gate, render the review
   packet (glance pairs, owner views, before/after). Three build attempts per item, then the item's ruled fallback; when
   the fallbacks are used up, a DISPUTE goes to the lead (answer within 30 min: decide, defer or remove the item). Gates
   are never weakened to pass.
5. **Validation.** Each reviewer: `VERDICT: ACCEPT | ACCEPT WITH FIXES | REJECT`, the three largest remaining
   differences in mm, and the answer to each owner screenshot from its own angle ("still visible / gone"). The
   validation of candidate N is the review that opens candidate N+1.
6. **Publish** (P9, below).

Who runs which phase (P3): the full panel runs the first candidates, the first big change of a region, any DISPUTE and
the entry into the opening (print-in-place) phase. Otherwise the fast track: the lead rules; the challenger challenges a
surface or generator change, the defender a trim or detail change or anything that touches a protected cue; the shape
critic joins for surface candidates; validation is lead + defender + one other. Each agent phase is time-boxed to 30 min.
Agents keep their context within one candidate; a new candidate may start fresh agents.

## Region rebuilds (from c28, Phase A)
After c23 to c27 each changed one or two items by under 1 mm and the owner saw no change, a four-model consilium
(the owner asked for "substantial changes that affect the model and lead it to the right direction") replaced the
per-item loop for Phase A:
- **Catalogues, not single items.** Each round starts from detailed difference catalogues by several reviewers. Every
  item has matched photo and model crops, its size in mm, visibility at whole-car distance and a fix.
- **One region per candidate.** Each candidate rebuilds a coupled region (face and wheels, glasshouse and flank, tail)
  from master curves traced on the registered photographs. One flag per region, and a named write set.
- **Three hard gates only.**
  1. manifold, with no new intersections;
  2. objects outside the write set hash-identical;
  3. the outline outside the region no worse than +0.25 mm.

  No negative controls and no per-item millimetre gates in Phase A.
- **Accepted by eye** from photo | before | after triptychs at the registered and owner cameras.
- **Every candidate must show a change the owner can see at whole-car distance.**

## Evidence rules
- No invented shapes. Every target comes from a named photograph (or factory dimension) and the view it is read in.
- Compare at the same matched camera and crop: photo left, model right, in the print palette. State the camera's
  registration residual before blaming the model; a difference smaller than the residual is not a finding.
- Separate artefacts from geometry: render shadows, palette mapping, lens, crop, pane state and stale files.
- ~~No scores, medians or votes on likeness~~ (superseded for Phase A: scores follow the round-19 protocol above, as
  evidence only; disputes are still settled on the image by the lead's ruling).
- Do not round up. "Accept" next to a named, visible open difference is not allowed.

## Gates (P5-P7)
- **Likeness first (owner, R32).** Until the owner says the likeness is 10/10, the closed study is judged on likeness only.
  The gates are: valid mesh (manifold, no self-intersections, length), two-sided outline at the matched cameras, the
  regression guard (objects outside the candidate's write set unchanged), the before/after pairs at the owner's cameras
  (the lead names the visible change in mm, or the candidate is not shipped), and at most one gate per item. Print,
  stock, wall thickness, clearance, kerf, slice and opening gates wait for Phase B. A photo-residual change under 0.01 mm
  is information, not a FAIL.
- **Size of a candidate (R31).** 2-6 items that the owner can see at his cameras; at most 2 builds and 1 dispute per
  candidate, then accept with OPENs or withdraw.
- Every acceptance item has a gate; every gate states what it certifies and what it does NOT certify.
- Negative controls (the wrong thing injected) must FAIL when a gate first enters service. They run again only when the
  gate code, the reference pack or the camera hashes change; otherwise the recorded results are reused.
- **Inherited fails (P5).** A baseline's gate FAILs are recorded in REVIEW.md as OPEN, with numbers. They never block a
  candidate that does not scope them; out of scope they may not worsen; in scope they must pass. They live in a frozen
  list the packet check reads (a candidate may remove rows, never add one). A tool crash or a missing line never passes.
  "May not worsen" is checked on the values, not the names: the packet compares every inherited row with the previous
  candidate's packet and fails if one is larger or missing.
- **Deferrals.** A lead may defer a gate row that a candidate scoped but cannot pass (with the ruling and the reason). The
  deferral is kept apart from the frozen list and carries the measured value as a `max`; the packet fails if the row is
  missing, not finite or above that max. It is listed OPEN in REVIEW.md with where it goes next.
- **Topology classes.** An object whose face-writing code a candidate replaces must reach 0 multi-use edges, 0 collapsed
  and 0 tiny triangles; an object only moved by existing code with new values may not grow per object; all others stay
  equal to the baseline.
- **Packet binding.** The review packet runs on the exact file that is committed, into a new folder, and fails closed:
  every stage's exit code, every expected image (present, non-empty, decodable), the blend hash named by the face and
  topology reports, and the blend's own hash are checked, and the packet records that hash.
- **Defender veto (P6).** Only for an actual regression, caused by this candidate, of a protected cue, shown with a
  before/after image. It reverts only that item to the previous candidate's code. Pre-existing defects never veto.
- Standing gates for a car (see the model's `REVIEW.md` for thresholds): topology and length on fresh STL exports;
  two-sided regional outline at the matched cameras (dropped regions printed NOT JUDGED, never PASS); surface (zebra and
  section inflections); every material slot on the print palette; render-only owner-view cameras framed to the owner's
  screenshots; a no-glass diagnostic so likeness is never pane-assisted; print screening in print orientation (Phase B
  only).

## Owner (P8) and publish (P9)
- Remarks stay OPEN until the owner closes them; gates and panels never close a remark. The loop runs without asking
  him between candidates. His word and screenshots win over any number.
- Publish = `REVIEW.md` entry with: ruling reference and items; gate table (number, threshold, control result, run or
  reused); inherited OPEN fails; pane state; three differences per reviewer; answers to the owner's screenshots. Then
  commit, push to `main`, fast-forward the owner's checkout and load the result into the owner's one Blender window
  (`tools/show-blend.sh FILE`, which closes the previous window; never open a second Blender app).
  Never show a half-built result.

## Do not add (P10)
Each model keeps a binding do-not-add list in its own docs (for `Antares/`: `agents/LESSONS.md`). Typical entries: logos,
lettering, plates or badges; an extra print colour; studs or slats below 0.45 mm; whole-body restarts, global smoothing
or refits; interior or hinges before the opening phase.

## Finding format
`ID. title - view - reference vs model (mm) - why it reads wrong - fix (exact numbers, file and function) - printability -
gate + negative control`. Prefixes: lead `L`, challenger `C`, defender `D`, shape critic `S`.

## Owner preferences (standing)
- It must look like the owner's car, not a toy, in fine detail. Be especially diligent about shapes.
- Prints must be easy: print-in-place, no glue, no tiny separate parts; features >= 0.45 mm. This is judged in Phase B,
  after the likeness is approved; the closed study is not held up by print checks.
- Keep things simple. Announce each action before running it. Report done only when it is verified and published.
- Fast, visible progress: every accepted candidate is pushed and shown in the live Blender.
