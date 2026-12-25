"""C31b P3 gate step: the sealed C31 P3 verdicts carried by identity (conductor ruling D-C31b-SURR (2)).

P3 is out of C31b scope: its G-code must stay byte-identical to main 8caf095.  The C31 P3 gate stage (c31p3brim.py / c31f8curl /
c31f8probe) needs the run9-160 surrogate archive and the C31 P3 trial folders, which were deleted after C31 was published; the
gated object is unchanged, so the hash chain below is the gate and the C31 verdicts are carried, each tagged
"carried by identity (D-C31b-SURR)".

usage: c31p3carry.py PACK MAIN_PACK C31_CASE_JSON C31_REPORT_MD PIN_JSON OUT_JSON [--ctl-subject GCODE_3MF:PLATE ...]
  PACK          the C31b packed Boeing747.gcode.3mf (plate 3 = P3)
  MAIN_PACK     main 8caf095's Boeing747.gcode.3mf (the C31 published pack)
  C31_CASE_JSON the sealed C31 manifest (run82case c31case.json), REPORT the C31 FINAL-N3 report quoting every gate line
  PIN_JSON      data/c31b_p3_carry.json: the pinned SHA-256 of each link and the C31 p3 verdict counts
Gates (all must PASS):
  P3-IDENT   PACK plate_3.gcode == MAIN_PACK plate_3.gcode byte for byte, == the pinned C31 P3 plate G-code (0ba9eb54), and the
             plate-3 object names (slice_info) are equal; MAIN_PACK == the pinned C31 pack (1052ee99).
  P3-SEAL    C31_CASE_JSON file == its pin; its body re-hashes to its own manifest SHA (553076c3, self-signed) and seals the C31 P3
             bytes run79p3y/p3brim.gcode.3mf (e5171378) as a ship input; REPORT == its pin and names that manifest SHA and pack.
  P3-CHAIN   REPORT: the C31 pack gate PACK-BYTES PASS (every packed plate == its gated source, so pack plate 3 == e5171378:3) and
             the plate-3 table row carries the plate G-code SHA 0ba9eb54.
  P3-CARRY   every REPORT p3 row: gates PASS, controls NEGATIVE CONTROL OK, the step summary "G-RUN p3: rc 0 ... log verdict PASS";
             counts == the REPORT step table (20 verdict lines, 0 FAIL-tagged, 38 control lines, 38 NEGATIVE CONTROL OK, 0 BAD)
             and == the pin.  Each carried line is printed verbatim.
Controls (each must FAIL the gate set): main's plate 1 G-code as the P3 subject; the prior P3 slice (y 1.838, D-C31b-CTL-F);
  P3 G-code with one byte changed; a REPORT p3 gate line edited PASS -> FAIL (in memory); the C31 manifest body edited without a
  new SHA (K 1.25 -> 1.388889); --ctl-subject files (same as the second).
exit 0 only if every gate PASSes and every control FAILs.
"""
import copy
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import c31case as CC  # noqa: E402

TAG = "carried by identity (D-C31b-SURR)"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def plate(path, n):
    with zipfile.ZipFile(path) as z:
        g = z.read(f"Metadata/plate_{n}.gcode")
        si = z.read("Metadata/slice_info.config").decode()
    m = re.search(rf'<plate>\s*<metadata key="index" value="{n}"\s*/>(.*?)</plate>', si, re.S)
    names = sorted(re.findall(r'<object [^>]*name="([^"]+)"', m[1])) if m else None
    return g, names


def report_rows(text):
    rows = []
    for ln in text.splitlines():
        if ln.startswith("| p3 | "):
            parts = ln.split("|")
            if parts[2].strip() in ("gate", "control", "summary"):
                q = "|".join(parts[3:-1]).strip()
                rows.append((parts[2].strip(), q[1:-1] if q.startswith("`") and q.endswith("`") else q))
    return rows


