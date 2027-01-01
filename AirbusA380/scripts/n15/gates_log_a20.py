#!/usr/bin/env python3
"""N15 F14 gates.log: every gate line of the delivered candidate, grouped by acceptance item A1..A13, each gate followed by
its controls. Lines are copied verbatim from the evidence logs (one SOURCE line with the SHA-256 per log). A control is
attached to the gate it names after its verdict marker (reslice/plant/CAD controls: "...: G-EYE deposited -> ..."), else by
the explicit name map below, else to the last gate line before it in the same log (scripts that print each control right
after its gate). Lines marked superseded or retired by the ruling are kept and labelled, never dropped. A BROKEN control or
a FAIL gate is reported in the summary at the end.
usage: gates_log_a20.py BUILD --out gates.log
A20.9 (final accept): F12-THIN, F12-ENGRAVE and F12 on lay_v02b and the A20-IDENT site diff are tagged
[FAIL AS WRITTEN (A20.9, disclosed)]; header verdict ACCEPT. No source, reader or gate changed.
A20 port of gates_log_a19.py (SPEC only): G1 = gear/run8/lay_v02b (run_v02b: Amendment 20 seat relief v 0.15 / c 0.18 on the 4 main
leg whites + W tenon dy -0.059, the A20.6(2) build shipped under stop rule 16); G-G1-LOCAL[A20] FAILs, so the whole A19.3 deposited G1
set reran on lay_v02b; kit = kit/a20; new item A20 (G-SEAT-RELIEF, G-SEAT-HEIGHT CAD/dep, G-TRANSFER-A20, G-SOCKET-SEAT-A20,
G-G1-LOCAL[A20], A20-IDENT, F13[A20]); A6 reads the v02b seat_mains logs; lay_v01 / run_v01 readings that A20 replaces are kept and
tagged SUPERSEDED; the stand chain is carried by G-TRANSFER (A19) and G-TRANSFER-A20. The A19 docstring follows.
A19 port of gates_log_a18.py (SPEC only): G1 = gear/run7/lay_v01 (run_v01, the A19 V01 stop-land trim; the A19.3 FAIL branch reran the
whole deposited G1 set), kit = kit/a19 (sha 8646d0d4), new item A19 (G-LAND-V, G-TRANSFER, G-G1-LOCAL, A19-IDENT, G-IDENT zone diff,
D02); the stand chain on run_c994 is carried by G-TRANSFER; lay_c / run_c994 / m4/run5 readings that A19 replaces are kept and tagged
SUPERSEDED. The A18 docstring follows.
A18 port of gates_log.py (SPEC only, plus CHECK ... MISSES and tagged CHECK FAIL AS WRITTEN): P1F = 1Rb, kit = kit/a18, item A14 = the
Amendment 13-18 belly-finish lines (finish/a18/a14-gates.log); c994 P1F readings kept and tagged SUPERSEDED."""
import re, sys, hashlib, argparse
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("build"); ap.add_argument("--out", required=True); a = ap.parse_args()
B = Path(a.build).resolve()
L5 = "gear/run5/lay_a3/"; R5 = "gear/run5/"
L = "gear/run8/lay_v02b/"; R = "gear/run8/run_v02b/"; L7 = "gear/run7/lay_v01/"; R7 = "gear/run7/run_v01/"; L6 = "gear/run6/lay_c/"; R6 = "gear/run6/run_c994/"; S6 = "gear/run6/stand/"; KC = "kit/a20/"; G8 = "gear/run8/"
CADCTL = R5 + "run_a3_cadctl/gates_cad.log"
CADCTL_LAB = ("CAD controls (reader proofs): read with gates_cad.py sha a16c2d71; its successors d3381489 (Amendment 12: wstrut_gate and the A12.2 control harness) and be039a5c (Amendment 19.3: the sampled F4 reader) "
              "do not change the joint, station or rim readers, so these readings stand; planted on the run_a3 build (B legs, trucks and N lengths identical to run_c994; A9 items R1-R4 are gated in A12)")
