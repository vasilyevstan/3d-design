"""N11 gate-lines finisher (idempotent): ROUND/gate-lines.txt = the chain gather (g1/r9/n11/gather_lines_r9e.py, run by
chain_n11.sh) + the N11 sections: item gates, G-VIS (with render provenance), G-INSTALL (air reader), the N-leg CAD re-run,
dropped / withdrawn items (INFO evidence from the earlier rounds), costs and caps, and the grep counts.
usage: python tools/n11_lines.py ROUND_DIR"""
import hashlib
import json
import re
import sys
from pathlib import Path

R11 = Path(__file__).resolve().parents[1]
C = Path(sys.argv[1]).resolve()
RD = C.name
MARK = "## ===== N11 gear items"
HEAD = "# N11 gear round %s" % RD
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lines(p, pref=("GATE", "CONTROL")):
    p = Path(p)
    return [l.rstrip() for l in p.read_text().splitlines() if l.startswith(pref)] if p.is_file() else ["INFO MISSING %s" % p]


base = (C / "gate-lines.txt").read_text().splitlines()
cut = [i for i, l in enumerate(base) if l.startswith(MARK)]
if cut:
    base = base[:cut[0]]
base = [l for l in base if not l.startswith(HEAD)]
while base and not base[-1].strip():
    base.pop()

items = [i for i in (C / "prod" / "build_args.txt").read_text().split("N11_ITEMS=")[-1].split()[0].split(",") if i]
out = ["%s (= the published N10 gear r9/e + items %s; the sections below titled r9/e are the N10 chain re-run on this round's "
       "prod; the N11 item, G-VIS, G-INSTALL and dropped-item sections are at the end, after '%s')" % (HEAD, ",".join(items), MARK)]
out += base + ["", MARK + " (round %s: %s) =====" % (RD, ",".join(items))]

out += ["", "## N11 G2 wing doors: G-DOOR-W (ruling §4) and G-DOOR-W+ (addendum taper) on %s/prod; controls: the r9e 1.00 brick, "
        "the CAD 0.40 squeeze, the ruling's 4.2 taper (round d3)" % RD, "# source: %s/g_door.log" % RD]
out += lines(C / "g_door.log")
out += ["", "## N11 M2 brakes: G-BRAKE (addendum) on the deposited G1A of %s/prod; controls: r9e G1A, the B-aft-braked variant d5c" % RD,
        "# source: %s/g_brake.log" % RD]
out += lines(C / "g_brake.log")

# ---------------------------------------------------------------- G-VIS
rd = R11 / "renders"
out += ["", "## N11 G-VIS (ruling §4: owner cameras at the N10 settings, before = the published N10 blend, after = the same blend with "
        "the item meshes swapped; changed px = max |dRGB| > 10/255; area = px x footprint^2 in model mm; gate >= 2.0 mm2 at the item's "
        "best camera; control N10 vs N10 = 0 mm2). G2 side: the addendum G-DOOR-W+ 'G-VIS side >= 2.0' at the owner side camera "
        "gearside (control: the ruling's 4.2 taper, d3). M2 per gear: addendum, gear-body-ams or the rear-low bogie close-up (board "
        "inputs gearside + gear626)"]
prov = []
for d in ("item-g2", "item-m2", "item-m2-BL", "item-m2-BR", "item-m2-WL", "item-m2-WR", "after-%s" % RD, "ctl-g2-d3taper", "ctl-n10"):
    sj = rd / d / "swap.json"
    if not sj.is_file():
        prov.append("INFO G-VIS provenance %s: no swap.json" % d)
        continue
    j = json.loads(sj.read_text())
    ms = j.get("meshes", [])
    if d.startswith("ctl-"):
        prov.append("INFO G-VIS provenance %s (control): %d meshes swapped from %s" % (d, len(ms), "/".join(Path(j["src"]).parts[-3:])))
        continue
    same = [m["name"] for m in ms if (C / "prod" / "stl" / "body" / (m["name"] + ".stl")).is_file()
            and sha(C / "prod" / "stl" / "body" / (m["name"] + ".stl")) == m["new_sha256"]]
    prov.append("INFO G-VIS provenance %s: %d meshes swapped from %s; sha256-identical to %s/prod/stl/body: %d / %d%s" % (
        d, len(ms), Path(j["src"]).parent.name + "/prod", RD, len(same), len(ms), "" if len(same) == len(ms) else
        " (differ: %s)" % [m["name"] for m in ms if m["name"] not in same]))
out += ["# source: renders/gvis-d7.txt (G2, M2 pooled: item passes from the d5 STLs), renders/gvis-g2-side.txt, renders/gvis-%s.txt "
        "(M2 per gear), renders/gvis-%s-boards.txt (all items, boards)" % (RD, RD)] + prov
