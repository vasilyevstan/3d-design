# DISPUTE-11: A12 / F12 audit on the G1 STLs, the real items

Builder, 1 Jan 2027, under Amendment 8 ("Still open": a real F12 item goes to DISPUTE-11 at once and blocks validation).
Evidence:
- the audit: `gear/run5/lay_a3/f12-audit.log`, reader `scripts/n15/f12_audit.py`, on the G1 STLs of `gear/run5/run_a3`;
- the per-item list: `gear/run5/diag_f12/diag.out` and `f12-findings.json`, with sections `gear/run5/diag_f12/*.png`.

There is no geometry change, no re-slice and no reader change in this file. Fallback (b) of A8 (`gear/run6/run_b`, stock aft
end −0.06) changes only the four `*__stock.stl` (per-STL SHA-256, `gear/run6/run_b.stl.sha` against `run_a3.stl.sha`), so
every item below is identical on run_a3 and run_b.

## The question

F12 audit reads **FAIL as written**: F12-THIN 44, F12-ENGRAVE 415, F12-CHEEK 1.560. F12-PLATE, SLOTS and LIST PASS, and the
5 F12 controls fail as required. After classification, **three N15-new items are real** (R1–R3 below). Every other line is
N12-frozen geometry or a designed air gap that is already ruled.

**Does the lead rule the three geometry fixes F1–F3 below, with one G1 re-slice and every G1 gate and control again, and
accept the classification of the rest (Table B) as not-F12?** Or does the lead rule (c): A12 stays FAIL, disclosed, and
G1 is not accepted?

## Table A: real N15-new items (frame: unit/print, mm)

| # | Item | Where | Measured | Rule | Smallest fix I propose (not built) | Visible change |
|---|---|---|---|---|---|---|
| R1 | **W over-travel land, aft wall** (`stops()`: `fbox = box(-3.60, 4.25, -1.20, 6.90)` minus the leg sweeps) | WR and WL, z 5.54–6.26 (7 courses), u −3.60 → −3.19…−3.31, extruded across \|v\| ≤ 1.82 (`prism_uz(g, -CHEEK[1], CHEEK[1])`) | u-thickness by course: 5.54 0.410, 5.66 0.380, 5.78 0.326, 5.90 0.313, 6.02 0.303, **6.14 0.292**, 6.26 0.330; THIN area 1.06–1.49 per course, reach 0.78–1.21 | F12 feature ≥ 0.45; F4 "inside \|v\| ≤ 0.90, ≥ 0.45 deposited" | `fbox` −u edge −3.60 → **−3.76** (min 0.292 → 0.452). The contact (+u) face is set by the sweep and does not move; nothing sits at u −3.76…−3.60 inside \|v\| ≤ 1.82 above z 4.25 (tyre inner faces at \|v\| 2.05) | none from the side; from the front it is the full-width block behind which A3.2 already hides the crown recess. +0.16 aft, hidden between the tyres |
| R2 | **N taxi lamp ears**: the lamp prism (1.85 × 0.70, front 0.30 proud of the Ø1.70 strut, back face at strut face +0.15) leaves the strut surface for \|v\| > 0.48 | N, z 9.38–9.86 (5 courses), u −1.15…−0.70, \|v\| 0.495–0.925 | THIN: area 0.065–0.114, reach 0.27–0.45; ENGRAVE: the lamp-back/strut wedge, area 0.023, long 0.31–0.35, **min width 0.065**, 5 courses | F12 feature ≥ 0.45; engraving ≥ 0.30 | hull the lamp back to the strut axis (lamp back face xf + 0.15 → strut centre line), so the ears are backed and the wedge is closed | from the side, a 0.075 sliver of lamp side beyond the strut flank (\|v\| 0.85–0.925) now runs back to the strut; front view unchanged |
| R3 | **N leg-door roots and the door/strut wedge**: doors \|Y\| 0.80–1.625 aft of the Ø1.70 strut (r 0.85 > 0.80) | N, slivers z 13.58–13.82 (u 0.27–0.82, \|v\| 0.80–1.12); wedge z 13.58–19.94 (\|v\| 0.6–0.8, u 0.3–1.1) | THIN: 6 slivers, area 0.023–0.125, reach 0.20–0.54; ENGRAVE: 55 courses per side, area 0.013–0.033, long 0.22–0.47, **min width 0.047–0.075** | F12 feature ≥ 0.45; engraving ≥ 0.30 | fill the wedge: a white block u 0 → 0.85 (strut aft tangent), \|Y\| ≤ 0.80, Z 11.70–18.45 (the door span), unioned with strut and doors | the strut's aft face between the doors becomes flat from u 0.29 to 0.85; hidden from the side by the doors, seen only from directly aft |

