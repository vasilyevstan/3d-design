# Antares agents

One lead and nine workers run the round 17 loop for the Antares model (the analytic role runs as three agents on three
models). They live here, in the `3d-design` repository, next to the model they work on.

| Agent | Role | Model |
|---|---|---|
| [`conductor`](conductor.agent.md) | owns the stages and the endless WORK, ANALYZE, TEST, JUDGE loop; the owner's words over every number; stall detection, method changes, publishing; never sculpts or judges | default |
| `reference` | Stage 0: free sources of the right variant, factory dimensions from two sources, source map, `reference.blend`, camera rig fitted to hardpoints | default |
| `3d-designer` | curve network and one lofted skin in final mm (`scripts/exterior.py`), every change citing a reference; headless builds, gates, live Blender display | default |
| `analytic` (run three times: `analytic-A`, `-B`, `-C`) | at most five ranked visible differences marked on images; a claim goes to work only when a second analyst or `compare.py` confirms it | claude-opus-5.5 / gpt-6.2-sol / claude-sonnet-5.5 (gemini and grok failed calibration) |
| `judge-grok` (G) | all-round likeness from the owner's views | claude-opus-5.5 (grok-4.7 failed calibration twice) |
| `judge-sol` (S) | reference overlays, named lines, sources of every curve | gpt-6.1-sol |
| `judge-images` (N) | matched photographs and surface craft | claude-sonnet-5.5 |
| `judge-builder` | Stage 1 shut-line and hinge room check; opening phase print and motion | gpt-6.1-sol |

The comparison tool `tools/compare.py` (outline, named interior lines, profiles, straightness, zebra) is the arbiter of
disputes: no medians, no votes on numbers. The loop, the five rules, the likeness 10 contract and the tolerances are in
[`PROTOCOL.md`](PROTOCOL.md). The owner's remarks, which win over every number, are in [`OWNER_REMARKS.md`](OWNER_REMARKS.md).

```
Stage 0: reference pack + camera rig + compare.py         -> owner checkpoint 1
Stage 1: curve network -> lofted closed body -> gates     -> owner checkpoint 2
Stage 2: details by region; then, every cycle:
  WORK (designer, headless) -> ANALYZE (compare.py) -> TEST (mesh, envelope, smoothness; live Blender)
  -> JUDGE (analysts A/B/C; judges G/S/N at milestones) -> commit, push -> repeat until all likeness 10 and the owner says yes
Opening phase: doors, bonnet, boot open; print and motion gates; P2S slicing
```

## Agent changes

The conductor records here every agent it creates, changes or retires, with the reason.

| Pass | Change | Reason |
|---|---|---|
| round 16 | analytic runs as three agents (A, B, C) on three models; judge-designer, judge-images and judge-builder pinned to their own models | owner: three models challenge the analysis; judges on at least three models |
| round 16 | conductor given authority over the flow and over the agents | owner: decide the proper flow from the judges' results; goal is six valid likeness-10 scores |
| round 16 | P08 designer context retired; a fresh `3d-designer` context runs with a rebuild mandate, one region at a time (greenhouse, rear, front, wheels), one writer to `build.py` | passes 01-08 patched single specks and seams while likeness stayed at 7-8; the merged list asks for whole-surface rebuilds |
| round 17 | protocol rewritten; all earlier analyst, judge, designer and camera contexts retired; `reference` agent added; `judge-opus` and `judge-designer` retired; `judge-sol` moved to gpt-6.1-sol; judges score under the likeness 10 contract with no forced list of differences | owner: "terrible, even worse", "do not invent shapes", "there is no curve between the headlamps", "the plan should be endless loop until you get it right"; medians of perspective readings had invented shapes |

## Live status

Every agent logs what it is doing and its state with `tools/status.py`; the conductor tails the log and prints the new lines
in the chat (see "Live status" in `PROTOCOL.md`). `tools/board.py <log>` prints the latest line of every agent as a state board
and flags an agent that has been silent for five minutes.