for l in lines(rd / "gvis-d7.txt"):
    if re.match(r"GATE G-VIS (G2|M2) ", l):
        out.append(l)
    elif re.match(r"GATE G-VIS G5 ", l):
        out.append("INFO WITHDRAWN (ruling §4, not in %s) %s" % (RD, l))
out += lines(rd / "gvis-g2-side.txt")
out += [l for l in lines(rd / ("gvis-%s.txt" % RD)) if re.match(r"GATE G-VIS M2-(BL|BR|WL|WR) ", l)]
for f, pre in (("gvis-d7.txt", ("G-VIS G2 ", "G-VIS M2 ")), ("gvis-%s.txt" % RD, ("G-VIS M2-",)),
               ("gvis-%s-boards.txt" % RD, ("G-VIS N11-", "G-VIS N10-vs-N10 "))):
    out += ["INFO G-VIS per camera " + l.strip() for l in (rd / f).read_text().splitlines() if l.startswith(pre)]
out += lines(rd / ("gvis-%s-boards.txt" % RD))
EXTRA = C / "n11-extra-lines.txt"                           # round-specific item sections (d9 on), inserted before the costs
if EXTRA.is_file():
    out += ["INFO G-VIS boards: renders/%s/board-gear626.png (rear-low bogie close-up), renders/%s/board-gear-nose.png, "
            "board-gear-wing.png, board-gear-body.png (-ams), board-table-side.png, board-gearside.png; before = r9e (renders/before), "
            "after = %s (renders/after-%s)" % (RD, RD, RD, RD)]
else:
    out += ["INFO G-VIS boards: renders/N11-gear-ams.png (gear-nose / gear-wing / gear-body -ams), renders/N11-rearlow.png (rear-low "
            "bogie close-up: gearside + gear626), renders/N11-table.png (table-side), renders/gvis-ctl.png (N10 vs N10); before = r9e "
            "(renders/before), after = %s (renders/after-%s)" % (RD, RD)]

# ---------------------------------------------------------------- G-INSTALL
out += ["", "## N11 G-INSTALL >= 0.02 (ruling §4 no-regression; air-owned reader n10/air/work/g_install.py, run read-only on %s: "
        "--male %s/prod/sliced.3mf:1 --host air/a2/b15/f139c/fore.gcode.3mf:1 --spec f139c/a0-spec.json --deg 8.5); control: B14h K3, "
        "the N-leg male re-sheared to 5.0 deg (--male-shear 5.0)" % (RD, RD), "# source: %s/g_install.log, %s/g_install_ctl_k5.log" % (RD, RD)]
for l in (C / "g_install.log").read_text().splitlines():
    if l.startswith("%s INPUT" % RD):
        out.append("INFO G-INSTALL " + l)
    m = re.match(r"GATE %s (PASS|FAIL): (.*)" % re.escape(RD), l)
    if m:
        out.append("GATE G-INSTALL %s %s: %s" % (RD, m.group(1), m.group(2)))
for l in (C / "g_install_ctl_k5.log").read_text().splitlines():
    m = re.match(r"GATE \S+-ctl-k5deg (PASS|FAIL): (.*)", l)
    if m:
        out.append("CONTROL G-INSTALL K3 male-shear 5.0 deg %s: %s" % (
            "NEGATIVE CONTROL OK (fails as required)" if m.group(1) == "FAIL" else "CONTROL DID NOT FAIL", m.group(2)))

# ---------------------------------------------------------------- N-leg CAD
out += ["", "## N11 N-leg CAD re-run on %s/prod (r9/b-nleg/work/nleg_cad_b.py --only DIA,FLARE,TLINK,BRACE,STRESS; the N-leg STLs are "
        "byte-identical to r9/e in %s; the env-var controls are the gathered r8 / r9/b control lines above)" % (RD, RD),
        "# source: %s/nleg_cad_b.log" % RD]
out += lines(C / "nleg_cad_b.log")

# ---------------------------------------------------------------- dropped / withdrawn
out += ["", "## N11 dropped / withdrawn items (evidence from the earlier rounds; not in %s; INFO only)" % RD]
for tag, f in (("G1 d1 (as ruled)", "d1/g_rim.log"), ("G1 d2 (fallback 1: depth / half-width 0.36)", "d2/g_rim.log"),
               ("G4 d4 (as ruled)", "d4/g_nlg.log"), ("G3 d4 (as ruled, alloy floors)", "d4/g_nlg.log"),
               ("G3 d5 (fallback 1: white floors)", "d5/g_nlg.log"), ("G3 d6 (fallback 2: body-Z side bevel)", "d6/g_nlg.log"),
               ("G5 d6 (deposited gate)", "d6/g_nlg.log")):
    key = tag.split()[0]
    for l in lines(R11 / f):
        if (key == "G1") or ("/%s" % key in l.split(":")[0]) or ("/%s-" % key in l.split(":")[0]):
            out.append("INFO %s %s" % (tag, l))
