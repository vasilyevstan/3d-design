"""d9: writes d9/n11-extra-lines.txt (the G1v2 item section, M1 / M3 dropped-item evidence, the BYTE-ID / G-FROZEN control note)
for tools/n11_lines.py.  usage: python d9/make_extra.py"""
import hashlib
import json
import re
from pathlib import Path

R11 = Path(__file__).resolve().parents[1]
C = R11 / "d9"
RD = R11 / "renders"
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def gl(p, pref=("GATE", "CONTROL")):
    p = Path(p)
    return [l.rstrip() for l in p.read_text().splitlines() if l.startswith(pref)] if p.is_file() else ["INFO MISSING %s" % p]


def info(tag, l):
    # evidence of a dropped / not-chosen variant: INFO, and the control-state words in lower case so the counters do not read them
    return "INFO %s %s" % (tag, l.replace("CONTROL BROKEN", "control broken").replace("DID NOT FAIL", "did not fail"))


def prov(d, prod):
    j = json.loads((RD / d / "swap.json").read_text())
    ms = j.get("meshes", [])
    same = [m["name"] for m in ms if (prod / "stl" / "body" / (m["name"] + ".stl")).is_file()
            and sha(prod / "stl" / "body" / (m["name"] + ".stl")) == m["new_sha256"]]
    return "INFO G-VIS provenance %s: %d meshes swapped from %s; sha256-identical to %s/stl/body: %d / %d%s" % (
        d, len(ms), "/".join(Path(j["src"]).parts[-2:]), "/".join(prod.parts[-2:]), len(same), len(ms),
        "" if len(same) == len(ms) else " (differ: %s)" % [m["name"] for m in ms if m["name"] not in same])


out = ["## N11 G1v2 wheels (S3/N11-lead-g1alt.md, binding; items/g1v2_wheels.py; IN d9): asymmetric dish with a vertical L1 lip wall; "
       "main hubcap R 0.75, lip R 1.238-1.625 vertical over Z 0-0.20, 40 deg flanks to the apex R 1.078 Z 0.391; nose wheels the same "
       "profile 0.05 smaller; the G1 (v1) drop line above is superseded by G1v2",
       "# source: d9/items/g1v2.grim.out (G-RIM v2 on the d9/prod G1A deposits), d9/items/g1v2.byte.out (G-BYTE-WHEEL vs d8), "
       "d9g/h075 / h080 / h070 (hubcap sweep, one run)"]
out += gl(C / "items" / "g1v2.grim.out") + gl(C / "items" / "g1v2.byte.out")
for h, f in (("0.80", "h080"), ("0.70", "h070"), ("0.75", "h075")):
    for l in gl(R11 / "d9g" / ("%s.grim.out" % f), ("GATE",)):
        out.append(info("G1v2 hubcap sweep R %s (%s):" % (h, "chosen = ruled default" if h == "0.75" else "not chosen"), l))
out += ["INFO G1v2 x M2: G-BRAKE on d9/prod (G1v2 + M2 together) is the M2 section above; the disc band r 2.30 +- 0.08 lies outside "
        "the G1v2 lip R <= 1.625, and the M2 per-gear G-VIS lines above are re-measured with G1v2 present (renders/m2d9-XX-pre = "
        "d9x/g1v2only bogies, -post = d9/prod bogies)"]
for g in ("WR", "WL", "BR", "BL"):
    out.append(prov("m2d9-%s-post" % g, R11 / "d9" / "prod"))
    out.append(prov("m2d9-%s-pre" % g, R11 / "d9x" / "g1v2only" / "prod"))
# G-VIS G1v2: g1alt rule = the r9e vs G1v2 difference at the owner side camera AND the table camera >= 2.0 mm2
gv = (RD / "d9" / "gvis-g1v2.txt").read_text()
area = {m.group(1): float(m.group(2)) for m in re.finditer(r"G-VIS G1v2 (\S+): .*area ([0-9.]+) mm2", gv)}
okv = area["gearside"] >= 2.0 and area["table-side"] >= 2.0
out += ["# source: renders/d9/gvis-g1v2.txt (before = r9e renders/before, after = renders/item-g1v2: the G1v2-only build d9x/g1v2only, "
        "22 wheels' STLs swapped); control: the N10-vs-N10 line in the boards section above (0 mm2)",
        "GATE G-VIS G1v2 side+table %s: owner side camera gearside %.3f mm2 and table camera table-side %.3f mm2 (each >= 2.0; "
        "g1alt 'G-VIS (unchanged rule)')" % ("PASS" if okv else "FAIL", area["gearside"], area["table-side"])]
out += ["INFO G-VIS per camera " + l.strip() for l in gv.splitlines() if l.startswith("G-VIS G1v2 ")]
out += [info("G-VIS G1v2 best-camera summary:", l) for l in gv.splitlines() if l.startswith("GATE G-VIS G1v2")]
out.append(prov("item-g1v2", R11 / "d9x" / "g1v2only" / "prod"))

# ---------------------------------------------------------------- M1
m1v2 = R11 / "d9x" / "m1v2.sweep2.out"
gv2 = RD / "gvis-d9-m1v2.txt"
out += ["", "## N11 M1 main torque links (addendum §2-M1 and Amendment M1-v2, binding): DROPPED, not in d9",
        "# source: d9x/m1.sweep.out (§2-M1 a sweep), d9x/m1fb1 (§2-M1 fallback), renders/gvis-d9-m1*.txt; M1-v2: d9x/m1v2 (NOSLICE "
        "build, only the 4 leg-lower alloy STLs differ vs d9/prod), d9x/m1v2.sweep2.out, renders/gvis-d9-m1v2.txt"]
