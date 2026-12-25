MERIDIAN 380 N12 printable parts, extracted byte-exact from the meshes inside the sliced plate projects packed in
kit-n12 (AirbusA380.gcode.3mf sha256 e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0). Plate frame (each STL sits where it sits on its plate). Suffix -N = AMS slot N
(1 white #F3F1E9, 2 charcoal #383C42, 3 alloy #A9ADB2, 4 red #CF263B); one part per colour body, so print parts of one name
together as a multi-colour object. parts.tsv maps every file to its kit plate, that plate's G-code sha256 and its source.
Not included (not printable parts): fore-plate modifiers and blockers (Blocker-*, NSOCK-solid-collar, NCG ballast inset).
P0-* = pre-print fit proof plate; C1-CTL-* = calibration coupons (cost:false).

N12 changes vs N11 (geometry): 25 files. GP7270-<E>-1 and -2 (P3: the spinner-tip starter, Ø1.455 x 2.600, moved from the white -1 part into the
charcoal -2 part); the alloy bogie halves *-bogie-A-3 / *-bogie-B-3 on G1A and P0 (r8 front-low stop pads); C1-CTL-free-* and C1-CTL-stop-* (N12 coupons);
Stand-1 (s4a, 10 deg).
Same geometry as N11, new encoding: 38 files (G1W legs, leg-lowers, charcoal bogie halves, nose wheels, N-doors, GP7270 -3, other coupons): equal
vertices, faces and volume, but re-extracted from the N12 source projects, so their triangle order and header differ.
Byte-identical to N11 apart from the header: 14 files (Fuselage-*, Wing-*, Stabilizer-*, *-spar-*).
Print set check (gear chain, mk_printset_n12.py --kit): 77 STL, every kit plate covered, AMS slots 81/81 equal to the source plates, PRINTSET PASS.
