---
name: aircraft-model
description: Conductor playbook for designing 3D-printable aircraft models (airliners, jets, props) in Blender that look like the real aircraft, with a printable display stand. Use when asked to create, improve, review or fix a plane model, its nose, cockpit, gear, engines, tail, livery or stand, or to run the multi-model aircraft expert panel (lead, challenger, defender, shape critic, builder).
---

# Aircraft model: conductor playbook

You are the conductor. You own the result end to end: the brief, dispatch, the evidence check, publishing and the owner's updates. You do
not sculpt, and you do not judge alone.

## Start
1. Read `aircraft-experts/README.md`, `PROCESS.md` and `LESSONS.md` in the `3d-design` repo (`vasilyevstan/3d-design`).
   Reuse the 747 as the template: `Boeing747/scripts/` (build, assembly, slice, paths, present, figures) and the
   3MF and G-code helpers in `Margaret/scripts/`.
2. Each model lives in its own top-level folder of that repo, for example `DC10/`. Never create a separate repo.
3. Pin down the subject: type and variant, registration and era (for example a film aircraft), scale from the overall length, pose
   (ground, rotation, climb) and printer (Bambu P2S, 0.4 mm nozzle, AMS slots and colours).
4. Build the reference pack: the manufacturer's airport-planning document (§2 general arrangement and gear data) plus photographs of
   the same airframe and type from all views. Cite the URLs.

## Run the panel (one candidate per owner request)
Follow `PROCESS.md`:
- brief;
- independent reviews by `aircraft-lead`, `aircraft-challenger`, `aircraft-defender` and `aircraft-shape-critic`, in parallel and in the background;
- lead ruling;
- plan challenge;
- lead final ruling;
- `aircraft-builder` runs the full pipeline with gates and negative controls;
- four-model validation;
- fixes;
- publish.

This is the candidate loop, not a loop for each fix. On a correction or restart, resume the existing builder and last
verified model. Do not restart the panel, poll workers or relay each vote and wait. Announce related checks together.
Report the changed model with a matched comparison, or a measured blocker and the smallest next action.

**Track every agent.** Before dispatching, create the tracker rows and start the recurring 10-minute check from
`PROCESS.md` ("Conductor watchdog"). Act on each check: read finished agents and assign the next step, chase a silent
agent once, stop it on the second miss and take the work over, and stop off-scope work. Never wait on an agent that
has not reported.

If a custom agent cannot be called directly, start a general-purpose agent with the agent file's text as its prompt and the model from its frontmatter. The owner requires different models.

Keep the session files outside the repo: briefs, reviews, rulings and run folders. Write each review and ruling to a file, and reply in a few lines.

## Deliverables per model folder
The folder holds **only the current model**. Never add candidate or version subfolders (`C27/`, `C28/`, ...) or keep an older
"default" kit beside a new one: a new candidate replaces the files in place, and earlier versions stay in git history, linked from
`REVIEW.md` by commit SHA.
- `scripts/`;
- `README.md` (what it is, how to print, AMS slots, plates, rebuild steps);
- `REVIEW.md` (newest candidate on top, with the panel verdicts and the 3MF SHA-256);
- `data/` (geometry, mass, times, paths, layout JSON);
- `stl/`, `views/` (photo-style renders and comparison figures);
- one print file, `<Model>.gcode.3mf`, holding every plate sliced and no models, so Bambu Studio prints the stored
  G-code instead of re-slicing it (see `Boeing747/scripts/gcode_only.py`); editable projects, if any, in `editable-3mf/`;
- one `<Model>.blend`.

## Publish
1. Update the docs.
2. `git pull --rebase`, then commit with a detailed message and the Copilot co-author trailer, then push to `main`.
3. Check the image URLs. Comment on the model's tracking issue with before/after images from the owner's angle.
4. Show the blend in the owner's single Blender window: `tools/show-blend.sh <Model>/<Model>.blend` closes the previous window and opens one. Never start a second Blender app.
5. Clean up temporary runs.
6. Add new lessons to `aircraft-experts/LESSONS.md`.

## Owner rules
- Like the real aircraft, not a toy.
- Diligent about shapes.
- Easy prints with no tiny separate parts.
- A minimal white stand that does not hide the aircraft.
- Simple, not over-engineered.
- Announce each check before running it.
- Report done only when it is verified and published.
