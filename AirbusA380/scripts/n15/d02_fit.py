"""N15 A19.5 D02: airframe-only owner-camera refit (declaration d02/DECLARATION.txt, written before the first fit).
usage: $VP d02_fit.py fit  OUTDIR START_CAMJ           -> OUTDIR/owner_cam_d02.json, OUTDIR/d02-fit.log
       $VP d02_fit.py prov CAMJ [--control NAME]       -> G-FIT-PROV (provenance) on a camera json
Each round: Blender renders the airframe-only and full (gear+stand) views at the current camera (d02_render.py), the
landmarks are picked in the owner image by NCC against the airframe render, gear/stand windows are rejected, then pose +
focal length are fitted on the FIT set only (principal point fixed). Held-out residuals are read at the final camera."""
import sys, os, json, math, subprocess, hashlib
import numpy as np
from PIL import Image
from scipy.optimize import least_squares
from scipy.ndimage import binary_dilation
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__))
BL = "/Applications/Blender.app/Contents/MacOS/Blender"
BLEND = "/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.blend"
V = os.environ.get("D02_PROTO", "v2")
if V == "v1":
    FIT = ["nose_tip", "apu_tip", "fin_top_le", "fence_top", "fence_bot", "outL_lip_top", "outL_lip_bot", "inL_lip_top"]
    HELD = ["fin_top_te", "fence_le", "inL_lip_bot"]
    SIL, RAD = (), {}
else:   # DECLARATION-v2.txt
    FIT = ["nose_tip", "apu_tip", "fin_top_le", "stabL_tip_le", "fence_top", "fence_te_top", "fence_bot", "fence_bot_te"]
    HELD = ["fin_top_te", "fence_le"]
    SIL = ("nose_tip", "apu_tip", "fin_top_le", "fin_top_te", "stabL_tip_le", "fence_top", "fence_le")
    RAD = {n: 20 for n in FIT + HELD}; RAD["stabL_tip_le"] = 8
AIRFRAME_CLASSES = ("nose_tip", "apu_tip", "fin_top", "fence_", "stabL_tip", "lip_", "wingtip", "fairing")
GEAR_WORDS = ("hub", "nlg", "gear", "bogie", "wheel", "tyre", "leg")
R, S, BG = 16, 25, 63.0
LOGF = None


def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True)
    if LOGF: LOGF.write(s + "\n"); LOGF.flush()


def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


def grey(p):
    a = np.asarray(Image.open(p).convert("RGBA")).astype(float)
    al = a[..., 3:4] / 255.0
    return (a[..., :3] * al + BG * (1 - al)).mean(2)


def silhouette(p, owner):
    from scipy.ndimage import gaussian_filter
    a = np.asarray(Image.open(p).convert("RGBA")).astype(float)
    m = (np.abs(a[..., :3] - BG).max(2) > 6) if owner else (a[..., 3] > 127)
    return gaussian_filter(m.astype(float), 1.0) * 255.0


def gradmag(g):
    from scipy.ndimage import sobel
    return np.hypot(sobel(g, 0), sobel(g, 1))


def render(out, camj, tag):
    for full in ("0", "1"):
        env = dict(os.environ, D02_FULL=full)
        r = subprocess.run([BL, "-b", BLEND, "--factory-startup", "--python-exit-code", "1", "-P",
                            os.path.join(HERE, "d02_render.py"), "--", out, camj, tag], env=env, capture_output=True, text=True)
        if r.returncode != 0:
            raise SystemExit("render failed: " + r.stdout[-2000:] + r.stderr[-2000:])
    return json.load(open(os.path.join(out, "lm_%s.json" % tag)))


def project(J, Pw, f=None, Cw=None, Rw=None):
    M = np.array(J["cam_world_matrix"]); Rm = M[:3, :3] if Rw is None else Rw; C = M[:3, 3] if Cw is None else Cw
    f = J["lens_mm"] / J["sensor_width"] * J["W"] if f is None else f
    cx = J["W"] / 2 - J["shift_x"] * J["W"]; cy = J["H"] / 2 + J["shift_y"] * J["W"]
    pc = (np.asarray(Pw) - C) @ Rm
    return np.stack([cx + f * pc[:, 0] / -pc[:, 2], cy - f * pc[:, 1] / -pc[:, 2]], 1)


