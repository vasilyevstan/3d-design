# A380 1:200 gear: assembly and use (N11, gear d9)

These are the owner steps for the gear **as shipped**: kit `kit-b18` (sha `a60e8fa5…`), with gear d9 and stand s3c (pitch 14.88°). The airframe is the kit-b18 airframe, unchanged from the published blend.
- Gear d9 is the N10 gear r9e plus three N11 items: **G1v2** dished wheel faces, **M2** brake discs and **G2** tapered wing-gear doors (`N11_ITEMS=g2,m2,g1v2`). Every step that the items do not touch is the N10 step, unchanged.
- Every number comes from the d9 geometry (`n10_g1_geom.py` with the items) and the gate lines of the shipped plates. The gate lines are in `data/n11-gear-gate-lines.txt`; the d9 report (`data/report-N11-gear.md`) counts 257 GATE (0 FAIL) and 174 controls, all failing as required.
- Where a shipped value differs from the first ruling, the text says so. The list at the end of section 7 collects these.
- All sizes are in mm at model scale unless marked otherwise.
- "Sliced" means measured on the sliced G-code, not on the CAD.

## Parts

| Part (STL / plate object) | Plate | Colour | What it is |
| --- | --- | --- | --- |
| `WR-leg-upper`, `WL-leg-upper`, `BR-leg-upper`, `BL-leg-upper` | G1W (kit plate 5) | white | Visible strut: tenon on top, D-bore at the bottom (the gland). The wing legs carry the G2 door: 0.65 thick, tapering from 5.00 to 3.60 wide over its lower 5.30 |
| `N-leg` (`N-leg__white` + `N-leg__alloy`) | G1W | white + alloy, one part | Whole nose leg with its axle, aft doors and forward brace |
| `WR-`, `WL-`, `BR-`, `BL-leg-lower` | G1A (kit plate 6) | alloy | Piston, paddle with the closed eye Ø2.76, stop tail, D-spigot on top |
| `WR-`, `WL-`, `BR-`, `BL-bogie-A` | G1A | alloy + charcoal | **Outboard** bogie half: axle peg Ø2.50 and the D-pin. Dished wheel faces (G1v2); alloy brake discs (M2) except on the body gears' aft axle |
| `WR-`, `WL-`, `BR-`, `BL-bogie-B` | G1A | alloy + charcoal | **Inboard** bogie half: blind hole Ø2.60 × 0.90 deep and the D-pin socket. Wheels as on bogie-A |
| `N-wheel-R`, `N-wheel-L` | G1A | charcoal + alloy | Nose wheels with a keyed (D) bore and a dished face (hubcap R 0.70) |
| `WR-bogie-A/B`, `WR-leg-lower`, `BR-bogie-A/B`, `BR-leg-lower` | P0 (kit plate 9) | as above | Pivot proof, rebuilt from the d9 parts; its deposits equal the G1A parts of the same name (`data/p0id/`) |
| `CTL-*` coupons | C1 (kit plate 8) | white | Optional fit coupon; not needed for assembly |

**Plate totals** (kit-b18 counts, from `data/n11-gear-totals.json`):
- G1W: 1.355 h, 15.80 g, 38 colour changes.
- G1A: 1.147 h, 12.13 g, 18 changes.
- P0: 0.899 h, 10.37 g, 18 changes.
- C1: 0.376 h, 1.79 g, 0 changes (not costed).
- The d9 slice reader counts 39 / 19 / 0 tool changes for G1W / G1A / C1 (`data/n11-gear-totals.json`), one more than the kit on G1W and G1A, as in N10.

The gear's mass is 3.80 g (N10: 3.79 g). The four moving bogies weigh 3.04 g in total (N10: 2.98 g): 0.587 g each for a wing gear (W), 0.935 g each for a body gear (B). The moving bogies gain 0.06 g with the G1v2 and M2 changes (`data/n11-gear-masses.json`).

