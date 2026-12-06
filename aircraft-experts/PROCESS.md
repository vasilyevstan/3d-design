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
6. **Build** (builder). Run the full pipeline into a fresh output folder, then report the gate and control lines, deviations and slice totals.
   If a gate cannot pass, the builder stops and the lead gives a DISPUTE ruling. Gates are never weakened.
7. **Validation.** All four reviewers, independently, give a verdict (`ACCEPT | ACCEPT WITH FIXES | REJECT`), each with the three largest
   remaining differences. Fixes go back to step 6 at the smallest scope: gate and doc fixes need no geometry rebuild, and the per-STL SHA-256 proves it.
8. **Publish** (conductor):
   - update README and REVIEW (a new section on top, with the 3MF SHA-256), data, STLs and views;
   - commit and push to `main` (`git pull --rebase` first);
   - comment on the model's tracking issue with the images;
   - open the final blend in Blender for the owner.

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
