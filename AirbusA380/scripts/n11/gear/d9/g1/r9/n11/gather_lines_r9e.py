"""r9/e gate lines (B14h s2 gear): r9/e/prod = r9/e/prod with ONLY the N-leg tenon sheared above Z_L 19.935 (x' = x + tan(8.5 deg) (z - 19.935), y and z unchanged; r9/e/srcp n_tenon_shear).
B14h reclassification: N-leg G-JOINT and G-INSERT-REG in the old f136j vertical void = CONTROL K4 (must fail); the vertical-insertion G-JOINT-KEY N = INFO superseded by B14h gate 4 (r9/e/g_r9e.py); the r9/b vertical-tenon G-NLG-IFACE lines and their tenon control = INFO retired (B14h G-NLG-IFACE in r9/e/g_r9e.py governs).
r9/d docstring follows.
r9/d gate lines (challenger r2 gear items 1-5) on r9/e/prod = r9/c/prod with the torque-link cap cut 0.20 below the gland plane
and (conductor ruling, rod-top trim) the B strut-rod top ridge (lower print layer 1.16-1.28) cut 0.20 below the gland plane
(srcp G1_ROD_RIDGE_DZ; pre-trim round kept as r9/e/prod-pre-rodtop, gather gather_lines_r9d-pre-rodtop.py).
Based on r9/c production gate lines (B14c addendum): r9/c/prod = r9/c/asmfix (torque-link cap clipped at the gland plane) + the B14b N-leg m045
(white 6a812bd3, alloy d8f2fda5), every gate re-run on prod by r9/c/chain_prod.sh. Previous gather (asmfix, r9/a N-leg): gather_lines_r9c_asmfix.py.
- B14c s1: G-GND B control = pin 6.0 forward along the beam (r9/c/t_stance_r9c.py); the B12 s1 pivot-rise curve is INFO.
- B14c s2: the B10 box-method G-MOUTH line is retired for the N-leg only -> 'INFO G-MOUTH(box) N retired by B14c' (not counted);
  the four main legs keep B10 G-MOUTH as GATE; G-MOUTH-N v2 governs N.
- B14c s3: pads 14.28 / 8.14 recorded as accepted; C02 W watch line.
- carried from r9/c disposition: G-JOINT v7 CHAMF_EXCL, ASM r5 allow-list, C02 W fallback GATE, PEG-FIT b9 -> b10.
usage: gather_lines_r9c.py"""
import re
from pathlib import Path

import os; C = Path(os.environ.get("G1_RUN_DIR") or Path(__file__).resolve().parent); G = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear/g1/r9"); R8 = G.parent / "r8"; BN = G / "b-nleg"; T = __import__("json").loads((Path(__file__).resolve().parents[3] / "config.json").read_text())["prod"]; LBL = "r9c"
B10 = G.parents[2] / "air" / "b10" / "gates" / "sock.log"
RET = ("INFO G-MOUTH(box) N retired by B14c (s2: the B10 box mouth has no key chamfer, so since the B14b flat it compares the flange with a key "
       "corner that does not exist - false negative for N by construction; G-MOUTH-N v2 governs N, below; the four main legs keep B10 G-MOUTH as GATE; not counted) ")
