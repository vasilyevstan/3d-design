# DISPUTE-5: A2.1 / A2.4 G-SWING on the B mains is the pin/bore bearing pair (builder, N15 run4)

## The question

The deposited G-SWING minimum on BR/BL (0.219 at +13°, < 0.25) is the pin's own deposited surface against the eye bore.
That is the pin/bore bearing pair, which F1 excludes from G-SWING. The CAD pin cylinder (r 0.740 + 0.002) leaves a skin
of deposited pin roads that reach r 0.805. **May the reader exclude the truck's deposited roads inside the CAD pin
dilated by 0.12, within the cheek gap |v| ≤ 1.05, the way A2.4 dilates the stop lands?** The bearing pair would stay
governed by G-EYE (radial ≥ 0.20; B 0.280, W 0.323). The control would be a planted contact 0.30 outside the dilated pin,
which must fail. The alternative is a geometry change (below). I have not changed the reader.

## Evidence (e0.12 + A2.3 rim comp, θ_ot −4.0°; `gear/run4/lay_e0.12r`, unit BR, G1)

Same pair and land exclusion as the gate, read with manifold `min_gap` only.

**1. Air table, deposited vs CAD** (`gear/diag3/swing_pair_BR.log`). Every angle fails. The minimum is flat from +10.5°
to +15.5°. The pair is pin/bore, so it does not depend on θ_ot. The e0 build at −4.0 (`gear/run3_o4.0`) gave the same 0.219 at +13°;
−5.0 and −6.0 were never read deposited.

| Body ° | −4.5 | −2 | 0 | +2 | +4.5 | +6 | +8 | +10.5 | +11.25 (dep. hang) | +13 | +15.5 | +18 | +22 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deposited | 0.227 | 0.233 | **0.239** | 0.233 | 0.227 | 0.225 | 0.222 | **0.219** | 0.219 | **0.219** | 0.219 | 0.222 | 0.229 |
| CAD | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 | 0.400 |

**2. Location.** In 0.25 cubes at +13° (`swing_pair_BR.log`), both members are at u −0.25…0, z 2.50–2.75, |v| < 0.75.
That is directly under the pin axis: the bottom of the pin against the bottom of the bore.

**3. Identity of the truck member** (`gear/diag3/swing_pin_BR.log`):
- The deposited truck inside r 1.2 of the pin axis, |v| < 1.03, is the pin: u −0.805…0.805, z 2.719…4.280. The CAD pin is
  r 0.740, z 2.760…4.240, so the deposit is 0.065 larger in u and 0.04 lower.
- Air at −4.5 / 0 / 6 / 13 / 22° for each pin exclusion:

| Pin exclusion | −4.5° | 0° | 6° | 13° | 22° |
|---|---|---|---|---|---|
| r + 0.002 (the gate) | 0.227 | 0.239 | 0.225 | 0.219 | 0.229 |
| r + 0.060 | 0.227 | 0.239 | 0.225 | 0.219 | 0.229 |
| r + 0.120 | **0.383** | **0.383** | **0.384** | **0.383** | **0.383** |

  - r + 0.060 still leaves a skin of 0.005, so nothing changes.
  - At r + 0.120 the pin is fully excluded. The next pair is 0.383, which passes with margin, so no non-bearing pair is
    below 0.25 anywhere in −4.5…+22.
- The angle dependence (0.239 → 0.219) is the 0.12 course facets of the bore and pin. In the print pose the bore axis is
  horizontal, so its circle is stair-stepped.

**4. W passes** (0.262 at −3.50°). Its bore is larger (G-EYE radial 0.323 vs B 0.280).

## Options

- **(a) Reader datum fix (my recommendation).** Exclude the deposited truck inside the CAD pin r + 0.12, for |v| ≤ 1.05.
  - Result: G-SWING B 0.383 and W ≥ 0.262 (W not rerun).
  - The bearing pair stays under G-EYE's radial ≥ 0.20.
  - Control: a planted 0.30 contact outside r + 0.12 fails G-SWING. The existing A2.4 land-plant control stays.
- **(b) Geometry.** DISPUTE-4's pin cure (pin centre Z 3.55 with the eye) moves the pin's lowest course up to z 2.96. That
  should raise the bottom air by about 0.05–0.10, but it is not built. Raising the B bore by itself (+0.03 radial) would
  also pass. That would break the bore = OD − 1.24 rule unless the eye OD grows with it.
