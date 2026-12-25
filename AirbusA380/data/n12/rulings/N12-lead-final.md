# N12 lead final ruling: kit e62fb58e / blend cee0dadf

Lead, 25 Dec 19:4x.

**Scope.** The frozen pair:
- kit `e62fb58e474175e66316fc5b614d0ebef8f07e5f8e86e1579f670082cfab1ee0`;
- blend `cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`.

**Inputs:**
- `N12-lead-final-request.md`;
- `N12-add-chal.md` (Final);
- `N12-add-critic.md`;
- `N12-add-def.md` (Final);
- `docs/*-N12-draft.md`;
- `R/n12/publish/gear` (SHA256SUMS, views/n12).

## VERDICT: ACCEPT WITH FIXES

The pair is accepted as is, with no byte changes. The fixes in section 3 are text only. The conductor applies and checks them; no
panel re-review is needed.

## 1. Lead's own checks (this session)

| # | Item | Evidence | Result |
|---|---|---|---|
| 1 | Kit hash | `shasum -a 256 n12/conductor-pack/kit-n12.gcode.3mf` = `e62fb58e…1ee0` | PASS |
| 2 | Blend hash | `publish/gear/AirbusA380.blend` = `cee0dadf…4806` | PASS |
| 3 | Publish set | `shasum -c SHA256SUMS`: 0 non-OK lines; SHA256SUMS = `da3fd0aa…` | PASS |
| 4 | Tail strike (R1 / A2.3) | Board `R2.6-2-runway-side.png`: N11 −5.47 / N12 +3.00 at 9.859°. Final blend min +2.43220 at 10.25° / −0.5°, deposit replay +2.37659, gap 0.05561 ≤ 0.20, record +2.37659 ≥ +2.00. Controls: N11 −5.468 and 11.25° +0.73…+0.92 both FAIL. | PASS |
| 5 | Bogie direction (R2) | Deposited seats W 17.70 / 17.71, B 11.97 / 12.00 body. World W +7.84 / +7.85, B +2.11 / +2.14 front-low, inside the ruled W +7…+10 / B +0.5…+3. G-R W 3.32 / B 3.91 ≥ 3.00, with the +1.40 aft-CoM control failing. | PASS |
| 6 | Caps (A1.1) | Kit 54:25:09 / 684.65 g / 686 against 68 h / 920 g / 800 / 4. P3 9:19:33 / 127.13 g / 233 against 9:25 / 128 / 235. Gear plates 3:23:38 / 38.28 g / 74 against 3:35 / 40.2 / 78. STAND 1:29:12 / 21.35 g against 1:45 / 30. | PASS |
| 7 | Swing (A2.1) | Centred-only, 0.00 on all four bogies; controls a / c FAIL. Solved v2 is disclosed as unverified (README item, defender B3). | PASS (disclosed) |
| 8 | C1-MATCH v2 (A2.2) | 9/9 coupons, worst 8.36e-6 mm. Controls b18, 0.05 shift and B14 pad all FAIL. | PASS |
| 9 | Stand (R5) | S-STAND deposited: static 4.575, sweep 4.410 (challenger bound 4.40976). G-LIFT v4d: peg 0.181, others 0.430 conservative. K-NECK −0.266 FAILs as required; widened-neck and empty-input controls FAIL. | PASS |
| 10 | Charcoal P3 on its own hash | 752/752 starter faces charcoal; 0 white px; N11 control white FAILs. | PASS |
| 11 | Airframe plates | P1F / P1A / P2 byte-identical to kit-b18. The critic finds 99 / 115 blend meshes bit-identical to the dry run; only the 16 nacelle halves differ. | PASS |

Panel on the final bytes:
- critic **ACCEPT**, 0 regressions;
- challenger **ACCEPT**;
- defender **ACCEPT WITH FIXES**, with B1 and B2 closed and B3 text applied. The defender's release recommendation is ACCEPT on
  this exact pair.

## 2. Ruling on the README "three largest differences"

