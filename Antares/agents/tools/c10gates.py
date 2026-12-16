"""c10 gates (photo-side, native pixel centres, first-hit owners). Two steps around the c9 worker (c9gates_w.py):
  python3 c10gates.py job <job.json> [variant.json ...]   writes the worker job (base variant plus any extra variants)
  python3 c10gates.py reduce <out-prefix> <variant> [--r3-only|--r1-only|--r2-only]   prints the R1/R2/R3 gate lines
The c10 ruling's targets: R1 six bumper rows (p95 <= 0.50, max <= 0.75 mm, owner cover/rubber/strip) and the pipe row v 1390
(Tailpipe within 10 px of u 3212); R2 paint rows v 975/1025, lens rows v 1060/1160/1170/1180 (10 px each) and the v 1210 shelf
(cover-owned span 24 +- 10 px, <= 2 px of anything else after the tail face); R3 the low backer's 2D scan (max <= 0.30 mm above
the L rear belt trim's top, every column present)."""
import json, sys, re
from pathlib import Path
import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS)); import compare as cmp  # noqa: E402
CAM = TOOLS.parent / "ref" / "cameras" / "photo-side.json"
J17 = Path("/Users/stanvasilyev/.copilot/session-state/dcc2c95a-a557-40b3-8022-165f550d2081/files/r18/c9/work/j17.json")
ROWS = [975, 1025, 1060, 1075, 1125, 1160, 1170, 1175, 1180, 1210, 1220, 1240, 1260, 1300, 1330, 1350, 1380, 1390]
U0, U1 = 2950, 3499
PIPECOLS = [3195, 3205]
# R3 clip, frozen from shipped c9: the columns aft of the divider (x > its z31 rear edge) where the c9 belt trim is a first hit,
# i.e. where the opening's bottom edge is the belt. Out: 31.25/31.5 (the divider foot covers the belt) and 38.5..40 (aft of
# the belt trim's end: shut face, quarter, loop and C-pillar). A clip column with no belt hit in the candidate FAILs.
R3_CLIP = [31.0] + [round(x, 2) for x in np.arange(31.75, 38.2501, .25)]
XS = np.round(np.arange(30, 40.0001, .25), 3); ZS = np.round(np.arange(28.5, 35.0001, .02), 3); Y_GRID = -19.3
R1_ROWS = dict(zip([1220, 1240, 1260, 1300, 1330, 1350], [3237.96, 3247.76, 3251.15, 3251.74, 3242.56, 3232.63]))
R1_OWN = r"^Rear bumper (cover|rubber moulding|rubbing strip)$"
PROTECT = r"^(Tail panel inner|Boot floor|Rear floor pan|Rear groove web.*|.*arch lip.*)$"
R2_PAINT = dict(zip([975, 1025], [3189.96, 3200.91]))
R2_LENS = dict(zip([1060, 1160, 1170, 1180], [3206.78, 3207.72, 3208.34, 3208.96]))
R2_OUTER = dict(zip([1075, 1125, 1175], [3207.13, 3201.85, 3200.43]))
LENS = r"^L (smoked lamp lens|upper optic|upper optic\.001|lower optic|lower optic\.001)$"
FACE = r"^(Boot lid tail panel|Tail lamp bridge|L (smoked lamp lens|upper optic|upper optic\.001|lower optic|lower optic\.001|rolled rear quarter|tail corner under lid)|Tail shut strip|Tail shut web|Lid side shut web.*)$"


def tasks():
    cam = str(CAM); T = []
    T.append({"key": "rows", "kind": "points", "camera": cam, "uv": [[i + .5, v] for v in ROWS for i in range(U0, U1 + 1)]})
    T.append({"key": "pipecol", "kind": "points", "camera": cam, "uv": [[u + .5, v] for u in PIPECOLS for v in range(1320, 1421)]})
    j = json.loads(J17.read_text()); r3 = [t for t in j["variants"][0]["tasks"] if t["key"] == "r3z31.0"][0]
    T.append({"key": "r3z31", "kind": "points", "camera": cam, "uv": r3["uv"]})
    c = json.loads(CAM.read_text())
    P = np.array([[x, Y_GRID, z] for x in XS for z in ZS])
    T.append({"key": "bl", "kind": "points", "camera": cam, "uv": cmp.project(c, P)[0].tolist()})
    return T


def camera():
    c = json.loads(CAM.read_text()); w, x, y, z = c["rotation_quat_wxyz"]
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    return np.array(c["location"]), R @ np.array([0, 0, -1.]), c["width"] * c["lens_mm"] / c["sensor_width_mm"]


