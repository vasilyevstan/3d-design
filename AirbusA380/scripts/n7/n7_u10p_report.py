"""u10p: append the post-STOP check section to u10/report-u10.md from the poststop logs (verbatim GATE / CONTROL lines).
usage: n7_u10p_report.py R"""
import hashlib, json, sys
from pathlib import Path

R = Path(sys.argv[1]); U = R / "u10"; W = U / "poststop"


def lines(p, *pre, exitline=True):
    out = []
    for s in Path(p).read_text().splitlines():
        if any(s.startswith(x) for x in pre) or (exitline and (s.startswith("exit ") or s.startswith("MEMGUARD done"))):
            out.append(s)
    return out


def block(title, ls):
    return ["", title, "```"] + ls + ["```"]


sha_b, sha_a = (W / "sha-before.txt").read_text(), (W / "sha-after.txt").read_text()
hb, ha = hashlib.sha256(sha_b.encode()).hexdigest(), hashlib.sha256(sha_a.encode()).hexdigest()
nfile = len(sha_b.splitlines())
key = [s for s in sha_a.splitlines() if s.endswith(("kit20/out/AirbusA380.gcode.3mf", "  p4/sliced.3mf"))]
assert sha_b == sha_a, "SHA lists differ"

r3 = {}
for f in sorted(W.glob("r3pd-*lower*.json")):
    for un, r in json.loads(f.read_text()).items():
        r3[f.stem] = r
rr = r3["r3pd-lower0.062-u10-BR-stand"], r3["r3pd-lower0.066-u10-BL-stand"]

cad_new = (W / "cad-u10p.log").read_text().splitlines()
r3p_rows = [s for s in cad_new if s.startswith("GATE R3-P ")]

L = ["", "## Post-STOP checks (A10 §4.2/4.4/4.5, no geometry change)", "",
     "Helper run u10p (2026-12-23, 06:13-06:4x). No unit, plate, P4 or kit-20 byte was rebuilt, re-sliced or altered: every check",
     "reads the existing bytes and any mutation is an in-memory stock mutation. No slicer was started (no Bambu temp folders).",
     "Work folder `u10/poststop/`. Scripts (in `src/scripts/`): new `n7_u10p_stage.py` (byte identity, peg staging), new",
     "`n7_u10_gv4d.py` (G-V4-D), new `n7_u10p_report.py` (this section); `n7_u10_insert.py` gains the `lower<dz>` / `dlower<dz>`",
     "R3-P-D mutants; `n7_u10_gates.py` retires the A9 s3 band rows under A10 s2. Backups: `u10/backup/n7_u10_insert.pre-u10p.py`,",
     "`u10/backup/n7_u10_gates.pre-u10p.py`.", "",
     "| Check | Bytes | Result | Exit |", "|---|---|---|---|",
     "| G-V4-D (§4.4) | u10 gate-slice P4; kit-20 plate_4 (`9160ed9d`) | PASS (proud 0.76, face width 1.50); K-SPUR, K-CUT, K-FLOAT FAIL -> OK | 0 |",
     "| R3-P-D lowered-flange control (§4.2) | u10 P4; shipped reopened P4 (= kit-20 plate_4) | flange (deposit + CAD) lowered BR 0.062 / BL 0.066: max 0.620 FAIL -> OK; deposit-only 0.116: paired 0.621 FAIL -> OK; **deposit-only at 0.062 / 0.066: max 0.566 / 0.571 PASSES -> BAD on the max predicate** (fails on coverage only) | 1 (all runs) |",
     "| Peg IDs (§4.5) | kit-20 plate_6 (`50516a36`) | PASS on the fixed 1,057 rays; K1-K5, K7 FAIL, K6 PASS -> OK | 0 |",
     "| CAD gates, A9 s3 band retired (A10 s2) | u10 CAD | PASS with fallback; 8 `SUPERSEDED by A10 s2` lines, replacement met 8/8 | 0 |",
     "| Bytes before/after | %d files | identical | - |" % nfile]

