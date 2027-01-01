#!/usr/bin/env python3
"""N15 F13 budgets from sliced/packed G-code headers (Amendment 1 limits; Amendment 5: PJ-A15 removed, maximum 54:34:31 /
680.37 g / 708), with controls.
Per plate: time = header "total estimated time", grams = sum of "total filament weight [g]", changes = adjacent real tool
selections (M620 S<n>A sequence, count of neighbours that differ; the start load is the first selection).
usage: budget_a380.py KIT.gcode.3mf|--members P1F=path G1=path ... [--controls] [--log F]"""
import sys, re, zipfile, json, argparse
import xml.etree.ElementTree as ET
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common_a380 import gate, ctl, info, LOGF   # noqa: E402

# Amendment 5 (A5.3): PJ-A15 withdrawn (archived white rehearsal, not packed); its allotment removed from the N15 maximum.
# Amendment 13 (A12 line): the P1F limit is 244.66 g (belly cradle). A13.4: PB-N15 is a proof member, capped separately
# (<= 1:30:00 / 15.00 g / 0 changes) and outside the F13 kit totals; its plater_name is "PB-N15: print before P1F".
LIM = {"G1": (3 * 3600 + 15 * 60, 32.00, 90), "P1F": (21 * 3600 + 58 * 60 + 18, 244.66, 197),
       "STAND": (None, 30.00, None), "PB-N15": (1 * 3600 + 30 * 60, 15.00, 0)}
PROOF = {"PB-N15"}
KIT_MAX = (54 * 3600 + 34 * 60 + 31, 680.37, 708)
CAPS = (68 * 3600, 920.00, 800, 4)


def hms(s):
    d = {u: int(v) for v, u in re.findall(r"(\d+)([dhms])", s)}; return int(d.get("d", 0)) * 86400 + int(d.get("h", 0)) * 3600 + int(d.get("m", 0)) * 60 + int(d.get("s", 0))


