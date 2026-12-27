# N14 brief: the gear in the position the real A380 has just after lift-off

S14 = /Users/stanvasilyev/.copilot/session-state/1152cd1e-5737-47eb-9b04-3f40d153c228/files/N14 (brief, reviews, rulings)
R14 = /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14 (fresh run root)
S13 = /Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/N13; R13 = /Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n13 (N13 evidence; reuse, do not modify)
Repo: /Users/stanvasilyev/projects/pet/3d_design, AirbusA380/ (published: kit-n12 e62fb58e, blend b2879afd at commit 880e5d8). N13 record: AirbusA380/REVIEW.md "Candidate N13", AirbusA380/data/n13/rulings/.

## Owner (27 Dec, 00:24)
"the gear is still not in correct position - check with references and real sources". Screenshot S14/owner-N14.png (N12 blend, full port side view from slightly below, on the stand); crops owner-N14-gear-crop.png, owner-N14-nose-crop.png.
Earlier owner statements still in force: take-off pose on the stand with the main gear free and moving; the same model level on a table with all 22 tyres down; no swaps, no loose parts; "your first attempt was correct with a longer stand and rear gear lowered down"; like the real aircraft, not a toy; simple, not over-engineered; easy print.

## Facts from real sources (S14/N14-gear-research.md, cited)
- Wing and body bogies are both trimmed (BTA); in every sharp lift-off/approach photo the WLG is front-low (~17–21° to the airframe, camera fits) and the BLG front-low in body frame, near level to the ground. N12's attitudes (W 17.7°, B 12.0° body) agree. Gear stations agree with Airbus AC.
- **The legs are extended in flight**: the visible polished slider is ≈ 0.43–0.56 main-tyre diameters in five photos = **≈ 3.0–3.9 mm at 1:200**. N12 shows 0.20 mm (static legs). The nose oleo is also extended in flight; the model's nose leg is static.
- No published oleo strokes; AC pit depths are not strokes.

## Conductor's diagnosis (to be confirmed or refuted by measurement)
The visible error is leg extension on all three gears, not bogie attitude or gear station. N13 built gravity-extending sliding oleos (W 2.70, B 2.40 stroke; bare piston 2.60–2.90 mm; P1F B receivers and P2 W pockets sliced and passing; kit-n13 e58bb7d5 packed, all kit gates pass). It did not ship only because the glued rod-in-fork socket prints sideways and tilts 0.79–0.94°, which pushed the W bogie's world attitude 0.42° outside the +5…+12° window (REVIEW N13; S13/N13-gear-parts.md g7/g8/g8b; S13/N13-lead-close.md).

## N14 objective
On the stand, from the owner's camera and against the photographs, the gear reads as a real A380 just after lift-off:
- mains extended with a visible slider matched to the photographs in mm (target band from the critic's matched-camera measurement, ≈ 3.0–3.9 mm), bogies at the sourced attitudes;
- the nose leg extended as photographed (if it fits; otherwise disclosed);
- on the table the same model sits level on all 22 tyres at the static height, as now.

## Constraints
- Reuse N13 wherever it passed (P1F/P2 receivers and slices, kit pipeline `pack_n13.sh`, gear scripts AirbusA380/scripts/n13). Fix the fork joint so the as-printed attitude is inside its sourced band (LESSONS: print joints that set a hang attitude axis-vertical or locate them on a printed shoulder).
- P2S, 0.4 mm nozzle, ≤ 4 AMS colours, walls ≥ 0.45 mm deposited, no glue in running joints, no tiny loose parts, kit caps 68 h / 920 g / 800 changes.
- **Every limit must name its source** (photograph band in mm/px, Airbus AC, a functional need). Settle reader definitions once, with controls that fail by a real margin. One bounded try per item. Never weaken a gate. No multi-round reader loops (N13 lost hours there).
- Digital validation only.

## Round 1: independent reviews (parallel; each writes its file in S14 and replies in 3 lines)
- **Shape critic** (S14/N14-critic.md): re-solve the owner camera from owner-N14.png; at matched cameras on the five photos (research file) and the owner camera, measure per gear in mm: visible slider, leg length belly→axle, bogie drop below belly/wing, bogie attitude, nose leg, leg rake. Compare N12 (published blend) and the N13 candidate (R13/gear/board, run6 parts). State the target band per gear with its source and every other visible gear toy cue (with mm and a fix).
- **Challenger** (S14/N14-chal.md): feasibility of (a) the N13 W/B oleos with the fork joint fixed (axis-vertical socket, printed shoulder, one-piece lower in another orientation, or another joint) — failing dimension per option; (b) a longer stroke if the critic's band needs > N13's (receiver depth, walls, G-EXTEND); (c) a nose oleo (stroke, receiver in P1F, nose share 0.32–0.41 N). Name which N13 gates carry and which must be re-read.
- **Defender** (S14/N14-def.md): likeness gained at the owner camera and the photos per print/assembly cost and risk; what not to add; the simplest path that ships.
- **Lead** (S14/N14-lead-review.md then S14/N14-lead-ruling.md after reading the three): binding ruling with exact numbers, files/functions, gates with sourced limits and failing controls, ordered fallbacks, builder steps and time boxes.
