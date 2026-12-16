# Aircraft lessons

These lessons come from earlier aircraft. Each one cost at least one candidate. Add new lessons at the end of the matching section, with the
model, the candidate and the evidence.

## Shape
- **Fit every view, not one.** The 747 nose matched in plan (c20) and was still wrong in side profile. The owner saw the curve at
  once (c21, "not a correct curve of the nose"). Profile the crown, chin, half-breadth and section at each station against the
  manufacturer's side, front and plan views, together.
- **Size a captive pivot from the outside in.** On the 747 c22 trial both head radii exceeded the eye throat radius by
  at least 0.163 mm in the slice, but the eye was 3.02 mm across beside 3.31 mm tyres. Check the visible envelope and sweep the
  actual brake flares with the bogie: the forward flare hit the shoulder at 33.86° instead of the intended 50°.
- **Register the glazing to the corrected skin.** Hold each windscreen pane's corner stations (x) from side photographs and take |y| from the
  skin at that station, so that a narrower nose does not push the panes off the surface (747 c20 P5 ruling).
- **The cockpit must not read as a face.** Separate panes plus a dark "mouth" read as a cartoon. Make the anti-glare and glazing one
  dark shape that abuts the panes, as on the real aircraft (747 c16).
- **The livery changes the perceived shape.** A band edge that converges at the nose tip or steps at a seam reads as a shape error.
  Keep band edges level to the station where the real cheat line turns (747 c15).
- **Hump and upper deck.** Check the hump crown height above the main crown against the manufacturer's data. A 1.5 mm excess at
  1:353 was obvious (747 c16).
- **Tail cone and APU.** A flat pipe face reads as a toy. Taper to a short, real nozzle (747 c20).
- **Engines.** Model the fan as an integral disc with relief ribs and a spinner, anchored to the lip. Never print a loose fan.

## Printing (Bambu P2S, 0.4 mm nozzle, AMS)
- Walls and rods must be ≥ 0.45 mm in the print orientation, and engraving ≥ 0.3 mm wide and deep. Thinner features vanish in slicing.
- A bridge or rib must be anchored at both ends, with a measured bead overlap on the layer below (747 c20: 96/96 rib ends anchored).
- The Arachne "negative extrusion width" crash on fine gear came from overhang walls. Fix it with `detect_overhang_wall=0` per object (747 c19).
- Bambu CLI 3MFs need object-level extruder and print settings. With volume-only settings, the file reloads with wrong colours or ignores the supports
  (see `Margaret/scripts/patch3mf.py`).
- Keep the caps explicit: time, grams, colour transitions per plate, stand mass. Count colour transitions; they cost time and purge.
- Gear prints on its side with build-plate-only supports and 100% infill. Each gear unit is one piece, including its tyres, hubs, brakes and door. A single tyre is never a print of its own (747 c21).

## Gates
- **Check the printed opening, not just the pin diameter.** In the 747 c23 snap fork, the slicer left a 0.821 mm
  opening for a 0.785 mm axle. Project the actual bearing layers together and sweep the axle through the mouth.
  A clear exit even with all layers superimposed disproves capture by those lips; a blocked projection alone
  does not prove retention. Check the registered layers, axial travel and tilt before accepting a joint.
- **Test each road against local backing.** Every layer island had a foothold in the 747 c22 slice, yet 3.51 mm of a
  door web had no backing. A convex hull also hid an unsupported shoulder. Use the preceding bead footprints, check
  each bridge end on its own path and reject a missing landing even if the rest of the island is connected.
  Trace continuous extrusion across G-code commands regardless of feature tags. On the 747 c23 level trial,
  an `Outer wall` started with 3.812 mm of unbacked centreline despite all tagged bridges passing.
  Compare with the released part using the same test; check edge overlap separately from centreline support.
- A rib or spoke gate that samples prescribed points passes on a filled annulus. Add separation and gap checks (747 c20 RB-sep).
- Wire gates to the live inputs (the current skin and current stations), not to copied constants (747 c20, NO/NS gates).
- Every gate needs a negative control that fails. Prove "no geometry change" with per-STL SHA-256 after gate- or doc-only fixes.

## Rendering
- Blender Workbench shadows paint streaks that look like surface defects. Render with `show_shadows=False` and prove the cause with a probe
  before changing geometry (747 c20).
- Match the owner's camera when answering a screenshot, and show the before and after from that angle.

## Stand
- Use one leg, white, a large thin base and a slim curved swan-neck. Hold the model by a keyed belly peg in a takeoff-climb pitch. It must not
  hide the aircraft head-on (747 c19/c20).
- Check the CG offset over the base, the tipping angle, peg clearance per side, and lift-off along the peg axis. Stand mass ≤ 18 g for a 200 mm model.
- Cradles that wrap the fuselage hide the shape. A pole into the body is acceptable when it is keyed and hidden at the belly.

## Process
- Four model families review independently. The lead's ruling binds, and the challenger and the shape critic must attack it.
- When a gate cannot pass, find the root cause by probing and rule a buildable fix. Never hold the old shape silently.
- Use a fresh output folder per run. Never publish from a stale export.
- Answer each owner remark with an image from the owner's angle and a measured number.