JOINT = r"G-(EYE|RETAIN|STRAP|PIN|SWING|STOCK|FIRST|COMP|STOP-AIR|SAG|CATCH|FIRST-CAD|OVER)\b"
TRANSFER = "carried over from run_c994 by GATE G-TRANSFER PASS (A19.3 (ii): A19 only removes alloy above the stop lands; stop angles within +-0.004 deg, mass -0.0405 g; item A19) and to run_v02b by GATE G-TRANSFER-A20 PASS (A20.4: only the 8 main-leg whites differ, removal only inside the seat boxes; F4 angles = v01; dmass -0.00270 g; item A20)"
PLANTS = L + "controls-gear-plants-strap_loop_strap_slot_eye_loop_pin_drop_land_plant_pin_plant_crown_slot_sag_island_sag_tail_rule1_foot_seam_mono_fused_dab056_dab_zigzag_dab_out_n_clip_n_unback.log"
SUP18 = "SUPERSEDED by Amendments 13/18 (c994 P1F read; the shipped P1F is 1Rb: the frozen D7 / drift / A11 read on 1Rb is in A14.4)"
A6T = [  # A6 on lay_v02b (A20): the four-side SEAT test is replaced on B by the A20.3 datum (G-SOCKET-SEAT-A20, item A20); W SEAT is report-only
    (r"GATE G-SOCKET-SEAT (BR|BL) FAIL", "FAIL AS WRITTEN (A20.3): on B the four-side quadrant test is replaced by the A20.3 datum, read as G-SOCKET-SEAT-A20 in item A20 (disclosed FAIL there, A20.6(4))"),
    (r"GATE G-SOCKET-SEAT (WR|WL) ", "INFO: W SEAT is reported, not binding (A20.3; W height binds through G-SEAT-HEIGHT, item A20)"),
]
A6T7 = [(r".", "SUPERSEDED by Amendment 20 (run_v01 legs did not seat: shoulder stop 0.35-0.49 below the land; A6 re-read on lay_v02b above)")]
A209 = "FAIL AS WRITTEN (A20.9, disclosed)"   # A20.9.4(2): the exact tag on F12-THIN / F12-ENGRAVE / F12 (lay_v02b) and the A20-IDENT site diff
A20T = [
    (r"GATE G-SEAT-HEIGHT\[dep\] (WR|WL) FAIL", "FAIL AS WRITTEN (A20.6(5) stop rule 16, A6 DISCLOSED-FAIL): the W tread top course prints 0.035 below the land (0.12 layer grid; land print z 19.675 vs course top 19.64); W floats (F3), no further build"),
    (r"GATE G-SOCKET-SEAT-A20 (BR|BL) FAIL", "FAIL AS WRITTEN (A20.6(4), disclosed with the patch map gear/run8/a208/patch/b-patch-map.png, A20.8 C12 reader): plane on the land, G-SEAT-HEIGHT PASS, contact aft + inboard only (BR 0.1012 / BL 0.0956 mm2), fore 0 with min gap +0.0588, outboard 0 reported; F3 rests on the height"),
    (r"GATE G-G1-LOCAL\[A20\] FAIL", "FAIL AS WRITTEN (A20.4 FAIL branch): the whole A19.3 deposited G1 set reran on lay_v02b (items A1, A4, A5, A7, A12, A13 read lay_v02b; A19 deposited reads re-read below)"),
    (r"CHECK A20-IDENT FAIL", A209),
]
SUP20 = "SUPERSEDED by Amendment 20 (G1 = gear/run8/lay_v02b from run_v02b; the A20.4 FAIL branch re-read is in the same item)"
SUP20S2 = "SUPERSEDED by A20.6(2) (the step-1 build v 0.10 / c 0.12: B INSERT air 0.0066 / 0.0057 with the first approach off the land ring; rebuilt once at v 0.15 / c 0.18 = run_v02b)"
_ks = B / "kit/a20/kit-n15.sha256"
KITSHA = _ks.read_text().split()[0] if _ks.exists() else "PENDING-kit/a20"
SUP19 = "SUPERSEDED by Amendment 19 (G1 = gear/run7/lay_v01 from run_v01; the A19.3 FAIL branch re-read is below)"
T14 = [  # Amendment 13-18 dispositions: a tagged FAIL is reported as FAIL AS WRITTEN with the ruling that carries it
    (r"GATE G-LOCAL-1Rb\S* FAIL", "FAIL AS WRITTEN (A18.3 (1)): nothing carries from 1R; the A18.3 binding set is re-read on 1Rb in this item"),
    (r"GATE G-FINISH \(3\)", "FAIL AS WRITTEN (A16.1): keel N45 43/40 FAIL-dispositioned by the measured A16.1 bounds (GATE A16.1 lines)"),
    (r"GATE G-CRADLE \(1\) gap \[PB-N15 K2\]", "FAIL AS WRITTEN (A17.3): K2 accepted (0 off inside the A13.4 region; 30 off at gap 0.24 outside it); carried to PB-b by G-PB-b-IDENT"),
    (r"GATE G-CRADLE \(1\) gap", "FAIL AS WRITTEN (A15.4 / A16.2): clause 1 FAIL-dispositioned by the measured D(0)-(iii) (GATE A15.4-D lines)"),
    (r"GATE A16\.1 keel N45 43/40 disposition .*: FAIL-dispositioned \(accepted", "FAIL AS WRITTEN (A16.1): the ruled FAIL-dispositioned verdict; its measured bounds are GATE A16.1 (1) and (2), which must PASS"),
    (r"GATE A15\.4-D G-CRADLE \(1\) clause 1 disposition .*: FAIL-dispositioned \(accepted", "FAIL AS WRITTEN (A15.4 / A16.2): the ruled FAIL-dispositioned verdict; its measured conditions are the GATE A15.4-D D(0), A16.2 D(i) and D(ii) lines, which must PASS"),
    (r"GATE A15\.4-D D\(i\) rim \(slope", "SUPERSEDED by A16.2 (the A15 rim bound sup >= 0.35; the A16.2 rear-rim bound sup >= 0.335 binds in GATE A15.4-D A16.2 D(i) rim)"),
    (r"GATE G-PB-IDENT", "FAIL AS WRITTEN (A16.3): G-PB-IDENT stays FAIL and is disclosed; G-PB-BACK replaces it"),
    (r"GATE G-DRIFT-SKIN FAIL", "FAIL AS WRITTEN (A17.1 / A18.3): the raw frozen read; the binding reading with the D-BRIM disposition is GATE G-DRIFT-SKIN-DBRIM"),
    (r"GATE G-DRIFT-INT FAIL", "FAIL AS WRITTEN (A18.3, disclosed): (1) bridges and (3) flow; binding (2) density and (4) containment are read in the same line"),
    (r"GATE G-SUP FAIL", "FAIL AS WRITTEN (A18.3, disclosed): (2) coverage and (4) material; binding (1) settings and (3) no new scars are read in the same line"),
    (r"GATE G-DRIFT FAIL", "FAIL AS WRITTEN (A18.3, disclosed): the combined A6.4 verdict of the three gates above"),
    (r"CHECK (D7-CONDITION|D7-DISPO|A7.2-DISPO|R-D3-LEAD)", "FAIL AS WRITTEN (A18.3, disclosed): D7 support E outside Omega(+)3.0, D5 z 3.80, D6 sflow, off-list rows, R-D3-LEAD"),
    (r"CHECK C-SPLIT", "INFO: C-SPLIT as coded (A18.3 disclosure: the split road is counted twice; verdict and max H unchanged)"),
    (r"CONTROL C-D3 ", "RETIRED by Amendment 11 (C-D3 replaced by C-D3-B / -F-AREA / -F-SEG / -Z)"),
    (r"CONTROL C-D7-OUT PASSES", "SUPERSEDED by A17.5 (the named A15.4 z 0.20 D6 site has no plant; the adopted run rule reads C-D7-OUT below)"),
    (r"CONTROL C-(D3-F-AREA|D3-F-SEG|D5-III-C|D5) PASSES", "DISCLOSED BROKEN (A18.3): the rows tied to this control are unproven FAILs, not re-sited"),
]
AW = "FAIL AS WRITTEN (A7.2): accepted only via the closed list D1-D6; CHECK A7.2-DISPO-A11 PASS in kit/a11-dispo.log"
IDENT20 = "FAIL AS WRITTEN (A19-IDENT + G-TRANSFER-A20 (1)): the differing STLs are exactly the A19 alloy trucks and the 8 A20 main-leg whites (GATE A19-IDENT PASS, item A19; GATE G-TRANSFER-A20(1) PASS, item A20)"
IDENT19 = "FAIL AS WRITTEN (A19-IDENT): the differing STLs are exactly the A19 alloy trucks (GATE A19-IDENT PASS and G-TRANSFER (i), item A19)"
# (A item, title, [(log, include regex on the line or None, label or None[, [(line regex, tag), ...]])])
# a tagged line is printed with its tag and counted as INFO/retired/superseded/as-written, never as a binding FAIL or OK.
SPEC = [
    ("A1", "F1 joint (binds on G1 only; Amendment 5). Candidate G1 = gear/run8/lay_v02b (run_v02b: Amendment 20 seat relief on run_v01, the Amendment 19 stop-land trim of run_c994)", [
        (L + "paths-gear.log", r"GATE " + JOINT, "paths_gear full read on lay_v02b (A20.4 FAIL branch of G-G1-LOCAL[A20]: the whole A19.3 deposited set reran, reader unchanged; paths_gear.py sha fd1ba161, gear_a2.py sha 9f774673)"),
        (L + "catch-A20.log", None, "A8.1 G-CATCH on lay_v02b (catch_a5.py sha a3fa8ead): A3.4 controls re-sliced on run_v02b; A8.2/A9.1 plants (with C-POCKET-BITE-W) built by rule at lay_v02b's WL pocket"),
        (R + "gates_cad.log", r"GATE " + JOINT + r"|CONTROL C-STRAP-CAP", "CAD gates on run_v02b (gates_cad.py sha be039a5c)"),
        (CADCTL, r"CONTROL C-(eye_|strap|pin_|through_axle|tyre_lift)", CADCTL_LAB),
        (L + "controls-gear-reslice.log", r"(G-(EYE|RETAIN|STRAP|PIN|SWING|STOCK|FIRST|COMP|STOP-AIR|SAG|CATCH|FIRST-CAD)) deposited", "reslice controls built on run_v02b and read against lay_v02b (controls_gear.py sha 35a042b5; C-stock_short / C-stock130 are read with the A8.1 datum in catch-A20.log)"),
        (PLANTS, r"C-(STRAP|EYE|PIN|LAND|PIN-ZONE|CROWN|SAG|RULE1|SEAM|MONO|DAB|N-RULE1)", "plant controls on lay_v02b, including the A4.1 / A4.2 N plants (C-MONO-FUSED reads G-COMP on PJ: INFO, PJ archived); the retired G-IDENT plants (Amendment 5) are not rerun, as on lay_c"),
    ]),
    ("A2", "F2 length and stand (G-STAND-SET with N15 gear; stand chain on run_c994, carried by G-TRANSFER)", [
        (R6 + "assembly.log", r"G-(DROP|NACELLE|CHROME|DAYLIGHT)|C-F2", "assembly on run_c994, " + TRANSFER),
        (R + "gates_cad.log", r"GATE G-CHROME", "CAD G-CHROME on run_v02b"),
        ("gear/run6/f2-verdict-diff.log", None, "A12.3: f2 verdicts on lay_c, f2_gates.py 6540fb17 -> 49f0fb32 (G-CHROME parse fix: gates_cad.json booleans are the strings True/False)"),
        ("gear/run6/f2-gates.log", None, "f2_gates.py sha 49f0fb32 (A12.3 parse fix); rerun byte-identical in A19 (sha 06311c14, d02/). G-DAYLIGHT (B rear tyre): the run5 Blender projector read; B STLs of run_c994 are sha-identical to run_a3. C-N12-LENGTHS G-CHROME on gear/run6/ctl_n12len"),
        ("d02/f2-gates-d02.log", None, "A19.5 D02: G-DAYLIGHT re-read on the N14 owner camera (the airframe-only refit FAILs G-FIT-PROV; item A19)"),
        (S6 + "world-dep/world.log", None, "stand world, deposited N15 gear (run_c994; " + TRANSFER + "); controls alt310 / hang040 rebuilt on the run_c994 args"),
        (S6 + "glift-dep/glift.log", None, "G-LIFT, deposited N15 gear (run_c994; " + TRANSFER + ")"),
        (S6 + "world-cad/world.log", None, "stand world, CAD N15 gear (run_c994; " + TRANSFER + ")"),
        (S6 + "glift-cad/glift.log", None, "G-LIFT, CAD N15 gear (run_c994; " + TRANSFER + ")"),
        (S6 + "ts/tailstrike-dep.log", None, "G-TAILSTRIKE (N15 port of the N12 reader), deposited gear (run_c994; " + TRANSFER + ")"),
        (S6 + "ts/tailstrike-cad.log", None, "G-TAILSTRIKE, CAD gear (run_c994; " + TRANSFER + ")"),
        (R5 + "stand/ts/tailstrike-calib.log", None, "G-TAILSTRIKE reader calibration on the N12 kit gear (reader unchanged)"),
    ]),
    ("A3", "F3 stance", [(R6 + "assembly.log", r"G-(STANCE|REACT|FOREAFT)|C-F3|C-STANCE", "assembly on run_c994, " + TRANSFER)]),
    ("A4", "F4 stops (Amendment 19: G-LAND-V and G-TRANSFER in item A19; Amendment 20: G-TRANSFER-A20 (2) F4 angles = v01 and G-LAND-V-DEP on lay_v02b in item A20)", [
        (R + "gates_cad.log", r"GATE G-(HANG|TABLE-CLEAR|RETURN)\b|CONTROL C-RETURN-BALANCED", "CAD gates on run_v02b (gates_cad.py be039a5c: the A19.3 sampled F4 reader, |v| <= 0.80, reproduces the c994 angles)"),
        ("gear/run7/run_v01_f4ctl/gates_cad.log", r"^CONTROL C-(planted_stop|table_contact|no_hang_land)", "A19.3: F4 controls planted on the run_v01 args and read with be039a5c (only the CONTROL lines: the gate lines of this log are the control build's); reader proofs, unchanged by A20 (run_v02b trucks, stops and lands are sha-identical to run_v01, G-TRANSFER-A20 (1))"),
        (CADCTL, r"CONTROL C-(planted_stop|table_contact|no_hang_land|RETURN)", CADCTL_LAB, [(r".", "SUPERSEDED by Amendment 19 (F4 reader be039a5c; these controls are re-read on run_v01 above)")]),
        (L + "paths-gear.log", r"GATE G-STOP-AIR\[G1\]", None)]),
    ("A5", "F5 nose", [(R + "gates_cad.log", r"GATE G-STATION", "CAD gates on run_v02b"),
                       (CADCTL, r"CONTROL C-(nose_x2520|raked)", CADCTL_LAB),
                       ("p1f/nose1-c994/nose-gates.log", None, "F5 insertion and the receiver gates with the run_c994 N (lamp hull R2, door fill R3); the run_v01 and run_v02b N are sha-identical (G-TRANSFER (i), G-TRANSFER-A20 (1))"),
                       (L + "paths-gear.log", r"GATE G-FIRST\[G1\] N ", None),
                       (L + "g-taxi.log", None, "A5 taxi-light gate on the lay_v02b G1 deposit (g_taxi.py sha 8fd515d3)")]),
    ("A6", "F6 seats and tracks (Amendment 20: SEAT per A20.3 - B by the datum G-SOCKET-SEAT-A20 and N four-side; W SEAT reported, W height binds by G-SEAT-HEIGHT; item A20)", [
        (G8 + "a208/seat/seat-mains.log", None, "A20.8 C13: seat_mains on the shipped G1 lay_v02b / run_v02b, all 5 units, run through bind_inputs.py (seat-mains-bound.json binds G1 8cd07839, plate_1.gcode 10aee997, layout, build, hosts, reader 51a7c7ab; rows identical to the seat_b a/b runs)", A6T),
        (G8 + "seat_b/a/seat-mains.log", None, "seat_mains on the shipped G1, lay_v02b / run_v02b, --units WR,WL,N (seat_mains.py sha 51a7c7ab, the 19:45 perf fix; B/N host p1f/m-padp fore-white object sha-identical to the 1Rb P1F source; W hosts the N12 kit Wing-R/-L, as in A20.2)", [(r".", "SUPERSEDED by the A20.8 C13 bound re-run gear/run8/a208/seat (same script and args, all 5 units in one run; the sorted GATE / CONTROL lines are identical)")]),
        (G8 + "seat_b/b/seat-mains.log", None, "seat_mains, same script and args, --units BR,BL (two complete runs for time; the P1F host is loaded in both)", [(r".", "SUPERSEDED by the A20.8 C13 bound re-run gear/run8/a208/seat (same script and args, all 5 units in one run; the sorted GATE / CONTROL lines are identical)")]),
        (R6 + "assembly.log", r"G-TRACK|C-TRACK", "assembly on run_c994, " + TRANSFER),
        ("gear/run7/seat/a/seat-mains.log", None, "seat_mains on lay_v01 / run_v01 --units WR,WL,N (the A6 FAIL read that Amendment 20 rules on)", A6T7),
        ("gear/run7/seat/b/seat-mains.log", None, "seat_mains on lay_v01 / run_v01 --units BR,BL", A6T7),
        (G8 + "seat/a/seat-mains.log", None, "seat_mains on the A20 step-1 build lay_v02 / run_v02 --units WR,WL,N", [(r".", SUP20S2)]),
        (G8 + "seat/b/seat-mains.log", None, "seat_mains on lay_v02 / run_v02 --units BR,BL", [(r".", SUP20S2)])]),
    ("A7", "F7 colours, wheels, plates (A7 drops G-IDENT and the PJ budget; Amendment 5)", [
        (L + "paths-gear.log", r"GATE G-(COLOUR|RIM)\[G1\]", None),
        (R + "gates_cad.log", r"GATE G-RIM", "CAD G-RIM is INFO (rim compensation)", [(r"GATE G-RIM", "INFO: CAD G-RIM (A2.3 rim compensation)")]),
        (CADCTL, r"CONTROL C-(dishless|flush325)", CADCTL_LAB),
        (L + "controls-gear-reslice.log", r"G-(RIM|COLOUR) deposited", None),
        (L + "g-source.log", None, "G-SOURCE on lay_v02b G1 (replaces G-PJ-SOURCE; shifted-STL control runs against G1; staged to gear/run8/publish-a20)"),
        (KC + "budget-n15.log", r"F13-G1", None),
        (L + "paths-gear.log", r"GATE G-(IDENT|PJ-SOURCE)", None,
         [(r"GATE G-IDENT", "RETIRED FROM A7 by Amendment 5 (stays FAIL as recorded; PJ-A15 does not prove G1's joint; A19 zone diff in item A19, A20 zone diff in item A20)"),
          (r"GATE G-PJ-SOURCE", "RETIRED FROM A7 by Amendment 5 (PJ-A15 archived)")]),
        (L + "controls-gear-reslice.log", r"G-IDENT deposited", "retired controls (G-IDENT)", [(r"CONTROL", "RETIRED by Amendment 5 (G-IDENT controls)")]),
    ]),
    ("A8", "F8 spar mouths (P1F = 1Rb, Amendment 18)", [
        ("p1f/gmouth/padp2/mouth-gates.log", None, "c994 P1F read", [(r".", "SUPERSEDED by Amendments 13/18 (c994 P1F; the shipped P1F is 1Rb, read below)")]),
        ("finish/a18/p1f/mouth/mouth-gates.log", None, "G-MOUTH / G-SPAR-CLEAR on P1F 1Rb (p1f/a17-slice/fore.gcode.3mf, p1f_mouth_gates.py --controls)")]),
    ("A9", "F9 near-bed (P1F = 1Rb; F9 judges aircraft roads only, Amendment 18.2)", [
        ("kit/paths-a380.log", r"NEARBED|C-NB-(ROAD|SPLIT)", "c994 P1F read", [(r".", "SUPERSEDED by Amendment 18 (c994 P1F; F9 re-read on 1Rb with the A18.2 scope below)")]),
        ("kit/paths-a380-z056.log", None, "C-NB-Z0.56 as written on c994", [(r".", "SUPERSEDED by Amendment 18 (c994 P1F; 1Rb reading below)")]),
        ("kit/z056twin/C-NB-Z0.56.log", None, "A8 C-NB-Z0.56 on c994", [(r".", "SUPERSEDED by Amendment 18 (c994 P1F twin; the 1Rb twin below)")]),
        ("finish/a18/f9-1Rb.log", None, "A18.2 scoped F9 on 1Rb (paths_a380.py 59120c894134, --f9-scope air) with the binding sanity count"),
        ("finish/a18/paths-a380-nearbed-1Rb.log", None, "paths_a380 --nearbed-only on 1Rb vs N12 with the F9 controls (C-NB-Z0.56 as written stays BROKEN; A8 accepts the 6.0 plant plus the 2.0 twin through the drift reader)",
         [(r"C-NB-Z0.56 PASSES", "SUPERSEDED by Amendment 8 (C-NB-Z0.56: the 6.0 plant is accepted plus the 2.0 twin through the drift reader, below)")]),
        ("finish/a18/c-f9-scope-air.log", None, "A18.2 C-F9-SCOPE-AIR"), ("finish/a18/c-f9-scope-all.log", None, "A18.2 C-F9-SCOPE-ALL (reproduces the disclosed chain-607 cradle tail 2.234)"),
        ("finish/a18/c-nb-1r-scoped.log", None, "A17 C-NB-1R, scoped F9 on 1R"), ("finish/a18/c-brim-keel-scoped.log", None, "A17 C-BRIM-KEEL, scoped F9 on the 1Rb plant"),
        ("finish/a17/brimkeel.log", r"\[1Rb\]|C-BRIM-KEEL", "A17.1 G-BRIM-KEEL on 1Rb (the 1R lines are the A17 diagnosis, not the shipped slice)"),
        ("finish/a18/dbrim/C-NB-Z0.56-L2/dbrim.log", r"^CONTROL", "A8 C-NB-Z0.56 2.0 twin on 1Rb through the frozen drift reader (--zmax 0.68), every failing skin row recorded")]),
    ("A10", "F10 projects (NOT ACCEPTED: the isolated GUI witness is blocked, macOS UI scripting disabled; A19.6 D01: published with an owner open-and-check step)", [
        ("m4/run3/editable.log", None, "F10 projects with G1 = lay_c, P1F c994", [(r".", "SUPERSEDED by Amendment 18 (P1F = 1Rb; m4/run5)")]),
        ("m4/run4/editable.log", None, "F10 projects with P1F = 1R (A13)", [(r".", "SUPERSEDED by Amendment 18 (P1F = 1Rb; m4/run5)")]),
        ("m4/run5/editable.log", None, "F10 projects with G1 = lay_c and P1F = 1Rb", [(r".", "SUPERSEDED by Amendment 19 (G1 = lay_v01; m4/run6)")]),
        ("m4/run6/editable.log", None, "F10 projects with G1 = lay_v01 and P1F = 1Rb", [(r".", "SUPERSEDED by Amendment 20 (G1 = lay_v02b; m4/run7)")]),
        ("m4/run7/editable.log", None, "F10 projects regenerated with G1 = lay_v02b and P1F = 1Rb (editable_a380.py 4d1a3760: 72f7dbf6 plus the N15_G1 override)")]),
    ("A11", "F11 strut, docs, drift", [
        (R6 + "gates_cad.log.pre-A12", r"GATE G-WSTRUT", "CAD gates on run_c994 with gates_cad.py a16c2d71 (rod-only datum, as written)",
         [(r"GATE G-WSTRUT", "SUPERSEDED by Amendment 12 (DISPUTE-14: the band was the gland collar 7.55-7.95 plus the R4 stay-crotch web stations 9.95-11.35; A12.1 excludes the pinned R4 envelope with the rod; the as-written band is INFO in the A12 line below)")]),
        (R6 + "gates_cad.log", r"GATE G-WSTRUT|CONTROL C-(ligament032|spindle_gap|n12_slab|WSTRUT-K)", "Amendment 12 read on run_c994 (gates_cad.py sha d3381489)", [(r".", SUP19)]),
        (R7 + "gates_cad.log", r"GATE G-WSTRUT|CONTROL C-(ligament032|spindle_gap|n12_slab|WSTRUT-K)", "A19.3 FAIL branch: G-WSTRUT on run_v01", [(r".", SUP20)]),
        (R + "gates_cad.log", r"GATE G-WSTRUT|CONTROL C-(ligament032|spindle_gap|n12_slab|WSTRUT-K)", "A20.4 FAIL branch: G-WSTRUT on run_v02b (gates_cad.py be039a5c, wstrut_gate unchanged from d3381489; the WR strut/stay STLs are sha-identical to run_v01 and the A20 relief is at the socket tread, Z >= 17.09, above the R4 band): pinned R4 envelope (9.94-11.60, r 1.05, rod 0.525), the as-ruled build.json assertion, K1-K7 planted on run_v02b WR and the three F11.1 controls rebuilt on the run_v02b args"),
        (CADCTL, r"CONTROL C-(ligament032|spindle_gap|n12_slab)", CADCTL_LAB, [(r".", "SUPERSEDED by Amendment 12 (read with the rod-only gate a16c2d71 on run_a3; re-read on run_v01 above)")]),
        (R6 + "a12-check.log", None, "A12 stop rule 10 on run_c994 (no rebuild or re-slice; the strut is sha-identical on run_v01)"),
        ("publish/stage-n15-a20.log", None, "A20 staging (stage_n15_a20.py): kit sha, G-BLEND-STAGE, manifest and links gates with their controls (C-KIT-A19 added)"),
        ("publish/post-publish-n15.log", None, "publish (conductor 22:15): retire list publish/retire-n15.txt and the simulated post-publish tree (HEAD - retire + staged): tree, links, Files list and SHA256SUMS gates with their controls (post_publish_n15.py)"),
        ("publish/printset-n15.log", None, "publish (conductor 22:15): G-PRINTSET-N15 on the simulated post-publish stl/ (printset_n15.py: every kit plate slot's STLs == its source project's printed parts)"),
        ("blend/p1f-1Rb/p1f-src.log", None, "N15 display blend input: the 1Rb P1F aircraft parts without the belly cradle (p1f_body_1rb.py)"),
        ("blend/run1/gate-blend-v2.log", None, "N15 display blend run1 (rejected) under the run2 gate set", [(r".", "SUPERSEDED by blend/run2 (run1 raised the repo table camera from its stale stored identity matrix; its table-side render looked up from Z 1.8; G-BLEND-SET and the new G-CAM-FRAME FAIL on it as they must)")]),
        ("blend/run2/gate-blend.log", None, "N15 display blend run2 sha 515b36dc (A19 gear run_v01)", [(r".", "SUPERSEDED by blend/run3 (Amendment 20: the display blend is rebuilt with the run_v02b legs, conductor 20:10)")]),
        ("blend/run2/ctl-default-scene.log", None, "run2 C-DEFAULT-SCENE", [(r".", "SUPERSEDED by blend/run3")]),
        ("blend/run3/gate-blend.log", None, "N15 display blend run3 (the run2 scripts, env-parametrised: N15_BLEND_RUN gear/run8/run_v02b, kit/a20, G1 lay_v02b; gate_n15_blend.py on the reopened saved file, 9 gates and 13 controls incl. the builder's C-SET-V01LEG; A20 gear, P1F 1Rb, opens in scene Stand)"),
        ("blend/run3/ctl-default-scene.log", None, "N15 display blend run3: C-DEFAULT-SCENE (a copy with the windows on Table, reopened in a fresh process)"),
        (G8 + "a208/blend3/leg-whites.log", None, "builder gate on the saved blend run3: the 8 main-leg whites are the run_v02b body STLs (C-LEGW-V01: the same check against run_v01)"),
        (KC + "byteid-n15.log", None, None),
        ("kit/paths-a380.log", r"GATE G-DRIFT", None, [(r"GATE G-DRIFT", "SUPERSEDED by Amendment 6: endpoint-matching reader (161175 / 161169 unmatched from road splitting)")]),
        ("kit/paths-a380-drift-A5.log", r"GATE G-DRIFT|C-DRIFT", None, [(r".", "SUPERSEDED by Amendment 6: A5 point-sampled all-roads read (stopped before S-DRIFT-SELF); all-roads numbers INFO")]),
        ("kit/drift-a6.log", None, None, [(r".", "SUPERSEDED by Amendment 7 (A6 read, drift_a6.py sha cdf96c35; A7.1 twin-relative bridge rule replaces its absolute anchoring)")]),
        ("kit/drift-a6-ctl-branchor.log", r"C-BR-ANCHOR", None, [(r".", "SUPERSEDED by Amendment 7 (A6 C-BR-ANCHOR window rerun, sha 683384be)")]),
        ("kit/drift-a7.log", None, "G-DRIFT per Amendments 6 and 7 on the c994 P1F (drift_a6.py sha 85979653)", [(r".", SUP18)]),
        ("kit/a7-dispo-full.log", None, None, [(r".", SUP18)]),
        ("kit/a11-dispo.log", None, "A7.2 disposition per Amendment 11 on the c994 P1F (a7_dispo.py sha dc1728fd)", [(r".", SUP18)]),
    ]),
    ("A12", "F12 and F13", [
        (L6 + "f12-A9-cad.log", None, "F12 on lay_c / run_c994", [(r".", SUP19)]),
        (R6 + "a9-cad.log", None, "A9/A10 CAD gates on run_c994", [(r".", SUP19)]),
        (L7 + "f12-A19.log", None, "F12 on lay_v01 / run_v01", [(r".", SUP20)]),
        (L7 + "f12-slots-a19.log", None, "F12-SLOTS / F12-LIST on kit/a19", [(r".", SUP20)]),
        (R7 + "a9-cad.log", None, "A9/A10 CAD gates on run_v01", [(r".", SUP20)]),
        (L + "f12-A20.log", None, "F12 with the A9 reader (f12_a9.py sha e7bd0389) on lay_v02b / run_v02b, A9.4 controls. A20.9: F12 on lay_v02b DISCLOSED-FAIL - the 10 THIN / ENGRAVE items (0.028-0.072 mm2, 0.10-0.14 wide) are the relief-cut residue at the leg's outer wall, 0.04-0.28 below the lands under the skin, no bead deposited (lead spot read rulings/a20/spot_a209_f12.log), no effect on A6 or appearance; gate, reader and a9-air.json 177a7780 unchanged",
         [(r"^GATE F12-THIN FAIL", A209), (r"^GATE F12-ENGRAVE FAIL", A209), (r"^GATE F12 FAIL", A209),
          (r"GATE F12-(SLOTS|LIST) ", "SUPERSEDED by the kit/a20 re-read (f12-slots-a20.log below): f12_a9.py reads the top-level kit/ logs"),
          (r"CONTROL C-F12-LIST ", "SUPERSEDED by C-F12-LIST-A19 on kit/a20 (f12-slots-a20.log below)")]),
        (L + "f12-slots-a20.log", None, "F12-SLOTS / F12-LIST re-read on kit/a20 (a19_slots.py, unchanged)"),
        (R + "a9-cad.log", None, "A9/A10 CAD gates on run_v02b: A9-IDENT, G-OVH-LAMP (R2), G-WEB-R4 (R4, A10 per-sliver form), A10-IDENT",
         [(r"GATE A(9|10)-IDENT FAIL", IDENT20)]),
        (KC + "budget-n15.log", None, None)]),
    ("A13", "Packed delivery (kit/a20/kit-n15.gcode.3mf, sha " + KITSHA[:8] + ": 6 G-code members + PB-N15 proof plate 7)", [(KC + "kit-gates-n15.log", None, None), (KC + "byteid-n15.log", None, None), (KC + "byteid-a19.log", None, "A20.4: BYTE-ID on P1A, P2, P3, P1F, STAND and PB-N15 against kit/a19 (every member except G1 byte-identical)"), (KC + "f13-a20.log", None, "A20.4 F13 on G1 (changes = 55, grams <= 29.29, time <= 2:33:31) with its controls (a20_f13.py)"), (L + "g-source.log", None, None)]),
    ("A14", "Belly finish on P1F = 1Rb (Amendments 13-18): cradle CAD, G-LOCAL-1Rb, G-FINISH, G-CRADLE, G-FLOOR, PB-N15 (PB-b), D7 / G-DRIFT / G-SUP with D-BRIM", [
        ("finish/a18/a14-gates.log", None, "finish/a18/a14_gates_a18.py: the A13-A18 gate and control lines on 1Rb / PB-b, copied verbatim from the logs it names", T14)]),
    ("A19", "Amendment 19: V01 stop-land trim (G-LAND-V CAD and deposited, G-TRANSFER, G-G1-LOCAL), A19-IDENT, G-IDENT zone diff, D02 owner camera", [
        ("gear/run7/a19-cad.log", None, "a19_cad on run_v01 vs run_c994 (upright_a380.py 7d9d182f main_unit trim; gates_cad.py be039a5c)",
         [(r"CONTROL C-TRANSFER-BUMP PASSES", "SUPERSEDED by A19.7 (control defect: the 0.10 cube adds exactly 0.001000 mm3 = the <= 0.001 limit; C-TRANSFER-BUMP is restated as the 0.12 cube, read in C-TRANSFER-BUMP-0.12 below; gate unchanged)")]),
        ("gear/run7/land-v-dep.log", None, "G-LAND-V deposited on lay_v01 (G1 re-slice of run_v01)", [(r".", "SUPERSEDED by Amendment 20 (G-LAND-V deposited re-read on lay_v02b, item A20)")]),
        ("gear/run7/g1-local.log", None, "G-G1-LOCAL lay_v01 vs lay_c", [(r"GATE G-G1-LOCAL FAIL", "FAIL AS WRITTEN (A19.3 FAIL branch): the whole deposited G1 set reran on lay_v01 (items A1, A4, A5, A7, A12, A13 read lay_v01; G-WSTRUT in A11)")]),
        ("gear/run7/a19-ident.log", None, "A19-IDENT (run_v01 vs run_c994): disposes A9-IDENT / A10-IDENT"),
        ("gear/run7/lay_v01/stop-air-p.log", None, "SUPERSEDED by Amendment 20 (re-read on lay_v02b, item A20). G-STOP-AIR-P: disclosed strengthening for the lead's final accept (A19 challenger re-check C07; conductor 15:29): presence on both stop sides on every stop-window course before the G-STOP-AIR clearance (stopair_a19.py; gear_a2.py unchanged; stricter, no re-slice)", [(r".", "SUPERSEDED by Amendment 20 (G-STOP-AIR-P re-read on lay_v02b, item A20)")]),
        ("gear/run7/g-ident-diff.log", None, "G-IDENT zone diff lay_v01 vs lay_c (a19_gident_diff.py)", [(r"CHECK A19-GIDENT-ZONES", "FAIL AS WRITTEN (disclosed): G-IDENT is retired from A7 by Amendment 5; verdict or wall minimum changes outside the land zone, BR wall 0.395")]),
        ("d02/d02-gates.log", None, "A19.5 D02 airframe-only owner-camera refit (declared protocols d02/DECLARATION.txt, DECLARATION-v2.txt)",
         [(r"GATE FAIL G-FIT-PROV owner_cam_d02", "FAIL AS WRITTEN (A19.5 D02, disclosed FAIL): no airframe-only refit reaches 8 fit points and <= 3.0 px held-out; G-DAYLIGHT stays on the N14 camera (item A2, d02/f2-gates-d02.log)"),
          (r"GATE FAIL G-FIT-PROV owner_n14_cam_a6", "INFO: D02 diagnostic (the N14 A6 refit also misses 3.0 px held-out)")]),
    ]),
    ("A20", "Amendment 20: seat relief on the 4 main leg whites (v 0.15 / c 0.18 after A20.6(2); W tenon dy -0.059): G-SEAT-RELIEF, G-SEAT-HEIGHT CAD and deposited, G-TRANSFER-A20, G-SOCKET-SEAT-A20, G-G1-LOCAL[A20] and its FAIL branch (A19.3 deposited G1 set on lay_v02b: G-LAND-V-DEP, G-STOP-AIR-P here; the rest in A1, A4, A5, A7, A12, A13), A20-IDENT, F13[A20]", [
        (G8 + "a208/a20-cad.log", None, "A20.8: a20_seat.py (sha e43ca155: 15067ff4 with the C14 presence clause fixed to the 4 print whites and the builder control C-BIND-OMIT; the 15067ff4 read is gear/run8/a208/r15067ff4/a20-cad.log) cad on run_v02b vs run_v01 (upright_a380.py d1b4969c seat_relief): G-SEAT-RELIEF (1)-(6) with the (6) recipe identity, G-SEAT-HEIGHT[CAD] by the C11 swept earliest-collision search, G-TRANSFER-A20 with the C14 per-pair print/body guard (1a); run_v02b CAD inputs bound in gear/run8/run_v02b/gates_cad-bound.json (bind-cad-v02b.out)"),
        (G8 + "a208/bind-cad-v02b.out", r"(?!)", "A20.8 C13 binding of the run_v02b CAD inputs (bind_inputs.py; 26 STL digests, gates_cad.json 983f3afc; its gates_cad.py lines repeat run_v02b/gates_cad.json and are not collated here)"),
        (G8 + "v02b/cad_r2/a20-cad.log", None, "a20_seat.py (3761432b) cad on run_v02b vs run_v01", [(r".", "SUPERSEDED by A20.8 (C11 swept G-SEAT-HEIGHT, C14 pair guard, G-SEAT-RELIEF (6) recipe identity: re-read in gear/run8/a208/a20-cad.log)")]),
        (G8 + "v02b/a20-cad.log", None, "a20_seat.py cad, first read", [(r".", "SUPERSEDED by cad_r2 (builder reader fix: G-SEAT-RELIEF (1) read the removed-material bbox from the mesh difference, which carried boolean debris; cad_r2 reads it from sections, outside volume <= 1e-6, with C-RELIEF-OUT)")]),
        (G8 + "a208/a20-dep.log", None, "A20.8: a20_seat.py (sha e43ca155; the 15067ff4 dep read in gear/run8/a208/r15067ff4 has the same lines except the C-LIP[dep] plant points) dep on the lay_v02b G1 deposit: G-SEAT-HEIGHT[dep] by the C11 swept search, G-SOCKET-SEAT-A20 by the C12 contact reader, the C13 bound seat JSON (gear/run8/a208/seat/seat-mains-bound.json); C-SEAT-V01, C-LIP, C-SEAT-XP-OFF, C-SPACER-A20, C-PAD-AIR, C-PAD-DEL-FORE, C-PAD-DEL-AFT, C-STALE-JSON, C-JSON-ROW, C-JSON-G1", A20T),
        (G8 + "a208/a20-selftest.log", None, "A20.8: the challenger's toy plants through the production C11 / C12 predicates (a20_seat.py selftest): C-LIP-TRANSIENT, C-PAD-AIR, C-PAD-DEL-FORE, C-PAD-DEL-AFT, S-PAD-FLUSH"),
        (G8 + "v02b/a20-dep.log", None, "a20_seat.py (3761432b) dep on lay_v02b", [(r".", "SUPERSEDED by A20.8 (C11 / C12 / C13 readers: re-read in gear/run8/a208/a20-dep.log)")]),
        (G8 + "v02b/g1-local-a20.log", None, "G-G1-LOCAL[A20] lay_v02b vs lay_v01 outside the 4 relief boxes and the W tenons, dilated 0.50 (a20_seat.py g1local)", A20T),
        (G8 + "land-v-dep.log", None, "A19.3 deposited set on lay_v02b: G-LAND-V deposited (a19_v01.py dep, unchanged) with C-LAND-C994"),
        (L + "stop-air-p.log", None, "A19.3 deposited set on lay_v02b: G-STOP-AIR-P (stopair_a19.py, unchanged) with C-STOP-TOP-DEL"),
        (G8 + "g-ident-diff-a20.log", None, "A20-IDENT: G-IDENT zone diff lay_v02b vs lay_v01 with the A19 + A20 zones declared (a20_gident_diff.py). A20.9.3: the site diff is FAIL-AS-WRITTEN and not binding (verdicts identical to lay_v01; 12 sites in zone, 0 in the A20 zones, 7 outside = re-slice worst-site noise within every threshold); the ruled A20-IDENT PASSES through GATE G-TRANSFER-A20 (1) 30/30, (1a) 4/4 at 0.0000 and G-SEAT-RELIEF (6) recipe identity (item A20, a208/a20-cad.log)", A20T),
        (G8 + "a208/patch/b-patch-map.log", None, "A20.6(4) / A20.8: B deposited tread patch map on the C12 contact reader (patch_map.py c4276b22; report-only, no gate; identity with the dep rows)"),
        (G8 + "cad_r2/a20-cad.log", None, "a20_seat.py cad on the step-1 build run_v02 (v 0.10 / c 0.12)", [(r".", SUP20S2)]),
        (G8 + "a20-dep.log", None, "a20_seat.py dep on lay_v02", [(r".", SUP20S2)]),
        (G8 + "g1-local-a20.log", None, "G-G1-LOCAL[A20] on lay_v02", [(r".", SUP20S2)]),
    ]),
]
NAMEMAP = {"C-STOP-TOP-DEL": "G-STOP-AIR-P", "C-DEFAULT-SCENE": "G-DEFAULT-SCENE", "C-STRAP": "G-STRAP", "C-EYE": "G-EYE", "C-CROWN": "G-EYE", "C-PIN-DROP": "G-PIN", "C-LAND": "G-SWING", "C-PIN-ZONE": "G-SWING",
           "C-SAG": "G-SAG", "C-SEAM": "G-SAG", "C-MONO": "G-COMP", "C-DAB": "G-SAG", "C-N-RULE1": "G-FIRST", "C-RULE1": "G-FIRST",
           "C-stock": "G-CATCH", "C-NB-Z0.56": "G-NEARBED", "C-NB": "G-NEARBED", "C-DRIFT": "G-DRIFT", "C-TS": "G-TAILSTRIKE",
           "C-SKIN": "G-DRIFT-SKIN", "C-DE-3": "G-DRIFT-INT", "C-INT": "G-DRIFT-INT", "C-BR": "G-DRIFT-INT", "C-SUP": "G-SUP",
           "C-POCKET": "G-CATCH", "C-D2": "A7.2-DISPO-A11", "C-D3": "A7.2-DISPO-A11", "C-D5": "A7.2-DISPO-A11", "C-A7-OFFLIST": "A7.2-DISPO-A11",
           "C-TAXI": "G-TAXI", "C-WEB-R4": "G-WEB-R4", "C-OVH-LAMP": "G-OVH-LAMP", "C-A9-IDENT": "A9-IDENT", "C-A10-IDENT": "A10-IDENT", "C-WSTRUT": "G-WSTRUT",
           "C-F9-SCOPE": "F9", "C-NB-1R": "F9", "C-BRIM-KEEL": "G-BRIM-KEEL", "C-LOCAL": "G-LOCAL-1Rb", "C-D-BRIM": "G-DRIFT-SKIN-DBRIM", "C-CLASS": "G-DRIFT-SKIN-DBRIM",
           "C-TRANSFER-BUMP-A20": "G-TRANSFER-A20", "C-TRANSFER": "G-TRANSFER", "C-SEAT-V01": "G-SEAT-HEIGHT", "C-LIP": "G-SEAT-HEIGHT", "C-RELIEF-OUT": "G-SEAT-RELIEF", "C-SEAT-RELIEF": "G-SEAT-RELIEF",
           "C-TENON-N12": "G-SEAT-HEIGHT", "C-SEAT-XP-OFF": "G-SOCKET-SEAT-A20", "C-SPACER-A20": "G-SOCKET-SEAT-A20", "C-GIDENT-ZONE-PLANT-A20": "A20-IDENT", "C-F13": "F13-A20",
           "C-SET-V01LEG": "G-BLEND-SET", "C-LEGW-V01": "G-BLEND-LEGW", "C-PAD-": "G-SOCKET-SEAT-A20", "C-STALE-JSON": "G-SEAT-HEIGHT", "C-JSON-": "G-SEAT-HEIGHT", "C-RELIEF-RECIPE": "G-SEAT-RELIEF", "C-PRINT-ONLY-CUT": "G-TRANSFER-A20", "C-BIND-OMIT": "G-TRANSFER-A20", "C-STALE-ANGLE": "G-TRANSFER-A20", "C-KIT-A19": "G-KIT-SHA", "C-LAND-C994": "G-LAND-V-DEP", "C-G1-LOCAL": "G-G1-LOCAL", "C-A19-IDENT": "A19-IDENT", "C-GIDENT-ZONE": "A19-GIDENT-ZONES", "C-HANG-TOP": "G-LAND-V"}
