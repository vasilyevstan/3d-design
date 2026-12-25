"""C30 Z9/FD2 doc gate: REVIEW.md carries C30 on top, the verbatim FD2 text, the shipped 3MF SHA-256 and the C29 5cfbe2a link; README
states 'digitally gated' and 5 plates; no TAIL_INFILL in slice.py; no '100 % tail infill' claim.
FF11 (FINAL-F): README and the REVIEW C30 section carry 0 hits for "1:353", "200 mm", "replaces" and "all ... 0.2 mm"; README has the
verbatim release-state string, 1:200, 353.3 mm and 813 changes; REVIEW records the 4 x REJECT on run4 and FINAL-F.
FINAL-H H7: README "Known deviations" and the REVIEW C30 section each hit "H1".."H5", "0.11", "0.598", "0.149", "0.376", "0.03" and
"1.494"; both carry the short release state and the three proof-print paths (proof6 PJ-S, proof9 PJ-G, PJ-G2); README states no
titles/wordmarks/logo artwork. Control: the run9 README without the Known-deviations block FAILS.
Controls must FAIL, including the run4 README (RUN4_README, default build/run4/README.run4.md).
usage: python c30docs.py MODEL_DIR PACK_3MF [RUN4_README]"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import hashlib, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from c30g10 import FD2
md, pack = Path(sys.argv[1]), Path(sys.argv[2])
RUN4 = Path(sys.argv[3]) if len(sys.argv) > 3 else CP.c30("build/run4/README.run4.md")
sha = hashlib.sha256(pack.read_bytes()).hexdigest()
RELEASE = "C30 candidate — digitally gated; physical proof G13 pending; C29 remains the current print (O7)"
FORBID = [("1:353", r"1:353"), ("200 mm", r"\b200 ?mm"), ("replaces", r"replaces"), ("all ... 0.2 mm", r"\ball\b[^.\n]*0\.2 ?mm")]
def c30_section(review):
    m = re.search(r"^## Candidate 30.*?(?=^## Candidate (?!30))", review, re.M | re.S)
    return m.group(0) if m else ""
H7_TOKENS = ["H1", "H2", "H3", "H4", "H5", "0.11", "0.598", "0.149", "0.376", "0.03", "1.494"]
SHORT_RELEASE = "digitally gated candidate; C29 current until the owner's G13 proof passes"
PROOFS = ["proof6/PJ-S/C30_PJ-S_seam.gcode.3mf", "proof9/PJ-G/C30_PJ-G_gear.gcode.3mf", "proof9/PJ-G2/C30_PJ-G2_wingleg.gcode.3mf"]
def known_dev(readme):
    m = re.search(r"^## Known deviations\n.*?(?=^## (?!#))", readme, re.M | re.S)
    return m.group(0) if m else ""
def check(review, readme, slicepy):
    sec = c30_section(review)
    kd = known_dev(readme)
    h7 = {f"H7 '{k}'": (k in kd) and (k in sec) for k in H7_TOKENS}
    h7.update({"H7 short release state": SHORT_RELEASE in readme and SHORT_RELEASE in sec,
               "H7 proof paths": all(x in kd for x in PROOFS) and all(x in sec for x in PROOFS),
               "no-titles statement": "no airline titles, wordmarks or logo artwork" in readme})
    hits = {k: len(re.findall(rx, readme, re.I)) + len(re.findall(rx, sec, re.I)) for k, rx in FORBID}
    t = {f"FF11 0 x '{k}'": n == 0 for k, n in hits.items()}
    t.update({"FF11 release state": RELEASE in readme and RELEASE in sec, "FF11 scale 1:200": "1:200" in readme,
              "FF11 353.3 mm": "353.3" in readme, "FF11 813 changes": "813" in readme,
              "FF11 4 x REJECT + FINAL-F": "4 × REJECT" in sec and "FINAL-F" in sec})
    t.update(_base(review, readme, slicepy)); t.update(h7)
    return all(t.values()), t
def _base(review, readme, slicepy):
    first = re.search(r"^## Candidate (\d+)", review, re.M)
    t = {"C30 on top": bool(first) and first.group(1) == "30", "FD2 verbatim": FD2 in review, "3MF SHA-256": sha in review,
         "C29 5cfbe2a": "5cfbe2a" in review, "README digitally gated": "digitally gated" in readme,
         "README 5 plates": all(f"| {p} |" in readme for p in range(1, 6)), "no TAIL_INFILL": "TAIL_INFILL" not in slicepy,
         "no tail-infill claim": not re.search(r"100 ?% (tail )?infill", review + readme, re.I)}
    return t
R, M, P = (md / "REVIEW.md").read_text(), (md / "README.md").read_text(), (md / "scripts/slice.py").read_text()
ok, t = check(R, M, P); print(f"GATE Z9/FD2 docs: {'PASS' if ok else 'FAIL'} {t}")
bad = 0
for name, args in [("REVIEW without FD2 text", (R.replace(FD2, ""), M, P)),
                   ("REVIEW with a stale 3MF hash", (R.replace(sha, "0" * 64), M, P)),
                   ("slice.py with TAIL_INFILL restored", (R, M, P + "\nTAIL_INFILL=None\n")),
                   ("FF11 run4 README", (R, RUN4.read_text(), P)),
                   ("H7 run9 README without the Known-deviations block", (R, M.replace(known_dev(M), ""), P)),
                   ("H7 REVIEW C30 without H1-H5", (re.sub(r"- FAIL, accepted as named exceptions.*?(?=\*\*Proof prints)", "", R, flags=re.S), M, P)),
                   ("FF11 README with '1:353' restored", (R, M + "\nScale 1:353.\n", P)),
                   ("FF11 README 'all layers 0.2 mm'", (R, M + "\nAll plates print at all layers 0.2 mm.\n", P)),
                   ("FF11 REVIEW C30 says 'replaces C29'", (R.replace("**Status:** C30", "**Status:** Replaces C29. C30", 1), M, P))]:
    c, ct = check(*args)
    print(f"CONTROL Z9 {name}: " + ("NEGATIVE CONTROL OK (gate FAILS)" if not c else "CONTROL PASSES (must fail)"), [k for k, v in ct.items() if not v])
    bad += c
sys.exit(0 if ok and not bad else 1)
