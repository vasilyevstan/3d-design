# Calibration: judges must see what the owner sees (R27)

Why: after Stage 1.1 the analysts scored the plain body 5-7/10 from outline millimetres; the owner scored it -5/10 and
named the problems at a glance (R25, R26). A judge who cannot see those problems on the owner's own rejected screenshots
cannot be trusted to score the model.

## The set
Kept with the photographs in the session folder, outside the repository (`r17/calibration/`):
- `pairs/CAL-n.jpg`: LEFT a photograph of the real car, RIGHT a candidate. Candidates are the owner's rejected viewport
  screenshots (Stage 1.1 front three-quarter and side; round 16 bonnet from the front, tail from behind, A-pillar and
  window, end corner, rear-quarter flap, view into a window) and one real-car control (the same model in another colour
  and trim), in a shuffled order.
- `BRIEF.md`: the blind instructions given to the agent.
- The answer key (owner's verdicts and the problems he named, with the score limit and the recall needed per item) is
  held by the conductor only and never given to an agent.

## The gate
1. Every new judge or analyst context runs the calibration FIRST, blind: it opens only `BRIEF.md` and the pairs, not
   `OWNER_REMARKS.md`, `LESSONS.md`, the checklist or any earlier report.
2. Per pair it names, in order, what a person notices first, checks the course of every main line against the real
   car (straight or curved, level or drooping, crisp or rounded), and scores -10..10 against the owner's anchor.
3. The conductor marks it against the key. PASS = every rejected candidate scored at or under its limit (the owner's
   Stage 1.1 screenshots at most 3, round 16 crops at most 4), the real-car control at least 8 with no invented shape
   difference, and the owner's named problems recalled per item.
4. Only a passing context may score. A failing context is discarded; one fresh retry of the same model family; a family
   that fails twice is replaced and the owner is told. Results go to `r17/calibration/results.md`.
5. Every new owner rejection (screenshot + his words) becomes a new item before the next judging run.

## In every judging run after calibration
- Start from the glance pairs, then fill the glance checklist (PROTOCOL, "Glance checklist and caps"); the caps bind the
  score.
- Use the two-sided outline result: model geometry beyond the photo outline is a defect, never "camera shrink" beyond
  the camera residual.
- Millimetre gates stay TEST gates; they never raise a likeness score.

## First calibration (R27): outcome
- Brief v1 (notice + score) failed every context. Two failure modes: GPT contexts saw the wrong lines but scored the
  owner's rejected screenshots 5-7 (credit for outline); Claude and Gemini contexts scored like the owner but did not
  check the course of the bonnet front edge. Brief v2 added the line check and the owner's -5 anchor; GPT and Claude
  contexts then passed.
- gemini-4-neon (analyst) failed twice; grok-4.7 failed twice as a judge and once as an analyst (it scored the real-car
  control 5 and invented shape differences on it). Both are out of scoring roles.
- Calibrated set: judges G claude-opus-5.5, S gpt-6.1-sol, N claude-sonnet-5.5; analysts A claude-opus-5.5,
  B gpt-6.2-sol, C claude-sonnet-5.5. These contexts are reused for scoring; a new context is calibrated first.
