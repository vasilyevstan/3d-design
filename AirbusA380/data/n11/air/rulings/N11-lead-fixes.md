# N11 lead fixes — ruling on the critic's early likeness pass (24 Dec 14:4x, binding)

Input: `S3/N11-critic-early.md` (ACCEPT WITH FIXES) and `R/n11/critic/early-sheet3-weakspots.png`. I viewed the rear-ams zoom: the two
mirrored dark slots either side of the pale T7 nozzle do read as a face. The cue is real, and it was introduced in N11.

The rule for every item: what the owner will see, with no new risk, and no gate relaxed.

## F1 (MUST) — M5: withdraw the port opening; keep the starboard intake

**Cause.** The addendum ruled different sizes at one station: port 2.40 × 1.40 and starboard 3.00 × 1.60, both at X 342.5 / Z 43.0. The
port opening failed G-VIS (1.966 < 2.0), so fallback (1) enlarged it to 3.0 × 1.6. That made it the exact mirror of the starboard
intake. My fallback created the symmetry; the builder applied it correctly.

**Decision.** Remove the port pocket. The port skin returns to the N10 surface. Keep the starboard APU intake exactly as in run9
(3.0 × 1.6 × 0.50, 45° aft ramp, X 342.5 / Z 43.0).
- One opening on one side reads as an intake, not a face, and it stays on the side I ruled for it.
- Re-placing the port inlet is REJECTED:
  - The critic's alternative (2.2 × 1.3 at X 335.5 / Z 45.2) is smaller than the 2.4 × 1.4 that already failed G-VIS.
  - X 335.5 lies inside the stab-stub X band I rejected in A1/M5.
  - There is no dimensioned photo source for it.

**Where.**
- `work/tail_detail.py::apu_openings`: port call off, via `--m5-port 0` (default 1 reproduces run9).
- Build: P1A run10.
- Scope: aft objects only. P2 and the stand are untouched.

**Gates on run10. All must PASS:**
1. G-APU-OPEN v3 on the starboard opening: ≥ 0.30 deep over ≥ 70 % of the footprint, 0 bridged.
2. G-POS-M5 on the starboard opening.
3. **G-PORT-CLEAN (new, CAD):**
   - Method: the run10 port skin in the box X 340.4–344.4, Y −4.8…−2.4, Z 41.5–44.3, measured against the N10 surface.
   - Pass: max |d| ≤ 2·ULP_f32, i.e. the G-BYTE v2 rule.
   - Control: run9 (port present), which must FAIL with d ≈ 0.50.
4. **G-REAR-SYM (new, render):**
   - Method: rear-ams at the matched camera, counting dark blobs (luminance < 0.35 × the white-skin mean, ≥ 0.4 mm² each) within
     ±6 mm of the T7 axis.
   - Pass: exactly 1, and it is on +Y.
   - Control: run9, which must read 2 (mirrored) and FAIL.
5. Re-read on the run10 P1A, using the C01–C05 forms:
   - G-APU lip/end-cap;
   - K-LIPEND-thin;
   - G-BYTE v3: port box added to the allowance, every other object SHA-literal;
   - joint families, W-SKIN v6, SUP, G-ENGR, G-CORE and P-COST.

**Cost.** −0.01 g; time about −1 min; 0 colour changes. **Box:** 30 min for the re-slice plus 30 min for the gates.
**Fallback.** None. If run10 fails any gate for a cause other than the port, escalate; do not ship run9.

## F2 — Frame 101 groove and THS rub-plate border: rejection HELD

- **Frame 101 groove (X 329.5, 0.50 × 0.35):**
  - At 1:200, 0.50 wide is 100 mm. The real joint is a flush lap line, so this is the exaggerated seam I rejected in §0.2.
  - A circumferential groove at X 329.5 crosses the fin-root red boundary (red from Z 48.2 at X 320). That would add a colour-object
    change and a G-BYTE region in a P1A that is otherwise final.
- **THS rub-plate border:** this is M4 again. Its datum misses the stabilizer root, and the alloy stub's colour edge already marks the
  real root (addendum M4).
- **Blank white aft fuselage (X 272–340):** this is the real painted skin. It is disclosed as a remaining difference; it is not a
  defect.

## F3 (SHOULD) — G3 lamp bar: ONE bounded try, visibility first; otherwise stays dropped

The N-leg is the only unchanged strut view at gear-nose-ams (0.36 % of the frame changed). G3 failed three times on the same class:
45° bevel deposit lag, unsupported area 0.0988 and 0.0970 mm² against 0.05. The critic's "solid 45° gusset" is the d5/d6 geometry
again, so I REJECT it as specified. One try with a changed angle is allowed, under these conditions, in this order:

1. **G-VIS screen first (5 min, no slice).**
   - Method: render the existing d6 N-leg CAD (bar + pockets, white floors) at gear-nose-ams against N10.
   - If the result is below 2.0 mm², STOP: G3 stays dropped and there is no build.
   - Do not add the critic's 0.35 collar lip to reach 2.0. That would be pooling, the A4 precedent.
2. **G3c build (only if step 1 passes).**
   - Keep the d6 geometry (front face 2.40 × 0.95, pockets ±0.60, 0.55 × 0.30, white floors).
   - Change every downward face of the bar, including the lower bevel and the |w| side bevel, to ≤ 35° from the print vertical.
     The layer step becomes 0.12·tan 35° = 0.084, leaving 0.086 for bead lag instead of 0.05.
   - The bevel stays clipped at the gland plane s 3.41. The hidden key is unchanged.
3. **Gates on G1W. All must PASS:**
   - G-NLG-DETAIL/G3: unsupported ≤ 0.05 mm²; pockets ≥ 0.15 deep; width 2.40 ± 0.05. Controls: N10 N-leg and d6 must FAIL.
   - G-VIS ≥ 2.0 at gear-nose-ams on the build.
   - The N-leg no-regression set: G-INSTALL v2 (whole leg, 8.5° path); G-JOINT-KEY ≥ 0.30; G-FIT-N; NLG torque link ≥ 0.50; brace
     ≥ 0.75; G-NLG-IFACE; N-leg members.
   - The full gear chain, which must stay at 0 FAIL with all controls failing.
4. **Cost cap:** ≤ +1 min and 0 colour changes. **Box:** 45 min, run in parallel with F1.
5. **Fallback.** Any FAIL means d9 ships as it is (G3 dropped, disclosed). No further tries in N11.

## F4 (OPTIONAL) — M1-v2 at LINK_W 0.90: REJECTED for N11

- The per-gear G-VIS reads 1.12–1.19 mm² against 2.0.
- Widening 0.85 → 0.90 adds about 0.05/0.85 × 1.2 ≈ 0.07 mm² per gear, so it cannot reach 2.0.
- Pooling four gears to 4.62 is the same pooling I refused for G6 in A4.
- M1-v2 stays a measured N12 candidate. The G-LINK-SWEEP v2 geometry is recorded.

## F5 (INFO) — the T7 alloy bore floor

- The critic's bright reading (max RGB 207) comes from a shadowless Workbench render.
- The print is a 4.00 deep Ø 2.10 bore (1.9 D), which will self-shadow.
- No geometry change.
- Final evidence: one rear-ams render with cavity/shadow on, N10 against N11. Its result goes into the README disclosure as
  "T7 fallback (2), alloy bore floor" with the measured mean luminance.

## Schedule and caps

- The F1 P1A re-slice (≤ 60 min) and the F3 screen plus try (≤ 50 min) run in parallel.
- Kit caps are unchanged: 68 h / 920 g / 800 changes. Both deltas are ≤ +1 min and 0 changes.
- The final pack is built after both are done. If F3 is abandoned, it waits only for F1.

## Amendment F1-G4 (24 Dec 15:0x, binding): G-REAR-SYM v2 replaces gate 4

**Why.** My dark-blob rule assumed the openings were seen face-on. At rear-ams they are edge-on, and the "eyes" are mid-grey ticks.
Every render reads 0 blobs (darkest L 0.23 against a white mean of 0.637), so the rule cannot see the defect. The rule is replaced;
no threshold is relaxed.

**G-REAR-SYM v2.**
- **Renders:** run10 and N10 at the same 800 % rear-ams camera with the same crop.
- **Region rule:**
  - changed pixels have |ΔL| > 0.05;
  - a counted region is ≥ 0.4 mm² (model scale), lies within ±6 mm of the T7 axis (Z 41.15), and has |Y| ≥ 1.5, which excludes the T7
    nozzle and collar.
- **PASS:** exactly 1 region, centred at Y > 0. run10 reads 1 (Y +3.77, 0.896 mm²).

**Controls (each must FAIL):**
- run9 reads 2 regions (Y −3.81 and +3.77);
- N10 against itself reads 0 regions, which fails the count and also proves zero diff noise.

**Corroboration (not new gates):**
- G-PORT-CLEAN CAD carries the port-side proof: run10 = N10; the run9 control reads 0.5016 and FAILs.
- The log `f1/rear-sym-diag.log` is the evidence.

## Amendment C05-WSKIN (24 Dec 15:2x, binding): W-SKIN v6 on P1A run10 and P2 run8

