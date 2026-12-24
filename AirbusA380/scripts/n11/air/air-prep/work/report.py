import json, sys
O = sys.argv[1]
d = json.load(open(O + "/n10-air-prep.json")); L = []
a = L.append
a("# N10 air-prep: N9 airframe at 1:200 (x1.25 about the N9 origin) and the two body splits\n")
a("Measure only, no geometry decisions. Source: repo `AirbusA380/AirbusA380.blend` sha256 c33b70ed (8599c18), scratch copy `work/n9.blend`; meshes in the body frame (all object transforms identity), scaled x1.25 -> `work/n9x125.npz`. Scripts: `work/export.py`, `work/prep.py`, `work/keyroom.py`, `work/report.py`. Data: `n10-air-prep.json`. Units mm, 1:200 body frame (X aft from nose, Y span, Z up as published).\n")
w = d["body_whole_fit"]["upright"]
a(f"Whole body (all 4 colour volumes): {d['body_whole_bounds'][2]} -> best upright square {w['xy_extent'][0]} at {w['rot_deg']} deg: **does not fit** 256 (margin {w['margin_xy_per_side']} per side).\n")
a("**The body section is solid CAD at both cuts and at +/-12** (one polygon, no cavity; the tiny 'holes' are colour-volume slivers of area 0.000). The printed wall is the slicer's perimeters plus infill, and a 20x20 key or receiver is cut into solid stock. 'Stock' below = material left between a 20x20 square at Y0 and the outer skin.\n")
for n, c in d["cuts"].items():
    a(f"## {n}: X {c['x']} (N9 X {c['x_n9']})\n")
    a(f"- Fore bounds {c['fore_bounds'][0]} -> {c['fore_bounds'][1]}, size **{c['fore_bounds'][2]}**")
    a(f"- Aft bounds {c['aft_bounds'][0]} -> {c['aft_bounds'][1]}, size **{c['aft_bounds'][2]}**\n")
    a("| variant | orientation | rot about bed normal | XY extent | Z | fits 256^3 | XY margin/side |"); a("|---|---|---:|---|---:|---|---:|")
    for k, lab in (("fore_fit_bare", "fore bare"), ("fore_fit_with_12mm_male", "fore + 12 mm male"), ("aft_fit_bare", "aft bare"), ("aft_fit_with_12mm_male", "aft + 12 mm male")):
        for o, v in c[k].items():
            a(f"| {lab} | {v['desc']} | {v['rot_deg']} deg | {v['xy_extent'][0]} x {v['xy_extent'][1]} | {v['z']} | {'yes' if v['fits'] else 'NO'} | {v['margin_xy_per_side']} |")
    a("\n(+12 mm male = a 20-wide key projecting 12 mm from that part's cut face; margins exclude brim, prime tower and exclusion zones.)\n")
    a("Nearest feature of each kind (distance from the cut plane along X; 0 = the cut passes through it):\n")
    a("| kind | side | distance | feature | X range |"); a("|---|---|---:|---|---|")
    for k, v in c["nearest_by_kind"].items():
        for s, q in v.items():
            a(f"| {k} | {s} | **{q['d']}** | {q['feature']} | {q['x'][0]}-{q['x'][1]} |")
    a("\nCut section (all colours, YZ):\n")
    a("| station | outer perimeter | area | height x width | max inscribed dia | best 20x20 centre Z | stock to skin (best Z) | at Z 34.5: to skin / to non-white |"); a("|---|---:|---:|---|---:|---:|---:|---|")
    for k, v in c["key20_room"].items():
        s = c["sections"][k]; at = v["at_z34_5"]
        a(f"| {k} (X {v['x']:.3f}) | {s['outer_perimeter']} | {s['outer_area']} | {v['outer_height']} x {v['outer_width']} | {v['max_inscribed_circle_d']} | {v['best_key_centre_z']} | {v['best']['to_outer_skin']} | {at['to_outer_skin']} / {at['to_nonwhite']} |")
    a("")
ca = d["cuts"]["a_challenger_C04"]["nearest_by_kind"]["charcoal"]; cb = d["cuts"]["b_defender_D07"]["nearest_by_kind"]["charcoal"]
fin = d["cuts"]["b_defender_D07"]["nearest_by_kind"]["fin root"]["aft"]["d"]
a("## Notes for the lead\n")
a(f"- (a) X 225.00 clears all charcoal, but only by **{ca['fore']['d']}** fore / {ca['aft']['d']} aft (an upper-deck window), so the seam grazes a window edge. (b) X 263.584 sits mid-gap at {cb['fore']['d']} / {cb['aft']['d']}, and {fin} ahead of the red fin root.")
a("- Both cuts leave the wing slot, the forward and aft spars, the stand socket and the gear bays in the fore part. The tail spar, the stabiliser roots, the fin and the N9 tail are aft in both.")
a("- Both fore parts fit upright (45 deg) with >= 26 mm XY margin per side, including a 12 mm male. Both aft parts fit upright and on their side.")
a("- Key room: at (b), the aft receiver at +12 has only 1.59 mm of stock to the skin for a 20x20 at Z 34.5 (2.36 at the best Z, 35.7); at (a) it is >= 3.58. A 20x20 at Z 43.125 (34.5 x 1.25) does not fit in either section, so the defender's Z 34.5 must be a 1:200 value.")
a("- 'Stand socket' X range = stand vertices above the local belly line in the take-off pose (an upper bound on the socket extent). 'Gear bay' = leg and stand-gear vertices above the belly line.\n")
a("## N9 parts at 1:200 (body-frame bounds as posed; min square = smallest XY square over rotation about Z)\n")
a("| part | size X x Y x Z | min | max | min bed square |"); a("|---|---|---|---|---:|")
for k, v in d["parts_1to200"].items():
    a(f"| {k} | {v['size'][0]} x {v['size'][1]} x {v['size'][2]} | {v['body_frame_bounds_min']} | {v['max']} | {v['min_bed_square']} |")
a("\nThe stand is the N7 D5 stand as posed in the body frame. The wings are in flight pose; the challenger's upright print lane is 155.3 x 32.6 x 177.6.")
open(O + "/report.md", "w").write("\n".join(L) + "\n")
print(len(L))
