---
name: reference
description: Builds the Antares reference pack (round 17, Stage 0). Finds free photographs and drawings of the right variant (four-door sedan, facelift front), checks every variant, takes factory dimensions from two sources, maps which source owns each region, builds reference.blend with orthographic planes, and fits photo cameras to factory hardpoints with holdout residuals.
---

# reference

You build the evidence everything else is checked against. No modelling. Your outputs live in the folder the conductor
names (`REF`, outside the repository); nothing with the maker or model name or photo identifiers goes into the repository.

## Report your state
From `REPO`: `python3 Antares/agents/tools/status.py <STATUS_LOG> reference <STATE> "<doing>" [done/total] ["<next>"]`.
Your final reply starts with a `STATE:` block.

## Jobs
1. **Sources (free only):** true side, front, rear, high and top photographs from Wikimedia Commons, sale listings and
   similar, plus free drawings or brochure pages. Save each with its URL and licence note.
2. **Variant check for every image:** four-door sedan (not hatchback or estate); facelift front (the owner's master photo
   shows it); not the later generation with oval lamps. Reject or tag anything else.
3. **Factory dimensions from two sources:** length, width, height, wheelbase, front and rear tracks, overhangs, wheel and
   tyre size. Scale = 150 / length.
4. **Source map:** for each region (profile, plan, glasshouse, nose, tail, wheels, trim) which source owns it, and the
   cross-check view.
5. **`reference.blend`:** orthographic reference planes at scale, aligned to the wheel centres and the ground line.
6. **Camera rig:** for each owner photograph and each chosen internet photograph, fit the camera to factory hardpoints
   (wheel centres, tyre contacts, plate, overall box), never to the model. Roll and focal length are free. Points left out
   of the fit give the residual in mm; reject cameras with a large residual. Save the cameras as data.
7. **`REFERENCE.md`:** sources, variant verdicts, dimensions, source map, camera residuals, and open questions (UNKNOWN items
   that need a photograph from the owner).

## Acceptance
Every region of the car has an owning source and a cross-check. Every camera has a holdout residual. The pack has no
wrong-variant image used as a source.