**Chosen:** the critic's first two plus the engine starter. The draft's item 3 (rudder and gear secondary detail) and the
critic's "track" are **not** in the top three. The reason is ranking by visibility at the owner's cameras × departure from the
real aircraft:
- The starter is the one remaining **positive toy cue**. The critic calls it a dowel on the lit 2× crop
  (`engine-ams-N11-vs-N12.png`) at N11 final and again at N12. It sits at the front engine camera, on all four engines.
- The secondary detail items are **omissions** of sub-millimetre detail. They have been disclosed since N11 (items 2 and 4),
  each with a measured print or visibility reason.
- The track is +1.00 / +1.20 mm, a print clearance against AC p. 287. That is about 2 % of the track and not readable at the
  owner camera; it stays in the disclosure text.

Binding README text (replaces L344–347):

> The three largest remaining differences from the real aircraft (lead, N12):
> 1. **Static legs:** the main and nose legs are at their loaded static length. On the stand the airborne oleos read an
>    estimated 2.3–2.9 mm short (New in N12, item 3).
> 2. **Aft belly:** 0.43–0.93 mm low at X 200–290, with a kink at X 240. This is next cycle's first item (New in N12, item 9).
> 3. **Engine spinner tips:** each GP7270 spinner ends in a Ø1.455 × 2.600 mm charcoal print-support stem, 0.109 mm ahead of
>    the intake lip. The real tip is a cone, and in close-up the stem reads as a small dark dowel. A flush snip is optional
>    (New in N12, item 5).
>
> Also still left out (disclosed): the rudder split at Z 87, the fin-tip seam, the outer elevator split, the gear torque
> links, steering cylinders and brace knees (New in N11, items 2 and 4). The main-gear track is +1.00 / +1.20 mm wider than
> AC p. 287 for print clearance.

## 3. Fixes (text only; conductor applies them, no re-review)

1. **Placeholders.**
   - `{BLEND_SHA}` becomes the full `cee0dadfc28e0498c941d5cde2d855df689c7bac106b25c9e106ded67cc94806`. It appears at README L109
     and REVIEW L61.
   - REVIEW `{LEAD_FINAL}` and `{LEAD_LINE}` are filled from section 4.
   - Gate: grep for `\{[A-Z_]+\}` in README / REVIEW / LESSONS returns 0. Control: the current drafts return 3 files / 4 hits.
2. **README L344–347** is replaced by the section 2 text.
3. **R2.6-4 proportions caption** (critic's non-blocking note). Add one README sentence under that board:
   > "Gland-to-tyre-top 0.67 / 0.93 / 0.07 mm is not the exposed chrome. The airborne exposed piston would be 3.47 / 3.76 /
   > 4.25 mm against the model's 2.41 mm (nose)."

   No re-render.
4. **REVIEW "What the owner was right about" › Tail strike.** The sentence ending "…13.5° fully extended" lacks its full stop.
   Add it, and keep the F04 qualification as written.
5. **Owner message (R9).** Publish front-low (this pair). Offer **N12-RL** `ff714b428976…` (rear-low, N11 gear plates on the N12
   stand, also clear of the tail, unpublished) as the one-line alternative. Advise printing **P0** before the body.

## 4. REVIEW lines

- **Verdict line:** `**Verdict: ACCEPT** — lead final on kit e62fb58e… / blend cee0dadf…: 10° stand clears the tail by +2.38 mm (record, ≥ +2.00; N11 −5.47), bogies front-low as photographed, 22 tyres flat on the table, 54.42 h / 684.65 g / 686 changes.`
- **Lead line:** `Lead: **ACCEPT WITH FIXES (text only, applied)**. Own checks 11/11 PASS on the exact pair (hashes, 213/213 sums, tail strike +2.37659 deposit / +2.43220 blend with N11 and 11.25° controls failing, W +7.8° / B +2.1° world front-low, G-R 3.32 / 3.91, caps, C1-MATCH v2, S-STAND 4.410, K-NECK −0.266 fails as required, charcoal starters 752/752). Swing is certified centred-only (disclosed); the largest remaining differences are static legs, aft belly −0.93 mm and the spinner-tip stem.`

## 5. Not reopened

Pitch, stops, legs, caps, plates, stand and gear stay as ruled. Next cycle, in order:
1. S04 aft belly;
2. airborne leg extension (option 2, if the owner wants it);
3. a conical spinner tip that prints without the stem.
