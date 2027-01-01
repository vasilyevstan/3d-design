#!/usr/bin/env python3
"""N15 F14 gates.log: every gate line of the delivered candidate, grouped by acceptance item A1..A13, each gate followed by
its controls. Lines are copied verbatim from the evidence logs (one SOURCE line with the SHA-256 per log). A control is
attached to the gate it names after its verdict marker (reslice/plant/CAD controls: "...: G-EYE deposited -> ..."), else by
the explicit name map below, else to the last gate line before it in the same log (scripts that print each control right
after its gate). Lines marked superseded or retired by the ruling are kept and labelled, never dropped. A BROKEN control or
a FAIL gate is reported in the summary at the end.
usage: gates_log_a18.py BUILD --out gates.log
A18 port of gates_log.py (SPEC only, plus CHECK ... MISSES and tagged CHECK FAIL AS WRITTEN): P1F = 1Rb, kit = kit/a18, item A14 = the
Amendment 13-18 belly-finish lines (finish/a18/a14-gates.log); c994 P1F readings kept and tagged SUPERSEDED."""
import re, sys, hashlib, argparse
from pathlib import Path

ap = argparse.ArgumentParser(); ap.add_argument("build"); ap.add_argument("--out", required=True); a = ap.parse_args()
B = Path(a.build).resolve()
L5 = "gear/run5/lay_a3/"; R5 = "gear/run5/"
L = "gear/run6/lay_c/"; R = "gear/run6/run_c994/"; S6 = "gear/run6/stand/"; KC = "kit/a18/"
CADCTL = R5 + "run_a3_cadctl/gates_cad.log"
CADCTL_LAB = ("CAD controls (reader proofs): read with gates_cad.py sha a16c2d71; its successor d3381489 (Amendment 12) changes only wstrut_gate and adds the A12.2 control harness, so these readings stand; planted on the run_a3 build "
              "(B legs, trucks and N lengths identical to run_c994; A9 items R1-R4 are gated in A12)")