def fmt(t): return "%d:%02d:%02d" % (t // 3600, t % 3600 // 60, t % 60)


def stats(g):
    head = g[:60000].decode(errors="replace")
    t = hms(re.search(r"total estimated time: ([^\n;]+)", head).group(1))
    ws = [float(x) for x in re.search(r"total filament weight \[g\] : ([^\n]+)", head).group(1).split(",")]
    w = sum(ws)
    seq = [int(x) for x in re.findall(rb"^M620 S(\d+)A", g, re.M)]
    ch = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    tools = sorted(set(seq)) if seq else [i for i, x in enumerate(ws) if x > 0]
    return dict(time=t, grams=round(w, 2), changes=ch, tools=tools)


def kit_members(p):
    z = zipfile.ZipFile(p)
    ms = z.read("Metadata/model_settings.config").decode()
    names = re.findall(r'plater_name" value="([^"]*)"', ms)
    out = {}
    for i, n in enumerate(names, 1):
        out["PB-N15" if n.startswith("PB-N15") else n] = stats(z.read("Metadata/plate_%d.gcode" % i))
    return out


def check(M, tag="", quiet=False):
    res = {}
    for n, s in M.items():
        if n in LIM:
            lt, lg, lc = LIM[n]
            ok = (lt is None or s["time"] <= lt) and s["grams"] <= lg + 1e-9 and (lc is None or s["changes"] <= lc)
            if n == "PJ-A15": ok &= len(s["tools"]) <= 1
            res[n] = ok
            if not quiet:
                gate("F13-%s%s" % (n, tag), ok, "%s / %.2f g / %d changes, tools %s (limits %s / %.2f / %s)" % (
                    fmt(s["time"]), s["grams"], s["changes"], s["tools"], fmt(lt) if lt else "-", lg, lc if lc is not None else "-"))
    K = {n: s for n, s in M.items() if n not in PROOF}      # A13.4: proof members outside the kit totals
    T = sum(s["time"] for s in K.values()); W = sum(s["grams"] for s in K.values()); C = sum(s["changes"] for s in K.values())
    slots = sorted(set(t for s in M.values() for t in s["tools"]))
    ok = T <= KIT_MAX[0] and W <= KIT_MAX[1] + 1e-9 and C <= KIT_MAX[2] and len(slots) <= CAPS[3]
    res["KIT"] = ok
    if not quiet:
        gate("F13-KIT%s" % tag, ok, "%d kit members%s: %s / %.2f g / %d changes, slots %s (N15 maximum %s / %.2f / %d; owner caps %s / %.2f / %d / %d slots)" % (
            len(K), (" (+ %s outside the totals)" % sorted(set(M) - set(K))) if len(K) < len(M) else "", fmt(T), W, C, [t + 1 for t in slots], fmt(KIT_MAX[0]), KIT_MAX[1], KIT_MAX[2], fmt(CAPS[0]), CAPS[1], CAPS[2], CAPS[3]))
    return res, (T, W, C)


def controls(M):
    import copy
    for n, (lt, lg, lc) in LIM.items():
        if n not in M: continue
        for what, f in (("time", lambda s, lt=lt: s.__setitem__("time", lt + 1) if lt else None),
                        ("grams", lambda s, lg=lg: s.__setitem__("grams", round(lg + 0.01, 2))),
                        ("changes", lambda s, lc=lc: s.__setitem__("changes", lc + 1) if lc is not None else None)):
            if (what == "time" and lt is None) or (what == "changes" and lc is None): continue
            C = copy.deepcopy(M); f(C[n])
            r, _ = check(C, quiet=True)
            ctl("C-F13-%s-%s+1" % (n, what), r[n], "%s %s set to %s" % (n, what, fmt(C[n]["time"]) if what == "time" else C[n][what]))
    if "PJ-A15" in M:
        C = copy.deepcopy(M); C["PJ-A15"]["tools"] = [0, 1]; C["PJ-A15"]["changes"] = 1
        r, _ = check(C, quiet=True); ctl("C-F13-PJ-A15-one-tool-change", r["PJ-A15"], "PJ-A15 with one tool change (tools T0,T1)")
    if PROOF & set(M):
        C = copy.deepcopy(M); C["P1F"] = dict(C["P1F"]); pb = C.pop("PB-N15"); C["P1F+PB"] = pb      # the coupon costed as a kit member
        r, tot = check(C, quiet=True); ctl("C-F13-PB-COSTED", r["KIT"], "PB-N15 counted inside the kit totals (%s / %.2f g / %d)" % (fmt(tot[0]), tot[1], tot[2]))
    C = copy.deepcopy(M); k = next(iter(C)); C[k]["tools"] = C[k]["tools"] + [4]
    r, _ = check(C, quiet=True); ctl("C-F13-fifth-slot", r["KIT"], "a fifth slot injected on %s" % k)
    for d, nm in ((1, "time"), (0.01, "grams"), (1, "changes")):
        C = copy.deepcopy(M); _, (T, W, Cc) = check(C, quiet=True)
        k = "P2" if "P2" in C else next(k_ for k_ in C if k_ not in PROOF)
        need = {"time": KIT_MAX[0] - T + d, "grams": round(KIT_MAX[1] - W + d, 2), "changes": KIT_MAX[2] - Cc + d}[nm]
        C[k][nm] = C[k][nm] + need
        r, _ = check({kk: vv for kk, vv in C.items() if kk not in LIM or kk == k}, quiet=True)
        r2, tot = check(C, quiet=True)
        ctl("C-F13-KIT-%s+1" % nm, r2["KIT"], "kit %s pushed to the N15 maximum + %s (%s)" % (nm, d, fmt(tot[0]) if nm == "time" else tot[1 if nm == "grams" else 2]))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("src", nargs="?"); ap.add_argument("--members", nargs="*", default=[])
    ap.add_argument("--controls", action="store_true"); ap.add_argument("--log")
    a = ap.parse_args()
    if a.log: LOGF[0] = a.log
    if a.src:
        M = kit_members(a.src)
    else:
        M = {}
        for kv in a.members:
            n, p = kv.split("=", 1)
            if ":" in p and not Path(p).exists():
                f, pl = p.rsplit(":", 1); M[n] = stats(zipfile.ZipFile(f).read("Metadata/plate_%s.gcode" % pl))
            else:
                M[n] = stats(zipfile.ZipFile(p).read("Metadata/plate_1.gcode"))
    info("members: " + json.dumps({k: dict(v, time=fmt(v["time"])) for k, v in M.items()}))
    check(M)
    if a.controls: controls(M)