def reduce(prefix, var, only=None):
    A = np.load(prefix + ".npz"); R = json.loads(Path(prefix + ".json").read_text()); nm = ["-"] + R["names_all"]; mat = R["mat"]
    o, dd, f = camera(); res = {"FAIL": []}
    ids = A[f"{var}|rows|ids"].reshape(len(ROWS), -1); P = A[f"{var}|rows|P"].reshape(len(ROWS), -1, 3)
    row = {v: ([nm[i] for i in ids[k]], P[k]) for k, v in enumerate(ROWS)}
    us = np.arange(U0, U1 + 1) + .5
    def last(v, pat=None, matname=None):
        n, p = row[v]
        k = [j for j, s in enumerate(n) if s != "-" and (pat is None or re.search(pat, s)) and (matname is None or mat.get(s) == matname)]
        return (us[k[-1]], n[k[-1]], float((p[k[-1]] - o) @ dd / f)) if k else (None, None, None)
    def first(v, pat):
        n, _ = row[v]; k = [j for j, s in enumerate(n) if re.search(pat, s)]
        return us[k[0]] if k else None
    if only in (None, "r1"):
        errs = []
        for v, t in R1_ROWS.items():
            u, n, s = last(v)
            if u is None: print(f"R1 row v{v} NO HIT"); res["FAIL"].append(f"R1 v{v} missing"); continue
            e = (u - t) * s; errs.append(abs(e)); ok = bool(re.search(R1_OWN, n))
            print(f"R1 row v{v} target {t} model {u} err {e:+.3f} mm owner {n}{'' if ok else '  <- WRONG OWNER'}")
            if not ok: res["FAIL"].append(f"R1 v{v} owner {n}")
        if errs:
            p95, mx = float(np.percentile(errs, 95)), max(errs); print(f"R1 bumper rows p95 {p95:.3f} max {mx:.3f} (gate p95 <= 0.50, max <= 0.75)")
            if p95 > .5 or mx > .75: res["FAIL"].append(f"R1 p95 {p95:.3f} max {mx:.3f}")
        u, _, _ = last(1390, r"^Tailpipe$"); ua, na, _ = last(1390)
        print(f"R1 pipe row v1390 Tailpipe aft end {u} (target 3212 +- 10); row's aft-most hit {ua} {na}")
        if u is None or abs(u - 3212) > 10: res["FAIL"].append(f"R1 pipe {u}")
        for v in list(R1_ROWS) + [1380]:
            n, _ = row[v]; bad = sorted({(s) for s in n if re.search(PROTECT, s)})
            if bad:
                k = [us[j] for j, s in enumerate(n) if re.search(PROTECT, s)]; print(f"  protected first hits v{v}: {bad} u {min(k)}..{max(k)}")
        pc = A[f"{var}|pipecol|ids"].reshape(len(PIPECOLS), -1)
        for c, u in enumerate(PIPECOLS):
            vv = [1320 + j for j, i in enumerate(pc[c]) if nm[i] == "Tailpipe"]
            print(f"  pipe column u{u + .5}: Tailpipe v {min(vv) if vv else '-'}..{max(vv) if vv else '-'} centre {((min(vv) + max(vv)) / 2) if vv else '-'} (photo rim 1341..1389, centre 1365)")
    if only in (None, "r2"):
        paint = mat.get("Boot lid tail panel")
        for v, t in R2_PAINT.items():
            u, n, _ = last(v, matname=paint); ok = u is not None and abs(u - t) <= 10
            print(f"R2 paint v{v} target {t} model {u} ({(u - t) if u else 0:+.2f} px) owner {n}{'' if ok else '  <- FAIL'}")
            if not ok: res["FAIL"].append(f"R2 paint v{v}")
        for v, t in R2_LENS.items():
            u, n, _ = last(v, LENS); ok = u is not None and abs(u - t) <= 10
            print(f"R2 lens v{v} target {t} model {u} ({(u - t) if u else 0:+.2f} px) owner {n}{'' if ok else '  <- FAIL'}")
            if not ok: res["FAIL"].append(f"R2 lens v{v}")
        for v, t in R2_OUTER.items():
            u, n, _ = last(v); print(f"  report outer v{v} photo {t} model {u} ({(u - t) if u else 0:+.2f} px) {n}")
        lines = json.loads((TOOLS.parent / "ref" / "lines" / "photo-side.json").read_text())["lines"]["tail_lamp_L"]
        pts = lines["pts"] + ([lines["pts"][0]] if lines.get("closed") else [])
        for v in R2_LENS:
            xs = sorted(a + (c - a) * (v - b) / (d - b) for (a, b), (c, d) in zip(pts, pts[1:]) if (b <= v < d) or (d <= v < b))
            uf = first(v, LENS); _, _, s = last(v, LENS)
            if xs and uf is not None: print(f"  report lens fore end v{v} photo {xs[0]:.2f} model {uf} signed {(uf - xs[0]) * s:+.3f} mm (+ = aft)")
        n, _ = row[1210]; kf = [j for j, s in enumerate(n) if re.search(FACE, s)]
        if not kf: print("R2 shelf v1210 no tail face"); res["FAIL"].append("R2 shelf no face")
        else:
            j = kf[-1] + 1; gap = 0
            while j < len(n) and n[j] != "Rear bumper cover": gap += 1; j += 1
            span = 0
            while j < len(n) and n[j] == "Rear bumper cover": span += 1; j += 1
            between = sorted(set(n[kf[-1] + 1:kf[-1] + 1 + gap]))
            ok = gap <= 2 and abs(span - 24) <= 10
            print(f"R2 shelf v1210 tail face ends {us[kf[-1]]} ({n[kf[-1]]}); gap {gap} px {between}; cover span {span} px "
                  f"{us[kf[-1] + 1 + gap] if span else '-'}..{us[kf[-1] + gap + span] if span else '-'} (target 24 +- 10, gap <= 2){'' if ok else '  <- FAIL'}")
            if not ok: res["FAIL"].append(f"R2 shelf gap {gap} span {span}")
    if only in (None, "r3"):
        rid = A[f"{var}|r3z31|ids"]; rP = A[f"{var}|r3z31|P"]
        xr = max(rP[k][0] for k, i in enumerate(rid) if nm[i] == "L rear frame divider")
        ids = A[f"{var}|bl|ids"].reshape(len(XS), len(ZS)); worst = (0, None, None); cols = 0; miss = []; tot = 0
        for c, x in enumerate(XS):
            n = [nm[i] for i in ids[c]]
            if x <= xr or round(float(x), 2) not in R3_CLIP:
                hs = [ZS[k] for k in range(len(ZS)) if n[k] == "L quarter shut backer low"]
                if hs and x > xr: print(f"  R3 outside clip x {x}: low-backer first hits z {min(hs)}..{max(hs)}; belt {'yes' if 'L rear belt trim' in n else 'no'}")
                continue
            bt = [ZS[k] for k in range(len(ZS)) if n[k] == "L rear belt trim"]
            if not bt: miss.append(float(x)); continue
            cols += 1; top = max(bt)
            hs = [ZS[k] - top for k in range(len(ZS)) if n[k] == "L quarter shut backer low" and ZS[k] > top]
            tot = max(tot, .02 * len(hs))
            if hs and max(hs) > worst[0]: worst = (max(hs), float(x), float(top))
        z31 = [k for k, i in enumerate(rid) if nm[i] == "L quarter shut backer low"]
        run = (max(rP[k][0] for k in z31) - min(rP[k][0] for k in z31)) if z31 else 0
        print(f"R3 divider rear at z31 {xr:.3f}; columns {cols}; columns with no belt hit {miss}; highest low-backer hit above the "
              f"belt top {worst[0]:.2f} mm at x {worst[1]} (datum {worst[2]}); largest exposed height (c9 metric) {tot:.2f}; z31 run {run:.3f}")
        if miss or worst[0] > .30: res["FAIL"].append(f"R3 max {worst[0]:.2f} missing {len(miss)}")
    print("RESULT", var, "PASS" if not res["FAIL"] else "FAIL " + "; ".join(res["FAIL"]))
    return res


if __name__ == "__main__":
    if sys.argv[1] == "job":
        T = tasks(); V = [{"name": "base", "tasks": T}]
        for p in sys.argv[3:]:
            v = json.loads(Path(p).read_text()); v["tasks"] = T; V.append(v)
        Path(sys.argv[2]).write_text(json.dumps({"variants": V, "valid": json.loads(Path(sys.argv[2]).read_text()).get("valid", [])
                                                 if Path(sys.argv[2]).exists() else []}))
    else:
        only = next((a[2:-5] for a in sys.argv[4:] if a.endswith("-only")), None)
        reduce(sys.argv[2], sys.argv[3], only)
