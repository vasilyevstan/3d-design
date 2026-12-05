# Rev 23 plan (v7s) — after round 1 (GPT / Opus / Grok)

Hull, fin, cup, rudder, wheels, stand, propeller: unchanged (STLs must stay byte-identical). Changed: Mast (plate 3),
Boom (plate 3), Furler (plate 3), Display sail (plate 4), paper template, README/REVIEW.

1. **Masthead pin (mast).** Remove slot, lip, lead-in; cap becomes a plain block (x 24.1..26.75, y +-1.65, z 235..240.6).
   D-pin Ø1.4 flat on the aft face (prints on the bed), centred y = +0.8 (aligns with the furler's and display
   sail's flat print faces at y = -0.6), height 6.0 above the cap, 0.3 chamfer on the tip — reads as the VHF whip.
   Keep the Ø0.84 masthead hole for the paper sail's head tie. No keeper cross-hole (only the display sail uses the pin).
2. **Furler.** Body print height 2.4 -> 3.0 (head 2.0 -> 2.6), head width 2.3 -> 2.8, belly 3.4 unchanged.
   Seated by its foot tab bottoming on the pocket floor (drum 0.3 above the block; tab 4.3, so 4.0 engaged) — the
   head no longer carries it. J-tang replaced by a flat arm over the cap ending in an eye block: slot 2.8 (x) x 1.8 (y)
   with a 45° peaked (teardrop) roof, 0.5 floor, >= 0.8 roof, block 3.6 print-tall, 2.0 along the pin, from 1.6 to
   3.6 above the cap (room for the display sail's eye under it). The 2.8 slot length absorbs the ~1.1 mm fore-aft
   travel of the head while the foot slides the last 4.0 mm down the 16° stay. Fitting: hang the eye on the pin
   (it engages before the tab reaches the pocket), guide the tab into the pocket, let go. Remove: lift it straight up.
   Mouse ears (Ø8, 0.2) at foot, mid-span and head in the print copy only (Furler-bed.stl).
   Hull stemhead pocket and furler axis unchanged (frozen constants).
3. **Gooseneck (mast + boom).** Mast: round neck Ø2.54 (centre 1.17 forward of the aft face, so a 1.0 mm flat sits on
   the bed) from the saddle top z 43.0 to 46.15, and an upper collar 46.15..46.95 matching the saddle. Boom: snap
   jaw at the nose, cavity Ø2.80, mouth 2.30 with a 45° lead-in, arms 0.8 at the root tapering to 0.6 at the tips,
   >= 2.5 long (snap strain ~1.7 %). Push on by hand from aft; swings >= ±45° (checked), captured between the collars.
5. **Main sail.** No luff ties for display. Display sail: flat arm from the head over the cap to an eye block over
   the pin (hole Ø1.8 teardrop, 1.2 along the pin), sheet moved to y -0.6..-0.08; tack and clew holes unchanged; luff
   holes removed. Paper sails: head tie through the masthead hole (full) or round the mast above the upper spreader
   (start / medium) — unchanged; tack: one tie to boom hole 5 (now the tack hole, behind the jaw); clew: one tie; luff
   holes removed; for sailing, tape wraps round mast + luff at the navy ticks (2 for start/medium, 3 for full).
6. **Marks.** Navy inlays in the mast's aft face, in the frame's existing 0.6 mm navy layers (no extra tool changes):
   home bar 1.5 tall with its lower edge at the collar top (z 23.2) when seated; luff ticks 0.8 tall at z ~75, ~125,
   ~190 (clear of spreaders). Boom: recessed dimples (Ø0.7, 0.3 deep) — 1, 2, 3 beside clew holes 1-3.
7. **Checks.** check_v7: furler seated clearances to pin/cap/display eye, insertion and removal path sweep along the
   stay; boom swing about the neck centre with jaw capture; jaw snap interference; marks vs collar; STL
   byte-compare for unchanged parts. Chain (plate/slice/mass/hydro/stability), stand audit, G-code look at pin, eye
   and jaw mouth widths as sliced. Renders: masthead, gooseneck, furler, assembly sheet. Round 2 on the built result.