def report_counts(text):
    m = re.search(r"^\| p3 \| (\d+) \| (\d+) \| (\d+) \| (\d+) \| (\d+) \|$", text, re.M)
    return [int(x) for x in m.groups()] if m else None


def judge(subj_g, subj_names, main_bytes, main_g, main_names, case_bytes, rep_text, pin, out):
    res = {}
    # P3-IDENT
    ok_i = (subj_names is not None and len(subj_names) > 0 and subj_g == main_g and sha(subj_g) == pin["p3_plate_gcode_sha256"] and subj_names == main_names
            and sha(main_bytes) == pin["main_pack_sha256"])
    res["P3-IDENT"] = dict(ok=ok_i, subject_sha256=sha(subj_g), main_sha256=sha(main_g), pinned=pin["p3_plate_gcode_sha256"],
                           subject_names=subj_names, main_names=main_names, main_pack_sha256=sha(main_bytes))
    # P3-SEAL
    doc = json.loads(case_bytes)
    self_ok = CC.sha_bytes(CC.canon(doc["body"])) == doc["sha256"] == pin["c31_manifest_sha256"]
    src = [p for p, s in doc["body"]["inputs"].items() if p.endswith(pin["p3_source_suffix"])]
    src_ok = len(src) == 1 and doc["body"]["inputs"][src[0]] == pin["p3_source_sha256"] \
        and doc["body"]["input_roles"].get(src[0]) == "ship"
    rep_ok = sha(rep_text.encode()) == pin["c31_report_sha256"] and pin["c31_manifest_sha256"] in rep_text \
        and pin["main_pack_sha256"] in rep_text
    ok_s = sha(case_bytes) == pin["c31_case_file_sha256"] and self_ok and src_ok and rep_ok
    res["P3-SEAL"] = dict(ok=ok_s, case_file=sha(case_bytes) == pin["c31_case_file_sha256"], self_signed=self_ok,
                          p3_source_sealed_ship=src_ok, report_pinned=rep_ok)
    # P3-CHAIN
    pb = [ln for ln in rep_text.splitlines() if ln.startswith("| pack | gate |") and "GATE PACK-BYTES" in ln]
    row3 = re.search(r"^\| 3 \| P3 wings \+ engines \|.*`([0-9a-f]{16})` \|$", rep_text, re.M)
    ok_c = len(pb) == 1 and re.search(r"PASS \(7 plates vs the gated sources; differing \{\}\)", pb[0]) is not None \
        and row3 is not None and pin["p3_plate_gcode_sha256"].startswith(row3[1])
    res["P3-CHAIN"] = dict(ok=ok_c, pack_bytes_line=pb[0] if pb else None, plate3_row_sha=row3[1] if row3 else None)
    # P3-CARRY
    rows = report_rows(rep_text)
    gates = [q for k, q in rows if k == "gate"]
    ctls = [q for k, q in rows if k == "control"]
    summ = [q for k, q in rows if k == "summary"]
    g_pass = [q for q in gates if re.search(r":\s+PASS\b", q) and not re.search(r":\s+FAIL\b", q.split(": PASS")[0])]
    c_ok = [q for q in ctls if "NEGATIVE CONTROL OK" in q]
    s_ok = len(summ) == 1 and re.match(r"G-RUN p3: rc 0;.*changed during run \[\];.*log verdict PASS \[\]$", summ[0]) is not None
    counts = [len(gates), len(gates) - len(g_pass), len(ctls), len(c_ok), len(ctls) - len(c_ok)]
    ok_k = s_ok and counts == report_counts(rep_text) == pin["p3_counts"] and len(g_pass) == len(gates) and len(c_ok) == len(ctls)
    res["P3-CARRY"] = dict(ok=ok_k, counts=counts, report_counts=report_counts(rep_text), pinned=pin["p3_counts"], summary_ok=s_ok)
    if out:
        for q in gates:
            print(f"CARRIED p3 gate ({TAG}): {q}")
        for q in ctls:
            print(f"CARRIED p3 control ({TAG}): {q}")
        for q in summ:
            print(f"CARRIED p3 summary ({TAG}): {q}")
    return all(v["ok"] for v in res.values()), res


