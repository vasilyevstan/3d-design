# C08 escalation: G-DIFF on s3c fails by the letter (builder, 24 Dec)

Status: s3c (fallback 1, saddle-cone root band 38° for 0.72 mm, then 42°) **passes** the C08 overhang reader and the full stand gate set.
G-DIFF ("s3c − s3a XOR confined to Z 54.08–pad top, ≤ 0.09 deep, peg and socket byte-identical") **FAILS** on two clauses.
I have not weakened the gate. Fallback 2 (full cone 40°) cannot cure this, because the cause is not the cone angle. Its own G-DIFF
reading is 0.3116 deep, which fails worse. I need a one-line ruling.

## Readings (all logs in `b10/c08/`)
| Item | Value |
|---|---|
| Inputs | s3a stand-world `bebe1c8f…`, s3c stand-world `66dab090…`; sliced plate_1 s3a `be52b0e4…`, s3c `58756169…` |
| Pad top used | 61.08 (cone end = `--onpeg-z`). The ruling does not define "pad top"; please confirm. |
| Main XOR piece | 7.321 mm³ over Z 53.695–61.222; max depth normal to the surface **0.0763** (≤ 0.09 OK) |
| Out of band, below 54.08 | c−a 0.035 mm³, depth ≤ 0.040; a−c 0.023 mm³, depth ≤ 0.036 |
| Out of band, above 61.08 | c−a 8e-5 mm³, depth ≤ 0.043; a−c 2.7e-6 mm³, depth ≤ 0.004 |
| Peg/socket triangles above 61.08 | **not byte-identical** (re-tessellation) |
| Deposited, Z > 61.22 (72 layers) | bead-union XOR max **0.0255 mm²**/layer (Z 68.48); 1 layer > 0.01 mm² |
| Deposited, Z < 54.08 (449 layers) | bead-union XOR max 0.092 mm² (Z 53.96); 3 layers > 0.01 mm² |
| Functional peg readings, s3c vs s3a | PEG-FIT play/side X 0.186, Y 0.195 (identical); S-YAW ψ +0.162/−0.098 (identical), seated slack +0.0148 vs +0.0149; S-AXIS identical |
| Control ctl-cone40 | depth 0.3116, out of band → FAIL, NEGATIVE CONTROL OK |

Cause: the builder's `--hull-fix` and `--fill-slivers` passes re-tessellate the whole solid after the cone change. The cone stations
are also extruded ±0.005, and hull-fix adds wedges, so the main piece reaches 61.222. The out-of-band differences are
tessellation slivers ≤ 0.043 mm deep and ≤ 0.035 mm³. They are not shape changes.

## Options for the lead (builder recommends A)
- **A.** Hold the gate as written for the band (≤ 0.09 deep), and define the out-of-band clause numerically: XOR outside Z 54.08–61.08
  must be ≤ 0.05 mm deep and ≤ 0.05 mm³ total. The peg/socket clause becomes "deposited peg/socket layers bead-union XOR ≤ 0.03 mm²
  per layer, with PEG-FIT, S-YAW and S-AXIS readings equal to s3a within 0.001". s3c passes at 0.043 / 0.035 / 0.0255. ctl-cone40
  still fails at 0.3116 deep. I would add a further control, s3a with the peg ribs +0.02, which must fail the peg clause.
- **B.** Order a graft build: take the s3a mesh byte-for-byte outside Z 54.08–61.08 and splice in only the new band. This is a new
  build path and needs about 45 min plus a full re-slice and gate set.
- **C.** Keep s3a. It fails S-PRINT at 45.56° on the reconciled reader, so it cannot ship as is.

Release candidate stand until ruled: **s3c** (S-PRINT PASS 42.98°; full set PASS), with G-DIFF marked "FAIL by letter, escalated".
