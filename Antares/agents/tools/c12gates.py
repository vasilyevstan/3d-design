"""c12 gates G1 (rows) and G2 (pipe), photo-side, native pixel centres, first-hit owners, on the c9 worker (c9gates_w.py):
  python3 c12gates.py job <job.json>                writes the worker job (c10gates' tasks with the c12 rows added)
  python3 c12gates.py reduce <out-prefix> [variant] prints the G1/G2 lines (and c10gates' R2 lines for G4)
G1 (ruling-c12 D3): rows v1220 / v1240 at the C2 targets and v1260..v1340 every 10 at the raw photo-side edges; the row's
aft-most first hit must be the cover, rubber or strip; p95 |err| <= 0.50 mm and max <= 0.75 mm over the 9 rows.
G2 (D4): the Tailpipe's aft end on row v1380 within 10 px of u 3212, and the Tailpipe's vertical centre in each of the
pipe columns (u 3195.5, 3205.5) within 10 px of v 1365 (photo rim v 1341..1389)."""
import sys, re
from pathlib import Path
import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS)); import c10gates as G  # noqa: E402
G1 = {1220: 3237.96, 1240: 3247.76, 1260: 3250, 1270: 3249, 1280: 3248, 1290: 3244, 1300: 3239, 1310: 3235, 1320: 3229,
      1330: 3220, 1340: 3203}
G.ROWS = sorted(set(G.ROWS) | set(G1))


def reduce(prefix, var="base"):
    import json
    A = np.load(prefix + ".npz"); R = json.loads(Path(prefix + ".json").read_text()); nm = ["-"] + R["names_all"]
    o, dd, f = G.camera(); fails = []
    ids = A[f"{var}|rows|ids"].reshape(len(G.ROWS), -1); P = A[f"{var}|rows|P"].reshape(len(G.ROWS), -1, 3)
    us = np.arange(G.U0, G.U1 + 1) + .5; row = {v: ([nm[i] for i in ids[k]], P[k]) for k, v in enumerate(G.ROWS)}
    def last(v, pat=None):
        n, p = row[v]; k = [j for j, s in enumerate(n) if s != "-" and (pat is None or re.search(pat, s))]
        return (us[k[-1]], n[k[-1]], p[k[-1]], float((p[k[-1]] - o) @ dd / f)) if k else (None, None, None, None)
    errs = []
    for v, t in G1.items():
        u, n, p, s = last(v)
        if u is None: print(f"G1 row v{v} NO HIT"); fails.append(f"G1 v{v} missing"); continue
        e = (u - t) * s; errs.append(abs(e)); ok = bool(re.search(G.R1_OWN, n))
        print(f"G1 row v{v} target {t} model {u} err {e:+.3f} mm owner {n} at ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f}){'' if ok else '  <- WRONG OWNER'}")
        if not ok: fails.append(f"G1 v{v} owner {n}")
    p95, mx = float(np.percentile(errs, 95)), max(errs)
    print(f"G1 rows ({len(errs)}) p95 {p95:.3f} max {mx:.3f} (gate p95 <= 0.50, max <= 0.75)")
    if len(errs) != 11 or p95 > .5 or mx > .75: fails.append(f"G1 p95 {p95:.3f} max {mx:.3f}")
    u, _, _, _ = last(1380, r"^Tailpipe$"); ua, na, _, _ = last(1380)
    print(f"G2 pipe tip v1380 Tailpipe aft end {u} (target 3212 +- 10); row's aft-most hit {ua} {na}")
    if u is None or abs(u - 3212) > 10: fails.append(f"G2 tip {u}")
    pc = A[f"{var}|pipecol|ids"].reshape(len(G.PIPECOLS), -1)
    for c, uu in enumerate(G.PIPECOLS):
        vv = [1320 + j for j, i in enumerate(pc[c]) if nm[i] == "Tailpipe"]
        ctr = (min(vv) + max(vv)) / 2 if vv else None
        print(f"G2 pipe column u{uu + .5}: Tailpipe v {min(vv) if vv else '-'}..{max(vv) if vv else '-'} centre {ctr} (target 1365 +- 10)")
        if ctr is None or abs(ctr - 1365) > 10: fails.append(f"G2 rim centre u{uu + .5} {ctr}")
    for v in G1:
        n, _ = row[v]; bad = sorted({s for s in n if re.search(G.PROTECT, s)})
        if bad: print(f"  protected first hits v{v}: {bad}")
    print("G12RESULT", var, "PASS" if not fails else "FAIL " + "; ".join(fails))
    G.reduce(prefix, var, "r2")


if __name__ == "__main__":
    if sys.argv[1] == "job":
        import json
        extra = [json.loads(Path(p).read_text()) for p in sys.argv[3:]]
        T = G.tasks()
        Path(sys.argv[2]).write_text(json.dumps({"variants": [{"name": "base", "tasks": T}] + [dict(v, tasks=T) for v in extra]}))
    else:
        reduce(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "base")
