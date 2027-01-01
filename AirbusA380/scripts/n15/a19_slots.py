#!/usr/bin/env python3
"""A19: F12-SLOTS re-read on the delivered kit budget. f12_a9.py's SLOTS clause reads the top-level kit/budget-n15.log
(a pre-a18 kit); the A19 F12 run therefore cited a stale kit. This applies the same clause (same regexes, same test:
G1 tools == {0, 1, 2} and an F13-KIT PASS line with slots [1, 2, 3, 4]) to the budget log given. Light reader.
Usage: a19_slots.py BUDGET_LOG [--control]"""
import hashlib, json, re, sys
from pathlib import Path

B = Path(sys.argv[1])
print("INFO a19_slots.py sha256 %s; budget %s (sha %s)" % (hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12], B,
                                                          hashlib.sha256(B.read_bytes()).hexdigest()[:12]))


def slots(text):
    tools = set()
    for l in text.splitlines():
        m = re.search(r"^GATE F13-G1 PASS: .*tools (\[[0-9, ]+\])", l)
        if m: tools = set(json.loads(m.group(1)))
    kl = [l for l in text.splitlines() if l.startswith("GATE F13-KIT PASS") and "slots [1, 2, 3, 4]" in l]
    ok = tools == {0, 1, 2} and bool(kl)
    return ok, "G1 tools %s (white/charcoal/alloy, stock rides on charcoal), kit %s" % (sorted(tools), kl[0][14:160] if kl else "no F13-KIT PASS line")


t = B.read_text()
ok, txt = slots(t)
print("GATE F12-SLOTS %s: %s" % ("PASS" if ok else "FAIL", txt))
# control: the same log with the G1 line's tools list carrying a 4th tool (slot-4 road in G1) must fail
tc = re.sub(r"(GATE F13-G1 PASS: .*tools )\[0, 1, 2\]", r"\1[0, 1, 2, 3]", t)
okc, txtc = slots(tc)
print("CONTROL C-F12-SLOTS-TOOL4 %s: F13-G1 tools planted [0, 1, 2, 3]: %s" % (
    "PASSES -> CONTROL BROKEN" if okc else "fails the gate as required: NEGATIVE CONTROL OK", txtc))
# control: the F13-KIT line with 5 slots must fail
tk = t.replace("slots [1, 2, 3, 4]", "slots [1, 2, 3, 4, 5]")
okk, txtk = slots(tk)
print("CONTROL C-F12-SLOTS-KIT5 %s: F13-KIT slots planted [1, 2, 3, 4, 5]: %s" % (
    "PASSES -> CONTROL BROKEN" if okk else "fails the gate as required: NEGATIVE CONTROL OK", txtk))

# F12-LIST re-read with the kit items on the delivered kit: FORBID literal parsed from f12_audit.py (no import), the
# f12_a9.forbid9 lay/run mapping, and kit/ -> kit/a19/ (the top-level kit/ logs belong to a pre-a18 kit).
import ast
if len(sys.argv) > 3:
    LAY, RUN, KIT = sys.argv[2], sys.argv[3], sys.argv[4]
    ROOT = Path(__file__).resolve().parents[2]
    src = (ROOT / "scripts/n15/f12_audit.py").read_text()
    tree = ast.parse(src)
    FORBID = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "FORBID")
    items = []
    for what, f, rx in FORBID:
        f = f.replace("gear/run5/lay_a3/", LAY + "/").replace("gear/run5/run_a3/", RUN + "/")
        if f.startswith("kit/"): f = KIT + "/" + f[4:]
        items.append((what, f, rx))

    def lst(flip=None):
        bad = []
        for i, (what, f, rx) in enumerate(items):
            p = ROOT / f
            hit = [l for l in (p.read_text().splitlines() if p.exists() else []) if re.search(rx, l)]
            if flip == i: hit = []
            if flip is None: print("INFO   F12-LIST %-70s %s: %s" % (what[:70], f, hit[0][:110] if hit else "NO PASS LINE"))
            if not hit: bad.append(what)
        return bad
    bad = lst()
    print("GATE F12-LIST %s: %d forbid-list items each tied to a PASS gate line (%s, %s, %s); missing %s" % (
        "PASS" if not bad else "FAIL", len(items), LAY, RUN, KIT, bad))
    k = next(i for i, (w, f, r) in enumerate(items) if "byte identity" in w)
    bc = lst(flip=k)
    print("CONTROL C-F12-LIST-A19 %s: BYTE-ID line removed: missing %s" % (
        "fails the gate as required: NEGATIVE CONTROL OK" if bc else "PASSES -> CONTROL BROKEN", bc))
