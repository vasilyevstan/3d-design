#!/usr/bin/env python3
"""Append the A9 u9 / kit-19 section to report-N7.md (narrative + verbatim report-u9.md + view list)."""
import hashlib, os
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1"
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()
blend = R + "/views-u9/AirbusA380-N7.blend"
views = sorted(f for f in os.listdir(R + "/views-u9") if f.endswith(".png"))
txt = f"""

---

# N7 A9: u9 stand gear and kit-19. Supersedes kit-18 as the candidate

**Setup:**
- P1 is the N6 P1 fallback (TF5, identical to the published body). It is final for N7, because t1r2d failed A8.
- The table set is N6 fb4, unchanged.
- P2, P3 and P6 are frozen.

**Shipped from A9:**
- **V2:** the BLG seat flange hinged 22° outboard of |Y| 10.25. Deposited R3-P max is 0.5565 against the 0.60 cap.
- **V4:** the NLG steering collar (white ΔY 1.96) and the lamp bar (0.75 forward of the Ø1.50 cylinder).
- **All the §5 gate-method fixes.** Their reports are `u9/report-u9-methods.md` and `u9/methods/final/`.

**Reverted to u8-fb2 under A9 §7 and disclosed.** A member that is wrong but present is kept rather than traded for one that is missing.

| Member | Why it was reverted |
|---|---|
| V1 BR/BL BTA aft and WR/WL BTA | the Ø0.65 BTAs did not deposit in the P4 slice |
| V1 BR/BL drag brace aft | G-JOINT residual −0.063 against ±0.03 |
| V3 WR/WL drag brace | failed G-WIDTH even after the 0.125 end-gap fallback |
| V3 WR/WL side stay | its own-axis extension is 47.6° in print, over the 44° limit. The re-aim about the root is not ruled; that build is held in `u9/opt-stay-reaim` |
| V3 N-stand drag brace | the ruled extension passes 0.162 from the N doors, below the 0.30 minimum |

**Open finding for the lead (pre-existing, no gate covers it):** the u8-fb2 drag-brace end caps overlap the airframe CAD by about 0.18 mm into the wing and 0.12 mm into the belly, outside the G-JOINT window.

**Deposit gates on P4 (u9):** G-WIDTH (C04), G-COLOUR (shaft-normal), G-JOINT and yaw (seats.json with absolute_offset and deviation_from_design), deposited R3-P and the G-STAND sweep guard all PASS. All controls behave.

**P4:** 2h20m42s, 28.66 g, 59 changes, against the A9 caps of 2:35 / 31.0 g / 64.

**Kit-19:** 31:16:11, 419.68 g, 506 changes, 4 slots, against 36 h / 450 g / 4. KIT19 PASS, covering K-BYTES, B0, the fifth-slot mutant, K-PROJ and the reopened P4. The airframe project is byte-identical to kit-18's.

**Views (`views-u9/`):**
- 30 before/after boards (published N6 left, u9 right, same crop, print colours and grey) at the owner camera (`owner-cam*`, `owner-cam-world*`), z04 (`z04-main-world*`, canonical), r04 (`r04-full*`), stand side, and the BLG/WLG/NLG close-ups and side close-ups.
- The critic's u8-fb2 vs u9 diff boards are `diff-u8fb2-u9-{{blg,nlg}}-{{ams,grey}}.png`.
- `angles.json`: WLG +14.000, BLG +5.000; the controls fail.
- The stand units are placed by the u9 G-JOINT absolute_offset (N −0.025, W −0.005, B −0.075).

**Posed blend:** `views-u9/AirbusA380-N7.blend`, sha256 `{sha(blend)}`.

**Images:** {', '.join(views)}

## u9 builder report, verbatim (`u9/report-u9.md`)

"""
txt += open(R + "/u9/report-u9.md").read()
open(R + "/report-N7.md", "a").write(txt)
print("ok")