GK = re.compile(r"\b((?:G|S|K|F12|F13)-[A-Z0-9]+(?:-[A-Z0-9]+)*|BYTE-ID|STRESS|MASS|TIP)\b")
VERD = re.compile(r"(NEGATIVE CONTROL OK|CONTROL BROKEN|PASSES|BAD)")


def gkey(line, lab=""):
    m = re.search(r"GATE\s+([^\s:\[(]+)(\[PJ-A15\])?", line)
    if not m: return None
    k = m.group(1) + (m.group(2) or "")
    return k + ("~SUPERSEDED" if "SUPERSEDED" in lab else "")


def ckey(line, keys):
    m = re.search(r"CONTROL\s+(\S+)", line); nm = m.group(1) if m else ""
    t = line.split("NEGATIVE CONTROL OK", 1)[-1] if "NEGATIVE CONTROL OK" in line else line.split("CONTROL BROKEN", 1)[-1]
    for k in GK.findall(t[:80]):
        if k in keys: return k
    for p, k in sorted(NAMEMAP.items(), key=lambda kv: -len(kv[0])):
        if nm.startswith(p) and k in keys: return k
    best = None
    for k in keys:
        if nm.startswith(k) and (best is None or len(k) > len(best)): best = k
    return best


out = []; summ = dict(gate=0, fail=[], info=[], aw=[], ctl=0, ok=0, broken=[], retired=[], missing=[])
def w(s=""): out.append(s)
map_ = {}  # per-item tally for the REPORT evidence map (same classification as the SUMMARY)
w("N15 gates.log (F14): every gate of the delivered candidate by acceptance item, each followed by its controls; lines verbatim from the logs named in SOURCE (SHA-256).")
w("Candidate: G1 = gear/run8/lay_v02b (run_v02b: the Amendment 20 seat relief v 0.15 / c 0.18 on the 4 main-leg whites and the W tenon dy -0.059, on run_v01 = the Amendment 19 V01 stop-land trim of run_c994; Amendments 8 (b), 9, 10, 19, 20, A20.8 readers); P1F = 1Rb (p1f/a17-slice, the A15 belly cradle with the A17 keel brim; Amendment 18); kit = kit/a20/kit-n15.gcode.3mf, sha " + KITSHA + " (6 G-code members + PB-N15 proof coupon plate 7, outside the kit caps; Amendments 5, 13, 18, 19, 20; every member except G1 byte-identical to kit/a19); PJ-A15 archived as 'white rehearsal, not a proof'. OWNER-14 superseded by A18, not asked. Stand chain (A2, A3) read on run_c994 and carried by G-TRANSFER PASS (A19.3) and G-TRANSFER-A20 PASS (A20.4); A6 read on lay_v02b (A6 DISCLOSED-FAIL, A20.6 stop rule 16 / A20.8). Verdict ACCEPT (lead final, A20.9; with the disclosures of A18.3, A19.7, A20.8.2 and A20.9).")
w("Tags: [RETIRED ...] / [SUPERSEDED ...] / [INFO ...] lines are kept as recorded and are not binding; [FAIL AS WRITTEN (...)] lines are accepted only through the ruling named in the tag (A7.2 D1-D6 on c994; on 1Rb the A15.4 / A16.1 / A16.2 dispositions and the A18.3 disclosed FAILs; in A19 the A19.3 FAIL branch, A19-IDENT and the A19.5 D02 disclosed FAIL; in A20 the A20.4 FAIL branch and the A20.6 / A20.8 A6 disclosed FAIL; [FAIL AS WRITTEN (A20.9, disclosed)] = F12 on lay_v02b and the A20-IDENT site diff, A20.9); [DISCLOSED BROKEN] controls leave their rows as unproven FAILs.")
for A, title, srcs in SPEC:
    w(""); w("=" * 8 + " %s %s" % (A, title))
    n0 = dict(gate=summ["gate"], fail=len(summ["fail"]), aw=len(summ["aw"]), info=len(summ["info"]), ctl=summ["ctl"], ok=summ["ok"], ret=len(summ["retired"]), bad=len(summ["broken"]), miss=len(summ["missing"])); ntag = 0; nsrc = 0; nchk = 0
    gates = []; ctls = []
    for src in srcs:
        path, inc, lab = src[:3]; tags = src[3] if len(src) > 3 else []
        p = B / path
        if not p.exists():
            w("SOURCE %s MISSING" % path); summ["missing"].append((A, path)); continue
        nsrc += 1
        w("SOURCE %s sha256 %s%s" % (path, hashlib.sha256(p.read_bytes()).hexdigest(), ("  [" + lab + "]") if lab else ""))
        last = None
        for ln in p.read_text(errors="replace").splitlines():
            s = ln.strip()
            s2 = re.sub(r"^(INFO )", "", s)
            isg = bool(re.match(r"(GATE|\S+ GATE) ", s2)) or s2.startswith("GATE ")
            isc = s2.startswith("CONTROL ") and not s2.startswith("CONTROLS ")
            if not (isg or isc or s2.startswith("CHECK ")): continue
            if inc and not re.search(inc, s2): continue
            tag = next((t for rx, t in tags if re.search(rx, s2)), None)
            if tag: s2 = "[" + tag + "] " + s2
            # validation C06: paths_gear.py's G-CATCH text predates Amendment 5 (PJ-A15 withdrawn; G1 is the physical
            # proof). The raw log is untouched (sha on the SOURCE line); the collated line names the substitution.
            if "physical NOT PASS until the PJ-A15 print shows" in s2:
                s2 = s2.replace("physical NOT PASS until the PJ-A15 print shows", "physical NOT PASS until the G1 print shows") + \
                     "   {collator C06: raw text 'PJ-A15 print' -> 'G1 print' (A5: PJ-A15 withdrawn, G1 is the proof)}"
            if isg or s2.startswith("CHECK ") or (tag and re.match(r"\[[^\]]*\] (GATE|CHECK) ", s2)):
                s3 = re.sub(r"^\[[^\]]*\] ", "", s2)
                k = gkey(s3, (tag or "") + (lab or "")) if s3.startswith("GATE") else (re.search(r"CHECK\s+(\S+)", s3).group(1))
                if tag and ("SUPERSEDED" in tag or "RETIRED" in tag) and k and not k.endswith("~SUPERSEDED"): k = k + "~SUPERSEDED"
                gates.append((k, s2, path, (lab or "") + ("|TAG " + tag if tag else ""))); last = k
            else:
                ctls.append((s2, path, last if tag and ("SUPERSEDED" in tag or "RETIRED" in tag) else None, last))
    keys = [g[0] for g in gates]
    placed = {}
    for s2, path, sup, last in ctls:
        k = sup or ckey(s2, set(k_ for k_ in keys if "~SUPERSEDED" not in k_)) or last
        placed.setdefault(k, []).append((s2, path))
    lastidx = {}
    for i, (k, s2, path, lab) in enumerate(gates): lastidx[k] = i
    for i, (k, s2, path, lab) in enumerate(gates):
        arch = "[PJ-A15]" in s2.split(":")[0]
        w(("[ARCHIVED: PJ-A15 white rehearsal, not a proof; not binding] " if arch else "") + s2)
        s3 = re.sub(r"^\[[^\]]*\] ", "", s2)
        if s3.startswith("GATE") or " GATE " in s3[:20]:
            summ["gate"] += 1
            if arch or "|TAG " in lab: ntag += 1
            if re.search(r"\bFAIL\b", s3.split(":")[0] + " " + s3[-60:]) and not re.search(r"\bPASS\b", s3.split(":")[0]):
                if "FAIL AS WRITTEN" in lab: summ["aw"].append((A, s3[:160]))
                elif arch or any(t in lab for t in ("INFO", "RETIRED", "ARCHIVED", "SUPERSEDED")): summ["info"].append((A, s2[:200]))
                else: summ["fail"].append((A, s3[:160]))
        if s3.startswith("CHECK "): nchk += 1
        if s3.startswith("CHECK ") and re.search(r"CHECK \S+ (FAIL|MISSES)", s3):
            if "FAIL AS WRITTEN" in lab: summ["aw"].append((A, s3[:160]))
            else: (summ["info"] if any(t in lab for t in ("INFO", "RETIRED", "SUPERSEDED")) else summ["fail"]).append((A, s2[:200]))
        if lastidx[k] == i:
            for c, cp in placed.pop(k, []):
                w("    " + c + ("" if cp == path else "   <" + cp + ">"))
                summ["ctl"] += 1
                if re.match(r"\[(RETIRED|SUPERSEDED)", c): summ["retired"].append((A, c[:200]))
                elif "NEGATIVE CONTROL OK" in c: summ["ok"] += 1
                else: summ["broken"].append((A, c[:160]))
    for k, lst in placed.items():
        w("  controls without a gate line in this item (key %s):" % k)
        for c, cp in lst:
            w("    " + c + "   <" + cp + ">"); summ["ctl"] += 1
            if re.match(r"\[(RETIRED|SUPERSEDED)", c): summ["retired"].append((A, c[:200]))
            elif "NEGATIVE CONTROL OK" in c: summ["ok"] += 1
            else: summ["broken"].append((A, c[:160]))
    d = dict(gate=summ["gate"]-n0["gate"], fail=len(summ["fail"])-n0["fail"], aw=len(summ["aw"])-n0["aw"], info=len(summ["info"])-n0["info"], ctl=summ["ctl"]-n0["ctl"], ok=summ["ok"]-n0["ok"], ret=len(summ["retired"])-n0["ret"], bad=len(summ["broken"])-n0["bad"], miss=len(summ["missing"])-n0["miss"], tag=ntag, src=nsrc, chk=nchk)
    map_[A] = (title, d)
