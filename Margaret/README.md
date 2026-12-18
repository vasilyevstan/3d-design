# Margaret — 200 mm free-sailing yacht (v7x)

A printable model in the style of a **Jeanneau Sun Odyssey 43**: a likeness, not a copy. She has a blue underwater hull, white topsides and deck, a black boot stripe and trim, and caulked teak on the cockpit, side decks and foredeck. **Margaret** is on both bows and repeated on the port transom face, and a black delta anchor sits stowed on the bow roller as a separate-looking fitting. Six **black horn cleats** stand just inside the toe rail where the real boat has them: a bow pair, a spring pair at the widest point and a pair on the stern quarters. There are no railings: at 1:66 a stanchion would be 0.4 mm and a lifeline 0.1 mm, finer than a 0.4 mm nozzle can print.

Everything prints from **one Bambu Studio project with five P2S plates** in **four colours: white, blue, black and teak** (see [Printing](#printing)). The model has:
- a **one-piece hull** (v7x): bottom, boot stripe, topsides and deck print as one closed part, so there is no seam to line up or glue. Thin lightning infill inside holds the deck up while it prints and stays inside ([Printing](#printing));
- a detachable, fillable ballast bulb;
- a black three-blade **propeller that spins**, printed **as one piece with its own captive pin** (print-in-place, nothing to assemble but one glue joint), on a faired blue shaft and strut **printed as part of the hull** under the stern, as on the real boat's shaft drive, so where the propeller goes is obvious (plate 5, [Assembly step 10](#assembly));
- a keyed mast with a **printed black shroud frame** whose chainplates sit **near the deck edge**, as on the real boat (no thread stays);
- a printed furled genoa for display, its round head eye dropped over a masthead pin, and a black **Windex** wind indicator that spins on the tip of that pin (v7v; slimmer and balanced on its pin in v7w, on a masthead that now flares out of the mast like a casting);
- three interchangeable paper mainsails carrying the sail number **MGT 43**.

A swan-neck table stand (plate 4, white) **rises from aft, between the rudder and the keel**, and lifts her up by the hull without any pins. An optional printed display mainsail on the same plate carries the same markings; its head is a thin rounded headboard with a round eye (v7w).

A separate **transport sled** (`Margaret-transport.3mf`, one black part, 21.6 g) carries the boat and her whole rig in one hand: see [Transport sled](#transport-sled).

![Design views](Margaret-views.png)

![Afloat — calculated equilibrium](Margaret-afloat.png)

![How the paper sail is rigged](Margaret-sail-rigging.png)

![Display stand](Margaret-stand.png)

![Transport sled](Margaret-transport.png)

| File | Use |
| --- | --- |
| `Margaret-P2S.3mf` | Bambu Studio **project, already sliced**: every printable part on **five plates** — 1 the one-piece hull (with the three cavity modifiers that fill it with lightning infill); 2 fin, ballast cup and rudder; 3 mast, boom, furler and wheels; 4 display stand and display sail; 5 two one-piece propeller units (black, one is a spare), the old three-part propeller kit as a fallback, and three Windexes (two spares). Objects are named and carry their own filament. |
| `Margaret-transport.3mf` | Bambu Studio project, already sliced: the **transport sled**, one black PLA part, printed flat with no supports (21.6 g, 1 h 24 min). |
| `Margaret-transport.png` | The sled with the boat seated, with the rig laid in, and in port profile, with print settings and packing order. |
| `Margaret-paper-sails.pdf` | 1:1 templates: **start / medium / full** mainsails with the MGT 43 markings, an optional furled-genoa strip, rigging and trim notes. |
| `Margaret-afloat.png` | The exported model floated at its calculated waterline, upright and at 15° heel. |
| `Margaret-sail-rigging.png` | Where the paper sail is tied: head, luff, tack, clew and mainsheet. |
| `Margaret-stand.png` | The swan-neck stand rising from aft: boat on the stand with the printed display sail, the fork under the hull, the stand alone and the port profile, with print settings. |
| `Margaret.blend` | Editable assembled model (1 unit = 1 mm). Collections for each print group and for the paper-sail preview, plus seven cameras. The display stand and the printed display sail each have their own collection (the display sail is hidden in renders by default). |
| `views/` | Six renders: bow quarter, both profiles, cockpit, deck plan, exploded bulb with lead. `views/details/` has close-ups of the anchor, bow, foredeck, stern name, deck edge (`deck-edge`), cleats (`deck-cleats`, `cleat-bow`, `cleat-spring`, `cleat-quarter`), the boom snap jaw (`gooseneck`, `gooseneck-jaw-gcode`), the masthead pins with the Windex (`masthead`, `masthead-windex`, `windex`), the display sail's head (`sail-head`), the one-piece hull as sliced (`hull-one-piece-slice`: the supports under her and toolpath sections), chainplate and rig, the propeller (`propeller` sheet, `prop-side`, `prop-q`, `prop-aft`, and the one-piece unit as printed and in half section: `prop-unit-printed`, `prop-unit-section`), plus `name-depth-coupons.png` (why the name is 0.8 mm deep) and `name-gcode-check.png` (both names as the printer will lay them down). `views/afloat/` shows her at the calculated waterline, `views/transport/` the sled renders (`sled-1` seated, `sled-2` rig laid in, `sled-3` empty, `sled-4` profile), and `views/stand/` the stand renders plus both faces of the printed display sail with its markings. |
| `stl/` | Every printable colour body, in **assembled position** (not print orientation), including `Windex`, `Shrouds`, `Furler`/`Furler_ink`, `Stand`, `Sled`, `Display_sail`/`Display_sail_ink` `Lower_blue_strut` (the hull's blue part with the shaft strut on it, as printed on plate 1; `Lower_blue` is without the strut), `Prop_unit` and the glue-on `Prop_strut` for hulls printed before v7t (plus the fallback kit's `Propeller`/`Prop_cap`), all in the same coordinates as the boat. Since v7x the seven hull colour bodies (`Lower_blue`, `Lower_white`, `Lower_ink` up to the top of the boot stripe; `Upper_white`, `Upper_ink`, `Upper_teak`, `Window_ink` above it) are **solid**: the hollow is made in the slicer by `Cavity_blue`, `Cavity_white` and `Cavity_black`, loaded as modifiers with 0 walls, 0 top and bottom shells and lightning infill with 0.30 mm lines, each on its own filament, as in the project. The two-piece files (halves and `Seam_ring`) are at the git tag `margaret-v7w-two-piece`. |
| `data/` | `stats.json` (dimensions, rig, furler, anchor, sails), `stability.json` (sails, heel, CLR/CE), `hydro_check.json` (float, trim, righting curve), `mass.json` (sliced mass per part), `times.json` (time and filament per plate), `com.json` (each printed object's centre of mass, from the G-code, v7x), `bridge_spans_v7x.txt` and `bridge_spans_v7w.txt` (unsupported bridges and floating perimeters on the hull plate, one piece against the two-piece upper half), `checks.json` (clearances and fits), `fits_gcode_v7o.json` and `mast_fit_v7o.txt` (joints as printed), `tang_fit.json` (furler head in the masthead slot: gaps, fitting path, lift to release) and `slot_gcode.json` (the slot, lip and tang as sliced), `support_probe.json` (what the slicer puts inside the mast bore), `assembly_v7o.json`, `assembly_v7m.json` and `assembly_v7m_rig_v7o.json` (every part moved along its assembly path, sail tie points, furler fitting paths), `support_mates.json` (slicer support where a mating part goes, before and after the rev-19 blockers), `pockets_gcode.json` (chainplate and stemhead pockets as sliced), `column_compat.json` (v7m/v7n lower hull compatibility), `probe17.json` (mast seating gauge, rudder tube wall), `float.json`, `stand.json` (stand size, clearances, lift-off path, forward hold, tipping angles), `stand_strength.json` (neck stress on every print layer, safety factors, sag, creep), `stand_fe.json` (3D FE of the whole stand: how far she pitches bow-down under her weight, v7o and the variants, pre-tilt, creep, the 7-day test), `display_sail.json` (size, mass, markings), `prop.json` (strut, one-piece unit and fallback kit: sizes, running gaps per layer, end play and tilt, clearances to the hull and to the rudder at ±20° and ±35° in every position the play allows, contact areas on the bed), `unit_gcode.json` (the unit's running gaps measured on the plate-5 toolpaths, layer by layer), `namecheck.json` and `transom_gates.json` (G-code proof that both names print legibly), `sled.json` (transport sled: saddle profiles, lowering sweep, fore/aft play, rig clash and stops, band stretch) and `sled_slice.txt` (its sliced mass and time). |
| `scripts/` | Reproducible pipeline. `build_v7.py` builds the model (Blender 5.2, `MARGARET_OUT=<dir>`). The other scripts check, plate, slice-prep, compute hydrostatics, render and make the sheets/PDF; `stand_neck.py`, `stand_strength.py`, `display_sail.py` and `sail_marks.py` make and check the stand, the display sail and the shared sail markings. `scripts/coupon/` holds the name-printing experiment and the G-code name gates; `scripts/review14/` and `scripts/review17/` the joint, mast-bore and compatibility checks; `scripts/review20/` the stand's 3D FE (`stand_fe.py`) and the review briefs. `prop_v7.py` makes and checks the strut, the one-piece unit and the fallback kit; `gcode_gap.py` measures the unit's gaps on the sliced toolpaths, `unit_views.py` and `prop_sheet.py` render it; `scripts/review21/` and `scripts/review22/` hold the review briefs. `transport_sled.py` makes and checks the transport sled, `sled_show.py` renders it and `sled_sheet.py` makes its sheet; `scripts/review24/` holds its briefs and plan. `scripts/review27/` holds the seam-ring briefs, section and seam-map scripts, the mast drop test and `ring_show.py` (the seam-ring renders). `gcode_com.py` reads each object's centre of mass off the sliced toolpaths; `scripts/review29/` holds the one-piece study (`op_test.py` slices the hull alone with any settings, `bridge_spans.py`, `gcode_view.py`) and its review briefs. |
| `REVIEW.md` | Full multi-model challenge/defend log (Steps 0–29) with each accept/defend decision. |

## Dimensions and proportions

| | Margaret | Real SO43 at 1:66 | Notes |
| --- | ---: | ---: | --- |
| Length overall | **200.0 mm** | 200 mm | 13.21 m ÷ 66.05 |
| Hull length | 197.5 mm | 194.4 mm | Plumb bow, raked open transom |
| Beam | 63.4 mm | 63.4 mm | |
| Waterline length | ≈ 180 mm | 173 mm | Slightly fuller ends for buoyancy |
| Freeboard (midships) | ≈ 15.6 mm | | |
| Draft | 55.5 mm | 30.3 mm | **Deliberately 1.8× deeper** so a model this small stands up to a breeze |
| Masthead above waterline | 240 mm | ≈ 257 mm | One-piece mast, limited by the 256 mm bed |
| Mast position | ≈ 37 % of LOA from the bow | similar | |
| Mainsail (paper) | 26 / 32 / 66 cm² | | Start / medium / full |
| Full mainsail luff | 188 mm | 231 mm (P = 15.26 m) | 81 %: the mast stops short of full height (bed limit) and the boom sits higher above the deck |

The above-water shape (sheer, coachroof, deck plan, open stern) follows the SO43 proportions. The keel and rig are changed on purpose: a scale keel and full-height rig would capsize a 64 g model in the lightest breeze.

## Will she float? (calculated from the exported STLs and the sliced masses)

| Item | Value |
| --- | ---: |
| Printed parts on board (per-object G-code mass, Windex included; the display furler stays ashore) | 52.7 g |
| Paper sail, ties, bulb glue and propeller unit (0.08 g) | 1.1 g |
| Lead: **64 × 3 mm balls** | 10.2 g |
| **All-up mass** | **64.0 g** |
| Displacement at the design waterline (boot stripe) | 63.9 g |
| Height against the design waterline / trim, lead locked with the cup **30° nose-down** | level (0.01 mm) / 0.17° stern-down (bow 0.30 mm high) |
| Metacentric height GM | 13.1 mm |
| Righting arm at 10° / 20° / 30° | 2.2 / 4.0 / 5.4 mm |
| Sealed hull self-rights up to | 122° |
| Deck edge reaches the water at | 31° |
| Water reaches the cockpit at | 126° |
| Extra lift if pushed fully under (sealed hull) | 165 g |
| Bulb capacity | ≈ 127 balls simulated ball-by-ball (64 needed) |

Locked in the front of the cup (the cup propped 30° nose-down while it sets, Ballast step 2), the lead trims her flat. The fin joins the front third of the bulb, as on real bulb keels. v7j thickens the underwater hull from 0.85 to 1.2 mm (a test print of the blue half came out too thin). That adds 3.7 g of PLA, which replaces 23 balls of lead to keep the 64 g all-up mass; her centre of gravity rises 2.6 mm, so GM drops from 18.6 to 16.0 mm and the righting arm at 30° from 8.1 to 6.8 mm. She is still stiff for a light-air model: the full sail heels her 14° at 2 m/s instead of 12°. v7k only changes the joint clearances (see Assembly); it moves 0.07 g of PLA and one lead ball, and GM is 15.9 mm. v7l only opens the rudder bore to Ø2.5 (the printed Ø2.1 bore did not take the stock); mass, lead and float figures are unchanged. v7m only thickens the display furler, which stays ashore, so nothing here changes. v7n moves the cleats and opens the mast bore; it is re-sliced as four plates, and the per-object G-code gives 50.1 g of PLA on board, so the lead goes from 74 to 75 balls and GM is 16.0 mm. v7o only changes the masthead and the furler's head (plate 3): the mast gains 0.01 g and the furler stays ashore, so every float figure is unchanged. v7q adds the propeller set: 0.19 g of black PLA under the stern, 63 mm aft of midships. One lead ball comes out (74), the aft weight halves the bow-down trim to 0.04°, and GM drops by 0.07 mm. v7r swaps the propeller and its spinner for the one-piece unit (+0.01 g): every float figure is unchanged. v7t prints the strut with the lower hull (0.11 g of blue instead of 0.12 g of black) and thickens the rudder stock (+0.01 g): still 74 lead balls, trim 0.07° bow down. v7u thickens the deck from 0.8 to 1.12 mm (a thumb press could crack the 0.8 mm foredeck): +2.35 g of PLA high up replaces 15 balls (74 → 59), G rises 2.5 mm, GM drops from 15.7 to 13.2 mm and the self-righting limit from 131° to 123°. The full sail now heels her 17° at 2 m/s instead of 14°. v7v adds the seam ring and its sockets (+1.1 g ring, +0.5 g of socket fill in the halves, the lugs gone) and the Windex (0.05 g at the masthead). It also fixes a modelling slip in the coachroof: over the window span its crown was 1.6–2.0 mm thick instead of the deck's 1.12 mm; it is now 1.12 mm everywhere (−0.75 g, 22 mm above the waterline). Net +0.64 g of PLA replaces 4 balls (59 → 55), GM drops from 13.2 to 12.6 mm and the self-righting limit from 123° to 121°; the full sail heels her 18° at 2 m/s. v7w only reshapes the masthead crown and the Windex (and the display sail's head, which stays ashore): 0.03 g less PLA at the top of the mast, so G drops 0.14 mm, GM rises to 12.7 mm and the self-righting limit to 122°. Still 55 balls; the full sail heels her 17° at 2 m/s. v7x prints the hull in one piece (`REVIEW.md` Step 29): the seam ring, its sockets and the glue land go, and lightning infill inside holds the deck up. The sliced hull is 44.1 g against 44.7 g for the two halves and the ring, and without the seam glue she takes 64 balls. v7x also takes every part's centre of mass from the sliced toolpaths instead of the STL's volume centroid, and computes GM from the slope between 0° and 5° heel, so a few hundredths of a millimetre of sideways offset no longer reads as a change in GM. Measured that way, v7w would float **0.73° stern-down** with the lead poured level, not 0.17° bow-down (GM 13.3 mm), and v7x does the same (0.65°). So the lead is now locked in the front of the cup: trim 0.17° stern-down, GM 13.1 mm, self-righting up to 122°; the full sail heels her 17° at 2 m/s.

**These are predictions, not test results.** The physical check is simple: weigh the dry, rigged boat (without the furler), then add lead until boat + lead = **64.0 g** (about 64 balls), locked in the front of the cup. She should float with the water just under the blue/white line.

## Printing

- **Settings:** Bambu Lab P2S, 0.4 mm nozzle, Bambu PLA Basic, **Textured PEI plate**. 0.16 mm layers, 2 walls, 7 % infill, supports from the build plate only, prime tower. The hull (plate 1) has its own settings in the project: 3 support-interface layers, a 3 mm brim, bridge flow 0.85, and the cavity modifiers below.
- **Hull walls:** 1.2 mm below the waterline, up to the top of the boot stripe (v7x: the 1.7 mm seam land is gone); 0.85 mm topsides; **1.12 mm deck and cockpit soles (v7u**, 7 layers of 0.16 mm; it was 0.8 mm, only 0.35 mm of white under the teak). The coachroof sides are 0.9 mm and its roof 1.12 mm (v7v; it was 1.6–2.0 mm over the window span by mistake), thicker only at the hatch and window frames. The **outer surface is unchanged**: ray-cast against v7w it moved at most 0.0015 mm over 16,412 rays, so every outside dimension is the same, and outside the old seam band no wall is thinner than in v7w. Sections: `views/deck-section-v7t-v7u.png`. The thickness is in the model, so no slicer change is needed: the G-code lays two wall lines with solid infill between them, and per layer it deposits 90–97 % of the cross-section area, so there are no gaps (`scripts/wall_fill.py`).
- **One-piece hull (v7x).** The hull prints upright, standing on its keel flat and the strut boss, the two lowest points (both at z −12.31, with a 3 mm brim round them). Tree supports from the bed hold the blue bottom up from outside. Nothing from the bed can reach inside a closed hull, so three modifier volumes fill the inside, one per colour band so the infill takes that band's colour and adds no colour changes. They have 0 walls, 0 shells and **lightning infill** with 0.30 mm lines: thin branches that rise off the hull sides only where the deck, the cockpit soles and the benches need holding up while they print. They stay inside (4.3 g), with the bridge layers over them (3.3 g, at 0.85 bridge flow). The longest unsupported bridge inside is 25.7 mm, none over 30 mm; the two-piece upper half had 46.6 mm, and 54 over 30 mm (`data/bridge_spans_v7x.txt`, `data/bridge_spans_v7w.txt`). The supports leave marks on the blue bottom: sand them lightly.

  ![The one-piece hull as sliced: tree supports (purple) under the bottom; sections show the shell, the lightning (red) under the deck and soles, and the bridges (orange)](views/details/hull-one-piece-slice.png)
- **AMS mapping (four colours, v7v):** 1 white `#F6F5EE`, 2 blue `#15499D`, 3 black `#1E1E1E`, 4 teak/tan `#BF8A54`. Navy is gone: every dark part (boot stripe, names, windows, toe rail, cleats, wheels, shroud frame, furler drum, display-sail markings, propeller, Windex, transport sled) is black, and the stand is white.
- **Five plates, one project, all already sliced (v7x).** Plates 1–3 and 5 are the boat; plate 4 is the display stand and the optional printed display sail. In Bambu Studio, pick a plate and press *Print plate*. Times are as Bambu Studio shows them (with heating and calibration). The filament column is what leaves the spools, including colour-change purge, the prime tower and the supports under the hull, so it is much more than the finished parts.

  | Plate | Parts | Time | Filament from the spools | Finished parts |
  | --- | --- | ---: | --- | ---: |
  | 1 | Hull in one piece: blue bottom with the shaft strut, boot stripe, topsides, deck, coachroof, cleats, names, teak | 9 h 17 min | white 73.7 + blue 27.7 + black 20.2 + teak 26.4 = 148.0 g | 44.1 g |
  | 2 | Fin with bulb cap, ballast cup, rudder | 1 h 00 min | blue 9.1 + black 2.1 = 11.3 g | 5.5 g |
  | 3 | Mast with shroud frame and masthead pins, snap-on boom, furled genoa, two wheels | 0 h 52 min | white 12.0 + black 3.2 = 15.2 g | 5.0 g |
  | 4 | Display stand, printed display sail | 1 h 18 min | white 21.6 + black 0.8 = 22.4 g | 16.4 g |
  | 5 | Two one-piece propeller units (one spare), fallback kit (propeller and spinner cap), three Windexes (two spares) | 0 h 11 min | black 0.35 g (one colour: no purge, no prime tower) | 0.35 g (0.12 g fitted) |

  The boat (plates 1–3 and 5) takes **11 h 19 min** and 174.9 g of filament for **52.7 g** of parts (v7w: 11 h 02 min and 184.1 g; the one piece wastes 15 g of support instead of 44 g). All five plates need about 107 g white, 37 g blue, 27 g black and 26 g teak: load at least 115 / 45 / 35 / 35 g so a spool doesn't run out mid-plate.
- **Colours:** every object carries its own filament in the project, so the fin and the ballast cup are blue (in v7m they opened as white, because only their part, not the object, had the filament set). The per-object G-code confirms it: fin and cup 100 % blue, stand 100 % white.
- **Support blockers (v7x):** two blockers keep the bed supports out of the fin slot and the rudder bore, which open downwards onto the support field. The G-code has no support in either: the supports in the rudder bore's footprint stop 0.5 mm below the hull. The mast socket opens upwards and ends on the mast step, so it needs no support and no blocker, and the mast stops on its floor (heel 0.25 mm clear), never deeper. The supports keep at least 0.58 mm (bead centre to bead centre) from the shaft strut. (Up to v7w a support column in the blind mast socket of the lower half stopped the mast going home, v7m; blockers over both halves fixed it.)
- **Mass of the printed parts:** **52.7 g** goes sailing (summed from the G-code per object, excluding supports, brim and purge; Windex included), plus the 0.08 g propeller unit and the 2.0 g display furler. The hull alone, with its strut and the lightning inside, is 44.1 g (v7w: 44.7 g for the two halves and the ring).
- **Orientation, as laid out on the plates:**
  - The hull prints upright on its keel flat and the strut boss, with tree supports from the bed under the bottom (they come off from outside) and lightning infill inside (it stays in).
  - The ballast cup prints opening up.
  - The fin with its bulb cap prints split face down.
  - The mast and its black shroud frame print as one part, flat on the mast's aft face.
  - The furler prints flat on its flat face: 2.8 mm tall, 17 layers with a solid core, 1.9–2.7 mm on the bed along its whole length. When the plate has cooled, flex the plate and lift the furler from the drum end, not by the head eye. **Lift the mast from the heel end too, never by prying at the masthead:** the two masthead pins print lying on the bed and are only 1.2 mm thick in that direction. The boom prints upright with its snap jaw open; its arms are 0.9 mm so the slicer lays two full walls right to the tips (the printed throat measures 2.36–2.39 mm on the G-code, `views/details/gooseneck-jaw-gcode.png`). The boom, rudder and wheels print flat.
  - The one-piece propeller unit prints standing on the propeller's aft face with its pin inside: the pin's head (the "prop nut") sits in a counterbore, and the propeller runs on the pin with 0.30–0.40 mm designed gaps and 0.7 mm on the first layer, so the two never fuse on the bed. Measured between the extrusion beads on the sliced toolpaths, the narrowest gap is 0.26 mm (in the bore), 0.32 mm or more round the head, and the pin is laid down on every layer (`data/unit_gcode.json`). The blades' lower edges sit on the bed. The fallback kit's propeller and spinner print forward face down, as in v7q. The Windex prints upside down, its arrow and vane flat on the bed. No supports anywhere on the plate. The shaft strut prints with the hull: its boss is trimmed 0.17 mm flat (v7x) so it stands on the bed level with the keel flat, inside the same brim, and the supports under the shaft keep clear of it.
- Don't scale or re-orient parts. The joints are sized for this slice.
- **v7w → v7x (one-piece hull):** nothing has to be reprinted. The outside, the fin, the bulb, the rudder, the rig, the propeller and the stand are the same (STLs compared; the stand is byte-identical). To print the one-piece hull instead of the two halves, print **plate 1** (9 h 17 min); plate 2 now holds only the fin, the cup and the rudder. **Whatever the version, lock the lead in the front of the cup** (Ballast, step 2): measured on the sliced parts, lead poured level trims a v7w boat 0.7° stern-down as well. The two-piece files are kept at the git tag `margaret-v7w-two-piece`.
- **Upgrading a v7v print to v7w:** only the masthead and the display sail's head changed, and the hull is identical (outer surface 0.000 mm apart, ray-cast). Reprint **plate 3** (52 min) for the mast with the flared crown, **plate 5** (11 min) for the new Windex (it also fits a v7v mast: same pin), and, if you use it, the display sail on **plate 4** (the stand is byte-identical, so delete it from the plate). Pins, eyes and heights are the same, so the furler, boom and old display sail still fit the new mast.
- **Upgrading a v7u print to v7v:** the seam ring needs sockets in **both** halves, so a v7v half does not mate with a v7u half: for the ring, reprint **plates 1 and 2** (10 h). If your halves are already glued, keep the boat. The rest is compatible: print **plate 5** (11 min) for the Windex, which drops onto the tall masthead pin of any v7s–v7u mast; reprint **plate 3** (52 min) only if you want the new rounder furler head (same eye height, fits the same masts). The colour change needs no reprint.
- **Upgrading a v7t print to v7u:** reprint **plate 1** (7 h 11 min) for the thicker deck. Nothing else changed: the lower hull, its lip and the upper hull's seam zone are identical to v7t (0.000 mm apart, ray-cast), so the new upper mates with your v7t lower. If the halves are already glued, keep the boat and don't press hard on the foredeck or the aft cockpit floor. Weigh before filling: the new upper is 2.35 g heavier, so she takes about 15 fewer lead balls.
- **Upgrading a v7s print to v7t:** reprint **plate 2** (2 h 49 min): the lower hull now carries the blue shaft strut, and the rudder's stock is Ø2.2 in the bore (it was Ø2.0 and loose). Plate 1 is unchanged (same geometry), plates 3 and 4 are byte-identical. If your lower hull is **already glued**, keep it: print only the rudder (plate 2, delete the other objects) and glue on the old black strut (`stl/Prop_strut.stl`, Assembly step 10).
- **Upgrading a v7r print to v7s:** reprint **plate 3** (53 min: mast, boom and furler with the new pins, snap jaw and eye) and, if you use it, the display sail on **plate 4** (the stand on plate 4 is unchanged). The new mast has the same heel and shroud frame, so it fits every v7m–v7r hull. Hulls, keel, rudder, wheels, propeller and stand are unchanged (STLs compared).
- **Upgrading a v7q print to v7r:** print **plate 5** only (11 min); it has a fresh strut, so it doesn't matter if the v7q axle is already glued into the old one. Every other part, the stand included, is byte-identical to v7q.
- **Upgrading a v7o or v7p print to v7q:** print **plate 5** only (10 min) and fit it as in Assembly step 10. Every other part, the stand included, is byte-identical to v7p (STLs compared).
- **Upgrading a v7n print to v7o:** reprint **plate 3** only (51 min): the new mast and the furler with its keyed head. Every other part is byte-identical to v7n (STLs compared). Until then, an old U-hook furler goes on **only sideways** over the masthead cap, and only with the mast fully seated (gauge 19.5–19.8 mm, Assembly step 6); it cannot go on along the stay. Nothing holds it sideways once on, so add a drop of CA on the crown, or one tight turn of thread round the hook and the masthead above the stay hole.
- **Upgrading a v7m print:** the minimum is **plate 3** (51 min), after clearing the mast socket of your v7m hull (Assembly step 6). The v7o mast has the same heel as the v7m one, and the whole v7o rig assembles on the v7m hull in the path simulation (`data/assembly_v7m_rig_v7o.json`). Also reprint **plate 1** (upper hull) for the new cleat positions and the wider mast bore in the deck (0.25 instead of 0.15 mm per side). Reprint the fin and cup (plate 2) only if yours came out white. The lower hull is unchanged outside the mast socket (checked every 0.1 mm across the whole part, `data/column_compat.json`), so a printed v7m lower mates with the new upper as long as the halves are **not yet glued**; clear its mast socket as in Assembly step 6. If they are already glued, keep the hull: clear the socket (step 6) and live with the v7m cleat positions, or reprint plates 1 and 2.
- **Older prints:** from v7l, the same as from v7m (the furler on plate 3 was too thin to print). From v7j or earlier, also reprint the lower hull (plate 2: 1.2 mm bottom, tighter fin socket, Ø2.5 rudder bore).

## Assembly

Joint clearances in v7o, measured on the sliced toolpaths (`data/fits_gcode_v7o.json`, `data/mast_fit_v7o.txt`, `data/slot_gcode.json`) and reviewed in `REVIEW.md` Steps 14–18. Small printed holes come out smaller than these toolpath figures (the v7j rudder failed this way), so the rudder now has real running clearance:

| Joint | Model | As printed (per side) | Purpose |
| --- | --- | --- | --- |
| Fin tenon in hull socket | 0.10 mm | 0.10 / 0.11 mm | epoxied; small enough to square by hand |
| Rudder stock in its bore | 0.15 mm (Ø2.5 bore, Ø2.2 stock, v7t) | stock prints 2.26 fore/aft × 2.12 across; after the Ø2.4 drill pass ≈ 0.07 mm fore/aft and 0.14 mm across | turns without wobble; one wrap of PTFE tape if it must hold trim |
| Mast heel in its D-socket | 0.25 mm | 0.26 mm on every layer (bore 4.25 × 3.11 mm, heel 3.72 × 2.59 mm) | slides home by hand; no glue |
| Bulb posts in cap holes | 0.15 mm | ≈ 0.12 mm | locate the cup; tape or epoxy holds it |
| Wheel stubs in binnacle bores | 0.2 mm | 0.2 mm, 0.8 mm spare depth | CA glued |
| Shroud-frame tabs in the chainplate pockets | 0.2 × 0.3 mm | pocket 1.65 × 1.81 mm for the 1.2 mm tab: ≥ 0.22 mm | locate the frame; the feet rest on the blocks |
| Furler foot tab in the stemhead pocket | 0.2 mm | pocket 1.47–1.62 mm for the 1.1 mm tab: ≥ 0.18 mm | holds the foot; lifts out |
| Furler and display-sail eyes on the masthead pins | Ø1.8 eye on a Ø1.4 D-pin: 0.2 mm each side | eye printed as a teardrop (no supports) | drops over the pin; the pin holds it in every direction except straight up; no glue |
| Boom snap jaw on the gooseneck neck | Ø2.34 mouth on the Ø2.54 neck: 0.10 mm snap each side | printed throat 2.36–2.39 mm: ≈ 0.08 mm snap each side | clicks on from aft; collars above and below hold it; swings ±45° |

![Joint cross-sections, v7j vs v7l](views/details/assembly-fits.png)

**Every part assembles from the parts as printed** (after the clean-up in step 1). This was checked by moving each part along its real path into place on the exported STLs, in 0.1 mm steps, also with the moving part 0.1 mm oversize, and by checking that no slicer support sits where a mating part goes (`data/assembly_v7o.json`, `data/support_mates.json`, REVIEW Step 19). **Order matters only for the rig:** seat the mast (black home bar touching the deck collar), click the boom on, put the sail on, and fit the furler last.

1. **Clean up.** Peel the brim off the hull, take the supports off the bottom and sand their marks lightly; scrape any elephant foot off the keel flat and the strut boss. Check that the fin slot and the rudder bore are clear and the mast socket is empty down to its floor. **True the rudder bore:** twist a **Ø2.4 mm drill bit by hand** (pin vise or fingers, no power drill) down through the bore from the deck in one pass. Clear the holes with a fine pin: the boom holes, the sheet eye and the 2 bulb post holes. Check that the two chainplate pockets and the stemhead pocket are clear.
2. **Hull (one piece, v7x).** There is nothing to glue: the hull comes off the plate closed. The lightning infill inside stays there; if a loose bit rattles, it is harmless. The fin slot and the mast socket are blind and the rudder tube is sealed into the hull, so the inside stays dry.
   - **Bubble test (required before any lead goes in):** hold the empty hull completely under water for a minute. A stream of bubbles marks a leak, most likely a pinhole in the bottom where a support touched or round the rudder tube: dry it, seal the spot with a thin film of epoxy and test again.
3. **Fin.** The socket is **0.1 mm per side** larger than the tenon (v7j had 0.2 mm, which let the fin rock ±4.8°; now about ±2.4° before glue). Dry-fit first. Then turn the hull upside down on a folded towel, fill the socket with slow epoxy, push the tenon in, square the fin to the hull with a set square, and tape it until cured; the epoxy fills the gap and fixes the angle. The fin is part of the top half of the bulb, so there is no gap between keel and bulb.
4. **Rudder.** The **Ø2.4 drill pass in step 1 is required** before the v7t rudder goes in: its stock is Ø2.2 in the bore (v7s and earlier: Ø2.0, which was loose) and an undrilled bore comes out about Ø2.35 across. Push the bare rudder up from below: the stock must turn with no more than a slight drag. If it binds, scrape the thin ridge along the side of the stock that printed on the bed. Expect to add tape for trim: it is the normal fit, not a repair (the stock is closer fore/aft, 0.07 mm a side, than across, 0.14 mm). Build it up gradually: start with **half a turn of thin PTFE tape** (0.04 mm if you have it, otherwise standard plumber's tape) and go up to one full turn only while the rudder still turns. Wind it round the stock in a 2 mm band starting 0.5 mm below the Ø2.2 section's top, i.e. about 1.2 mm below the stock's tip (the slotted Ø2.0 tip sits in the deck counterbore and touches nothing). It must turn with firm finger pressure and hold its angle; if it jams, take tape off. A v7s or older rudder (Ø2.0 stock) still needs 1–2 turns of standard tape. The slotted black tip on deck lets you set the trim. Don't use paper masking tape: it goes soft in the wet tube and seizes.
5. **Wheels.** Push each wheel's Ø1.6 mm stub axle into the teardrop bore (Ø2.0, 0.2 mm per side) on its binnacle and fix it with a drop of CA. The bore is about 0.8 mm deeper than the stub. The rim faces aft, toward the helm seat.
6. **Mast and shroud frame.**
   - Lower the mast straight down: the D-shaped heel keys into the blind socket (through the deck, down to the mast step) while the two shroud-frame foot tabs drop into the chainplate pockets near the deck edge (0.2 mm clearance per side).
   - **Home bar:** a black band printed round the mast's aft face. Fully seated, its lower edge sits **on the top of the deck collar**; a visible gap of white mast under the bar means the mast is high.
   - **Fully home**, the shroud-frame feet rest on the chainplate blocks, the tabs hang 0.2 mm above the pocket floors and the heel stops 0–0.3 mm above the socket floor. Check it with a ruler: from the top of the deck collar round the mast to the top of the gooseneck saddle (the small collar where the boom is lashed) it reads **19.5 mm** (up to 19.8 mm is fine). **More than about 20.3 mm means something in the socket is stopping the heel**, and the shroud frame then cannot reach its chainplates.
   - No glue is needed, so the mast lifts out for transport. A drop of CA in each pocket makes it permanent.
   - **If the mast stops high (prints from v7m or earlier):** the slicer filled the socket in the lower half with a support column. Clear it with a **2 mm drill bit turned by hand only**, no power drill:
     - on a loose lower half, drill into the socket from the seam face and stop **5.8 mm below the seam face**;
     - on a hull that is already glued, drill down through the deck socket and stop **26.5 mm below the top of the deck collar**.

     Those depths bring the bit exactly to the socket floor. Under the floor is the solid mast step, 8.7 mm of plastic down to the hull skin, so a slight overshoot does no harm, but stop there. Pick out the loose strands with a pin, scrape the elephant-foot lip off the socket mouth, then try the 19.5 mm gauge again. The v7m socket has only 0.15 mm per side; if the heel still binds, sand the heel lightly, not the socket.
7. **Boom.** Its five holes are numbered from aft: 1–3 take the clew of the full, medium and start sails (1, 2 or 3 small dots next to each hole say which), 4 the mainsheet, and 5 (just behind the jaw) the sail's tack.
   - Hold the boom level behind the mast, jaw forward, at the plain round neck just above the gooseneck saddle (the small collar 20 mm above the deck), and **push it straight forward until it clicks** onto the neck. The rounded jaw tips are the lead-in; it takes a firm push, not a hammer.
   - The collar above and the saddle below keep it at that height (0.55 mm of play). It swings freely ±45° to either side.
   - To take it off, pull the boom straight aft. No thread lashing is needed any more.
   - The mainsheet runs from hole 4 down to the coachroof eye (see Paper sails).

   ![The snap jaw on the gooseneck neck](views/details/gooseneck.png)

   ![The jaw as sliced: model outline (black) and toolpaths (blue); two full walls to the tips, printed throat 2.36–2.39 mm](views/details/gooseneck-jaw-gcode.png)
8. **Masthead: display main and furled genoa (display only).** The masthead has two pins pointing up out of the cap: a **short pin on the starboard side** for the printed display main's eye, and a **tall pin on the port side** for the furler's eye. **Order: main first, furler last; take them off in reverse.** The two eyes sit over each other (0.6 mm apart), so the main cannot go on or come off while the furler is on.
   - **Seat the mast fully first** (home bar on the collar, step 6).
   - **Display main (optional):** drop its head eye over the short starboard pin, so the round eye lug rests on the cap, then tie tack and clew to the boom (see Rig and sails).
   - **Furler:** put the black foot tab into the mouth of the stemhead pocket on the bow and the head eye over the tip of the tall port pin, then let it slide down: the head slides down the pin while the foot slides 4 mm down into its pocket. It stops when the foot tab bottoms. The pin keeps 2 mm or more in the eye when seated, so the head cannot wobble sideways or fore-aft.
   - **To take it off,** lift the **head up the pin**; the foot follows up out of its pocket. Don't lift the whole furler straight up by the middle: the foot tab would jam sideways in its angled pocket.
   - No glue is needed; a drop of glue on the pin makes it permanent on a shelf model.
   - **Windex (v7v, reshaped in v7w):** last of all, push the black wind indicator down onto the tip of the tall port pin, above the furler's round eye. Its blind bore rests on the pin's tip, so it spins with the wind and clears both eyes and the short pin by 0.5 mm. It comes off first; two spares are on plate 5. It stays on for sailing (0.04 g). The v7w vane is 14.5 mm long: a 0.9 mm arm with a 2.9 mm arrowhead, a rounded swept vane, and a hub that tapers into a cone above the pin. The arrow's length is solved so that its centre of mass sits on the pin, so it does not lean and turns freely (0.61 mm clear of the mast and pins all the way round). Spin it once by hand after fitting.
   - Take the furler off before sailing. The white body butts onto the black drum; if they ever part, a drop of CA glue rejoins them.

   ![Masthead: the tall port pin carries the furler's round eye and the Windex on its tip, the short starboard pin the display main's eye](views/details/masthead-windex.png)
9. **Cleats** are printed into the deck, so there is nothing to fit.
10. **Propeller (plate 5).** The shaft and its strut are **printed on the hull** (v7t): the blue boss with the bore just ahead of the rudder is where the propeller goes. The propeller comes off plate 5 **already on its pin**: a one-piece unit, black propeller plus pin, that only needs gluing into that bore. You need one unit (the second is a spare) and slow or 5-minute **epoxy**. Use epoxy, not CA: CA lets go of PLA after a while in water.
    - **Free it.** Lift the unit off the plate, hold the pin's long end and turn the propeller with a thumb until it breaks free (a slight first-turn click is normal). It must then spin freely and slide about 0.6 mm along the pin. The pin's narrow collar keeps the propeller from sliding off forward, and the head (the "prop nut" in the propeller's aft face) stops it going aft. If one won't free, use the spare.
    - **Dry-fit.** The pin's Ø1.7 mm end goes into the strut's blind bore (Ø2.0 × 4.8 mm, printed lying down, so it can come out tight). If it won't go in, twist a **Ø2.0 mm drill bit by hand** into the bore, 4.8 mm deep (mark the bit with tape). Push the pin in fully: its end bottoms in the bore, the collar sits just inside the mouth, and the hub ends about **0.2 mm (a paper thickness) off the strut**. If the collar is tight in the mouth, that is fine (it is part of the fixed pin, not the bearing); 0.2–0.4 mm off the strut is fine too.
    - **Glue.** Put a **thin film of epoxy on the front 2 mm of the pin only**, not on the collar and not into the bore (too much glue gets pushed out past the collar into the propeller's gap). Push it home as in the dry-fit and keep the propeller turning by blowing on it while the epoxy skins over. After it cures, check it turns a full 360° pushed fully forward and pulled fully aft.
    - **Fallback.** If neither unit frees or one gets glued solid, the plate also has the v7q three-part kit (propeller with a Ø2.2 bore and a spinner cap). It needs a 10.0 mm length of 1.75 mm filament as the axle: ream the strut bore with a **Ø1.8 mm** bit, epoxy 4.8 mm of the filament in and let it cure, slide the propeller on (flat hub face toward the strut), lay a 0.4 mm spacer (four sheets of printer paper) against its aft face, push the spinner with a dab of epoxy inside it onto the axle until it presses the spacer, and pull the spacer out once the epoxy has skinned over.
    - **Only for a lower hull printed before v7t** (no strut on it): print `stl/Prop_strut.stl` (black, on its saddle pad) and **glue the strut to the hull** after the hull's bubble test (step 2), with the rudder fitted and centred. The saddle pad (2.4 × 14.5 mm) goes on the bottom centreline, on the line between the fin's trailing edge and the rudder's leading edge. Slide it aft until the **shank of a Ø5 mm drill bit** just fits between the prop nut (the end of the pin) and the rudder's leading edge, along the shaft line (5.15 mm designed; with the fallback kit, a Ø1.5 mm bit between the spinner tip and the rudder). The pad's forward end is then 152 mm from the bow tip. Keep the epoxy film thin: squeeze-out that lifts the pad 0.3 mm takes a seventh of the 2.1 mm gap between the blade tips and the hull. **Before it cures,** swing the rudder to full lock both ways and blow on the propeller: it must spin and clear the rudder at every angle (designed gaps at least 3.0 mm at any angle, with the propeller anywhere in its play).
    - She sails without it too: the propeller costs a little drag, so leave it off if speed matters more than looks. On the stand it clears the neck by 13 mm, and by at least 1.9 mm while you lift her off (`data/stand.json`).

    ![Propeller: side, three-quarter, from aft, and the one-piece unit as printed and in half section](views/details/propeller.png)

## Stern and decks

- **Open stern:** the cockpit sole steps down to a full-width teak bathing platform, set into a reverse-raked transom (~8°). The folding swim ladder lies stowed fore-aft on the platform, in black relief.
- **Teak:** cockpit sole and seats, side decks and foredeck. Planks spring parallel to the deck edge and are **nibbed** square into the king plank and coachroof margins at the bow, as on real teak decks.

## Cleats, and why there are no railings

- **No railings.** v7h had printed navy railings (pulpit, stanchions, lifelines and pushpit): fences 0.68 mm thick with 1.0 mm posts, glued into 20 deck pockets. They were removed in v7i, on the owner's call and with all three reviewers agreeing. At 1:66 a real stanchion is 0.38 mm and a lifeline 0.09 mm, so the thinnest posts a 0.4 mm nozzle prints read as a fence, not as wire. The black toe rail along the deck edge, the cleats and the chainplates now carry the edge detail, and the teak runs unbroken where the pads were.
- **Cleats:** six black horn cleats are printed into the deck, each 0.4 mm inside the toe rail and turned to follow the deck edge, where the real boat has them. They moved in v7n: before, the bow pair stood 9 mm off the centreline of the foredeck, the middle pair 24 mm aft of the widest point, and the middle and stern pairs 3–5 mm in from the edge.
  - **bow pair**, 24 mm aft of the stem (1.6 m on the real boat), angled 26° as the bow narrows;
  - **spring pair** at the widest point, 108 mm aft of the stem, square to the hull;
  - **quarter pair**, 14 mm forward of the transom, angled 8°.

  Each is 4.2 × 1.2 mm and 2.72 mm tall on a 3.0 × 1.6 mm flange, with the teak cut round the flange so the cleat stands on white deck. A short straight waist leaves daylight under each horn, and every overhang is 45° or less, so no supports are needed. The earlier cleats were white on white cut-outs in the teak, which made them invisible.

  ![Cleats on the deck plan](views/details/deck-cleats.png)

## Bow anchor and transom name

- **Anchor:** a black delta anchor lies stowed on the bow roller, and reads as a separate fitting although it prints as part of the white upper hull (nothing to glue):
  - its 1.0 mm shank runs over the roller between the cheeks with 0.65 mm of daylight each side and 0.9 mm of air under it;
  - it rests only on the roller and, through a D-ring shackle, on a small white deck chock;
  - the fluke hangs ahead of the stem with a 0.75 mm shadow gap and touches it only at its toe, which is where its print starts. The crown stands about 1.5 mm proud of the cheeks.
  - It stays inside the 200 mm length and adds no supports.
- **Name on the stern:** **Margaret** is inlaid 0.8 mm into the port transom face, beside the walk-through to the bathing platform, and reads left to right from astern. It matches the bow names (black, bold).
- A small white pad inside the transom keeps 0.85 mm of white behind the letters. Shallower inlays (0.4 and 0.6 mm) looked fine in Blender but sliced into broken navy fragments; test coupons showed 0.8 mm is the depth at which the slicer prints every stroke. The real plate's G-code was checked letter by letter: every stroke of every letter prints on every layer (`data/transom_gates.json`).

## Rig and sails: display or sailing

**In short:** the whole rig is printed and needs no thread stays. The mast stands in its keyed blind socket. A flat black **shroud frame**, printed in one piece with the mast, carries the cap shrouds from the hounds over both spreader tips, and the lower shrouds, down to chainplates **near the deck edge** (±26.0 mm, 86 % of the half-beam, just inboard of the toe rail), as on the real boat. The spreaders are widened to match: 24.0 mm half-span lower, 14.5 mm upper. There is no backstay: a printed split backstay does not fit on the plate, and the masthead is too thin for a clip, so the rig carries only what can be printed. The forestay is suggested by the printed **furled genoa**, keyed into the masthead. The paper sail weighs about 0.5 g, so she floats on her line and sails; the printed display sail weighs 4.7 g, so it is for the shelf.

| Purpose | Rig | Sail |
| --- | --- | --- |
| **Sailing** | Printed mast + shroud frame, boom; furler **off** | Paper (start / medium / full), 0.5–0.7 g |
| **Display** | The same, plus the printed furled genoa | Paper full sail, or the **printed display sail** (plate 4) |

- **Scale honesty:** the shroud strips are 1.0 × 0.6 mm, about 66 mm thick at full size, which is what a 0.4 mm nozzle prints reliably. They read as rigging in black, and they brace the mast sideways without any tensioning.
- **Furler:** a 226 mm white furled genoa on a black drum. Its D-shaped section is up to 3.4 mm wide and 2.6–3.0 mm tall (thicker than v7r so it survives printing and handling). Its foot tab bottoms in the stemhead pocket (0.1 mm floor gap, 0.2 mm side clearance). At the head, an arm carries a round Ø1.8 mm eye that drops over the tall port masthead pin (Ø1.4 mm, 8 mm above the cap), so the head is held in every direction (Assembly step 8). It replaces the v7o–v7r J-tang in a slot, which was hard to seat and did not hold the display main.


**Sail markings (paper and printed):**
- The sail number is **MGT 43** (code over number), in 6.8 mm capitals: the racing-rules minimum of 450 mm for a boat over 11 m, at 1:66. Two black waves near the head are Margaret's insignia. Two reef rows show cringle patches and reef points.
- As on a real mainsail, each side carries its own set: the **port** set is lower and reads normally from port; the **starboard** set is higher and reads correctly from starboard. On the paper template the starboard set is printed mirrored, so it reads through the taped sheet.
- The marked paper main is shown in `Margaret-views.png`. To use another code or number, set `SAIL_CODE` / `SAIL_NO` before running `display_sail.py` and `presentation_v7.py`.

**Printed display sail (optional):**
- The same outline as the FULL paper sail, with a head whose **eye drops over the short starboard masthead pin** (Assembly step 8) and tack and clew holes. The head (v7w) is a 1.0 mm headboard with rounded corners, a gusset that ramps from 2.3 mm at the eye to nothing, and a round eye lug with 0.8 mm walls; it replaces the 3.3 mm rectangular block. The sail itself is 0.52 mm white PLA with seven cross-cut seams, four battens, raised tabling and corner patches on the starboard face.
- **Markings in black:** the port number is inlaid into the first layer (crisp on the bed face); the starboard number is a 0.16 mm relief on a seam-free panel (seams stop 0.6 mm short of the numbers); the wave insignia goes through the full thickness.
- 67.0 cm², 4.6 g. It prints on plate 4 next to the stand.
- Print flat as sliced, no supports. Let the plate cool before peeling it off, then peel or snip off the three Ø10 mm mouse ears at the head, tack and clew (they only stop the corners lifting).
- Fit it before the furler: eye over the starboard pin, then tie the tack to boom hole 5 and the clew to boom hole 1; tape the luff at the black ticks like the paper sail. It stays clear of the mast, furler and shrouds (0.0 mm³ overlap on the STLs).
- **Don't sail with it.** It is about 8× the paper sail's weight, high up: it raises her centre of gravity by about 7 mm and cuts the metacentric height from 13.2 to about 6 mm. She still floats upright, but heels much more. Swap to paper before she goes in the water.
- If the starboard number prints faint on your printer, rebuild with a 0.24 mm relief (`display_sail.py`, one more layer).

## Paper sails

Print the PDF at **100 %** and check the 50 mm bar. Use 80–100 g/m² paper. The grey lines inside each outline are cloth detail (seams, battens, tabling, corner patches, reef rows); the black marks are the sail number and insignia. Cut on the black line; the labels stay on the waste paper below the foot. Laminate both faces with **matte** clear tape (it waterproofs the sail and keeps the grey seams visible without shine), then pierce the marked holes. The full sail weighs ≈ 0.5–0.7 g with tape and is already in the 64 g budget.

1. **Head:** tie the reinforced head hole to the masthead hole just under the cap (full sail; knot aft of the mast, no turns over the cap, where the pins are), or round the mast just above the upper spreader (start and medium).
2. **Luff:** wrap a narrow strip of clear tape round the mast and the luff at each **black tick on the mast** (z 75, 125 and 190 mm; the template shows the matching tape marks). It holds the luff to the mast and still lets you peel the sail off.
3. **Tack:** one tie from the tack hole down to boom hole 5 (just behind the jaw).
4. **Clew:** tie it down to the matching boom hole. The boom has five holes, numbered from its aft end: full sail hole 1 (70 mm aft of the mast), medium hole 2 (58 mm), start sail hole 3 (46 mm). Hole 5, just behind the jaw, takes the tack. The dots next to holes 1–3 (1, 2, 3 dots) match the hole numbers.
5. **Mainsheet:** from boom hole 4 down to the eye on the coachroof below it. Tie it so the boom sits about 15° off the centreline to start.

| Sail | Area | Heel at 1 m/s | Heel at 1.5 m/s | Heel at 2 m/s | Heel at 3 m/s | Use |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| **Start** | 26 cm² | 1° | 3° | 5° | 12° | First trials, normal light breeze |
| Medium | 32 cm² | 2° | 4° | 7° | 15° | Steady light air |
| Full | 66 cm² | 4° | 10° | 17° | 34° | **Only below ≈ 1.5 m/s**, or display |

The deck edge goes under at about 31° of heel, so the full sail puts it under at 3 m/s. Above about 3 m/s (a fresh breeze that ruffles the water everywhere) none of the paper sails is calculated to be safe: keep her ashore or try only the start sail on a retrieval line.

The sail's centre of effort is slightly ahead of the keel's centre of lateral resistance (4 mm with the full sail, 12 mm with the start sail), so she may bear away. Turn the rudder's trailing edge a few degrees to windward and ease the sheet until she sails straight.

## Ballast (detachable bulb, 3 mm lead balls)

The bulb splits at a horizontal glue plane. The **upper half (fin cap)** is part of the fin. The **lower half (cup)** is a hollow shell with 0.9 mm walls. Two Ø2.1 mm posts in the cup locate it in Ø2.4 mm holes in the cap (0.15 mm per side in the model, about 0.12 mm as printed). They stop it rotating, but they do not hold it on.

1. **Weigh** the finished, rigged boat without lead and without the furler. Lead target = **64.0 g − that mass** (≈ 10.2 g ≈ 64 balls at 0.16 g each).
2. **Pour the lead in with the cup propped nose-down, 30°** (its nose on the table and the tail raised; anything from 20° to 45° does), so the balls run into the front of the bulb, and **lock them there with a few drops of thin epoxy** before you lift it level. Poured level, the balls sit at the back and trim her 0.65° stern-down; locked forward, 0.17° (calculated, `data/hydro_check.json` `pour_scan`; negative tilt is nose-down). Keep a few balls loose for the float test. Press the cup onto the cap and **tape the seam all round with waterproof tape** for trials; the bulb stays fully detachable.
3. **Float it in a tank.** The water should sit just under the blue/white line, level fore and aft. Check that she rights herself from a gentle heel to both sides.
4. **Sail on a retrieval line**, start sail first.
5. **Close the bulb for good.**
   - Lock the balls with a little thin epoxy (counted in the 0.4 g bulb-glue allowance).
   - Glue the cup to the cap with epoxy on the full rim.
   - Repeat the float test.

**Lead safety:** use intact balls; never cut, sand or heat lead. Keep it away from children and pets, wash your hands after handling, and seal it fully in epoxy.

## Display stand (plate 4)

A swan-neck stand, like a model-aircraft stand. It has a thin egg-shaped base and **one** curved neck that **rises from aft, between the rudder and the keel**, then leans forward into a small fork under the hull and lifts her up. Nothing enters the model: no pins, no glue. Three reviewers on different models designed it and then challenged it (see `REVIEW.md`, Steps 11–12 and 20).

![The stand in port profile: the base spine, the neck and the fork with its dip](views/stand/5-port-profile.png)

- **Size:** 98.0 × 63.8 × 56.5 mm overall.
  - The base is a 1.4 mm egg with a bevelled top edge, wider under her centre of gravity and narrower aft under the neck root.
  - A low half-round **spine**, 4 mm high and 3 mm wide, runs along the base centreline from the neck root to under her centre of gravity, then tapers out 14 mm further forward. It keeps the thin base from bending under her (Step 20).
  - The neck is 8.0 × 5.6 mm at the root with a 4 mm root fillet, and 6.5 mm thick where it leans. It rises vertically 4 mm behind the bulb tail, then leans 48° forward up to the fork. It stays 19.3 mm clear of the rudder.
  - The bulb floats 8 mm above the base.
  - The stand is built for her pitched **1.0° nose-up** about her centre of gravity. Her weight bends it about that much bow-down (below), so she sits level.
- **How it holds her:**
  - The fork's two pads, 59 mm long, follow the hull bottom either side of the keel with zero gap, and carry her weight.
  - The keel root sits in the fork slot with 0.4 mm per side, so she cannot roll (≈ 0.6° of play).
  - The fork is closed 0.4 mm behind the keel's trailing edge, so she cannot slide aft.
  - Nothing locks her going forward, and nothing touches the bulb. Instead the pads run on 25 mm ahead of the keel, up the rising hull bottom, so they form a real **dip**. At rest the hull bottom on the pads rises 5.4° forward, and to slide 12 mm forward she must first rise 0.97 mm (v7o: 0.13 mm over 9.5 mm). With PLA-on-PLA friction (μ ≈ 0.3, assumed) she stays put up to about **21° of forward tilt** (v7o 17.5°), and it takes a push of about **0.24 N** (a firm finger flick) to start her sliding. Her centre of gravity stays over the pads for the first 27 mm of any slide (v7o 8.6 mm).
  - The v7h bulb-nose saddle was removed in v7i. A catch on the fork tips was also studied and rejected: the slot there is 19 mm wide so the bulb can pass on lift-off, and anything big enough to catch the 2 mm fin would block the bulb's way out. A lip at the front of the pads was rejected for the same reason (Step 20).
- **On and off:** lift her 3 mm, slide her **27 mm** forward, then lift her away; put her on in reverse. Don't slide further: at 29 mm the rudder comes within 0.14 mm of the neck. The fork's slot opens forward in a V, so the bulb passes up through it. A check of 827,173 vertex positions along that path found no contact, and the rudder stays 1.5 mm from the neck at the end of the slide.
- **Calculated, not yet measured** (full lead / no lead / printed display sail):
  - her centre of gravity is 29.6 / 31.3 / 29.6 mm inside the front end of the pads and 29.4 / 27.7 / 29.4 mm inside the rear end;
  - the whole assembly tips sideways at 29° / 27° / 27°, forward at 32° / 31° / 29°, and aft at 48° / 44° / 45° (v7x).
- **Does her weight bend it?** (PLA throughout; calculated, Step 20)
  - **Whole stand, 3D finite elements** (`scripts/review20/stand_fe.py`). The model is the base, spine, neck and fork as printed (3 walls, 15 % infill), standing loose on a table it can lift off, with her as a rigid body on the pads. At 68 g (full lead, display sail) she pitches about **1.0° bow-down** (0.92–1.04° across mesh sizes).
    - The v7o stand pitched **3.0°**: its 1.4 mm base worked as a cantilever from the neck root forward to the table under her, and peeled 0.9 mm off the table at the rear.
    - Without the spine the new stand still gave 2.5°. With a solid core it gives 0.77°, and glued to the table 0.68°.
    - The 1.0° pre-tilt cancels the elastic part, so she sits level on day one.
  - **Creep:** PLA under constant load slowly gives. Printed PLA keeps about 0.56× its stiffness after a week (Fischbach & Weinberg, arXiv 2302.11240), which leaves her about **0.8° bow-down after a week**. If the creep keeps going to 3× (assumed for years at room temperature), that becomes about 2°; the v7o stand would have reached about 9°. PLA softens from about 55–60 °C, so **keep her out of direct sun and away from heaters**.
  - **Neck strength:** each horizontal print layer of the neck, from the top of the spine up, was sliced from `Stand.stl` and checked for bending plus compression from her weight acting at her centre of gravity (σ = M·c/I − W/A). The worst layer sees 0.82 MPa of tension at 68 g. That is a safety factor of **18** against a conservative 15 MPa layer-bond strength, still 6 if the shelf is knocked hard (3 g), and 12.8 with the cup filled to capacity (92 g). With the paper sail the factor is 19.

  Check these after printing: the base sits flat, and with her on the stand, tilt it 10° nose-down (with and without lead); she must not creep.

  **7-day droop test.** The top edge of the blue is level along her whole length, so use it as the reference. Put her on the stand as you will display her (full lead and the display sail, 68 g). Measure the height of the blue edge above the table at two points 150 mm apart, at once, after 24 h and after 7 days; 1° is 2.6 mm over 150 mm. Don't lay a phone on her: its weight would bend the stand. It passes at ≤ 1.0° bow-down (≤ 2.6 mm lower at the bow) on day 7, and fails above 1.5° (3.9 mm). If it fails, reprint the stand with 100 % infill or stick the base down with a removable adhesive pad.
- **Print:** plate 4 of `Margaret-P2S.3mf`, together with the printed display sail (1 h 18 min for the plate).
  - One piece, standing upright, in **white** PLA (v7v; it was navy), 15 % infill, 3 walls. The geometry is unchanged (same STL).
  - Tree supports sit only under the fork head, whose underside is hidden under the hull. The base, spine, fillet and neck print without supports; the steepest unsupported face is 49°.
  - **11.9 g finished** (14.9 g with its supports), 1.3 g more than the v7o stand.
- **Use:** fit the bulb (taped or glued) before putting her on. **Lift her off before moving the stand**: nothing locks her going forward. Optional felt pads under the base protect the table.
- **Rig and tune the sail off the stand.** Don't tie the sail or fit the furler while she sits on it.

## Transport sled

A separate, very light carrier for taking Margaret somewhere: **one black PLA part, 21.6 g**, 255.6 × 94 × 69 mm, printed flat with no supports in 1 h 24 min (`Margaret-transport.3mf`). It carries the boat and her whole rig, and needs **three #33 rubber bands** (about 89 mm long lying flat).

- **The boat** sits on **four half-saddles**, two stations at x +40 and x −60, either side of the keel.
  - Each saddle's top edge is her own hull bottom less 0.2 mm, so she lowers straight in and rests on the turn of the bilge.
  - She can't slide: the hull sections rise either side of each saddle, which leaves about 1–2 mm of fore/aft play.
  - The middle stays open for the fin, the bulb (bulb fitted, 2.9 mm above the rig), the propeller and the rudder.
  - One band goes over the coachroof onto **two raised ears** at x +8. Its path is 120 mm, so it stretches 1.35× and holds her with about 1–2 N; it misses the cleats and windows.
- **The rig** lies flat underneath, exactly as it was printed.
  - The mast (with its shroud frame), the furler and the boom each have their own lane on the floor ribs.
  - Small pegs stop every spar sliding in any direction.
  - A rib on each side of the wide spreader stops the mast, so the masthead pins never reach the end guard rib: they keep 1.05 mm.
  - Two bands round the floor, sitting in notches under the rails, keep the rig down.
- **Packing:**
  1. Pull the Windex off the masthead pin and keep it in a small bag. Unsnap the boom. Lift the furler off its pin, then the mast out of its socket.
  2. Lay the mast frame-down with its masthead to the guard end. Put the furler (drum to the guard end) in the long side lane and the boom in the short lane, starting at the guard end.
  3. Slip the two keeper bands round the floor at the notches.
  4. Lower the boat straight down onto the saddles, **stern toward the guard end** (the ears then stand beside the coachroof, 14 mm aft of the mast step); the rudder can stay in.
  5. Hook the third band onto one ear, over the coachroof, and onto the other ear.

  Unpack in reverse. Carry the sled by its rails, not by the boat, and keep it in a bag or box against dust.
- **Checked from the same geometry** (`data/sled.json`):
  - Lowering her from 60 mm above to a 0.1 mm gap: zero overlap with any part.
  - Rig against the sled and against the seated boat: 0 mm³.
  - Each spar shifted 1.6 mm along or 1.0 mm across hits a peg or rib.
  - Manifold, sliced. Rebuilt for v7v: the new furler head is 0.09 mm longer, so its stop rib moved 0.09 mm; every other check is unchanged.

## Rebuilding (optional)

All scripts are in `scripts/` and expect Blender 5.2 and Bambu Studio on macOS. Run them in this order:

1. `MARGARET_ONEPIECE=solid MARGARET_OUT=build blender -b --factory-startup -P build_v7.py` (generator; needs `hullgen.py` and `hull_params_v7.json` beside it). With `MARGARET_ONEPIECE=solid` (v7x) the hull bodies come out solid and the inside comes out as `_Cavity_2/1/3.stl` (blue below z 0.8, black 1.7–2.5, white elsewhere; `stl/Cavity_blue`, `Cavity_black`, `Cavity_white` here), which `plate_v7.py` adds to plate 1 as modifiers; without it you get the v7w halves and the seam ring.
2. `MARGARET_OUT=build blender -b --factory-startup -P check_v7.py` (fits: rudder, wheels, shroud feet, furler eye and tab with the full fit path, boom snap jaw and swing, cup/cap), then `prop_v7.py` the same way (strut, one-piece unit and fallback kit: running gaps per layer, end play and tilt found by moving the propeller on its pin until it touches, clearances to the hull and to the rudder at ±35° in every one of those positions, a manifold check on every STL as written, the `-bed` print copies and `prop.json`; it adds the strut and unit to `build/Margaret.blend` unless `PROP_BLEND=0`; `PROP_UNIT=0` builds the rev-21 set only), then `plate_v7.py`. Plate 5 is laid out only if `Prop_strut-bed.stl` exists, and carries the units if `Prop_unit-bed.stl` does. Since v7t `prop_v7.py` also writes `Lower_blue_strut.stl` (the bare `Lower_blue` with the strut unioned on, sunk 0.6 mm into the 1.2 mm bottom wall); when it exists `plate_v7.py` uses it for the hull (plate 1 in v7x, the lower half on plate 2 up to v7w) and leaves the black strut off plate 5. In v7x `prop_v7.py` also trims the strut boss flat to the keel flat (`strut_on_hull.bed_trim` in `prop.json`).
3. In `build/plate`: `MARGARET_WORK=$PWD python3 prepare_slice.py`, then Bambu Studio's CLI assembles the five plates (`--load-assemble-list plate.json --export-3mf assembled.3mf`), `patch3mf.py` gives each object its real name, its own filament and its per-object settings (mast-bore support blockers, stand supports), and a second CLI call slices all plates (`--slice 0`). `gcode_mass.py` and `plate_times.py` then read the G-code into `mass.json` and `times.json`, and `python3 gcode_gap.py build/plate/x 5 114,146 142,146 > unit_gcode.json` measures both propeller units' gaps on the plate-5 toolpaths (it reads `build/prop.json`). `MARGARET_OUT=build UNIT_OUT=<dir> blender -b --factory-startup -P unit_views.py` renders the unit as printed and in half section, and `python3 prop_sheet.py <close-up dir> <unit dir> propeller.png` makes the propeller sheet. Plate 4 needs the stand and display sail already built in `build/stand` and `build/dsail` (steps 5 and 7).
4. `python3 gcode_com.py build/plate/x build/plate/layout.json > build/plate/com.json` (each object's centre of mass off the toolpaths), then `SLICE_MASS=build/plate/mass.json SLICE_COM=build/plate/com.json POUR_TILT=-30 MARGARET_OUT=build python3 hydro_check.py` (float, trim, righting curve; `POUR_TILT=-30` is the cup propped 30° nose-down), and `stability_v7.py` in Blender with the same variables plus `LEAD_Z` = the lead height from `hydro_check.json` (sails, heel, CE/CLR).
5. Display sail (before the plate and the renders, which use its markings on the paper-sail preview): `MARGARET_OUT=build SAIL_OUT=build/dsail blender -b --factory-startup -P display_sail.py`, then `./stand_slice.sh <abs path to build/dsail> Display_sail-bed.stl Margaret-display-sail.3mf 1 "Margaret display sail"` (this one-part slice only feeds its mass to the stand's tipping figures; the print itself is plate 4). `SAIL_DIR=… SAIL_IMG=… blender -b --factory-startup -P sail_show.py` renders both faces.
6. `present_v7.py`, `float_v7.py`, `closeups.py` (renders), then `presentation_v7.py` (sheets and PDF).
7. Stand: `MARGARET_OUT=build STAND_OUT=build/stand DISPLAY_SAIL_JSON=build/dsail/display_sail.json PLATE_MASS_JSON=build/plate/mass.json STAND_SPINE_H=4 STAND_SPINE_XFLAT=-4 STAND_SPINE_X1=10 STAND_PRETILT=1.0 STAND_PIVOT=-3.69,0.01,-3.6 blender -b --factory-startup -P stand_neck.py` (the four `STAND_*` values build the v7p spine and pre-tilt; without them you get the stand without its spine. `STAND_PIVOT` keeps the pre-tilt pivot at the v7p centre of gravity: the propeller moves her G 0.15 mm aft, which would otherwise shift the stand by about 0.01 mm and change the STL. The build stops if any clearance, lift-off or overhang check fails). Then slice it twice (in white, filament 1, the script's default since v7v):
   - `./stand_slice.sh <abs path to build/stand>`, then rename its `slice` folder to `slice-nosupport`: the finished mass without supports;
   - `SUPPORT=1 ./stand_slice.sh <abs path to build/stand>` slices it again with tree supports (for its mass with supports; the print itself is plate 4).

   Run `stand_neck.py` once more with the same variables so it uses both masses, then `MARGARET_OUT=build STAND_DIR=build/stand DISPLAY_SAIL_JSON=build/dsail/display_sail.json python3 stand_strength.py` for the neck stress (`stand_strength.json`). `VECLIB_MAXIMUM_THREADS=2 OMP_NUM_THREADS=2 python3 review20/stand_fe.py build/stand/Stand.stl build fe.json h=1.4 tilt=1.0 case=display` runs the whole-stand FE (options are listed at the top of the script; limit the BLAS threads as shown or it crawls). At h = 1.4 a tilted stand reads about 50 % high because of voxel aliasing; the reported 1.0° comes from finer and untilted runs (`REVIEW.md`, Step 20). Then `STAND_DIR=… SAIL_DIR=… blender -b Margaret.blend -P stand_show.py` adds the stand and display sail to the blend and renders them; run `presentation_v7.py` again for the stand sheet.
8. Name gates on the sliced plate: `python3 coupon/transom_gates.py build` (must print PASS) and `python3 coupon/namecheck.py build preview.png`.
9. Joint fits: copy `scripts/review14/` into a folder holding `yacht-build/<tag>/` (a build with its plate sliced and unpacked to `plate/x/`), then run `python3 review14/fits_stl.py <tag>` (model clearances), `fits_gcode.py <tag>` (as printed, from the toolpaths), `post_detail.py <tag>`, `bore_pinch.py <tag>`, `wheel_bore.py <tag>`, and `fit_sections.py out.png` (the v7j/v7l section sheet).
10. Rev-17 gates, the same way from `scripts/review17/`: `python3 review17/mast_fit_gcode.py <tag>` (mast heel vs bore on the toolpaths), `support_probe.py <tag>` (nothing but the loose first-layer strand inside the mast bore), `column_compat.py` (v7m vs v7n lower hull, ray-cast every 0.1 mm), and `MARGARET_OUT=build blender -b --factory-startup -P probe_v7n.py` (seating gauge and rudder-tube wall).
11. Rev-18 gates from `scripts/review18/` (for the v7o–v7r tang head only): `python3 review18/tang_fit.py <tag>` (furler tang in the masthead slot: parked gaps, drop-in path, lift to release, settling under gravity, mast standing high), `slot_gcode.py <tag>` (slot, cheeks, lip and tang on the plate-3 toolpaths) and `joint_section.py <tag> out.png` (the section sheet).

12. Transport sled: `MARGARET_OUT=build SLED_OUT=build/sled blender -b --factory-startup -P transport_sled.py` (needs the plate's rig STLs in `build/plate`), then `./stand_slice.sh <abs path to build/sled> Sled-bed.stl Margaret-transport.3mf 3 "Margaret transport sled"` (filament 3 = black), `SLED_DIR=build/sled MARGARET_WORK=build/sled/render blender -b Margaret.blend -P sled_show.py` and `python3 sled_sheet.py build/sled/render build/sled/sled.json build/sled/slice-Sled/times.txt Margaret-transport.png`.

13. Seam ring (rev 27, v7w and earlier): `check_v7.py` (step 2) also writes `seam_ring` (ring against every part, face, top and seat gaps), `outer_skin_vs_ref` (outer surface against the `REF_OUT` build, ray-cast) and `socket_band_wall` into `checks.json`; set `REF_OUT=<previous build>` to run the skin comparison. `MARGARET_OUT=build RING_OUT=<dir> RING_LIFT=45 blender -b --factory-startup -P review27/ring_show.py` renders the ring exploded and both ends.

14. One piece (rev 29): with `REF_OUT=<v7w build>`, `check_v7.py` also writes `outer_skin_vs_ref`, `one_piece_walls` and `one_piece_thinner_outside_seam_zone` (must be 0). `python3 review29/bridge_spans.py build/plate/x/Metadata/plate_1.gcode 12.3136 -9` measures the unsupported bridges and floating perimeters on the hull plate, `review29/gcode_view.py` draws the supports and toolpath sections, and `review29/op_test.py <build> <work dir> '<object settings>' '<modifier settings>'` slices the hull alone to try settings.

`POUR_TILT=-30 run_chain.sh <tag>` runs everything from `plate_v7.py` in step 2 through step 6 plus the close-ups, after the build, the check, the propeller, the display sail and the stand (paths at the top of the script point to the author's machine). Blender exits 0 even when a script fails, so the chain stops unless `plate.log` ends with `PLATE OK`. The earlier raked-wall stand generator (`stand_v7.py`) is in the git history (commit `6378dd0`).

## Status

The design has been modelled and checked digitally:
- all parts are manifold, with no tiny colour islands
- clearance and swing checks pass, with **0 mm³** overlap between the cup and the cap; the furler goes on along its real path (head down the pin, foot down the pocket) with zero overlap at every 0.1 mm step and keeps ≥ 2.1 mm of pin in its eye, the display main's eye clears the seated furler even with the mast 0.6 mm high, the boom jaw's printed throat snaps 0.08 mm per side onto the neck, and the shroud feet clear their pockets by 0.21 mm
- the deck and cockpit soles are 1.12 mm (v7u; ray-cast: 3.9 % of the deck area is under 0.85 mm, was 42 %) and so is the coachroof roof (v7v)
- the hull prints in one piece (v7x): the outer surface is unchanged against v7w (at most 0.0015 mm over 16,412 rays), no wall is thinner than in v7w outside the old seam band, the G-code puts no support inside the fin slot or the rudder bore, and the longest unsupported bridge inside is 25.7 mm (v7w upper half: 46.6 mm)
- the shaft strut is printed on the hull (v7t) with no extra support and unchanged propeller clearances (≥ 2.08 mm to the hull, ≥ 3.0 mm to the rudder at ±35°); the rudder stock is Ø2.2 in the bore and measures 2.26 × 2.12 mm on the toolpaths
- the plate has been sliced, and the per-part G-code mass was fed back into the float calculation
- the G-code was checked layer by layer to prove both names print legibly
- every joint (fin socket, rudder bore, bulb posts, wheel bores) was measured on the sliced toolpaths, not only in the model; small holes still print smaller than their toolpaths show, so the rudder bore now has 0.25 mm of running clearance per side
- buoyancy, trim and the righting curve were computed independently from the exported STLs
- the stand's on/off path, clearances, overhangs, forward hold, tipping angles and neck stress were computed from the same geometry, and how far her weight bends the whole stand (with PLA creep) by 3D finite elements
- the one-piece propeller clears the hull by 2.1 mm and the rudder by 3.0 mm at any rudder angle up to ±35°, wherever its 0.6 mm of end play and ±5.8° of tilt put it, and the stand by 1.9 mm along the whole lift-off path; its running gaps were measured on the sliced toolpaths (at least 0.26 mm between the beads, the pin laid down on every layer). Whether it frees and spins is a print test, which is why the plate has a spare and the old three-part kit
- the transport sled's lowering path, fore/aft hold, rig clearances and stops, and band stretch were computed from the same STLs, and the sled was sliced
- all of the above was challenged by several independent model reviewers (see `REVIEW.md`).

**Test prints so far** (v7i/v7j hull halves, then a v7m set) showed these problems, all fixed:
- the blue bottom was too thin (1.2 mm since v7j);
- the Ø2.1 rudder bore did not take the stock (Ø2.5 since v7l, plus the drill pass for halves already printed);
- the v7l furler was too thin to print (thicker since v7m);
- in v7m the fin and the ballast cup opened in Bambu Studio as white, and the mast did not go home, so its shroud frame stopped short of the chainplates. The slicer had filled the blind mast socket with a support column. v7n sets each object's own filament, blocks supports in the mast bore, gives the mast 0.25 mm per side and moves the cleats to the deck edge (Assembly step 6 clears the socket of a v7m print);
- the v7m/v7n furler's hook hung over the masthead with nothing holding it sideways, so the head swung about ±18 mm, and it could not reach the cap at all with the mast standing 2 mm or more high. v7o keys the head into a slot behind a lip (Assembly step 8).
- the hull halves did not line up at the glue-up, even with filament pins in the lug holes. v7v replaced the 4 lugs with the seam ring, which fits one way only, and v7x removes the seam altogether: the hull prints in one piece.

**The one-piece hull has not been printed yet, and she has not yet been leak-tested or sailed.** The ball count, trim, heel, fit and tipping figures are calculations. Confirm them in the tank and on a test print before gluing the bulb shut.