**What N11 changed on the gear.**
- **G1v2 dished wheels** on all 22 wheels: an asymmetric dish on each outer face, a vertical lip wall (r 1.238, Z 0–0.20) and a flat hubcap, R **0.75** on the main wheels and **0.70** on the nose wheels. The rims print complete (G-RIM-v2 22/22) and nothing else on the wheel changes (G-BYTE-WHEEL 0.000 mm³).
- **M2 alloy brake discs** (R 2.30) on the inner face of the **16 braked wheels**: both axles of each wing gear and the front and middle axles of each body gear. The body gears' aft axle (4 wheels) is unbraked, as on the aircraft (G-BRAKE 16/16, 4/4 aft clear).
- **G2 wing-gear doors**: the door on `WR-` and `WL-leg-upper` is 0.65 thick (was 1.00) with 45° chamfers, and tapers from **5.00 to 3.60** wide over its lower 5.30.
- **P0** is rebuilt from the d9 parts (section 1).
- Kept from N10: the N10 links on both the wing and the body gears (the M1 links were dropped). G3 and M3 were dropped. Nothing in the assembly steps changes.

**Glue.** The rulings say "glued once" but name no glue type. This guide uses CA, as the N9 kit did:
- **gel CA** on the bogies, because it does not wick;
- **medium CA** for the leg joint, the wheels and the sockets.

**Never** oil, grease or glue a pivot, and never force a part.

## 1. Print P0 first

Print **plate 9 (P0)** before G1A, the wings or the body (46m 56s model printing time, 3.77 g + 6.59 g). It holds one wing-gear (WR) and one body-gear (BR) bogie, each with its leg-lower. Until P0 has been printed and checked, the pivot is proven only on the sliced G-code.

**P0 is rebuilt from d9** (`data/p0id/p0d9.txt`; sliced 3MF sha `6b9c4fad…`).
- The kit-b16 P0 carried the N10 parts. Against d9 it fails G-P0-ID on 2 of 10 parts: its bogie halves lack the G1v2 face (0.2663) and the M2 band (0.6009) (`data/p0id/gate-lines.txt`).
- The rebuilt P0 uses the d9 parts at the N10 P0 layout, sliced once with the kit preset. Its six pivot parts deposit the same layers as the d9 G1A parts (largest per-layer difference 0.0023 mm²). G-FIT, G-CAP, G-R, G-STOP and G-FREE re-read on its G-code pass for WR and BR, and every control fails as required (`data/p0id/pivot-lines.txt`).

1. **Check the prints.**
   - Each leg-lower has a **closed, round eye** with no string across it. The eye wall measures ≥ 0.76 all round on every layer: 14/14 layers (WR) and 17/17 (BR).
   - The axle peg on bogie-A is round and complete up to its 0.30 tip chamfer.
   - There are no blobs on the flat mating faces.
2. **Assemble dry, with no glue.**
   - Lay `WR-bogie-A` mating face up.
   - Put the `WR-leg-lower` eye over the axle peg, with the stop tail pointing to the bogie's **rear** (the end with the nearer axle).
   - Close `WR-bogie-B` on top: the D-pin goes into its socket and the peg tip into the blind hole.
   - Pinch the halves together with two fingers or a small rubber band around the tyres.
   - Do the same with the BR parts.
3. **Check fit and fusing (pass/fail).**
   - The eye slides onto the peg by hand, with no force.
     - Sliced radial gap per side: WR 0.100–0.152, BR 0.100–0.153 (band 0.08–0.20).
     - The first layer on the bed side is the tightest: 0.070 (W) / 0.077 (B).
   - The halves close **flat**, with no visible gap at the mating faces.
   - The paddle has **0.14 play per side** between the halves (band 0.08–0.25).
   - The paddle turns on the peg with no sticking point, and nothing inside the eye is fused or stringy.
4. **Check the free swing (pass/fail).**
   - Hold the leg-lower by its spigot, with the rod vertical.
   - Lift the front wheels and let go, then lift the rear wheels and let go.
   - Each time, the bogie must swing back **by itself, with no tap**, and come to rest on its stop with the front wheels slightly low.
     - The sliced seat is 3.58° (WR) and 3.73° (BR); it is 4.0° in CAD, and the band is 3.0–5.0°.
     - That is about **0.5 mm** lower at the WR front axle (8.50 between axles) and **1.1 mm** at the BR front axle (17.00 front to rear).
   - Design margin: the bogie's weight moment is **3.28–3.34× (W)** and **3.84–3.91× (B)** the pivot friction moment, even at a high friction coefficient of 0.40 (gate ≥ 3.0; read on the rebuilt P0; N10 3.22–3.27 / 3.71–3.78). Sticking therefore means a print defect, not the design.
