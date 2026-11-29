# Review 19 — can Margaret be assembled from the parts as printed?

User: "I printed the previous version of a sail and I cannot attach to the mast — validate that it is possible to assemble
the model as they are printed as separate parts". The user printed **v7m** (furled-genoa "furler" with a U-hook at its head;
the mast socket in v7m had a slicer support column that held the mast ~5.8 mm high unless drilled out). Current release is
**v7o** (furler head = 1.0 mm J-tang dropping into a 1.5 mm masthead slot behind a 0.6 mm lip; furler foot = 4.2 mm tab in a
stem-head pocket; socket support blocked).

## Method (review19/assembly.py, Blender BVH, real exported STLs)
Each part is moved along its physical insertion path in 0.1 mm steps against everything already assembled; any triangle
overlap = blocked. Run as modelled (grow 0) and with the moving part grown 0.1 mm along normals (as-printed stand-in).
Designed face contacts (seam, fin shoulder, cup glue plane) touch at the last 0.05 mm step and are expected hits.

## Results (identical v7o and v7m except the furler)
| Joint | path | grow 0 | grow 0.1 |
|---|---|---|---|
| upper hull onto lower | straight down 8 mm | free | n/a (seam contact) |
| fin into hull socket | up 6 mm | free | blocked only at final -0.05 step (shoulder contact) |
| rudder through tube | up 23.4 mm | free | free |
| wheels (stub Ø1.6 in Ø2.0 bore) | along x | free | free |
| ballast cup onto fin cap | up | free | blocked only at final -0.05 (glue plane) |
| mast + shroud frame | down 27.2 mm, tabs into chainplate pockets | free | free |
| boom / display sail at their tied poses | — | no hits | — |
| masthead stay hole Ø0.84 fore-aft | ray | through | — |
| boom holes (5) | ray | all through | — |
| display-sail ties: head 2.5 mm (v7m 3.9) below masthead hole; clew 4 mm from boom hole; 10 luff loops | loop room between mast and shroud frame | min 1.54 mm at z 217, none in spreader-root bands | — |

As-printed bore evidence from earlier gcode checks: mast bore 0.26 mm/side, wheel bore 0.2/side, rudder tube ~0.2/side.

## Furler (rigid motion; mast may stand e mm high if the socket is not cleared). Final foot-tab depth in pocket = tab left:
v7m (tab engagement 2.4 mm), seated pose reached by sliding sideways (all paths end in the same pose):
| e (mast high) | 0 | 1 | 1.5 | 2 | 3 | 5.8 |
|---|---|---|---|---|---|---|
| tab left in pocket mm | 2.34 | 1.39 | 0.91 | 0.43 | -0.53 (out) | -3.22 (out) |
Slide-down-the-stay path: blocked by mast (hook) at every e. Drop-from-above: free.
Seated 1 mm push: fore/aft stopped at 0.4 mm; **port/starboard NOT stopped** (hook can walk sideways off the cap).
v7o (engagement 3.2): fit-over-then-down and remove-up-then-forward free at e 0/1 (grow 0.1 too); at e 2 tab out (−0.64).
Seated push: stopped at 0.22 fore/aft, 0.26 port/starboard.

## Proposed verdict / remedies
1. Every v7o part assembles as printed; designed contacts only. No geometry change proposed.
2. User's v7m furler failure explained: (a) support column in socket held mast ~5.8 mm high → foot tab 3.2 mm out of its
   pocket; (b) even seated, nothing holds the hook sideways → wobble. Remedy A (no reprint): clear the socket with a 2 mm bit
   until the mast heel bottoms (mast seated ≤1 mm), hook the U over the cap sideways, add one turn of thread round hook+mast.
   Remedy B (recommended): reprint plate 3 at v7o (51 min) — J-tang locks in all directions.
3. Add an assembly-order check list to README (seat mast fully first — measure collar-to-deck gap 0 — then furler).

## Questions for you
Challenge: is the simulation adequate (rigid, grow 0.1, false positives)? Is any joint/step missed (e.g. stand, cleats,
shroud tabs into chainplates while the mast also goes into the socket, sail tie order, boom lashing)? Are the remedies right
and minimal? Anything that would still stop a person assembling the printed parts? Reply: verdict (agree/disagree), max 5
concrete issues ranked, each with a fix. No redesign suggestions without a demonstrated blocker.
