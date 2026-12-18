# Rev 29 - one-piece hull, round 2

Round 1 (BRIEF.md) ruled FIX: stability was blocking (GM 10.76 / AVS 114.0 against gates GM >= 12, AVS >= 120), plus
bridge spans, interface settings, blockers and strut clearance. This round reports what was tried, what ships, and the
measurements. All numbers are from the sliced G-code (Bambu Studio CLI, P2S 0.4, PLA) and the same hydro/stability code
as round 1 (centre of mass from the G-code via gcode_com.py, not the STL centroid).

## 1. Stability: what fixed it

| hull variant (plate 1, same skin) | hull g | lead | GM mm | AVS deg | trim (stern-down) |
|---|---|---|---|---|---|
| v7w two-piece (shipped, same method) | - | - | 13.44 | 120.7 | 0.73 deg |
| v7x one-piece, lightning 0.45 mm lines (round 1) | 46.48 | 7.78 g / 49 balls | 10.76 | 114.0 | 0.59 deg |
| **v7x one-piece, lightning 0.30 mm lines, bridge flow 0.85 (ships)** | **44.10** | **10.24 g / 64 balls** | **13.61** | **122.6** | 0.65 deg |

Slicer tuning on the same model (hull-only harness, bed-only tree supports):

| run | change | hull g | sparse g | bridge g | max unanchored bridge |
|---|---|---|---|---|---|
| L0 | round-1 settings | 46.47 | 6.15 | 4.08 | 24.77 mm |
| L1 | + sparse_infill_line_width 0.30 (cavity modifiers), internal_bridge_support_thickness 0 | 44.64 | 4.31 | 4.07 | 24.44 mm |
| L2 | L1 + bridge_flow 0.85 (object) | 44.14 | 4.31 | 3.29 | 24.93 mm |

internal_bridge_support_thickness 0 saved nothing, so the default (0.8) is kept. Shipped: L2 minus that key.

### Rejected: designed transverse frames in a hollow hull (Grok's beams idea)

Built 15 transverse frames, 0.6 mm thick, 12 mm pitch, each a 45-degree pointed arch from the hull sides up to the
ceiling (apex 1.5 mm below the lowest ceiling+|y| on the station), no infill, bed-only supports:
hull **47.46 g** (heavier than lightning), and the slicer still bridged *across* the frames (y direction) - cockpit-sole
bridges **41.7 mm**, floating overhang walls **33.7 mm** at the transom step (ceiling step edges parallel to the
frames). Fixing it needs lattice frames, extra frames under every ceiling step and a forced bridge angle - more machinery
for at best ~2 g. Dropped; the code is removed.

## 2. Bridges and floating perimeters (plate 1 G-code, bridge_spans.py)

| | max unanchored bridge | runs > 20 mm | runs > 30 mm | worst floating perimeter |
|---|---|---|---|---|
| v7w upper half (shipped, deck-up) | 42.10 mm | 142 | 27 | 35.96 mm (overhang wall, cockpit sole z 9.26) |
| v7x one piece (ships) | 24.93 mm | 19 | 0 | 14.50 mm (outer wall, z 15.09, x -56.5 y 18.6, cockpit side) |

The 20-25 mm bridges are the cockpit-sole and side-deck undersides, inside the closed hull, over lightning; every one of
them was 30-42 mm in the shipped two-piece upper half.

## 3. Supports, blockers, strut

- Fin slot: 0 support samples inside (blocker x fin +/- 10, |y| < 2.4).
- Rudder bore: no support enters it. Support samples in its footprint run z -12.1 .. -3.5; the hull bottom there starts
  at z -3.0 (they hold the flat aft bottom round the bore opening).
- Prop strut: closest support centreline to a strut wall centreline 0.576 mm (= 0.35 xy gap + half line widths);
  Grok's 0.04 mm was a centreline-to-sample artefact of the harness without blockers.
- Strut boss trimmed to the keel flat (z -12.31) so the keel flat and the strut are the two bed contacts; 3 mm outer brim.
- Supports 14.39 g + interface 0.84 g (3 layers, 0.25 spacing, rectilinear, top z 0.16), all removable from outside.

## 4. Stand, other plates

- Stand rebuilt with the README command on v7x: **Stand.stl byte-identical** to v7w. Tip angles (any direction, min):
  sailing trim 29.4 deg (v7w 29.0), no lead 26.7 (26.7), display sail 26.9 (26.5), sail + furler 25.6 (25.1),
  cup full 29.6 (29.5).
- Plate 1 9h10 (hull), plate 2 52 min (keel cap, bulb cup, rudder), plate 3 45 min, plate 4 1h11, plate 5 4 min.
- Skin vs v7w: max drift 0.0015 mm over 16,412 rays; mast heel gap 0.249 (mast stops on the blind bore floor at z -3.3);
  keel intersection 0; rudder gap 0.679.

## Images

- `review29/v7x_tuned_sections.png` - side view of supports and YZ toolpath sections at x -60, -40, 0, 26, 60.
- Round-1 images still apply for the strut on the bed (`strut_on_bed.png`).

## Questions

1. Is anything still **blocking** shipping v7x (one-piece hull) as the default, with v7w (two-piece) tagged?
2. Are lightning 0.30 mm lines (0.4 nozzle) and bridge flow 0.85 acceptable for the internal ceilings?
3. The 19 internal bridges of 20-25 mm (all hidden, all shorter than in the shipped version): accept, or a concrete fix?

Reply GO or FIX; for FIX give the exact change, its cost in grams/GM, and the evidence. No new requirements without
evidence.
