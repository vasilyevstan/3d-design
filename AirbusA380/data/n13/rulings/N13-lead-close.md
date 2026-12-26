# N13 closing ruling (lead): gear no-go per C15.5; owner decision board

Sources:

- S13/N13-gear-parts.md "g8" (R13/gear/g8);
- amend1–5;
- P1F/P2 slices and kit-n13 (all kit gates PASS);
- display clip fix (proven).

## 1. No-go confirmed

C15.5 is applied as written. **W → F4 and B → Y2.** Step 5 is not run and N13 is **not shipped as complete**. N12 stays the published
model.

| Hand | Gate | Read | Required | Miss |
|---|---|---|---|---|
| WR | G-STOP | 17.16..19.04° | 17.5..19.5 | **−0.34 low** (19.04 inside) |
| BL | G-STOP | 11.64..13.22° | 11.0..13.0 | **+0.22 high** (11.64 inside) |
| BL | G-ROBUST (+ sign joint pitch) | 2.922 | ≥ 2.95 | **−0.028** |

Every other gate passes on all four hands: G-JOINT-VIS ≤ 0.084 mm / 0.37 px, G-PIN ≤ 0.007, all controls fail as required, and the
pivot, cap, BOGIE-DIR, P1F/P2 and kit gates pass.

Both G-STOP misses are **band-position** misses, not width misses. WR's swing is 1.88 wide in a 2.0 band; BL's is 1.58 wide in a 2.0
band. So both can be centred.

## 2. Smallest next action (proposal for the owner, not executed)

**One G1A geometry try: per-hand stop-pad re-angle plus a B head seat-flat trim.**

**P1. Stop pads** (MG_PAD_D* on the fork, per hand). Each hand's band is centred; the angle is rounded to 0.05°.

| Hand | Re-angle | Expected swing | Margins |
|---|---|---|---|
| WR | **+0.40°** | 17.56..19.44 | 0.06 / 0.06 |
| BL | **−0.45°** | 11.19..12.77 | 0.19 / 0.23 |
| WL, BR | 0 (unchanged) | — | — |

- The conductor's suggested WR +0.35 leaves only 0.01 at the low end. **+0.40 is the ruling value.**
- Effects, which must be re-read:
  - BLG world drops by 0.45: 1.769 − 0.45 ≈ **1.32 ≥ 0.5**, before the joint pitch; re-read with C15.2.
  - WLG moves by +0.40 inside [5, 12].
  - **G-R ≥ 3.0** (BL 3.82 / WR 3.32 at μ 0.40; WR has a 0.32 margin, so the re-read is mandatory).
  - G-FREE, G-FIT, **G-LIFT/K-NECK**: the bogie swing envelope shifts by ≤ 0.45° and the nearest gap is 4.41.
  - C1-MATCH: the pad faces lie in the coupon region, so the BL and WR coupons rebind to the new pads, or the pad faces are excluded as
    a ruled change with the C13-style controls.

**P2. G-ROBUST for BL.** The pad re-angle does not fix the seat geometry, so the B seat flat is trimmed from **5.60 to 5.50** (half-span
2.80 → 2.75). The 6.20 head length is unchanged and each end chamfer grows by 0.05.

- Expected G-ROBUST 2.922 + 0.05 = **2.972 ≥ 2.95**, margin 0.022.
- Effects:
  - G-SEAT-LOAD: the area falls about 2%, still ≥ 1.01 with large margin (BL 5.575).
  - G-YAW: the capture is the 6.20 length, unchanged.
  - G-RETAIN: the capture is across the throat, unchanged.
  - K-B17c (seated) is re-planted with the 5.50 flat: −atan(0.25 / 5.50) = −2.603°, which must still FAIL.
  - BOGIE-DIR(cocked) is re-solved.
- **Ordered fallback inside P2:** a 5.40 flat (2.70, expected 3.022), then Y2.

**Cost.**

- G1A re-slice only: ≈ 1:07 / 13 g / 21, the same as now. G-CAP-GEAR stays about 3:20 / 40.5 / 81 against 4:15 / 48 / 95.
- P1F, P2 and P0W bytes are unchanged; the B tube is unchanged because the head is on the lower.
- **Stop rule:** one try. Any failure gives the same no-go board.

## 3. Owner board spec (gear builder or display builder; renders only, no geometry)

**Camera.** R13/critic/owner_n13_cam.json, 1517 × 345, with camera, crop, lights and materials locked (R2.6). Datums are fixed to the
wing and belly.

**Panels** (same crop, side by side, labelled):

- **A. N12 as published** (kit-b18 hashes P1F 669ed9a8…, G1W a6b8766a…, G1A a422e370…) on the stand.
- **B. N13 candidate as built**, from the g8 deposits: extended on the stand, bogies on their stops, white tubes, chrome rods.
- **C. N13 on the table**, legs compressed, 22-tyre stance.
- **D. Close-ups** at the same camera, 4× crop on WR and BL, showing the bogie hang against the G-STOP band edges, the band drawn as an
  overlay.

**Numbers table** on the board, mm and px for each hand (N12 against N13):

- hub drop;
- bare piston length;
- rendered un-occluded alloy (px);
- BLG rear tyre to belly (3D);
- visible OD;
- bogie world angle on the stand.

**Failing margins**, in plain words:

- "WR bogie may hang up to 0.34° shallower than its band";
- "BL bogie may hang up to 0.22° steeper than its band";
- "BL head seating margin 0.028 mm short of the robustness limit: the cock is still front-down in CAD, but not with the required
  margin".

**Owner choices** (one line each, with cost):

1. Ship N12 unchanged (0 h).
2. Run P1 + P2 above (1 G1A try, ≈ 1:07 print, all gates re-read; if it passes, step 5 and ship N13).
3. Override and accept N13 as built, with the three margins disclosed in the README. This is the owner's call only; the lead does not
   recommend it over choice 2.

**Board evidence lines.**

- Each panel's sha256.
- The camera JSON sha.
- G-VIS-OWNER reads from the same renders.
- A control: panel B rendered with N12 legs must reproduce panel A's numbers within 0.5 px.

**C16 (binding, 2026-12-26 16:43; conductor on autopilot for the absent owner chose option 2).** Run exactly one G1A try per §2.

- **P1:** WR pads +0.40°, BL pads −0.45°, WL and BR unchanged.
- **P2:** BL seat flat 5.50. The 5.40 fallback is allowed only inside this same try.
- **Re-read with the same controls:**
  - every pivot gate, including G-R ≥ 3.0;
  - G-STOP, BOGIE-DIR, G-ROBUST, G-LIFT/K-NECK and G-JOINT-VIS/FN;
  - K-B17c re-planted;
  - C1-MATCH, by rebinding the coupons or applying the ruled pad-face exclusion;
  - G-CAP-GEAR.
- **Stop rule:** any failure means a **final no-go**. Publish the §3 board; N12 stays published. There is no further try.
- **If everything passes:** run step 5 (R11.5), then the lead's final VALIDATION.
- The owner may override this choice on return.
