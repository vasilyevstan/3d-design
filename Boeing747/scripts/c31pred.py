"""C31b D-C31b-CTL-H (c) live predecessor controls (conductor ruling 13:20, c31b-brief.md "Rulings (binding)").

Usage: PY c31pred.py OUT_DIR --job LABEL::EXPECT_REGEX::CMD [--job ...] [--info LABEL::LINE_REGEX::CMD ...]
  CMD is a gate command line (script + args, space separated, no shell) run on a PREDECESSOR input: main 8caf095's published
  input as regenerated in run02legacy / run03*_legacy (KEY_Y 0, climb 7.0), or the C30 K 1.0 base/kit.  The sealed C31 control
  input it replaces was deleted with the scratch folders and the gate's logic changed in C31b, so (b) carry does not apply.

Per job:
  CONTROL (c) LABEL: NEGATIVE CONTROL OK  when the gate run exits non-zero AND at least one of its "GATE ...: FAIL" / "SUMMARY ...
          FAIL" lines matches EXPECT_REGEX (the failure mode the replaced control covered, named in D-C31b-CTL-H);
          NEGATIVE CONTROL BAD otherwise (the gate passed the predecessor, or failed for an unrelated reason = a dispute).
  The gate's own log is written to OUT_DIR/<label>.log (not echoed: its GATE lines are the control's subject, not this step's);
  the first matching failing line is quoted after "named:" (from its step name on, without the "GATE " prefix), so the control
  line names the measured failure (D-C31b-PRED-Z11: |d_y| 1.5 > 0.05).
--info (D-C31b-PRED-Z11): a former predecessor control that can no longer fail by identity (main's z11 on run02legacy: KEY1W put
  the key back at KEY_Y 0) is run and reported as one INFO line quoting its first line matching LINE_REGEX (the measured centre);
  it carries no verdict, but a run with no matching line is CHECK BROKEN (the INFO must carry its measurement).
Self-control (must FAIL, i.e. classify as NOT a valid predecessor failure): the same evaluation applied to a synthetic passing
  log (rc 0, no FAIL line) and to a failing log whose FAIL lines do not match EXPECT_REGEX; PRED-c3: the INFO reader on a log
  without the quoted line must find none (the CHECK BROKEN path).
Exit 0 only when every job is NEGATIVE CONTROL OK, every INFO has its line and all three self-controls are rejected.
"""
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FAIL_RE = re.compile(r"^(?:GATE\b.*?:\s+FAIL\b|[A-Z0-9][A-Z0-9 _-]*SUMMARY\b.*\bFAIL\b|SUMMARY\b.*\bFAIL\b).*$", re.M)


def judge(rc, text, expect):
    fails = FAIL_RE.findall(text)
    hit = [f for f in fails if re.search(expect, f)]
    return (rc != 0 and bool(hit)), fails, hit


def main():
    a = sys.argv[1:]
    od = Path(a[0])
    od.mkdir(parents=True, exist_ok=True)
    jobs = [a[i + 1] for i, x in enumerate(a) if x == "--job"]
    res, ok_all = [], True
    for j in jobs:
        label, expect, cmd = j.split("::", 2)
        argv = shlex.split(cmd)
        if argv and argv[0].endswith(".py"):
            argv = [sys.executable, "-W", "ignore"] + argv
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", label)
        with open(od / f"{safe}.log", "w") as lg:
            rc = subprocess.run(argv, stdout=lg, stderr=subprocess.STDOUT, cwd=str(HERE)).returncode
        text = (od / f"{safe}.log").read_text(errors="replace")
        ok, fails, hit = judge(rc, text, expect)
        ok_all &= ok
        tag = "NEGATIVE CONTROL OK (gate FAILS on the predecessor)" if ok else "NEGATIVE CONTROL BAD (DID NOT FAIL as required)"
        names = [h.split(":")[0][:110] for h in hit[:4]]           # step names only (the wrapper's log verdict reads this log)
        named = "-"
        if hit:                                   # head of the line + the tail of the expected-mode match (the measured clause)
            h0 = re.sub(r"^GATE\s+", "", hit[0])
            mt = re.search(expect, h0)
            e = mt.end() if mt else 0
            named = h0[:max(200, e)] if e <= 360 else h0[:200] + f" ... {h0[e - 140:e]}"
        print(f"CONTROL (c) {label} [rc {rc}; expected failure /{expect}/]: {tag}; {len(hit)} of {len(fails)} failing lines match: "
              f"{names}; named: {named}", flush=True)
        res.append(dict(label=label, expect=expect, cmd=argv, rc=rc, ok=ok, fails=fails[:20], hits=hit[:20], log=str(od / f"{safe}.log")))
    infos = []
    for j in [a[i + 1] for i, x in enumerate(a) if x == "--info"]:
        label, lre, cmd = j.split("::", 2)
        argv = shlex.split(cmd)
        if argv and argv[0].endswith(".py"):
            argv = [sys.executable, "-W", "ignore"] + argv
        safe = "info_" + re.sub(r"[^A-Za-z0-9_.-]+", "_", label)
        with open(od / f"{safe}.log", "w") as lg:
            rc = subprocess.run(argv, stdout=lg, stderr=subprocess.STDOUT, cwd=str(HERE)).returncode
        text = (od / f"{safe}.log").read_text(errors="replace")
        ln = next((x for x in text.splitlines() if re.search(lre, x)), None)
        if ln is None:
            ok_all = False
            print(f"INFO (c) {label} [rc {rc}]: CHECK BROKEN (no line matches /{lre}/)", flush=True)
        else:
            q = re.sub(r"^GATE\s+", "", ln)[:360]
            print(f"INFO (c) {label} [rc {rc}; no verdict, identity D-C31b-PRED-Z11]: {q}", flush=True)
        infos.append(dict(label=label, line_re=lre, cmd=argv, rc=rc, line=ln, log=str(od / f"{safe}.log")))
    # self-controls: the judge must reject a passing run and an unrelated failure
    s1 = judge(0, "GATE X: PASS\nSUMMARY X: PASS\n", "Z6-REG")[0]
    s2 = judge(1, "GATE Y-OTHER thing: FAIL (unrelated)\n", "Z6-REG")[0]
    s3 = next((x for x in "GATE Z11-KEY sleeve: PASS\nSUMMARY c31z11: gate fails 0\n".splitlines()
               if re.search(r"^GATE Z11-KEY centre", x)), None) is not None       # INFO reader on a log with no centre line
    for nm, v in (("PRED-c1 synthetic passing gate log (rc 0, no FAIL)", s1), ("PRED-c2 failing log, FAIL line not the named mode", s2),
                  ("PRED-c3 INFO reader on a log without the quoted line", s3)):
        print(f"CONTROL {nm}: {'NEGATIVE CONTROL OK (judge rejects it)' if not v else 'NEGATIVE CONTROL BAD (judge accepted it)'}")
        ok_all &= not v
    print(f"SUMMARY c31pred: {len(jobs)} predecessor controls, {sum(r['ok'] for r in res)} FAIL as required; "
          f"{'PASS' if ok_all else 'FAIL'}")
    (od / "c31pred.json").write_text(json.dumps(dict(jobs=res, infos=infos, self_controls={"PRED-c1": s1, "PRED-c2": s2, "PRED-c3": s3}, ok=ok_all), indent=1))
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
