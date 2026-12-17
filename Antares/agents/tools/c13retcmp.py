"""c13 N2-RETURN (iii) comparison: per side, wing front top self-intersections <= c12's, the other N2 objects' topology no
worse than c12's, plus the build log's seal-drop monotone, BROW_A >= .80 and port invariants (N2.1 lines).
  python3 c13retcmp.py <c12_ret.json> <new_ret.json> [<build log>]"""
import json, sys, re
from collections import Counter
A = json.load(open(sys.argv[1])); B = json.load(open(sys.argv[2])); ok = True
for n, b in B["valid"].items():
    a = A["valid"][n]; worse = [k for k in ("open", "multi", "flipped", "collapsed", "tiny", "self_intersections", "empty") if b.get(k, 0) > a.get(k, 0)]
    cnt = lambda r: Counter((round(p[0] * 2) / 2, round(p[2])) for p in r["si_at"])
    bins = (cnt(b) - cnt(a)) if worse else Counter()
    print("N2RET (iii) %s: c12 si %d -> %d; topo %s%s" % (n, a["self_intersections"], b["self_intersections"],
          {k: (a[k], b[k]) for k in ("open", "multi", "flipped", "collapsed", "tiny")}, (" WORSE " + str(worse) + " new-crossing bins (x 0.5, z 1 finished) " + str(dict(bins.most_common(8)))) if worse else ""))
    ok &= not worse
if len(sys.argv) > 3:
    log = open(sys.argv[3]).read()
    mono = re.findall(r"N2 seal line side (-?1): .* monotone (\w+)", log); brow = [float(x) for x in re.findall(r"BROW A ([\d.]+) ahead", log)]
    port = re.findall(r"N2.1 port (\w): x (\S+), (\d+) opposed quads, (\d+) boundary edges, area (\S+)", log)
    gaps = re.findall(r"N2 J side (-?1) = (\d+), tip x (\S+), gap (\S+) design", log)
    pok = len(port) == 2 and all(int(b) == 2 * int(q) + 2 for _, _, q, b, _ in port)
    gok = len(gaps) == 2 and all(abs(float(g) - 2.405) <= .10 for *_, g in gaps)
    print("N2RET (iii) seal monotone", mono, "BROW_A", brow, "port", port, "J/gap", gaps)
    ok &= len(mono) == 2 and all(m == "True" for _, m in mono) and len(brow) == 2 and min(brow) >= .80 and pok and gok
print("N2RET (iii)", "PASS" if ok else "FAIL")
