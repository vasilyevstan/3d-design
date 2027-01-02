"""C29 G-code gates on the final kit (Boeing747.gcode.3mf, 4 plates; one-piece upright Fuselage on P1).

usage: paths.py OUT [--suppress-features]
Runs, in order, each with its own negative controls:
  G-COST      gcost_c29.py on P1 of the kit file (caps 16:45:00 / 240 g / 480 changes; control C26 pilot)
  G-FIN-TILE  gtile_c29.py on OUT/stl (+ its run3 control)
  G-FIN-PRINT gfin_c29.py on P1 of the kit file over z 27.72-54.30 and 40-54.30 (controls: run4/run3, C26 pilot)
  G-STAB, G-WING-TC, G-ENG  gstl_c29.py on OUT/stl (control: the C28 build must fail all three)
  G-ID, G-SETTINGS, G-RAFT, G-LIVERY  gates_c29.py
--suppress-features: the non-white P1 roads are removed before G-LIVERY (pipeline negative control: paths.py must fail).
The C28 halves-layout G-code gates (paths28.py: split-face pins, half-plane cockpit/engraving probes, the C27/C28 gear plates)
measure parts that no longer exist in C29 and are retired; see REVIEW.md.
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
out = Path(sys.argv[1]).resolve()
SUP = "--suppress-features" in sys.argv[2:]
if "--c37" in sys.argv:
    from c37kit import paths
    paths(out,SUP)
    raise SystemExit(0)
C29 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_c29")
REF4, REF3 = C29 / "build/run4", C29 / "build/run3"
PILOT = Path("/Volumes/BigMac_Ext/copilot_tmp/antares_tmp/c26-pilot/normal")
C28 = C29 / "build/run0"          # C28 halves build (Fuselage_L/R) = G-ID control
RUN81 = Path("/Volumes/BigMac_Ext/copilot_tmp/antares_tmp/c26-build/run81")

# gfin/rd read P1 from RUN/P1.3mf + RUN/slice_log.json: point a gate folder at the kit file's plate 1.
g = out / "p1gate"
g.mkdir(exist_ok=True)
lnk = g / "P1.3mf"
if lnk.is_symlink() or lnk.exists():
    lnk.unlink()
lnk.symlink_to(out / "Boeing747.gcode.3mf")
(g / "slice_log.json").write_text((out / "slice/p1_log.json").read_text())
(g / "roads.npz").unlink(missing_ok=True)
K = out / "Boeing747.gcode.3mf"
steps = [("G-COST", [PY, HERE / "gcost_c29.py", K, "1"]),
         ("G-COST P2", [PY, HERE / "gcost_c29.py", K, "2"]),
         ("G-COST P3", [PY, HERE / "gcost_c29.py", K, "3"]),
         ("G-COST P4", [PY, HERE / "gcost_c29.py", K, "4"]),
         ("G-DOOR", [PY, HERE / "gdoor_k2.py", out, C29 / "build/run33"]),
         ("GMISS", [PY, HERE / "gmiss_c29.py", out, C28]),
         ("G-SOCKET", [PY, HERE / "gsocket_c29.py", out]),
         ("G-STAND", [PY, HERE / "gstand_k5.py", out]),
         ("G-P4-SHOULDER", [PY, HERE / "gshoulder_k7.py", out]),
         ("G-FIN-TILE", [PY, HERE / "gtile_c29.py", out / "stl"]),
         ("G-STL", [PY, HERE / "gstl_c29.py", out] + (["--control", C28] if C28.exists() else [])),
         ("G-FIN-TILE control", [PY, HERE / "gtile_c29.py", REF3 / "stl", "--control"]),
         ("G-FIN-PRINT", [PY, HERE / "gfin_c29.py", g, out, PILOT, "--ref", REF4, REF3]),
         ("GATES-C29", [PY, HERE / "gates_c29.py", out] + (["--c28", C28] if C28.exists() else []) + ["--run81", RUN81]
          + (["--suppress-features"] if SUP else []))]
# FINAL-K K7 / terminal rule: a FAIL line passes only when a named exception in data/exceptions.json covers it AND the kit
# plate it is bound to has exactly the bound SHA-256. Summary lines ("... fail as required", "summary:") restate the gate lines.
import hashlib, re, zipfile
EXC = json.loads((HERE.parent / "data/exceptions.json").read_text())["exceptions"]
with zipfile.ZipFile(K) as z:
    PSHA = {int(re.search(r"(\d+)", n).group(1)): hashlib.sha256(z.read(n)).hexdigest()
            for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}


def covered(step, ln, text):
    for e in EXC:
        if e.get("step") != step.split(" ")[0] and e.get("step") != step or not e.get("line") or not re.search(e["line"], ln):
            continue
        if PSHA.get(e["plate"]) != e["sha"]:
            return f"{e['id']} bound to P{e['plate']} {e['sha'][:12]} but kit P{e['plate']} is {PSHA.get(e['plate'], '')[:12]}"
        if not all(re.search(r, ln) for r in e.get("require", [])) or any(re.search(r, ln) for r in e.get("forbid", [])):
            return f"{e['id']} predicate not met"
        if "fail_count" in e and ln.count("FAIL") != e["fail_count"]:
            return f"{e['id']} {ln.count('FAIL') - 1} failing items != {e['fail_count'] - 1}"
        for r, b in e.get("max", {}).items():
            if any(float(v) > b + 1e-9 for v in re.findall(r, ln)):
                return f"{e['id']} {r} > {b}"
        if not all(re.search(r, text, re.M) for r in e.get("text_require", [])):
            return f"{e['id']} companion gate line missing"
        for tag, where in e.get("detail_only", {}).items():
            if any(re.search(tag, d) and not re.search(where, d) for d in text.splitlines() if d.startswith("  FAIL")):
                return f"{e['id']} {tag} outside {where}"
        for r, b in e.get("detail_max", {}).items():
            if any(float(v) > b + 1e-9 for v in re.findall(r, text)):
                return f"{e['id']} {r} > {b}"
        return True
    return None


def judge(name, rc, text):
    bad, exc = [], []
    for ln in text.splitlines():
        if ln.startswith("  ") or "fail as required" in ln or "summary:" in ln or ln.startswith("NEGATIVE CONTROL OK"):
            continue
        if ln.startswith("NEGATIVE CONTROL FAILED") or "NEGATIVE CONTROL FAILED" in ln:
            bad.append(ln[:160]); continue
        if re.search(r"\bFAIL\b", ln):
            c = covered(name, ln, text)
            (exc if c is True else bad).append(ln[:160] + ("" if c in (True, None) else f" [exception refused: {c}]"))
    if rc not in (0, 1):
        bad.append(f"exit {rc} (broken control or crash)")
    if rc == 1 and not bad and not exc:
        bad.append("exit 1 without a FAIL line")
    return bad, exc


def run_steps(steps, outdir, echo=True):
    fails, excs = [], []
    for name, cmd in steps:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
        (outdir / f"paths_{name.replace(' ', '_')}.log").write_text(r.stdout + r.stderr)
        if echo:
            for ln in r.stdout.splitlines():
                if any(k in ln for k in ("PASS", "FAIL", "NEGATIVE CONTROL", "REPORT-ONLY")) and not ln.startswith("  "):
                    print(ln[:400])
        bad, exc = judge(name, r.returncode, r.stdout + ("" if r.stdout else r.stderr[-800:]))
        for b in bad:
            fails.append(name)
            if echo:
                print(f"PATHS FAIL [{name}]: {b}")
        for x in exc:
            excs.append(name)
            if echo:
                print(f"PATHS EXCEPTION [{name}]: {x}")
    return fails, excs


fails, excs = run_steps(steps, out)
# Exception-binding control: each excepted step's log is re-judged with its bound plate SHA changed -> must be refused.
for nm in dict.fromkeys(excs):
    txt = (out / f"paths_{nm.replace(' ', '_')}.log").read_text()
    saved = dict(PSHA)
    for k in PSHA:
        PSHA[k] = "0" * 64
    b2, e2 = judge(nm, 1, txt)
    PSHA.update(saved)
    okc = bool(b2) and not e2
    print(f"{'NEGATIVE CONTROL OK' if okc else 'NEGATIVE CONTROL FAILED'}: PATHS exception binding [{nm}] with a different plate "
          f"SHA -> {len(b2)} FAIL, {len(e2)} excepted")
    if not okc:
        fails.append("binding control")
# Caller control: the archived C26 kit (Boeing747-P2S.3mf) through the same caller must return nonzero (cost + fin gates).
C26K = Path("/Volumes/BigMac_Ext/copilot_tmp/antares_tmp/c26-pilot/tree/Boeing747-P2S.3mf")
if C26K.exists():
    cdir = C29 / "scratch/paths_c26ctl"; cdir.mkdir(parents=True, exist_ok=True)
    cf, _ = run_steps([("G-COST", [PY, HERE / "gcost_c29.py", C26K, "1"])], cdir, echo=False)
    print(f"{'NEGATIVE CONTROL OK' if cf else 'NEGATIVE CONTROL FAILED'}: PATHS caller on the archived C26 kit {C26K.name} -> "
          f"{'nonzero' if cf else 'zero'} ({len(cf)} failing step lines)")
    if not cf:
        fails.append("caller control")
print("PATHS-C29", ("PASS" if not fails else "FAIL " + ",".join(dict.fromkeys(fails)))
      + (f"; named exceptions {','.join(dict.fromkeys(excs))}" if excs else ""))
sys.exit(1 if fails else 0)
