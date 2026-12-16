"""c7 C0 §1.2 audited-lane matcher: ordered feature / normal search on frozen stations (ruling-c7-final §1.2, C02, DC3).

Stations are frozen trace samples (native px) with an ID, unit normal, sector, edge family and the frozen edge ID they
correspond to; the endpoints are frozen with them. Each station searches along its own normal in a labelled edge image
(every edge pixel carries an edge ID, every ID one family):
  acceptance  |t| <= ACCEPT_PX (16): exactly one crossing of the station's frozen edge ID -> matched, distance |t|;
              two or more distinct crossings of that ID -> ambiguous (FAIL);
  diagnostic  else |t| <= DIAG_PX (80): a crossing of the frozen ID -> displaced, the raw distance is kept in the metric
              (and FAILs: it is outside acceptance); none -> missing.
Edges of other families are never looked at (no fallback to another family); a same-family edge with another ID is
only reported (wrong-edge) when the frozen ID is absent, which FAILs. A predeclared diagnostic station is recorded and
never judged. Judgement after matching: every frozen sector present (else NOT JUDGED, which never passes), coverage
>= 95 % per sector, 0 missing on mandatory stations, no ambiguous / wrong-edge / displaced station, and p95 <= 0.30,
max <= 0.50 local mm over every finite distance (R 0.24 mm recorded, not added). Windows are fixed constants: no camera
residual, holdout or fit error enters the search or the caps.

usage: python3 matcher.py controls --out DIR [--views VIEWS_DIR]     (controls (i)-(v), DC3 retained test, coupling)
       python3 matcher.py run --views VIEWS_DIR --ref REF --out DIR   (side outline on a views render, diagnostic)
       python3 matcher.py invariance --views VIEWS_DIR --ref REF --scratch DIR --out DIR
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REF = HERE.parent / "ref"
ACCEPT_PX = 16.0
DIAG_PX = 80.0
STEP_PX = 0.25
BAND_PX = 1.0          # tangential half-width of the search ray (px)
AMBIG_PX = 3.0         # crossings of one ID further apart than this are distinct
P95_MM, MAX_MM, R_MM = 0.30, 0.50, 0.24
COVER_MIN = 0.95
MM_PER_PX_RULED = 0.0499


def jh(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, default=float).encode()).hexdigest()


def densify(pts, spacing):
    P = np.asarray(pts, float)
    P = P[np.concatenate([[True], np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-9])]  # drop repeated points
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    st = np.arange(0, s[-1] + 1e-9, spacing)
    uv = np.stack([np.interp(st, s, P[:, 0]), np.interp(st, s, P[:, 1])], 1)
    tg = np.gradient(uv, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True) + 1e-12
    return uv, np.stack([-tg[:, 1], tg[:, 0]], 1), tg


def stations(name, pts, spacing, family, edge_id, sectors, diagnostic=(), optional=()):
    """Frozen stations of one trace: sectors = [(name, fn(u, v) -> bool)] in order, first match wins."""
    uv, n, tg = densify(pts, spacing)
    out = []
    for k, (p, nn, tt) in enumerate(zip(uv, n, tg)):
        sid = f"{name}:{k:04d}"
        sec = next((sn for sn, f in sectors if f(p[0], p[1])), None)
        out.append({"id": sid, "uv": [float(p[0]), float(p[1])], "n": [float(nn[0]), float(nn[1])],
                    "t": [float(tt[0]), float(tt[1])], "sector": sec, "family": family, "edge_id": edge_id,
                    "mandatory": sid not in optional, "diagnostic": sid in diagnostic})
    return {"name": name, "stations": out, "sectors": [s for s, _ in sectors],
            "endpoints": [out[0]["uv"], out[-1]["uv"]], "spacing_px": spacing}


def edge(lid, family, pts, closed=False):
    """One model edge: a sub-pixel polyline (native px) with an ID and a family."""
    P = np.asarray(pts, float)
    if closed:
        P = np.vstack([P, P[:1]])
    return {"id": int(lid), "family": family, "a": P[:-1], "b": P[1:]}


def _hits(p, n, E, lim):
    """Signed distances t (|t| <= lim) where the station normal line p + t n crosses the edge's segments."""
    d = E["b"] - E["a"]
    den = n[0] * d[:, 1] - n[1] * d[:, 0]
    ok = np.abs(den) > 1e-12
    w = E["a"] - p
    t = np.where(ok, (w[:, 0] * d[:, 1] - w[:, 1] * d[:, 0]) / np.where(ok, den, 1), np.inf)
    u = np.where(ok, (w[:, 0] * n[1] - w[:, 1] * n[0]) / np.where(ok, den, 1), -1)
    k = ok & (u >= -1e-9) & (u <= 1 + 1e-9) & (np.abs(t) <= lim)
    t = np.sort(t[k])
    if len(t) > 1:  # a vertex shared by two segments is one crossing
        t = t[np.concatenate([[True], np.diff(t) > 1e-6])]
    return list(t)


