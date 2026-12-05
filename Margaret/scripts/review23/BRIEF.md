# Rev 23 brief — redesign the rig attachment (main sail, boom, head sail, mast marks)

## Owner's report after printing (verbatim)
"the hook on the headsail does not really hook into the main [mast] and the main sail is very hard to glue to the mast,
plus the boom, this combination needs rethinking and redesign, also the head sail is very hard to print as it is so
thin and small, fragile, on a mast I think we need some guiding markings and the assembly should be easy and
straightforward."

## Current design (v7r, build_v7.py lines 781-1864)
- Model frame: x forward, y port, z up, mm. Mast aft face x = MAST_XA = 24.1. Mast D-section (flat aft face,
  round front): 3.6 x 2.6 at heel, 3.51 x 2.54 at the gooseneck (z 43), 2.2 x 1.7 at the top (z 240).
  Coachroof at the mast z 22.4, deck collar top z 23.2. Gooseneck saddle (collar) top z 43.
- **Mast prints lying on its aft face, together with the navy shroud frame (0.6 mm flat strips in the mast's aft-face
  plane, spreaders flush with the aft face).** Consequence: nothing can project AFT of x = MAST_XA (it would be below
  the bed). Features can extend sideways (in the bed plane), forward (upward in print), and along z (along the bed).
- Masthead: cap block 24.1..26.75 x, width ~3.5, top z 240.6, with a 1.5 mm slot, 0.6 mm lip; the furler's flat 1.0 mm
  J-tang drops in behind the lip. Owner: it does not hook / hold.
- Furler (display genoa): 226 mm long D-section 2.6-3.4 wide, prints 2.0-2.4 mm tall flat; foot tab into a stemhead
  pocket (works). Owner: hard to print, fragile.
- Main (paper, 3 sizes: full luff 188 / foot 70.5; medium 110.75/58.4; start 110.75/46.0; laminated 80-100 g paper,
  ~0.25 mm thick, 0.5-0.7 g) is tied: head thread through masthead hole (full) or round mast above upper spreader
  (start/medium), ~7 luff thread loops round the mast every 20 mm, tack lashed round mast, clew tied to boom hole.
  Optional printed display main (0.52 mm PLA sheet, 4.5 g) ties the same way.
- Boom: 45 mm, 1.9 x 2.6 section, prints flat (bottom on bed), five Ø0.84 holes; gooseneck is a thread lashing
  through hole 5 and twice round the mast on top of the saddle. Mainsheet thread from boom hole 4 to coachroof eye.
- Mast seating is checked with a ruler (19.5 mm collar-to-saddle gauge).

## Proposed rev 23 concept (please challenge)
1. **Masthead pin.** Delete slot, lip and J-tang. A vertical pin (rounded 1.3 x 1.3 square, flush with the aft face so
   it prints on the bed) stands ~5 mm above the cap — reads as the masthead antenna/Windex spindle. Parts drop OVER it
   with Ø1.9 eyes (0.2 mm/side): the main's head first, the furler head on top. Gravity holds both, nothing to hook.
2. **Furler head eye.** The furler head ends in a short horizontal tang running aft over the cap to an eye block
   (eye axis = model z; prints as a horizontal Ø1.9 hole in a ~3.2 mm tall block). Thicken the furler (print height
   2.0-2.4 -> ~3.0 mm, width 3.0-3.6) and add mouse ears so it sticks and survives. Foot tab/pocket unchanged.
3. **Gooseneck jaw (no lashing).** The mast gets a short round neck at the gooseneck (Ø2.54 circle tangent to the aft
   face, 3.0 mm tall, between the existing saddle below and the D-section above). The boom nose becomes a snap jaw
   (horseshoe, cavity Ø2.84, mouth 2.25, arms 0.8 mm) printed flat with the boom: push the boom forward onto the neck,
   it clicks, swings ±45°, cannot slide up or down (saddle below, D shoulder above) and cannot come off aft.
4. **Main sail with no luff ties.** Head: paper sail head tab folds 90° forward on a dashed line; its punched hole drops
   over the masthead pin (start/medium sails get a narrow paper head pennant up to the pin, cut as part of the template).
   Tack: hole over a Ø1.2 vertical pin on the boom just aft of the jaw. Clew: one thread tie to a boom hole (or a pin).
   The sail hangs from the head pin; luff straight and ~1 mm aft of the mast face; optional 2 tape wraps for sailing.
   Printed display sail: head eye block + tack/clew holes, same pins.
5. **Mast marks (navy, inlaid into the aft face, i.e. in the same first 0.6 mm layers that already carry the navy
   shroud frame, so no extra tool changes):** a "home" bar whose lower edge sits exactly at the collar top when the
   mast is seated (replaces the ruler gauge), and small marks at tack/boom height. Boom: embossed S / M / F at the clew
   positions.
6. Alternative for the luff we considered and lean against: a 0.5-0.6 mm slot in the mast's aft face (luff pushed in);
   risky on the first layer and weakens the 1.7 mm mast top.

## Questions
- Is each element printable on a P2S (0.4 nozzle, 0.16 layers, PLA) in the stated orientation, and easy to assemble?
- Will the head of the main and the tack stay on vertical pins under display and light sailing loads?
- Jaw: is a snap jaw on a round neck sound (snap interference, swing, strength of the neck at 20 mm above deck)?
- Furler: thicken, or replace by something else (e.g. a flat printed jib)? Keep it display-only.
- Anything simpler that meets "easy and straightforward" better? Do not overengineer.
Reply with: verdict per item (ACCEPT / MODIFY / REJECT), concrete numbers for any change, and the top 3 risks.
