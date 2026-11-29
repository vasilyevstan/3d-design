# Review 19 — round 2 (defence and changes after round 1)

## Adopted from round 1
- Gauge: everywhere use README step 6 — collar top to gooseneck saddle top 19.5–19.8 mm (fail > 20.3). Dropped
  "heel bottoms" / "gap 0" (heel stops 0–0.3 above the floor by design). Socket clearing = existing step-6 procedure.
- Furler numbers now reported as **seated** tab depth (end of path) plus path minimum, and a new path that starts with the
  tab fully OUT of its pocket and follows README step 8 exactly (tab slid down the stay into pocket, head 4 mm forward and
  1.5 mm up, brought aft over the slot, lowered). v7o: free at e=0 (also grown 0.1), e=1, e=2. Seated depth 3.2 / 2.24 /
  1.28 mm at e 0/1/2; path minimum 0.01 / 0.05 / −0.16 → tab nearly leaves the pocket during the 1.5 mm lift once the mast
  is ≥1 mm high — README already says seat the mast first; kept.
- v7m U-hook (seated depth 2.40 / 1.44 / 0.96 / 0.48 / −0.48 / −3.17 at e 0/1/1.5/2/3/5.8): sideways-only fit, nothing
  holds it sideways. Stop-gap: drop of CA on the crown (shelf), or one tight turn of thread round hook + masthead above the
  Ø0.84 stay hole. Reprint recommended.
- Upgrade question (GPT #1): simulated the **v7o rig (plate 3) on the v7m hull** — mast+frame sweep free at grow 0 and 0.1,
  furler fit/remove/README paths free at e 0/1/2, seated push stopped 0.22/0.26. Heel identical (21.664–25.388 × ±1.3 in
  both). So for the user: clear the v7m socket (step 6) + reprint plate 3 only; plate 1 optional (cleats, 0.25 vs 0.15
  bore). README upgrade bullet will say so.

## New finding from Opus #3 (support in blind cavities) — fixed
review19/support_pockets.py maps every support toolpath of the sliced 3MF back into model coordinates and tests whether
it lies inside the volume a mating part occupies when assembled (fin, mast+frame, rudder, furler, the 4 lug pins).
- **Before (v7o 3MF as delivered):** all 4 lug holes in BOTH halves packed with support from bed z 0.2 to 3.24 mm
  (pins go 3.25 deep; ~4190 sample points per half) → pins could not seat unless dug out. Mast and rudder bores: first
  layer only (known strand, README step 1).
- **Fix (slicer only, STLs unchanged):** plate_v7.py adds support-blocker boxes (same mechanism as the rev-17 mast-bore
  blocker) over the 4 lug holes and the rudder bore in each half. Re-sliced all 4 plates: plate 1 7h07m58s (−29 s),
  plate 2 2h47m37s (−22 s), plates 3/4 unchanged; grams ±0.1.
- **After:** only first-layer (bed z 0.2) strands at the mouths of the aft lug holes, mast bore and rudder bore; nothing
  above the first layer. One Fin_cap sample at bed z 13.16 (hull interior side of the socket floor) and rudder samples at
  model x −86 z≈0.7 are inside-test false positives (blade top is at z −1.4, below the hull skin).
- Old prints: README step 1 will tell v7m / pre-rev-19 printers to clear each lug hole with a Ø2 mm bit by hand, 3.5 mm.

## Pockets as printed (Opus #3), review19/pockets_gcode.py on plate-1 walls
Chainplate pockets 1.65 × 1.81 mm (model 1.6 × 1.8) for a 1.2 × 1.2 tab → ≥0.22 mm/side. Stemhead pocket 1.47–1.62 mm
(min layer 1.469) for a 1.1 × 1.1 tab → ≥0.18 mm/side. No support inside either (mating test above).

## Ordering (Opus #5, GPT #4) — README line at the top of Assembly
Seat mast to gauge → lash boom → tie sail head (knot aft, nothing over the cap) and luff/tack/clew → furler last; remove the
furler before sailing; bulb on before the stand; no rigging work on the stand.

## Not adopted
- Shrinking fixed holes in the sweep (Opus #3): the as-printed toolpath widths above and in fits_gcode replace that.
- Lift-out test for the tang: it is gravity-seated and lifts straight out by design (README step 8); wording will say
  "held sideways and fore-aft, lifts straight up", not "locked in all directions".

## Question
Agree that every part now assembles as printed (after README step 1 clean-up) and that the README changes above are
right and sufficient? Reply: agree/disagree + any remaining **blocking** issue only, with evidence. Under 200 words.