## Blender MCP

The designer draws in a live Blender through the Blender MCP (add-on listens on 127.0.0.1:9876) and shows each result in that
window. If the calls start timing out or answer "Broken pipe", see pitfall 6 in `LESSONS.md` (macOS App Nap) and fall back to the
headless build and renders in the meantime, saying so in the status log.

## Install and run

The agent files are plain Copilot custom-agent files (`name` and `description` in the frontmatter, the instructions below).

```
cp Antares/agents/*.agent.md ~/.copilot/agents/        # personal agents; listed by /agent and usable as sub-agents
```

From the Antares worktree, select `/agent conductor` in the CLI, or start `copilot --agent conductor` there. It is the lead session, not a worker or a background service. Use the existing pass folder to resume:

> Resume the Antares round 17 loop. REPO=<repository root>, WORK=<pass folder outside the repository>,
> REF=<reference pack folder>, STATUS_LOG=<WORK>/status.log. Pick up the first unfinished stage and show each passing build in Blender.

The photographs carry plates and photo codes, so they and the judging packets stay outside the repository; nothing here names the
maker or model of the car. `tools/` holds the comparison tool, matched renders, pair sheets, grids, overlays and the image stamp the
agents use.

## compare.py

`tools/compare.py` settles shape disputes with numbers and stamped images (formats: cameras, traced lines and 3D curves as in
the reference pack's `FORMATS.md`; final mm). Each subcommand writes images, `report.json` and `report.md` (last line
`RESULT: PASS` or `RESULT: FAIL (<n> lines: ...)`) into `--out` and exits 0 on PASS, 1 on FAIL. Run `compare.py --help` for details.

```
python3 Antares/agents/tools/compare.py extract --blend Antares/Antares.blend --out WORK/model_lines.json [--names bonnet_front_edge ...]
python3 Antares/agents/tools/compare.py curves  --model Antares/data/exterior_lines.json --ref REF/curves.json --out WORK/cmp/curves
python3 Antares/agents/tools/compare.py views   --blend Antares/Antares.blend --cameras REF/cameras/*.json front side_L \
        --lines REF/lines/*.json [--model-lines Antares/data/exterior_lines.json] [--ref REF/curves.json] \
        [--mode symmetric|one-sided] [--line-map REF/line_map.json] --out WORK/cmp/views
python3 Antares/agents/tools/compare.py zebra   --blend Antares/Antares.blend --cameras REF/cameras/*.json --out WORK/cmp/zebra
python3 Antares/agents/tools/compare.py glance  --blend Antares/Antares.blend --cameras REF/cameras/*.json front34 rear34 side_L \
        --lines REF/lines/*.json --out WORK/cmp/glance
python3 Antares/agents/tools/compare_selftest.py --out WORK/compare_selftest   # negative control: must print SELFTEST: PASS
```

- `curves`: 3D lines against the reference curves; outline-class lines p95 <= 0.3 / max <= 0.5 mm, interior lines max <= 0.4 mm,
  straight reference lines also need a straight model line (<= 0.1 mm); profile plots for bonnet_front_edge x(y), z(y) and centreline z(x).
- `views`: per camera (built-ins `side_L side_R front rear top` ORTHO at 0.05 mm/px, `front34 rear34 side_persp` PERSP) the
  silhouette and projected model lines against the traced lines, and the straightness test in matched photographs (the model may not
  be less straight than the photo by more than the camera residual). Overlays and per-line crops, stamped. Each compared line
  lists its worst traced samples with the model point (x, y, z mm; silhouette points by ray cast) and the image-plane move that
  brings the model onto the trace.
- Partial traces (`views --mode one-sided`): the default metric is symmetric, so model length outside a trace that covers only
  the visible part (a belt line behind a mirror, the front half of an arch) counts as error. One-sided measures only traced
  sample -> nearest projected model line (or silhouette); model parts outside the trace's extent are ignored. Per line,
  `"coverage": "partial"` in the traced-lines json makes that line one-sided and `"coverage": "full"` symmetric, whatever
  `--mode` says, so one file can mix both. Mark coverage; never shorten or move traced points to fit.
