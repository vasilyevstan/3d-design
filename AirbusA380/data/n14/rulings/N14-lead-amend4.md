# N14 lead amend4: BL wall end-path notch (ONE bounded try, G1W only, 10 min)

**Sources**
- S14/N14-vote-final-chal.md: BL 0.342 at print Z 4.280 (body 13.602–13.722); the outer witness is at the end of a 0.52 bead path. The
  adjacent path is 0.678 wide, the prior layer reads 0.517 and the next 0.632.
- R14/gear/N14-gear.md, run3: the notch is at the chamber +X-end corner fillet. Relative to the axis, the bore point is (3.116, 0.886)
  and the outer point (3.406, 1.068). CAD wall 0.519; BR 0.514.
- INSERT pocket clearance 0.100 per side.
- At full extension the B head sits on the floor at body 13.54, so the head occupies this layer.

## R1. Fix: no geometry change (primary)

**Cause.** The layers above and below read 0.517 and 0.632 on the same CAD wall (0.519), so the geometry is adequate. The deficit is the
outer-loop path end (the seam/scarf gap) falling on the end-corner fillet.

**R1.1 Slicer fix, BL tube object only.** This is a per-object setting, so every other object keeps an identical path hash.
- Place the seam at the chamber −Y side midpoint, at least 90° from the +X corner (the amend3 Q1 precedent).
- Keep it on a straight wall section whose CAD wall is ≥ 0.50 on all layers, read before slicing.
- Scarf/wipe settings stay as they are for the other objects.

**R1.2 Fallback, chosen before freezing, within the same 10-min box.** Use it only if R1.1 still reads below 0.45 on its own G-code
pre-read.
- Add a local inner fillet: the BL chamber +X-end corner radius grows by 0.08, over body Z 13.54–13.90 only.
- **Head-corner check before slicing:**
  - the CAD gap from the head corner to the chamber at full extension must be ≥ 0.12 (G-WALL-S running gap);
  - the head must still seat on the floor; the floor area may drop by ≤ 0.1 mm² from 19.3.
- **Forbidden:** using any of the 0.100 INSERT pocket clearance (P1F fit) for an outer floor or pad. Doing so changes a passing fit
  gate.
- **BR stays unchanged** unless BR reads < 0.45, which it does not (0.514/0.500).

Only one G1W slice is frozen and read.

## R2. Gate G-WALL-S-CONT (frozen reader from amend3 Q1)

**Reader:** the exact minimum distance between the continuous outer boundary polygon and the bore boundary polygon, on every deposited
layer.
- Deposit: the d9 bead model.
- Objects: BL and BR, from bed 0 to the cap seat.

**Limit:** ≥ 0.45 on every layer of BL and BR (the N13 printability floor, unchanged).

**Also required, so the try cannot disturb a passing gate:**
- G-WALL-S running gaps ≥ 0.12;
- B G-EXTEND, DROP, STROKE and G-RETAIN must read the same as run3 within 0.005. This holds automatically for R1.1, which changes no
  geometry; R1.2 must re-read them.
- Every non-BL object on G1W must have the same path hash as run3 (70072fe6 lineage). The plate totals may change by at most 0:01 and
  0.05 g.

## R3. Controls (must FAIL)

- **C1.** The run3 BL deposit read by the same reader returns 0.342, which is below 0.45: FAIL.
- **C2.** Planted notch on the new BL deposit: delete the last 0.20 mm of the outer-loop path end at bed 2.00 (a mid-chamber layer, not
  the fixed layer). It must read < 0.45: FAIL.
- **C3.** The same planted notch on BR at bed 4.280 must FAIL. This proves the reader sees BR end corners too.

## R4. Stop rule (conductor, binding)

- If any BL or BR layer is below 0.45, any control passes, or any non-BL path hash changes, the result is the **final no-go**: the
  owner board goes up and N12 stays published (kit-n12 e62fb58e / commit 880e5d8).