All three are in N15-new geometry (`upright_a380.py`: `stops()`; `nose_unit` lamp at line 378 and doors at line 382).
Cost if ruled: one G1 re-slice (added volume about 0.6 + 0.1 + 1.9 mm³, i.e. < 0.01 g; not sliced), no change to slots or transitions; every G1 gate and control
re-run in a fresh `gear/run7/` (A1–A5, A8.1); P1F, kit members other than G1 untouched.

## Table B: lines I classify as not F12 items (lead to confirm)

| Lines | Where | Measured | Classification | Ground |
|---|---|---|---|---|
| ENGRAVE W/B cheek-to-tyre air | W z 3.02–3.98 \|v\| 1.82–2.05 (u −6.0…−3.2 and −1.0…1.8), stub ends u −7.4/+3.2 | min width 0.16–0.221, long 0.43–2.74 | designed air gap | F1 table: "outer 1.82 (0.78 thick); air to tyre 0.23"; B "air 0.68" |
| ENGRAVE N yoke-to-tyre | N z 3.26–3.74, u −0.9…0.9, \|v\| 1.20–1.49 | min width 0.096–0.239 (CAD 1.4875 − 1.20 = 0.2875 at the axle line) | designed air gap (A3.5 yoke \|Y\| ≤ 1.20, E9) | same class as F1's 0.23; A3.5 fallback merges at 1.49 only if needed |
| F12-CHEEK 1.560 (all 4 mains) | z 3.02, run from the slot face \|v\| 1.04 to 2.60 | 1.04 → 2.60 | reader reads through the F1 stub axle and the 0.23 air into the wheel disc | F1: stub axles from the cheeks; the cheek itself is 1.04–1.82 = 0.78 |
| THIN/ENGRAVE W upper | WR/WL z 19.10–19.58 (reach 0.34, min width 0.008–0.095), z 15.14–17.90 grooves (min width ~0.05), z 12.74 | | N12-frozen: inside the kept N12 WR upper (F11.1, body Z ≥ 13.30) | `w_upper_body()` keeps the N12 mesh above the cut (`trim_by_plane` at Z 13.30); not re-measured against N12 here |
| THIN/ENGRAVE B upper | BR/BL z 12.14–12.38 (reach 0.75–0.85; min width 0.045–0.162) | | N12-frozen: N12 BR upper | `b_upper_body()` keeps the N12 mesh |
| ENGRAVE B bore-fill top | BR/BL z 11.18–11.30, \|v\| 0.2–0.5 | area 0.011–0.016, min width 0.047–0.065 | enclosed sliver at the top of the r 0.66 spigot-bore fill (to body Z 11.30), not on a face | internal; if the lead wants it closed, the fill goes to the bore top (no visible change) |

## What I have not done

No fix is built. A12 stays **FAIL as written** and blocks validation until ruled. The A8 (b) work in `gear/run6/` continues
in parallel; it does not touch any item above.

**Update (A8 (b) finished):** `gear/run6/A8-FALLBACK-B.md`. Every (b) G1 gate passes, but C-POCKET-BITE is BROKEN again,
at the only pocket on (b) (WL): the bite comes from Top-surface 16022, not the moved outer wall. Under A8 stop rule 2,
(c) stands and the owner decides. If the lead rules F1–F3 here, the re-slice base must be named: lay_a3 (stock 3.35/7.60)
or run6 (b) (stock −0.06).
