# DISPUTE-14: G-WSTRUT (F11.1) W FAIL on run_c994, caused by the ruled R4 stay-crotch web at every ladder rung

Builder, 1 Jan 2027, about 02:25. This is under A9 Order step 5 (the full gates_cad on the final gear) and A9.5 ("any other
lay_c gate failure caused by an A9 item goes down that item's ladder").

Evidence:
- Gate log: `gear/run6/run_c994/gates_cad.log`, lines 14 and 28. The reader is `scripts/n15/gates_cad.py::wstrut_gate`
  (sha a16c2d71…, unchanged since run_a3).
- Diagnostic: `gear/run6/diag_wstrut/wstrut_diag.py`, which runs the same code path and prints every band station.
  Outputs: `wstrut_diag.out`, `wstrut_whatif.out` and `whatif_plant.out`.

G-WSTRUT is not on the A9.3 or A10.3 re-gate list. It was first read on the R4 builds in the final gates_cad run today.

## The question

**Does F11.1's stay-rod removal also cover the ruled R4 web, the part of it outside the strut disc (r 1.05)? If not, G-WSTRUT
W is FAIL on every R4 form (10.34, 10.14, 9.94). R4 would then go to the owner as A12 FAIL. The run_b web-free form would
be the only F11.1-passing alternative, and it carries the R4 F12 items.**

## Numbers (body frame; the gate checks stations every 0.10 from z 4.25 (eye neck) to 11.43 (door-root ramp))

The gate needs the section ≤ 2.10 at every station. Any station wider than 2.10 joins one "collar band", which must be
≤ 0.60 high and ≤ 2.60 wide. The band height is read from its lowest station to its highest.

| Build (web zw0 body / print) | Gland collar stations | Web stations > 2.10 | Across at the web stations | Band read | Verdict |
|---|---|---|---|---|---|
| run_b / run_a3 (no web) | 7.55–7.95, 2.152–2.400 | none | – | 0.50 high / 2.400 | PASS |
| run_c (10.34 / 12.14) | the same | 11 (10.35–11.35) | 2.1 fore-aft; 2.546 → 3.476 | 3.90 / 3.476 | FAIL |
| run_c1014 (10.14 / 11.94) | the same | 13 (10.15–11.35) | 2.414 → 3.530 | 3.90 / 3.530 | FAIL |
| **run_c994 (9.94 / 11.74), packed** | the same | **15 (9.95–11.35)** | **2.296 → 3.598** | **3.90 / 3.598** | **FAIL** (WR = WL, mirror) |

Notes on the table:
- The web alone is also a failure: 1.50 high and 3.598 wide, against ≤ 0.60 and ≤ 2.60.
- The result is monotonic, so the 9.84 rung would be worse.
- The strut-only maximum is unchanged: 2.100 × 2.100.
- Stations 4.25–9.85 are identical to run_b.
- No R4 form can pass as the gate is written. The strut is exactly 2.10 (2 × rc 1.05). Any crotch fill outside it widens
  the section across, toward the stay. The gland collar already uses 0.50 of the 0.60 band.

What-if, a diagnostic only and not the gate: remove the web outside r 1.05 together with the rod.
- All three R4 builds then read exactly as run_b: 5 band stations, 0.50 high, 2.400 wide, PASS.
- A planted collar (r 1.20, z 10.20–11.00) on run_c994 WR, read with the same what-if, still fails at 0.80 high. So the
  exclusion would not hide a real collar inside the web zone.

## What I think is the smallest consistent ruling (for the lead; I change nothing)

1. Rule the R4 web as part of the side-stay attachment. R4 already describes it as "seen as the stay's attachment lug".
2. `wstrut_gate` then subtracts `web − cyl_z(Xs, Ys, rc, zw0 − 0.01, zw1 + 0.01)` with the rod, with two controls:
   - the planted r 1.20 collar at z 10.20–11.00 must FAIL (measured 0.80 high);
   - the existing N12-slab, 0.32-ligament and deleted-station controls.
3. This needs no geometry change and no re-slice. lay_c and kit/c994 stay as packed.

## Meanwhile (no threshold, reader or geometry change)

- G-WSTRUT W stays **FAIL** in gates.log and REPORT.md until this is ruled.
- The queue continues on run_c994 / lay_c: F2, the reslice reads, the stand chain, present, G-SOURCE and seat_mains.
