# A14 R3-S v3 — packed-stock measurement

Evidence only. The archives, G-code, CAD parts and registration were not
modified. See `../README.md` for the builder command.

**REJECT kit-21 under A14.** The BR stock independently fails the 0.020 mm
width limit. C3 does not discriminate with the ruled domain and member
solids. Keep N6 live. Either blocker alone triggers A14's stop rule.

The independent builder run is **byte-identical** to `kit21-a14.json`
(both SHA-256 `638cac4a7b1d75be75842a34c8e8bd77ff708d6152f43867962fce853f30710e`).
Class counts, controls and blockers match; all measured maximum deltas are
**0.000 mm** against the 0.005 mm agreement requirement. See
`builder-agreement.json`; the builder also independently refused C5 with exit 2.

## Method and inputs

- Production: kit-21 P4 `f0eaf62e…`, packed P1 `db98090076df…`; reference:
  kit-20 P4 `9160ed9d…` with the same frozen u11b CAD solids. The G-JOINT
  centred XY shift for each kit and the −0.075 mm Z datum are recorded in
  the JSON. The radius is measured to the P1 socket centre in installed XY.
- Two 0.005 mm phased XY grids; exact layer-slab intersections in body Z.
  CAD attribution compares interval length inside the Euclidean 0.12 mm
  dilation of each member, not the height at one sampled point. A13 leg
  continuity requires overlap of the same deposited run with the CAD leg
  below Z 7.923. Lip and unattributed intervals are judged together.
  The Euclidean dilation implementation was checked on analytic cube face,
  edge, corner, tangent/outside, and interior rays to <1e−9 mm.
- The member count is a count of **intervals**, not columns or discs.
  The mouth class is separately tallied and can overlap the flange or
  unattributed class; mouth status only excuses a missing host.
- `kit20-legacy.json` reproduces the original BR/BL legacy samples:
  0.6460/0.8615 mm at the original 0.0005 mm Z lattice, zero erosion-stable
  witnesses in that smaller legacy domain.

## Independent width cross-check

Kit-21 stock (`kit21-a14.json`): **BR FAIL**, 16 refined spans per phase
over 0.020 mm; worst grid/refined stretch **0.0215 mm**, raw max
**2.08038 mm**. **BL PASS**, raw max **0.86139 mm**, no filtered span
above 0.020 mm. Both have zero erosion-stable discs, crossings, or
out-of-mouth host misses. Informational empty columns (phase 1/2):
**55,411/55,387 BR** and **54,859/54,816 BL**.

`spot-checks.json` rerays eight BR lines on the **shipped kit-21 bytes** at
0.00025 mm across Y. At X = 147.67928 the consecutive over-cap samples from
Y = 9.34425 to 9.36500 span **0.02075 mm**, a measured lower bound
**0.00075 mm above** the limit; the R3 range on that run is **0.60562–2.08215 mm**.
All eight lines exceed 0.020 (0.02025–0.02075 mm). The very high raw
readings pair to a higher P1 socket-wall bead layer (`Z ≈ 9.94017`); these
columns are not host-missing so they do not get the mouth exception.

### BR witness anatomy (lead follow-up)

- At unit X **147.67928**, Y **9.34425–9.36500**, apply the measured
  BR seat shift `(−0.100,−0.020)` before measuring to the P1 socket
  centre `(147.900,10.528)`. The radius is **1.24574 → 1.22570 mm**,
  at least **0.35926 mm inside** the allowed r = 1.605 mouth radius.
- The relevant white run is **lip/flange**, not cylinder or unattributed:
  **100%** of its length is inside the grown lip at each measured cross
  section. At the outer edge it is **Z 7.89454–8.22357**; in the inner
  segment, including the 9.940 P1 step, it is **Z 7.85802–8.22357**.
- The high pair is **a printed socket-wall edge**, not a belly overhang
  or the actual ceiling. As Y increases, the first packed P1 rises from
  Z **8.26017** to **8.50017**, **9.70017**, then **9.94017**. At
  Y = **9.36475**, the paired stock is an isolated-in-this-column slab
  **[9.94017,10.06017]** (0.120 mm); the next packed run begins at
  **11.86017**, and the frozen CAD cavity roof is **11.85631**. The
  extrapolated uncut belly here is only **8.06443**. At Y = **9.36525**
  the 9.940 slab disappears and the first packed solid is the actual
  roof at **11.86017**, outside the A14 local P1 pairing interval.
- Kit-20 and kit-21 P1 are byte-identical. Their BR installed shifts
  differ by **0.010 mm in Y**; once aligned, the local **9.70017** and
  **9.94017** wall steps coincide. The lip is not pointwise identical:
  at unit kit-21 Y **9.34425**, A14 compares kit-20 **9.33425**; the
  white underside is **7.89454** vs **7.85802**, a **0.03653 mm**
  difference. At Y **9.36475** the lip and host heights coincide to the
  shown precision.
- The full connected **R3 > 0.60** strip through the witness occupies the
  bounding box **X 147.130–148.444, Y 9.345–9.785** (1.314 × 0.440 mm in
  projection, not a solid rectangle). This includes the narrow branch
  curving around the socket; no part of the component touches the scan
  boundary. Sampling is **0.002 X × 0.001 Y**. The largest coarse
  distance-transform radius is **0.011 mm**. Refining the wide section
  at **0.001 X × 0.0005 Y**, and rechecking top centres at **0.00025 mm**,
  gives the largest sampled disc about **0.0110 mm radius / 0.0220 mm
  diameter**, centred near `(147.595,9.3555)`, with the first failing
  sample at about r **0.0110 mm** (`br-disc-refined.json`). This is a
  sampled estimate, not a continuous bound, and well short of the A14
  **0.050 mm** disc.
  The wall sub-strip whose *first* packed hit is Z 9.94017 is much
  narrower: the coarse connected trace containing the witness runs
  **X 147.658–147.686** at the sampled **Y 9.365** row.
