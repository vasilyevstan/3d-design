# Analytic checklist

The analytic's working memory. Walk the whole list on every pass; add a line whenever a judge or the owner finds something the
analytic missed (that is how the analytic improves). Nothing is "checked" without an image name and a number.

## Sweep (each at three zooms, two directions, plus top and low views)

1. **Bonnet**: front edge (owner: one straight, level line from lamp to lamp, no curve between the headlamps; check straightness in his views); thickness of the lip;
   the dark shut line under it; the bonnet/wing corner (plan shape and rounding); cowl line; shut-line evenness.
2. **Front lamps**: lens inner end (an inclined arc, not a vertical wall), outer end, top height, surround width, indicator,
   divider lean, the black recess under the lens.
3. **Grille and nose panel**: pocket top, bars, oval, plate, valance and bumper lip, any stray shelf or second line.
4. **Wing and arch**: arch band, wing front corner (tabs, spikes, ledges), wing/door seam position, chrome strip ends.
5. **Doors**: front and rear seams, handles, strips, how the door frame meets the roof and pillars (R7), sill.
6. **Glasshouse**: A-pillar band, roof line, rear-door opening, C-pillar band and quarter-light corner, backlight outline.
7. **Boot lid and tail**: shut lines, crown, top-rear roll, corner radius in plan, tail panel face position, lamp tiers and wrap,
   plate recess, bumper, exhaust tube (R6).
8. **Wheels and stance**: hubs, wheel face, tyre, arch gaps, ride height.
9. **Underside and sides**: sill, valance, anything floating or unsupported.
10. **Moving parts**: bonnet, boot and doors open fully in the live Blender without collision; gaps look even when closed.

## Defect hunt (quality)

Look for holes, open edges, z-fighting, slivers, spikes, tabs, steps, kinks, lumps, flat spots, floating or intersecting geometry.
To find a source: hide parts and colour-code the rest, plot the wireframe of the suspect part in a small box, export its triangles.

## Method rules the analytic keeps

- Closed loop: photograph and model measured with the same camera, grid and reader. Never compare numbers from different cameras.
- Render every view at near-clip 0.01 and 1.0. Crackle only at 0.01 is a near-clip artefact.
- Camera elevation matters: the best fit for the reference nose view was about 5 degrees, not 3. Check the fit before measuring.
- Never trust one photograph of one car for trim details; use shape and panel lines.
- The fuel flap exists on the right side only (the clean side photograph is mirrored). Do not ask for a left flap.
- State what you could not verify and why. An unverifiable item is reported, not guessed.
- A small difference under about 0.4 mm is inside registration error: report it as "within error", not as an instruction.
- Re-verify after every pass that earlier fixes did not regress (the previous list is checked first).

## Lines added after misses

(append `- <pass>: <what was missed>, <how to catch it next time>`)
- Stage 1.1 (R25, R26): scored a plain body with no lamps, grille, bumper trim, real wheels or side trim 5-7/10 from
  outline millimetres; the owner gave -5. Catch it next time: glance pairs first and the glance checklist (any MISSING
  face, wheel or end item caps likeness at 3); and the outline compare is two-sided: model geometry beyond the photo
  outline (nose and tail ~1-1.3 mm in the side photo) is a defect, never "camera shrink".
