# Rev 22 round 2 — one-piece print-in-place propeller unit (as built, v7r)

Adopted from round 1: pin Ø1.2 in Ø1.8 bore (0.30 radial), cone gaps 0.30 normal, counterbore head, first-layer relief,
stub flare above hub, captive collar Ø1.9 > bore Ø1.8 (glue dam + keeps unit together), strut bore reamed Ø2.0, stub Ø1.7
bottoms at h 8.0 -> 0.2 boss gap. 2 units + 1 old 3-part kit (fallback) + strut on plate 5 (black).

## Change after slicing (my own, needs your challenge)
G-code parse (gcode_gap.py: G1/G2/G3, bead width from E) of the first build showed the rotor's inner walls print undersize
(counterbore 1.43 vs 1.50 design) -> min free gap 0.229 at z 0.52 (head region, 2 layers). Fix applied:
- head Ø2.4 -> Ø2.3, counterbore Ø3.0 -> Ø3.1 (head radial gap 0.40 design), hub Ø4.4 -> Ø4.6 (wall at counterbore 0.75).
- Bore/pin unchanged (0.30 design).

## Results (v7r, as sliced on P2S 0.4, 0.16 mm layers)
- Design gaps per layer: first layer 0.70, 0.40-0.42 in head/cone, 0.30 in bore.
- Sliced bead-edge free gap, both units, 18 layers to z 3.0, pin present on every layer:
  z0.20 0.66 | z0.36 0.35 | z0.52 0.32 | z0.68 0.37 | z0.84 0.36 | z1.00 0.39 | z1.16 0.36 | z1.32+ 0.265-0.268 (bore).
  Min 0.264 (vertical Ø1.8 bore wall, design 0.30).
- Play: axial 0.42 aft / 0.19 fwd; tilt ±5.75° (pivot h 0.75).
- Worst-case clearances over 36 rotations x {nominal, aft, 4 tilts} x rudder 0/±20/±35: hull 2.08 mm, rudder 3.00 mm.
- Unit mesh 5488 faces, 63.7 mm³, manifold; plate 5 3m39s, 0.34 g (2 units + kit + strut).
- Renders: diag7/v7r/unit/unit_printed.png, unit_section.png (half section).

## Questions
1. Is 0.265 sliced (0.30 design) in the vertical bore acceptable for PLA on a P2S, or widen bore to Ø1.9 (0.35)?
   Note: widening the bore also requires collar Ø2.0 to stay captive, and strut bore/ream Ø2.1.
2. Any material issue with the hub growing to Ø4.6 (scale ~0.30 m real hub on a ~1.2 m prop?) or the head change?
3. Anything else that would stop it freeing/spinning or make assembly fail? Reply: ACCEPT, or the specific material fix.