import json, hashlib
JF136 = C / "joint_f136j.log"
JFILE = "joint_f136j.log" if JF136.is_file() and "JOINT EXIT" in JF136.read_text() else "../c/joint_v7x.log"
IF136 = C / "insert_reg_f136j.log"
IFILE = "insert_reg_f136j.log" if JFILE.startswith("joint_f136j") and IF136.is_file() and "INSERT EXIT" in IF136.read_text() else "insert_reg_f128.log"
SRC = [
    ("N11 G-JOINT-GEOM (r9/e/g_joint_geom.py): the joint gate geometry module (config joint_gates -> srcp, B14h tenon shear) vs the r9/e N-leg STL; control: the old unsheared g1/r9/src geometry", "C:g_joint_geom.log"),
    ("N11 measured members (r9/e/g_members.py; replaces the constant-only MIN-MEMBER, now INFO): N doors, W door slab, N hub discs on the STLs and the deposited G-code, thinned controls", "C:g_members.log"),
    ("r9/e B14h gates (r9/e/g_r9e.py): G-NLG-IFACE on horizontal body-Z sections (controls: shear started at Z 19.80, B14h K3 5.0 deg), G-JOINT-KEY >= 0.30 wrong hand / 180 turn along the 8.5 deg insertion path in the B14h f137 void (controls: unkeyed void, v1 key), P5-SLICE (kit P5 = gear P1 G1W; controls: isolated start, support), BYTE-ID (P2/P3 and every non-N STL vs r9/d)", "C:g_r9e.log"),
    ("G1 production gates (r6/pin v4 sockets, n10v6 airframe; B14 hang/table) on r9/e/prod (= r9/c/asmfix torque-link cap clip + B14b N-leg m045 white 6a812bd3)", "C:gates_prod.log"),
    ("G-STOP v2 / G-REARLOW (B14 s1.2/s1.3; deposited seats; controls r8/f pads, +0.30 stock, K1 r8/f @15, K2 r8/f @10, K3 k3pad @15) on r9/e/prod", "SUP:rearlow_prod.log"),
    ("r9/e seat-solved (pin seated in the deposited bore before the stop; r9/e/g_r9e_seat.py -> r9/e/seat): G-STOP v2 / G-REARLOW at the b10 S-AXIS 14.88 with controls", "C:rearlow_seat.log"),
    ("T-STANCE / N-SHARE / G-GND on r9/e/prod (r9/c/t_stance_r9c.py; B14c s1: G-GND B control = pin 6.0 forward along the beam, fallback +0.5 to 8.0; "
     "the B12 s1 pivot-rise curve is INFO; W control +4.0 and the 2.0 threshold unchanged)", "SUP:tstance_prod.log"),
    ("r9/e seat-solved T-STANCE / N-SHARE / G-GND (r9/e/seat)", "C:tstance_seat.log"),
    ("T-STANCE control: pad giving a stop at body +1.0 (round r9/t1pad) must fail (re-run with r9/c/t_stance_r9c.py)", "T1:tstance_t1pad_c.log"),
    ("G-JOINT group bound to the shipping plate G1W (P1 sha in every line; tenons WR/WL/BR/BL-leg-upper + N-leg m045 on G1W): sockets re-read with air/work/sock_dep.py CHAMF_EXCL from " + ("the final fore f136j (air/a2/b15/f136j/fore.gcode.3mf)" if JFILE.startswith("joint_f136j") else "f128 (r9/c/joint_v7x.log; f136j re-read not finished)") + ", n10v7.npz. The r6-shadow group in the production gates above is INFO. B14h: the r9/e N-leg tenon is sheared 8.5 deg for the f137 void, so its lines in the old f136j vertical void are K4 (must FAIL) or superseded by B14h gate 4; G-INSTALL in the f137 void (K1/K2) is air-owned, pending f137", "JV7:" + JFILE + ""),
    ("G-INSERT-REG registered insertion (challenger r2 item 5; r9/e/g_insert_reg.py = r9/d copy): seated CAD tenons of plate G1W registered on the CAD socket centre, "
     "straight insertion through the same deposited socket walls; GATE = no collision (clearance >= 0 on every walled layer); the full-height 0.10 +-0.03 "
     "fit is INFO (reported as is); control = tenon +0.10 per side", "JV7:" + IFILE),
    ("N-leg CAD gates on the B14b m045 N-leg (r9/b-nleg logs; r9/e: alloy d8f2fda5 byte-identical; the white N-leg differs from m045 6a812bd3 only above Z_L 19.935 (B14h tenon shear; identical below to 1e-6, g_r9e G-NLG-IFACE), so the r9/b lines below the land carry over; the r9/b vertical-tenon G-NLG-IFACE lines are retired by B14h)", "BN:logs/nleg_cad10_b.log"),
    ("", "BN:logs/nleg_iface_1921.log"),
    ("", "BN:logs/flange_r9b.log"),
    ("", "BN:logs/flange_K-F+0.20.log"),
    ("N-leg CAD negative controls", "R8:nleg_ctl_r7.log"),
    ("", "R8:nleg_ctl_tenon.log"),
    ("", "R8:nleg_ctl_flare.log"),
    ("", "R8:nleg_ctl_tlapex.log"),
    ("", "R8:nleg_ctl_brext.log"),
    ("", "R8:nleg_ctl_br50.log"),
    ("", "BN:logs/nleg_ctl_flare_b.log"),
    ("", "BN:logs/nleg_ctl_tenon_b.log"),
    ("N-leg deposited gates (plate 1 G-code, r9/e/prod)", "C:nleg_dep_%s.log" % T),
    ("N-leg deposited controls (r7/d)", "R8:nleg_dep_ctl_r7.log"),
    ("G-NLG-STRAIGHT (re-based per B13 s1.1) on r9/e/prod", "C:nlgs_%s.log" % T),
    ("G-MOUTH-N v2 (kit-b14 P1F, challenger method; B13d guard min >= +0.25) - governs N (B13a, B14c s2)",
     "MOUTH:mouth_v2_b14_%s.log:a3/kit-b14.gcode.3mf:mouth_v2_b14_gl_g.log:mouth_v2_b14_b.log" % T),
    ("G-MOUTH-N v2 on the newest air print (f125; guard min >= +0.25)", "MOUTH:mouth_v2_f125_%s.log:f125/fore.gcode.3mf:mouth_v2_air_gl_g.log:mouth_v2_f125_b.log" % T),
] + ([("G-MOUTH-N v2 on the shipping fore f136j (air/a2/b15/f136j/fore.gcode.3mf, c330af23; r9/work/mouth_m.py unchanged; guard min >= +0.25; "
       "controls ctl_f010, r7, K6 m 0.15 re-run on the same f136j opening)", "M136:mouth_v2_f136j_%s.log" % T)]
     if (C / ("mouth_v2_f136j_%s.log" % T)).is_file() and "mouth f136j EXIT 0" in (C / ("mouth_v2_f136j_%s.log" % T)).read_text() else []) + [
    ("G-BLG-BRACE v3 (B13e; lug + flat top; fallback-1 end X 188.60; controls r8/g, lug +0.24, top +1 layer, end X 190.60) on r9/e/prod", "C:brace_v3_%s.log" % T),
    ("mg C01 G-FIT v2 (r9/e/prod)", "C:mg_c01_%s.log" % T),
    ("mg C02 concealment at the B14 hang pose (r9/e/prod). W: B13 C02 primary 0.05 is INFO because the trim check is infeasible; the GATE is the ruled "
     "W fallback <= 0.75 ('Fallback: if the trim cannot keep G-STOP, disclose the W tail as a <= 0.75 mm2 pivot-hardware cue (B1 option (b) precedent), "
     "with the measured mm2 in README.'), control = the ruled B1 W arm 6.77. B lines retired by B13d s1 -> G-CONCEAL v3-B below", "C02C:mg_c02_seat.log"),
    ("G-CONCEAL v3-B (B13d s1; beam prism = cheeks continuous through the pin station x band -1.45..+1.10 +-0.05; K1, K2, K4) on r9/e/prod", "C:c02v3b_seat.log"),
    ("G-CONCEAL v3-B K3 (B tail contact patch at arm 6.77 must fail G-STOP; round r9/c2_k3 on the r9 pads)", "K3:gates_c2_k3.log"),
    ("mg C03 BTA tip (r9/e/prod)", "C:mg_c03_%s.log" % T),
    ("mg C06 tread flat (r9/e/prod)", "C:mg_c06_%s.log" % T),
    ("tyres (r9/e/prod)", "C:tyres-r9c.log"),
    ("tyres control (r4 square shoulder)", "tyres-ctl-r4a.log"),
    ("colour (r9/e/prod)", "C:colour_%s.log" % T),
    ("ltyre main (r9/e/prod)", "C:ltyre_%s.log" % T),
    ("asmcheck r5 (r9/e/prod; allow-list r9/c/asm-allow.json) - superseded by r6 below", "SUP:asmcheck_r5_%s.log" % T),
    ("ASM-INTERFERENCE r6 (challenger r2 item 2: ONE connected overlap inside the frozen stop/pad face neighbourhoods; planted lens controls)", "C:asmcheck_r6_prod.log"),
    ("r9/d rod-top trim (conductor ruling): G-RIDGE-END (lower print layer 1.16-1.28 on the B rod ends >= 0.05 below the printed gland plane), "
     "G-FROZEN geometry diff prod vs prod-pre-rodtop (spigot, tenons, seating datum frozen), r9/c-ridge controls (r9/e/g_ridge_r9e.py = r9/d copy; G-FROZEN allow-list + the 2 N-leg white STLs, B14h)", "C:g_ridge_r9e.log"),
    ("r9/d new gates (challenger r2 items 1, 3, 4) re-run on r9/e/prod: G-GLAND-DEP two-sided deposited lower^upper, G-SEAT pin/bore non-penetration, G-REARLOW-TYRE (r9/d/g_r9d.py; challenger reader modules frozen in r9/d/val)", "C:g_r9e_seat.log"),
    ("centred seat (r9/e/prod)", "C:centred_%s.log" % T),
    ("S-STAND shadow re-run: stand b9/s1 deposits (10 deg) vs the r9/a gear (INFO only: b9 is superseded by B14; its PEG-FIT is superseded by the "
     "15 deg stand b10 line quoted below, %s)" % B10, "STAND:stand_a.log"),
    ("ready (r9/e/prod)", "C:ready_%s.log" % T),
]
import zipfile   # N11: P1 sha read from the round's plate 1 G-code (was the literal b65caa3c6802 = config ref.p1_sha12)
P1SHA = hashlib.sha256(zipfile.ZipFile(C / T / "sliced.3mf").read("Metadata/plate_1.gcode")).hexdigest()[:12]
SEL = lambda l: (l.lstrip().startswith(("GATE", "CONTROL", "FALLBACK", "CTL", "INFO", "REPORT", "CHECK", "G-BLG-BRACE", "G-CONCEAL v3-B:"))
                 or "EXIT" in l or "NEGATIVE CONTROL" in l or " -> PASS" in l or " -> FAIL" in l
                 or l.rstrip().endswith((" PASS", " FAIL")) or "failure(s)" in l)
