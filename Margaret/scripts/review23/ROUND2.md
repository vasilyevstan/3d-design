# Rev 23 round 2 — verdicts on the built v7s and resolutions

| Reviewer | Verdict | Findings |
|---|---|---|
| GPT-6.2-sol | NO-GO | (1) STL sweep: with the mast + display main 0.30 mm high, the furler eye hits the main eye 0.05 mm before seating (nominal gap 0.20) -> raise the furler eye 0.40. (2) Main must go on before the furler; the main hits a fitted furler after 0.20 mm of lift. |
| Opus 5.5 | GO | (1) Same order dependency (eye blocks overlap 0.6 mm in y) -> README. (2) Don't pry at the masthead when peeling the mast off the plate (pins are 1.2 mm thick in print z). (3) Confirm the masthead tie hole is still clear. Snap 0.08/side ~1.3 % strain: right. Ø1.4 pin / Ø1.8 eye: right. |
| Grok 4.7 | GO | No change. Snap ~1.7 % strain is fine; leave the 2.55 first-layer throat (elephant foot). |

Own finding: the boom dimples counted 1/2/3 at start/medium/full, but the holes are numbered from aft (1 full, 2 medium, 3 start) in the README, sheet and rig diagram.

## Resolutions (v7s rebuilt)
- Furler eye block raised 0.4 mm: FEYE_Z = cap + 1.8 … 3.8 (z 242.4–244.4), 0.6 mm above the main's eye block. Pin engagement 6.2 mm at the start of the drop, ≥2.1 mm seated. Fit-path sweep: zero overlaps at every step; eye-to-mast 0.2; drum tab 0.1.
- Tolerance check (display sail raised 0.0 / 0.3 / 0.5 / 0.6 mm against the seated furler, exact boolean): 0.0 mm³ each.
- Boom dimples now match the hole number from aft: 1 dot full, 2 medium, 3 start.
- Masthead tie hole (Ø0.84, z 236.4): 9 rays at ±0.2 mm pass straight through the Mast STL (it sits 4.2 mm under the cap; the pins start at the cap top).
- README / sheet: main on the short starboard pin first, furler on the tall port pin last, off in reverse; peel the mast from the heel end, never lever at the masthead.
- Display sail clash vs Mast/Furler/Shrouds: 0.0 mm³. Gooseneck unchanged (printed throat 2.36–2.39 mm, 0.08 mm/side snap).