def match(st, edges, mm_per_px, accept_px=ACCEPT_PX, diag_px=DIAG_PX):
    """Match every station against edges (list of edge()); only the station's own family is looked at."""
    res = []
    for s in st["stations"]:
        p, n = np.asarray(s["uv"]), np.asarray(s["n"])
        own, other = [], []
        for E in edges:
            if E["family"] != s["family"]:
                continue  # other families are never looked at (no fallback)
            for t in _hits(p, n, E, diag_px):
                (own if E["id"] == s["edge_id"] else other).append((E["id"], float(t)))
        own.sort(key=lambda c: abs(c[1])); other.sort(key=lambda c: abs(c[1]))
        acc = [c for c in own if abs(c[1]) <= accept_px]
        r = {"id": s["id"], "sector": s["sector"], "mandatory": s["mandatory"], "diagnostic": s["diagnostic"]}
        if len(acc) >= 2 and max(c[1] for c in acc) - min(c[1] for c in acc) > AMBIG_PX:
            r.update(status="ambiguous", t=[c[1] for c in acc], d_px=None)
        elif acc:
            r.update(status="matched", t=acc[0][1], d_px=abs(acc[0][1]))
        elif own:
            r.update(status="displaced", t=own[0][1], d_px=abs(own[0][1]))
        elif other:
            r.update(status="wrong-edge", t=other[0][1], d_px=None, found_id=other[0][0])
        else:
            r.update(status="missing", t=None, d_px=None)
        r["d_mm"] = None if r["d_px"] is None else r["d_px"] * mm_per_px
        res.append(r)
    return res


def judge(st, res, frozen_sectors=None):
    """Row status after matching. NOT JUDGED (a frozen sector has no station) never passes."""
    secs = frozen_sectors or st["sectors"]
    J = [r for r in res if not r["diagnostic"]]
    cov, why = {}, []
    for sec in secs:
        R = [r for r in J if r["sector"] == sec]
        cov[sec] = None if not R else sum(r["status"] == "matched" for r in R) / len(R)
    absent = [s for s, c in cov.items() if c is None]
    d = np.array([r["d_mm"] for r in J if r["d_mm"] is not None])
    val = {"n": len(J), "coverage": cov, "p95_mm": float(np.percentile(d, 95)) if len(d) else None,
           "max_mm": float(d.max()) if len(d) else None, "R_mm": R_MM,
           "status_counts": {k: sum(r["status"] == k for r in J) for k in ("matched", "displaced", "ambiguous", "wrong-edge", "missing")},
           "diagnostic": {r["id"]: r["status"] for r in res if r["diagnostic"]}}
    if absent:
        return "NOT JUDGED", False, val, [f"frozen sector(s) {absent} have no station"]
    for sec, c in cov.items():
        if c < COVER_MIN:
            why.append(f"sector {sec} coverage {c:.3f} < {COVER_MIN}")
    mm = [r["id"] for r in J if r["mandatory"] and r["status"] == "missing"]
    if mm:
        why.append(f"{len(mm)} mandatory station(s) missing: {mm[:5]}")
    for k in ("ambiguous", "wrong-edge", "displaced"):
        b = [r["id"] for r in J if r["status"] == k]
        if b:
            why.append(f"{len(b)} {k}: {b[:5]}")
    if val["p95_mm"] is None:
        why.append("no finite distance")
    else:
        if val["p95_mm"] > P95_MM:
            why.append(f"p95 {val['p95_mm']:.3f} mm > {P95_MM}")
        if val["max_mm"] > MAX_MM:
            why.append(f"max {val['max_mm']:.3f} mm > {MAX_MM}")
    return ("FAIL" if why else "PASS"), not why, val, why


