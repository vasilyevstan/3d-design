#!/usr/bin/env python3
"""Append the A6 note R3 re-run section to report-N7.md."""
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1"
log = open(R + "/r3-a6b-u8-fb2.log").read()
txt = f"""

## J. A6 note R3: re-run with the binding as-seated read (no geometry change)

The lead ruled that the as-seated read binds. It includes the measured G-JOINT seat residual on top of the removed δ. The B cap is corrected to 0.64; N and W stay at 0.60.

- **Script:** `src/scripts/n7_a6_r3b.py`, a copy of `n7_a6_r3.py` with the read changed to skin − (seated underside + measured residual) and the B cap set to 0.64.
- **Log:** `r3-a6b-u8-fb2.log`, sha256 `4686b8631a93e26c747d2d3bdb275f30ceee5484c53fd2d5c4639e3290fc6f21`, exit **0**.
- **Control:** u7 BR-stand, read the same way, gives 0.660. The ruling note quoted 0.659; the gap is rounding of the u7 δ (−0.0392) and residual (−0.0442). It FAILS the 0.64 cap, so NEGATIVE CONTROL OK.
- **Supersedes:** the R3 line in §B. B now reads **0.638 against the 0.64 cap: PASS**.
- **README disclosure, replacing "B collar read 0.615 against cap 0.62" in §D:** "BLG seat collar 0.64 mm (160 mm real) below the belly skin."

```
{log}```
"""
open(R + "/report-N7.md", "a").write(txt)
print("ok")