out = ["# r9/e production (B14h: r9/e/prod = r9/d/prod with only the N-leg tenon sheared tan(8.5 deg) above Z_L 19.935; r9/d = r9/c/prod + torque-link cap cut + rod-top trim) gate and control lines"]
for title, fn in SRC:
    if title:
        out.append(""); out.append("## " + title)
    if fn.startswith("MOUTH:"):
        _, fn, ref, ctl, k6 = fn.split(":")
        txt = (C / fn).read_text()
        m = re.search(r"%s: min margin ([-\d.]+) at \(([-\d.]+), ([-\d.]+)\); uncovered ([\d.]+) mm2; fp area ([\d.]+); layers (\[.*?\])" % LBL, txt)
        a = re.search(r"mouth area ([\d.]+)", txt)
        mm, un = float(m.group(1)), float(m.group(4))
        out.append("# source: r9/e/%s" % fn)
        out.append("GATE G-MOUTH-N v2 %s %s: r9/e/prod plate 1 vs %s P1F keyed opening %.4f mm2: uncovered %.6f mm2 (0.000), min margin %+.4f at (%s, %s) (>= +0.25, B13d guard); fp %s mm2, layers %s" % (
            LBL, "PASS" if (mm >= 0.25 and un <= 0.0) else "FAIL", ref, float(a.group(1)), un, mm, m.group(2), m.group(3), m.group(5), m.group(6)))
        for l in (R8 / ctl).read_text().splitlines():
            if l.startswith("CONTROL"):
                out.append(l.replace("(>= +0.20)", "(>= +0.25)") + " [control rounds unchanged; lines from r8/%s]" % ctl)
        k = re.search(r"K6_m015: min margin ([-\d.]+) at \(([-\d.]+), ([-\d.]+)\); uncovered ([\d.]+) mm2; fp area ([\d.]+)", (BN / "logs" / k6).read_text())
        kv = float(k.group(1))
        out.append("CONTROL G-MOUTH-N v2 K6 m 0.15 (B14b flat 0.30 closer than m045) %s: r9/b-nleg/k6_m015 plate 1 vs %s P1F: uncovered %s mm2, min margin %+.4f at (%s, %s) (>= +0.25); fp %s mm2 [r9/b-nleg/logs/%s]" % (
            "NEGATIVE CONTROL OK (fails as required)" if kv < 0.25 else "CONTROL DID NOT FAIL", ref, k.group(4), kv, k.group(2), k.group(3), k.group(5), k6))
        continue
    if fn.startswith("M136:"):
        fn = fn.split(":", 1)[1]
        txt = (C / fn).read_text()
        a = re.search(r"mouth area ([\d.]+)", txt)
        out.append("# source: r9/e/%s" % fn)
        for lab, what in (("r9c", None), ("ctl_f010", "r6/ctl_f010"), ("r7", "r7/d"), ("K6_m015", "r9/b-nleg/k6_m015 (B14b flat 0.30 closer than m045)")):
            m = re.search(r"%s: min margin ([-\d.]+) at \(([-\d.]+), ([-\d.]+)\); uncovered ([\d.]+) mm2; fp area ([\d.]+); layers (\[.*?\])" % lab, txt)
            mm, un = float(m.group(1)), float(m.group(4))
            ok = mm >= 0.25 and un <= 0.0
            body = "plate 1 vs f136j/fore.gcode.3mf P1F keyed opening %.4f mm2: uncovered %.6f mm2 (0.000), min margin %+.4f at (%s, %s) (>= +0.25, B13d guard); fp %s mm2, layers %s [plate G1W %s; fore f136j c330af23]" % (
                float(a.group(1)), un, mm, m.group(2), m.group(3), m.group(5), m.group(6), P1SHA)
            if what is None:
                out.append("GATE G-MOUTH-N v2 f136j %s: r9/e/prod %s" % ("PASS" if ok else "FAIL", body))
            else:
                out.append("CONTROL G-MOUTH-N v2 f136j %s %s: %s" % (lab, "CONTROL DID NOT FAIL" if ok else "NEGATIVE CONTROL OK (fails as required)", what + " " + body))
        continue
    pre, name = fn.split(":", 1) if ":" in fn else ("", fn)
    base = {"R8": R8, "C": C, "SUP": C, "C02C": C, "JV7": C, "T1": C, "BN": BN}.get(pre, G)
    f = base / name
    if not f.is_file():
        out.append("(missing: %s)" % fn); continue
    out.append("# source: %s" % (f.relative_to(G.parent) if f.is_relative_to(G.parent) else f.relative_to(C.parents[1])))
    ls = [l.rstrip() for l in f.read_text(errors="replace").splitlines()]
    if pre == "K3":
        for l in ls:
            if l.startswith("GATE G-STOP B"):
                ok = l[5:].split()[2] == "FAIL"
                out.append("CONTROL G-CONCEAL v3-B K3 %s: %s -> %s" % (l[5:15].strip(), l[5:], "NEGATIVE CONTROL OK (fails as required)" if ok else "CONTROL DID NOT FAIL"))
        continue
    if pre == "T1":
        for l in ls:
            if l.startswith("GATE T-STANCE"):
                ok = l.split()[2] == "FAIL"
                out.append("CONTROL T-STANCE +1.0 stop (t1pad, B14 s1.2): %s -> %s" % (l[5:], "NEGATIVE CONTROL OK (fails as required)" if ok else "CONTROL DID NOT FAIL"))
        continue
    sel = [l for l in ls if SEL(l)]
    if pre == "JV7":
        sel = [l for l in sel if not l.startswith("JOINT EXIT")]
        K4 = "CONTROL K4 (B14h: the r9/e 8.5 deg N tenon in the old f136j vertical void must FAIL) "
        s4 = []
        for l in sel:
            if re.match(r"GATE G-(JOINT|INSERT-REG) N(-leg)? FAIL", l):
                l = K4 + l[5:] + " -> NEGATIVE CONTROL OK (fails as required)"
            elif re.match(r"GATE G-(JOINT|INSERT-REG) N(-leg)? PASS", l) and re.match(r"GATE G-(JOINT|INSERT-REG) N(-leg)? ", l).group(1) in ("JOINT", "INSERT-REG"):
                l = K4 + l[5:] + " -> CONTROL DID NOT FAIL"
            elif l.startswith("GATE G-JOINT-KEY N-leg"):
                l = "INFO SUPERSEDED by B14h gate 4 (vertical insertion of a tenon sheared 8.5 deg; G-JOINT-KEY 8.5 along the insertion path in r9/e/g_r9e.py governs) " + l
            elif l.startswith("CONTROL G-INSERT-REG N tenon"):
                l = "INFO (control of the N G-INSERT-REG line, which is the K4 control in r9/e) " + l
            elif l.startswith("CHECK N-LEAN"):
                l = "INFO (old f136j vertical void) " + l
            s4.append(l)
        sel = [l.replace("(r9/d/prod, plate G1W)", "(r9/e/prod, plate G1W; 'r9/d/prod' label hardcoded in the copied script)") for l in s4]
        sel = [(l + " [plate G1W %s; %s]" % (P1SHA, "fore " + __import__("json").loads((Path(__file__).resolve().parents[3] / "config.json").read_text())["sock_label"] if JFILE.startswith("joint_f136j") else "fore f128")) if l.startswith(("GATE", "CONTROL")) else l for l in sel]
        fx = lambda l: re.search(r"; (\d+)/(\d+) layers with a side outside", l)
        sel = [(l + " -> FULL-HEIGHT FIT NOT MET on %s/%s layers (reported as is)" % fx(l).groups()) if (l.startswith("INFO G-FIT-FULL") and fx(l) and int(fx(l).group(1)) > 0) else l for l in sel]
    if pre in ("BN", "R8"):
        sel = [("INFO RETIRED by B14h (vertical-tenon IFACE vs r7/r8 at Z >= 19.88; the r9/e tenon is sheared above 19.935 by ruling; "
                "B14h G-NLG-IFACE in r9/e/g_r9e.py governs) " + l) if re.match(r"(GATE|CONTROL) G-NLG-IFACE", l) else l for l in sel]
    if pre == "C" and name == "g_r9e.log":
        sel = [l for l in sel if not l.startswith("G_R9E EXIT")]
    if pre == "SUP":
        sel = ["INFO SUPERSEDED (centred-seat / r5 model; the r9/e seat-solved or r6 run below governs) " + l for l in sel]
    if pre == "C" and name.startswith("nlgs_"):
        sel = [l.replace("; G-JOINT/G-INSERT/G-JOINT-KEY N on sockets v4: see the main gate lines", "") for l in sel]
    if pre == "C" and name == "g_r9e_seat.log":
        sel = [("INFO (solve; G-STOP v2 on r9/d/seat above governs) " + l) if l.startswith("GATE G-STOP v2 seat-solved") else l for l in sel]
    if pre == "C" and name.startswith("gates_"):
        sel = [("INFO r6-SHADOW (pin/v4 sockets; superseded by the G1W-bound group below, challenger r2) " + l) if re.match(r"(GATE|CONTROL) G-(JOINT|JOINT-YAW|JOINT-KEY|INSERT|MOUTH) ", l) else l for l in sel]
    sel = [(RET + l) if l.startswith("GATE G-MOUTH N-leg") else l for l in sel]
    if pre == "C" and name.startswith("gates_"):
        n_box = sum(l.startswith(RET) for l in sel)
        sel = [("INFO (B14c s2) " + l + " [the only failure is the retired box G-MOUTH N line above]") if (re.search(r"gates \S+: 1 failures", l) and n_box == 1) else l for l in sel]
        fl = [l for l in ls if re.match(r"GATE \S+ \S+ FAIL", l)]
        sel.append("INFO r9/e gates_prod.log failures %d = %s (all INFO above: r6-shadow N G-JOINT / G-JOINT-KEY, superseded by B14h; box G-MOUTH N retired by B14c s2)" % (
            len(fl), "; ".join(" ".join(l.split()[1:3]) for l in fl)))
    if pre == "C02C":
        s2 = []
        for l in sel:
            if re.match(r"(GATE )?G-CONCEAL v3 B[RL]", l):
                l = "INFO RETIRED (B13d s1: B is gated by G-CONCEAL v3-B) " + l
            elif re.match(r"G-CONCEAL v3 W[RL] (table|hang) \S+: .* -> FAIL$", l):
                l = "INFO PRIMARY 0.05 (B13 C02: trim check below shows the stop patch alone > 0.05, so the ruled W fallback <= 0.75 gates; 0.05 unchanged) " + l
            else:
                m = re.match(r"G-CONCEAL v3 (W[RL]) FALLBACK \(B13 C02\): (.*max ([\d.]+), <= 0\.75.*) -> PASS \(disclosed\)$", l)
                if m:
                    l = "GATE G-CONCEAL v3 %s W-FALLBACK %s (B13 C02 W fallback, disclosed; <= 0.75 mm2): %s" % (m.group(1), "PASS" if float(m.group(3)) <= 0.75 else "FAIL", m.group(2))
                elif l.startswith("CTL B1 W arm 6.77"):
                    v = max(float(x) for x in re.findall(r"owner ([\d.]+)", l))
                    l = l.replace("CTL B1 W arm 6.77", "CONTROL G-CONCEAL v3 W-FALLBACK (B13 C02 ruled control B1 W arm 6.77, untrimmed tail)") + \
                        " [vs the 0.75 fallback: owner max %.4f %s]" % (v, "> 0.75 -> NEGATIVE CONTROL OK" if v > 0.75 else "CONTROL DID NOT FAIL")
            s2.append(l)
        sel = s2
        wf = {m.group(1): float(m.group(2)) for m in (re.match(r"GATE G-CONCEAL v3 (W[RL]) W-FALLBACK .*?max ([\d.]+)", l) for l in sel) if m}
        if wf:
            w = max(wf.values())
            sel.append("INFO B14c s3 WATCH C02 W: W fallback max %s = %.4f vs the disclosed <= 0.75 (margin %.3f); any further W pad or tail change must re-run C02 first" % (
                " / ".join("%s %.4f" % kv for kv in sorted(wf.items())), w, 0.75 - w))
    if pre == "STAND":
        b10 = [l.rstrip() for l in B10.read_text().splitlines() if "PEG-FIT" in l]
        sel = [("INFO SUPERSEDED (b9 10-deg stand PEG-FIT; superseded by the b10 15-deg stand line below) " + l) if l.startswith("GATE PEG-FIT") else l for l in sel]
        sel += ["INFO b10 PEG-FIT (stand builder, %s): %s" % (B10, l) for l in b10]
    out += sel if sel else ["(no GATE/CONTROL lines; tail) " + (ls[-1] if ls else "")]