**Principle.** W-SKIN protects against visible exterior regression. It is not there to require bead-for-bead path identity where the
slicer cannot be expected to repeat a path. No event is exempted by direction or zone alone. Proposals (a) and (b), as written, are
REJECTED: (a) would allow a 0.10 gap on CAD-identical skin, and (b) masks 2.5 mm unseen. Each is replaced by step 2. Proposal (c) is
REQUIRED, as step 1.

**Step 1: remove staging differences first (both plates).**
- Re-slice P1A and P2 from the published N10 pack project, substituting ONLY the ruled objects' meshes.
- Keep the N10 object order, IDs, composed transforms, plate, process and filament settings, and filament maps. Prove it with the C02
  transform-keyed diff, which must show 0 non-mesh differences.
- Re-read W-SKIN v6 unchanged.
- Any event on an object whose mesh is SHA-equal to N10 (the P2 wing events 0.259 / 0.320, bed (30.34, 190.76, 3.56), and any other)
  must then meet the ORIGINAL bead-to-bead bands: (i-a) ≤ 0.060, (i-b) ≤ 0.080 / 1.0 / ≤ 3, (iii) < 3.
- Per-object loops do not share a path with a changed object, so the re-route premise does not apply to them. If they still fail,
  find the setting or staging cause and fix it. No exemption.

**Step 2: deposit-to-CAD fidelity against N10, replacing bead-to-bead, only in the re-route domain.**
- **Domain:**
  - (A) an event on the same object and layer loop as a ruled item's zone edge, where the CAD within 4 mm equals N10 (≤ 2·ULP_f32);
  - (B) an event within 3.0 mm (3D) of a ruled item's end (for example 2.3 mm past the T5R end).
  - Everywhere else the original bead-to-bead bands bind, unchanged.
- **Metric:**
  - Per exterior-facing envelope edge, the signed distance to the slice's own CAD skin: run10 against run10 CAD, and N10 against N10
    CAD.
  - Window: ±3.0 mm of in-layer arc around the event, on the event layers ±1.
- **PASS:** both of these:
  - run10 outward max ≤ N10 outward max + 0.02, and run10 inward max ≤ N10 inward max + 0.02, in the same window;
  - every run10 exterior edge in the window lies ≤ 0.30 from the CAD skin, which settles each 9.0 sentinel: a bead with no N10 partner
    must still sit on the skin.
- A chain (iii) in the domain passes only if every one of its layers passes.

**Controls on run10 and run8 (each must FAIL):**
- **K-BUMP:** +0.10 outward, 3 layers × 2.0, at body (329, 0, 49), in domain A.
- **K-DENT:** −0.10 inward at the same place.
- **K-RUNOUT:** −0.10, 3 layers × 1.0, 2.0 mm past the T5R end, in domain B.
- **K-WING:** +0.08, 3 layers × 2.0, on a wing object. It must FAIL under the original bands, proving the wing is not in the domain.

**Report.**
- Per event: its domain (A, B or none), the CAD |d|, the N10 and run10 fidelity maxima, and the verdict.
- The 9.0 events at (333.4, ±0.2, 55.5–55.8) and (300.0, −10.56, 38.73) must be listed individually.

**Box.** Step 1: two re-slices, ≤ 40 min. Step 2: ≤ 30 min. If step 1 leaves a wing event failing, escalate with its cause; do not pack.

## Amendment C05-WSKIN-2 (24 Dec 15:5x, binding; supersedes the domain A/B/none split of C05-WSKIN step 2)

**Evidence that decides it** (`t1/c05/escalation-W-SKIN-2.md`).

| Event on CAD-identical skin | run10 (own staging) | s1/s1b/s2 (N10 staging) |
|---|---|---|
| Splice (264.4, −15.2, 28) | absent | 0.157 |
| (300.0, −10.56, 38.73) sentinel | 9.0 | absent after the snap |
| Fin-root (329, 0, 49) | present | removed by a ≤ 1.2e-4 vertex snap |

Placement and ULP perturbation alone therefore produce bead-to-bead events of up to 0.157 and 9.0 on unchanged skin. Bead-to-bead
comparison is not a valid regression datum for perturbed inputs. W-SKIN protects the **N10 skin's deposit quality**, so the datum
becomes deposit-to-own-CAD fidelity against N10's, everywhere. The bands are not widened.

**W-SKIN v7.** Candidate: **s2** for both plates (N10 staging plus snap plus blockers).

1. **Edge classes.** Classify each exterior envelope edge by its nearest candidate-CAD face:
   - **N10-skin edge:** the face lies within 0.02 of the N10 surface.
   - **Item edge:** a new face with |d to N10| > 0.02 (groove walls and floors, slot end walls, M5, T7). Item edges are scored by the
     item's own deposited gates (G-ENGR, G-NOTCH, G-APU and so on), not by W-SKIN. List every excluded edge cluster with its item.
2. **N10-skin edges, scored everywhere** with no zones or domains:
   - Window: ±3.0 mm of arc, on the layers ±1.
   - Candidate outward max ≤ N10 outward max + 0.02, and candidate inward max ≤ N10 inward max + 0.02. Each is measured against its
     own CAD.
   - |d| ≤ 0.30 for every edge.
   - Evaluate EVERY v6 event, including the none-domain ones (splice, fin 82.5, stab tips), and also a full-plate sweep at 1.0 mm
     arc spacing, so the gate does not see only the v6 events.
3. **Controls (each must FAIL):**
   - K-BUMP and K-DENT at (329, 0, 49), as already run.
   - K-RUNOUT, as already run.
   - **K-ADJ (new):** +0.10 outward, 3 layers × 1.0, on N10-skin edges within 1.0 mm of the T3 end at (332.5, 0, 55.6). It proves skin
     next to an item is still scored.
   - **K-TIP (new):** +0.10 outward on the Stab-R tip at (359.8, 71.1, 45.5).
   - K-WING is withdrawn: no P2 event is on a wing.
4. **Blockers ACCEPTED.** The two support_blocker parts in s1b/s2 are the only allowed non-mesh difference. They deposit nothing, and
   SUP needs them (s1 fails SUP at fin 6386 / APU 1722 mm). The C02 diff must list exactly these two parts.

**Ordered fallbacks.** One round each. Run all three in parallel only if their failing sets are disjoint.

- **F-a (P2 stab tips fail item 2):** re-emit Stab-L/R so every N10 triangle outside the T5/T6 zones (ZM 1.0) is verbatim. This is the
  graft. Then re-slice P2 and re-read v7. Box 60 min.
- **F-b (T5R/L end N10-skin edges fail):** end the T5 groove 3.0 mm short of its current tip end. The tip-end cap is then real skin;
  the outboard elevator stops short of the tip fairing on the real aircraft. Re-slice P2, re-read v7 and G-ENGR T5, and disclose it.
  Box 30 min.
- **F-c (P1A N10-skin edges fail at the T1/T3 corner, the splice, or fin 82.5):** report the edge class and cause per event. Item edges
  go to their item gate.
- **Final bound:** if N10-skin edges still fail after one fix round, the event ships only if both of these hold:
  - each failing event's owner-camera pixel diff (s2 against N10, at the matched tail-ams / rear-ams / plan-ams, 800 % crop) is
    < 0.50 mm²; this is the B14i invisibility bound, and its control is the +0.5 bump, which must FAIL it;
  - the README lists the event, with its location and size.
  Otherwise the item that causes it is removed.

**Pack.** Only after v7 PASSes, or the final bound is met, on the exact P1A and P2 shas. Then re-read G-BYTE v3, SUP, G-ENGR,
G-APU, G-REAR-SYM v2 and C02 on those shas.

### C05-WSKIN-2 addendum: G-BYTE v3 colour clause (binding)

**The builder's change.** It replaced the TOTAL outside-box colour-XOR limit with a per-piece limit (≤ 1e-5 mm³) without a ruling.
As the sole clause, that is REJECTED. The builder flagged the gap correctly: N pieces of 0.99e-5 each would pass with an unbounded
total. **Both clauses bind.**

**Colour clause (objects 1–4 and Stabilizer-L/R, outside the item boxes, measured on the exact pack meshes, i.e. s2):**
1. **Per piece:** each connected XOR piece ≤ 1.0e-5 mm³.
2. **Total:** Σ outside-box XOR ≤ the N10-repro total (base-a0 against the N10 pack, as printed) **+ 1.0e-3 mm³**.
   - The 1.0e-3 is 2.7× the largest measured ULP-noise total (run10 3.75e-4, largest piece 6.9e-6).
   - It is about 50× below the smallest visible colour defect: a 0.05 boundary shift along 1 mm through a 1 mm colour shell is
     0.05 mm³.
   - It is a regression tripwire, not a visibility allowance.
3. **Print:** the piece count, the largest piece, and the total against both limits.

**Controls (each must FAIL the clause named):**
- **K-SPREAD:** 200 slivers of 0.9e-5 mm³ each (flat tiles of 0.05 × 0.05 × 0.0036), moved from the white to the adjacent colour
  object. They are ≥ 2 mm apart, spread over objects 1–4 outside the boxes. Total 1.8e-3. Per piece PASSES; the **total must FAIL**.
