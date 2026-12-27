# N14 lead review: gear position (REVIEW phase; own measurements)

Sources:

- N12 kit-n12 STLs: R13/../n12/gear/kitrows/kit-n12, assembled body frame, table pose, ground Z 0. Probes with trimesh: bounds and +Z
  rays.
- Airbus AC values as quoted in S14/N14-gear-research.md (§7-2-0 p.287, §2-2-0 p.34).
- Owner screenshots: S14/owner-N14*.png.
- Photo 2, D-AIMA Stuttgart (public domain), fetched to S14/lead-ev/aima.jpg (2896 × 1936). Crops: lead-ev/aima_gear.png (2×) and
  aima_nose.png (3×).

Photo reads are **raw projections**, taken from below at roughly 20–30° elevation. Because of that, a tyre's vertical extent reads
about 1.1–1.2 D (the tread shows), so every "× D" photo ratio below is a **lower bound**. The matched-camera numbers from the critic
supersede them.

## L1. Gear stations and pitch are correct; "position" is not a station error (measured)

| Item | Model (N12) | AC 1:200 | Δ |
|---|---:|---:|---:|
| Nose axle X | 24.70 | 24.85 | −0.15 |
| WLG bogie centre X (mean of axles 163.63 / 172.13) | 167.88 | 167.90 | −0.02 |
| BLG bogie centre X (175.76 / 184.26 / 192.76) | 184.26 | 184.25 | +0.01 |
| Axle pitch W / B | 8.50 / 8.50 | 8.50 | 0 |
| Tyre Ø main / nose | 7.00 / 6.35 | 7.00 / 6.35 | 0 |

No change is needed. **G-STATION** is to be carried as a regression gate (≤ 0.25 from AC). Control: a WLG 1.0 aft plant fails.

## L2. The visible error is leg length (extension), confirmed on B and N; W needs the critic's matched read

Static N12 drops in the body frame, measured from the skin to the axle centre:

| Gear | N12 static | N12 in Ø | Photo 2 raw (lower bound) | Photo slider |
|---|---|---|---|---|
| Nose | keel Z ≈ 12.8 (interpolated X 20–30: 17.25 / 12.14 at Y 3–0) to axle 3.18 = **9.6 mm** | 1.51 Dn | **≈ 1.9 Dn** | ≈ 0.54 Dn |
| BLG | belly Z 9.58–9.85 (ray at X 184.26, Y 10–13.8) to axle 3.50 = **6.35 mm** | 0.91 D | **≈ 1.0–1.2 D** | — |
| WLG | wing lower skin Z 17.16–18.59 (N13 W screen) to axle 3.50 = **≈ 14.4 mm** | 2.06 D | ≈ 1.76 D, ambiguous: the wing underside is seen as a plane from below | ≈ 0.47 D |

- **B and N** read clearly short. The shortfall is **≈ 0.6–2.0 mm on B and ≈ 2.5–4.4 mm on N** at 1:200, before the from-below
  correction.
- **W** is not resolved by a raw from-below photo.
- The research band for the visible slider, **3.0–3.9 mm** (0.43–0.56 D, five photos), stands as the provisional target. My 0.47 D W /
  0.54 Dn N reads fall inside it.
- N12 shows 0.20 and N13 showed 2.60–2.90. N13 is therefore **0.10–1.30 short of the band even if it had shipped**.
- **Required ruling input from the critic:** the matched-camera drop and slider per gear, in mm, with its spread. The ruled stroke =
  band − static visible slider, per gear.

## L3. Bogie attitude matches the sources: no change

- In the owner screenshot (camera with the aircraft pitched about 10°), the WLG is front-low about 9° in the image and the BLG is about
  level. That matches all five photos and the README stand reads (W +7.84, B +2.11 world).
- The **N13 lesson** applies: any joint that sets the hang attitude must print axis-vertical or seat on a printed shoulder (LESSONS;
  N13 g7/g8 tilt 0.79–0.94°).

## L4. B stroke beyond 2.40 is capped by the stand, and the owner has already endorsed a longer stand

- N13 R1 capped B at 2.40 because the BL −7° witness height was 40.61 against S-HEIGHT 40.50, with no stand change.
- The owner said: "your first attempt was correct with a **longer stand** and rear gear lowered down". The stand cap is therefore an
  **owner-overridable cost**, not a requirement.
- If the band needs B ≥ 2.8, the ruling must raise the stand neck by ≥ (s_B − 2.40) + 0.10, plus a re-run of S-STAND, S-HEIGHT and
  tip-over (≥ 22.5°).

## L5. Nose: static leg, visibly short; the largest per-gear miss

- The nose shortfall (≈ 2.5–4.4 mm) is the largest. The nose is also the first gear the owner's side camera sees.
- The owner also needs 22 tyres down on the table at the nose share **0.32–0.41 N** (G-SEAT-SEQ T-STANCE).
- A gravity nose slider must carry that share on the table and extend on the stand (stand pitch 10° nose-up).
- Feasibility is for the challenger. If it is infeasible: disclose it, and do not ship a fixed long nose leg, which would tip the table
  stance (the 22-tyre requirement is the owner's).

## L6. Toy cue: WLG white upper leg reads as a plank (owner crop)

- In owner-N14-gear-crop.png the white W upper leg and door read **≈ 80 px against a tyre Ø of ≈ 100 px (0.8 D)**.
- In photo 2 the WLG strut reads **≈ 25 px against 85 px (≈ 0.3 D)**, with the door dark in shadow.
- STL: the W upper at Z 17.0 spans X 162.45–169.30 (**6.85 mm**, including the brace and door). The strut proper is ≈ 1.0–1.1 mm at Z
  9.5–15.5.
- The visible plank is the door/brace slab. Fix candidates, cost permitting: (a) thin the door to its real proportion, ≤ 0.35 D
  projected; (b) a second-ranked item.
- The critic must confirm this at a matched camera.

## L7. Track: verify the AC datum before acting

- Model bogie centre |Y|: W 31.64 → track **63.28** (AC 62.28, +0.50 per side); B 13.76 → **27.52** (AC 26.32, +0.60 per side).
- If the AC track is measured between the gear centrelines, the model is 0.5–0.6 mm wide per side. That is invisible from the side and
  about 1 px at the owner camera.
- Rank: low. It goes to the critic to confirm against AC fig 2-2-0 before anyone moves receivers. P1F/P2 receivers are sliced and
  passing.

## Ranking (visibility × fixability ÷ print cost)

1. **Main oleo extension to the photo band** (L2). Reuse N13 (P1F/P2 receivers, tubes, caps, P0W/P0A). Fix the fork joint per L3, and
   size the stroke from the critic's band. The stand height follows L4.
2. **The fork joint printed axis-vertical or shoulder-located.** It is the single N13 blocker. Its limit source is the W world window
   +5…+12° (sourced from photos, N13 A1.5).
3. **Nose extension** (L5): a challenger feasibility answer is needed. Disclose it if infeasible.
4. **W door/brace plank** (L6), if cheap: a P2/G1W-only change.
5. **Track** (L7): verify only.

**Not to change:** stations, axle pitch, tyres and bogie attitude bands (L1, L3).

## Open inputs needed for the RULING

- **Critic:** the per-gear matched-camera drop and slider band in mm. This is the target source.
- **Challenger:** the joint option with its failing dimension; the stroke and receiver depth at the band top; nose feasibility.
- **Defender:** likeness per cost, and whether L6 and L7 are worth it.
