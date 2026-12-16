"""dispute5 r_c scoring (c7 T4): shade depth beside the band at 92–102°, G-RING quarter / door sectors, kerf about the new corner,
D-CUT picks 3/4 and the T-shut photo checks, per candidate.

  C7_CAND=<t3|t4s1.5|...> python3 c7corner.py run      # probes (cached) + scores -> S7/score_r/<cand>.json + images
  python3 c7corner.py table <cand> ...                  # S7/score_r/report.md from the per-candidate json
"""
import json, math, os, sys
from pathlib import Path
import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))

OUTD = Path(os.environ.get("C7_S7", "")) if os.environ.get("C7_S7") else None
LIP = ("rear rolled arch lip", "rear arch flange")
SKIN = ("rear quarter", "quarter sliver", "rear door skin")
EXCLUDE = r"(?i)shadow floor|not for print"            # rear.EXCLUDE (c6 1h.shade-line convention)
A_SH = np.round(np.arange(85.0, 115.001, 0.25), 3)       # judged 92–102; 85–92 and 102–115 recorded for calibration
PAIR_SIDE = {"type": "PERSP", "location": [32.0, -140.0, 14.0], "rotation_quat_wxyz": [math.cos(math.pi / 4), math.sin(math.pi / 4), 0.0, 0.0],
             "lens_mm": 85.0, "sensor_width_mm": 36.0, "sensor_fit": "AUTO", "width": 1400, "height": 900}
PICKS34 = {(2453, 1180): 0.3859, (2438, 1190): 0.3731}  # T3 frozen |dev| (D-CUT picks 3 / 4)
TIE = [((2530, 1130), False), ((2521, 1150), False), ((2496, 1160), True)]


def profiles(K, cam, ysk=-27.9):
    """radial profiles about the finished arch centre on the plane y = ysk: per angle, r samples 1 px apart at 50 %."""
    CC = np.array([K.fx(K.AX7), K.ARC_Z * K.F])
    uv = K.project(cam, np.array([[CC[0], ysk, CC[1] + 12.5], [CC[0], ysk, CC[1] + 13.5]]))
    ds = 2.0 / float(np.hypot(*(uv[1] - uv[0])))       # finished mm per 50 % pixel
    R = np.arange(10.6, 14.8, ds)
    out = []
    for a in A_SH:
        t = math.radians(a)
        X = np.column_stack([CC[0] + R * math.cos(t), np.full_like(R, ysk), CC[1] + R * math.sin(t)])
        out.append(X)
    return R, np.array(out), ds


def bilinear(g, u, v):
    """sample the 50 % image at full-res pixel coords (u, v) (pixel centre = index + 0.5 at each resolution)."""
    x, y = u / 2 - 0.5, v / 2 - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx_, fy_ = x - x0, y - y0
    x0 = np.clip(x0, 0, g.shape[1] - 2); y0 = np.clip(y0, 0, g.shape[0] - 2)
    return ((1 - fx_) * (1 - fy_) * g[y0, x0] + fx_ * (1 - fy_) * g[y0, x0 + 1] + (1 - fx_) * fy_ * g[y0 + 1, x0] + fx_ * fy_ * g[y0 + 1, x0 + 1])