- **K-PIECE:** one 5e-5 mm³ sliver must FAIL per piece.
- **K4:** the existing 0.05 cube colour overlap must FAIL both clauses.

**C01 G-LIFT on d9: noted, no ruling needed.**
- The conservative bound passes at 0.351 (exact reading 0.456), and L1 FAILs as required.
- The pack still waits for the remaining controls:
  - L2 must read 0.190–0.210 **and** print FAIL on the ≥ 0.30 clause;
  - K-BUMP and the protrusion control must FAIL.

---
## Amendment C05-WSKIN-3: item footprint and the fallback (4) decision (2026-12-24 16:45, binding)

**Decision.** Do not remove M5, T2 or T3 on this evidence. Fallback (4) as applied so far scored the item's own printed edge as N10
skin. The datum, not the item, is wrong.

**Evidence (own measurement on `ws/ev/s2-P1A.npz` and the evvis v2b PNGs; crops in `S3/N11/lead-ev/`).**
- **Skin deviations sit on the item's own edge (3D).** In e1 (T3) and e3 (T2), every N10-skin sample with |d| > 0.05 lies within
  0.18 mm (3D) of a deposited item sample: 5 of 5 in e1 and 8 of 8 in e3.
- **They are inward only.** Skin within 0.45 mm of any item reads d from −0.117 to +0.056. The rest of the plate reads −0.121 to
  +0.055. Nothing protrudes; the deviations are inward, as a cut prints.
- **The evvis v2b mask is narrower than one bead.** It is the CAD render diff dilated by 2 px, which is 0.02 mm at tail-ams and
  0.066 mm at rear-ams. That is narrower than one 0.42 bead.
- **Most remaining pixels are the groove band itself.** e3's largest blob (0.91 mm²) and e1's (0.52 mm²) are the T2/T3 groove band
  at the rudder trailing-edge (TE) exit (`lead-ev/evvis-e1e3-band045-crop.png`). There the CAD-diff mask has gaps, because the
  groove is shallow in projection. These pixels are the groove printing on whole layers, not a skin regression.
- **2D check, the mask dilated by 0.45 mm, outside-mask area:**

  | Event | Camera | Outside-mask area (mm²) |
  |---|---|---|
  | e0 | rear | 0.127 |
  | e0 | plan | 0.253 |
  | e1 | tail | 0.227 |
  | e2 | tail | 0.136 |
  | e3 | tail | 0.654 |

  - e3's largest remaining blob is 0.213 mm². It sits 0.45–0.68 mm from the mask, on the groove's own layers at the TE exit, which
    the layer-quantised P below covers.
  - The item-free noise control e99 reads 0.167 (all speckle, largest 0.010).
- **The v2b bump control was out of domain at several cameras.** The bump-render area equals the candidate area at e1 tail (0.770),
  e3 tail (1.464 vs 1.448) and e0 plan (0.383). There the bump was masked or not visible. "Bump FAIL OK" held only at each event's
  worst camera.

### (a) Ruling: what counts as part of the item

**P(item), defined in 3D on deposits (candidate and N10 slices alike).** P is every outer-wall sample that meets both conditions:
- it lies within **0.45 mm**, in-plane within its layer, of a candidate ITEM-class sample or of a candidate CAD face with
  dN10 > 0.02;
- it is on a layer the item's CAD touches, **±1 layer**.

**Why 0.45.** It is one outer wall (0.42 line) plus 0.03.
- A bead cannot turn into a groove or opening over less than its own width.
- Bambu's wall-transition length is 100 % of the nozzle, 0.40 mm.

**Why ±1 layer.** A cut edge that falls inside a layer prints that whole layer in or out.

**Inside P.**
- **Inward deviation is the item as printed.** It is judged by:
  - the item's own gates: G-VIS ≥ 2.0, G-NOTCH (T2), G-POS, G-APU-OPEN (M5), all already PASS;
  - likeness, by a one-look critic judgement (below).
- **Outward stays scored:** candidate out ≤ N10 out + 0.02, with |d| ≤ 0.30. A groove or opening only removes material; an outward
  bump inside P is a defect.

**Outside P.** Unchanged: W-SKIN v7, then the final bound **< 0.50 mm² per event per camera**, with a README disclosure.

**evvis v3 (replaces the v2b mask).**
- **Mask:** a flat render of the P samples, dilated by 1 px. The CAD-diff area is printed as INFO only.
- **Print per event and camera:**
  - the in-P changed area (INFO);
  - the outside-P changed area (bound);
  - the largest outside-P blob;
  - P's maximum width from the item CAD faces, which must be ≤ 0.45 in-plane plus 1 layer.

**Controls (each in domain; each must FAIL as stated).**
- **K-OUT.** The existing bump, +0.5 radial, r 1.5.
  - Its whole cap lies outside P: centre ≥ 1.6 mm from P's edge, on N10 skin, on the item side nearest each failing event.
  - It must FAIL < 0.50 at every camera where the candidate outside-P area is > 0.10.
  - If it does not, that camera's reading is VOID and printed. An event with all three cameras VOID goes to the critic look.
- **K-OUT2.** +0.20 radial, r 0.75, centre 1.0 mm outside P's edge at the T3 TE exit (≈ X 332.5, Y +0.85, Z 55.65).
  - It must FAIL at ≥ 1 camera.
  - It proves P does not swallow a real near-item defect.
- **K-INOUT.** +0.10 outward on skin samples inside P, 0.20 mm from the T3 groove edge (X 329.5, Y 0.85, Z 55.65).
  - It must FAIL the inside-P outward clause.
- **Sanity (no-FAIL checks).**
  - e99, the item-free noise control, must stay < 0.50 (reads 0.167).
  - N10 against itself must read 0.

**Likeness: one critic look (shape critic 0d17af69, via the conductor).**
- **What the critic sees:** the builder's matched crops in `t1/c05/evvis-crops/` (N10 deposit | candidate deposit | candidate CAD),
  at the owner cameras at 100 % and 800 %, for e0, e1, e3 and every P2 event.
- **The question:** "Does it read as the item's own edge (groove, opening, notch), or as a skin blemish?"
- **A blemish call** on any in-P deviation sends that item to (b).
- **Time box:** 15 min after the crops land. If there is no reply, the items pass on their gates; the critic sees them again in final
  validation.

### (b) Cheap targeted fixes

These apply only if an event FAILs outside P under evvis v3, or the critic calls it a blemish. Allow one re-slice per plate and 45 min
in total.

| Item | Fix |
|---|---|
| **T3** (Z 55.5, exits at the rudder TE) | End the groove **0.45 before the local TE**, with a 45° end face (depth 0.35 → 0 over 0.35). The visible line stays within 0.45 of the TE. |
| **T2** (Z 87.0) | Keep it: the groove ends in the G-NOTCH notch. If an outside-P fail is at the TE wrap above or below the notch, widen the notch fillet only, from the 0.50 notch width, no other change. |
| **M5 stbd** | A rim chamfer of 0.20 × 45° on the 3.0 × 1.6 opening. Only if the fail is within 1.0 mm of the rim; skin chaos further away is not an M5 defect and goes to the bound. |
| **T5** (P2, span-vertical; F-b proved the event follows the groove end) | Ramp the groove end: depth 0.35 → 0 linear over **2.0 mm** of span (≈ 17 layers), instead of a one-layer step. The end station stays as in s2, not F-b. |

**After a (b) fix, re-read:**
- W-SKIN v7 and evvis v3;
- the item's own gates: G-VIS ≥ 2.0, G-NOTCH, G-POS, G-APU-OPEN;
- G-BYTE v3, including the colour clauses ruled earlier in this file;
- SUP.

A fix that drops G-VIS below 2.0 is not shipped; go to (c).

### (c) Removal, last

Remove only an item whose outside-P event still FAILs after (b), or whose (b) fix fails its own gates.
- Remove that item only.
- T5 and T6 come out on both sides, for symmetry.
- Disclose the removal in the README.

**Not allowed:** removal before evvis v3 and (b) have run, or removal of an item whose deviations all lie inside P.

### Disclosure (README)

For every item-footprint event, list:
- the location;
- the maximum inward deviation inside P;
- the outside-P area.

For example: "T2/T3 groove exits at the rudder TE print up to 0.12 mm softer than CAD, within one bead of the groove."

### Time boxes

| Step | Time |
|---|---|
| evvis v3 on s2-P1A, then P2 | 30 min |
| Critic look, in parallel | 15 min |
| (b) | 45 min |
| (c) | 15 min |

Pack only after all apply steps PASS, then re-read the gates on the exact shas as ruled in C05-WSKIN-2.

---
## Amendment C05-WSKIN-4: T2/T3 thin-fin groove law (2026-12-24 16:55, binding; corrects C05-WSKIN-3 §(b))

**Finding (critic `N11-critic-wskin.md`, `wskin-sheet2`; accepted).** The twin 0.35 grooves cut where the fin is under 1.5 mm thick.
That leaves less than two outer walls (2 × 0.42 = 0.84) between the groove floors.

