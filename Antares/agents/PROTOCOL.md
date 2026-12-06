# Antares loop: protocol (round 17 onward)

Shared by every agent in this folder. Read it completely before you act. The **[conductor](conductor.agent.md)** is the lead
Copilot agent: it launches the others as separate sub-agents, keeps the reference pack, commits and pushes.

## Goal and exit rule

A 150 mm model of the owner's first car (a four-door sedan) that is the car: the right shape everywhere, no invented
shapes, no visual defects, printable without glue on a Bambu Lab P2S, with doors, bonnet and boot lid that open.

**The loop is endless.** It stops only when every judge gives likeness 10 under the contract below AND the owner says yes.
- There is no plateau stop. Two judge cycles without fewer verified defects means the method changes: another reference,
  another body method, or a fresh agent context. The conductor tells the owner what changed and the loop goes on.
- Only a real external blocker (evidence that only the owner can supply, a broken tool) is reported as BLOCKED, together
  with the smallest thing that would unblock it. Independent work continues meanwhile.

## The five rules (they override anything older in this folder)

1. **No invented shapes (evidence rule).**
   - Every line and surface comes from a reference.
   - For every 3D curve, the record says which view gives x, which gives y and which gives z, and a third view confirms it.
   - A coordinate without a source is UNKNOWN: ask the owner for a photo, never guess.
   - Never add a ridge, hollow, curve or crease to explain a highlight or a reading in one photograph.
2. **Compare in images, not by committee.**
   - Differences are shown on an overlay (model lines over the reference) or beside a matched photograph.
   - There are no votes and no medians on geometry.
   - Fix targets come from the reference, never from an agent's reading of a perspective photo.
3. **The owner's word wins.**
   - An item that contradicts the owner is void, whoever proposed it.
   - His photographs and the angles of his screenshots are acceptance views.
   - His remarks are recorded in his own words (`OWNER_REMARKS.md`), never paraphrased into a shape.
4. **Closed exterior first.**
   - One continuous, clean skin. Shut lines are fine grooves only, placed where the opening cuts will be.
   - No gaps, landings, lips or hinges until the owner approves the exterior.
   - The printability envelope (below) is checked from the start, so the approved look survives the opening phase.
5. **Rebuild, don't patch.**
   - Unchecked old geometry is not reused.
   - A region that fails is rebuilt from its references, not clamped.
   - Headless builds write the files; the live Blender only displays builds that pass the automatic gates. A half-built
     state is never shown as the model.

## Stages

**Stage 0: reference pack, camera rig, comparison tool.** No modelling before these pass.
- **Trim sheet (owner):**
  - master photo: the black sedan in a yard, front three-quarter;
  - rear boot spoiler: yes;
  - headlamp wipers: no;
  - windows: open;
  - free sources only.
- **Reference pack** (outside the repository):
  - factory dimensions from two sources;
  - true side, front, rear and high photographs from the internet and the owner, each checked to be the same body and
    facelift as the owner's car;
  - a source map saying which source owns which region.
- **Camera rig:**
  - each photograph's camera is fitted to factory hardpoints (wheel centres, tyre contacts, plate, overall box), never to
    the model under test;
  - roll and focal length are free;
  - points left out of the fit report the residual; a camera with too large a residual is rejected;
  - cameras are locked before modelling.
  - Photographs are acceptance views and evidence that a feature exists; they are not a source of millimetres beyond
    their residual.
- **Comparison tool** `tools/compare.py`, per view at full resolution:
  - outer outline;
  - named interior lines (bonnet front edge, lamp and grille openings, belt, roof, glasshouse, arches, shut lines);
  - colour boundaries;
  - 1D profiles (bonnet edge z(y) and x(y), centreline z(x));
  - a straightness test in matched photos;
  - zebra and glossy renders at the owner's angles;
  - a code burnt into every image.
  - It has a negative control: it must fail a model with the old bonnet-edge curve.
- **Owner checkpoint 1:** the reference sheet.

**Stage 1: whole-car block-out.**
- **Curve network.** One consistent 3D curve network:
  - profile, plan half-width, belt, shoulder, sill;
  - roof and pillar rails, glasshouse, arches;
  - the bonnet front edge, straight and level from lamp to lamp.
  - Shared landmarks agree within 0.1 mm across the views.
