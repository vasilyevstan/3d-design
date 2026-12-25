"""C31b D-C31b-CTL (3b) REPOINT-ONLY check: does a gate script, with every repo module it imports (transitively) and every repo
data file those modules name, differ from main 8caf095 ONLY by the c31paths repoint?

Usage: PY c31repointonly.py [--ref 8caf095] [--json OUT] [--expect-not NAME ...] SCRIPT.py ...

Method (mechanical, per closure file):
  - closure = the script + every module it imports at any depth (ast Import / ImportFrom, also inside functions) that exists as
    <name>.py in Boeing747/scripts or Margaret/scripts, + every Boeing747/data/* file whose basename appears as a string literal in
    a closure module.
  - each closure file is compared with `git show REF:<path>`:
      identical                    -> ok
      new (not in REF)             -> ok only for c31paths.py (the repoint module itself), else NOT repoint-only
      changed .py                  -> ASTs compared after normalisation; equal -> ok (repoint only), else NOT repoint-only.
        Normalisation: drop `import c31paths as CP`; current `str(CP.c3X(a, ...))` -> the string '<c3X>/a/...';
        current `CP.c3X(a, ...)` -> `Path('<c3X>/a/...')`; REF string literals '/Volumes/BigMac_Ext/copilot_tmp/boeing747_c3X/rest'
        -> '<c3X>/rest' (and the bare root -> '<c3X>').  Comments are not in the AST; docstrings are (a docstring edit is a change).
        CP.C30_ROOT / CP.C31_ROOT -> Path('<c3X>'); the TMPDIR fallback (`os.environ.get("TMPDIR", <scratch>/tmp)` on REF,
        `os.environ.get("TMPDIR") or tempfile.gettempdir()` now) -> '<TMPDIR>' (scratch temp default only, not an input).
        Every text hunk is also listed with its class (cp-import / cp-path / comment-only / other) for the record.
      changed data file            -> NOT repoint-only.
  - verdict REPOINT-ONLY = every closure file ok.  Closure hashes (sha256 of the current bytes) are printed for the case record.
Control (ruled): c31gstop.py must classify as NOT repoint-only (--expect-not c31gstop.py -> NEGATIVE CONTROL OK when it does).
"""
import ast
import difflib
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SEARCH = [HERE, REPO / "Margaret" / "scripts"]
DATA = REPO / "Boeing747" / "data"
ROOT_RE = re.compile(r"^/Volumes/BigMac_Ext/copilot_tmp/boeing747_(c3[01])(/.*)?$")


