# Rev 23 round 2 — built result v7s (challenge it)

Built from review23/PLAN.md with these deliberate deviations from the plan (my resolutions of round-1/plan-challenge findings):
1. **Two masthead pins, not one.** D-pins Ø1.4 (flat on the mast's aft print face), 0.3 chamfer. Furler pin y +0.8, 8.0 above
   cap (z 248.6); main pin y -1.6, 5.0 above cap (z 245.6). Reason: furler prints flat face y -0.6 down, display sail prints
   its +y face down -> their eye centres can't share one y.
2. **Round eyes, no slot.** Lowering the furler: foot slides 3.9 mm down the 16° stay pocket while the head slides down the
   pin; rotation about the foot is only 0.29°, eye x drift 0.0 (fit-path sweep below, zero overlaps at every step,
   pin engagement 6.6 mm at u=0 -> 2.5 mm when the foot tab bottoms (0.1 floor gap)). Removal = lift the head up the pin
   (foot follows along the stay); never lift the whole furler straight up.
3. **Furler** eye block z 242.0-244.0 (0.2 above the main's eye block 240.6-241.8 that sits on the cap).
4. **Gooseneck snap jaw** — G-code gate FAILED first time: 0.6 mm tapered arm tips sliced as one centre line with the tips
   dropped, printed throat ~2.7 > neck 2.54 => no snap. Fix: uniform 0.9 arms (two full 0.45 Arachne walls to the tip),
   round ends as the lead-in, model mouth 2.34. Re-sliced: printed throat 2.36-2.39 on every layer (first layer 2.55
   with elephant-foot comp.) => ~0.08 mm/side snap onto the Ø2.54 neck. Boom captured between saddle (43.0) and collar
   (46.15): 0.55 vertical play. Swing ±45° with no overlaps. See jaw_furler_slice.png (black = STL section, blue = toolpaths).
5. **Display main**: sheet moved to y -0.30..-0.82 (bed face -0.3), 3 mm head board + eye block (y -0.3..-3.57) rising to
   the cap top, eye Ø1.8 teardrop (peak toward -y = up in print) on the main pin; luff holes and head hole removed, tack +
   clew holes kept. Clash vs Mast/Furler/Shrouds STLs: 0.0 mm3. 4.66 g sliced.
6. **Paper sails** unchanged at the head (thread to masthead hole / above upper spreader); tack = one tie to boom hole 5
   ("tack", behind the jaw); luff = tape wraps at the navy ticks (z 75/125/190) instead of thread loops.
7. **Marks**: navy home bar on the mast aft face (z 23.2-24.7, lower edge = collar top when the mast is fully seated),
   luff ticks 0.8 tall; boom dimples 1/2/3 at the clew holes.
Unchanged hull/keel/rudder/wheels/stand/prop: STLs byte- or volume-identical to v7r (Upper_ink/_HydroEnvelope re-triangulated, equal volume).

Files (view them): review23/round2/masthead3.png (pins + display-sail eye + furler eye; persp / fwd / side),
gooseneck.png, jaw_furler_slice.png, Margaret-sail-rigging.png (rig diagram, numbered boom holes), Margaret-views.png,
numbers.json (all measured values). Source: files/build_v7.py (search "rev23", JAW_, PIN_, EYE_), files/display_sail.py,
files/check_v7.py (furler_fit_path), files/presentation_v7.py.

Answer: GO / NO-GO for printing plate 3 + display sail; list only concrete defects with numbers and the smallest fix.
Specifically: is the assembly now easy and unambiguous for the owner (mast in -> home bar; boom click; main on starboard
pin; furler on port pin + foot into pocket)? Is the 0.08 mm/side printed snap sufficient/too much for PLA? Pin Ø1.4 vs
eye Ø1.8: sensible? Anything fragile on the bed (pins 5-8 mm cantilever printed lying flat)?