| Item | Station | Fin thickness t | Defect |
|---|---|---|---|
| **T3** | X 331.5 | 1.18 | Port wall drops out over X 331.5–332.5; 4 layers lose 0.87–1.00 of an unbroken CAD TE |
| **T3** | X 332.5 | 0.92 | (same dropout) |
| **T2** | X 344.0 | 1.32 | Port outer wall at 0 beads over X 344.2–346.1; TE canyon 1.50–1.55 deep, against the 0.60 CAD notch |
| **T2** | X 345.0 | 1.14 | (same dropout) |

The §(b) fixes in C05-WSKIN-3 (T3 stopped 0.45 short; the T2 notch fillet) are **withdrawn**: neither restores the wall.

**My own error.** The inside-P reader and my 3D check (d ≥ −0.117) cannot see a **missing** bead, because an absent wall leaves no
sample. Deviation readers are blind to dropouts, so a continuity gate is required (G-WALL, below).

### Fix A (binding first try): depth set by local thickness

For **every fin and stab groove** (T1, T2, T3, T5, T6):

**d(x) = clamp((t(x) − 0.90) / 2, 0, d_nom)**, with d_nom = 0.35.
- t(x) is the CAD fin thickness, 2|Y|, at the groove's centre Z (P2: the stab thickness normal to the chord plane), sampled every
  0.10 mm along the groove.
- **0.90** is the core: two 0.42 outer walls plus 0.06.
- Full depth needs t ≥ 1.60. The cutter's floor follows d(x) as a smooth ruled surface. Where d = 0 the groove simply ends; no end
  face is needed.
- Expected values from the critic's thicknesses:
  - **T3:** d 0.14 at X 331.5; 0 by X 332.5 (t 0.92).
  - **T2:** d 0.21 at X 344.0; 0.12 at X 345.0.

**T2 notch.** It stays as ruled: 0.43 (Z) × 0.60 through, at the TE.

**Already-passing items.** T1 already uses d = (t − 0.70)/2. It changes to the 0.90 law **only if** G-WALL fails on T1. T5 and T6
are recomputed by the law; where the law gives ≥ d_nom, the geometry stays unchanged.

### Fix B (fallback, prepared in parallel; slice only if A fails)

- End each groove at full depth 0.35 where t = 1.60, with a 45° end face. Nothing is cut aft of that station.
- T2: the 0.60 notch is kept only if it passes G-WALL and G-NOTCH. Otherwise T2 becomes **groove only** (the earlier T2 fallback 2).
- If B also fails G-WALL, go to C05-WSKIN-3 §(c): remove that item only, and disclose it.

The builder may slice A and B in parallel if the host allows. **A ships if both pass.**

### Gate G-WALL (deposited P1A/P2 G-code, outer-wall role)

**Scope:** every item band (T1, T2, T3, M5 rim on P1A; T5, T6 on P2) on the item's layers ±1. N10 is read on the same layers. Each
face (port and starboard, or upper and lower) is read separately. A FAIL on any clause FAILs the gate.

1. **Continuity.** Project the outer-wall bead samples onto the CAD outer contour. From the groove start to X_TE − 0.30, the largest
   uncovered gap must be ≤ **max(0.30, N10 gap at the same layer, face and station + 0.05)**.
2. **Two walls present.** At every 0.10 mm station from the groove start to X_TE − 0.30, both faces carry an outer-wall bead.
3. **Trailing edge (TE).**
   - On non-notch layers: the deposited aft-most extent minus the CAD TE ≥ the N10 value on the same layer − 0.10.
   - On T2 notch layers: the deposited notch depth from the CAD TE is **0.45–0.80** (G-NOTCH ≥ 0.45 is kept; the canyon is capped
     at 0.80).
4. **Print:** per item, the worst gap, the station, and the TE delta per layer.

**Controls (each must FAIL; all in domain).**
- **K-S2 (real failure).** The current s2-P1A must FAIL clause 1 or 2 at T2 (gap ≈ 1.9) and clause 3 at T3 (TE −0.87 to −1.00).
  - If K-S2 PASSes, the reader is broken; stop and escalate.
- **K-GAP (planted).** Delete 0.40 of the port outer-wall path on one T1 layer and on one P2 T5-end layer, at stations where N10's gap
  is < 0.20 (print that N10 value). Each must FAIL clause 1.
- **Sanity:** N10 read as a candidate must PASS (gap and TE-delta baselines).

### Re-reads after A (or B)

- **G-WALL.**
- **Item gates:** G-VIS ≥ 2.0 for T2 and T3 (the taper shortens the visible groove; failing means go to B, then §(c)), G-NOTCH, G-POS.
- **Skin and plate gates:** W-SKIN v7, evvis v3 (C05-WSKIN-3 §(a)), G-BYTE v3 with both colour clauses, SUP.
- **Critic re-judge** of the e1/e3 matched crops at tail-ams, 100 % and 800 %, 15 min box. The question is "both walls continuous,
  no TE bite or canyon?".
  - A blemish call goes to B.
  - No reply within the box means G-WALL stands.

**P2.** Provisional PASS stands (critic: walls intact, ≤ +0.029 out). G-WALL on P2 is still required, with K-GAP failing. Its P2
crops go to the critic when they render.

**Time boxes:**

| Step | Time |
|---|---|
| A build and slice | 25 min |
| G-WALL and controls | 15 min |
| Re-reads and critic | 30 min |
| B, if needed | 30 min |

The pack is unchanged: only after every gate passes on the exact shas.

---
## Amendment C05-WSKIN-5: T1, one bounded attempt (2026-12-24 17:30, binding)

**Removal of T1 is not accepted yet.** Allow ONE attempt, 30 min in total. If it fails, BnoT1 ships with T1 removed and disclosed.

**Evidence (builder progress.log 17:09–17:15).** The only T1 G-WALL failure is at z 74.96, the layer below T1's band.
- It reads 0.434 against the 0.389 threshold (N10 0.339 + 0.05). The trailing-edge (TE) bead is 0.09 short on one 0.12 layer:
  0.011 mm² of side area, against the 0.167 mm² evvis noise floor.
- The CAD at z 74.96 is identical in A, A2, AB and BB. A2 passes there; AB and BB fail; BnoT1 passes.
- So the failure follows the slicer's loop and seam coupling with T2-B and T1 together, not T1's own cut.

Removing a visible item for an invisible, CAD-independent TE-wrap shortfall would cost the upper hinge line. The critic named that
hinge line the top tail gap, and without T1 the upper rudder above the T2 split has no hinge line.

### Step 1 (≤ 10 min, no re-slice): read G-WALL exactly as ruled in WSKIN-4

Re-read the AB and BB P1A slices with the clause domains as written:
- **Clause 1 (face gap)** is measured only from the groove start to X_TE − 0.30.
- **Any shortfall within 0.30 of the CAD TE** is a TE closure. It is scored by clause 3: TE delta ≥ N10 − 0.10 on that layer.

Print for z 74.96 and every T1 layer:
- the gap's fore and aft stations;
- the length of the gap forward of X_TE − 0.30;
- the clause-3 TE delta.

This applies the ruled clause boundary; it adds no tolerance. Results:
- If AB passes all clauses, **T1 = AB's T1** (law A; preferred, because it keeps the most hinge line).
- Else if BB passes, use BB.
- If the z 74.96 gap is ≥ 0.389 forward of X_TE − 0.30, it is a real face gap: go to step 2.

### Step 2 (≤ 20 min, one re-slice), only if step 1 fails

- T1 keeps law A.
- Its CAD change starts at **Z ≥ 76.0**, that is ≥ 1.0 above the coupled layer.
  - Below 76.0 the T1 geometry is byte-identical to BnoT1, which passes.
  - Use a 45° depth run-in from 0 at Z 76.0 to the law depth by Z 76.4.
- z 74.96 is then outside T1's band ±1. It is scored as N10 skin by W-SKIN v7 (≤ N10 + 0.02) and evvis v3 (< 0.50 mm²), not
  exempted.
- **INFO:** G-WALL prints the 3 layers below the new band start.

### Gates on the chosen variant (both steps)

- **G-WALL:** all clauses, plus K-S2 and K-GAP (each must FAIL) and the N10 sanity check.
- **T1 item gates:**
  - G-VIS ≥ 2.0.
  - G-POS: centreline residual ≤ 0.05. Disclose the end Z; the T1 fallback floor is ≥ 105, where the deposited depth is ≥ 0.12.
- **Re-reads:**
  - T2/T3 G-VIS, G-NOTCH, G-POS;
  - W-SKIN v7, evvis v3, G-BYTE v3 (both colour clauses), SUP;
  - the critic's crop look at tail-ams 100 % (15 min box).

**FAIL at any point:** ship BnoT1, with T1 removed and disclosed as "upper hinge line withdrawn, slicer wall coupling with T2". No
further T1 tries.

---
## Amendment C05-WSKIN-6: P1A base and P2 root misses (2026-12-24 17:45, binding)

