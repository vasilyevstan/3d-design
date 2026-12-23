#!/usr/bin/env python3
"""Append the N7 final (kit-18) section to report-N7.md: narrative + verbatim gate/control lines + SHAs."""
import hashlib, os, re, sys, datetime

R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1"
REP = os.path.join(R, "report-N7.md")
PAT = re.compile(r"GATE|NEGATIVE CONTROL|CONTROL|RESULT|PASSED \(BAD\)")

LOGS = [
    ("A1/A2 (A4 rules) on u8-fb2 stand seats", "a1a2/u8-fb2-seated.log"),
    ("A3 matched-view gate on u8-fb2 stand seats", "a3/u8-fb2-seated.log"),
    ("G-WIDTH P4 p4-r8-fb2 (controls a-f)", "gwidth/p4-r8-fb2.log"),
    ("G-WIDTH (iii) chamfer-0 control", "gwidth/c-u7-ch0-BR.log"),
    ("G-JOINT-A6 stand u8-fb2", "gjoint-u8-fb2.log"),
    ("G-JOINT-A6 (ii) B snap-off twin u8-fb2-off06", "gjoint-u8-fb2-off06.log"),
    ("G-JOINT-A6 control summary u8-fb2", "gjoint-a6-ctrl-u8-fb2.log"),
    ("G-JOINT (ii) N-stand twin (u8)", "gjoint-u8-off06.log"),
    ("R3 flange read as-seated u8-fb2", "r3-a6-u8-fb2.log"),
    ("G-STAND gear rows u8-fb2", "stand/gear-u8-fb2.log"),
    ("Peg A5 s9 (A4 P-a/P-b/P-c, K1-K6)", "stand/a5-peg/peg-a5.log"),
    ("World bogie angles (views-u8)", "views-u8/angles.log"),
    ("G-TABLE / TOL u7 (s8 hard stop evidence)", "gtable-u7/gtable.log"),
    ("Kit-18 K-BYTES / B0 / G-COST / K-PROJ / P1-IDENTITY", "kit18/report-kit18.md"),
]
SHA_LOGS = ["gjoint-u7.log", "gjoint-u7-diagB0.075.log", "gjoint-u8-fb2.log",
            "gjoint-u8-fb2-off06.log", "a1a2/u8-fb2-seated.log"]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    narrative = open(os.path.join(R, "src/scripts/n7_report_final.md")).read()
    out = [narrative, "\n## F. Verbatim gate and control lines (final evidence)\n"]
    for title, rel in LOGS:
        p = os.path.join(R, rel)
        out.append(f"\n### {title}\n`{rel}`" + (f" sha256 `{sha(p)}`" if os.path.exists(p) else " (MISSING)") + "\n")
        if not os.path.exists(p):
            continue
        lines = [l.rstrip() for l in open(p, errors="replace") if PAT.search(l)]
        out.append("```\n" + "\n".join(lines) + "\n```\n")
    out.append("\n## G. Deposited-control log SHAs (A6 s1)\n")
    for rel in SHA_LOGS:
        p = os.path.join(R, rel)
        if os.path.exists(p):
            out.append(f"- `{rel}` `{sha(p)}`\n")
    mc = os.path.join(R, "gwidth/METHOD-CHANGES.md")
    out.append("\n## H. METHOD-CHANGES.md (G-WIDTH; verbatim)\n\n" + open(mc).read() + "\n")
    m = os.path.join(R, "kit18/out/SHA256SUMS.txt")
    out.append("\n## I. Kit-18 SHA256SUMS.txt (verbatim)\n```\n" + open(m).read() + "```\n")
    with open(REP, "a") as f:
        f.write("\n\n" + "".join(out))
    print("appended", REP, datetime.datetime.now().strftime("%H:%M"))


if __name__ == "__main__":
    sys.exit(main())
