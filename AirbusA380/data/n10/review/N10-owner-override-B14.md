# N10 owner override B14 (binding, from the conductor, 21:10)

Owner, 21:01: "your first attempt was correct with a longer stand and rear gear lowered down - the rear wheel of a rear gear was lower - what is wrong now?"

## What is wrong now (measured)
- **Tilt:** the N10 ruling §2 stops (body WLG +18.5°, BLG +12.0°) on the +10° stand hang both main bogies **front-low** in the world, at WLG +8.5° and BLG +2.0°. The front wheel is the lowest. The owner's first version (626d075) had each bogie's **rear** wheel lowest.
  - Images: `R/n10/owner-cmp/626d075-liftoff-gear-zoom.png` and `R/n10/gear/owner/stand-main-gear-side.png`.
- **Stand height:** stand b9 is a short wedge. The lowest main tyre is only 8.2 above the base.
  - The first version is a tall swan-neck on an oval base at 15°. At 1:200 it scales to:
    - the belly at the neck about **48 mm** above the base top;
    - the lowest airframe point about **33 mm** above the base top.
  - Images: `owner-cmp/626d075-stand-side-ams.png` and `R/n10/val/critic/stand-side-ortho.png`.
- **References:**
  - **Photo:** the real first-flight lift-off (`S/refs/a380_1st_flight_f_liftoff.jpg`, crop `owner-cmp/ref-f-liftoff-gear.png`) shows the bogies about level in the world, not front-low.
  - **PPRuNe 340271:** Airbus wing bogies are trimmed "tail down" for take-off. On retraction, the pitch trimmer sets the bogie "nose up".
  - The critic's front-low reading is therefore overruled.

## Binding owner requirements (do not trade away)
1. **Stand pitch:** **+15.0° ±0.5°**, as in the owner's first version.
   - The airframe socket is unchanged; it keeps its 10° body axis.
   - The stand peg follows the socket axis, which sits 5° off world vertical. No airframe change and no re-slice of the fore or aft body.
   - S-AXIS band: 15.0 ±0.5. Its control seats at 10° and must FAIL.
2. **Bogie attitude on the stand:** on every main bogie (WL, WR, BL, BR), the **rear axle hangs lowest**, visibly rear-low in the world.
   - Target: world **−9° to −12°** (rear-low).
   - Keep the existing mechanism: pin aft of mid-wheelbase, gravity front-down bias and a single stop. Move only the stop, to body **+4.0° ±1.0°** on both WLG and BLG, which is world −11° at 15°.
   - Gravity still holds each bogie on its stop, because its CG stays forward of the pin at α = −11°. Re-prove it with the R-gate at α = world hang and at α = 0.
   - The bogies stay free to swing by hand: free travel ≥ 3° front-up past level, as before.
3. **Taller swan-neck stand** in white, one piece, on a thin rounded or oval base. The plane must sit high, as in 626d075:
   - belly at the socket mouth **≥ 45** above the base top;
   - every main tyre **≥ 25** above the base top over its reachable sweep;
   - neck clearance **≥ 0.50** static and **≥ 0.15** over the sweep to every gear part;
   - tipping **≥ 12°** at both CGs;
   - mass **≤ 80 g**;
   - peg fit 0.15–0.25/side deposited.
4. **Table mode unchanged:** the same model comes off the stand onto the table, the bogies swing flat, all 22 tyres touch, and the plane sits level with the nose loaded.
   - T-STANCE stays: every bogie ≥ 2.0° off its stop, which is ≥ 2.66° worst case at +4 −1.
   - G-GND and the nose share at the shipping CG are unchanged.
5. **Unchanged:** the 1:200 scale, the two-part body at X 263.584, the airframe, the NLG, B13–B13e, the caps (68 h / 920 g / 4 colours / 800 changes) and every other gate.

## Lead: rule the details (one amendment, fast)
- **Gear:**
  - new stop contact geometry: the paddle tail and slot floor at body +4.0;
  - re-run G-STOP, G-R and G-FREE (at the new α), G-BTA (sweep 0 to +4), G-CONCEAL (stop hidden at the new angle), T-STANCE, G-GND and the stance controls;
  - controls: a stop left at the old +18.5 must FAIL the rear-low gate, and a front-low hang must FAIL.
- **New gate G-REARLOW:**
  - on the +15° stand, every main bogie's rear tyre bottom sits below its front tyre bottom by ≥ the wheelbase × sin 9°;
  - its control (the old stop) must FAIL.
- **Stand b10:** swan-neck geometry, the S-STAND sweep (both CGs, the full bogie sweep), S-AXIS 15°, S-YAW, PEG-FIT, mass, tipping and print orientation or supports.
- **Renders:** full side view on the stand at the 626d075 camera (`R/n10/owner-draft/render_draft.py`), main-gear side close-up, 3/4 low, and table side, all in AMS colours.
- **Work split:** the gear builder (5fe6dcd3) takes the stop change after r8/h. The stand b10 goes to a separate builder, so the airframe builder stays on b15.