L += block("### Byte identity (`poststop/stage.log`)", lines(W / "stage.log", "CHECK"))
L += ["", "### SHA-256 proof",
      "`poststop/sha-before.txt` (taken 06:13, before any check) and `poststop/sha-after.txt` (after all checks) list %d files" % nfile,
      "(`u10/units`, `u10/units-seated`, `u10/p4`, `u10/kit20/out`). `diff` is empty; list sha256 before `%s`, after `%s`." % (hb, ha),
      "Key files (unchanged):", "```"] + key + ["```"]

L += ["", "### G-V4-D (A10 §4.4): `n7_u10_gv4d.py`, log `poststop/gv4d.log`",
      "Stock: the deposited P4 white (T0) beads, capsule reconstruction (`n7_u10_insert.StockT`), on a 0.01 grid in the N leg frame",
      "(from `units.json` N-stand: a = forward normal, y lateral, s along the leg; CAD lamp definition proud = -a - 0.75 at |y| <= 0.80).",
      "The lamp is the 26-connected stock component forward of the barrel (a < 0, r > 0.75, s 4.0-5.5); it must be attached",
      "(stock continuous to r <= 0.80), >= 0.40 proud, and its face (stock >= 0.40 proud, projected to (y, s), 8-connected) must be",
      ">= 0.45 wide across (longest contiguous lateral run, centre to centre). Controls are stock mutations: K-SPUR is the challenger's",
      "0.06 x 0.08 integral spur (N7-validation-challenger-u9.md) on the lamp-cut stock; K-CUT removes the lamp forward of a -1.001;",
      "K-FLOAT detaches the lamp by a 0.04 slab."]
L += ["```"] + lines(W / "gv4d.log", "GATE G-V4-D", "NEGATIVE CONTROL G-V4-D") + ["```"]

L += ["", "### R3-P-D lowered-flange control (A10 §4.2): `n7_u10_insert.py r3pd --mutant lower<dz>`, logs `poststop/r3pd-*.log`",
      "Measured (production, u10 = shipped, `gates/insert/r3pd-u10.log`, `r3pd-reopened.log`): BR max 0.558 (an unpaired CAD + 0.15 ray;",
      "paired max 0.504), BL max 0.554 (paired max 0.504). Ruled lowering 0.60 - measured + 0.02 = **0.062 (BR), 0.066 (BL)**.",
      "Mutation: the deposited P4 white flange stock intervals are shifted down by dz in memory (no re-slice); the CAD flange moves",
      "with them, so unpaired rays read CAD + dz + 0.15.",
      "Rays per unit: %d rays at 0.02 over the flange footprint; CAD-valid BR %d (perimeter %d, interior %d), BL %d (perimeter %d, interior %d);"
      % (rr[0]["n_rays"], rr[0]["n_valid"], rr[0]["n_perimeter"], rr[0]["n_interior"], rr[1]["n_valid"], rr[1]["n_perimeter"], rr[1]["n_interior"]),
      "lowered: paired BR %d / unpaired %d, BL %d / unpaired %d (production 553 / 320, 571 / 326)." % (rr[0]["paired"], rr[0]["unpaired"], rr[1]["paired"], rr[1]["unpaired"])]
L += ["```"]
for t in ("u10", "shipped"):
    for m, un in (("lower0.062", "BR-stand"), ("lower0.066", "BL-stand")):
        L += lines(W / ("r3pd-%s-%s-%s.log" % (m, t, un)), "CONTROL(")
L += ["```", "Disclosures:",
      "- u10 R3-P-D production already fails coverage (63.3 / 63.7 % < 90 %), so this control is judged on the max predicate alone; it fails it.",
      "- The ruled max predicate fails through the unpaired CAD + dz + 0.15 rays (0.620); the paired deposited max reaches only 0.566 / 0.571.",
      "- INFO deposit-only, lowered by 0.60 - paired 0.504 + 0.02 = 0.116: paired max 0.621 -> max predicate FAIL -> OK (u10 and shipped):"]