- **Body.** One continuous loft skin from that network (the method that built the 747 body).
  - The hardest junction (bonnet, wing and lamp) is tried first.
  - If it needs clamps or overlapping skins, change method to a generated subdivision cage with automatic limit-surface
    fitting and creases only on traced sharp lines.
- **Gates:** the comparison tool, the analysts, the builder's shut-line and hinge-room check, then **owner checkpoint 2**
  on the plain body.

**Stage 2: detail**, with the whole car rendered after every region:
- front face, tail (with the spoiler), side, wheels;
- a whole-car regression overlay after each region.
- **Order changed after R25 (owner scored the plain Stage 1.1 body -5/10):** a body without its face, wheels and trim does
  not read as the car, so detail starts at once and is never deferred again. Order: front face (headlamp units with
  lenses, grille with bars, bumper with chrome strips, plate recess, fog lamps, black lower lip) and the wheels (flat
  five-hole alloys at the real size) first; then side trim (chrome window surrounds, rubbing strips, mirrors, handles,
  repeater) and the tail (lamp band, ribbed centre panel, plate recess, bumper strip, spoiler). Confirmed shape fixes ride
  along in the same region.
- **Print palette (four colours):** body dark green (almost black); silver (wheels, chrome strips and window surrounds,
  headlamp, indicator and fog-lamp lenses); black (tyres, grille, lower lip, smoked tail panel, mirrors, wipers); red (tail
  lamps). Every review render uses this palette.

**Opening phase** (after all judges give likeness 10 and the owner approves the exterior):
- **Freeze** the approved exterior: save it as `Antares/Exterior-approved.blend` with its `exterior.py` revision and a git
  tag. It is never edited again; it is the likeness reference of the opening phase.
- **Separate file:** the doors, bonnet and boot are made to open in ANOTHER blend file derived from the frozen exterior
  (cut the panels from the approved surface; hinges and clearances; print in place, no glue, Bambu Lab P2S).
- **Same loop** (WORK, ANALYZE, TEST, JUDGE) until every judge gives 10: likeness is checked against the frozen exterior
  with `compare.py` (closed, it must look the same), ease of build from the slice, motion and print gates (judge-builder).

## One cycle: WORK -> ANALYZE -> TEST -> JUDGE -> repeat

1. **WORK (3d-designer):** edit the data or curves of the current region and run a headless build. Every change cites its
   reference.
2. **ANALYZE (`compare.py`):** all orthographic and matched-photo views; the outline is compared two-sided (model
   geometry beyond the photo outline counts as a failure, never "camera shrink" beyond the camera residual); glance
   pairs (photo beside a palette render at the same crop) and the owner's viewport look at his angles.
3. **TEST:**
   - `check_mesh` (no open, non-manifold, flipped or zero-area faces);
   - the printability envelope;
   - smoothness inside smooth panels, with sharp lines tagged and excluded.
   - The designer iterates until the gates pass; each passing build is opened in the live Blender.
4. **JUDGE:**
   - **Analysts A/B/C** (three model families) each list at most five differences, ranked by visibility and marked on the
     images. A claim goes to WORK when a second analyst confirms it on the crop or the tool measures it. An unconfirmed
     claim goes only to the other two analysts for a check.
   - **Judges G/S/N** (three model families) score at milestones. Every score below 10 names a visible difference, which
     goes to the analysts.
5. **Feedback** from the judges goes to the analysts and then to WORK. Commit and push to `main` after each judged cycle,
   then fast-forward the owner's checkout. The owner can veto at any time.

## Likeness 10 contract

