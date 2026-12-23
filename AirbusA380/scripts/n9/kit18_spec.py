"""N7 kit-18 plate map: kit plate -> (source 3MF, source plate index, title). Shared by kit18_sliced.py and kit18_check.py.
P1 default = the published N6 P1 plate: the tail fallback n7/t1/handoff/N6-P1-TF5 STLs are byte-identical to the published
N6 P1 STLs (AirbusA380/stl/Fuselage-1..4.stl), so the published plate is used unchanged and B0 covers it.
--p1 PATH swaps in a sliced P1 project (its plate 1), e.g. n7/t1/handoff/t1r1-held/t1r1-sliced.3mf after a lead ruling.
P4 = the reopened re-slice of the N7 u8 fallback-2 stand set (n7/r1/plates/p4-r8-fb2/sliced.3mf), gated as a fixpoint
(kit-17 finding #4, c3_kit pattern). --six drops P7 (the N6 legs)."""
from pathlib import Path

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
K18 = R/"n7/r1/kit18"
PUB = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n8/t2/kit22/kit21.gcode.3mf")   # N8: kit-21 (N7 7edf4d4) copy   # published c50f00ab (B0)
PUB_SHA = "eee1ed3838b8cad8e969ad8cb7109ed5d66ef618ce6062be9f5858eabb910af7"
P1_DEFAULT = None                                    # None = published N6 P1 (= N6-P1-TF5)
T1R1_HELD = R/"n7/t1/handoff/t1r1-held/t1r1-sliced.3mf"
P4_SRC = R/"n7/r1/plates/p4-r8-fb2/sliced.3mf"     # G-WIDTH / G-JOINT / A1-A3 PASS on this slice
P4 = K18/"reslice/p4-reopened.3mf"                  # its reopened re-slice (kit P4)
P4_FIX = K18/"reslice/p4-fixpoint.3mf"              # re-slice of the reopened (fixpoint check)
P6 = R/"n7/r1/stand/run5/sliced.3mf"
P6_SHA = "50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a"


def plates(p1=P1_DEFAULT, six=False):     # N8 kit-22: kit-21 plates 2-7 unchanged, P1 swapped
    m = {n: (PUB, n, "P%d (kit-21)" % n) for n in range(1, 8)}
    if p1 is not None: m[1] = (Path(p1), 1, f"P1 body ({Path(p1).name}, --p1)")
    return m


def args(argv):
    p1, six, rest = P1_DEFAULT, False, []
    it = iter(argv)
    for a in it:
        if a == "--p1":
            p1 = Path(next(it))
        elif a == "--six":
            six = True
        else:
            rest.append(a)
    return (None if p1 is None else Path(p1)), six, rest
