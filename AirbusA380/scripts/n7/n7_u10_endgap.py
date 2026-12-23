"""A10 s2 CAD end clearance gate on the builder's recorded as-seated vertical gaps (units.json).

Usage: n7_u10_endgap.py PROD_UNITS_DIR CTRL_UNITS_DIR [CTRL_UNITS_DIR ...]
Production: every airframe-facing member end vgap >= its ruled target (0.20; 0.25 where the fallback applies).
Controls (each must FAIL): every control unit's extended member (vgap_ext / vgap), and the recorded u9 / u8-fb2 ends.
"""
import json, os, sys

TOL = 1e-4


def load(d):
    for p in (os.path.join(d, "units.json"), os.path.join(d, "units", "units.json")):
        if os.path.exists(p):
            return json.load(open(p)), p
    raise SystemExit("no units.json under %s" % d)


def members(J):
    out = []

    def walk(o, path):
        if isinstance(o, dict):
            if "vgap" in o and "target" in o:
                out.append((path, o))
            for k, v in o.items():
                walk(v, path + "/" + str(k))
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, path + "/" + str(i))

    walk(J, "")
    return out


def main():
    prod, pp = load(sys.argv[1])
    fails, bad = 0, 0
    M = members(prod)
    if len(M) != 6:
        print("GATE A10-S2 ERROR expected 6 member ends (WR/WL stay, WR/WL forward brace, BR/BL brace), found %d" % len(M))
        sys.exit(2)
    for path, m in M:
        ok = m["vgap"] >= m["target"] - TOL and float(m.get("ext") or 0.0) == 0.0
        fails += not ok
        print("GATE A10-S2 %-28s CAD vertical gap (as-seated, insertion direction, %d footprint columns) %.4f (>= %.2f) form %s -> %s"
              % (path, m.get("ncol", 0), m["vgap"], m["target"], m.get("form"), "PASS" if ok else "FAIL"))
        for key, label in (("vgap_u9", "u9 end"), ("vgap_u8", "u8-fb2 end")):
            if m.get(key) is not None:
                cf = m[key] < m["target"] - TOL
                bad += not cf
                print("NEGATIVE CONTROL A10-S2 %-28s %s recorded gap %.4f (>= %.2f) -> %s"
                      % (path, label, m[key], m["target"], "FAIL -> OK" if cf else "PASS -> BAD (control passed)"))
    for d in sys.argv[2:]:
        J, p = load(d)
        for path, m in members(J):
            ext = float(m.get("ext") or 0.0)
            if ext <= 0.0:
                continue
            v = m["vgap_ext"] if m.get("vgap_ext") is not None else m["vgap"]
            cf = v < m["target"] - TOL
            bad += not cf
            print("NEGATIVE CONTROL A10-S2 %-28s %s: +%.2f along the own axis -> vgap %.4f (>= %.2f) -> %s"
                  % (path, os.path.basename(os.path.normpath(d)), ext, v, m["target"], "FAIL -> OK" if cf else "PASS -> BAD (control passed)"))
    print("A10-S2 production %s (%d fail); controls %d PASSED (BAD)" % ("PASS" if not fails else "FAIL", fails, bad))
    sys.exit(1 if (fails or bad) else 0)


if __name__ == "__main__":
    main()
