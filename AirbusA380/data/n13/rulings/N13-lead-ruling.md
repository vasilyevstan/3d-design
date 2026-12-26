# N13 binding ruling: extended take-off gear that the owner can see

Lead, 26 Dec 00:15. Inputs: BRIEF-N13, owner-N13.png, N13-critic.md, N13-chal.md, N13-def.md and N13-lead-review.md.
Baseline: N12 published (f0f3782; kit e62fb58e…, blend cee0dadf…). Units are mm at 1:200 in the body frame unless stated.

**Ruling.** Each main gear gets a captive free-sliding oleo with stroke W 2.70 and B 2.40. Gravity extends it on the stand; the
table load compresses it to N12's static height. The body gear needs a deeper receiver in P1F. The nose gets 2.80 if it fits.
Pitch stays at 10°. The blend's z-fighting is fixed in the display only. No springs, detents, clicks, loose pins or swaps.

## R0. Disputes settled

| # | Dispute | Ruling and reason |
|---|---|---|
| D1 | Lead's M2 (vertical slot at the pivot) against the slider (chal, def) | **M2 withdrawn.** It adds no chrome (the critic's S13-05 cue). It shows a 2.4–2.7 mm slot. The stop face would have to be invariant to translation, and the cheek bottom fails the table (Z ≈ −0.7, lead §4). The slider wins. |
| D2 | B: retrofit inside the existing upper (def "drop-in") or not (chal C03) | **Chal wins.** Any B slider needs full-diameter depth ≥ s + L + 0.60. The B upper offers 2.393 from the gland to the land; above that the tenon envelope is 1.85, which allows only a Ø0.65 pilot. Even with L = 0, s 2.4 needs 3.0 > 2.79 (with the gland lowered 0.40). So **B needs a deeper receiver in P1F.** This holds with or without gravity drive, so a manual lock does not avoid it. |
| D3 | Strokes: critic W 2.75 / B 2.65 / N 2.88; lead 2.2 / 2.1 / 2.7; chal screens 2.3–2.9; def ≈ 2.5 | **W 2.70, B 2.40, N 2.80**, each ± 0.15 deposited (R2). |
| D4 | Gravity margin: lead's provisional 3.0 against chal/def 2× at μ 0.40 | **G-EXTEND ≥ 2.0 at μ 0.40**, so the slider still breaks away at μ 0.80 (above PLA–PLA static friction of 0.3–0.5). A 3.0 margin would need B L ≥ 3.09e = 6.3, i.e. a receiver about 9.3 deep (not credible). The ratio is mass-independent (chal C03). This is a new gate set before any trial, not a relaxed one. The pivot's G-R stays at **3.0**. |
| D5 | Manual lock as the fallback (chal, def) | **No lock.** On the stand nothing pushes the gear up, so a slider pulled down by hand stays down. The fallback is therefore the **same hardware, hand-set** (F1), with no detent or keeper. |
| D6 | Critic: two gear sets as an option | **Rejected.** The brief says no swaps and no loose parts. |
| D7 | Tail-strike control at 11.25° | **Retired for N13.** It legitimately passes with extended gear (def D07: +3.27 at 2.5 drop). The new control is 12.25° (R7). |

## R1. Mechanism (all mains; the nose under R5)

1. **Lower (alloy, one printed part per hand).** The visible piston is round:
   - Ø **1.50** W and **1.45** B (critic S13-05; aspect 0.95–1.05; replaces the 1.41 × 0.94 oval);
   - fork and closed eye unchanged in geometry and print orientation (on its side, eye axis vertical, keeping G-FREE/G-R).

   Above the visible piston:
   - a **keyed head**: a rounded rectangle with two flats, capture ≥ 0.20 per side over the throat;
   - a **flat top land** that forms the compression stop (R3).

   The bogie stop pads stay on the lower (chal C04), so the stop moves with the slider. The pads remain the N12 r8 pads
   (`MG_PAD_DW = MG_PAD_DB = 0`).
2. **Gland tube (white).** One part, printed axially with the gland on the bed as now.
   - OD **2.85 W** and **2.80 B** over the bore length.
   - Bore = piston + 0.30. Throat chamfer 0.30. Chamber matches the head with 0.15 per side nominal (≥ 0.12 deposited).
   - Walls ≥ 0.52 CAD and ≥ 0.45 deposited.
   - B gland plane lowered **0.40** (Z 7.927 → **7.527**; critic S13-05). W gland plane unchanged at Z 7.674.
   - The tube is open at the top for assembly.

   The OD growth costs about 1.8 px of radius at the owner's camera against about 12–14 px of drop (def D06).
