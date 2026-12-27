# N14 conductor amend5: one owner-proxy BL try (slicer-side only), 27 Dec ~06:05

**Why.** The final no-go rests on one item: the BL tube wall at G1W bed 4.280 (body 13.662) reads 0.342, against ≥ 0.45. The owner's
complaint ("the gear is still not in correct position") is fixed by N14 and by nothing else. A G1W re-slice costs about 11 min. Acting as
owner proxy (the C16 / try-2 precedent), the conductor authorises ONE more bounded try. It changes no geometry and lowers no gate.

**Evidence the try rests on (R14/gear/N14-gear.md, amend4):**
- At bed 4.28 Arachne splits the BL outer wall into open polylines with a 0.49 corner gap. This happens where the self-supporting roof
  chamfer (print z 4.08–4.30) pulls the chamber end in.
- The BR mirror object reads 0.514 at the same layer, and the CAD wall is 0.519 on both.
- The seam move and the +0.08 fillet both left the G-code at that layer unchanged.
- The chamfer is the chamber roof and must stay. Outer pads into the 0.100 INSERT clearance stay forbidden (amend4 R1.2).

## Options, in order; stop at the first PASS

Each option is a per-object setting or placement for **the BL tube object on G1W only**. Every other G1W object must keep its run3 path
hash.

- **O1. Wall generator for the BL tube object only.**
  - Try first: Classic wall generator.
  - If Classic reads below 0.45: Arachne with a per-object `wall_transition_angle` / `min_bead_width` / `min_feature_size` change that
    removes the open-polyline split at bed 4.28.
  - Up to 3 G1W pre-slices in O1.
- **O2. Placement.** Yaw the BL tube object on the plate: 180°, or the orientation that makes its path generation match BR's. There
  must be no mesh change, and the part must stay inside its current plate footprint with the same layer heights.
  - Up to 2 pre-slices.

## Gates: amend4 R2 frozen reader, unchanged

- **G-WALL-S-CONT** ≥ 0.45 on every deposited layer of BL and BR. Also read WL and WR, which must stay ≥ 0.45.
- Running gaps (G-WALL-S) ≥ 0.12 on the new BL deposit. They are re-read because the deposit changes.
- B G-EXTEND, DROP, STROKE and G-RETAIN must equal run3 within 0.005. Re-read them on the new BL deposit.
- Every non-BL G1W object has its run3 path hash.
- G1W totals change by at most 0:01 and 0.05 g.
- If O1 changes extrusion widths: the BL deposited outer envelope must stay inside the P1F INSERT clearance. (The ≥ 0.090 figure was
  withdrawn by R5 (c): read against the kit-n14 P1F receiver, with a limit ≥ run3 BL − 0.010.)

## Lead additions (06:0x, binding). SUPERSEDED in detail by N14-lead-amend4.md R5 (06:3x, frozen, no more reader rounds)
- **R5 (a) G-WALL-SOLID.** The contiguous solid run from the bore, read at 1° rays on every layer, must be ≥ 0.45 per ray, AND the
  boundary reader must read ≥ 0.45 on the same layer.
  - Designed recess air is excluded. A void beyond the first 0.45 is INFO.
  - Controls (must FAIL): run3 BL; a 0.10 void planted 0.30 from the bore; a 0.30 arc cut from the outer loop at BL bed 2.00 and at BR
    bed 4.28. The arc cut replaces the 0.20 path-end trim.
- **R5 (b) Scope.** BL/BR only. The W 0.42 bore-side layer at body 16.094 is a disclosed EDGE.
- **R5 (c) INSERT.** Read against the packed kit-n14 P1F receiver; the limit is ≥ run3 BL − 0.010 on the same basis. The 0.090 figure
  is withdrawn. Control: the new BL deposit grown 0.02 radially must FAIL.
- **Frame check** (O2). Read every BL gate in the body frame, after applying the inverse plate yaw.
  - Control: the same read without the inverse yaw must not reproduce the true value.
- **Original wording (kept for the record).** G-WALL-SOLID was first worded as "bead union solid ≥ 0.45 along every 1° ray, no internal
  void", with a 0.10 inter-loop void control.

## Controls: amend4 R3, must FAIL

- **C1.** The run3 BL deposit reads 0.342.
- **C2.** A planted end-path notch on the new BL deposit at bed 2.00.
- **C3.** The same notch planted on BR at bed 4.280.

## Stop rule (binding)

- **No option passes within the 5 pre-slices (45 min box):** FINAL NO-GO. Publish the no-go board, and N12 stays published.
- **PASS:** freeze that G1W as `gear/final-a5/` with its own hashes.txt. Do not overwrite `gear/final/`.
- **After a PASS:**
  1. The challenger reads BL independently (its own final_audit reader). It must agree.
  2. The kit is repacked with the G1W swap (`pack_n14.sh`), and every kit gate is re-run.
  3. B2 must complete: K-NECK and the G-LIFT v4d sweep on the integration pose.
  4. The lead gives the final accept per N14-lead-final-verdict.md.
