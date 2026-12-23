# Aircraft model process

## The loop (one candidate)
1. **Brief** (conductor). Write down:
   - the owner's request quoted exactly, with every screenshot saved;
   - the reading of the request;
   - the base commit;
   - the caps (time, grams, colour transitions, stand mass);
   - numbered questions for the reviewers;
   - the output folder.

   The latest owner request wins over older rulings, but every detail it costs is quantified and the old variant stays named by its commit SHA.
2. **Independent reviews, in parallel:** lead, challenger, defender and shape critic, each in its own context. Each writes a report file.
3. **Ruling** (lead). A binding plan: numbered items with exact numbers, file and function, a gate plus a negative control, ordered
   fallbacks, and the costs against the caps. Each dispute is settled explicitly.
4. **Plan challenge.** The challenger, defender and shape critic vote on each item (`AGREE | AMEND | REJECT | UNSURE`) and name what is MISSING.
5. **Final ruling** (lead). It settles every AMEND and REJECT with a number. This is the spec.
6. **Build** (builder). For shape changes, start with the most visible defect. Compare matched side and oblique views before and
   after, in plain grey and print colours. Measure the changed contour and check nearby landmarks. A preview is not print approval.
   Run the full pipeline on the selected candidate in a fresh folder. Report gate and control results, deviations and slice totals.
7. **Validation.** All four reviewers, independently, give a verdict (`ACCEPT | ACCEPT WITH FIXES | REJECT`), each with the three largest
   remaining differences. Fixes go back to step 6 at the smallest scope: gate and doc fixes need no geometry rebuild, and the per-STL SHA-256 proves it.
8. **Publish** (conductor):
   - update README and REVIEW (a new section on top, with the 3MF SHA-256), data, STLs and views;
   - commit and push to `main` (`git pull --rebase` first);
   - comment on the model's tracking issue with the images;
   - open the final blend in Blender for the owner.

## During a correction
- Keep the same builder. A fix goes back to step 6, not step 1. The first useful result for a shape fix is a changed
  mesh at the problem view, not a better test harness. A handoff, new report or completed setup is not model progress.
- The builder fixes routine setup and test-script errors without a new ruling. Reuse unchanged evidence by hash. Rerun the
  affected check and its dependents, showing that a known good input passes and a deliberately wrong one fails.
- If a model fails after the agreed fallbacks, evidence is uncertain, or a fix changes what passes, stop that step.
  Send the lead one consolidated dispute with the measurements. Never weaken a gate or treat missing evidence as a pass.
- After 15 minutes without progress, the conductor stops the unproductive line of work, reports the blocker and evidence,
  and takes the smallest safe next action. A retry or handoff does not reset the clock. Do not add a check unless it
  protects a requirement or catches a demonstrated failure.

## Conductor watchdog (whenever an agent is working)
- One tracker row per assignment: agent ID, objective, output folder, first-output time (≤ 20 min), deadline (≤ 60 min).
- Start a recurring 10-minute check **before** dispatching. Each check: check free space on the internal disk; list the
  agents; read every finished agent at once and assign its next step; compare the newest file time in each output folder
  with the previous check.
- Below 5 GiB free, delete only the Bambu CLI temp folders (`$TMPDIR/bamboo_model/<day>/<time>#<pid>#<n>`) whose PID has exited,
  and keep all scratch on the external drive. A full disk shows up as a stalled agent, not as an error. Delete leaf folders one by
  one after checking the PID, never a `<day>` folder: the owner's open Bambu Studio keeps its project in the same tree.
- Nothing new since the last check, or no first output by its time → ask the agent for its current work and blocker.
  Second miss → stop the agent, then take the smallest remaining scope directly or reassign it. Waiting is never the action.
- Work outside the assignment (new trials, tuning, extra reports or reviews) → stop it and restate the objective.
- An idle agent with open work, or an open todo without an owner → assign it on that check.
- Each check posts one status line to the owner: what moved, what is late, what was done. Stop the check only when the
  result is published or the owner stops the task.

## Evidence rules
- Every claim has a number, a source, and how it was measured: the render, the view, the station, the reference value against the model value.
- Compare at matched scale and camera. State the registration (the features used and the residual) before blaming the model.
- Separate artefacts from geometry: render shadows, lens, crop and stale exports.
- Measurements on the printed result come from the sliced G-code, not the mesh. A feature that the slicer drops does not exist.
- Do not round up. "Accept" next to a named, measured open difference is not allowed.

## Gates and negative controls
- Every acceptance item has a gate in the pipeline (build asserts, assembly mesh gates, or G-code path gates).
- Every gate has a negative control: inject the wrong thing (delete or suppress the feature, fill the gap, use an older baseline). The
  gate must then fail by a clear margin and print `NEGATIVE CONTROL OK`.
- A gate that samples prescribed points must also check separation and gaps, or a filled region passes it.

## Finding format
`ID. title — view or station — reference vs model (mm) — why it reads wrong — fix (exact numbers, file and function) — printability
(size in the print orientation, nozzle check) — gate + negative control`.

Prefixes: lead `L`, challenger `C`, defender `D`, shape critic `S`.

## Owner preferences (standing)
- It must look like the real aircraft, not a toy, in fine detail. Be especially diligent about shapes.
- Prints must be easy: no tiny separate parts (no single tyre, wheel, fan or door as its own print). Features ≥ 0.45 mm.
  Larger whole sub-assemblies (a complete gear unit) may print separately.
- The stand is minimal, light and elegant, and must not hide the aircraft from the front. It is white.
- Keep things simple and not over-engineered. Announce each check before running it. Report done only when it is verified and published.
