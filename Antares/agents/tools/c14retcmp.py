"""c14 C14-4-RETURN (iii) validity, from c13ret.py readings (c12 and new) and the new build log:
  the four L/R lamp surround / lamp chin meshes non-empty, triangle counts within +-15 % of c12's;
  wing front top self-intersections L <= 499, R <= 466 (c12), with the new crossing bins;
  the seal line monotone, BROW_A >= 0.80, the N2.1 port invariants (boundary = 2 quads + 2), J gap 2.405 +- 0.10 design.
The c13 topology comparison of the other N2 objects is printed for the record.
  python3 c14retcmp.py <c12_ret.json> <new_ret.json> [<build log>]"""
import json, sys, re
from collections import Counter
A = json.load(open(sys.argv[1])); B = json.load(open(sys.argv[2])); ok = True
CAP = {"L wing front top": 499, "R wing front top": 466}
cnt = lambda r: Counter((round(p[0] * 2) / 2, round(p[2])) for p in r["si_at"])
for n, b in B["valid"].items():
    a = A["valid"][n]; topo = {k: (a.get(k, 0), b.get(k, 0)) for k in ("open", "multi", "flipped", "collapsed", "tiny", "empty")}
    line = "C14RET (iii) %s: tris c12 %d -> %d (%+.1f %%), si %d -> %d, topo %s" % (n, a["tris"], b["tris"], 100 * (b["tris"] - a["tris"]) / max(1, a["tris"]), a["self_intersections"], b["self_intersections"], topo)
    if n.endswith("lamp surround") or n.endswith("lamp chin"):
        g = b["tris"] > 0 and abs(b["tris"] - a["tris"]) <= .15 * a["tris"]; ok &= g; line += " | non-empty +-15%% %s" % ("PASS" if g else "FAIL")
    if n in CAP:
        g = b["self_intersections"] <= CAP[n]; ok &= g
        line += " | SI <= %d %s; new bins (x 0.5, z 1 finished) %s" % (CAP[n], "PASS" if g else "FAIL", dict((cnt(b) - cnt(a)).most_common(10)))
    print(line)
if len(sys.argv) > 3:
    log = open(sys.argv[3]).read()
    mono = re.findall(r"N2 seal line side (-?1): .* monotone (\w+)", log); brow = [float(x) for x in re.findall(r"BROW A ([\d.]+) ahead", log)]
    port = re.findall(r"N2.1 port (\w): x (\S+), (\d+) opposed quads, (\d+) boundary edges, area (\S+)", log)
    gaps = re.findall(r"N2 J side (-?1) = (\d+), tip x (\S+), gap (\S+) design", log)
    pok = len(port) == 2 and all(int(b) == 2 * int(q) + 2 for _, _, q, b, _ in port)
    gok = len(gaps) == 2 and all(abs(float(g) - 2.405) <= .10 for *_, g in gaps)
    mok = len(mono) == 2 and all(m == "True" for _, m in mono); bok = len(brow) == 2 and min(brow) >= .80
    print("C14RET (iii) seal monotone %s %s | BROW_A %s %s | port %s %s | J/gap %s %s" % (mono, mok, brow, bok, port, pok, gaps, gok))
    ok &= mok and bok and pok and gok
else:
    print("C14RET (iii) no build log: seal/BROW/port/gap not checked -> FAIL"); ok = False
print("C14RET (iii)", "PASS" if ok else "FAIL")
