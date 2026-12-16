"""c8 gates (ruling-c8-final, items 1 and 2 plus the standard rows), likeness only.
usage: python3 c8gates.py run  --cand B2.blend --base C7NG.blend --out DIR      (Blender workers, cached per blend)
       python3 c8gates.py eval --out DIR [--views-cand D --views-base D]       (rows, controls, report.md / report.json)"""
import argparse, json, os, re, subprocess, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import compare as cmp  # noqa: E402

BL = "/Applications/Blender.app/Contents/MacOS/Blender"
REF = HERE.parent / "ref"; CAMS = REF / "cameras"
F = 1.02002
PS = CAMS / "photo-side.json"; OS_ = CAMS / "owner-side.json"
BEAD = [r"^L front frame trim$", r"^L A-foot trim sweep$", r"^L front belt trim$"]
BEAD_N = ["L front frame trim", "L A-foot trim sweep", "L front belt trim"]
STATIONS = [(1330, 880), (1220, 960), (1207, 980), (1205, 990)]
U_X9 = 1628.0                       # x -9 finished at the header height on photo-side (projected 1626-1631)
CHAIN = [(1628, 714.7), (1625, 715), (1560, 735), (1440, 805), (1330, 880), (1220, 960), (1207, 980), (1205, 990),
         (1600, 986), (1628, 985.6)]  # photo-side dlo_L outer rim from x -9 on the header, down the A-pillar, round the toe, along the belt to x -9
NL = (-80.0, 80.0, 0.25)            # normal-line samples, px (the C0 matcher's diagnostic reach)
SILL = [(1050.4, 1415.0), (1500.0, 1416.0), (2000.0, 1422.0), (2370.0, 1424.0)]  # photo-side outline lower edge (= sill_L)
X2 = (-36.0, 28.0)
U2 = (1063.0, 2326.0)   # judged columns: photo-side sill front corner (u 1063, x -35.9) to the rear arch join (photo edge leaves the sill at u 2327, x 26.6)
ROSTER = [r"^[LR] rocker$", r"^[LR] A-post shut face$", r"^Rear floor pan$", r"^Cabin floor$", r"^[LR] B-post inner return$"]
WRITE1 = [r"^[LR] front frame trim$", r"^[LR] A-foot trim sweep$", r"^[LR] front belt trim$", r"^[LR] front frame$"]
WRITE = WRITE1 + ROSTER
VALID = [f"{s} {n}" for s in "LR" for n in ("front frame trim", "A-foot trim sweep", "front belt trim", "front frame",
                                            "rocker", "A-post shut face", "B-post inner return")] + ["Rear floor pan", "Cabin floor"]


def chain_samples():
    P = np.array(CHAIN, float); S, N = [], []
    c = np.array([1900.0, 850.0])     # inside the window opening
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a); k = max(1, int(np.ceil(L)))
        d = (b - a) / L; n = np.array([d[1], -d[0]])
        for t in np.arange(k) / k:
            p = a + (b - a) * t; nn = n if np.dot(p - c, n) > 0 else -n
            S.append(p); N.append(nn)
    S.append(P[-1]); N.append(N[-1])
    return np.array(S), np.array(N)


def u_of_x(x, z=7.14):
    cam = json.loads(PS.read_text())
    return float(cmp.project(cam, [[x, -27.0, z]])[0][0, 0])


def job_for(tag):
    S, N = chain_samples(); t = np.arange(NL[0], NL[1] + 1e-9, NL[2])
    UV = (S[:, None, :] + N[:, None, :] * t[None, :, None]).reshape(-1, 2)
    i1 = [{"kind": "points", "key": "i1n", "camera": str(PS), "uv": UV.tolist()},
          {"kind": "grid", "key": "i1g", "camera": str(PS), "box": [1180, 1640, 690, 1010, 1.0]},
          {"kind": "grid", "key": "osg", "camera": str(OS_), "objects": BEAD_N, "margin": 12, "step": 0.5}]
    i2 = [{"kind": "bottom", "key": "i2", "camera": str(PS), "u": [np.floor(u_of_x(X2[0])) - 6, np.ceil(u_of_x(X2[1])) + 6],
           "v": [1360, 1480]}]
    V = [{"name": "base", "tasks": i1 + i2}]
    if tag == "cand":
        V += [{"name": "nosweep", "hide": [r"^L A-foot trim sweep$", r"^R A-foot trim sweep$"], "tasks": i1},
              {"name": "bottom82", "bottom": {"names": ROSTER, "z_from": 7.0 * F + 1.0, "dz": 1.2 * F,
                                              "x": [X2[0] - 0.5, X2[1] + 0.5]}, "tasks": i2}]
    return {"variants": V, "valid": VALID}