5. **Check the stand pose.**
   - Tilt the rod top **back**, towards the rear wheels, by about 15°.
   - The rear wheels hang low by about 11°. The rear tyre bottom sits **1.67 mm** lower than the front on WR and **3.29 mm** lower on BR.
6. **Check the table pose.**
   - Stand the rod vertical with the bogie on a flat table.
   - The bogie sits level, all 4 (WR) or 6 (BR) tyres touch, and the tail is clear of its stop: 3.46° (WR) and 3.73° (BR) off it in the stance solve, against ≥ 2.0° ruled.
7. **Repeat steps 4–6 ten times.**
   - **PASS:** every time.
   - **FAIL:** any sticking point, click or scrape; a bogie that does not reach its stop by itself; a bogie that does not sit level on the table; halves that do not close flat.

**If a pivot is stiff:**
- Work it gently: 20 slow swings through the full range, with the halves pinched.
- Look at the eye's bed-side edge, its tightest layer. Shave off any elephant-foot flash or string at the eye edges, and any string on the peg, with the tip of a sharp knife by hand.
- **No drill or reamer size is ruled for the eye.** Do not drill it: the eye wall is only 0.76–0.77 thick.
- Never oil, grease or glue the pivot.
- If it is still stiff, stop before printing G1A and report it. The design's fallback is a larger eye (Ø2.84 instead of Ø2.76), which needs a rebuild of the leg-lowers; there is no hand fix.

A P0 bogie that passes is the same part as the G1A one, with the same deposits. You can glue it as in step 2.2 and use it as the WR or BR bogie; gluing one P0 bogie first is a good glue rehearsal.

## 2. Each main gear (WR, WL, BR, BL)

The steps are the same for all four. Left and right gears are mirror images, and every part carries its gear's name.

### 2.1 Join the leg-upper and the leg-lower (the gland joint)

1. **Key.** The leg-lower's **D-spigot** goes into the D-bore at the bottom of the leg-upper.
   - Wing gear: Ø0.90 with a 0.30 flat. Body gear: Ø1.00 with a 0.35 flat. Both are 3.20 long; the ruling asked for ≥ 3.0.
   - Clearance is 0.10 per side, and the bore is 3.30 deep.
   - It fits **one way only, flat to flat**.
2. **Dry fit.**
   - Push the spigot in until the two gland faces meet flush. It does not bottom (0.10 end gap), so the gland faces set the leg length.
   - Check that the paddle with the eye sits **aft** of the strut (2.10 on the wing gears, 1.48 on the body gears) and that its stop tail points aft.
3. **Glue** (medium CA).
   - Put **one small drop, about 1 mm across, on the round side of the spigot** only. The glue faces are the spigot side and the bore wall.
   - Push home and hold for 20 s with the gland faces together.
   - Wipe any bead at the gland ring at once, because it shows. Keep CA well away from the eye.

### 2.2 Close bogie halves A and B around the leg's eye

1. **Know the halves.** The D-pin keys the halves, so they close only one way.
   - **bogie-A is the outboard half.** It carries the axle peg (Ø2.50, 0.30 tip chamfer) and the **D-pin**: Ø1.20 with a 0.40 flat, 0.70 long, ahead of the eye and 0.55 below the axle line.
   - **bogie-B is the inboard half.** It has the blind hole (Ø2.60, 0.90 deep) and the D-pin socket (0.05 clearance).
2. **Thread the leg.**
   - Lay bogie-A mating face up, and put the leg's paddle eye over the peg. The leg stands up from the beam, with the stop tail towards the bogie's **rear**.
   - The eye sits near the rear: on the wing gear it is 2.15 ahead of the rear axle and 6.35 behind the front one; on the body gear it is 2.10 behind the middle axle.
   - The pivot sits 2.10 aft of the bogie's mid-wheelbase, as ruled. This offset makes the bogie hang rear-low on the stand.
3. **Close dry.**
   - Put bogie-B on: the D-pin goes into its socket and the peg tip into the blind hole (0.30 tip gap). The faces close flat.
   - Check the free swing as in P0 step 4.