**Glance test first (R25).** Likeness is scored only from side-by-side pairs: the owner's photograph next to the model
rendered from the matched camera (or the owner's screenshot angle) in the four-colour print palette on a light neutral
background, both at normal viewing size. The question is the owner's: does it read as his car at a glance? The scorer first
names, in order, what a person notices first that is not his car. Calibration anchor: the owner scored the plain Stage 1.1
body (no lamps, grille, bumper trim or real wheels) **-5/10**; a score above the owner's last number needs a named, visible
improvement since then. Millimetre results from `compare.py` are TEST gates, never a likeness score.

**Calibration gate (R27).** No judge's or analyst's score counts until that context has passed the blind calibration in
`CALIBRATION.md` (the owner's rejected screenshots beside his photographs, plus a real-car control). A context that fails
is discarded; a model family that fails twice is replaced and the owner is told. Every new owner rejection is added to
the calibration set.

**Glance checklist and caps (R25, R26).** Every likeness score starts with this table, filled per acceptance view from
the glance pairs (`compare.py glance`): each feature is RIGHT, WRONG (present but a person sees it is off) or MISSING.
- Face: headlamp units (clear lenses, indicator wrapping the corner); grille with bars between the lamps; bonnet front
  edge straight and level lamp to lamp; bumper bar with chrome strip, plate recess and fog lamps; black lower lip.
- Wheels: silver flat five-hole alloys at the real size, black tyres, filling the arches as on the photos.
- Side: chrome window surrounds and black B-pillar; rubbing strip with chrome along doors and bumpers; black sill;
  mirrors; door handles; amber repeater.
- Tail: full-width smoked lamp band with red lamps and black centre panel; plate recess; bumper bar with chrome strip;
  boot spoiler; exhaust.
- Ends and outline: blunt near-vertical nose face and crisp vertical tail in the side view (no wedge, no cushion);
  roof, deck and ends inside the photo outline (two-sided compare, model excess counted).
- Surfaces: no lump, fold, seam, ledge, floating piece or stray line a person notices.
- Lines: every main line of the real car (bonnet front edge, lamp tops and ends, grille top, bumper lines, belt,
  roof, deck, the end profiles in the side view, shut lines) has the same course on the model: straight or curved,
  level or drooping or rising, crisp or rounded, one line or several. A line that bends where the real one is
  straight is WRONG however small the bend (R4).
Caps: any MISSING face, wheel or end item caps likeness at 3; any other MISSING item caps it at 6; any WRONG item caps it
at 8. A 10 needs every row RIGHT in every acceptance view.

A judge gives likeness 10 when, in every acceptance view (orthographic overlays, the matched owner photographs, the owner's
screenshot angles):
- there is no verified visible difference against the agreed references;
- every automatic gate passes;
- no owner remark is open.

Not deducted:
- the four-colour palette;
- unbranded blanks (badge, plates);
- texture below the printable size;
- trim that differs between cars of the same model (the trim sheet decides).

There is no forced "list three differences" rule: a judge who finds none writes NONE and scores 10. Quality 10: no hole,
fold, kink, lump or broken highlight at a 12 mm field of view.

## Tolerances

- **Orthographic outlines and named lines** against the reconciled curves:
  - 95th percentile at most 0.3 mm, maximum at most 0.5 mm;
  - interior lines at most 0.4 mm;
  - render at 0.05 mm per pixel or finer.
- **Matched photographs:** the limit is that camera's residual.
- **Straight edges** of the car (bonnet front edge, grille top, lamp tops) must be straight in every matched photograph.

## Printability envelope (checked from Stage 0)

- Four colour groups: body dark green, graphite, silver, red.
- Smallest raised feature 0.45 mm; grooves at least 0.30 wide x 0.20 deep; pillars and frames at least 0.70 mm; free walls
  at least 0.6 mm.
- Overhangs on the lower valance and the mirrors checked. Length 150.0 mm.
- Opening phase: running gap 0.40 mm, landings 0.24 mm, closed-gap gate 0.32 mm, motion gate with no intersections.

## Coordinates and units

The new generator works in final millimetres:
- the nose is at -x, +x is the rear; x = 0 at mid-length (front bumper x = -75.0, rear bumper x = +75.0);
- y = 0 is the mirror plane, left is -y;
- z = 0 is the ground.

There is no design-unit factor; one Blender unit is one millimetre. Scale = 150 / factory length.

## Live status (the owner watches)

- Every agent logs with
  `python3 Antares/agents/tools/status.py <STATUS_LOG> <agent> <STATE> "<doing>" [done/total] ["<next>"]` at its start,
  at each step and at its end. STATE is STARTING, READING, RUNNING, WAITING, BLOCKED or DONE.
- The conductor relays new lines in the chat and announces every command before it runs.
- Five minutes of silence is reported as "no status", never as progress.

## Where things live

- **In this repository:** the agent files, this protocol, `OWNER_REMARKS.md`, `LESSONS.md`, `tools/`, `scripts/`, the
  blends and the model's `README.md` / `REVIEW.md`.
- **Outside it** (the conductor's work folder): the photographs, the reference pack, the cameras and the review images.
  They carry plates and names.
- Nothing in this repository names the maker or model of the car or contains a photo identifier. Call it "the owner's car".