def cmd_run(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    procs = []
    for tag, blend in (("cand", a.cand), ("base", a.base)):
        if (out / f"{tag}.npz").exists() and not a.force:
            continue
        j = out / f"{tag}_job.json"; j.write_text(json.dumps(job_for(tag)))
        log = open(out / f"{tag}.log", "w")
        procs.append((tag, subprocess.Popen([BL, "-b", "--factory-startup", blend, "--python-exit-code", "1", "-P",
                                             str(HERE / "c8gates_w.py"), "--", str(j), str(out / f"{tag}.npz")],
                                            stdout=log, stderr=subprocess.STDOUT)))
    for tag, p in procs:
        print(tag, "rc", p.wait())


# ------------------------------------------------------------------------------------------------------------ eval
def load(out, tag):
    return dict(np.load(out / f"{tag}.npz")), json.loads((out / f"{tag}.json").read_text())


def mmpp(cam, P):
    d = cmp.project(cam, P)[1]
    return d / cmp.px_scale(cam)


def item1(A, R, var):
    cam = json.loads(PS.read_text()); names = ["-"] + R["names"]
    bead = np.array([n in BEAD_N for n in names]); paint = np.array([R["mat"].get(n) == "01 • Midnight pine satin" if n != "-" else False
                                                                    for n in names])
    S, N = chain_samples(); t = np.arange(NL[0], NL[1] + 1e-9, NL[2]); nt = len(t)
    ids = A[f"{var}|i1n|ids"].reshape(len(S), nt); P = A[f"{var}|i1n|P"].reshape(len(S), nt, 3)
    errs, cross, depthP = np.full(len(S), np.nan), np.zeros(len(S), int), []
    for k in range(len(S)):
        b, p = bead[ids[k]], paint[ids[k]]
        tr = [i for i in range(nt - 1) if (b[i] and p[i + 1]) or (p[i] and b[i + 1])]   # bead <-> paint = outer edge
        # an outer edge has the bead on the inner (-t) side and paint outward; count those only
        tr = [i for i in tr if b[i] and p[i + 1]]
        cross[k] = len(tr)
        if tr:
            i = min(tr, key=lambda i: abs(t[i] + NL[2] / 2)); errs[k] = t[i] + NL[2] / 2
    # mm per px at each sample: depth of the nearest bead hit on its line, else the line's first hit
    mm = np.full(len(S), np.nan)
    for k in range(len(S)):
        q = P[k][np.isfinite(P[k][:, 0])]
        if len(q):
            mm[k] = float(mmpp(cam, q[:1])[0])
    mm = np.where(np.isfinite(mm), mm, np.nanmedian(mm))
    e_mm = errs * mm
    # model -> trace: every outer-boundary pixel of the named bead (bead pixel with a 4-neighbour of paint) up to x -9
    g = A[f"{var}|i1g|ids"]; GB = bead[g]; GP = paint[g]
    nb = np.zeros_like(GB)
    nb[1:, :] |= GP[:-1, :]; nb[:-1, :] |= GP[1:, :]; nb[:, 1:] |= GP[:, :-1]; nb[:, :-1] |= GP[:, 1:]
    vv, uu = np.nonzero(GB & nb); U = uu + 1180.0; Vv = vv + 690.0
    keep = U <= U_X9; U, Vv = U[keep], Vv[keep]
    D = cmp.dist_to_poly(np.column_stack([U, Vv]), np.array(CHAIN, float), 0.25) if len(U) else np.array([])
    mm_med = float(np.nanmedian(mm))
    st = []
    for s in STATIONS:
        k = int(np.argmin(np.linalg.norm(S - np.array(s), axis=1)))
        st.append({"node": s, "err_px": None if np.isnan(errs[k]) else float(errs[k]), "err_mm": None if np.isnan(e_mm[k]) else float(e_mm[k]),
                   "crossings": int(cross[k])})
    holes = int(np.sum(cross == 0)); dbl = int(np.sum(cross > 1))
    a_t = np.abs(e_mm[np.isfinite(e_mm)]); a_m = D * mm_med
    both = np.concatenate([a_t, a_m]) if len(a_m) else a_t
    # owner-side: one connected bright run through the foot (8-connected bead pixels that include all three named objects)
    og = A[f"{var}|osg|ids"]; ob = bead[og]
    from scipy import ndimage as nd
    lab, nlab = nd.label(ob, structure=np.ones((3, 3)))
    comps = []
    for c in range(1, nlab + 1):
        m = lab == c; comps.append({"px": int(m.sum()), "objects": sorted({names[i] for i in np.unique(og[m])})})
    comps.sort(key=lambda c: -c["px"])
    sweep_ok = bool(comps) and set(BEAD_N) <= set(comps[0]["objects"]) and all(c["px"] < 4 for c in comps[1:])
    r = {"samples": int(len(S)), "holes": holes, "double": dbl, "coverage": 1.0 - holes / len(S),
         "t2m_p95": float(np.percentile(a_t, 95)) if len(a_t) else None, "t2m_max": float(a_t.max()) if len(a_t) else None,
         "m2t_p95": float(np.percentile(a_m, 95)) if len(a_m) else None, "m2t_max": float(a_m.max()) if len(a_m) else None,
         "m2t_px": int(len(a_m)), "p95": float(np.percentile(both, 95)) if len(both) else None,
         "max": float(both.max()) if len(both) else None, "mm_per_px": mm_med, "stations": st,
         "station_max": max((abs(s["err_mm"]) for s in st if s["err_mm"] is not None), default=None),
         "owner_side_components": comps[:4], "owner_side_one_sweep": sweep_ok}
    r["worst_t2m"] = [[float(S[k][0]), float(S[k][1]), float(e_mm[k])] for k in np.argsort(-np.nan_to_num(np.abs(e_mm), nan=-1))[:5]]
    if len(a_m):
        w = np.argsort(-a_m)[:5]; r["worst_m2t"] = [[float(U[k]), float(Vv[k]), float(a_m[k])] for k in w]
    r["hole_ranges"] = runs(S, cross == 0); r["double_ranges"] = runs(S, cross > 1)
    r["pass"] = bool(holes == 0 and dbl == 0 and r["p95"] is not None and r["p95"] <= 0.30 and r["max"] <= 0.50
                     and r["station_max"] is not None and r["station_max"] <= 0.50 and sweep_ok)
    return r


def runs(S, m):
    out, k = [], 0
    while k < len(m):
        if m[k]:
            j = k
            while j + 1 < len(m) and m[j + 1]:
                j += 1
            out.append([S[k].round(1).tolist(), S[j].round(1).tolist(), int(j - k + 1)]); k = j + 1
        else:
            k += 1
    return out[:12]


def photo_edge(u):
    """Diagnostic lane: the photographed body-to-shadow edge per column, steepest grey drop in v 1390-1445 (7-column mean)."""
    from PIL import Image
    g = np.asarray(Image.open(REF / "photos" / "photo-side.png").convert("L")).astype(float)
    out = []
    for uu in u:
        c = g[1390:1445, int(uu) - 3:int(uu) + 4].mean(1); out.append(1390 + int(np.argmin(np.diff(c))) + 0.5)
    return np.array(out)


def sill_v(u):
    P = np.array(SILL); return np.interp(u, P[:, 0], P[:, 1])


ARCH = r"(?i)tyre|rim|wheel|arch|lip|disc|hub|lug|nuts|liner|tub|mud|flap"


def item2(A, R, var):
    cam = json.loads(PS.read_text()); names = ["-"] + R["names"]
    u, v, ids, P = A[f"{var}|i2|u"], A[f"{var}|i2|v"], A[f"{var}|i2|ids"], A[f"{var}|i2|P"]
    ok = np.isfinite(v) & np.isfinite(P[:, 0])
    inx = (u >= U2[0]) & (u <= U2[1])          # fixed native columns (photo-defined ends), independent of the model
    own = np.array([names[i] for i in ids])
    arch = np.zeros(len(u), bool)
    judged = inx & ok
    mm = np.full(len(u), np.nan); mm[ok] = mmpp(cam, P[ok])
    err = (v - sill_v(u)) * mm            # + = model bottom below the photographed edge (low)
    e = err[judged]
    rost = {}
    for n in own[judged]:
        rost[n] = rost.get(n, 0) + 1
    excl = sorted({n for n in own[inx & arch]})
    excl_cols = [[float(u[k]), own[k]] for k in np.nonzero(inx & arch)[0]]
    cols = int(inx.sum()); holes = int(np.sum(~ok[inx]))
    st = {}
    for x in (-30, -15, 0, 20):
        k = int(np.argmin(np.where(judged, np.abs(P[:, 0] - x), np.inf)))
        st[x] = {"u": float(u[k]), "err_mm": float(err[k]), "owner": own[k], "z_hit": float(P[k, 2]),
                 "trace_v": float(sill_v(u[k])), "v_z7.14": float(cmp.project(cam, [[P[k, 0], P[k, 1], 7.0 * F]])[0][0, 1]),
                 "model_v": float(v[k])}
    r = {"columns": cols, "judged": int(judged.sum()), "holes": holes, "excluded_arch_cols": len(excl_cols),
         "excluded_objects": excl, "excluded_u": [min((c[0] for c in excl_cols), default=None), max((c[0] for c in excl_cols), default=None)],
         "max_low": float(e.max()), "max_high": float(-e.min()), "mean": float(e.mean()), "p95_abs": float(np.percentile(np.abs(e), 95)),
         "roster": dict(sorted(rost.items(), key=lambda kv: -kv[1])), "stations": st, "mm_per_px": float(np.nanmedian(mm))}
    r["max_abs"] = max(r["max_low"], r["max_high"])
    pe = photo_edge(u); ep = (v - pe) * mm; ep = ep[judged]
    r["photo_lane"] = {"max_low": float(ep.max()), "max_high": float(-ep.min()), "mean": float(ep.mean()),
                       "by_x": {f"{a}..{b}": [float(np.median(((v - pe) * mm)[judged & (P[:, 0] >= a) & (P[:, 0] < b)]))]
                                for a, b in ((-36, -28), (-28, -15), (-15, 0), (0, 15), (15, 27))}}
    r["by_object"] = {n: {"cols": int(((own == n) & judged).sum()), "x": [float(P[(own == n) & judged, 0].min()), float(P[(own == n) & judged, 0].max())],
                          "z": [float(P[(own == n) & judged, 2].min()), float(P[(own == n) & judged, 2].max())],
                          "err": [float(err[(own == n) & judged].min()), float(err[(own == n) & judged].max())]}
                      for n in r["roster"]}
    r["pass"] = bool(holes == 0 and r["max_low"] <= 0.30 and r["max_high"] <= 0.30)
    r["_err"] = err.tolist(); r["_u"] = u.tolist(); r["_judged"] = judged.tolist()
    return r


def regress(Rc, Rb):
    KEYS = ("transform", "materials", "visibility", "modifiers", "mesh", "material", "tris")
    Hc, Hb = Rc["hashes"], Rb["hashes"]; rows = []
    for n in sorted(set(Hc) | set(Hb)):
        b, c = Hb.get(n), Hc.get(n)
        d = ["added"] if b is None else ["removed"] if c is None else [k for k in KEYS if b.get(k) != c.get(k)]
        if d:
            rows.append({"object": n, "differs": d, "write_set": any(re.search(r, n) for r in WRITE)})
    return rows


def views_rows(d):
    rep = json.loads((Path(d) / "report.json").read_text())
    return rep


def cmd_eval(a):
    out = Path(a.out)
    Ac, Rc = load(out, "cand"); Ab, Rb = load(out, "base")
    res = {"item1": {"b2": item1(Ac, Rc, "base"), "c7ng": item1(Ab, Rb, "base"), "b2_nosweep": item1(Ac, Rc, "nosweep")},
           "item2": {"b2": item2(Ac, Rc, "base"), "c7ng": item2(Ab, Rb, "base"), "b2_bottom82": item2(Ac, Rc, "bottom82")},
           "length": {"b2": Rc["length"], "c7ng": Rb["length"]}, "valid": {"b2": Rc["valid"], "c7ng": Rb["valid"]},
           "regress": regress(Rc, Rb)}
    for k in res["item2"]:
        r = res["item2"][k]; np.savez(out / f"i2_{k}.npz", u=r.pop("_u"), err=r.pop("_err"), judged=r.pop("_judged"))
    (out / "gates.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res[k] for k in ("item1", "item2", "length")}, indent=1, default=str)[:20000])


def main():
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="cmd", required=True)
    r = s.add_parser("run"); r.add_argument("--cand", required=True); r.add_argument("--base", required=True)
    r.add_argument("--out", required=True); r.add_argument("--force", action="store_true")
    e = s.add_parser("eval"); e.add_argument("--out", required=True)
    a = p.parse_args(); {"run": cmd_run, "eval": cmd_eval}[a.cmd](a)


if __name__ == "__main__":
    main()
