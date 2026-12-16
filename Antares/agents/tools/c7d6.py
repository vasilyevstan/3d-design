"""dispute6 rows (c7 T4 final): §2 RC env control, §3 G-TRANS, §4 A3 caps + certification, §5 B1/clamp/sag/polygon kerf/vertical
end/A2/A6, §7 crossings, §8 certified sweep and wheel endplay. Probes: c7d6probe.py (Blender) cached in P/work/d6_<tag>.

  C7_CAND=t4 python3 c7d6.py probes     # run the Blender jobs (4 workers)
  (rows are added by c7report.py via sec_d6* when C7_CAND != t3)
"""
import json, math, os, re, subprocess, sys
from pathlib import Path
import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import c7packet as K

F, XO, S7, W, G = K.F, K.XO, K.S7, K.W, K.G
fx = lambda x: x * F + XO
T4 = K.T3                                    # the candidate blend (c7packet's historical name)
T3B = S7 / "t3/Exterior-study.blend"
from c7geom import CTL_OF
_C10, _M01 = CTL_OF.get(K.CAND, ("ctl_cut10", "ctl_mn01"))
CTL = {"rc0": S7 / "ctl_rc0/Exterior-study.blend", "cut10": S7 / f"{_C10}/Exterior-study.blend",
       "mn01": S7 / f"{_M01}/Exterior-study.blend", "rcenv_log": S7 / "ctl_rcenv/build.log", "cut10_name": _C10, "mn01_name": _M01}
PROBE = TOOLS / "c7d6probe.py"
AXF, AZF = fx(K.AX7), K.ARC_Z * F
SEEDS = [0, 2, 5, 10, 17, 25, 34]


def run(tag, blend, job):
    d = W / f"d6_{tag}"; d.mkdir(parents=True, exist_ok=True)
    key = K.jh([str(blend), K.sha(blend, 16), job, K.sha(PROBE, 16)])
    if (d / "d6.json").exists() and (d / "key").exists() and (d / "key").read_text() == key:
        return tag, "cached"
    (d / "job.json").write_text(json.dumps(job, indent=1))
    with open(d / "blender.log", "w") as lg:
        r = subprocess.run([K.BL, "-b", "--factory-startup", str(blend), "--python-exit-code", "1", "-P", str(PROBE), "--",
                            str(d / "job.json"), str(d)], stdout=lg, stderr=subprocess.STDOUT, env=K.ENV)
    if r.returncode or not (d / "d6.json").exists():
        return tag, f"FAILED rc {r.returncode}"
    (d / "key").write_text(key)
    return tag, "ran"


def res(tag):
    return json.loads((W / f"d6_{tag}" / "d6.json").read_text())


# ------------------------------------------------------------------------------------------------ job specs
Z29 = 29.0
LIPFL = ["{L} rear rolled arch lip", "{L} rear arch flange"]
GROUP = ["{L} quarter sliver", "{L} rear quarter", "{L} rear arch flange", "{L} rear rolled arch lip"]
A2_SITE = {"x": [27.19 - 0.35, 27.19 + 0.35], "z": [14.34 - 0.35, 14.34 + 0.35], "absy": [26.8, 28.3]}
A2_JOIN = {"x": [-99, 99], "z": [-99, 99], "absy": [0, 99], "rc": [AXF, AZF, (K.AR - 0.30) * F, (K.AR + 0.40) * F, 104.0, 195.0]}
A6_BOX = {"x": [fx(35.3), fx(39.4)], "z": [20.0 * F, 24.6 * F], "absy": [25.5, 28.3]}
RPT = [38.353, 26.573, 23.500]


def geom_jobs():
    th = [{"key": "A2 fore-neck site (27.19, ±27.48, 14.34)", "names": LIPFL, "box": A2_SITE},
          {"key": "A2 leg/web joint band r AR−0.30…AR+0.40, 104–195°", "names": LIPFL, "box": A2_JOIN},
          {"key": "A6 corner group union", "names": GROUP, "box": A6_BOX}]
    th += [{"key": f"A6 own {n[4:]}", "names": [n], "box": A6_BOX} for n in GROUP]
    th += [{"key": "heel skin+card (cut start, rows 0–6)", "names": ["{L} rear door skin", "{L} rear door card"],
            "box": {"x": [fx(G["cut_start"]) - 0.05, fx(G.get("cut_end", G["cut_start"]) + 0.10)], "z": [5.0, 12.0], "absy": [20, 29]}}]
    th += [{"key": "A6 corner group union (closed section)", "names": GROUP, "box": A6_BOX, "closed": True}]
    cx = [{"key": f"{L} {o}", "obj": f"{L} rear door {o}", "zmax": Z29} for L in "LR" for o in ("skin", "card")]
    sect = {"face_box": [fx(37.0), fx(38.6), (G["zc"] - G["rc"] - 0.2) * F, (G["zc"] + 0.2) * F], "depths": [0.05, 0.15, 0.30],
            "names": ["{L} rear door skin", "{L} quarter sliver", "{L} rear quarter", "{L} rear arch flange", "{L} rear rolled arch lip"]}
    base = {"tasks": ["cross", "clamp", "sect", "thick", "point"], "cross": cx,
            "cross_pair": [{"key": f"{L} skin x card", "a": f"{L} rear door skin", "b": f"{L} rear door card", "zmax": Z29} for L in "LR"],
            "sect": sect, "thick": th,
            "point": [{"key": "R oblique exit point (38.353, 26.573, 23.500)", "p": RPT, "names": ["R quarter sliver", "R rear quarter"]}]}
    J = [("g_t4", T4, base),
         ("g_t3", T3B, {"tasks": ["thick", "sect"], "thick": th[:2], "sect": sect}),
         ("g_inj", T4, {"tasks": ["cross"], "cross": [{"key": "L skin + crossing at z 10", "obj": "L rear door skin", "zmax": Z29,
                                                        "inject_z": 10.0, "inject_x": fx(30.0)}]}),
         ("g_mn01", CTL["mn01"], {"tasks": ["clamp"]}),
         ("g_cut10", CTL["cut10"], {"tasks": ["sect"], "sect": sect}),
         ("g_rc0", CTL["rc0"], {"tasks": ["sect"], "sect": sect})]
    return J


