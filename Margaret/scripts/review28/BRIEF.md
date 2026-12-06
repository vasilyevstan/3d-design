# Margaret rev 28 (v7v -> v7w) - round 1 brief

Model: 200 mm PLA free-sailing yacht, Bambu P2S 0.4 nozzle, 0.16 mm layers. Generators `files/build_v7.py` (boat, mast,
Windex), `files/display_sail.py` (printed display mainsail), plates `files/plate_v7.py`, checks `files/check_v7.py`.
Coordinates x forward, y port, z up, mm. Masthead: MAST_TOP z 240, cap top 240.6, mast section at the top 2.2 x 1.7.

## User request (verbatim)
"you need to rework this part [image 1] it is bulky and out of design of the whole construction, also that [image 2]
should be more elegant"
- image 1 = the display mainsail's head block (a 3.27 mm thick rectangular slab with the eye, glued on the sail head).
- image 2 = the Windex (black wind vane on the masthead pin).
Everything else in the model is curved/filleted; these two were boxy.

## Images (open them)
- `files/review28/ba_head.png` - before/after, sail head (views sail_head, sail_head_side)
- `files/review28/ba_windex.png` - before/after, Windex (windex, windex_low, windex_top, masthead_side)
- singles: `files/review28/b2/*.png` (before) and `files/review28/after/*.png` (after), same cameras

## What changed
H1 display-sail head (`display_sail.py`, H1 block after EYE_Y1 and after `boolean(sail, r1, "UNION")`)
- Slab removed. Now: a 1.0 mm HEADBOARD plate (filleted quad, corner radii 0.3/0.8/0.5/0.6, 0.25 soft edge on its
  outer face) on the starboard face of the sail head, from the luff (x 21.457) 4.2 mm aft and from z 235.0 to the eye;
  a GUSSET that tapers from 2.3 mm at the eye to 0 along a plane (0.8 per mm aft, 0.75 per mm down), so the load path
  eye -> sail is a smooth ramp, not a step; and a round EYE LUG (hull of the 0.8 mm wall circle around the D1.8 eye and
  a 0.7 mm peak, so it prints without support) with a 0.2 mm top chamfer.
- Eye position, diameter and pin fit unchanged (pin x 22.176, y -1.6, z 240.6..241.8, D1.8).
- Non-manifold 0, clash with mast/furler/shrouds 0. Sail 4.65 -> 4.56 g. Still prints port face down, 3.27 mm tall.

W1 Windex (`build_v7.py` ~2093-2136)
- Hub lathe R 1.7 (was 1.75) with 0.3 bottom chamfer; same bore R 0.9 and z 245.9..249.4 (pin unchanged).
- Arm 0.9 thick (z), outline rounded (r 0.22): arrow tip with barbs +-1.15 and notch, 1.0 mm shaft, tail boom 0.94.
- Vane fin 0.8 thick, 2.9 tall, 3.3 root, swept and rounded (r 0.45).
- Pointer length solved by bisection so the COM is on the pin axis (com_dx 0.0): pointer 6.42, tail 5.9,
  overall 14.97 mm (was 13.66). Mass 0.047 g (was 0.055). Sweep gap to the mast 0.614 (gate >= 0.5, was 0.513).
- Prints upside down (hub top, arm top and fin top flush on the bed), plate 5, three copies. Slices fine.

C mast crown (`build_v7.py` ~1864-1890)
- The rectangular mast cap box is replaced by a lofted crown: the mast section flares (smoothstep) between z 233.4 and
  238.4 into a rounded crown (nose R 1.2 forward, 0.45 aft), straight to the top 240.6 with a 0.25 chamfer.
  Forward face (furler/forestay geometry) unchanged, stay hole unchanged.

## Gates (all pass)
Build OK, outer skin vs v7v 0.0 (hull untouched), non-manifold 0, all 5 plates slice. GM 12.71 mm (v7v 12.61),
AVS 121.6 deg (121.2), lead 55 balls, on-board PLA 53.27 g (53.30). Masthead weight went down, so G dropped 0.14 mm.

## Questions - answer GO or FIX with concrete numbers
1. Sail head: does it now belong to the design language? Anything still bulky (the lug is 3.27 mm tall, the gusset
   2.3 mm)? Printability on its port face (lug peak, gusset ramp) and strength of the eye under sheet load.
2. Windex: elegant enough? It got longer (15 mm) because of the balance solve. Is the hub (OD 3.4, 3.5 tall) now the
   dominant/clumsy element? Is the arrowhead too small at the scale it is seen? Proposed knobs: shorter tail / smaller
   fin (pointer re-solves), lower hub height, larger arrowhead. Must keep: bore R 0.9, 0.8 walls, sweep gap >= 0.5,
   COM on the axis, upside-down printing, 0.4 nozzle (features >= ~0.8 wide in-plane).
3. Crown: does it read as a real masthead casting? Any issue?
4. Anything that would make you NOT ship this.
Keep it short: max ~12 lines, each item GO or FIX + number.