4. **Glue** (gel CA).
   - Lift bogie-B straight off.
   - Put **2–3 pin-head dots** on bogie-B's mating face, **only on the beam faces outside the Ø5.40 dam**: for example one ahead of the D-pin socket and one near the rear end.
   - The dam is the ring recessed 0.30 around the eye. It catches any overflow.
   - **Keep glue off:** the inside of the Ø5.40 ring, the peg, the paddle, the eye and the D-pin.
5. **Close and press** the halves together for 10 s. Keep the paddle centred so it touches neither face.
6. **Check the free swing before the glue sets**, within about 20 s.
   - Hold the leg by the strut. Lift each end of the bogie and let go: it must return to its stop by itself.
   - Tilt the leg top back 15°: the rear wheels go low.
   - If it binds, pull bogie-B off at once, wipe both faces, let them dry and start again.
7. **Cure.** Let it cure for 10 min with the leg clamped upright and the bogie hanging free.
8. **Recheck.** When it is cured, repeat P0 steps 4–6 on each gear.

## 3. Nose leg and wheels

1. **The leg.** `N-leg` is one two-colour part: white leg, alloy piston and axle. Its aft doors and forward brace are part of it, so there is nothing to join.
2. **Sides.** `N-wheel-R` goes on the right (starboard) side and `N-wheel-L` on the left, each with the **alloy hub outboard**: the dished face with the hubcap faces out.
3. **Key.** The axle is Ø1.20 with a flat on its underside, 0.45 below its axis. The wheel bore is Ø1.30 with a matching flat 0.50 from its axis.
   - Put the wheel on **flat to flat, with the flat down**.
   - The wheels do not turn.
4. **Dry fit.**
   - Slide each wheel on until the axle end meets the bottom of its blind bore. The bore is closed 0.56 in from the hub face; the nominal end gap is 0.10.
   - The inner gap between the tyres is 2.975.
5. **Glue** (medium CA).
   - Put a pin-head drop on the **axle flat**, slide the wheel home and hold for 10 s.
   - Keep CA off the treads.

## 4. Legs into the sockets

Do this last, when all five legs are assembled and cured.

1. **Lay the aircraft on its back** on a soft cloth. Any glue then runs into the socket, away from the bogies. Do the steps below on one leg at a time.
2. **Clear the sockets.**
   - Remove the wing-socket support first, as the lead final asks (C08).
   - Look into each socket and lift out any loose strand with a knife tip.
   - The nose-socket mouth is 2.25 × 3.00, so a Ø2 drill bit turned by hand also clears it.
   - This is the B14a step, written for an airframe fallback that was not shipped. The shipped nose bay prints without support.