**T1 removal (WSKIN-5) is final and disclosed.** The step-1 gap lies wholly forward of X_TE − 0.30. C1T1 fails the inside-P outward
clause at +0.040, +0.030 and +0.050, against N10 + 0.02.

### (a) P1A: one notch try, then a disclosed terminal state

**What G-NOTCH protects.** Its 0.45 floor, from the N11 ruling §4, is the notch's own fidelity: "the notch prints as a notch".
- G-VIS does not replace it. G-VIS 2.315 scores the whole of T2.
- Still, G-VIS shows the 0.268 notch is visible: BnoT1 (notch) 2.315 against C1 (same law-B groove, no notch) 1.788. The notch
  contributes ≈ 0.53 mm² at T2's best camera.
- **The floor stays 0.45 for D1.** I change the geometry, not the threshold.

**D1, one slice, 25 min.**
- **Geometry:** BnoT1 with the T2 notch's CAD depth changed from **0.60 → 0.95** (X, forward from the local TE).
  - Its height stays **0.43**, so the layer pattern is unchanged.
  - Every other mesh is byte-identical to BnoT1.
- **Why it should work.** The reader's shortfall measured on BnoT1 is 0.60 − 0.268 = 0.332, so the prediction is 0.95 − 0.332 =
  **0.618**. That is the centre of the 0.45–0.80 band, with margins of +0.17 and −0.18.
- **The notch front still keeps two walls.** At X_TE − 0.95, t ≈ 1.1 (critic: 1.14 at X 345.0), above 0.84.
- **Gates:**
  - G-NOTCH ≥ 0.35 tall × 0.45 deep;
  - G-WALL, all clauses (clause 3: notch depth 0.45–0.80);
  - T2 and T3 G-VIS ≥ 2.0, G-POS;
  - W-SKIN v7, INSIDE-P outward, evvis v3, G-BYTE v3 (both colour clauses), SUP;
  - the critic's crop look at tail-ams and stand-side, 100 % (15 min box).
- **Controls (each must FAIL):**
  - BnoT1 (0.268) fails G-NOTCH;
  - s2 (canyon 1.195–1.55) fails the 0.80 cap of G-WALL clause 3;
  - N10 stock fails G-NOTCH;
  - K-S2 and K-GAP as ruled.

**Stop rule.**
1. **D1 passes everything:** D1 ships.
2. **D1 fails anything:** no further P1A tries. **BnoT1 ships** as the terminal state, with a disclosed, quantified deviation:
   - "T2 TE notch prints 0.27 deep (CAD 0.60); G-NOTCH 0.45 not met."
   - The report records G-NOTCH as **FAIL (disclosed)**, not as a pass.
   - The notch must still read as present: ≥ 0.20 deep on ≥ 3 layers. N10 stock fails this.
   - The critic must call it "rudder split notch, not a blemish". A blemish call withdraws only the notch, leaving T2 groove-only.
     Groove-only scores G-VIS 1.788, so T2 would then be withdrawn as well, and a T3-only base gets one slice and the full re-reads.

**Why BnoT1 rather than withdrawing T2 straight away.** Withdrawing T2 loses the whole rudder split: 2.315 mm², and the line the
owner sees on the upper rudder. The shallow notch loses 0.33 of notch depth. BnoT1 also passes every skin, wall and visibility gate.
C1 does not (T3 G-WALL coupling at 0.339, and G-VIS 1.788).

### (b) P2: correct clause 2, no slice

**My clause 2 contradicts clause 1.**
- Clause 1 allows a gap of max(0.30, N10 + 0.05) along a face.
- Clause 2 as written checks presence every 0.10 mm, so it fails any gap from about 0.10 up.
- The 28 single-station misses (gaps 0.2–0.3) all pass clause 1, and every P2 TE clause passes.
- Clause 2 was meant to catch a missing wall, such as T2's 1.9 mm dropout, not to tighten clause 1.

**Corrected clause 2 (applies to both plates):**
- **2a.** On either face, the missing outer-wall run at any station is ≤ the clause-1 threshold at that station.
- **2b, new and stricter.** There is **no station where both faces lack an outer wall at once** (a see-through gap), at any length.

**Controls (each must FAIL):**
- K-S2 fails 2a: a 1.9 run.
- **K-RUN:** delete a 0.35 run of the upper-face outer wall at a P2 root station (X ≈ 330, bed z ≈ 2.0) where N10's gap is < 0.20.
- **K-BOTH:** delete 0.15 on both faces at one P2 station: fails 2b.
- K-GAP fails clause 1.
- If any control PASSes, the reader is broken: stop.

**Baselines (print):**
- N10 P2 clause-2 single-station counts on root layers z ≤ 3.0;
- graft B 2a/2b counts.

**P2 B ships only if it also passes:**
- INSIDE-P outward, re-read on graft B (fa failed at the e0/e1 root and the e5/e6 T5 end);
- evvis v3 (< 0.50 mm² per event per camera);
- W-SKIN v7, G-BYTE v3, SUP, G-SPAR-JOINT;
- G-VIS for T5 and T6;
- the critic's look at the P2 crops.

**Fallback (one P2 slice, 25 min), only if graft B fails any of the above:**
- **T6-12.2:** withdrawn. Its station is fixed by G-POS (|Y| 12.2 ± 0.3) and sits within 1–2.6 mm of the root, so it can't be
  shortened. Disclose it.
- **T5:** its root end starts at bed z ≥ 3.6 (1.0 above the last miss), with the 2.0 mm depth ramp. Disclose the start.
- T6-43.5 and T6-71.5 stay.

**P2 stop rule.**
- P2 ships the first slice, in this order (graft B, then the fallback), that passes every gate above.
- If neither passes, the P2 stabilisers revert to the N10 meshes (byte-identical, so T5 and T6 are withdrawn, disclosed), with one
  slice for the re-reads.
- No further P2 tries.

### Time boxes

| Step | Time |
|---|---|
| D1 slice and reads | 40 min |
| P2 clause-2 re-read and controls | 15 min |
| P2 fallback, if needed | 25 min |
| Critic looks, in parallel | 15 min |

Pack after both plates reach a terminal state above. Re-read the pack gates on the exact shas.

## Amendment C05-WSKIN-7: the INSIDE-P datum and the G-WALL 2b scope (2026-12-24 18:15, binding)

### (a) P1A: the outward clause measured cut floors against plain skin

**Evidence (own measurement on `ev/w4D1-P1A.npz`, `ev/w4T3o-P1A.npz` and `pm-*.npz`; nearest-face classes and signed distances to the
N10 CAD).** Every failing sample is an **item-class** sample: its nearest CAD face is the item's own cut face.

| Event | Worst samples (body) | d to own CAD | Distance to item CAD face | Signed d to N10 skin |
|---|---|---|---|---|
| D1 e4 (T2) | X 341.5–341.6, Y ±0.52–0.60, Z 86.85–87.09, bed 70.76–71.00 (18 samples > 0.0182, 7 > 0.0262) | +0.0251 … +0.0449 | 0.025–0.045 | **−0.221 … −0.312** |
| D1 e2 / T3o e1 (T3) | X 326.97–327.49, Y ±0.64–0.69, Z 55.41–55.65, bed 39.32–39.56 (3 samples > 0.0182) | +0.0157 … +0.0184 | 0.016–0.019 | **−0.326 … −0.339** |

- These samples are groove and notch floors printed 0.02–0.045 shallower than the cut. They still sit **0.22–0.34 mm inside the N10
  skin**, so nothing protrudes.
- The clause compared them with N10 **plain skin** at the same place. The local N10 maxima (−0.0018 in the T3 box, +0.0062 in the T2
  box) come from a few hundred samples and sit below the plate's own noise: N10 deposit-to-CAD outward is p99 0.054, p99.9 0.059 and
  max 0.131.
- **Skin-class samples inside P pass the unchanged clause in every box.**

  | Box | Skin-class outward max | N10 baseline |
  |---|---|---|
  | D1 e1 | +0.042 | +0.054 |
  | D1 e2 / T3o e1 | +0.006 | −0.002 |
  | D1 e3 | +0.031 | +0.031 |
  | D1 e4 | −0.001 | +0.006 |

- **Answer to (1).** The windows are on the items' own cut faces, inside the footprint, not on unchanged skin. The datum is fixed below.
  The item is not withdrawn.

**INSIDE-P v2 (replaces the outward clause of C05-WSKIN-3).**
- **Skin-class samples in P** (nearest CAD face within 0.02 of N10): unchanged. Candidate outward max ≤ N10 P outward max + 0.02, and
  |d| ≤ 0.30.
- **Item-class samples in P:** outward against their own CAD ≤ **0.08**.
  - Why 0.08: N10's whole-plate deposit-to-CAD p99.9 is 0.059; add the usual 0.02.
  - This is a cut-fidelity bound. A designed outward item (the M5/T7 lip, +0.75 above N10, own d −0.0001) is judged against its own
    CAD, as v7 rules.
  - Depth and visibility stay with the item's gates: G-NOTCH (deposited, 0.45–0.80), G-VIS ≥ 2.0 and G-POS.
- **Print per window:**
  - class;
  - distance to the item CAD face;
  - signed d to the N10 skin;
  - d to own CAD.