JOINT = r"G-(EYE|RETAIN|STRAP|PIN|SWING|STOCK|FIRST|COMP|STOP-AIR|SAG|CATCH|FIRST-CAD|OVER)\b"
SUP18 = "SUPERSEDED by Amendments 13/18 (c994 P1F read; the shipped P1F is 1Rb: the frozen D7 / drift / A11 read on 1Rb is in A14.4)"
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
# (A item, title, [(log, include regex on the line or None, label or None[, [(line regex, tag), ...]])])
# a tagged line is printed with its tag and counted as INFO/retired/superseded/as-written, never as a binding FAIL or OK.
SPEC = [
    ("A1", "F1 joint (binds on G1 only; Amendment 5). Candidate G1 = gear/run6/lay_c (run_c994)", [
        (L + "paths-gear.log", r"GATE " + JOINT, "paths_gear full read on lay_c (paths_gear.py sha fd1ba161, gear_a2.py sha 9f774673)"),
        (L + "catch-A9c.log", None, "A8.1 G-CATCH on lay_c (catch_a5.py sha a3fa8ead): A3.4 controls re-sliced on run_c994; A8.2/A9.1 plants built by rule at lay_c's WL pocket"),
        ("gear/run6/lay_b/catch-A9.log", r"C-POCKET-BITE-W", "A9.1 C-POCKET-BITE-W on the lay_b WL pocket (the catch base proof; same reader sha)"),
        (R + "gates_cad.log", r"GATE " + JOINT, "CAD gates on run_c994"),
        (CADCTL, r"CONTROL C-(STRAP-CAP|eye_|strap|pin_|through_axle|tyre_lift)", CADCTL_LAB),
        (L + "controls-gear-reslice.log", r"(G-(EYE|RETAIN|STRAP|PIN|SWING|STOCK|FIRST|COMP|STOP-AIR|SAG|CATCH|FIRST-CAD)) deposited", "reslice controls on run_c994 / lay_c (C-stock_short / C-stock130 are read with the A8.1 datum in catch-A9c.log)"),
        (L + "controls-gear-plants.log", r"C-(STRAP|EYE|PIN|LAND|PIN-ZONE|CROWN|SAG|RULE1|SEAM|MONO|DAB|N-RULE1)", "plant controls on lay_c (C-MONO-FUSED reads G-COMP on PJ: INFO, PJ archived)"),
        (L + "controls-gear-plants.log", r"CONTROL C-IDENT", "G-IDENT plants (the run was stopped by the builder during these retired controls)", [(r".", "RETIRED by Amendment 5 (G-IDENT controls)")]),
        (L + "controls-gear-plants-dab056_dab_zigzag_dab_out_n_clip_n_unback.log", None, "A4.1 / A4.2 N plants on lay_c G1 (dabs, N Rule-1 clip, unbacked run)"),
    ]),
    ("A2", "F2 length and stand (G-STAND-SET with N15 gear)", [
        (R + "assembly.log", r"G-(DROP|NACELLE|CHROME|DAYLIGHT)|C-F2", None),
        (R + "gates_cad.log", r"GATE G-CHROME", None),
        ("gear/run6/f2-verdict-diff.log", None, "A12.3: f2 verdicts on lay_c, f2_gates.py 6540fb17 -> 49f0fb32 (G-CHROME parse fix: gates_cad.json booleans are the strings True/False)"),
        ("gear/run6/f2-gates.log", None, "f2_gates.py sha 49f0fb32 (A12.3 parse fix). G-DAYLIGHT (B rear tyre): the run5 Blender projector read (gear/run5/daylight, copied to gear/run6/daylight); B STLs of run_c994 are sha-identical to run_a3 (run_a3.stl.sha / run_b.stl.sha; A9-IDENT). C-N12-LENGTHS G-CHROME on gear/run6/ctl_n12len"),
        (S6 + "world-dep/world.log", None, "stand world, deposited N15 gear (run_c994); controls alt310 / hang040 rebuilt on the run_c994 args"),
        (S6 + "glift-dep/glift.log", None, "G-LIFT, deposited N15 gear (run_c994)"),
        (S6 + "world-cad/world.log", None, "stand world, CAD N15 gear (run_c994)"),
        (S6 + "glift-cad/glift.log", None, "G-LIFT, CAD N15 gear (run_c994)"),
        (S6 + "ts/tailstrike-dep.log", None, "G-TAILSTRIKE (N15 port of the N12 reader), deposited gear (run_c994)"),
        (S6 + "ts/tailstrike-cad.log", None, "G-TAILSTRIKE, CAD gear (run_c994)"),
        (R5 + "stand/ts/tailstrike-calib.log", None, "G-TAILSTRIKE reader calibration on the N12 kit gear (reader unchanged)"),
    ]),
    ("A3", "F3 stance", [(R + "assembly.log", r"G-(STANCE|REACT|FOREAFT)|C-F3|C-STANCE", None)]),
    ("A4", "F4 stops", [(R + "gates_cad.log", r"GATE G-(HANG|TABLE-CLEAR|RETURN)\b", "CAD gates on run_c994"),
                        (CADCTL, r"CONTROL C-(planted_stop|table_contact|no_hang_land|RETURN)", CADCTL_LAB),
                        (L + "paths-gear.log", r"GATE G-STOP-AIR\[G1\]", None)]),
    ("A5", "F5 nose", [(R + "gates_cad.log", r"GATE G-STATION", "CAD gates on run_c994"),
                       (CADCTL, r"CONTROL C-(nose_x2520|raked)", CADCTL_LAB),
                       ("p1f/nose1-c994/nose-gates.log", None, "F5 insertion and the receiver gates with the run_c994 N (lamp hull R2, door fill R3)"),
                       (L + "paths-gear.log", r"GATE G-FIRST\[G1\] N ", None),
                       (L + "g-taxi.log", None, "A5 taxi-light gate on the G1 deposit (g_taxi.py)")]),
    ("A6", "F6 seats and tracks", [("gear/run6/seat/seat-mains.log", None, "seat_mains on lay_c (the run5 instance was retired by A9.3)"),
                                   (R + "assembly.log", r"G-TRACK|C-TRACK", None)]),
    ("A7", "F7 colours, wheels, plates (A7 drops G-IDENT and the PJ budget; Amendment 5)", [
        (L + "paths-gear.log", r"GATE G-(COLOUR|RIM)\[G1\]", None),
        (R + "gates_cad.log", r"GATE G-RIM", "CAD G-RIM is INFO (rim compensation)", [(r"GATE G-RIM", "INFO: CAD G-RIM (A2.3 rim compensation)")]),
        (CADCTL, r"CONTROL C-(dishless|flush325)", CADCTL_LAB),
        (L + "controls-gear-reslice.log", r"G-(RIM|COLOUR) deposited", None),
        (L + "g-source.log", None, "G-SOURCE on lay_c G1 (replaces G-PJ-SOURCE; shifted-STL control runs against G1)"),
        (KC + "budget-n15.log", r"F13-G1", None),
        (L + "paths-gear.log", r"GATE G-(IDENT|PJ-SOURCE)", None,
         [(r"GATE G-IDENT", "RETIRED FROM A7 by Amendment 5 (stays FAIL as recorded; PJ-A15 does not prove G1's joint)"),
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
    ("A10", "F10 projects (NOT ACCEPTED: the isolated GUI witness is blocked, macOS UI scripting disabled)", [
        ("m4/run3/editable.log", None, "F10 projects with G1 = lay_c, P1F c994", [(r".", "SUPERSEDED by Amendment 18 (P1F = 1Rb; m4/run5)")]),
        ("m4/run4/editable.log", None, "F10 projects with P1F = 1R (A13)", [(r".", "SUPERSEDED by Amendment 18 (P1F = 1Rb; m4/run5)")]),
        ("m4/run5/editable.log", None, "F10 projects regenerated with G1 = lay_c and P1F = 1Rb (editable_a380.py 72f7dbf6f310, N15_P1F override)")]),
    ("A11", "F11 strut, docs, drift", [
        (R + "gates_cad.log.pre-A12", r"GATE G-WSTRUT", "CAD gates on run_c994 with gates_cad.py a16c2d71 (rod-only datum, as written)",
         [(r"GATE G-WSTRUT", "SUPERSEDED by Amendment 12 (DISPUTE-14: the band was the gland collar 7.55-7.95 plus the R4 stay-crotch web stations 9.95-11.35; A12.1 excludes the pinned R4 envelope with the rod; the as-written band is INFO in the A12 line below)")]),
        (R + "gates_cad.log", r"GATE G-WSTRUT|CONTROL C-(ligament032|spindle_gap|n12_slab|WSTRUT-K)", "Amendment 12 re-read on run_c994 (gates_cad.py sha d3381489): pinned R4 envelope (9.94-11.60, r 1.05, rod 0.525) and the as-ruled build.json assertion; K1-K7 planted on run_c994 WR; the three F11.1 controls rebuilt on the run_c994 args"),
        (CADCTL, r"CONTROL C-(ligament032|spindle_gap|n12_slab)", CADCTL_LAB, [(r".", "SUPERSEDED by Amendment 12 (read with the rod-only gate a16c2d71 on run_a3; re-read with d3381489 on run_c994 above)")]),
        (R + "a12-check.log", None, "A12 stop rule 10 on run_c994 (no rebuild or re-slice)"),
        ("publish/stage-n15-final.log", None, None),
        (KC + "byteid-n15.log", None, None),
        ("kit/paths-a380.log", r"GATE G-DRIFT", None, [(r"GATE G-DRIFT", "SUPERSEDED by Amendment 6: endpoint-matching reader (161175 / 161169 unmatched from road splitting)")]),
        ("kit/paths-a380-drift-A5.log", r"GATE G-DRIFT|C-DRIFT", None, [(r".", "SUPERSEDED by Amendment 6: A5 point-sampled all-roads read (stopped before S-DRIFT-SELF); all-roads numbers INFO")]),
        ("kit/drift-a6.log", None, None, [(r".", "SUPERSEDED by Amendment 7 (A6 read, drift_a6.py sha cdf96c35; A7.1 twin-relative bridge rule replaces its absolute anchoring)")]),
        ("kit/drift-a6-ctl-branchor.log", r"C-BR-ANCHOR", None, [(r".", "SUPERSEDED by Amendment 7 (A6 C-BR-ANCHOR window rerun, sha 683384be)")]),
        ("kit/drift-a7.log", None, "G-DRIFT per Amendments 6 and 7 on the c994 P1F (drift_a6.py sha 85979653)", [(r".", SUP18)]),
        ("kit/a7-dispo-full.log", None, None, [(r".", SUP18)]),
        ("kit/a11-dispo.log", None, "A7.2 disposition per Amendment 11 on the c994 P1F (a7_dispo.py sha dc1728fd)", [(r".", SUP18)]),
    ]),
    ("A12", "F12 and F13", [(L + "f12-A9-cad.log", None, "F12 with the A9 reader (f12_a9.py sha e7bd0389) on lay_c / run_c994, A9.4 controls"),
                            (R + "a9-cad.log", None, "A9/A10 CAD gates on run_c994: A9-IDENT, G-OVH-LAMP (R2), G-WEB-R4 (R4, A10 per-sliver form), A10-IDENT"),
                            (KC + "budget-n15.log", None, None)]),
    ("A13", "Packed delivery (kit/a18/kit-n15.gcode.3mf: 6 G-code members + PB-N15 proof plate 7)", [(KC + "kit-gates-n15.log", None, None), (KC + "byteid-n15.log", None, None), (L + "g-source.log", None, None)]),
    ("A14", "Belly finish on P1F = 1Rb (Amendments 13-18): cradle CAD, G-LOCAL-1Rb, G-FINISH, G-CRADLE, G-FLOOR, PB-N15 (PB-b), D7 / G-DRIFT / G-SUP with D-BRIM", [
        ("finish/a18/a14-gates.log", None, "finish/a18/a14_gates_a18.py: the A13-A18 gate and control lines on 1Rb / PB-b, copied verbatim from the logs it names", T14)]),
]
NAMEMAP = {"C-STRAP": "G-STRAP", "C-EYE": "G-EYE", "C-CROWN": "G-EYE", "C-PIN-DROP": "G-PIN", "C-LAND": "G-SWING", "C-PIN-ZONE": "G-SWING",
           "C-SAG": "G-SAG", "C-SEAM": "G-SAG", "C-MONO": "G-COMP", "C-DAB": "G-SAG", "C-N-RULE1": "G-FIRST", "C-RULE1": "G-FIRST",
           "C-stock": "G-CATCH", "C-NB-Z0.56": "G-NEARBED", "C-NB": "G-NEARBED", "C-DRIFT": "G-DRIFT", "C-TS": "G-TAILSTRIKE",
           "C-SKIN": "G-DRIFT-SKIN", "C-DE-3": "G-DRIFT-INT", "C-INT": "G-DRIFT-INT", "C-BR": "G-DRIFT-INT", "C-SUP": "G-SUP",
           "C-POCKET": "G-CATCH", "C-D2": "A7.2-DISPO-A11", "C-D3": "A7.2-DISPO-A11", "C-D5": "A7.2-DISPO-A11", "C-A7-OFFLIST": "A7.2-DISPO-A11",
           "C-TAXI": "G-TAXI", "C-WEB-R4": "G-WEB-R4", "C-OVH-LAMP": "G-OVH-LAMP", "C-A9-IDENT": "A9-IDENT", "C-A10-IDENT": "A10-IDENT", "C-WSTRUT": "G-WSTRUT",
           "C-F9-SCOPE": "F9", "C-NB-1R": "F9", "C-BRIM-KEEL": "G-BRIM-KEEL", "C-LOCAL": "G-LOCAL-1Rb", "C-D-BRIM": "G-DRIFT-SKIN-DBRIM", "C-CLASS": "G-DRIFT-SKIN-DBRIM"}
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
w("Candidate: G1 = gear/run6/lay_c (run_c994; Amendments 8 (b), 9, 10); P1F = 1Rb (p1f/a17-slice, the A15 belly cradle with the A17 keel brim; Amendment 18); kit = kit/a18/kit-n15.gcode.3mf (6 G-code members + PB-N15 proof coupon plate 7, outside the kit caps; Amendments 5, 13, 18); PJ-A15 archived as 'white rehearsal, not a proof'. OWNER-14 superseded by A18, not asked.")
w("Tags: [RETIRED ...] / [SUPERSEDED ...] / [INFO ...] lines are kept as recorded and are not binding; [FAIL AS WRITTEN (...)] lines are accepted only through the ruling named in the tag (A7.2 D1-D6 on c994; on 1Rb the A15.4 / A16.1 / A16.2 dispositions and the A18.3 disclosed FAILs); [DISCLOSED BROKEN] controls leave their rows as unproven FAILs.")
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