w(""); w("=" * 8 + " SUMMARY")
w("gate lines %d; FAIL gate lines %d (binding) + %d (FAIL as written: dispositioned or disclosed by the ruling, tag on the line) + %d (INFO, retired or superseded by the ruling); control lines %d: NEGATIVE CONTROL OK %d, retired/superseded %d, not OK %d; missing sources %d" % (
    summ["gate"], len(summ["fail"]), len(summ["aw"]), len(summ["info"]), summ["ctl"], summ["ok"], len(summ["retired"]), len(summ["broken"]), len(summ["missing"])))
for A, s in summ["fail"]: w("FAIL %s: %s" % (A, s))
for A, s in summ["aw"]: w("FAIL AS WRITTEN (ruled disposition or disclosure) %s: %s" % (A, s))
for A, s in summ["info"]: w("FAIL (INFO/retired/superseded) %s: %s" % (A, s))
for A, s in summ["retired"]:
    if "OK" not in s: w("CONTROL (retired/superseded, not counted) %s: %s" % (A, s))
for A, s in summ["broken"]: w("NOT OK %s: %s" % (A, s))
for A, s in summ["missing"]: w("MISSING %s: %s" % (A, s))
w(""); w("=" * 8 + " EVIDENCE MAP (per item; tagged = INFO/retired/superseded/archived/as-written lines, not binding)")
w("| Item | Title | GATE lines | of which tagged | CHECK lines | Binding FAIL | FAIL as written (ruled) | Non-binding FAIL (INFO/retired/superseded/archived) | Controls | NEGATIVE CONTROL OK | Retired/superseded controls | Not OK | Sources | Missing |")
w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for A, (title, d) in map_.items():
    w("| %s | %s | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d | %d |" % (A, title, d["gate"], d["tag"], d["chk"], d["fail"], d["aw"], d["info"], d["ctl"], d["ok"], d["ret"], d["bad"], d["src"], d["miss"]))
Path(a.out).write_text("\n".join(out) + "\n")
print("\n".join(out[out.index('=' * 8 + ' SUMMARY'):]))