3. **Dry-fit each main leg by hand, with no tools.**
   - Insert the tenon **straight in, along the leg's own axis**, until the shoulder lands on the socket's land.
     - The tenon is the socket profile less 0.10 per side (sockets v4).
     - The shoulder seats first, by 0.041 on the wing gears and 0.033 on the body gears. The tenon tip stays **0.280 (W) / 0.315 (B)** short of the socket roof.
     - Side clearance is 0.100–0.105 per side on the sliced parts.
   - **The key catches mistakes.** One tenon corner has a 1.20 key chamfer at 45° that matches its socket.
     - A **wrong-hand** leg (for example WL in WR's socket) collides by **0.434** (BL 0.435).
     - A leg **turned 180°** collides by **0.312** (gate ≥ 0.30).
     - Neither goes in. If a leg does not drop in by hand, it is the wrong leg or it is turned. Do not force it.
   - **Check by eye.**
     - The bogie's front wheels point forward.
     - The stop tail points aft.
     - bogie-A (the half with the peg) is outboard.
     - The bogie still swings.
4. **Dry-fit the nose leg along its 8.5° path.**
   - The nose socket is raked **8.5°**, top aft. **Tilt the leg to that rake first**, as it will stand: wheels forward, top aft.
   - Put the tenon tip into the mouth, then **slide it in along the leg's own axis**: tip first, upwards and aft in the upright aircraft, which is down and towards the tail with the model on its back.
   - The nose tenon is 2.050 × 2.800. Above Z 19.935 it is sheared along the 8.5° path (tip +0.626 aft of vertical at Z 24.12).
   - The stroke is about 4.36 until the shoulder seats. The shoulder seats first by 0.030, and the tip stays 0.120 short of the roof.
   - **A straight-up push does not seat** (lead final §2.7).
   - Measured on the shipped parts, the whole packed leg passes the whole 8.5° stroke with **0 overlaps**. The minimum gap is **0.0279** (builder) / 0.0277 (challenger), and 0.0327 when seated.
   - Along that path, the key catches a wrong-hand leg by **0.402** and a 180° turn by **0.339**.
5. **Glue** (medium CA), one leg at a time.
   - Take the leg out.
   - Put **one small drop on each of two opposite flat sides of the tenon**.
   - Re-insert it along the dry-fit path: straight for the main legs, the 8.5° path for the nose leg.
   - Press the shoulder onto the land and **hold for 20 s with the leg square by eye**, from the side and from the front.
   - **Keep glue off:**
     - the shoulder's seat face, because it sets the leg height (land Z: wing gear 17.875, body gear 10.32, nose 19.875);
     - the key chamfer;
     - the tenon tip and the socket roof;
     - everything below the gland, that is the alloy leg-lower and the bogie;
     - the skin around the mouth. Wipe any squeeze-out at once.
   - Keep the model on its back for 10 min, with the bogies free, not taped or clamped.
6. **Turn the aircraft over** only when all five legs are cured.

## 5. Use

**On the stand.**
- Lower the aircraft onto the stand peg. Stand **s3c** holds it at **14.88°** nose-up.
- Heights above the stand's printed base top (s3c world gates): the belly at M sits **55.27 mm** up (band 54.5–56.5), and the lowest main tyre (`BL-bogie-A`) **41.46 mm** up.
- The four main bogies fall to their stops by themselves and hang **rear-wheels-low, about −11°** in the world frame.

θ_w = sliced stop seat − 14.88° pitch, gate band −12° to −9° (re-read on d9: unchanged from N10):

| Bogie | θ_w on the stand | Rear-tyre drop | Stop seat (body, sliced) |
| --- | ---: | ---: | ---: |
| WR | −11.30° | 1.666 | 3.58° |
| WL | −11.28° | 1.663 | 3.60° |
| BR | −11.15° | 3.287 | 3.73° |
| BL | −11.24° | 3.314 | 3.64° |

**On the table.**
- Lift the model straight off along the peg axis; do not lever the stand neck. Set it on a flat table.
- The bogies swing **level** by themselves and **all 22 tyres touch**:
  - largest tyre gap 0.0185 in the d9 stance solve (≤ 0.05);
  - pitch +0.04°, roll +0.004°;
  - each bogie stays 3.46–3.73° off its stop (≥ 2.0 ruled).

**Nothing to adjust between the two.** If a bogie does not settle, lift the model and set it down again. Do not push the bogies by hand.

## 6. Gear sizes against the Airbus data at 1:200

**Airbus column:** the Airbus A380 Aircraft Characteristics values used in the N9 README gear table. That table is published at 1:250, so its values are × 250 here for full scale and ÷ 200 for this model.

**Model column:** the r9e geometry (`LEG`, `NOSE`, `SPIG`) and the body-frame STLs in `r9/e/prod/stl/body`. The d9 items change no row of this table: they add detail to the wheel faces and brake discs, and thin and taper the wing-gear doors.

| Item | Airbus, full scale (mm) | Airbus ÷ 200 | Model | Δ | Note |
| --- | ---: | ---: | ---: | ---: | --- |
| Nose axle X from the nose | 4,970 | 24.850 | 24.700 | −0.150 | As ruled |
| Nose axle height (tyre radius) | 635 | 3.175 | 3.175 | 0.000 | ok |
| Nose tyre Ø / width | 1,270 / 455 | 6.350 / 2.275 | 6.350 / 2.275 | 0.000 | Sliced tread radius median 3.156 |
| Nose wheel spacing / inner gap | 1,050 / 595 | 5.250 / 2.975 | 5.250 / 2.975 | 0.000 | ok |
| Main tyre Ø / width (1400 × 530 R23) | 1,400 / 530 | 7.000 / 2.650 | 7.000 / 2.650 | 0.000 | ok |
| Main axle height on the table (tyre radius) | 700 | 3.500 | 3.500 | 0.000 | Pivot on the axle line |
| Wing-gear wheel spacing (across the bogie) | 1,350 | 6.750 | 6.750 | 0.000 | ok |
| Body-gear wheel spacing (across the bogie) | 1,550 | 7.750 | 7.650 | −0.100 | As in N9 (−0.08 at 1:250) |
| Wing-gear bogie wheelbase | 1,700 | 8.500 | 8.500 | 0.000 | ok |
| Body-gear bogie wheelbase, front to rear axle | 3,400 | 17.000 | 17.000 | 0.000 | 8.50 + 8.50 |
| Strut X, wing / body gear | 33,575 / 36,975 | 167.875 / 184.875 | 167.875 / 184.875 | 0.000 | ok |
| Bogie centre X, wing / body gear | 33,575 / 36,851 | 167.875 / 184.255 | 167.875 / 184.255 | 0.000 | ok |
| Wheelbase, nose axle to wing / body bogie centre | 28,605 / 31,881 | 143.025 / 159.405 | 143.175 / 159.555 | +0.150 | From the nose axle |
| Track at the struts, wing / body gear | 12,456 / 5,264 | 62.280 / 26.320 | 62.280 / 26.320 | 0.000 | ok |
| Track at the bogie centres, wing / body gear | 12,456 / 5,264 | 62.280 / 26.320 | 63.280 / 27.520 | +1.000 / +1.200 | F-L offset +0.50 / +0.60 per side, disclosed |

**Leg lengths and heights.** Our data has no Airbus leg-length or belly-height rows at 1:200; the N9 belly rows were measured on the N9 airframe. The model's own heights above the table are:

| Height above the table | Wing gear | Body gear | Nose |
| --- | ---: | ---: | ---: |
| Gland plane (upper/lower joint) | 7.674 | 7.927 | – |
| Socket land, where the shoulder seats | 17.875 | 10.32 | 19.875 |
| Top of the upper, tenon tip | 21.575 | 14.525 | 24.12 |

## 7. Gear disclosures (measured)

1. **Rear-low against the photo.**
   - On the stand the bogies hang at **−11.15° to −11.30°** (θ_w above) at 14.88° pitch.
   - The real F-WWOW first-flight lift-off photo (critic's board-3) shows the bogies about **−4° to −6°** at about +10.5° pitch.
   - The model is therefore **5–7° steeper rear-low**, by the owner's binding B14 choice to match 626d075.
   - On the table the bogies swing level.
2. **Nose tenon X+ clearance history, 0.046 → 0.086.**
   - B14h (airframe f137) carried the land's X+ clearance of **0.046** up the bore. The r9e report flagged that this is below the 0.10 ± 0.03 band.
   - On f138 (B14i tongue trim) + r9e the install gap measured **0.01703 < 0.02** at stroke 0.58 (Z 23.475; air log 03:51).
   - B14j widened the void's X+ wall by +0.040 above Z 20.000 (f139, rebuilt as f139c in one pass). G-FIT-N on f139c reads **X+ 0.0861**, ±Y 0.100 and X− 0.1539, where X− is exempt up to 0.16 as the land datum (air log 03:58 and 04:19). The +0.10 control (K-wide) reads 0.1461 and fails as required.
   - Below Z 20.000 the void is unchanged. The tightest point on the install path, **0.0279**, is at the land top (stroke 0.82, Z 19.995).
3. **The G-JOINT key has a thin margin on the nose leg.**
   - Along the 8.5° path, the centred-CAD key reads **0.300** for a 180° turn: margin 0.0003 over the 0.30 gate, at stroke 4.32.
   - The sliced tenon reads 0.339 (180°) and 0.402 (wrong hand); the CAD wrong hand reads 0.441.
   - A nose leg turned 180° may only just catch, so check the rake direction by eye (wheels forward, top aft) before pushing.
4. **"22 tyres down" does not mean equal loads.** The rigid load split is indeterminate, so it is INFO only (B12 §3).

   | CG X | WR | WL | BR | BL | Nose |
   | --- | ---: | ---: | ---: | ---: | ---: |
   | 161.797 (shipping) | 0 % | 0 % | 41.0 % | 43.8 % | 15.2 % |
   | 166.775 (stress) | 0 % | 0 % | 42.5 % | 45.4 % | 12.1 % |

   - All 22 tyres are within 0.019 of the table; the wing-gear tyres touch but carry about nothing in this solve.
   - Nose share at f = 0 / 0.5 / 1: **5.27 / 10.35 / 14.91 %** at 161.797 (≥ 2.0) and **1.83 / 7.09 / 11.82 %** at 166.775 (> 0, so it never tail-sits).
5. **The physical pivot is unproven until P0 is printed.** Every pivot number here is from the sliced G-code and CAD: fit, swing, stop, hang and stance.
6. **WLG stop tail (C02).**
   - The alloy stop tail shows behind the aft tyre in the owner's table view: **WR 0.7340 / WL 0.7304 mm²** (≤ 0.75, B13 C02 fallback; the lead quotes 0.733).
   - The primary target was 0.05 mm²; it is INFO.
7. **BLG brace, B13e fallback 1 (shipped ≠ ruled).**
   - The body-gear drag brace ends at **X 188.60** at 53.76°, with reach ≥ 188.40 (measured X max 189.131).
   - The primary design (end 189.00, 57.46°, reach ≥ 188.80) failed the BR print gate (G-BLG-BRACE v3): no bead at Z 8.547, and a 0.62 bead step at Z 8.667.
8. **Nose leg full-height fit (INFO, still open).**
   - Re-read per layer on the shipped f139c void (plate G-code 669ed9a8) against the seated r9e tenon, 35 layers Z 19.995–24.075. The read follows the void's 8.5° lean; the vertical f136j-frame reader keeps only 18 layers (to Z 22.035).
   - X+ reads **0.077–0.081** on 34 of 35 layers (G-FIT-N CAD 0.0861). It is 0.041 on the land-top layer Z 19.995, where the void is unchanged.
   - Y− reads 0.094–0.104 and Y+ 0.101–0.104, inside 0.10 ± 0.03 on all 35 layers. X+, Y− and Y+ are all in band on 34 of 35 layers.
   - X− reads **0.162–0.167**, over its 0.16 exemption on every layer by at most 0.007 (CAD 0.1539). So 0 of 35 layers have all four sides in band. A tenon thickened by +0.10 also gives 0 of 35 (control).
   - The sliced tenon (CHECK N-LEAN) reads X− 0.149–0.171 and X+ 0.077–0.095.
   - On the old vertical f136j void with the r9d tenon, 21 of 35 layers fell outside 0.10 ± 0.03 (min / median / max 0.029 / 0.104 / 0.178), against 1 of 26 for BR and BL.
   - Lines: `data/n10-gear-f139c-socket-reread.txt`.
9. **Main-leg sockets re-read on the shipped fore f139c (plate G-code 669ed9a8).**
   - The BR and BL sockets were read from the f139c G-code with the f136j method (`sock_dep.py`, CHAMF_EXCL). They differ from the f136j read by at most 0.011 per wall, which is re-slice bead noise (fore-body-2/3 are unchanged).
   - Against the r9e BR and BL legs every gate passes with the f136j values:
     - G-JOINT 0.103–0.104 per side (0.10 ± 0.03);
     - G-JOINT-KEY wrong hand 0.434 / 0.435 and 180° 0.312 (≥ 0.30);
     - shoulder seats first (rise 0.033), and tip to roof 0.315 (≥ 0.10);
     - G-INSERT-REG 0.059 / 0.060 (≥ 0).
   - Every control fails as required.
   - For completeness the nose lines of the same group fail on f139c:
     - G-JOINT X− 0.163;
     - G-JOINT-KEY wrong hand 0.236 (superseded by the 8.5° path key gate);
     - G-MOUTH (box) −0.404 (retired);
     - G-INSERT-REG −0.575 at Z 19.995 X+, for a straight vertical stroke of the sheared tenon.
   - G-INSERT reads tip −1.440 on the vertical frame, a reader artefact; on the lean frame it reads 0.120 and passes.
   - The nose leg goes in along its 8.5° path. That path is checked by G-JOINT-KEY 8.5 and G-INSTALL (min gap 0.0279, item 2).
10. **Track and pivot bulk.**
    - The bogies sit +0.50 (W) / +0.60 (B) per side outboard of scale, for sweep clearance (B4).
    - The body gear's captive-eye drum is Ø5.50 and sits 0.90 below the beam (B5/B13); it is visible from low angles.
    - The closed forward nose-gear doors are a 9.00 × 4.00 × 3.90 slab (B11).
11. **Pivot offset.**
    - The pivot is 2.10 aft of each bogie's mid-wheelbase (W pin X 169.975, B 186.355). The visible strut stays at the Airbus station (167.875 / 184.875).
12. **Other r9e notes (INFO).**
    - The re-sliced N-leg below the land differs from r9d only in bead starts and seams: XOR max 0.035 mm² at Z 17.445.
    - The main-gear eyes are the ruled Ø2.76; the Ø2.84 fallback was not used.
13. **N11 items kept, dropped and withdrawn (d9).**
    - IN: G1v2 wheels (hubcap R 0.75 main / 0.70 nose; G-VIS gearside 20.352 / table-side 47.158 mm²), M2 brake discs (G-VIS at gear626 WR 5.161, WL 5.304, BR 6.340, BL 6.283 mm²) and G2 doors (G-DOOR-W deposited min 0.6271 / 0.6269; G-VIS gear-wing 22.227 mm²). All three together read 57.787 mm² at gear626.
    - **M1 dropped:** the new links fail G-VIS on all four gears (best 1.187 / 1.187 / 1.124 / 1.124 mm², gate ≥ 2.0), so the wing and body gears keep the N10 links.
    - **G3 dropped** (G-VIS 1.700 < 2.0) and **M3 dropped** (overhang 74.9–76.2°). G4 dropped; G5 and G6 withdrawn.
    - The body gears' aft axle has no brake disc, as on the aircraft.
14. **No regression from N10 (d9 chain).** G-INSTALL on d9: 0 overlapping pairs, smallest gap 0.0279; θ_w unchanged (section 5); stance max gap 0.0185; C02 stop tail 0.7340 / 0.7304 mm²; nose key 180° 0.312. The nose leg is byte-identical to r9e.
15. **P0 rebuilt.** The kit-b16 P0 (N10 parts) fails G-P0-ID against d9 on 2 of 10 parts (bogie halves: G1v2 face 0.2663, M2 band 0.6009). Kit-b18 ships the rebuilt P0 (section 1).

**Shipped values that differ from the first ruling:**
- BLG brace end X 188.60 at 53.76°, reach gate ≥ 188.40 (B13e fallback 1; ruled 189.00 and ≥ 188.80);
- stand pitch 14.88° with the bogies rear-low at −11° (first ruling +10°; owner B14);
- nose tenon sheared 8.5° above Z 19.935 (B14h; vertical in r9d), with the nose void X+ wall +0.040 above Z 20.000 (B14j);
- nose strut Ø1.70 (B13; was Ø2.15);
- WLG stop tail visible 0.7340 / 0.7304 mm² (C02 fallback ≤ 0.75; the primary 0.05 is INFO);
- stop seat sliced 3.58–3.73° against 4.00° in CAD (inside the 3.0–5.0 band);
- glue type and stiff-pivot tools are not ruled; the advice here is this guide's;
- N11: the N10 links are kept because M1 failed G-VIS; G3 and M3 are dropped; the G2 door is 0.65 thick and tapers 5.00 → 3.60; hubcaps are R 0.75 (main) / 0.70 (nose).

## 8. Gear shas

The shipped gear plates are kit-b18 plates 5, 6, 8 and 9 (`data/n11-gear-totals.json` re-hashes every one from its source 3MF):

| Plate | Source | sha256 |
| --- | --- | --- |
| kit-b18 | `n11/air/a3/kit-b18.gcode.3mf` | `a60e8fa5…` |
| d9 prod 3MF (G1W, G1A, C1) | `n11/gear/d9/prod/sliced.3mf` | `060455a7…` |
| P5 G1W (`plate_1.gcode`) | d9 prod | `a6b8766a…` |
| P6 G1A (`plate_2.gcode`) | d9 prod | `db943c6e…` |
| P8 C1 (`plate_3.gcode`) | d9 prod | `44a9b87e…` |
| P9 P0 3MF | `n11/gear/p0id/p0d9/sliced.3mf` | `6b9c4fad…` |
| P9 P0 (`plate_1.gcode`) | p0d9 | `d3ce202f…` |
| P7 stand s3c (`plate_1.gcode`) | `n11/air/b10/s3c/sliced.3mf` | `58756169…` |

The kit copies each plate's G-code unchanged, so the kit's plate shas equal these. The full shas are in `data/n11-gear-totals.json` and `data/p0id/p0d9.txt`.