def main():
    a = sys.argv[1:]
    ctl_subj = [a[i + 1] for i, x in enumerate(a) if x == "--ctl-subject"]
    a = [x for i, x in enumerate(a) if x != "--ctl-subject" and (i == 0 or a[i - 1] != "--ctl-subject")]
    pack, mainp, casej, rep, pinj, outj = (Path(x) for x in a[:6])
    pin = json.loads(pinj.read_text())
    main_bytes = mainp.read_bytes()
    main_g, main_n = plate(mainp, 3)
    subj_g, subj_n = plate(pack, 3)
    case_bytes, rep_text = casej.read_bytes(), rep.read_text()
    ok, res = judge(subj_g, subj_n, main_bytes, main_g, main_n, case_bytes, rep_text, pin, True)
    for k, v in res.items():
        print(f"GATE {k} ({TAG}): {'PASS' if v['ok'] else 'FAIL'} " + json.dumps({x: y for x, y in v.items() if x != 'ok'},
                                                                                default=str)[:400])
    ctl = []

    def control(name, *args):
        okc, rc = judge(*args, False)
        bad = [k for k, v in rc.items() if not v["ok"]]
        print(f"CONTROL P3-CARRY {name}: {'PASS' if okc else 'FAIL'} failing {bad}" + ("" if okc else "  NEGATIVE CONTROL OK")
              + ("  NEGATIVE CONTROL BAD (DID NOT FAIL)" if okc else ""))
        ctl.append(dict(name=name, passed=okc, failing=bad))

    g1, n1 = plate(mainp, 1)
    control("c1 main's plate 1 G-code as the P3 subject", g1, n1, main_bytes, main_g, main_n, case_bytes, rep_text, pin)
    for cs in ctl_subj:
        p, _, n = cs.partition(":")
        gs, ns = plate(Path(p), int(n or 3))
        control(f"c2 {Path(p).parent.name}/{Path(p).name}:{n or 3} as the P3 subject ({sha(gs)[:12]})", gs, ns, main_bytes, main_g,
                main_n, case_bytes, rep_text, pin)
    gb = bytearray(subj_g)
    k = len(gb) // 2
    gb[k] = (gb[k] + 1) % 256
    control(f"c3 P3 G-code with byte {k} changed", bytes(gb), subj_n, main_bytes, main_g, main_n, case_bytes, rep_text, pin)
    i = rep_text.index("| p3 | gate |")
    j = rep_text.index(": PASS", i)
    control("c4 REPORT p3 gate line edited PASS -> FAIL", subj_g, subj_n, main_bytes, main_g, main_n, case_bytes,
            rep_text[:j] + ": FAIL" + rep_text[j + 6:], pin)
    d = json.loads(case_bytes)
    d2 = copy.deepcopy(d)
    d2["body"]["K"] = round(200 / 144, 6)
    control("c5 C31 manifest K edited without a new SHA", subj_g, subj_n, main_bytes, main_g, main_n,
            json.dumps(d2).encode(), rep_text, pin)
    broken = [c["name"] for c in ctl if c["passed"]]
    print(f"P3-CARRY SUMMARY: gates {'PASS' if ok else 'FAIL'} ({len(res)}); controls {len(ctl) - len(broken)}/{len(ctl)} FAIL as "
          f"required; broken {broken or 'none'}")
    outj.parent.mkdir(parents=True, exist_ok=True)
    outj.write_text(json.dumps(dict(ok=ok, gates=res, controls=ctl, controls_broken=broken, tag=TAG,
                                    inputs=dict(pack=str(pack), main_pack=str(mainp), case=str(casej), report=str(rep),
                                                pin=str(pinj))), indent=1, default=str))
    sys.exit(0 if ok and not broken else 1)


if __name__ == "__main__":
    main()
