"""G3/A3 P-COST on the packed kit: per-plate model+brim+support XY margin to the bed (>= 3.0), tools used (<= 4 colours),
stand <= 80 g, kit totals vs caps. Control: the stand plate shifted to 1.0 from the bed edge must FAIL the margin."""
import json, re, sys, zipfile
import numpy as np
KIT, TOT = sys.argv[1], sys.argv[2]
BED = 256.0
T = json.load(open(TOT)); slots = [p["slot"] for p in T["plates"]]


def scan(raw, shift=0.0):
    body = raw.decode(errors="ignore").split("; MACHINE_START_GCODE_END")[-1].split("; MACHINE_END_GCODE_START")[0]
    xs, role, tools = [], "", set()
    for line in body.splitlines():
        if line.startswith("; FEATURE:"): role = line[10:].strip(); continue
        mt = re.match(r"^\s*T(\d+)\s*$", line)
        if mt and int(mt[1]) < 16: tools.add(int(mt[1])); continue
        if line.startswith(("G1 ", "G2 ", "G3 ")) and " E" in line and "E-" not in line and "tower" not in role.lower() and "prime" not in role.lower():
            m = re.search(r"X([-\d.]+)", line); n = re.search(r"Y([-\d.]+)", line)
            if m and n: xs.append((float(m[1]) + shift, float(n[1])))
    a = np.array(xs); lo, hi = a.min(0), a.max(0)
    return min(lo.min(), BED - hi.max()), lo, hi, tools


out, bad = [], []
allt = set()
with zipfile.ZipFile(KIT) as z:
    raws = {i: z.read("Metadata/plate_%d.gcode" % i) for i in range(1, len(slots) + 1)}
for i, s in enumerate(slots, 1):
    mg, lo, hi, tl = scan(raws[i]); allt |= tl
    first = re.search(rb"M620 S(\d+)A", raws[i]); 
    out.append("  %-5s margin %.2f (XY %.1f,%.1f..%.1f,%.1f) tools %s" % (s, mg, lo[0], lo[1], hi[0], hi[1], sorted(tl)))
    if mg < 3.0: bad.append(s)
st = [p for p in T["plates"] if p["slot"] == "STAND"][0]
g_st = st.get("grams") or st.get("g")
tot = T["totals"]; caps = T["caps"]
ok = not bad and len(allt) <= 4 and tot["time_h"] <= caps["time_h"] and tot["grams"] <= caps["grams"] and tot["changes"] <= caps["changes"] and float(g_st) <= 80.0
print("\n".join(out))
print("GATE P-COST %s: kit %.2f h / %.2f g / %d changes (caps %.0f / %.0f / %d); colours used %d %s (<= 4); stand %.2f g (<= 80); min plate margin %.2f (>= 3.0)%s" % (
    "PASS" if ok else "FAIL", tot["time_h"], tot["grams"], tot["changes"], caps["time_h"], caps["grams"], caps["changes"], len(allt), sorted(allt), float(g_st),
    min(float(l.split("margin ")[1].split()[0]) for l in out), "" if not bad else " below: %s" % bad))
si = slots.index("STAND") + 1
mg0, lo, hi, _ = scan(raws[si]); mg1 = scan(raws[si], shift=(BED - 1.0) - hi[0])[0]
print("CONTROL P-COST-margin: STAND plate deposits shifted +X to 1.0 from the bed edge: margin %.2f (>= 3.0) -> %s" % (
    mg1, "NEGATIVE CONTROL OK (gate fails)" if mg1 < 3.0 else "CONTROL BROKEN"))
