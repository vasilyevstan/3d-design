"""A6 s1/s2 G-JOINT stand-set summary + deposited controls (exit 1 on any gate FAIL or CONTROL PASSED (BAD)).

usage: n7_a6_gjctrl.py GJ_LOG GJ_OFF06_LOG
  - main gate lines (stand units) and the in-script controls from GJ_LOG (N7_GJ_FCORR=1 run: corrected (f), (d), a/b/c/e/y);
  - (ii) snap-off 0.06 (N-stand, BR/BL-stand twins with the offset on top of the A6 delta, own CAD datum as in u7) from GJ_OFF06_LOG;
    must FAIL the gate; INFO: the same deposit against the u8 design seat;
  - deposited controls B-d1 (u7 gjoint, BR/BL-stand delta print -0.0386: real, insertion-free wrong deposit) and B-d2 (diagB run,
    BR only, delta print +0.0364: real, but shoulder blocked and tip 0, so not a free seated configuration), cited by SHA-256,
    read with the u8 comparator |residual| <= 0.03: must FAIL;
  - INFO: the u7 N-stand case old (f) 0.05 could not see (residual -0.030, (f) high PASSED (BAD)).
"""
import hashlib, re, sys
from pathlib import Path

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1")
DZTOL = .03
GL = re.compile(r"^GATE G-JOINT (\S+)\s.*?seat dz ([+-][\d.]+) vs datum CAD placement ([+-][\d.]+) \(residual ([+-][\d.]+).*-> (PASS|FAIL)$")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def gates(p):
    out = {}
    for ln in Path(p).read_text().splitlines():
        m = GL.match(ln)
        if m:
            out[m.group(1)] = dict(dz=float(m.group(2)), datum=float(m.group(3)), r=float(m.group(4)), res=m.group(5), line=ln)
    return out


def main():
    gj, off = Path(sys.argv[1]), Path(sys.argv[2])
    bad = 0
    G = gates(gj)
    txt = gj.read_text().splitlines()
    print("SOURCE %s sha256 %s" % (gj, sha(gj)))
    for u in ("N-stand", "WR-stand", "WL-stand", "BR-stand", "BL-stand"):
        g = G.get(u)
        if g is None:
            print("GATE G-JOINT-A6 %s missing -> FAIL" % u); bad += 1; continue
        ok = g["res"] == "PASS" and abs(g["r"]) <= DZTOL+1e-9
        bad += not ok
        print("GATE G-JOINT-A6 %s seat dz %+.3f vs design seat %+.3f residual %+.3f (+-0.03) -> %s" % (u, g["dz"], g["datum"], g["r"], "PASS" if ok else "FAIL"))
    nctl = [ln for ln in txt if ln.startswith("CONTROL G-JOINT")]
    nbad = [ln for ln in nctl if "PASSED (BAD)" in ln or "POSITIVE CONTROL FAILED" in ln]
    print("CONTROL G-JOINT-A6 in-script controls (corrected f, d, a, b, c, e, y): %d lines, %d PASSED (BAD) -> %s"
          % (len(nctl), len(nbad), "NEGATIVE CONTROL OK" if not nbad else "CONTROL PASSED (BAD)"))
    bad += bool(nbad)
    for ln in nbad:
        print("  " + ln)
    # (ii) snap-off 0.06 twins
    O = gates(off)
    print("SOURCE (ii) %s sha256 %s" % (off, sha(off)))
    for u in ("N-stand", "BR-stand", "BL-stand"):
        o, g = O.get(u), G.get(u)
        if o is None:
            print("CONTROL G-JOINT-A6 %s (ii) snap-off 0.06: missing -> CONTROL PASSED (BAD)" % u); bad += 1; continue
        fails = not (o["res"] == "PASS")
        bad += not fails
        info = (" | INFO same deposit vs the u8 design seat %+.3f: residual %+.3f -> %s; deposit moved %+.3f vs u8 (CAD moved %+.3f)"
                % (g["datum"], o["dz"]-g["datum"], "FAIL" if abs(o["dz"]-g["datum"]) > DZTOL else "PASS", o["dz"]-g["dz"], o["datum"]-g["datum"])) if g else ""
        print("CONTROL G-JOINT-A6 %s (ii) snap-off 0.06 (own CAD datum %+.3f, as u7): seat dz %+.3f residual %+.3f -> gate %s -> %s%s"
              % (u, o["datum"], o["dz"], o["r"], o["res"], "NEGATIVE CONTROL OK" if fails else "CONTROL PASSED (BAD)", info))
    # deposited controls B-d1 / B-d2
    # A9 5.8 / C03 honest labels: B-d1 = a real, insertion-free wrong deposit; B-d2 = a real deposit with a BLOCKED shoulder
    # and 0 tip, so its residual is not a free seated configuration; B-d2 exists for BR only (no hand-pair proof).
    for nm, p, d, exp in (("B-d1", R/"gjoint-u7.log", "u7 delta print -0.0386 (P4 p4-r7): real, insertion-free wrong deposit",
                           ("BR-stand", "BL-stand")),
                          ("B-d2", R/"gjoint-u7-diagB0.075.log", "diagB delta print +0.0364 (coupon c-u7-diagB0.075): real deposit, "
                           "shoulder BLOCKED and tip 0 - the residual is NOT a free seated configuration; BR only", ("BR-stand",))):
        D = gates(p)
        for u in ("BR-stand", "BL-stand"):
            if u not in D:
                if u in exp:
                    bad += 1
                    print("CONTROL G-JOINT-A6 %s %s: declared but missing in %s -> CONTROL PASSED (BAD)" % (nm, u, p.name))
                else:
                    print("INFO G-JOINT-A6 %s %s: not deposited (declared %s only; not a proof for this hand)" % (nm, u, "/".join(exp)))
                continue
            r = D[u]["r"]
            fails = abs(r) > DZTOL
            bad += not fails
            print("CONTROL G-JOINT-A6 %s %s %s: deposited residual %+.3f (seat dz %+.3f vs datum %+.3f) vs band +-0.03 -> %s; log %s sha256 %s"
                  % (nm, u, d, r, D[u]["dz"], D[u]["datum"], "NEGATIVE CONTROL OK" if fails else "CONTROL PASSED (BAD)", p.name, sha(p)))
    # record: the u7 N-stand case old (f) could not see
    p = R/"gjoint-u7.log"
    for ln in p.read_text().splitlines():
        if ln.startswith("CONTROL G-JOINT N-stand (f) unit seated 0.05 high"):
            print("INFO A6 record: u7 N-stand (delta -0.005, residual -0.030) was the case old (f) 0.05 could not see: '%s' (%s sha256 %s)" % (ln, p.name, sha(p)))
    print("G-JOINT-A6 stand set %s; controls %s" % ("PASS" if not bad else "FAIL", "0 PASSED (BAD)" if not bad else "see above"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