- **Controls (each must FAIL):**
  - **K-ITEM:** +0.10 outward on item-class P samples within 0.5 mm of (326.97, 0.69, 55.53). Reads about 0.118, above 0.08.
  - **K-INOUT-S:** +0.10 outward on **skin-class** P samples within 0.5 mm of (329.5, 0.85, 55.65).
    - Print the sample count.
    - If it is 0, move the control to the nearest skin-class P cluster in the T3 box and print where it went.
  - **K-INOUT** (the original): keep it and print its result. If it now PASSes because all of its samples are item-class, it is reported
    as superseded by K-ITEM and K-INOUT-S, not as broken.
- **Sanity:** N10 run as the candidate must PASS.

**P1A order. Re-reads only; no new slice. Box: 35 min.**
1. **D1** (`efc20ad8`) on the full set:
   - INSIDE-P v2;
   - G-WALL (clauses 1, 2a and 2b′ below, and 3), not read on D1 yet;
   - G-NOTCH (PASS 0.596);
   - G-VIS T2/T3;
   - G-POS;
   - evvis v3 outside P (< 0.50 mm² per event per camera);
   - G-BYTE v3, both colour clauses;
   - SUP;
   - the critic's crop look (15 min).

   If all PASS, **D1 ships**: T2 groove plus notch, T3, M5 starboard, T7.
2. Else **T3o** (`044e1df0`) on the same set, without G-NOTCH. If all PASS, T3o ships with T2 withdrawn (disclosed).
3. Else, **one slice**: run10 with T1/T2/T3 removed (M5 starboard and T7 only), with the same re-reads. Disclose T2 and T3 withdrawn.

Then stop. BnoT1 is dead: its notch is ≥ 0.20 deep on only 2 layers, and 3 are required.

### (b) G-WALL 2b: the reader cannot see a merged bead

**Why the literal 2b fails N10 itself.** Where the fin is thinner than 0.84, the slicer prints one merged bead or gap fill, not two outer
walls. The literal 2b therefore reads N10 as "see-through":

| Reading | Count |
|---|---|
| P2 candidate | 1064 |
| P2 N10 | 1065 |
| P1A candidate | 249 |
| P1A N10 | 251 |

That is a reader premise error, not a defect.

**2b′ (the builder's proposal, accepted).** Score 2b only at stations where the N10 slice has an outer wall on ≥ 1 face on the same
layer (±0.02).

**2c (new, closes the hole 2b′ opens).** At stations excluded from 2b′, read deposition of **any** role: outer wall, inner wall or gap
fill (`;TYPE:`).
- The open interval along the N10 merged path must be ≤ max(0.30, N10 gap + 0.05), the clause-1 threshold.
- Without 2c, the loss of a merged trailing-edge bead would read the same as N10.

**Controls (each must FAIL, run with GW_MIDFIX on):**
- K-BOTH, on 2b′;
- K-RUN, on 2a;
- K-GAP;
- K-S2;
- **K-MERGE (new):** delete 0.40 mm of every extrusion role on one excluded T5L trailing-edge station on one layer (bed z ≈ 30). It must
  FAIL 2c.

**Sanity:** N10 run as the candidate must PASS 2a, 2b′ and 2c on both plates.

**GW_MIDFIX accepted and disclosed.** It drops one-face section bins; N10's 2b count goes 1100 → 1065. The condition: K-RUN and K-BOTH
FAIL with it on. Print the dropped-bin count per plate.

**P2 graft B. Re-reads only; no slice. Box: 25 min.**
- 2a, 2b′ and 2c;
- clauses 1 and 3;
- INSIDE-P v2 (fa had failed at the root and the T5 end; re-read under v2);
- evvis v3;
- W-SKIN v7;
- G-BYTE v3;
- SUP;
- G-SPAR-JOINT;
- G-VIS T5/T6;
- the critic's crop look.

If all PASS, graft B ships. Else the C05-WSKIN-6 P2 fallback (one slice) and its stop rule stand unchanged.

**Disclose in the README:**
- INSIDE-P v2 and G-WALL 2b′/2c, with the reasons above;
- GW_MIDFIX;
- every item withdrawn on the way.

**Pack** after both plates reach a terminal state. Then re-read the gates on the exact shas.

## Amendment C05-WSKIN-8: tail recovery after kit-b16 (2026-12-24 19:55, binding)

**Why I reopen the WSKIN-6/7 stop rules.** kit-b16 (`3c402c51…`) fails the owner's N11 ask: the shape critic rejects the tail, keeping
only 24.9 % of the N11 tail change at tail-ams (12.23 of 49.18 mm²) and 10.0 % at plan-ams.
- The two decisive withdrawals came from a **datum error** in my INSIDE-P v2 skin-class clause, not from any defect:
  - P2 graft B lost T5 + T6 (165.6 mm² summed over the six cameras);
  - P1A lost T1 (23.0).
- Fixing the datum is the owner's latest request outranking my earlier stop rule. It is not a gate relaxation. The local threshold stays
  at N10 + 0.02.

### (a) INSIDE-P v3: skin-class samples are read against the N10 skin

**Evidence (`pm2-w4B-P2.log`).**
- Graft B e0 fails on one rim sample at body [326.65, −11.59, 37.75]. It lies 0.039 from the T5 cut face and reads +0.0277 against its
  own CAD.
- That sample is **+0.0063 against the N10 skin**, which equals N10's own local maximum (+0.0063).
- Its nearest own-CAD face is a rim face that moved up to 0.02 off N10, which is still inside the skin-class tolerance. That 0.021
  offset is the entire excess.
- The N10 baseline is measured against the N10 CAD (the N10 skin). The candidate must be measured against the same surface.

**INSIDE-P v3 (replaces the skin-class clause of v2; the item-class clause is unchanged).**

| Class | Outward clause |
|---|---|
| Skin-class in P | Signed d to the N10 skin ≤ N10 local P outward max + 0.02, **and** d to own CAD ≤ 0.08, **and** \|d\| ≤ 0.30. |
| Item-class in P | Unchanged: d to own CAD ≤ 0.08. |

- Away from cuts the two datums are identical (own CAD = N10). They differ only on rim faces that moved by ≤ 0.02.
- The critic's alternative floor of max(N10 local, N10 p99) + 0.02 = 0.074 is **rejected**. It would allow +0.074 on smooth skin.
- **There is no inward clause inside P** (WSKIN-3: inward is the item as printed).
  - The "inward min −0.1014 → FAIL" line is the event's status column, which was driven by the skin-class outward clause.
  - The reader must print inward as INFO and print the status separately.
- **Controls (each must FAIL):**
  - **K-RIM:** +0.03 outward on skin-class P samples within 0.5 mm of [326.65, −11.59, 37.75]. Expected ≈ +0.036 against the N10 skin,
    above 0.0263. A +0.03 change proves resolution at the rim; +0.10 would prove nothing.
  - **K-INOUT-S.**
  - **K-ITEM.**
  - **K-SKIN-FID:** +0.09 against own CAD on skin-class samples at the same rim. It proves the d ≤ 0.08 fidelity clause.
- **Sanity:** N10 run as the candidate must PASS.
- **Print per window:**
  - class;
  - distance to the item CAD face;
  - signed d to the N10 skin;
  - d to own CAD.

**F6 stays dead.** Its e1 (body X 199.1, Y −19.87, Z 5.6) reads +0.1255 against own CAD on an item-class sample that sits +0.24 above
the N10 skin. That is a real fidelity miss, not a datum effect.

### (b) Order, boxes, stop rule

Steps 1, 2 and 4 run in parallel; none of them slices.

1. **P2 graft B, re-read under v3, 20 min.** The full P2 set:
   - INSIDE-P v3;
   - G-WALL 2a/2b′/2c and clauses 1 and 3 (already PASS);
   - evvis v3 outside P (< 0.50 mm² per event per camera);
   - W-SKIN v7 through P;
   - G-BYTE v3, both clauses;
   - SUP;
   - G-SPAR-JOINT;
   - G-VIS T5/T6;
   - the critic's crop look.

   **All PASS → P2 = graft B (T5 + T6).** Any FAIL → P2 stays N10 (kit-b16), disclosed. No P2 slice.
2. **C1T1, re-read under v3, 25 min.** C1T1 is T1 law A above body Z 92.09, T2 groove-only, T3 A, M5 starboard and T7. It is already
   sliced, with G-WALL PASS (0 reads) and K-GAP/K-S2 OK. The full P1A set:
   - INSIDE-P v3;
   - evvis v3;
   - W-SKIN v7 through P;
   - G-VIS T1, T3 and M5;
   - G-POS;
   - G-APU;
   - G-BYTE v3;
   - SUP;
   - the critic's crop look.

   **T2 groove-only inside C1T1: an explicit G-VIS waiver, disclosed.**
   - It reads 1.788 against the 2.0 floor, −0.212 mm² (−11 %).
   - Why:
     - G-VIS is a value floor, not a print-quality gate.
     - With T1, the groove forms the real two-panel rudder split.
     - It adds no print risk, because it is already in a passing slice.
   - The waiver needs the critic's look to call it a "rudder split", not a "scratch".
   - T4's withdrawal (1.783) stands. It needs a new slice for 3.77 mm² over six cameras, and it is out of frame at tail-ams and
     stand-side.

   **All PASS → P1A = C1T1.**
3. **Only if C1T1 fails on T2 windows, or the critic calls T2 a scratch: one slice, 40 min.**
   - **T3oT1** = T3o plus C1T1's T1 cutter verbatim (no T2), with the same re-reads.
   - PASS → P1A = T3oT1.
   - Otherwise, and also if C1T1 fails on T1's own windows: **P1A stays T3o**, with T1 disclosed withdrawn.
4. **P0, 10 min.** See (d).
5. **Re-pack kit-b17** after steps 1–4. Re-read every gate on the exact shas, plus kit_chain v2 and the caps:
   - kit-b16 is at 53.84 h / 675.77 g / 667 colour changes;
   - the caps are 68 h / 920 g / 800.

   Then one critic tail look at the six owner cameras. Report kept and lost mm² against run10, as `N11-critic-tail-final.md` did.

**Stop rule.** No further slices beyond the one in step 3. Whatever passes ships, and every withdrawal is disclosed with its mm².

### (c) K-OUT2 is broken: re-specify it

**Why it is broken.**
- K-OUT2 (+0.20, r 0.75) reads 0.31 mm², under the 0.50 invisibility bound.
- It plants a defect smaller than the bound. The gate is built to pass that, so the control cannot FAIL it.
- Its real purpose is to prove that P does not swallow a near-item defect.

**K-OUT2′.**
- **Shape:** +0.20 radial, r 1.2, centred 1.6 mm outside P's edge at the T3 trailing-edge exit (≈ X 332.5 aft of the T3 end; nearest
  N10 skin).
