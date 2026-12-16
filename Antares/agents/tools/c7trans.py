"""dispute6 §3 G-TRANS on the c6 1h.shade-line render (c7corner shade job): per angle of the transition sector, the sequence
lip band -> fixed skin strip -> one door-corner kerf -> door skin, the kerf traced against its analytic centre line (±1 px envelope),
strip shade / width / connectivity, and no other trough or ridge in 90-102° outside the kerf envelope. Synthetic controls edit the
profile only (groove, ridge, seam masked)."""
import json, math
import numpy as np
from PIL import Image
import c7packet as K
import c7corner as CO
from c7geom import GEOM, X_EDGE

LIM = 2.5


def kerf_centre_r(G, a):
    """finished radius about the arch centre of the analytic kerf centre line at arch angle a (deg): door-cut circle RC_CUT-k/2 about
    the arch (beyond the tangent angle), corner circle r_c + k/2 about (cx, zc), vertical x 38.6 + k/2 above zc."""
    k = G["kerf"]; rc = G["rc"]; cx, zc = G["cx"], G["zc"]
    pts = [(K.AX7 + (G["rc_cut"] + k / 2 - k) * 0 + 0, 0)]
    P = []
    for t in np.linspace(math.radians(G["a_cnr"]), 0.0, 400):
        P.append((cx + (rc + k / 2) * math.cos(t), zc + (rc + k / 2) * math.sin(t)))
    for z in np.linspace(zc, zc + 6, 300):
        P.append((X_EDGE + k / 2, z))
    P = np.array(P); A = np.degrees(np.arctan2(P[:, 1] - K.ARC_Z, P[:, 0] - K.AX7))
    if a >= G["a_arch"]:
        return (G["rc_cut"] - k / 2) * K.F
    o = np.argsort(A)
    return float(np.interp(a, A[o], np.hypot(P[o, 0] - K.AX7, P[o, 1] - K.ARC_Z))) * K.F


def profiles_for(wdir, stag="shade", mods=None, G=None, envpx=1):
    """per camera: list of per-angle dicts (A_SH 90-102)."""
    G = G or K.G
    cams = {"pair-side": CO.PAIR_SIDE, "photo-side": K.cam(K.CAM_AUD)}
    nm = {v: k for k, v in json.loads((wdir / stag / "probe.json").read_text())["names_idx"].items()}
    out = {}
    rband = (K.AR + 0.33 + 0.30) * K.F; rlim = (K.AR + 0.33 + 1.50) * K.F
    for n, c in cams.items():
        R, Xp, ds = CO.profiles(K, c)
        d = np.load(wdir / stag / f"shade_{n}.npz"); own = np.array([nm.get(int(i), "") for i in d["ID"]]).reshape(len(CO.A_SH), len(R))
        uv = d["uv"].reshape(len(CO.A_SH), len(R), 2)
        g = np.asarray(Image.open(wdir / stag / f"mat_{n}.png").convert("L"), float)
        rows = []
        for i, a in enumerate(CO.A_SH):
            if not 90.0 <= a <= 102.0:
                continue
            prf = CO.bilinear(g, uv[i, :, 0], uv[i, :, 1]).round()
            cat = ["S" if own[i, j][2:] in CO.SKIN else "G" if own[i, j][2:] in CO.LIP else "D" for j in range(len(R))]
            lip = [j for j in range(len(R)) if cat[j] == "G" and R[j] <= rband]
            sl = int(np.searchsorted(R, rlim, "right")) - 1
            r_an = kerf_centre_r(G, float(a))
            rec = {"a": float(a), "ds": float(ds), "r_an": r_an}
            if not lip:
                rec["why"] = "no lip band"; rows.append(rec); continue
            jb = lip[-1]
            jd = next((j for j in range(jb + 1, sl + 1) if cat[j] == "D"), None)
            je = jd
            while je is not None and je + 1 <= sl and cat[je + 1] == "D":
                je += 1
            if mods:
                prf, cat = mods(a, prf.copy(), list(cat), R, jb, jd, je, ds)
                jd = next((j for j in range(jb + 1, sl + 1) if cat[j] == "D"), None)
                je = jd
                while je is not None and je + 1 <= sl and cat[je + 1] == "D":
                    je += 1
            rec.update({"jb": jb, "jd": jd, "je": je})
            Sidx = [j for j in range(jb + 2, sl + 1) if cat[j] == "S" and (jd is None or not (jd - 1 <= j <= je + 1))]
            med = float(np.median(prf[Sidx])) if Sidx else None
            rec["skin_med"] = med
            # kerf: present, analytic centre inside the ±1 px envelope, visibly dark, door skin after it
            if jd is None:
                rec.update(kerf_ok=False, why="no dark run after the band")
            else:
                env = (R[jd] - ds, R[je] + ds)
                after = [j for j in range(je + 1, sl + 1) if cat[j] == "S"]
                dark = med is not None and float(prf[jd:je + 1].min()) <= med - LIM
                rec.update(kerf_w=float((je - jd + 1) * ds), env=[float(env[0]), float(env[1])],
                           kerf_ok=bool(env[0] <= r_an <= env[1] and after), kerf_at=bool(env[0] <= r_an <= env[1]),
                           door_after=bool(after), kerf_dark=bool(dark))
                rec["kerf_min_grey"] = float(prf[jd:je + 1].min())
            # second dark run within rlim
            rec["dark_runs"] = sum(1 for j in range(jb + 1, sl + 1) if cat[j] == "D" and cat[j - 1] != "D")
            # strip
            st = [] if jd is None else list(range(jb + 1, jd))
            rec["strip_mm"] = float(len(st) * ds)
            inner = [j for j in st if jb + 1 < j < jd - 1]
            rec["strip_shade"] = float(max(abs(prf[j] - med) for j in inner)) if inner and med is not None else 0.0
            # troughs / ridges outside the kerf envelope and the band edge
            best = (0.0, None)
            for cc in range(jb + 2, sl - 1):
                if cc - 5 < 0 or cc + 7 > len(R):
                    continue
                if jd is not None and cc + 2 >= jd - envpx and cc - 1 <= je + envpx:
                    continue
                w = prf[cc - 5:cc + 7]; core = prf[cc - 1:cc + 3]; md = np.median(w)
                dp = float(max(core.max() - md, md - core.min()))
                if dp > best[0]:
                    best = (dp, float(R[cc]))
            rec["other_depth"], rec["other_r"] = best
            rows.append(rec)
        out[n] = rows
    return out