3. **Tenon cap (white, the existing shoulder plus tenon).**
   - A keyed spigot closes the tube top.
   - Glue goes only on the spigot's sides. A **0.30 glue-relief groove** keeps the glued faces ≥ 0.50 from any running face.
   - The axial datum is the **printed rim-to-shoulder contact**, never a glue line (chal C04).
   - The cap's underside is the compression land.
   - Assembly: drop the lower's head into the tube from the top, then glue on the cap. Bogie halves are glued around the eye as in N12.
4. **Bearing spacing L** (land centre to land centre at full extension): **W ≥ 2.30, B ≥ 3.95**, or the value G-EXTEND requires on
   deposited mass and CG, if larger. Required depth from the gland: W s + L + 0.60 ≈ 5.6 (fits: gland to land is 10.20);
   **B ≈ 6.95**.

Files and functions (new version folder `scripts/n13/gear/` copied from `scripts/n10/gear/g1/r9/e/srcp/`):
- `n10_g1_geom.py`:
  - `LEG` / `SPIG` (L38–53): new piston, head, bore and cap parameters;
  - `lower_leg()` (L308–350): round piston and keyed head;
  - `upper_leg()` (L514–553): split into `gland_tube()` and `tenon_cap()`;
  - `tenon()` (L509): reads the new B socket profile;
  - NOSE dict and the nose builder (L64–66, L593–696).
- `n10_g1_build.py` (C1 coupons L115–135): rebind the coupons.
- `n10_g1_gates.py`: the new gates.

## R2. Strokes (pivot drop on the stand against the N12 table seat, along the leg axis)