# B14c s3: pads accepted (values read back from the lines above)
seat = dict(re.findall(r"^GATE G-STOP v2 (\w\w) PASS: deposited hang seat ([\d.]+)", "\n".join(out), re.M))
thw = dict(re.findall(r"^GATE G-REARLOW (\w\w) PASS: theta_w ([-\d.]+)", "\n".join(out), re.M))
c2 = [float(x) for x in re.findall(r"^GATE G-CONCEAL-2 \w\w PASS .*?aft of the aft / fore of the front disc ([\d.]+) mm2", "\n".join(out), re.M)]
k3 = re.findall(r"^CONTROL G-REARLOW K3 \w\w: .*?theta_w ([-\d.]+)", "\n".join(out), re.M)
s30 = re.findall(r"^CONTROL G-STOP v2 (\w\w) \+0\.30 stock on the new pad: hang ([\d.]+)\.\.([\d.]+)", "\n".join(out), re.M)
t1 = sum(l.startswith("CONTROL T-STANCE +1.0 stop") and "NEGATIVE CONTROL OK" in l for l in out)
out += ["", "## B14c s3: r9 pad angles (binding: G-STOP v2 body +4.0 +-1.0 deposited)",
        "INFO B14c s3 PADS ACCEPTED: MG_PAD_DW 14.28 / MG_PAD_DB 8.14 deg (ruled 14.1 / 8.0 = B14 s1.1 lead estimates; one measured-slope recalibration, "
        "allowed by B14c s3). Conditions on r9/e/prod: G-STOP v2 seats %s deg body; G-REARLOW theta_w %s (-11.00 +-0.01); CONCEAL-2 max %.4f mm2; "
        "+0.30 stock controls %s FAIL; K3 theta_w %s FAIL; T-STANCE +1.0 pad control FAIL x%d; bogie STLs (pads, tail, B13d trim, slot) unchanged "
        "r9/a -> asmfix (r9/c/sha256-vs-r9a.txt) -> prod (dep_identity_prod.log 0.000000 mm2)" % (
            " / ".join("%s %s" % kv for kv in seat.items()), " / ".join("%s %s" % kv for kv in thw.items()), max(c2) if c2 else float("nan"),
            ", ".join("%s %s..%s" % s for s in s30), "/".join(k3), t1)]
