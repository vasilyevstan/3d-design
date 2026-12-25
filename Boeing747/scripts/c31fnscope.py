"""C31b D-C31b-CTL-P5 (b) at function scope: is a gate PATH (named root functions of one script plus every repo symbol they
reach, transitively) byte-identical to main 8caf095, and does it reach none of the symbols C31b changed?

Usage: PY c31fnscope.py SCRIPT.py ROOT[,ROOT...] [--ref 8caf095] [--json OUT] [--forbid NAME,...]
                        [--expect-changed ROOT[,ROOT...]] [--mutate ROOT]

Method (mechanical, AST):
  - symbol table per repo module (Boeing747/scripts, Margaret/scripts), current file and `git show REF:<path>`:
    every top-level def / class, every top-level statement that binds a name (Assign / AnnAssign / AugAssign / For / With /
    If / Try / Import*: the WHOLE statement is that name's definition, so a name bound inside an `if K != 1.0:` block carries the
    whole block), and every top-level statement that binds no name (module-init side effects: attribute stores such as
    `PG.x = ...`, calls) which is reached whenever its module is reached.
  - every reached module runs its module-init statements, and so does every repo module it imports at top level (import side
    effects such as proof_gates' monkeypatches of c30paths are on the path).
  - reach: from each root, collect every Name load and every `ALIAS.attr` where ALIAS is a module alias of a repo module
    (`import c31geo as C`, `from roads_c26 import FA`); resolve to (module, symbol) and recurse into that symbol's statement.
    A Name that is also a local variable still counts (over-inclusion only makes the check stricter).  `getattr(ALIAS, ...)`,
    `ALIAS.__dict__` or `vars(ALIAS)` on a repo module reaches EVERY symbol of that module (printed as DYNAMIC).
  - each reached symbol: its statement's ast.dump (no line numbers) on the current file vs REF -> identical / changed / new /
    missing.  The c31paths repoint normalisation of c31repointonly (CP.c3X(...) <-> the old absolute scratch roots) is applied, so a
    repoint-only symbol is identical.  Comments are not in the AST.
  - verdict PATH-IDENTICAL = every reached symbol identical AND none of --forbid reached.
Controls (must FAIL): --expect-changed ROOTS (a path that reaches a C31b-changed symbol must classify CHANGED) and --mutate ROOT
(the current source of ROOT with its first numeric constant x 1.01, in memory, must classify CHANGED).
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c31repointonly as RO  # noqa: E402

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]


def opt(k, d=None):
    for i, a in enumerate(sys.argv[1:]):
        if a == f"--{k}":
            return sys.argv[i + 2]
        if a.startswith(f"--{k}="):
            return a.split("=", 1)[1]
    return d


REF = opt("ref", "8caf095")
DYN_FUNCS = ("getattr", "vars", "hasattr", "setattr")


class Mod:
    def __init__(self, name, src, cur):
        self.name, self.src, self.cur = name, src, cur
        t = ast.parse(src)
        t = (RO.NormCur() if cur else RO.NormRef()).visit(t)
        ast.fix_missing_locations(t)
        self.tree = t
        self.defs, self.init, self.alias, self.guards = {}, [], {}, []
        for st in t.body:
            names = bound(st)
            if isinstance(st, ast.Expr) and isinstance(st.value, ast.Constant) and isinstance(st.value.value, str):
                continue                                    # module docstring
            if is_main_guard(st):
                continue                                    # entry point: not executed on import, not part of a path
            if isinstance(st, ast.Assert):
                self.guards.append(st)                      # value-neutral import guard: listed, never recursed
                continue
            if names:
                for n in names:
                    self.defs.setdefault(n, []).append(st)
            else:
                self.init.append(st)
            for n in ast.walk(st) if isinstance(st, (ast.Import, ast.ImportFrom, ast.If, ast.Try)) else []:
                if isinstance(n, ast.Import):
                    for a in n.names:
                        self.alias[(a.asname or a.name).split(".")[0]] = ("mod", a.name.split(".")[0])
                elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0:
                    for a in n.names:
                        self.alias[a.asname or a.name] = ("sym", n.module.split(".")[0], a.name)

    def dump(self, sym):
        sts = self.defs.get(sym)
        return None if sts is None else "\n".join(ast.dump(s, include_attributes=False) for s in sts)


def is_main_guard(st):
    return isinstance(st, ast.If) and isinstance(st.test, ast.Compare) and isinstance(st.test.left, ast.Name) \
        and st.test.left.id == "__name__"


PYLIB_REF = "sys.path.append('<c30>/pylib313')"
PYLIB_CUR = "if os.environ.get('C31_PYLIB'):\n    sys.path.append(os.environ['C31_PYLIB'])"


def norm_init(st):
    """the one C31b library-path repoint (c30geo manifold3d pylib, brief 'known blocker'): both forms -> '<PYLIB>'."""
    u = ast.unparse(st)
    return "<PYLIB>" if u in (PYLIB_REF, PYLIB_CUR) else ast.dump(st, include_attributes=False)


def bound(st):
    if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [st.name]
    out = []
    for n in ast.walk(st):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            out.append(n.id)
        elif isinstance(n, (ast.FunctionDef, ast.ClassDef)):
            out.append(n.name)
        elif isinstance(n, ast.Import):
            out += [(a.asname or a.name).split(".")[0] for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            out += [a.asname or a.name for a in n.names]
    return sorted(set(out))


def load_mod(name, cur, override=None):
    f = RO.mod_file(name)
    if f is None:
        return None
    if cur:
        src = override if override is not None else f.read_text()
    else:
        b = RO.git_show(REF, RO.rel(f))
        if b is None:
            return None
        src = b.decode()
    return Mod(name, src, cur)


def reach(script_mod, roots, cur, overrides=None):
    overrides = overrides or {}
    mods = {}

    def M(name):
        if name not in mods:
            mods[name] = load_mod(name, cur, overrides.get(name) if cur else None)
        return mods[name]
    smod = Path(script_mod).stem
    seen, todo, dyn = set(), [tuple(r.split(":", 1)) if ":" in r else (smod, r) for r in roots], set()
    inited = set()
    while todo:
        mn, sym = todo.pop()
        if (mn, sym) in seen:
            continue
        seen.add((mn, sym))
        m = M(mn)
        if m is None:
            continue
        if mn not in inited:                               # module-init side effects run whenever the module is reached,
            inited.add(mn)                                 # and every repo module it imports at top level runs its own init
            for i, st in enumerate(m.init):
                todo.append((mn, f"<init{i}>"))
            for al in m.alias.values():
                if RO.mod_file(al[1]):
                    todo.append((al[1], "<import>"))
        if sym == "<import>":
            continue
        if sym.startswith("<init"):
            sts = [m.init[int(sym[5:-1])]]
        else:
            sts = m.defs.get(sym)
            if sts is None:
                al = m.alias.get(sym)
                if al and al[0] == "sym" and RO.mod_file(al[1]):
                    todo.append((al[1], al[2]))
                continue
        for st in sts:
            for n in ast.walk(st):
                if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                    if n.id in m.defs:
                        todo.append((mn, n.id))
                    al = m.alias.get(n.id)
                    if al and al[0] == "sym" and RO.mod_file(al[1]):
                        todo.append((al[1], al[2]))
                elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                    al = m.alias.get(n.value.id)
                    if al and al[0] == "mod" and RO.mod_file(al[1]):
                        todo.append((al[1], n.attr))
                        if n.attr in ("__dict__",):
                            dyn.add(al[1])
                elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in DYN_FUNCS and n.args \
                        and isinstance(n.args[0], ast.Name):
                    al = m.alias.get(n.args[0].id)
                    if al and al[0] == "mod" and RO.mod_file(al[1]):
                        dyn.add(al[1])
    for d in sorted(dyn):
        m = M(d)
        if m is not None:
            for s in m.defs:
                if (d, s) not in seen:
                    seen.add((d, s))
    return seen, mods, dyn


def classify(script, roots, forbid, overrides=None):
    cur_seen, cur_mods, dyn = reach(script, roots, True, overrides)
    rows, ok = [], True
    ref_mods = {}
    for mn, sym in sorted(cur_seen):
        if mn not in ref_mods:
            ref_mods[mn] = load_mod(mn, False)
        cm, rm = cur_mods.get(mn), ref_mods[mn]
        if cm is None:
            continue
        if sym == "<import>":
            continue
        if sym.startswith("<init"):
            st = cm.init[int(sym[5:-1])]
            a = norm_init(st)
            b = rm and any(norm_init(s) == a for s in rm.init)
            stt = ("repoint" if a == "<PYLIB>" else "identical") if b else ("missing-ref" if rm is None else "changed")
        else:
            a = cm.dump(sym)
            if a is None:
                continue                                    # alias-only / builtin name
            b = rm.dump(sym) if rm else None
            stt = "new" if b is None else ("identical" if a == b else "changed")
        rows.append(dict(module=mn, symbol=sym, status=stt))
        ok &= stt in ("identical", "repoint")
    for mn in sorted({r["module"] for r in rows}):
        cm, rm = cur_mods.get(mn), ref_mods.get(mn)
        for g in (cm.guards if cm else []):
            a = ast.dump(g, include_attributes=False)
            same = bool(rm) and any(ast.dump(x, include_attributes=False) == a for x in rm.guards)
            rows.append(dict(module=mn, symbol="<guard> " + ast.unparse(g.test)[:90], status="guard-" + ("identical" if same else "changed")))
    hit = sorted({f"{r['module']}.{r['symbol']}" for r in rows if r["symbol"] in forbid})
    ok &= not hit
    return ok, rows, hit, dyn


def mutate(script, root):
    src = Path(script).read_text()
    t = ast.parse(src)
    for st in t.body:
        if isinstance(st, (ast.FunctionDef, ast.ClassDef)) and st.name == root:
            for n in ast.walk(st):
                if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool) \
                        and n.value not in (0, 1):
                    n.value = n.value * 1.01
                    return ast.unparse(t), f"{root}: constant -> {n.value}"
    raise SystemExit(f"--mutate {root}: no numeric constant found")


def main():
    script, roots = Path(ARGS[0]).resolve(), ARGS[1].split(",")
    forbid = set(x for x in (opt("forbid", "") or "").split(",") if x)
    res, allok = {}, True
    ok, rows, hit, dyn = classify(script, roots, forbid)
    chg = [r for r in rows if r["status"] not in ("identical", "repoint") and not r["status"].startswith("guard")]
    gch = [r for r in rows if r["status"] == "guard-changed"]
    print(f"== {script.name} path roots {roots} vs {REF}: {len(rows)} reached symbols in "
          f"{sorted({r['module'] for r in rows})}; dynamic module reach {sorted(dyn) or 'none'}")
    for r in rows:
        print(f"  {r['status']:9s} {r['module']}.{r['symbol']}")
    print(f"GATE PATH-IDENTICAL {script.name} [{','.join(roots)}] vs {REF} (every reached symbol identical; none of "
          f"{sorted(forbid)} reached): {'PASS' if ok else 'FAIL'} reached {len(rows)}, changed/new {len(chg)} "
          f"{[r['module'] + '.' + r['symbol'] + ':' + r['status'] for r in chg][:12]}, forbidden reached {hit or 'none'}; repoint "
          f"{[r['module'] + '.' + r['symbol'] for r in rows if r['status'] == 'repoint']}; value-neutral import guards changed "
          f"{[r['module'] + ' ' + r['symbol'] for r in gch]} (listed, not reached: an assert cannot change a value)")
    allok &= ok
    res["path"] = dict(script=RO.rel(script), roots=roots, ref=REF, ok=ok, rows=rows, forbidden_hit=hit, dynamic=sorted(dyn),
                       closure_sha256={m: hashlib.sha256(RO.mod_file(m).read_bytes()).hexdigest()
                                       for m in sorted({r['module'] for r in rows})})
    ctl = []
    if opt("expect-changed"):
        er = opt("expect-changed").split(",")
        cok, crows, chit, _ = classify(script, er, forbid)
        cchg = [r["module"] + "." + r["symbol"] for r in crows if r["status"] in ("changed", "new", "missing-ref")]
        print(f"CONTROL PATH-IDENTICAL on [{','.join(er)}] (reaches C31b-changed symbols): {'PASS' if cok else 'FAIL'} "
              f"changed {cchg[:10]}, forbidden reached {chit or 'none'}" + ("" if cok else "  NEGATIVE CONTROL OK"))
        ctl.append(dict(name="expect-changed", roots=er, passed=cok, changed=cchg, forbidden_hit=chit))
        allok &= not cok
    if opt("mutate"):
        mr = opt("mutate")
        msrc, what = mutate(script, mr)
        mok, mrows, _, _ = classify(script, roots, forbid, overrides={script.stem: msrc})
        mchg = [r["module"] + "." + r["symbol"] for r in mrows if r["status"] in ("changed", "new", "missing-ref")]
        print(f"CONTROL PATH-IDENTICAL with {what} (in-memory mutation): {'PASS' if mok else 'FAIL'} changed {mchg}"
              + ("" if mok else "  NEGATIVE CONTROL OK"))
        ctl.append(dict(name="mutate", what=what, passed=mok, changed=mchg))
        allok &= not mok
    res["controls"] = ctl
    if opt("json"):
        Path(opt("json")).write_text(json.dumps(res, indent=1))
    print(f"RESULT c31fnscope: {'PASS' if allok else 'FAIL'}")
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