# ---------------------------------------------------------------------------------------------- controls


def _side_rows(ref=REF):
    tr = json.loads((ref / "lines" / "photo-side.json").read_text())["lines"]
    out = tr["outline"]["pts"]
    sec_o = [("front-end", lambda u, v: u < 700), ("rear-end", lambda u, v: u > 3000),
             ("upper", lambda u, v: v < 1150), ("lower", lambda u, v: True)]
    shut = tr["shut_door_RL"]["pts"]
    sec_s = [("upper", lambda u, v: v < 1090), ("lower", lambda u, v: True)]
    return (stations("photo-side/outline", out, 8.0, "silhouette", 1, sec_o), out,
            stations("photo-side/shut_door_RL", shut, 4.0, "shut", 11, sec_s), shut)


SIDECAR = "audit_sidecar.json"


def sidecar(ref=REF):
    """The auditor's hash-bound sidecar: every section's data must hash to its recorded sha256 (sha256_rule)."""
    j = json.loads((Path(ref) / SIDECAR).read_text())
    for k, v in j["sections"].items():
        h = hashlib.sha256(json.dumps(v["data"], sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
        if h != v["sha256"]:
            raise SystemExit(f"matcher.py: sidecar section {k} sha256 mismatch")
    return j


def tshut_stations(sc):
    """T-shut frozen stations from the sidecar picks: the dark-seam centreline at centre_uv with the image normal;
    the OPEN-diagnostic pick is a predeclared named diagnostic; unreadable appended picks are not stations."""
    picks = [p for p in sc["sections"]["t_shut"]["data"]["picks"] if p.get("readable", True) is not False]
    st = []
    for k, p in enumerate(picks):
        n = np.asarray(p["normal_img"], float); n /= np.linalg.norm(n)
        sid = f"T-shut:{p['pick'][0]},{p['pick'][1]}"
        st.append({"id": sid, "uv": list(map(float, p["centre_uv"])), "n": n.tolist(), "t": [-n[1], n[0]],
                   "sector": "upper" if p["centre_uv"][1] < 1140 else "lower", "family": "shut", "edge_id": 31,
                   "mandatory": p["kind"] != "OPEN-diagnostic", "diagnostic": p["kind"] == "OPEN-diagnostic"})
    return {"name": "photo-side/T-shut", "stations": st, "sectors": ["upper", "lower"],
            "endpoints": [st[0]["uv"], st[-1]["uv"]], "spacing_px": None, "source": "audit_sidecar.json t_shut"}


def _bump(E, s, off_px, lid, family, half=2.5):
    """Cut the true edge E within +-half px (along the tangent) of station s and put a short replacement of edge ID lid
    off_px along the station normal. Returns the edge list."""
    p, n, t = np.asarray(s["uv"]), np.asarray(s["n"]), np.asarray(s["t"])
    m = (E["a"] + E["b"]) / 2
    w = m - p
    keep = (np.abs(w[:, 0] * t[0] + w[:, 1] * t[1]) > half) | (np.abs(w[:, 0] * n[0] + w[:, 1] * n[1]) > 3.0)
    out = [dict(E, a=E["a"][keep], b=E["b"][keep])]
    out.append(edge(lid, family, [p + off_px * n - half * t, p + off_px * n + half * t]))
    return out


def controls(out, mmpp=MM_PER_PX_RULED):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    so, opts, ss, spts = _side_rows()
    fine = lambda P, c=False: densify(np.vstack([P, P[:1]]) if c else P, 0.5)[0]  # 0.5 px segments: cuts stay local
    opts, spts = fine(np.asarray(opts, float), True), fine(np.asarray(spts, float))
    EO, ES = edge(1, "silhouette", opts), edge(11, "shut", spts)
    C = []

    def run(name, st, edges, expected, frozen=None, mm=mmpp, note=""):
        res = match(st, edges, mm)
        status, ok, val, why = judge(st, res, frozen)
        good = (status == "PASS") if expected == "PASS" else (status == expected if expected == "NOT JUDGED" else status != "PASS")
        C.append({"control": name, "expected": expected, "status": status, "ok": bool(good), "value": val, "why": why,
                  "note": note, "mm_per_px": mm})
        return res

    def raw(rr, ids):
        return {r["id"]: r["d_px"] for r in rr if r["id"] in ids}
    run("positive: true outline", so, [EO, ES], "PASS")
    run("positive: true shut", ss, [EO, ES], "PASS")
    mid = so["stations"][len(so["stations"]) // 3]
    for mm in (mmpp, 0.05164377519326518):
        rr = run(f"(i) one sole homologous sample at 9.50 px ({mm:.4f} mm/px)", so, _bump(EO, mid, 9.5, 1, "silhouette") + [ES],
                 "PASS", mm=mm, note=f"station {mid['id']}: 9.50 px = {9.5 * mm:.4f} mm <= {MAX_MM}, p95 passes")
        C[-1]["raw_px"] = raw(rr, [mid["id"]])
        rr = run(f"(ii) 10.5 px on a side row ({mm:.4f} mm/px)", so, _bump(EO, mid, 10.5, 1, "silhouette") + [ES], "FAIL", mm=mm,
                 note=f"10.5 px = {10.5 * mm:.4f} mm > {MAX_MM}")
        C[-1]["raw_px"] = raw(rr, [mid["id"]])
    lost = edge(11, "shut", [[u + 60.0, v] for u, v in spts])
    rr = run("(iii) 60 px lost shut", ss, [EO, lost], "FAIL", note="the shut moved 60 px: outside +-16, found by the +-80 sweep")
    C[-1]["raw_px"] = sorted({round(r["d_px"], 3) for r in rr if r["d_px"] is not None})
    rear = [s for s in so["stations"] if s["sector"] == "rear-end"]
    Ew = [EO]
    for s in rear:
        Ew = _bump(Ew[0], s, 0.0, 0, "silhouette", half=4.5)[:1]
    rp = np.array([s["uv"] for s in rear]) + 5.0 * np.array([s["n"] for s in rear])
    run("(iv) true edge replaced by a wrong edge of the same family (rear end, 5 px)", so, Ew + [edge(2, "silhouette", rp), ES],
        "FAIL", note=f"{len(rear)} rear-end stations: the frozen ID 1 is cut there, silhouette ID 2 sits 5 px out")
    run("(iv) positive: unrelated same-family line alongside the intact true shut", ss,
        [EO, ES, edge(12, "shut", [[u + 60.0, v] for u, v in spts])], "PASS",
        note="a second shut-family edge (ID 12) 60 px away; the frozen ID 11 is intact and is the one matched")
    run("(iv) duplicate of the true edge ID 6 px from it (ambiguous)", ss, [EO, ES, edge(11, "shut", [[u + 6.0, v] for u, v in spts])], "FAIL")
    st5 = dict(so, stations=[s for s in so["stations"] if s["sector"] != "rear-end"])
    run("(v) rear-end sector deleted from the stations", st5, [EO, ES], "NOT JUDGED", frozen=so["sectors"],
        note="NOT JUDGED never passes")
    run("(v') rear-end model edge deleted (stations kept)", so, Ew + [ES], "FAIL", note="missing mandatory stations")
    run("no fallback: the shut replaced by a belt-family edge 4 px away", ss, [EO, edge(21, "belt", [[u + 4.0, v] for u, v in spts])], "FAIL")
    s1, s2 = so["stations"][len(so["stations"]) // 4], so["stations"][len(so["stations"]) // 2]
    E2 = _bump(EO, s1, 10.0, 1, "silhouette")
    E2 = _bump(E2[0], s2, 45.0, 1, "silhouette") + E2[1:]
    rr = run("DC3 retained correspondence: one station at 10 px, one at 45 px", so, E2 + [ES], "FAIL")
    C[-1]["raw_px"] = raw(rr, [s1["id"], s2["id"]])
    C[-1]["ok"] = C[-1]["ok"] and abs(C[-1]["raw_px"][s1["id"]] - 10) < 1e-6 and abs(C[-1]["raw_px"][s2["id"]] - 45) < 1e-6
    if (REF / SIDECAR).exists():
        sc = sidecar(); ts = tshut_stations(sc)
        cl = np.array([s["uv"] for s in ts["stations"]])
        cl = np.vstack([cl[0] + 10 * (cl[0] - cl[1]) / np.linalg.norm(cl[0] - cl[1]), cl,
                        cl[-1] + 10 * (cl[-1] - cl[-2]) / np.linalg.norm(cl[-1] - cl[-2])])  # the seam runs on past the end picks
        ET = edge(31, "shut", densify(cl, 0.5)[0])
        nrm = np.array([s["n"] for s in ts["stations"]]); nrm = np.vstack([nrm[:1], nrm, nrm[-1:]])
        run("T-shut (sidecar): positive, the seam centreline itself", ts, [EO, ET], "PASS",
            note=f"{len(ts['stations'])} stations, OPEN-diagnostic pick predeclared")
        rr = run("(iii) T-shut (sidecar): the shut lost 60 px along its normals", ts,
                 [EO, edge(31, "shut", densify(cl + 60.0 * nrm, 0.5)[0])], "FAIL")
        C[-1]["raw_px"] = sorted({round(r["d_px"], 3) for r in rr if r["d_px"] is not None})
        dg = [s for s in ts["stations"] if s["diagnostic"]][0]
        rr = run("T-shut: the predeclared OPEN-diagnostic station missing (recorded, not judged)", ts,
                 _bump(ET, dg, 200.0, 0, "shut", half=6.0)[:1] + [EO], "PASS")
        C[-1]["note"] = f"{dg['id']}: {next(r['status'] for r in rr if r['id'] == dg['id'])}"
        mand = ts["stations"][4]
        rr = run("T-shut: one mandatory station missing", ts, _bump(ET, mand, 200.0, 0, "shut", half=6.0)[:1] + [EO], "FAIL")
        C[-1]["note"] = f"{mand['id']}: {next(r['status'] for r in rr if r['id'] == mand['id'])}"
    a1 = match(ss, [EO, lost], mmpp, accept_px=max(ACCEPT_PX, 2 * 31.0))
    a3 = match(ss, [EO, lost], mmpp, accept_px=max(ACCEPT_PX, 2 * 7.39))
    same = jh(a1) == jh(a3)
    C.append({"control": "coupled matcher (acceptance = 2 x camera residual) under a residual change 7.39 -> 31.0",
              "expected": "FAIL (invariance)", "status": "invariant" if same else "arrays changed", "ok": not same,
              "note": f"lost-shut statuses {sorted({r['status'] for r in a3})} at 7.39 vs {sorted({r['status'] for r in a1})} at 31.0"})
    (out / "controls.json").write_text(json.dumps({"stations_sha256": {so['name']: jh(so), ss['name']: jh(ss)},
                                                   "sidecar_sha256": hashlib.sha256((REF / SIDECAR).read_bytes()).hexdigest()
                                                   if (REF / SIDECAR).exists() else None, "controls": C},
                                                  indent=1, default=float))
    return C


# ---------------------------------------------------------------------------------------------- real run


def run_views(views, ref, out=None):
    """Side outline on a views render (audited lane, diagnostic): model edge = the full silhouette contour of the
    views mask, ID 1. Camera files are read from ref only for their validity record (residuals); they do not enter
    the search or the caps."""
    import compare as C
    views, ref = Path(views), Path(ref)
    cs, _ = C._contours(C._load_mask(views / "raw" / "mask_photo-side.png"))
    big = max(cs, key=len)
    rep = json.loads((views / "report.json").read_text())
    mm = rep["cameras"]["photo-side"]["mm_per_px_at_car"]
    so, _, _, _ = _side_rows(ref)
    res = match(so, [edge(1, "silhouette", big, closed=True)], mm)
    status, ok, val, why = judge(so, res)
    validity = {c: C.camera_residual_px(json.loads((ref / "cameras" / f"{c}.json").read_text()))
                for c in ("photo-front", "photo-side", "photo-rear-left", "photo-rear-right")}
    o = {"row": "photo-side/outline (matcher, diagnostic in c7 C0)", "status": status, "value": val, "why": why,
         "mm_per_px": mm, "validity_residual_px": validity, "stations_sha256": jh(so),
         "ids": [r["id"] for r in res], "status_array": [r["status"] for r in res], "d_px": [r["d_px"] for r in res],
         "arrays_sha256": jh([[r["id"], r["status"], r["d_px"]] for r in res])}
    if out:
        Path(out).mkdir(parents=True, exist_ok=True); (Path(out) / "run.json").write_text(json.dumps(o, indent=1, default=float))
    return o


def invariance(views, ref, scratch, out):
    """§1.2 invariance (positive): rear-right holdout err_px -> 31.0 in a scratch ref copy; the station and distance
    arrays must be identical (validity may change)."""
    scratch = Path(scratch)
    if scratch.exists():
        shutil.rmtree(scratch)
    shutil.copytree(ref, scratch, copy_function=shutil.copy2)
    cp = scratch / "cameras" / "photo-rear-right.json"
    cj = json.loads(cp.read_text())
    for h in cj["fit"]["holdout"]:
        h["err_px"] = 31.0
    cp.write_text(json.dumps(cj, indent=1))
    a, b = run_views(views, ref), run_views(views, scratch)
    same = a["arrays_sha256"] == b["arrays_sha256"] and a["ids"] == b["ids"] and a["d_px"] == b["d_px"]
    o = {"check": "rear-right holdout err_px = 31.0 (scratch ref)", "identical": same, "arrays_sha256": [a["arrays_sha256"], b["arrays_sha256"]],
         "n_stations": len(a["ids"]), "validity_before": a["validity_residual_px"], "validity_after": b["validity_residual_px"],
         "status": a["status"], "value": a["value"], "scratch_ref": str(scratch)}
    Path(out).mkdir(parents=True, exist_ok=True); (Path(out) / "invariance.json").write_text(json.dumps(o, indent=1, default=float))
    return o


if __name__ == "__main__":
    import argparse
    sys.path.insert(0, str(HERE))
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("controls", "run", "invariance"))
    ap.add_argument("--out", required=True); ap.add_argument("--views"); ap.add_argument("--ref", default=str(REF))
    ap.add_argument("--scratch")
    a = ap.parse_args()
    if a.cmd == "controls":
        C = controls(a.out)
        for c in C:
            print(f"{c['control'][:96]:96s} {c['expected']:17s} {c['status']:14s} {'as required' if c['ok'] else 'NOT AS REQUIRED'}")
        print(f"MATCHER CONTROLS: {sum(c['ok'] for c in C)}/{len(C)} as required")
        sys.exit(0 if all(c["ok"] for c in C) else 1)
    if a.cmd == "run":
        o = run_views(a.views, a.ref, a.out)
        print(o["row"], o["status"], json.dumps(o["value"], default=float)[:400]); print("why:", o["why"][:4])
    if a.cmd == "invariance":
        o = invariance(a.views, a.ref, a.scratch, a.out)
        print("INVARIANCE:", "PASS (identical arrays)" if o["identical"] else "FAIL", o["arrays_sha256"], o["validity_before"]["photo-rear-right"],
              "->", o["validity_after"]["photo-rear-right"])
        sys.exit(0 if o["identical"] else 1)