| Gear | Stroke | Evidence | Owner camera (critic's solve, 5.11 / 4.89 px/mm) |
|---|---|---|---|
| W | **2.70 ± 0.15** | AC p87 2.55–2.66; APP2 2.69; TO4 2.83 / 3.23; TO3 2.86–3.19 | ≈ 13.8 px; exposed piston 1.67 → ≈ 4.4 |
| B | **2.40 ± 0.15** | AC 2.33; photos 2.69–3.21; lead 2.1–2.3. Capped by the receiver and stand: the BL −7° witness at 42.97 − 2.36 = **40.61 ≥ 40.50** with no stand change. | ≈ 11.7 px; belly gap 1.33 → ≈ 3.7; piston 1.93 − 0.40 + 2.40 = 3.93 |
| N | **2.80 ± 0.15** | AC 2.88; photos 2.64–3.41 | outside the owner's view |

Detail lost to the B cap: 0.3–0.4 mm under the photo mean, about 1.5–2 px. This is disclosed. B 2.60 is **not** authorised,
because it would force a stand change (the witness would be 40.41).

## R3. Compression, retention and seating

- **Compression stop.** The flat head-top land meets the cap underside. Deposited contact area must be ≥ 1.01 mm² per B
  (8.03 N at 8 MPa; chal C04). Never the pivot stop, glue line, pilot or tip.
- **Table datum.** The compressed pivot must sit at N12's static Z 3.500 ± 0.020 (deposited).
- **Retention.** The head over the throat must capture ≥ 0.20 per side at worst eccentricity, and resist ≥ 0.10 N unloaded at the
  yaw and play extremes.
- **Yaw.** The head flats in the chamber limit free yaw to **≤ ± 3.0°** at maximum deposited clearance.
- **Cocking.** Free tilt in the guide must be ≤ **4.5°**, i.e. 2g/L at the maximum deposited gap. That keeps the axle's lateral
  shift ≤ 0.50 (about 2.5 px).

## R4. Body receiver in P1F (airframe; this is the only airframe plate reopened)

- Enlarge the two B sockets in P1F from the v4 tenon pocket (1.80 × 2.36) to a round **Ø 3.00** pocket (tube OD 2.80 + 0.10 per
  side). The depth must hold the B tube plus cap at the R1.4 depth: about 6.95 from the gland, plus the cap and a 0.15 tip gap.
- Walls ≥ 0.45 deposited **to every neighbour on both hands**: wing and spar sockets, belly skin, bay walls (LESSONS).
- Keep the support blockers in the receiver: no support inside, with a ≤ 45° self-closing roof.
- Source: the B10 sockets generator (`scripts/n11/air/b10/src/`, sockets v4 → **v5**). The builder names the function in the
  report. `air/sockets/sockets.json` v5 feeds `tenon()` / `socket_poly()`.
- **Locality.**
  - The P1F CAD differs from N12 only inside the two receiver boxes (socket axis ± 2.5 in X and Y, Z 7.0–16.0).
  - Deposited: G-REROUTE (C05-WSKIN-9/10/11 definitions), with the receiver boxes as the item scope. N12-P1F as candidate must
    PASS, and K-BUMP2 planted outside the boxes must FAIL.
- P1A, P2 and P3 stay byte-identical to e62fb58e.
- If the nose (R5) needs a receiver too, it goes into this **same single P1F slice**.

## R5. Nose

- Same tube, head and cap scheme on the 8.5° axis.
- Stroke 2.80. Piston Ø 1.70 → keep 1.70 round. Nose share is 0.32–0.41 N to compress.
- It runs after the mains pass their screen (step 3). If its packaging or gates fail, **the nose stays N12 static** (F2, disclosed).

## R6. Pose and stand

- **Pitch stays 10.00°** on the P1F 10.002° socket (all reviewers agree). The stand socket must be bit-identical in CAD inside P1F.
- Stand s4a is unchanged unless S-HEIGHT fails on the deposit. In that case the fallback is a **+0.50** column (belly 55.77 ≤ 56.50).

## R7. Gates (each with its control; N13 gates are run with N12 as the candidate first, and it must FAIL)

| Gate | Pass | Negative controls (must FAIL) |
|---|---|---|
| **G-VIS-OWNER** | At `R13/critic/owner_n13_cam.json` (1517 × 345), with camera, crop, materials and lights locked:<br>• near WLG hub drop ≥ **12 px** and 2.55–2.85 mm;<br>• near BLG ≥ **10.5 px** and 2.25–2.55 mm;<br>• BLG rear tyre to belly, 3D, ≥ **3.50**;<br>• exposed alloy piston W ≥ 3.9, B ≥ 3.6 (mm and px).<br>Measured against fixed wing and belly datums. | N12 (0 px); zero travel plus a pitch or camera change; a uniform +1.2 stroke |
| **G-PHOTO-POS** | Frozen R2.6-1 picks for TO2 and TO4 (8 hands): mean photo − model ≤ 1.0 mm in magnitude, and improved by ≥ 1.5 against N12 | N12 (≈ 2.1–2.4) |
| **G-STROKE** | Deposited stand stop against table seat, per hand: W 2.70, B 2.40, N 2.80, each ± 0.15 | N12 (0) |
| **G-WALL-S** | ≥ 0.45 continuous walls on the tube, throat, chamber, cap and receiver. ≥ 0.12 running gap along the full 3D sweep of stroke plus assembly (chal C06-1) | 0.10 inward deposit mid-guide; a wall thinned by 0.15; the six-point-only reader |
| **G-RETAIN** | Capture ≥ 0.20 per side at worst play; 0.10 N | ledges opened by overlap + 0.05 |
| **G-YAW / G-TILT** | ≤ ± 3.0° / ≤ 4.5° at maximum deposited gap | round head; L halved |
| **G-EXTEND** | ≥ 2.0 at μ 0.40 using chal C03's two-reaction method on deposited moving mass and CG:<br>• pitch 9.70–10.25°;<br>• hang ± 0.5°;<br>• roll ± 0.3°;<br>• full stroke | planted 0.90 B guide; CG + 1.0 |
| **G-SEAT-SEQ** | Rigid unilateral set-down, both CGs (161.797 / 166.775):<br>• bogies level first;<br>• every slider seats with residual ≤ 0.010;<br>• no self-lock (L > 2μe at every contact state);<br>• T-STANCE: 22 tyres ≤ 0.0185, pitch 0.05°, roll 0.01°, nose share in band | bogie locked at the hang stop; + 0.08 residual on one B; + 0.08 glue gap under one cap |
| **G-SEAT-LOAD** | Compression land ≥ 1.01 mm² deposited per B | land 0.875 (N12 B gland) |
| **G-GLUE-SEP** | Glued faces ≥ 0.50 from running faces; datum on printed contact | glue on the throat |
| **G-NO-ZFIGHT** (display, R8) | 0 faces of any colour shell with a co-normal (cos ≥ 0.99) white face within 0.005 and overlapping area > 0. Two depth-jittered owner-camera renders (Solid and Material Preview) differ by 0 px in the fin, "380" and "MERIDIAN" masks | cee0dadf (fore-charcoal 75.2 %, aft-red 59.5 %) |
| **Re-runs** | • G-STOP, BOGIE-DIR, G-R ≥ 3.0, G-FREE (centred-only per A2.1, at both slider ends), G-GND, G-INSTALL;<br>• S-STAND, S-HEIGHT ≥ 40.50 (BL −7° witness), G-LIFT v4b/K-NECK over slide and pivot stroke;<br>• **G-TAILSTRIKE** ≥ +2.00 on packed and blend (A2.3 readers);<br>• C1-MATCH v2 with rebound coupons;<br>• kit-match on the print collection | • G-TAILSTRIKE: N11 pose, and **12.25° with N13 legs extended** (≈ +1.6);<br>• N13 legs compressed at 11.25° (+0.82) |

## R8. Blend z-fighting (display only; print meshes untouched)

- The blend gets a hidden **print** collection holding the kit-identical meshes (kit-match 115/115 runs on it) and a visible
  **display** collection.
- The display shares mesh data, except the white shells (fore-white, aft-white, nacelle outer shells). Those get display copies
  with the white faces under the colour patches deleted, and **no vertex moved**.
- A derivation gate checks that each display copy equals its print mesh minus exactly the coincident faces.
- Fallback: a +0.02 outward offset on the display copies of the colour shells, with viewport clip_start ≥ 1 mm. Disclosed.

## R9. Scope and caps

- **In scope:** the gear parts (G1W, G1A), P0 (complete W and B tube + lower + cap + bogie assemblies), C1, P1F (receivers only),
  and the blend.
- Stand only under the R6 fallback.
- **Out of scope, disclosed for the next cycle:**
  - critic S13-03 fence tab (P2);
  - S13-04 aft belly (P1F + P1A; a partial P1F-only fix would leave a new kink at the X 263.6 joint);
  - S13-06 rudder, S13-07 rub plate, S13-08 seam, S13-09 APU.
- **Caps:**
  - G1W + G1A + P0 ≤ **4:15 / 48 g / 95** (raised from 3:35 / 40.2 / 78, because there are five new caps, larger ODs and
    complete P0 assemblies);
  - P1F ≤ **21:55 / 244 g / 195** (N12 21:40 / 240.66 / 191);
  - kit ≤ 68 h / 920 g / 800 / 4 colours, unchanged.

## R10. Ordered fallbacks (one bounded try per item; stop rule: no third try, no gate edits)

- **F0:** R1–R8 in full.
- **F1:** G-EXTEND < 2.0 but everything else passes. Ship **hand-set**: the owner pulls each bogie to its stop on the stand,
  disclosed in the README. No detent.
- **F2:** the nose fails. The nose stays at N12; mains as F0 or F1.
- **F3:** the B receiver cannot meet its walls. B takes the largest s with L ≥ 3.40 that fits. If that is < 2.10 (G-VIS-OWNER
  B fails), **do not ship**. Send the owner a measured no-go plus a W-only before/after and let the owner choose. W-only is never
  reported as complete.
- **F4:** the W slider fails. Measured no-go. No static refresh is shipped.

## R11. Builders and time boxes

1. **Gear builder 5fe6dcd3** (60 min): B packaging and kinematics screen in CAD at B 2.40.
   - Deliverables: the head, chamber and L values; G-EXTEND, G-SEAT-SEQ, G-YAW / G-TILT, G-SEAT-LOAD; and the **receiver envelope**
     (Ø and roof Z) handed to step 2.
   - N12 is run as candidate first.
2. **Fresh airframe builder** (90 min, after step 1): P1F receivers (R4), one P1F slice, the P1F gates of record plus the locality
   gate. Then the stand only if S-HEIGHT fails. Then the kit pack.
3. **Fresh display builder** (45 min, in parallel from now): R8 and G-NO-ZFIGHT on cee0dadf, then on the final blend.
4. **Gear builder** (120 min): W and N screens, all gear parts, G1W, G1A, P0, C1 slices, the deposited gates.
5. **Gear builder** (60 min): stance, tail, lift and stand re-runs; final blend (with the R8 display set); renders; the
   **owner-camera before/after board** (N12 against N13, mm and px); R2.6-1 photo pairs redone.
