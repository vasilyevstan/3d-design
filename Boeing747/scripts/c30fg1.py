"""C30 FINAL-G FG1 audit: G9a groove depth with the ruled exceptions, the per-sample residual and the SKIN-LIMITED tag audit.

usage: c30fg1.py RUN G9_JSON OUT_JSON [--control=d|e|f] [--expect-fail]

Inputs: RUN/geometry.json (fg1 block: per-groove-point class depth D_class, ray-cast skin thickness t_i, cut depth D_i, share, tag; and
the groove polylines), RUN/stl (colour bodies, installed frame) and the c30g9 G9a FF0 output (G9_JSON: per 0.25 mm sample band-min in
the prism and rounded bead models, status pass / fail / unclassified).

Gate G9a-FG1 (FINAL-G FG1 c/d): 0 unclassified; every sample whose band-min (min of prism, rounded) < 0.300 is a ruled exception:
  E1 SKIN-LIMITED: the nearest fg1 groove point (same groove) carries a LEGITIMATE tag ((t_i - 0.60) / share < D_class), deposited
     >= 0.20, at most 10 % of the feature's samples, every continuous E1 interval extent <= 3.0 mm;
  E2 colour-boundary crossing (cheatline over a door outline, fin motif over the rudder line): within +-0.50 mm arc length of a
     crossing on that groove (lip colour, both sides, changes between consecutive samples; crossing at the midpoint), deposited >= 0.20;
  anything else under 0.300 FAILS.
Residual audit (FG1 b): every fg1 groove point t_i - share * D_i >= 0.60 (- 0.001).
Tag audit (FG1 b): every SKIN-LIMITED tag legitimate.
Controls (--control): d = one deepened sample left at residual 0.59; e = a SKIN-LIMITED tag forged on a sample with t - 0.60 >= D_class
(placed on a failing-or-forced-failing sample so the exception would be used); f = an E2 claim 0.80 mm from the nearest crossing.
C-G1a = this audit on the v4w FF0 output (run4, no fg1 log).
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30g9_ff0 as F  # noqa: E402

THR, E_DEP, E1_FRAC, E1_EXT, E2_WIN, RES = 0.300, 0.20, 0.10, 3.0, 0.50, 0.60
E2_FEATURES = ("Door outline", "Upper deck door outline", "Cargo door outline", "Rudder line")
S = F.S


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) if "=" in a else (a[2:], "1") for a in argv if a.startswith("--"))
    run, g9j, outp = Path(args[0]), Path(args[1]), Path(args[2])
    ctl = opt.get("control")
    geo = json.loads((run / "geometry.json").read_text())
    G9 = json.loads(g9j.read_text())["g9a"]
    pls, samp, meta, zrk = F.build_samples(geo)
    gs = G9["samples"]
    assert len(gs) == len(samp), f"sample count {len(gs)} != {len(samp)} (geometry.json does not match the G9 run)"
    for a, b in zip(samp, gs):
        assert a["key"][0] == b["g"] and abs(a["s"] - b["s"]) < 1e-3, "sample order mismatch"
    fg1 = (geo.get("fg1") or {}).get("samples") or []
    lines, OUT = [], dict(run=str(run), g9=str(g9j), control=ctl)

    def gate(nm, ok, msg):
        lines.append(f"GATE {nm}: {'PASS' if ok else 'FAIL'} {msg}"); print(lines[-1], flush=True); return ok

    # ---------------------------------------------------------------- fg1 groove points -> installed frame, per groove
    by_g = {}
    pl_by = {pl["g"]: pl for pl in pls}
    for e in fg1:
        e["pw"] = None
    # the fg1 log is written per groove call in the same order as geometry.json grooves; match by feature + group + nearest point
    for pl in pls:
        cand = [e for e in fg1 if e["feature"] == pl["feature"] and e["group"] == pl["group"]]
        if not cand:
            continue
        P = np.array([F.warp(np.array(e["p"], float) * S, np.array([0, 0, 1.0]), np.array([1.0, 0, 0]),
                             F.part_of(np.array(e["p"], float) * S, e["group"]), *zrk)[0] for e in cand])
        d = np.linalg.norm(P[:, None, :] - pl["p"][None, :, :], axis=2)          # (cand, polyline points)
        mine = [cand[i] for i in np.nonzero(d.min(1) < 1e-3)[0]]
        by_g[pl["g"]] = mine
    n_matched = sum(len(v) for v in by_g.values())
    OUT["fg1_points"] = len(fg1); OUT["fg1_points_matched_to_grooves"] = n_matched

    # ---------------------------------------------------------------- controls that forge the log
    forged = None
    if ctl == "d":
        e = max((e for e in fg1 if e["t"] is not None and e["d"] >= e["d_class"] - 1e-6), key=lambda e: e["d"])
        e["d"] = round((e["t"] - 0.59) / e["share"], 4); forged = dict(kind="residual 0.59", feature=e["feature"], i=e["i"], p=e["p"], d=e["d"])
    if ctl == "e":
        e = next(e for e in fg1 if e["tag"] is None and e["t"] is not None and (e["t"] - RES) / e["share"] >= e["d_class"]
                 and e["feature"] == "Door outline")
        e["tag"] = "SKIN-LIMITED"; forged = dict(kind="forged SKIN-LIMITED", feature=e["feature"], i=e["i"], p=e["p"], t=e["t"], d_class=e["d_class"])

    # ---------------------------------------------------------------- residual + tag audits
    res_bad = [e for e in fg1 if e["t"] is not None and e["t"] - e["share"] * e["d"] < RES - 1e-3]
    tag_bad = [e for e in fg1 if e["tag"] == "SKIN-LIMITED" and not ((e["t"] - RES) / e["share"] < e["d_class"] + 1e-6)]
    no_t = [e for e in fg1 if e["t"] is None]
    gate("FG1-b residual t_i - share * D_i >= 0.60 at every groove point (fg1 log)", len(fg1) > 0 and not res_bad,
         f"{len(fg1)} points, {len(res_bad)} below 0.60" + (f" e.g. {res_bad[0]['feature']} i {res_bad[0]['i']} t {res_bad[0]['t']} d {res_bad[0]['d']}" if res_bad else "")
         + f"; {len(no_t)} without t")
    gate("FG1-b SKIN-LIMITED tags legitimate ((t_i - 0.60) / share < D_class)", not tag_bad,
         f"{sum(e['tag'] == 'SKIN-LIMITED' for e in fg1)} tags, {len(tag_bad)} illegitimate"
         + (f" e.g. {tag_bad[0]['feature']} i {tag_bad[0]['i']} t {tag_bad[0]['t']} d_class {tag_bad[0]['d_class']}" if tag_bad else ""))

    # ---------------------------------------------------------------- per-sample status, E1 tag lookup
    dep = np.array([min(x["prism"], x["rounded"]) if x["prism"] is not None and x["rounded"] is not None else np.nan for x in gs])
    st = [x["status"] for x in gs]
    under = np.array([(not np.isfinite(v)) or v < THR for v in dep])

    def nearest_fg1(k):
        g = samp[k]["key"][0]; c = by_g.get(g) or []
        if not c:
            return None
        P = np.array([F.warp(np.array(e["p"], float) * S, np.array([0, 0, 1.0]), np.array([1.0, 0, 0]),
                             F.part_of(np.array(e["p"], float) * S, e["group"]), *zrk)[0] for e in c])
        return c[int(np.argmin(np.linalg.norm(P - samp[k]["pw"], axis=1)))]

    if ctl == "e":
        # use the forged tag: force the nearest densified sample of that point to read 0.25 (the exception would be needed)
        fp_ = np.array(forged["p"], float) * S
        k = min((k for k in range(len(samp)) if samp[k]["feature"] == forged["feature"]), key=lambda k: np.linalg.norm(samp[k]["pw"] - fp_))
        dep[k] = 0.25; under[k] = True; st[k] = "fail"; forged["sample"] = k

    # ---------------------------------------------------------------- E2: colour crossings along each groove (lip colour both sides)
    meshes = {}

    def colour_meshes(part):
        if part not in meshes:
            meshes[part] = [(p["slot"], trimesh.load(run / "stl" / p["stl"], process=False)) for p in geo["parts"][part]]
        return meshes[part]

    def lip_colours(idx):
        part = samp[idx[0]]["part"]
        ms = colour_meshes(part)
        Q = []
        for k in idx:
            n = samp[k]["nw"]; t = samp[k]["tw"]; v = np.cross(n, t); v /= np.linalg.norm(v) + 1e-12
            for sg in (1, -1):
                Q.append(samp[k]["pw"] + sg * 0.40 * v + 0.03 * n)
        Q = np.array(Q)
        D = np.stack([trimesh.proximity.closest_point(m, Q)[1] for _, m in ms], axis=1)
        slot = np.array([s for s, _ in ms])[np.argmin(D, axis=1)]
        return slot.reshape(-1, 2)

    need_g = sorted({samp[k]["key"][0] for k in np.nonzero(under)[0] if samp[k]["feature"] in E2_FEATURES})
    crossings = {}
    for g in need_g:
        idx = [k for k in range(len(samp)) if samp[k]["key"][0] == g]
        cols = lip_colours(idx)
        ss = np.array([samp[k]["s"] for k in idx])
        cr = [0.5 * (ss[j] + ss[j + 1]) for j in range(len(idx) - 1) if (cols[j] != cols[j + 1]).any()]
        if meta[g]["closed"] and (cols[-1] != cols[0]).any():
            cr.append(float(ss[-1]) + 0.125)
        crossings[g] = (cr, float(meta[g]["length"]), bool(meta[g]["closed"]))
    OUT["e2_crossings"] = {str(g): [round(c, 3) for c in v[0]] for g, v in crossings.items()}

    def arc_to_cross(k):
        g = samp[k]["key"][0]
        if g not in crossings or not crossings[g][0]:
            return np.inf
        cr, L, closed = crossings[g]
        d = np.abs(np.array(cr) - samp[k]["s"])
        if closed:
            d = np.minimum(d, L - d)
        return float(d.min())

    if ctl == "f":
        # an E2 claim 0.80 mm from the nearest crossing: force the sample nearest to (crossing + 0.80) on the first crossed groove to 0.25
        g = next(g for g, v in crossings.items() if v[0]) if any(v[0] for v in crossings.values()) else None
        if g is None:      # no failing crossed groove in this run: take any E2-feature groove and find its crossings
            for gg in sorted({samp[k]["key"][0] for k in range(len(samp)) if samp[k]["feature"] in E2_FEATURES}):
                idx = [k for k in range(len(samp)) if samp[k]["key"][0] == gg]
                cols = lip_colours(idx); ss = np.array([samp[k]["s"] for k in idx])
                cr = [0.5 * (ss[j] + ss[j + 1]) for j in range(len(idx) - 1) if (cols[j] != cols[j + 1]).any()]
                if cr:
                    crossings[gg] = (cr, float(meta[gg]["length"]), bool(meta[gg]["closed"])); g = gg; break
        # the sample whose distance to its NEAREST crossing is closest to 0.80 (a fixed crossing + 0.80 can sit near a second crossing)
        idx = [k for k in range(len(samp)) if samp[k]["feature"] in E2_FEATURES and samp[k]["key"][0] in crossings and crossings[samp[k]["key"][0]][0]]
        k = min(idx, key=lambda k: abs(arc_to_cross(k) - 0.80)); g = samp[k]["key"][0]
        cr0 = min(crossings[g][0], key=lambda c: abs(c - samp[k]["s"]))
        dep[k] = 0.25; under[k] = True; st[k] = "fail"
        forged = dict(kind="E2 claim 0.80 from the crossing", g=g, crossing_s=round(cr0, 3), sample_s=round(samp[k]["s"], 3),
                      arc=round(arc_to_cross(k), 3), sample_k=int(k))

    # ---------------------------------------------------------------- classify every under-0.300 sample
    cls = {}
    for k in np.nonzero(under)[0]:
        x = samp[k]
        if st[k] == "unclassified" or not np.isfinite(dep[k]):
            cls[k] = "UNCLASSIFIED"; continue
        e = nearest_fg1(k)
        if e is not None and e["tag"] == "SKIN-LIMITED":
            legit = (e["t"] - RES) / e["share"] < e["d_class"] + 1e-6
            cls[k] = "E1" if (legit and dep[k] >= E_DEP) else ("E1-illegitimate" if not legit else "E1-under-0.20")
            continue
        if x["feature"] in E2_FEATURES:
            a = arc_to_cross(k)
            if a <= E2_WIN + 1e-9:
                cls[k] = "E2" if dep[k] >= E_DEP else "E2-under-0.20"; continue
        cls[k] = "FAIL"
    # per feature E1 share, E1 continuous extents
    byf = {}
    for k in range(len(samp)):
        b = byf.setdefault(samp[k]["feature"], dict(n=0, under=0, E1=0, E2=0, fail=0, min_dep=9.0))
        b["n"] += 1
        if k in cls:
            b["under"] += 1; b["min_dep"] = min(b["min_dep"], float(dep[k]) if np.isfinite(dep[k]) else -1)
            b["E1"] += cls[k] == "E1"; b["E2"] += cls[k] == "E2"; b["fail"] += cls[k] not in ("E1", "E2")
    e1_ext = []
    for g in sorted({samp[k]["key"][0] for k in cls if cls[k] == "E1"}):
        idx = [k for k in range(len(samp)) if samp[k]["key"][0] == g]
        run_ = []
        for k in idx + [None]:
            if k is not None and cls.get(k) == "E1":
                run_.append(k)
            elif run_:
                p0, p1 = samp[run_[0]]["pw"], samp[run_[-1]]["pw"]
                ext = float(samp[run_[-1]]["s"] - samp[run_[0]]["s"]) + 0.25
                e1_ext.append(dict(g=g, feature=samp[run_[0]]["feature"], n=len(run_), extent=round(ext, 3),
                                   start=np.round(p0, 3).tolist(), end=np.round(p1, 3).tolist(),
                                   min_dep=round(float(np.nanmin(dep[run_])), 4)))
                run_ = []
    e1_frac_bad = {f: b for f, b in byf.items() if b["E1"] > E1_FRAC * b["n"]}
    e1_ext_bad = [x for x in e1_ext if x["extent"] > E1_EXT]
    fails = [k for k, c in cls.items() if c not in ("E1", "E2")]
    OUT["by_feature"] = byf; OUT["e1_intervals"] = e1_ext; OUT["forged"] = forged
    OUT["exceptions"] = [dict(feature=samp[k]["feature"], g=samp[k]["key"][0], s=round(samp[k]["s"], 3), installed=np.round(samp[k]["pw"], 3).tolist(),
                              dep=None if not np.isfinite(dep[k]) else round(float(dep[k]), 4), cls=cls[k]) for k in sorted(cls)]
    for f, b in byf.items():
        if b["under"]:
            print(f"FG1 feature {f:26s} n {b['n']:5d} under0.30 {b['under']:4d} E1 {b['E1']:3d} ({100 * b['E1'] / b['n']:.1f} %) E2 {b['E2']:3d} "
                  f"FAIL {b['fail']:4d} min {b['min_dep']:.4f}", flush=True)
    for x in e1_ext:
        print(f"FG1 E1 interval {x['feature']} g{x['g']} n {x['n']} extent {x['extent']} min {x['min_dep']} {x['start']}->{x['end']}", flush=True)
    n_un = sum(1 for s_ in st if s_ == "unclassified")
    ok = (n_un == 0 and not fails and not e1_frac_bad and not e1_ext_bad)
    gate("G9a-FG1 band-min >= 0.300 (both models, 0 unclassified) except ruled E1 (SKIN-LIMITED, >= 0.20, <= 10 %/feature, extent <= 3.0) "
         "and E2 (colour crossing +-0.50, >= 0.20)", ok,
         f"{len(samp)} samples, unclassified {n_un}, under 0.300 {len(cls)}: E1 {sum(c == 'E1' for c in cls.values())}, "
         f"E2 {sum(c == 'E2' for c in cls.values())}, FAIL {len(fails)}; E1 share over 10 %: {sorted(e1_frac_bad)}; E1 extents > 3.0: "
         f"{[(x['feature'], x['extent']) for x in e1_ext_bad]}" + (f"; forged {forged}" if forged else ""))
    OUT["lines"] = lines
    all_ok = all(ln.startswith("GATE") and ": PASS" in ln for ln in lines)
    OUT["all_pass"] = all_ok
    outp.write_text(json.dumps(OUT, indent=1, default=str))
    if "expect-fail" in opt:
        # the control must be caught by its own check, not by the base run's other failures
        caught = None
        if ctl == "d":
            caught = any(e["feature"] == forged["feature"] and e["i"] == forged["i"] and e["p"] == forged["p"] for e in res_bad)
        elif ctl == "e":
            caught = any(e["feature"] == forged["feature"] and e["i"] == forged["i"] and e["p"] == forged["p"] for e in tag_bad)
        elif ctl == "f":
            caught = cls.get(forged["sample_k"]) == "FAIL"
        OUT["control_caught"] = caught
        outp.write_text(json.dumps(OUT, indent=1, default=str))
        print(f"CONTROL C-G1{ctl} forged {forged} caught by its own check: {caught}", flush=True)
        ok_ = (not all_ok) and (caught is not False)
        print("NEGATIVE CONTROL OK (FG1 audit FAILS on the forged item)" if ok_ else "CONTROL BROKEN", flush=True)
        return 0 if ok_ else 1
    print("FG1 ALL PASS" if all_ok else "FG1 FAIL", flush=True)
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
