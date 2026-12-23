"""A12 s2.3 T-CLIP overall verdict from tclip.json (written by n7_u11_tclip.py, which prints per-line verdicts but always exits 0).
usage: n7_u11_tclip_verdict.py tclip.json ; exit 1 if any u11 (a)/(b)/(c) fails or any control passes."""
import json, sys

d = json.load(open(sys.argv[1]))
ok = True
for u in ("BR-stand", "BL-stand"):
    r = d["u11 " + u]
    for k in ("a", "b", "c"):
        v = bool(r[k + "_ok"])
        ok &= v
        print("GATE T-CLIP %s (%s) %s" % (u, k, "PASS" if v else "FAIL"))
ctl = [("u10 BR-stand", "a"), ("u10 BR-stand", "c"), ("gap060 BR-stand", "b")]
for key, k in ctl:
    v = bool(d[key][k + "_ok"])
    ok &= not v
    print("CONTROL T-CLIP %s (%s) %s" % (key, k, "NEGATIVE CONTROL OK (fails)" if not v else "CONTROL PASSED (BAD)"))
for u in ("BR-stand", "BL-stand"):
    print("INFO LIP-ID %s strict byte-identity %s (xor u11-u10 %.2e mm3)" % (u, "PASS" if d["lip " + u]["ok"] else "FAIL", d["lip " + u]["xor_u11_minus_u10"]))
print("GATE T-CLIP overall %s" % ("PASS" if ok else "FAIL"))
sys.exit(0 if ok else 1)