def run():
    import c7packet as K
    from PIL import Image, ImageDraw
    G = K.G; cand = K.CAND
    S7 = K.S7; SD = S7 / "score_r"; SD.mkdir(exist_ok=True)
    blend = K.T3
    MUT = os.environ.get("C7_CORNER_MUT", "")              # "del": dispute6 §3 control d (door skin and sliver deleted, shade only)
    muts = [{"op": "delete_obj", "obj": r"[LR] (rear door skin|quarter sliver)"}] if MUT == "del" else []
    stag = "shade" + (f"_{MUT}" if MUT else ""); cand = cand + (f"_{MUT}" if MUT else "")
    cams = {"pair-side": PAIR_SIDE, "photo-side": K.cam(K.CAM_AUD)}
    prof = {n: profiles(K, c) for n, c in cams.items()}
    shade_spec = {"exclude": EXCLUDE, "cams": {n: {"cam": c, "uv": K.project(c, prof[n][1].reshape(-1, 3)).round(4).tolist()}
                                               for n, c in cams.items()}}
    dj = next(j for j in K.main_jobs("t3", blend, K.AX7) if j[0] == "dump_t3")          # ctl_jobs reads the candidate dump
    print(*K.run_probe(dj[0], dj[1], dj[2], dj[3], dj[4], **dj[5]), flush=True)
    jobs = [(t, b, ts, m, ax, kw) for t, b, ts, m, ax, kw in K.all_jobs() if t in ("cut_t3k", "cut_t3c", "cutv_t3")]
    jobs += [next(j for j in K.all_jobs() if j[0] == "t3_b"),          # the full packet job (vis, nog, ring): the work dir is shared
             (stag, blend, ["shade"], tuple(muts), K.AX7, {"shade": shade_spec})]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(lambda j: K.run_probe(j[0], j[1], j[2], j[3], j[4], **j[5]), jobs):
            print(*r, flush=True)
    import c7report as RP
    res = {"cand": cand, "blend": str(blend), "sha": K.sha(blend, 16), "geom": G}

    # ---------------------------------------------------------------- 1. shade depth (c6 1h.shade-line convention)
    nm = {v: k for k, v in K.pr(stag)["names_idx"].items()}
    zc, cxd = G["zc"], 38.6
    rlim = (K.AR + 0.33 + 1.50) * K.F; rband = (K.AR + 0.33 + 0.30) * K.F
    sh = {}
    for n in cams:
        R, Xp, ds = prof[n]
        d = np.load(K.W / stag / f"shade_{n}.npz"); own = np.array([nm.get(int(i), "") for i in d["ID"]]).reshape(len(A_SH), len(R))
        uv = d["uv"].reshape(len(A_SH), len(R), 2)
        img = Image.open(K.W / stag / f"mat_{n}.png").convert("L"); g = np.asarray(img, float)
        rows = []
        for i, a in enumerate(A_SH):
            prf = bilinear(g, uv[i, :, 0], uv[i, :, 1]).round()           # 8-bit levels on the profile
            lip = [j for j in range(len(R)) if own[i, j][2:] in LIP and R[j] <= rband]
            if not lip:
                rows.append({"a": float(a), "depth": None, "why": "no lip-owned band on the profile"}); continue
            s0 = lip[-1] + 2; sl = int(np.searchsorted(R, rlim, "right")) - 1
            xd = (Xp[i, :, 0] - K.XO) / K.F; zd = Xp[i, :, 2] / K.F
            stem = (xd >= cxd - 0.05) & (xd <= cxd + 0.55) & (zd >= zc - 0.02)
            # camera ownership after the band: skin (quarter / sliver / door skin) or dark (anything else seen through a kerf)
            j0 = lip[-1] + 1
            cat = ["S" if own[i, j][2:] in SKIN else "G" if own[i, j][2:] in LIP else "D" for j in range(len(R))]
            jd = next((j for j in range(j0, sl + 1) if cat[j] == "D"), None)
            strip = (jd - j0) if jd is not None else None             # skin pixels between the band and the first dark pixel
            je = jd
            while je is not None and je + 1 <= sl and cat[je + 1] == "D":
                je += 1
            best = {"beside": (0.0, None), "band-edge": (0.0, None), "stem": (0.0, None), "skin": (0.0, None)}
            for c in range(s0 + 1, sl - 1):
                if c - 5 < 0 or c + 7 > len(R):
                    continue
                w = prf[c - 5:c + 7]; core = prf[c - 1:c + 3]; md = np.median(w)
                dp = max(core.max() - md, md - core.min())
                k = ("stem" if stem[c - 1:c + 3].any() else
                     ("beside" if strip else "band-edge") if jd is not None and c + 2 >= jd and c - 1 <= je else
                     "beside" if any(cat[q] == "D" for q in range(c - 1, c + 3)) else "skin")
                if dp > best[k][0]:
                    best[k] = (float(dp), float(R[c]))
            rows.append({"a": float(a), "depth": best["beside"][0], "r": best["beside"][1],
                         **{f"{k}_depth": v[0] for k, v in best.items() if k != "beside"},
                         "strip_px": strip, "strip_mm": None if strip is None else float(strip * ds),
                         "dark": None if jd is None else [float(R[jd]), float(R[je])], "band_out": float(R[lip[-1]]),
                         "owners": sorted({o for o in own[i, s0:sl + 1]})})
        sh[n] = rows
        # image: 50 % crop with the 92–102 profiles drawn
        rgb = Image.open(K.W / stag / f"mat_{n}.png").convert("RGB"); dr = ImageDraw.Draw(rgb)
        for i, a in enumerate(A_SH):
            if 92 <= a <= 102 and abs(a * 4 - round(a * 4)) < 1e-6 and abs(a - round(a)) < 1e-6:
                j1 = int(np.searchsorted(R, rlim)); dr.line([tuple(uv[i, 0] / 2), tuple(uv[i, j1] / 2)], fill=(255, 0, 0) if a in (92, 102) else (255, 160, 0))
        c0 = uv[[0, -1]][:, [0, -1]].reshape(-1, 2) / 2
        box = (int(c0[:, 0].min()) - 40, int(c0[:, 1].min()) - 40, int(c0[:, 0].max()) + 40, int(c0[:, 1].max()) + 40)
        rgb.crop(box).resize(((box[2] - box[0]) * 4, (box[3] - box[1]) * 4), Image.NEAREST).save(SD / f"{cand}_shade_{n}.png")
        img.crop(box).resize(((box[2] - box[0]) * 4, (box[3] - box[1]) * 4), Image.NEAREST).save(SD / f"{cand}_shade_{n}_plain.png")
    res["shade"] = sh

    # ---------------------------------------------------------------- 2. G-RING (sector split at the tangent angle)
    T = {L: RP.ring_runs("t3_b", L) for L in "LR"}
    rg = {}
    lim2 = (K.AR + 0.33 + 1.50) * K.F
    for L in "LR":
        for sec in ("quarter", "door"):
            lst = [(a, rr) for a, rr in T[L] if RP.sector_of(a) == sec]
            jl = [(a,) + RP.judge_angle(a, rr, sec) for a, rr in lst]
            bad = [x for x in jl if not x[3]]
            bw = [x[1] for x in jl if x[1] is not None]
            sec2 = []                                     # any second dark run closed within r <= AR + 0.33 + 1.50 (quarter)
            for a, rr in lst:
                r = list(rr)
                while r and r[0][0] == "D":
                    r = r[1:]
                for k in range(2, len(r) - 1):
                    if r[k][0] == "D" and r[k][1] <= lim2:
                        sec2.append((a, r[k][1], r[k][2])); break
            rg[f"{L} {sec}"] = {"n": len(jl), "good": len(jl) - len(bad), "bad": [[x[0], x[4]] for x in bad[:3]], "nbad": len(bad),
                                "bad_span": [bad[0][0], bad[-1][0]] if bad else None, "band": [min(bw), max(bw)] if bw else None,
                                "kerf": ([min(x[2] for x in jl if x[2] is not None), max(x[2] for x in jl if x[2] is not None)]
                                         if sec == "door" and any(x[2] is not None for x in jl) else None),
                                "second_trough": len(sec2) if sec == "quarter" else None, "second_first": sec2[:2]}
    res["ring"] = rg

    # ---------------------------------------------------------------- 3. kerf (design normal and finished), pitch 0.002 finished
    kf = {}
    for L in "LR":
        ea, _ = RP.kerf_out("cut_t3k", L); ec, _ = RP.kerf_in("cut_t3c", L); ev, _ = RP.kerf_in("cutv_t3", L)
        wa = (ea[:, 2] - ea[:, 1]) / K.F; wc = (ec[:, 2] - ec[:, 1]) / K.F; okv = np.isfinite(ev[:, 2]); wv = (ev[okv, 2] - ev[okv, 1]) / K.F
        f = lambda w, e: {"cov": f"{int(np.isfinite(w).sum())}/{len(w)}", "min": float(np.nanmin(w)), "max": float(np.nanmax(w)),
                          "at": float(e[np.nanargmin(w), 0]), "at_max": float(e[np.nanargmax(w), 0])}
        kf[L] = {"door": f(wa, ea), "corner": f(wc, ec), "vertical": {"n": int(len(wv)), "min": float(wv.min()), "max": float(wv.max())}}
    res["kerf"] = kf
    P7 = RP.model_cl("t3")
    res["picks34"] = {f"{k}": RP.pick_dev(P7, RP.UV[k], True)[0] for k in PICKS34}
    res["tie"] = {f"{k}": RP.pick_dev(P7, RP.UV[k], rad)[0] for k, rad in TIE}
    (SD / f"{cand}.json").write_text(json.dumps(res, indent=1, default=float))
    print("wrote", SD / f"{cand}.json")


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run()