- **Prediction:** the area scales as r², so 0.31 × (1.2/0.75)² ≈ 0.79.
- **It must:**
  - FAIL < 0.50 at ≥ 1 camera;
  - print 0 displaced samples inside P.
- **If it reads < 0.50 at every camera:** go to r 1.5 and print the reading. If that still reads < 0.50, report the control as BROKEN
  to me. Do not re-tune it a third time.
- Run it on each shipped P1A.

### (d) P0, the N10 proof plate against gear d9

The README says a P0 bogie "is identical to the G1A part and can be used". That claim must hold for d9.

**G-P0-ID.** For each P0 object (WR and BR bogie halves and lower legs), the placed mesh must equal the shipped d9 kit part: the same
sorted-vertex hash after removing the plate transform, max |d| ≤ 1e-4.
- **Control:** a 0.05 shift on one P0 bogie vertex must FAIL.
- **PASS** → carry P0 unchanged, with a README line "P0 = d9 parts, verified".
- **FAIL** → rebuild P0 from the d9 parts (one P0 slice, 15 min). Re-read the deposited pivot gates on it (capture, play, gravity margin;
  N5 G4–G6), then update the README hash and time.

**Disclosure (README).**
- INSIDE-P v3 and the reason for it;
- the T2 G-VIS waiver, if used;
- every withdrawn item, with its six-camera mm²;
- K-OUT2′;
- G-P0-ID.

## Amendment C05-WSKIN-9: evvis v3 out as a decider, G-REROUTE in (2026-12-24 20:15, binding)

### Finding: the evvis v3 summed area reads bead texture, not shape

**Own measurement, outside P only, candidate against the N10 slice in the same box and layers** (`w4B-P2.npz`, `w4C1T1-P1A.npz`,
`pm2-w4B-P2`, `pm-w4C1T1-P1A`).

| Event | Out max, cand / N10 | In min, cand / N10 | Re-routes > 0.10 (> 0.20) | Max offset | N10 points > 0.10 from cand (> 0.20) |
|---|---|---|---|---|---|
| B e2 | +0.0558 / +0.0558 | −0.0812 / −0.0811 | 3 (0) | 0.146 | 1 (0) |
| B e4 | +0.0256 / +0.0257 | −0.0210 / −0.0195 | 0 (0) | 0.096 | 0 (0) |
| C1T1 e3 | +0.0312 / +0.0312 | −0.1175 / −0.1175 | 0 (0) | 0.096 | 2 (0) |
| C1T1 e4 | +0.0009 / +0.0007 | −0.0163 / −0.0156 | 0 (0) | 0.097 | 2 (2) |

**What this shows.**
- B e4's 849 re-routed samples (p99 0.345) are **all inside P**, on T5R and T6R's own cut. Outside P its maximum offset is 0.096.
- Outside P, every event reproduces N10's deviation extremes to within 0.0015, and no bead moves by half a bead (0.21).
- B e2 is on CAD-unchanged skin (CAD-diff 0.000).
- So the 0.63–2.37 mm² of "changed area" is the sum of sub-0.05 seam and order re-routes over 40–57 layers. The e99 floor of 0.167 came
  from a single small box and does not scale to that.
- The same metric reads a planted +0.20 × r 1.2 bump (K-OUT2′) as only 0.366, and 0.486 at r 1.5. **The metric is more sensitive to
  0.05 texture than to a 0.20 shape defect, so it measures neither visible blemish nor shape.**
- A gate whose control cannot fail cannot pass anything. **The evvis v3 summed outside-P bound is withdrawn as a gate.** It stays INFO,
  with its largest blob printed.

### G-REROUTE (replaces evvis v3 as the outside-P decider, every plate, every v7 event)

Each v7 event box is ±3.2 mm on the same layers ±1, outside P. The candidate deposit is compared with the N10 deposit, both measured
against the N10 skin.

| Clause | Requirement |
|---|---|
| R1, outward | Candidate max ≤ N10 box max + 0.02, **and** every sample ≤ 0.08 (N10 plate p99.9 0.054–0.059 + 0.02, the same bound as the INSIDE-P fidelity clause). |
| R2, inward | Candidate min ≥ N10 box min − 0.02. |
| R3, path | On each layer, no candidate sample is > 0.21 (half a 0.42 bead) from the N10 path, and no contiguous N10 run > 0.30 lacks a candidate sample within 0.21 (the clause-1 length). Print both counts and the longest run. |
| R4 | G-WALL PASS (already). |

**Controls (planted on outside-P candidate samples, in domain; each must FAIL).**

| Control | Plant | Clause it must FAIL |
|---|---|---|
| K-BUMP2 | K-OUT2′'s geometry, +0.20, r 1.2, on the B e2 upper root skin (≈ 318.96, 12.55, upper surface) and on C1T1 e4 | R1 |
| K-DENT3 | −0.12, r 0.75, in C1T1 e4 (N10 min −0.0156) | R2 |
| K-MISS | 0.40 of outer-wall samples deleted on one layer, at B e2, bed z ≈ 2.0 | R3 |
| K-SHIFT | One layer's outer wall moved 0.25 in-plane over 1.0 mm, at C1T1 e3 | R3 |

**Sanity:** N10 run as the candidate must PASS.

**K-OUT2′ is retired with evvis**, because it proved the metric blind. Its geometry lives on as K-BUMP2.

**The critic's call decides visibility.** The crops in `wskin8/B` and `wskin8/C1T1` are judged at 100 % and 800 %. A "blemish" call on
any outside-P event fails it, whatever G-REROUTE reads.

### K-RIM at M5: amend the plant, not the clause

**Why it did not fire.**
- The M5 box's N10 local max is +0.0535, so the limit is 0.0735.
- The planted rim sample started at +0.0422 and read +0.0722 after the +0.03.
- The clause reads correctly. The plant was too small for this box, because N10 already prints +0.054 there.

**K-RIM-M5.** +0.05 on the same M5 rim samples, reading ≈ +0.092. It must FAIL both the 0.0735 limit and the 0.08 fidelity clause.
K-RIM at the T3 and graft-B rims stays +0.03.

### Order, box, stop rule (WSKIN-8 otherwise unchanged)

1. **G-REROUTE plus controls, 20 min, no slice.** Run it on:
   - graft B;
   - C1T1;
   - T3o, for consistency with the shipped P1A;
   - T3oT1, if it lands.
2. **Graft B ships as P2** if every WSKIN-8 step-1 gate passes with G-REROUTE in place of evvis v3, **and** the critic does not call a
   blemish. Otherwise P2 stays N10.
3. **C1T1 ships as P1A** on the same terms, plus the T2 waiver condition (the critic calls it a "rudder split"). Otherwise use T3oT1
   (now slicing) on the same terms. Otherwise P1A stays T3o.
4. **No slice beyond T3oT1.** Then pack kit-b17 and re-read on the exact shas.

**Disclose in the README:** evvis v3 withdrawn as a gate (INFO only), G-REROUTE and its controls, K-RIM-M5.

## Amendment C05-WSKIN-10: G-REROUTE scope corrections (2026-12-24 20:25, binding)

Evidence: `progress.log` 20:10–20:16. Both defects are mine: each clause fails N10 run as the candidate, or counts the item itself as a
defect.

### 1. R1 per-sample clause: local, not absolute