L += ["```"]
for t in ("u10", "shipped"):
    for un in ("BR-stand", "BL-stand"):
        L += lines(W / ("r3pd-dlower0.116-%s-%s.log" % (t, un)), "CONTROL(")
L += ["```"]
mixed = sorted(W.glob("r3pd-dlower0.06*-*.log"))
if mixed:
    L += ["- **Deposit-only at the ruled 0.062 / 0.066 (CAD not moved), i.e. only the deposited P4 white flange intervals lowered: the max",
          "  predicate PASSES (0.566 / 0.571 <= 0.60) -> NEGATIVE CONTROL BAD on the max predicate.** It fails only on coverage, which already",
          "  fails unmutated. Cause: the measured max 0.558 / 0.554 is an unpaired CAD + 0.15 ray, not deposited stock (paired max 0.504), so",
          "  'measured' must be the paired deposited max (0.116 above) for a deposit-only mutation, or the CAD must move with the flange (ruled",
          "  runs above). Logs `poststop/r3pd-dlower0.06*-*.log`:", "```"]
    for p in mixed:
        L += lines(p, "INFO(")
    L += ["```"]

L += ["", "### Peg IDs (A10 §4.5): `n7_stand.py --a5-peg` (N7_STAND_PITCH=5), log `poststop/peg-kit20.log`",
      "kit-20 `plate_6.gcode` (stand D5, byte-identical to run5 `g-stand.json`) staged as plate_1 in `poststop/peg-kit20-run/sliced.3mf`",
      "with run5 `d5.json`; P-a on the checked-in `n7_peg_expected_1057.json`; A9/A5 peg gate rows and controls unchanged.", "```"]
L += lines(W / "peg-kit20.log", "GATE G-STAND PEG", "CONTROL G-STAND PEG") + ["```"]

L += ["", "### CAD gates: A9 s3 end-gap band retired under A10 s2 (`n7_u10_gates.py`, log `poststop/cad-u10p.log`)",
      "The production G-V3 `end gap in [0.03,0.10]` rows and the `+0.10 extension must intersect` controls (WR/WL stay, BR/BL brace)",
      "are no longer judged; each prints `SUPERSEDED by A10 s2` with the A10-S2 gate and control lines for the same member from",
      "`gates/endgap.log` (`--a10s2`). A missing or unmet A10-S2 replacement counts as a gate FAIL / BAD control. Everything else is",
      "unchanged: the other 86 GATE / NEGATIVE CONTROL / EVIDENCE / FALLBACK lines are identical to `gates/cad-u10.log` (diff empty),",
      "including the u8-fb2 WR stay end-gap control and the ruled-N EVIDENCE row.", "```"]
L += [s for s in cad_new if s.startswith(("SUPERSEDED", "SUMMARY", "exit ", "MEMGUARD done"))] + ["```"]
L += ["Guard control (same run without `--a10s2`, `poststop/cad-u10p-ctl-noref.log`): the retirement is not silent, it must fail:", "```"]
L += lines(W / "cad-u10p-ctl-noref.log", "SUMMARY") + ["```"]
L += ["Design check, reported as-is (N frozen, not changed): A10 §4.2 keeps CAD R3-P <= 0.45 as-seated as a design check;",
      "N-stand reads 0.475 (over by 0.025) while passing the 0.60 gate; WR 0.4347, WL 0.4332, BR/BL 0.3831 are within it",
      "(B CAD max at the R3-P-D as-seated pose 0.408 / 0.404).", "```"]
L += r3p_rows + ["```", ""]

rep = U / "report-u10.md"
txt = rep.read_text()
assert "## Post-STOP checks (A10" not in txt, "section already present"
rep.write_text(txt.rstrip("\n") + "\n" + "\n".join(L) + "\n")
print("appended %d lines to %s" % (len(L), rep))