out += ["", "## r9/e/prod vs r9/d/prod: plates and STLs (INFO)",
        "INFO r9/e plates: P1 G1W (kit-b15F P5, the N-leg plate) 280bbf7bafce -> b65caa3c6802 (the N-leg tenon shear); P2 G1A 9c0e950b7a89 and "
        "P3 C1 bfff1d5718da byte-identical to r9/d: the r9/e re-slice of the unchanged plates differs only in print order (r9/e/work/splice_r9e.py: "
        "plate 2 110812 / plate 3 58665 extrusion segments, 0 only-r9/d, 0 only-r9/e, 0 layers |dE| > 1e-4), so their plate G-code, md5, "
        "slice_info and result entries are taken from r9/d (raw re-slice kept in r9/e/reslice-raw); 83 of 85 STLs byte-identical (the 2 N-leg white STLs differ)"]
out += ["", "## r9/e/prod vs r9/d/prod (r9/e/build_e.sh STL comparison)"]
out += ["INFO " + l.rstrip() for l in (C / "build_e_prod.out").read_text().splitlines() if l.strip()][:40]
(C / "gate-lines.txt").write_text("\n".join(out) + "\n")
isg = lambda l: l.startswith("GATE") or ((" -> PASS" in l or " -> FAIL" in l) and not l.startswith(("CTL", "CONTROL", "INFO", "REPORT")))
n_g = sum(isg(l) for l in out); n_c = sum(l.startswith(("CONTROL", "CTL")) for l in out)
isf = lambda l: isg(l) and ((l.startswith("GATE") and " FAIL" in l.split(":")[0]) or " -> FAIL" in l)
n_f = sum(isf(l) for l in out)
bad = lambda l: "DID NOT FAIL" in l or "CONTROL BROKEN" in l or "PASSED (BAD)" in l or "MISSED" in l or "(missing:" in l
n_b = sum(bad(l) for l in out)
print("gate-lines: %d GATE (%d FAIL), %d CONTROL (%d not failing / missing) -> %s" % (n_g, n_f, n_c, n_b, C / "gate-lines.txt"))
for i, l in enumerate(out, 1):
    if isf(l):
        print("  FAIL %d:" % i, l[:150])
    if bad(l):
        print("  CONTROL NOT FAILING / MISSING %d:" % i, l[:150])