for l in gl(R11 / "d9x" / "m1.sweep.out", ("GATE", "CONTROL", "INFO G-LINK-SWEEP candidate")):
    out.append(info("DROPPED (M1 §2-M1 a sweep, not in d9)", l))
for l in gl(RD / "gvis-d9-m1.txt") + gl(RD / "gvis-d9-m1a215.txt"):
    out.append(info("DROPPED (M1 §2-M1 G-VIS: fallback FB1 all 4 gears; a 2.15 WR and BL; not in d9)", l))
out.append("INFO DROPPED (M1 FB1 G-WIDTH-LINK, not used): W reads 9.000 with 0 stations (vacuous: no station qualified), B 0.790")
for l in gl(m1v2, ("GATE", "CONTROL", "INFO G-LINK-SWEEP-v2")):
    out.append(info("DROPPED (M1-v2, not in d9)", l))
for l in gl(gv2, ("GATE",)):
    out.append(info("DROPPED (M1-v2 G-VIS, not in d9)", l))
if gv2.is_file():
    out += [info("DROPPED (M1-v2 G-VIS per camera, not in d9)", l.strip()) for l in gv2.read_text().splitlines() if l.startswith("G-VIS ")]
for g in ("WR", "WL", "BR", "BL"):
    if (RD / ("item-m1v2-%s" % g) / "swap.json").is_file():
        out.append(prov("item-m1v2-%s" % g, R11 / "d9x" / "m1v2"))
# d9 finishing: M1-v2 G-VIS at all 6 gvis cameras (adds gear-nose, table-side) and G-WIDTH v2 on the sliced M1-v2 build
gv6 = RD / "gvis-d9-m1v2-c6.txt"
out.append("# source (d9 finishing): renders/gvis-d9-m1v2-c6.txt (renders/item-m1v2c6-XX, script d9/m1v2_cams6.sh), "
           "d9x/m1v2s.width2.out (d9x/m1v2_width2.py on d9x/m1v2s = d9x/m1v2 built and sliced), d9x/m1v2s.width2.probe-BR.out")
for l in gl(gv6, ("GATE",)):
    out.append(info("DROPPED (M1-v2 G-VIS, 6 cameras incl. gear-nose and table-side; not in d9)", l))
if gv6.is_file():
    out += [info("DROPPED (M1-v2 G-VIS per camera, added cameras; not in d9)", l.strip()) for l in gv6.read_text().splitlines()
            if l.startswith("G-VIS ") and re.search(r" (gear-nose|table-side):", l)]
for g in ("WR", "WL", "BR", "BL"):
    if (RD / ("item-m1v2c6-%s" % g) / "swap.json").is_file():
        out.append(prov("item-m1v2c6-%s" % g, R11 / "d9x" / "m1v2"))
for l in gl(R11 / "d9x" / "m1v2s.width2.out", ("GATE", "CONTROL", "INFO G-WIDTH-LINK-v2")):
    out.append(info("DROPPED (M1-v2 G-WIDTH v2 on d9x/m1v2s; not in d9)", l))
out += [l.rstrip() for l in (C / "m1-summary.txt").read_text().splitlines()] if (C / "m1-summary.txt").is_file() else []

# ---------------------------------------------------------------- M3
out += ["", "## N11 M3 WLG brace knee knuckles (addendum §2-M3, Ø 1.60 x 1.80): DROPPED, not in d9 (ruled fallback 'drop'; ratified "
        "in Amendment M1-v2 §8)", "# source: d9x/m3.cad.out, d9x/m3.dep.out (build d9x/m1m3)"]
for l in gl(R11 / "d9x" / "m3.cad.out", ("GATE G-KNUCKLE-CAD",)) + gl(R11 / "d9x" / "m3.dep.out"):
    out.append(info("DROPPED (M3, not in d9)", l))
out += ["INFO M3 DROPPED: the deposited lower knuckle steps outward 74.9-76.2 deg (<= 45 needed); a 45 deg cone coaxial with braces "
        "leaning 37.8 / 42.9 deg leaves 90 - |lean - 45| = 82.8 / 87.9 deg overhang in CAD; a knuckle cone referenced to the vertical "
        "would be needed (not ruled)"]

# ---------------------------------------------------------------- control note
out += ["", "## N11 d9 control note (BYTE-ID N11 in g_r9e.py, G-FROZEN N11 in g_ridge_r9e.py)",
        "INFO the r9e-chain controls 'allow-list without m2' cannot fail once g1v2 is in the round: m2's allow-list (bogie alloy STLs) "
        "is a subset of g1v2's (all bogie + N-wheel STLs). Both controls now drop m2 and every item whose allow-list also covers m2's "
        "changed STLs (d9: g1v2), and a 'without g1v2' control was added; with no co-covering item (d8) they are unchanged. The first "
        "chain run is kept: d9/g_r9e.log.m2only-ctl and d9/g_ridge_r9e.log.m2only-ctl (0 STLs outside -> the old control did not fail)"]
(C / "n11-extra-lines.txt").write_text("\n".join(out) + "\n")
print("extra lines: %d" % len(out))