SW_DOOR = ["{L} rear door skin", "{L} rear door card", "{L} rear door rubbing strip", "{L} rear door strip chrome"]
SW_FIX = [[n, 0.32] for n in ["{L} rear quarter", "{L} quarter sliver", "{L} rear rolled arch lip", "{L} rear arch flange",
                              "{L} rear shut flange", "{L} rear shut face", "{L} rocker", "{L} rear wheel tub"]]
SW_WHEEL = [[n, 0.40] for n in ["{L} rear tyre", "{L} rear rim lip", "{L} rear perforated wheel face", "{L} rear wheel nuts"]]
WH_PARTS = ["{L} rear tyre", "{L} rear rim lip", "{L} rear perforated wheel face", "{L} rear wheel nuts"]
ENDPLAY = 0.40   # joints.wheel_joint: race a = −3.08 + gap … 2.78 between collar −3.08 and head step 1.25 − gap; build FIT["wheel"] 0.40


def ctl_boxes():
    """17° catch (as fit_c) and a 0.20 gap at 7.5° (radially outward from the hinge at the skin's farthest vertex)."""
    D = K.dump("dump_t3"); sk = D["L rear door skin|V"]; pv = np.array([5.5874, -25.1436])
    k = np.argmax(sk[:, 0] - 0.2 * np.abs(sk[:, 2] - 16.0)); p = sk[k]
    a = math.radians(-17); d2 = p[:2] - pv
    q = pv + np.array([d2[0] * math.cos(a) - d2[1] * math.sin(a), d2[0] * math.sin(a) + d2[1] * math.cos(a)])
    c17 = {"name": "CTL catch 17", "side": "L", "c": [float(q[0]), float(q[1]) - 0.4, float(p[2])], "d": [0.4, 0.4, 0.4], "bound": 0.32}
    P0 = K.pr("t3_d")["sweep"]["L"]["pivot"]; P0 = np.array(P0)
    rr = np.linalg.norm(sk[:, :2] - P0[:2], axis=1); j = int(np.argmax(rr)); p = sk[j]
    a = math.radians(-7.5); d2 = p[:2] - P0[:2]
    q = P0[:2] + np.array([d2[0] * math.cos(a) - d2[1] * math.sin(a), d2[0] * math.sin(a) + d2[1] * math.cos(a)])
    u = (q - P0[:2]) / np.linalg.norm(q - P0[:2])
    c = q + u * (0.20 + 0.02)
    g75 = {"name": "CTL gap 0.20 at 7.5", "side": "L", "c": [float(c[0]), float(c[1]), float(p[2])], "d": [0.04, 0.04, 0.04], "bound": 0.32}
    return c17, g75, float(rr[j])


def motion_jobs():
    c17, g75, _ = ctl_boxes()
    D = K.dump("dump_t3")
    cen = {}
    for L in "LR":
        V = D[f"{L} rear tyre|V"]; cen[L] = [float((V[:, 0].min() + V[:, 0].max()) / 2), 0.0, float((V[:, 2].min() + V[:, 2].max()) / 2)]
    J = [(f"sw_{L}", T4, {"tasks": ["sweep"], "sweep": {"sides": L, "door": SW_DOOR, "fixed": SW_FIX + SW_WHEEL, "seeds": SEEDS}}) for L in "LR"]
    J += [("sw_c17", T4, {"tasks": ["sweep"], "sweep": {"sides": "L", "door": ["{L} rear door skin"], "fixed": [], "boxes": [c17], "seeds": SEEDS}}),
          ("sw_g75", T4, {"tasks": ["sweep"], "sweep": {"sides": "L", "door": ["{L} rear door skin"], "fixed": [], "boxes": [g75], "seeds": SEEDS}}),
          ("wh", T4, {"tasks": ["wheel"], "wheel": {"centre": cen, "parts": WH_PARTS, "fixed": K.WF_FIXED, "endplay": [-ENDPLAY, 0.0, ENDPLAY],
                                                     "bound": 0.40}})]
    return J


def probes():
    from concurrent.futures import ThreadPoolExecutor
    jobs = geom_jobs() + motion_jobs()
    sel = sys.argv[2:]
    if sel:
        jobs = [j for j in jobs if j[0] in sel]
    with ThreadPoolExecutor(int(os.environ.get("C7_WORKERS", "4"))) as ex:
        for r in ex.map(lambda j: run(*j), jobs):
            print(*r, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "probes":
        probes()