def git_show(ref, rel):
    r = subprocess.run(["git", "-C", str(REPO), "show", f"{ref}:{rel}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def rel(p):
    return str(Path(p).resolve().relative_to(REPO))


def mod_file(name):
    for d in SEARCH:
        f = d / f"{name}.py"
        if f.exists():
            return f
    return None


def imports(src):
    out = set()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
            out.add(n.module.split(".")[0])
    return out


def closure(script):
    seen, todo = {}, [Path(script).resolve()]
    while todo:
        f = todo.pop()
        if rel(f) in seen:
            continue
        src = f.read_text()
        seen[rel(f)] = f
        for m in sorted(imports(src)):
            g = mod_file(m)
            if g is not None and rel(g) not in seen:
                todo.append(g)
    data = {}
    names = {p.name: p for p in DATA.rglob("*") if p.is_file()} if DATA.exists() else {}
    for f in list(seen.values()):
        for n in ast.walk(ast.parse(f.read_text())):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                for nm, p in names.items():
                    if nm in n.value and (n.value == nm or n.value.endswith("/" + nm) or n.value.endswith(nm)):
                        data[rel(p)] = p
    return seen, data


class NormCur(ast.NodeTransformer):
    @staticmethod
    def cp(n):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) \
                and n.func.value.id == "CP" and n.func.attr in ("c30", "c31") \
                and all(isinstance(a, ast.Constant) and isinstance(a.value, str) for a in n.args) and not n.keywords:
            return "<" + n.func.attr + ">" + "".join("/" + a.value for a in n.args)
        return None

    def visit_Call(self, n):
        if isinstance(n.func, ast.Name) and n.func.id == "str" and len(n.args) == 1 and not n.keywords:
            s = self.cp(n.args[0])
            if s is not None:
                return ast.copy_location(ast.Constant(value=s), n)
        s = self.cp(n)
        if s is not None:
            return ast.copy_location(ast.Call(func=ast.Name(id="Path", ctx=ast.Load()), args=[ast.Constant(value=s)],
                                              keywords=[]), n)
        self.generic_visit(n)
        return n

    def visit_Attribute(self, n):
        if isinstance(n.value, ast.Name) and n.value.id == "CP" and n.attr in ("C30_ROOT", "C31_ROOT"):
            return ast.copy_location(ast.Call(func=ast.Name(id="Path", ctx=ast.Load()),
                                              args=[ast.Constant(value="<" + n.attr[:3].lower() + ">")], keywords=[]), n)
        self.generic_visit(n)
        return n

    def visit_BoolOp(self, n):
        # c30slice_lib TMP: os.environ.get("TMPDIR") or tempfile.gettempdir()  ==  os.environ.get("TMPDIR", <scratch>/tmp)
        if isinstance(n.op, ast.Or) and len(n.values) == 2 and _is_tmpdir_get(n.values[0], 1) \
                and "gettempdir" in ast.dump(n.values[1]):
            return ast.copy_location(ast.Constant(value="<TMPDIR>"), n)
        self.generic_visit(n)
        return n

    def visit_Import(self, n):
        n.names = [a for a in n.names if a.name != "c31paths"]
        return n if n.names else None


def _is_tmpdir_get(n, nargs):
    return isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" \
        and len(n.args) == nargs and isinstance(n.args[0], ast.Constant) and n.args[0].value == "TMPDIR" \
        and "environ" in ast.dump(n.func.value)


class NormRef(ast.NodeTransformer):
    def visit_Call(self, n):
        if _is_tmpdir_get(n, 2) and isinstance(n.args[1], ast.Constant) and ROOT_RE.match(str(n.args[1].value)):
            return ast.copy_location(ast.Constant(value="<TMPDIR>"), n)
        self.generic_visit(n)
        return n

    def visit_Constant(self, n):
        if isinstance(n.value, str):
            m = ROOT_RE.match(n.value)
            if m:
                return ast.copy_location(ast.Constant(value="<" + m.group(1) + ">" + (m.group(2) or "")), n)
        return n


def norm_dump(src, cur):
    t = ast.parse(src)
    t = (NormCur() if cur else NormRef()).visit(t)
    ast.fix_missing_locations(t)
    return ast.dump(t, include_attributes=False)


def hunks(a, b):
    out = []
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        rem, add = a[i1:i2], b[j1:j2]
        txt = rem + add
        if add and all(re.match(r"\s*import c31paths as CP\b", x) for x in add) and not rem:
            cls = "cp-import"
        elif any("CP.c3" in x for x in add) and any("boeing747_c3" in x for x in rem):
            cls = "cp-path"
        elif all(re.match(r"\s*(#.*)?$", x) for x in txt):
            cls = "comment-only"
        else:
            cls = "other"
        out.append(dict(at=i1 + 1, cls=cls, rem=[x.rstrip()[:160] for x in rem], add=[x.rstrip()[:160] for x in add]))
    return out


def check_file(ref, r, p):
    cur = p.read_bytes()
    old = git_show(ref, r)
    sha = hashlib.sha256(cur).hexdigest()
    if old is None:
        ok = p.name == "c31paths.py"
        return dict(file=r, sha256=sha, status="new", ok=ok, why="the repoint module" if ok else "new file not in " + ref)
    if old == cur:
        return dict(file=r, sha256=sha, status="identical", ok=True)
    if p.suffix != ".py":
        return dict(file=r, sha256=sha, status="changed-data", ok=False, why="data file differs from " + ref)
    hs = hunks(old.decode().splitlines(), cur.decode().splitlines())
    try:
        same = norm_dump(old.decode(), False) == norm_dump(cur.decode(), True)
    except SyntaxError as e:
        same, hs = False, hs + [dict(cls="syntax", err=str(e))]
    return dict(file=r, sha256=sha, status="repoint" if same else "logic", ok=same,
                hunks=[{k: v for k, v in h.items()} for h in hs],
                why=None if same else "AST differs after the repoint normalisation")


def classify(script, ref):
    mods, data = closure(script)
    rows = [check_file(ref, r, p) for r, p in sorted(mods.items())] + [check_file(ref, r, p) for r, p in sorted(data.items())]
    ok = all(x["ok"] for x in rows)
    return dict(script=rel(script), ref=ref, repoint_only=ok, closure=rows,
                closure_sha=hashlib.sha256("".join(x["file"] + x["sha256"] for x in rows).encode()).hexdigest(),
                not_ok=[x["file"] + " (" + x["status"] + ")" for x in rows if not x["ok"]])


def main():
    a = sys.argv[1:]
    ref = a[a.index("--ref") + 1] if "--ref" in a else "8caf095"
    out = a[a.index("--json") + 1] if "--json" in a else None
    expect_not = {a[i + 1] for i, x in enumerate(a) if x == "--expect-not"}
    skip = set()
    for k in ("--ref", "--json", "--expect-not"):
        skip |= {i + 1 for i, x in enumerate(a) if x == k} | {i for i, x in enumerate(a) if x == k}
    scripts = [x for i, x in enumerate(a) if i not in skip]
    res, bad = [], 0
    for s in scripts:
        p = Path(s) if Path(s).is_absolute() else HERE / s
        c = classify(p, ref)
        res.append(c)
        nm = p.name
        n = len(c["closure"])
        if nm in expect_not:
            print(f"CONTROL REPOINT-ONLY {nm} (ruled: must classify NOT repoint-only): "
                  f"{'REPOINT-ONLY -> NEGATIVE CONTROL BROKEN' if c['repoint_only'] else 'NOT repoint-only -> FAIL -> NEGATIVE CONTROL OK'}"
                  f"; closure {n} files; differing {c['not_ok']}")
            bad += c["repoint_only"]
        else:
            print(f"REPOINT-ONLY {nm}: {'YES' if c['repoint_only'] else 'NO'}; closure {n} files sha {c['closure_sha'][:16]}; "
                  f"repointed {[x['file'].split('/')[-1] for x in c['closure'] if x['status'] == 'repoint']}; "
                  f"NOT ok {c['not_ok']}")
    if out:
        Path(out).write_text(json.dumps(res, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
