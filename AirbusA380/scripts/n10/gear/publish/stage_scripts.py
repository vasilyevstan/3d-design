"""Stage the r9e gear build/gate scripts + the publish (display/verify/render/boards) scripts into
publish/gear/scripts/n10/gear/, verbatim, mirroring their scratch paths (R-relative), with the transitive closure of
local imports (ast scan, every module name resolved against every scratch source dir; all matches copied).
Writes sources.tsv (dest, original path, sha256). Usage: stage_scripts.py DEST"""
import ast, hashlib, shutil, sys
from pathlib import Path

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10")
SS = Path("/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files")
VAL = SS / "A380-c3/review-N10"
PUB = Path(__file__).resolve().parent
DEST = Path(sys.argv[1])
G9 = R / "gear/g1/r9"
DIRS = [G9 / "e/srcp", G9 / "src", G9 / "work", R / "gear/g1/r8/work", G9 / "e/val", G9 / "e", G9 / "c", R / "gear/src", VAL]
ENTRY = [G9 / "e" / n for n in ("build_e.sh", "chain_e.sh", "g_insert_reg.py", "g_r9e.py", "g_r9e_seat.py", "g_ridge_r9e.py",
                                "gather_lines_r9e.py", "n10_g1_asmcheck_r6.py", "r9e_shas.py")]
ENTRY += sorted((G9 / "e/srcp").glob("*"))
ENTRY += [G9 / "src/n10_g1_gates.py"]
ENTRY += [G9 / "work" / n for n in ("mouth_m.py", "nleg_dep_r8.py", "g_rearlow_r9.py", "gate_c01_fit.py", "gate_c02_conceal.py",
                                    "gate_c02_v3b.py", "gate_c03_bta.py", "gate_c06_tread.py", "gate_brace_v3.py", "mg_b13.py")]
ENTRY += [G9 / "c" / n for n in ("t_stance_r9c.py", "n10_g1_asmcheck_r5.py", "g_rearlow_b10.py", "asm-allow.json", "asm_probe.json")]
PUBF = ["inputs.json", "cams.json", "prep_pose.py", "check_stand.py", "check_table.py", "mk_display_inputs.py", "build_display.py",
        "verify_display.py", "verify_display_post.py", "verify_objects.py", "controls_display.py", "run_controls.sh", "render_views.py",
        "make_boards.py", "stage_scripts.py", "make_data.py"]


def dest_of(p):
    p = p.resolve()
    if p.is_relative_to(R / "gear"):
        return DEST / p.relative_to(R / "gear")
    if p.is_relative_to(VAL):
        return DEST / "review-N10" / p.relative_to(VAL)
    raise SystemExit("unmapped source %s" % p)


def mods(p):
    try:
        t = ast.parse(p.read_text())
    except Exception as e:
        print("PARSE-SKIP", p, e); return set()
    out = set()
    for n in ast.walk(t):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.level == 0 and n.module:
            out.add(n.module.split(".")[0])
    return out


seen, todo, rows, missing = {}, [p for p in ENTRY], [], []
for p in todo:
    if not p.exists():
        missing.append(str(p)); continue
    rp = p.resolve()
    if rp in seen:
        continue
    seen[rp] = dest_of(rp)
    if rp.suffix == ".py":
        for m in sorted(mods(rp)):
            for d in [rp.parent] + DIRS:
                c = d / (m + ".py")
                if c.exists() and c.resolve() not in seen:
                    todo.append(c)
for rp, d in sorted(seen.items(), key=lambda kv: str(kv[1])):
    d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(rp, d)
    rows.append((str(d.relative_to(DEST)), str(rp), hashlib.sha256(rp.read_bytes()).hexdigest()))
for n in PUBF:
    s = PUB / n; d = DEST / "publish" / n
    if not s.exists():
        missing.append(str(s)); continue
    d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(s, d)
    rows.append((str(d.relative_to(DEST)), str(s), hashlib.sha256(s.read_bytes()).hexdigest()))
(DEST / "sources.tsv").write_text("dest\tsource\tsha256\n" + "".join("%s\t%s\t%s\n" % r for r in rows))
print("STAGED", len(rows), "files; missing", missing)