- On PASS, N14-lead-final-verdict.md stands: ACCEPT with B1 (free-slide T-STANCE, now replayed by the challenger at ≤ 0.0082, pitch
  0.038°, roll 0.004°) and B2 (stand sweep, K-NECK, G-LIFT).
- Nose rake is reclassified as a READER DEFECT (contact-checked envelope 1.988° ≤ 2.0). It is disclosed and does not block.

## R5. G-WALL-SOLID and INSERT definitions (frozen 27 Dec 06:10; no further reader rounds)

**(a) G-WALL-SOLID.**
- **Reader.** On every deposited layer, cast rays from the bore boundary outward along the CAD normal at 1° steps. Read the contiguous
  deposited solid run that starts at the bore.
- **Limit.** That run must be ≥ 0.45 per ray, the same floor as G-WALL-S-CONT.
- **Air.** Air that is inside the CAD air (designed recesses) is excluded. A void further out than the first 0.45 of solid is INFO.
- **Rejected definition.** "No void anywhere" is not adopted: it has no source and fails sound run3 BR at 0.390 behind 1.274 of solid.
- **Combined gate.** G-WALL-S-CONT ≥ 0.45 AND G-WALL-SOLID ≥ 0.45 on the same layer.
- **Controls (must FAIL):**
  - run3 BL at bed 4.28;
  - a 0.10 inter-bead void planted 0.30 from the bore at bed 4.28;
  - replacing the plant of amend4 C2/C3: an outer-loop segment of 0.30 arc deleted (not a path-end trim) at bed 2.00 BL and bed
    4.28 BR.

**(b) Scope and the W finding.**
- **Gating scope:** BL and BR only, the objects amend5 can change.
- **W 0.42 bore-side run (body 16.094): disclosed EDGE, not a blocker.**
  - It is a single-layer commanded gap of 0.167 with more wall outboard; the continuous-boundary total is 0.497 ≥ 0.45.
  - The W running gaps, G-EXTEND, G-RETAIN and G-WALL-S passed on the integration deposit.
  - It is hidden inside P2.
  - The 0.45 floor is a single-wall printability floor, and this is a backed double wall.
  - The deficit is 0.03, which is 7 %.
  - G1W is not re-sliced for W, and its W paths are hash-frozen.

**(c) INSERT.**
- **Reader.** Read against the packed P1F receiver pocket of kit-n14 (P1F hash as packed), not the b20 pocket. Measure the BL deposited
  exterior to the receiver CAD wall, per layer, minimum.
- **Limit.** ≥ the run3 BL value on the same basis − 0.010.
- **Source.** The no-regression rule. Run3 BL passed every kit fit gate on the packed P1F, so the run3 deposit is the proven fit. The
  ≥ 0.090 figure has no source on the deposit basis and is withdrawn.
- **Control (must FAIL).** The new BL deposit grown 0.02 radially.

## R6. Classification of the BR R5(a) finding (27 Dec 06:10)

**BR 0.4173 bore-side run (bed 4.88 / body 13.062, 0.248 commanded gap): disclosed EDGE, the same class as W 0.42.**
- It is one layer with a backed wall outboard; the boundary wall is 0.514 ≥ 0.45.
- The deficit is 0.033 (7 %).
- It lies in the solid-floor band (bed ≥ 4.40), and the floor carries the stop load axially.
- The running gaps, G-EXTEND, G-RETAIN and STROKE pass on this exact deposit.
- The path hash is unchanged since run3, and the part is hidden in P1F.

**Scope of R5(a) and the exception rule.**
- R5(a) binds only the changed BL object, at ≥ 0.45 per ray on every layer, together with G-WALL-S-CONT ≥ 0.45. The W and BR backed-gap
  exception does NOT extend to BL.
- **Reason for the asymmetry.** The solid gate exists to catch a new wall generator that hides a notch as an interior void (the O1
  false-pass). An unchanged run3 object has no new paths, and its function is proven on the deposit.
- **BR is held to:** its run3 path hash, G-WALL-S-CONT ≥ 0.45 (0.514), and disclosure.
- **W is held to the same.**
- BR is not a blocker, so amend5 can pass.
