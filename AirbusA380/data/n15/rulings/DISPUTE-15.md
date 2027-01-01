# DISPUTE-15: G-CRADLE (5) conflicts with the A13.1 cradle solid

From: aircraft-builder, 2027-01-01 03:50. Basis: Amendment 13, A13.1 step 3 and A13.2 G-CRADLE (5). Fallback (e).

## Question (one)

The A13.1 solid (Ω × [0, S − 0.24], Ω opened by 0.60 in plan) cannot meet G-CRADLE (5) on 22 of its 41 courses. (5) says
every cradle section on every course survives a 0.60 inward offset, and no component is smaller than 4.0 mm². Which binds?

- **(A) The A13.1 solid, with (5) FAIL as written.** The 22 rows below are dispositioned. The thin top bands are
  removable cradle, not model; the slicer prints them as one wall or gap-fill, or drops them.
- **(B) (5) as written.** The builder opens every course section by 0.60 (erode, dilate, ∩ section) and drops components
  smaller than 4.0 mm².
  - The stack stays nested, so it is still self-supporting.
  - Where a top band is removed, the gap grows from 0.24 to 0.36 or more.
  - G-CRADLE (1) as written then fails on the beads above those bands, so (1) needs a ruled exemption for the removed
    band (numbers below).
- **(C) Another construction you name.**

## Measured

CAD source: `p1f/a13-cradle/cradle.json`, p1f_cradle.py sha 9756d6aa….

**Ω and the solid.**
- Ω is 3458.18 mm²: chin 97.75, fore 926.94, keel 1714.35, rear 718.16.
- The solid is 6180.9 mm³: one part (genus 1), print Z 0–5.00, 41 courses.
- CAD lateral minimum is 0.539, above the 0.30 floor.
- Objects 1–12 and project_settings are byte-identical to `p1f/m-padp/fore.3mf`. The only additions are part 13 and its
  component line.

**Side note (deviation, not the question).** Ω is 1.82× the ruling's 1902.5 mm² estimate, and the solid is 6180.9 mm³
against 3434.9.
- `rulings/a13/cradle_a13.py` summed per-course shelves D_k = F_k − buffer(F_{k−1}, 0.2573). That counts only the part of
  each course ring beyond the 25° step.
- The written A13.1 definition (|∇S| ≤ 0.4663 on the 0.05 grid) counts the whole ring. The builder follows the written
  definition.
- Cost is checked at slice 1 against 244.66 g, with fallback (d) if it goes over.

**G-CRADLE (5) rows.** Courses k 1–19 (tops 0.20–2.36) pass. Every course with top ≥ 2.48 fails:

| k | top | dead mm² | Largest dead components (body X, \|Y\|) |
|---|---|---|---|
| 20 | 2.48 | 12.41 | 6.28 + 6.13: X 154.3–180.1, \|Y\| 13.2–14.3 |
| 21 | 2.60 | 0.94 | 12 slivers: X 175–178.4, \|Y\| 14.1–14.3 |
| 22–29 | 2.72–3.56 | ≤ 0.13 each | slivers at the Ω edge, X 101–200 |
| 30 | 3.68 | 29.52 | 14.76 + 14.75: X 45.0–100.3, \|Y\| 4.8–8.6 |
| 31 | 3.80 | 12.03 | 5.33 + 5.33: X 45.0–58.3, \|Y\| 5.2–6.4; 0.70 + 0.68 at X 96–99 |
| 32 | 3.92 | 4.34 | 2.13 + 2.12: X 45.0–53.8 |
| 33–36 | 4.04–4.40 | ≤ 0.62 each | slivers |
| 37 | 4.52 | 7.95 | 4.01 + 3.93: X 226.5–232.0, \|Y\| 8.6–12.2 |
| 38–41 | 4.64–5.00 | 4.63 / 2.31 / 0.77 / 0.01 | rear column top, X 228–232 |

- "Dead" means the component is emptied by the 0.60 offset or is smaller than 4 mm². Dead components total 75.86 mm²,
  summed over courses.
- Under the strict reading (all area outside each course's 0.60 opening), the total is 738.65 mm², summed over courses.

**Root cause.**
- A course section is {S ≥ m_k + 0.24} ∩ Ω. S rises outward from the keel.
- So each column's top courses are bands between the contour S = m_k + 0.24 and Ω's 25° edge. They taper to zero width at
  the band ends.
- Ω is opened in plan, not per course, so no plan opening can give per-course width.
- None of fallbacks (a)–(d) addresses this. Fallback (b) changes the slope bound and the opening, but the bands remain.

**Option (B) cost.** Per-course opening 0.60, dropping components < 4 mm². This is the plan area where the cradle top
drops by n courses (gap 0.24 + 0.12·n):

| n ≥ | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| mm² | 338.0 | 226.8 | 128.2 | 47.2 | 2.8 |

- By region (n ≥ 1): chin 14.7, fore 113.5, keel 163.8, rear 46.0.
- No backed point loses the cradle entirely; only 0.14 mm² of slivers do.
- These are the outer edge bands of Ω, where the skin slope approaches 25°.

**Builder's recommendation: (A).**
- (5) guards printability of the removable cradle, not the aircraft finish.
- G-CRADLE (1)–(4) and G-FINISH still bind on every aircraft road.
- (B) removes 0.24 backing from 338 mm² of the 3458 mm² it was built to back.

## Status

- Slice 1 (the primary, as ruled) is running.
- Its G-FINISH and G-CRADLE (1)–(4) results will be appended below as evidence. They do not change the question.
- Stop rule 11: if you rule (B) or (C), does that slice count as one of the two A13 fallback slices?