def pick(O, Rr, G, p, R=R):
    x0, y0 = int(round(p[0] - 0.5)), int(round(p[1] - 0.5))   # pixel index containing the landmark
    H, W = O.shape
    if not (R <= x0 < W - R and R <= y0 < H - R):   # (S is module-level; R may be per landmark)
        return None, "template window crosses the image edge"
    PAD = R + S   # the search may look past the image edge: both images are padded with the flat background
    O = np.pad(O, PAD, constant_values=float(np.median(O[:5, :5]))); Rr = np.pad(Rr, PAD, constant_values=float(np.median(Rr[:5, :5]))); G = np.pad(G, PAD, constant_values=False)
    x0 += PAD; y0 += PAD
    if G[y0 - R - S:y0 + R + S + 1, x0 - R - S:x0 + R + S + 1].any():
        return None, "gear/stand pixels in window (%d)" % int(G[y0 - R - S:y0 + R + S + 1, x0 - R - S:x0 + R + S + 1].sum())
    T = Rr[y0 - R:y0 + R + 1, x0 - R:x0 + R + 1]; T = T - T.mean(); tn = np.sqrt((T * T).sum())
    if tn < 1e-6:
        return None, "flat template"
    C = np.full((2 * S + 1, 2 * S + 1), -1.0)
    for dy in range(-S, S + 1):
        for dx in range(-S, S + 1):
            P = O[y0 + dy - R:y0 + dy + R + 1, x0 + dx - R:x0 + dx + R + 1]; P = P - P.mean(); pn = np.sqrt((P * P).sum())
            if pn > 1e-6:
                C[dy + S, dx + S] = (T * P).sum() / (tn * pn)
    iy, ix = np.unravel_index(np.argmax(C), C.shape)
    if iy in (0, 2 * S) or ix in (0, 2 * S):
        return None, "peak on search border"

    def par(a, b, c):
        d = a - 2 * b + c
        return 0.0 if abs(d) < 1e-12 else 0.5 * (a - c) / d
    sx = ix - S + par(C[iy, ix - 1], C[iy, ix], C[iy, ix + 1]); sy = iy - S + par(C[iy - 1, ix], C[iy, ix], C[iy + 1, ix])
    c2 = C.copy(); c2[max(0, iy - 3):iy + 4, max(0, ix - 3):ix + 4] = -1
    return dict(shift=[float(sx), float(sy)], pick=[float(p[0] + sx), float(p[1] + sy)], ncc=float(C[iy, ix]),
                second=float(c2.max())), "ok"


def fit(J, L, picks, names):
    M = np.array(J["cam_world_matrix"]); R0 = M[:3, :3]; C0 = M[:3, 3]; f0 = J["lens_mm"] / J["sensor_width"] * J["W"]
    Pw = np.array([L[n] for n in names]); uv = np.array([picks[n] for n in names])

    def unpack(x):
        return R0 @ Rotation.from_rotvec(x[:3]).as_matrix(), C0 + x[3:6], f0 * math.exp(x[6])

    def res(x):
        Rm, C, f = unpack(x)
        return (project(J, Pw, f, C, Rm) - uv).ravel()
    s = least_squares(res, np.zeros(7), x_scale=[1e-3, 1e-3, 1e-3, 5, 5, 5, 0.05], method="lm")
    Rm, C, f = unpack(s.x)
    K = dict(J); Mn = np.eye(4); Mn[:3, :3] = Rm; Mn[:3, 3] = C
    K["cam_world_matrix"] = Mn.tolist(); K["f_px"] = f; K["lens_mm"] = f * J["sensor_width"] / J["W"]; K["C"] = C.tolist()
    K["cx"] = J["W"] / 2 - J["shift_x"] * J["W"]; K["cy"] = J["H"] / 2 + J["shift_y"] * J["W"]
    return K