out += ["INFO G1 DROPPED after fallback 1 (§6): G-RIM FAIL 0/22 on d1 and d2 (deposited flank 46.4-54.7 deg > 45 and 6 hubcaps "
        "0.69-0.86 on d2); fallback 2 (N-wheels flat) leaves the 20 failing main wheels unchanged",
        "INFO G4 DROPPED (§6 G3-G5 order: drop G4 first): d4 unsupported 1.10 mm2 per barrel",
        "INFO G3 DROPPED after 2 fallbacks (addendum white floors; body-Z side bevel): d6 unsupported 0.0970 mm2 (worst 0.0685 at Z 7.545; "
        "the shallow bevel layers print one centreline bead, then a 2-bead loop deeper); width 2.4000 and pockets 0.279 / 0.281 pass",
        "INFO G5 WITHDRAWN by G-VIS (ruling §4): G-NLG-DETAIL/G5 PASS on d6, but the best owner camera shows 0.062 mm2 (< 2.0)",
        "INFO G6 WITHDRAWN by the lead addendum (A4)" + ("" if EXTRA.is_file() else
                                                         "; M1 and M3.3 (addendum queue after M2) not started: time box")]
if EXTRA.is_file():
    out += [""] + [l.rstrip() for l in EXTRA.read_text().splitlines()]

# ---------------------------------------------------------------- costs
out += ["", "## N11 costs and caps (tools/cost.py on the sliced plates, %s vs r9/e; ruling §5: G1A <= +12 colour changes and <= +5 min, "
        "G1W 0 changes)" % RD, "# source: %s/cost.txt" % RD]
out += ["INFO COST " + l for l in (C / "cost.txt").read_text().splitlines() if l.strip()]
cost = (C / "cost.txt").read_text()
def delta(plate):
    m = re.search(r"plate %d .*delta ([+-][0-9.]+) h / ([+-][0-9.]+) g / ([+-]\d+)\)" % plate, cost)
    return float(m.group(1)), float(m.group(2)), int(m.group(3))
d1, d2 = delta(1), delta(2)
ok = d2[2] <= 12 and d2[0] * 60 <= 5 and d1[2] == 0
out.append("GATE COST-CAPS %s %s: G1A (kit P6) %+d changes (<= +12), %+.1f min (<= +5); G1W (kit P5) %+d changes (0); G1W %+.1f min, "
           "%+.2f g; G1A %+.2f g" % (RD, "PASS" if ok else "FAIL", d2[2], d2[0] * 60, d1[2], d1[0] * 60, d1[1], d2[1]))

# ---------------------------------------------------------------- counts
isg = lambda l: l.startswith("GATE") or ((" -> PASS" in l or " -> FAIL" in l) and not l.startswith(("CTL", "CONTROL", "INFO", "REPORT")))
isf = lambda l: isg(l) and ((l.startswith("GATE") and " FAIL" in l.split(":")[0]) or " -> FAIL" in l)
bad = lambda l: "DID NOT FAIL" in l or "CONTROL BROKEN" in l or "PASSED (BAD)" in l or "MISSED" in l or "(missing:" in l
n_g, n_f = sum(map(isg, out)), sum(map(isf, out))
n_c, n_b = sum(l.startswith(("CONTROL", "CTL")) for l in out), sum(map(bad, out))
g_lit = sum(l.startswith("GATE") for l in out)
g_lit_f = sum(bool(re.match(r"GATE [^:]* FAIL\b", l)) for l in out)
c_ok = sum("NEGATIVE CONTROL OK" in l for l in out if l.startswith("CONTROL"))
out += ["", "## counts (this file)",
        "INFO COUNTS %d GATE (%d FAIL) and %d CONTROL (%d not failing or absent) by the gather rule; grep -c '^GATE' = %d, "
        "grep -cE '^GATE [^:]* FAIL' = %d, grep -cE '^(CONTROL|CTL)' = %d (%d with 'NEGATIVE CONTROL OK'; the rest are r9/e-format lines "
        "whose own text reads FAIL against the gate threshold), lines carrying a not-failing-control marker = %d" % (
            n_g, n_f, n_c, n_b, g_lit, g_lit_f, n_c, c_ok, n_b)]
(C / "gate-lines.txt").write_text("\n".join(out) + "\n")
print("gate-lines %s: %d GATE (%d FAIL), %d CONTROL (%d not failing / missing); grep ^GATE %d, ^GATE..FAIL %d" % (
    RD, n_g, n_f, n_c, n_b, g_lit, g_lit_f))
for i, l in enumerate(out, 1):
    if isf(l) or bad(l) or (l.startswith("GATE") and re.match(r"GATE [^:]* FAIL\b", l)):
        print("  CHECK %d: %s" % (i, l[:160]))
