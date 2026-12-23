"""N7 kit-21 plate map: kit plate -> (source 3MF, source plate index, title). Shared by kit21_sliced.py and kit21_check.py.
P1 default = the published N6 P1 plate: the tail fallback n7/t1/handoff/N6-P1-TF5 STLs are byte-identical to the published
N6 P1 STLs (AirbusA380/stl/Fuselage-1..4.stl), so the published plate is used unchanged and B0 covers it.
--p1 PATH swaps in a sliced P1 project (its plate 1), e.g. n7/t1/handoff/t1r1-held/t1r1-sliced.3mf after a lead ruling.
P4 = the reopened re-slice of the N7 u11b final stand set (n7/r1/u11b/p4/sliced.3mf, A9 fallbacks applied), gated as a fixpoint
(kit-17 finding #4, c3_kit pattern). --six drops P7 (the N6 legs)."""
from pathlib import Path

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
K21 = R/"n7/r1/u11b/kit21"
PUB = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.gcode.3mf")   # published c50f00ab (B0)
PUB_SHA = "c50f00abb43f641a4c9ec27e091e0240faa8a7b10b5c775ef53916909fc8c32c"
P1_DEFAULT = None                                    # None = published N6 P1 (= N6-P1-TF5)
T1R1_HELD = R/"n7/t1/handoff/t1r1-held/t1r1-sliced.3mf"
P4_SRC = R/"n7/r1/u11b/p4/sliced.3mf"     # G-WIDTH / G-JOINT / A1-A3 PASS on this slice
P4 = K21/"reslice/p4-reopened.3mf"                  # its reopened re-slice (kit P4)
P4_FIX = K21/"reslice/p4-fixpoint.3mf"              # re-slice of the reopened (fixpoint check)
P6 = R/"n7/r1/stand/run5/sliced.3mf"
P6_SHA = "50516a364845de32815d035f579fe501f403530ea4c3b2b778ad8bd06027626a"


def plates(p1=P1_DEFAULT, six=False):
    m = {1: (PUB, 1, "P1 body (published N6 P1 = tail fallback N6-P1-TF5)") if p1 is None else
            (Path(p1), 1, f"P1 body ({Path(p1).name}, --p1)"),
         2: (PUB, 2, "P2 flying surfaces (published)"),
         3: (PUB, 3, "P3 powerplants (published)"),
         4: (P4, 1, "P4 stand gear set (N7 u11b final u11b/p4, reopened re-slice)"),
         5: (PUB, 4, "P5 table set: N6 fb4 level and take-off bogies, nose wheels (published N6 P4)"),
         6: (P6, 1, "P6 stand 5 deg D5 and nose doors (run5)")}
    if not six:
        m[7] = (PUB, 5, "P7 table set: N6 gear legs (published N6 P5)")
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