- The aligned kit-20 component extends to **X 148.480**, not 148.444.
  The scans share **8,025** columns; **109** aligned columns are in
  the kit-20 component only. The common first-host heights are identical
  (**0.000 mm** max delta); the common lip underside differs by up to
  **0.12185 mm**. The 15 common samples of the narrow Z 9.94017 wall
  sub-strip do match in height on both parts. Thus the wall feature
  persists, but the complete over-cap strip is not identical.

Reproducer: from `n7/r1`, run the session Python on
`challenger-r3/full/br_strip.py` to generate `br-strip-and-c3.json`.

Kit-20 reference (`kit20-a14.json`): BR **FAIL**, 20 runs per phase over
0.020 mm, max refined span **0.0215 mm**, raw max **2.09556 mm**. BL
**PASS**, raw max **0.86139 mm**, max filtered run span **0.000 mm** on
the release grid. Neither hand has a stable over-cap disc, crossing, or
out-of-mouth missing host.

## Required controls

| A14 | Measured result on BR / BL | Discriminates? |
|---|---|---|
| C1, flange-only −0.40 | 441 / 441 replaced intervals; pristine max 0.39919 / 0.40007; stable max **0.79919 / 0.80007 mm**, **121 / 116** stable centres | **Yes** |
| C2, flange-only −0.80 | 441 / 441 replaced intervals; stable max **1.19919 / 1.20007 mm**, **121 / 121** stable centres; neither reads empty | **Yes** |
| C3, exact kit-19 pins | BR `(148.93,10.97)` is **0.670 mm** outside; BL `(149.03,-10.39)` is **0.090 mm** outside. When explicitly measured off-domain, **7 / 8** intervals classify as cylinder and **0 / 0** as flange/unattributed. This is not a valid cap negative. | **No** |
| C4, 0.30 unassigned pad | Outside every grown solid for **3,721 / 3,721** planted rays per hand in the local diagnostic. In the unchanged domain, **23 / 23** own-pad stable centres at **0.700 / 0.700 mm**. | **Yes** |
| C5, 0.00/0.22 | Refused with CLI exit **2**; exact hash and invocation in `c5.json`. | **Yes** |

Do not broaden the release domain or re-label a cylinder to force C3 to
reject. The binding configuration remains 0.30 / 1.00. A replacement C3
would need a ruled **in-domain** stock witness rather than the historical
coordinates. The width blocker would remain even with a valid replacement.
As a supplemental check, the entire frozen domain on kit-19 stock does
reject: 1,752/1,738 BR and 1,786/1,753 BL crossing columns on the two
grids. This is not a pass for the prescribed pin-specific C3.

**Measured replacement C3 (proposal, not substituted for the ruled C3):**
centre a 0.10 × 0.10 mm patch at body-unit `(147.09, ±9.85)`, wholly
inside the A14 domain, and replace only live flange intervals with the
same intervals 0.45 mm lower. Do not move the key, shoulder, host,
registration or CAD solids. All **441** XY columns per hand are in scope;
**439** per hand contain an eligible interval and are mutated. Pristine
max R3 is **0.39302 mm** on both hands; the replacement fails on
**40** erosion-stable centres per hand, with stable max **0.83861 mm**,
and no crossing or host-miss. This is a separate patch from C1/C2.

## What happened to the earlier outboard candidates?

`old-disc-exact-intervals.json` independently reproduces the original
**1,573/1,577 BR and 1,596/1,625 BL** first-pass candidate centres using
the original crop. It matches the old lowest interval bottom at every
centre with **0.000000 mm** difference before applying A14:

| Hand/phase | Prior candidates | A14 cylinder | A14 brace | Still unassigned | In the A14 lip-based XY domain |
|---|---:|---:|---:|---:|---:|
| BR 1 | 1,573 | 406 | 1,167 | 0 | 1,023 |
| BR 2 | 1,577 | 442 | 1,135 | 0 | 1,017 |
| BL 1 | 1,596 | 518 | 1,078 | 0 | 932 |
| BL 2 | 1,625 | 514 | 1,111 | 0 | 926 |

This accounts for **every** original first-pass centre, including the
previously reported 95/108 BR and 79/87 BL unresolved subset, without
relying on a reconstruction of that older conservative rejection mask.
The production interval census below is a different count and does
contain unattributed stock, all included in the flange predicate.

## Production and reference class census

These are interval counts; mouth is not an exclusive label.

| Packed P4 | Hand/phase | Flange | Cylinder | Tenon/fill | Brace | BTA | Unattributed | Mouth |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| kit-21 | BR 1 | 20,637 | 58,454 | 21,173 | 1,908 | 0 | 0 | 9,940 |
| kit-21 | BR 2 | 20,554 | 58,167 | 21,283 | 1,871 | 0 | 136 | 9,976 |
| kit-21 | BL 1 | 21,146 | 57,598 | 21,250 | 1,817 | 0 | 4 | 10,541 |
| kit-21 | BL 2 | 21,248 | 57,380 | 21,009 | 1,807 | 0 | 0 | 10,718 |
| kit-20 | BR 1 | 21,159 | 58,167 | 39,886 | 1,907 | 0 | 52 | 11,238 |
| kit-20 | BR 2 | 21,099 | 57,923 | 39,869 | 1,875 | 0 | 103 | 11,244 |
| kit-20 | BL 1 | 20,652 | 59,314 | 39,401 | 1,872 | 0 | 132 | 10,865 |
| kit-20 | BL 2 | 20,656 | 59,062 | 39,520 | 1,866 | 0 | 98 | 10,946 |