- Line map (`views --line-map MAP.json`) for traces whose name or meaning differs from the model line:
  `{"lines": {"<trace line>" or "<view>/<trace line>": entry}}` (the view-specific key wins). An entry
  `{"model": "<model line>" | ["<a>", "<b>", "silhouette"], "slice": {"x": [lo, hi], "y": [..], "z": [..]},
  "coverage": "partial", "drop": [{"u": [lo, hi], "v": [lo, hi], "reason": ".."}], "reason": ".."}` compares the trace with the
  union of those model lines, each cut to the slice box (world mm), and/or the silhouette, and leaves traced samples inside the
  drop boxes (image px; e.g. a part the model does not have) unjudged; `{"exclude": "<reason>"}` skips the line. Every entry
  needs a reason; report.md prints the whole map, each mapping, dropped-sample count and exclusion with its reason (nothing is
  dropped silently). Typical uses: `roof` traced as the silhouette top in photo_front34 or side_photo -> `"silhouette"`; an
  `outline` traced without wheels that climbs into the arches -> `["silhouette", "arch_FL", "arch_RL"]`; a bumper top traced
  on the side return in side_photo -> the side-return model line sliced to that side.
- Model excess (two-sided outline): a one-sided score cannot see model geometry that sticks out beyond the photo outline, so
  every line compared with the silhouette is also measured the other way. (a) `"bounds": ["u_min", "u_max", "v_min", "v_max"]`
  (any subset, in the trace entry or its line-map entry) declares that the trace reaches the car's true extreme in that image
  direction (side_photo: nose, tail, roof top); body silhouette beyond the trace's extreme there is EXCESS. (b) Inside the
  traced span, body contour points (wheels hidden, only where exposed on the outside of the full silhouette) whose nearest
  traced sample is not a trace end, not a dropped sample and not matched to a mapped non-silhouette line, and lies inside the
  body, are EXCESS by that distance. Millimetres use the camera scale at the ray-cast depth; the gate is the outline gate (PERSP:
  the camera residual where larger, which is the only allowance). Excess is painted magenta on the overlay; report.md prints one
  `<line> EXCESS` row per camera with p95 / max, max per kind (span, u_min ...) and the worst places as x, y, z mm with the move.
  Declare bounds only where the extreme is visibly inside the trace.
- `glance`: what a person sees. Per camera the model in the four-colour print palette (body dark green, silver for rims /
  chrome / lenses / lamps, black for tyres / grille / lip / mirrors / wipers / smoked parts, red for tail lamps; explicit
  silver / graphite / red materials win, otherwise the object name, otherwise body green) under soft studio light on a light
  neutral background, and the owner's live-viewport look (Workbench solid, studio light, material colour, mid grey).
  Matched cameras give `pair_<cam>.jpg` = photo left, palette right at the same crop (union of the traced lines and the model
  mask + 8 %, 900 px high); built-ins give `palette_<cam>.png`; every camera gives `owner_<cam>.png`. All stamped; cameras
  without a fitted pose are skipped with the reason in report.md. Nothing is judged (`Lines compared: 0`).
- `zebra`: zebra-stripe and glossy dark-green renders at the given cameras and the three standard views, stamped.
- The self-test fails the legacy bonnet edge (z +2.3 mm, x +6.6 mm, not straight) and passes a straight, level edge; a half
  trace of that edge fails symmetric, passes one-sided (and still fails the legacy edge one-sided), and passes renamed with
  `"coverage": "partial"` through a line map that also excludes a line with its reason shown in report.md; a side outline
  traced with the nose as a declared bound passes the one-sided score but FAILS EXCESS (1.0 mm) on a box grown 1 mm at the nose.
