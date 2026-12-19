"""G-D1 (D-4.5 + D-5.4): documentation gate on a staged C27 release.
usage: python g_d1.py RELEASE [--control-readme=MD] [--control-review=MD]
C27 README + REVIEW entry: 0 hits for "proven", "black tyres", "chord +3" (case-insensitive); the status line
"Digitally validated; physical proof pending" in the README intro, Gear, Assembly and Checks sections and in the REVIEW
verdict; the M-note, pin-count, tailplane, belly-socket, dry-fit, plate/gear mass texts and the A1.4 link.
Proof v2 README: v1 SUPERSEDED line, the owner note, "Snap the support from each key", hub-floor look, v2 file name.
Control: the D-3 staged README/REVIEW must fail.
"""
import re, sys
from pathlib import Path

rel = Path(sys.argv[1]).resolve()
opt = dict(a.split("=", 1) for a in sys.argv[2:] if a.startswith("--") and "=" in a)
STATUS = "Digitally validated; physical proof pending"
BANNED = ["proven", "black tyres", "chord +3"]
README_REQ = [
    "tip lower surface 18.50 vs ACAP M max 16.54 (+1.97)",
    "three 1.75 mm filament pins, 5.0 mm total, six holes (three per half)",
    "TE +4.6 / LE +3.0 at y 9.5; net chord +1.6",
    "lower the belly socket onto the peg at 15°",
    "lift straight along the peg axis before tilting",
    "Dry-fit the gear first",
    "removable adhesive",
    "Never pry out glued gear",
    "2.37 g for the plate (gear + gauge)",
    "gear alone is 0.57 g",
    "C27-gear-proof/README.md#owner-test-a14-checklist",
    "white tyres",
    "C21",
]
REVIEW_REQ = ["tip lower surface 18.50 vs ACAP M max 16.54 (+1.97)",
              "three 1.75 mm filament pins, 5.0 mm total, six holes (three per half)",
              "TE +4.6 / LE +3.0 at y 9.5; net chord +1.6"]
PROOF_REQ = ["v1 SUPERSEDED: key/shoulder bed faces print over air (D-5). Do not print.",
             "gauge-fit result is advisory only", "Snap the support from each key", "hub floors",
             "proof-gear-v2.gcode.3mf", STATUS]
SECTIONS = {"intro": None, "Gear": "**Gear.", "Assembly": "## Assembly", "Checks": "## Checks"}


def low(t):
    return t.lower()


def sec_text(t, key):
    if key is None:
        return t.split("\n## ", 1)[0][:1200]
    i = t.find(key)
    if i < 0:
        return ""
    j = t.find("\n## ", i + 3)
    k = t.find("\n- **", i + 3) if key.startswith("**") else -1
    ends = [e for e in (j, k) if e > 0]
    return t[i:min(ends) if ends else len(t)]


def check(readme, review, proof=None):
    errs = []
    r, v = readme.read_text(), review.read_text()
    for name, t in (("README", r), ("REVIEW", v)):
        for b in BANNED:
            n = low(t).count(b)
            if n:
                errs.append(f"{name} '{b}' x{n}")
    for s, key in SECTIONS.items():
        if STATUS.lower() not in low(sec_text(r, key)):
            errs.append(f"README status line missing in {s}")
    vt = sec_text(v, "**Verdict")
    if STATUS.lower() not in low(vt):
        errs.append("REVIEW verdict status line missing")
    for q in README_REQ:
        if q.lower() not in low(r):
            errs.append(f"README missing '{q}'")
    for q in REVIEW_REQ:
        if q.lower() not in low(v):
            errs.append(f"REVIEW missing '{q}'")
    if proof is not None:
        p = proof.read_text()
        for b in BANNED:
            if b in low(p):
                errs.append(f"proof README '{b}'")
        for q in PROOF_REQ:
            if q.lower() not in low(p):
                errs.append(f"proof README missing '{q}'")
    return errs


root = rel / "Boeing747"
errs = check(root / "C27" / "README.md", rel / "REVIEW-C27-entry.md", root / "C27-gear-proof" / "README.md")
print(f"G-D1 C27 README + REVIEW entry + proof v2 README: banned 0, status line in intro/Gear/Assembly/Checks/verdict, "
      f"M-note, pins, tailplane, belly 15°, dry-fit, mass, A1.4 link -> {'PASS' if not errs else 'FAIL: ' + '; '.join(errs)}")
cr = Path(opt.get("--control-readme", rel.parent / "ctl" / "README-staged-d3.md"))
cv = Path(opt.get("--control-review", rel.parent / "ctl" / "REVIEW-staged-d3.md"))
ce = check(cr, cv)
print(f"G-D1 control {cr.name} + {cv.name}: {len(ce)} failures, e.g. {ce[:4]}")
if ce:
    print("NEGATIVE CONTROL OK: G-D1 D-3 staged docs fail")
print("G-D1 PASS" if not errs and ce else "G-D1 FAILED")
sys.exit(0 if not errs and ce else 1)