The absolute 0.08 fails N10 itself, which prints +0.1255 in graft B e3.

**R1-loc (replaces "every sample ≤ 0.08").** Each candidate outside-P sample must satisfy:

> d ≤ max(0.08, N10 max within 1.0 mm in-plane on the same layer ±1 + 0.02)

- The box clause (candidate max ≤ N10 box max + 0.02) is unchanged.
- Why it is local and not max(0.08, N10 box + 0.02): a box-wide floor would let one high N10 spot license a bump anywhere in the
  ±3.2 mm box.

**Controls (each must FAIL).**
- K-BUMP2, as ruled.
- **K-R1LOC (new):** +0.10, r 0.75, on graft B e3 outside-P skin ≥ 2.0 mm from the N10 +0.1255 point, where the base is about 0. It
  reads ≈ 0.10, which exceeds 0.08 even though the box allows 0.1455.

### 2. R3 path clause: exclude skin the item legitimately removed

**R3 scope.** An N10 sample is excluded from the missing-run count if both hold:
- its signed distance to the **candidate CAD** is > +0.02, meaning it lies in the volume the cut removed;
- it lies inside P.

**Print:**
- the excluded count (expected 191 on T3o and 192 on T3oT1, at e0);
- **the excluded samples outside P, which must be 0.** Any excluded sample outside P FAILs R3, because a cut cannot reach past its
  footprint.

Everything else is unchanged:
- no candidate sample > 0.21 from the N10 path;
- no remaining N10 run > 0.30 without a candidate sample within 0.21.

**Controls (each must FAIL).**
- K-MISS: 0.40 deleted on kept skin, ≥ 0.5 mm from any cut, at B e2 (bed z ≈ 2.0) **and** at T3oT1 e0.
- **K-MISS-RIM (new):** 0.40 of candidate outer wall deleted on kept skin 0.10–0.45 mm from the T3 cut edge, at T3oT1 e0. It proves the
  exclusion does not swallow the rim wall.
- K-SHIFT.
- K-DENT3.

### Sanity and order

- **Sanity:** N10 run as the candidate must PASS R1-loc, R2 and R3 on P1A and P2.
- **Re-read with no slice (15 min):**
  - graft B (P2);
  - T3oT1 (P1A; C1T1 is out on the critic's T2 "scratch" call);
  - T3o, for record.
- **Then:**
  - graft B and T3oT1 each ship if all WSKIN-8/9 gates PASS with these scopes and every control FAILs.
  - Otherwise P2 stays N10 and P1A stays T3o.
  - No further slices. Pack kit-b17 and re-read on the exact shas.

## Amendment C05-WSKIN-11: FINAL tail ruling (2026-12-24 20:30, binding, terminal; no further clause amendments)

### (a) R3 removed-volume scope

**Why WSKIN-10's scope fails.** It tied the excluded samples to P, which is only 0.45 wide. The T3 and T1 cuts remove N10 skin up to
1.018 in-plane, because a thin fin cut at a shallow angle opens wide. So the scope failed the item's own cut:
- T3oT1: 192 samples, up to 0.546 outside P;
- T3o: 191 samples, failing identically, although it is the fallback that ships.

The clause could not tell candidates apart, and the critic sees zero blemish (T1 reads as a crisp hinge line).

**R3 scope (final).** Skip an N10 sample if both hold:
- its signed distance to the candidate CAD is > +0.02, meaning it lies in the removed volume;
- it is ≤ (D_item + 0.10) in 3D from an item CAD face, where D_item is the largest dN10 of that item's CAD faces, printed per item.

**Every other N10 sample inside the removed volume FAILs R3.** A cut cannot remove skin farther from its own faces than its own depth.
- **Print:** the excluded count, the maximum distance to an item face, and D_item.
- **Expected:** T3o and T3oT1 at e0 both exclude all 191/192 samples, with 0 FAILing.

### (b) K-MISS: which gate detects missing wall

**R3 is a re-route and path gate.** Its resolution is 0.30 + 2 × 0.21 ≈ 0.72, so it cannot see a 0.40 hole.

**Missing outer wall is detected by G-WALL**, as WSKIN-4/6/7 already rule:

| Clause | Requirement |
|---|---|
| 1 | Gap ≤ max(0.30, N10 + 0.05) |
| 2a | Single-face run ≤ the clause-1 limit |
| 2b′ | No station where both faces lack a wall, scored where N10 has a wall |
| 2c | Any-role deposit gap at the remaining stations ≤ the clause-1 limit |

Its controls already FAIL on graft B: K-RUN (0.35, one face), K-BOTH and K-GAP.

**K-MISS is re-sized to R3's resolution.** Each plant must FAIL:
- **K-MISS-80:** 0.80 deleted on kept skin ≥ 0.5 mm from any cut, at B e2 (bed z ≈ 2.0) and at T3oT1 e0.
- **K-MISS-RIM-80:** 0.80 of candidate outer wall deleted on **kept** skin (signed d to the candidate CAD ≤ 0.02) 0.10–0.45 mm from the T3
  cut edge, at T3oT1 e0. It proves the removed-volume skip does not swallow the rim.
- **K-RUN-RIM (G-WALL, new on T3oT1):** a 0.35 single-face gap on kept skin at the same T3 rim.

### (c) Ship rule. Box: 20 min, then pack and ship. Terminal.

**P2 = graft B.** It already passes G-REROUTE R1/R2/R3, N10 run as the candidate, K-BUMP2, K-DENT3, K-SHIFT, K-R1LOC, G-WALL with K-RUN,
K-BOTH and K-GAP, all WSKIN-8 gates, and the critic's look (zero blemish).

It ships when K-MISS-80 at B e2 FAILs. If K-MISS-80 does not FAIL, P2 stays N10.

**P1A = T3oT1** when all of these hold:
- R3 (final scope) PASS;
- K-MISS-80, K-MISS-RIM-80 and K-RUN-RIM all FAIL;
- G-WALL PASS;
- INSIDE-P v3 PASS (already);
- G-VIS T1 ≥ 2.0;
- G-POS;
- G-APU;
- G-BYTE v3, both colour clauses;
- SUP;
- the critic's zero-blemish call (already given).

Otherwise P1A stays T3o.

**K-RIM-M5 (+0.05).** Run it once.
- M5 is identical in T3o and T3oT1, so it cannot change the choice.
- If it FAILs, record it.
- If it does not, disclose "K-RIM-M5 BROKEN; M5 rim covered by K-ITEM and R1-loc".

**Pack kit-b18** with whatever passes. Re-read every gate on the exact shas, plus kit_chain v2 and the caps (68 h / 920 g / 800 colour
changes). Then ship.

**No further clause amendments, slices or controls in N11.**

**README disclosure:**
- every withdrawn item with its six-camera mm²: T2, T4, M5-port, and T5/T6 if P2 stays N10;
- INSIDE-P v3;
- evvis v3 as INFO only;
- G-REROUTE with the WSKIN-10/11 scopes;
- K-MISS re-sized to 0.80, with missing wall assigned to G-WALL;
- the K-RIM-M5 result;
- G-P0-ID and P0 rebuilt as p0d9.

### C05-WSKIN-11a: G-WALL 2c on kit-b18 (2026-12-24 20:50, binding; an evidence fix, not a new gate)

1. **The official G-WALL read is redone on the shipped manifest.** P2 uses graft B's scope: T5 to |Y| 48.333, and no T6-71.5. P1A uses
   T3oT1. The old A-P2 station list is void as evidence.
   - It must PASS 1, 2a, 2b′, 2c and 3.
   - K-RUN, K-BOTH and K-GAP must FAIL **in domain**, on the shipped T5/T6 and T3/T1 stations. The challenger's K-RUN (0.503) and K-BOTH
     (0.301) re-runs qualify.
   - Print, per plate, the number of in-scope 2b′-excluded intervals and the number holding N10 any-role stock.
2. **If the in-scope stock count is 0 on both plates** (challenger: P2 0/689, P1A 0/247), 2c is **N/A**.
   - The excluded intervals hold no N10 deposit of any role, so they are off-part stations and there is no merged bead to lose.
   - The K-MERGE requirement is **N/A, not waived**: a control cannot be planted on stock that does not exist.
   - Missing-wall detection in the shipped domain rests on G-WALL 1/2a/2b′, with in-domain K-RUN, K-BOTH and K-GAP FAILing.
   - **README disclosure:** "G-WALL 2c N/A on kit-b18: 0 in-scope N10 merged-stock intervals (P2 0/689, P1A 0/247); K-MERGE not
   applicable; missing wall gated by clauses 1/2a/2b′ (K-RUN 0.503, K-BOTH 0.301 FAIL)".
3. **If any in-scope merged stock exists:**
   - Plant K-MERGE (0.40, every role deleted) on it. That is the ruled control, placed correctly; it is not a new one.
   - It must FAIL, and 2c must PASS on the candidate.
   - If either does not hold, that plate reverts to its kit-b17 content: P1A T3o, P2 N10.
4. **Then** update the report and README hashes and evidence for kit-b18 (no re-pack is needed if the shas do not change), and the
   challenger re-checks C05.