def summary(pr, G=None):
    G = G or K.G
    s = {}
    for n, rows in pr.items():
        wedge = [r for r in rows if 92.26 <= r["a"] <= G["a_arch"] + 1e-6]
        allr = [r for r in rows if "jb" in r]
        stripped = [r["a"] for r in wedge if r.get("strip_mm", 0) > 0]
        # connected: the angles carrying a strip form one run of A_SH steps
        con = (not stripped) or all(abs(b - a - 0.25) < 1e-6 for a, b in zip(stripped, stripped[1:]))
        s[n] = {"n_wedge": len(wedge),
                "kerf_bad": [r["a"] for r in wedge if not r.get("kerf_ok")],
                "kerf_bad_why": [{k: r.get(k) for k in ("a", "kerf_at", "door_after", "kerf_dark", "why", "r_an", "env")} for r in wedge if not r.get("kerf_ok")][:3],
                "kerf_img_w": [min((r.get("kerf_w", 0) for r in wedge), default=0), max((r.get("kerf_w", 0) for r in wedge), default=0)],
                "strip_max": max((r.get("strip_mm", 0) for r in wedge), default=0.0),
                "strip_shade": max((r.get("strip_shade", 0) for r in wedge), default=0.0),
                "strip_connected": bool(con), "strip_angles": [stripped[0], stripped[-1]] if stripped else None,
                "second_runs": [r["a"] for r in allr if r.get("dark_runs", 0) > 1],
                "other_max": max((r.get("other_depth", 0) for r in allr), default=0.0),
                "other_at": max(((r.get("other_depth", 0), r["a"], r.get("other_r")) for r in allr), default=(0, None, None))[1:],
                "missing": [r["a"] for r in rows if "jb" not in r]}
    return s


def groove(w_mm, grey_from="kerf"):
    def f(a, prf, cat, R, jb, jd, je, ds):
        if jd is None:
            return prf, cat
        n = max(1, int(round(w_mm / ds))); j0 = je + 3
        prf[j0:j0 + n] = prf[jd:je + 1].min(); return prf, cat
    return f


def ridge(w_mm, dg=30.0):
    def f(a, prf, cat, R, jb, jd, je, ds):
        if jd is None:
            return prf, cat
        n = max(1, int(round(w_mm / ds))); j0 = je + 3
        prf[j0:j0 + n] = prf[j0:j0 + n] + dg; return prf, cat
    return f


def mask_seam(a, prf, cat, R, jb, jd, je, ds):
    if jd is None:
        return prf, cat
    sk = [prf[j] for j in range(je + 1, min(len(prf), je + 12))]
    prf[jd:je + 1] = np.median(sk)
    for j in range(jd, je + 1):
        cat[j] = "S"                      # the seam masked in ownership as well as in grey
    return prf, cat