def cmd_fit(out, start):
    global LOGF
    os.makedirs(out, exist_ok=True); LOGF = open(os.path.join(out, "d02-fit.log"), "w")
    dec = os.path.join(os.path.dirname(os.path.abspath(out)), "DECLARATION.txt" if V == "v1" else "DECLARATION-v2.txt")
    owner = os.path.join(os.path.dirname(os.path.abspath(dec)), "owner-N14.png")
    log("INFO D02 declaration", os.path.abspath(dec), "sha", sha(dec)[:16], "owner", owner, "sha", sha(owner)[:16])
    log("INFO blend", BLEND, "sha", sha(BLEND)[:16], "start camera", start, "sha", sha(start)[:16])
    log("INFO FIT", FIT, "HELD", HELD)
    O = grey(owner); J = json.load(open(start)); camj = start
    OS = silhouette(owner, True); OG = gradmag(O)
    log("INFO protocol", V, "silhouette picks", SIL, "radii", RAD)
    for rnd in range(7):
        tag = "r%d" % rnd; lm = render(out, camj, tag)
        L = lm["landmarks_world"]
        Pp = project(J, np.array([L[n] for n in FIT + HELD]))
        chk = max(np.hypot(*(Pp[i] - np.array(lm["proj_px"][n]))) for i, n in enumerate(FIT + HELD))
        Rr = grey(os.path.join(out, "render_%s_airframe.png" % tag)); Fu = grey(os.path.join(out, "render_%s_full.png" % tag))
        G = binary_dilation(np.abs(Fu - Rr) > 4.0, iterations=6)
        picks, info, bad = {}, {}, []
        RS = silhouette(os.path.join(out, "render_%s_airframe.png" % tag), False); RG = gradmag(Rr)
        for n in FIT + HELD:
            if V == "v1":
                r, why = pick(O, Rr, G, lm["proj_px"][n])
            elif n in SIL:
                r, why = pick(OS, RS, G, lm["proj_px"][n], RAD[n])
            else:
                r, why = pick(OG, RG, G, lm["proj_px"][n], RAD[n])
            if r is None:
                bad.append((n, why)); continue
            picks[n] = r["pick"]; info[n] = r
        log("ROUND %d camera %s proj-check %.4f px (numpy vs Blender) rejected %s" % (rnd, os.path.basename(camj), chk, bad))
        for n in FIT + HELD:
            if n in info:
                i = info[n]; log("  %-13s %-4s pick (%.2f, %.2f) shift (%+.2f, %+.2f) ncc %.4f second %.4f" % (
                    n, "FIT" if n in FIT else "HELD", i["pick"][0], i["pick"][1], i["shift"][0], i["shift"][1], i["ncc"], i["second"]))
        fitn = [n for n in FIT if n in picks]; held = [n for n in HELD if n in picks]
        heldres = {n: float(np.hypot(*(np.array(info[n]["shift"])))) for n in held}
        fitres = {n: float(np.hypot(*(np.array(info[n]["shift"])))) for n in fitn}
        log("  at this round's camera: fit rms %.3f, held-out %s" % (math.sqrt(np.mean([v * v for v in fitres.values()])),
            {k: round(v, 3) for k, v in heldres.items()}))
        K = fit(J, L, picks, fitn)
        Pn = project(K, np.array([L[n] for n in FIT + HELD])); Po = project(J, np.array([L[n] for n in FIT + HELD]))
        move = float(np.hypot(*(Pn - Po).T).max())
        log("  fitted on %d points: f %.2f lens %.3f C %s ; camera move %.3f px (max over landmarks)" % (
            len(fitn), K["f_px"], K["lens_mm"], [round(c, 3) for c in K["C"]], move))
        if move < 0.05 or rnd == 6:
            break
        camj = os.path.join(out, "cam_r%d.json" % (rnd + 1)); json.dump(K, open(camj, "w"), indent=1); J = K
    # final: picks read at the final camera J (round rnd), residual = |pick - projection at J|
    K = J
    K.update(points=fitn, n_pts=len(fitn), held_out=held, picks=picks, residuals_px=fitres, heldout_residuals_px=heldres,
             rms_px=math.sqrt(np.mean([v * v for v in fitres.values()])), heldout_rms_px=math.sqrt(np.mean([v * v for v in heldres.values()])),
             max_px=max(fitres.values()), ncc={n: info[n]["ncc"] for n in info}, rejected=bad, rounds=rnd,
             label="owner_cam_d02: N15 A19.5 D02 airframe-only refit, %d fit / %d held-out, NCC picks" % (len(fitn), len(held)),
             declaration_sha=sha(dec), owner_sha=sha(owner), source_camera=start, gear_points=0)
    dst = os.path.join(out, "owner_cam_d02.json"); json.dump(K, open(dst, "w"), indent=1)
    log("RESULT camera", dst, "sha", sha(dst)[:16], "rounds", rnd, "fit rms %.3f max %.3f" % (K["rms_px"], K["max_px"]),
        "held-out", {k: round(v, 3) for k, v in heldres.items()}, "held-out rms %.3f" % K["heldout_rms_px"])
    prov(dst, None)


def prov(camj, control):
    J = json.load(open(camj)); pts = list(J.get("points", [])); held = list(J.get("held_out", []) or [])
    hr = J.get("heldout_residuals_px") or {}
    gear = [p for p in pts + held if any(w in p.lower() for w in GEAR_WORDS)]
    nonair = [p for p in pts + held if not any(c in p for c in AIRFRAME_CLASSES)]
    overlap = sorted(set(pts) & set(held))
    worst = max(hr.values()) if hr else float("inf")
    fails = []
    if gear: fails.append("gear points %s" % gear)
    if nonair: fails.append("non-airframe points %s" % nonair)
    if len(pts) < 8: fails.append("fit points %d < 8" % len(pts))
    if len(held) < 2: fails.append("held-out %d < 2" % len(held))
    if overlap: fails.append("held-out used in fit %s" % overlap)
    if not (worst <= 3.0): fails.append("held-out residual max %.3f > 3.0 px" % worst)
    line = "G-FIT-PROV %s: fit %d, held-out %d, gear %d, max held-out %s px -> %s" % (
        os.path.basename(camj), len(pts), len(held), len(gear), ("%.3f" % worst) if hr else "none", "; ".join(fails) or "ok")
    if control:
        log("CONTROL %s %s %s" % (control, line, "NEGATIVE CONTROL OK" if fails else "NEGATIVE CONTROL BROKEN (passed)"))
    else:
        log("GATE %s %s" % ("PASS" if not fails else "FAIL", line))
    return not fails


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "fit":
        cmd_fit(a[1], a[2])
    elif a[0] == "prov":
        LOGF = open(a[a.index("--log") + 1], "a") if "--log" in a else None
        ok = prov(a[1], a[a.index("--control") + 1] if "--control" in a else None)
