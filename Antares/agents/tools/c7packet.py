"""c7 C1 gate packet driver (ruling-c7-final §2-§4, §6; dispute1-3 rulings): runs c7probe.py jobs (cached) and writes
the row / control report.

  python3 c7packet.py probes      # run every Blender probe job (cached by job hash) into $P/work/<tag>
  python3 c7report.py             # compute rows and controls, write $P/report.md / report.json
"""
import json, sys, os, subprocess, hashlib, math, re
import concurrent.futures as cf
from pathlib import Path
import numpy as np

S = Path("/Users/stanvasilyev/.copilot/session-state/dcc2c95a-a557-40b3-8022-165f550d2081/files")
S6, S7 = S / "r18/c6", S / "r18/c7"
TOOLS = Path(__file__).resolve().parent; REF = TOOLS.parent / "ref"
sys.path.insert(0, str(TOOLS))
from c7geom import GEOM
CAND = os.environ.get("C7_CAND", "t3")          # candidate folder under S7 (t3, t4r1.5, ...): blend, corner geometry, packet dir
G = GEOM[CAND]
P = S7 / ("packet" if CAND == "t3" else f"packet_{CAND}"); W = P / "work"
BL = "/Applications/Blender.app/Contents/MacOS/Blender"
ENV = dict(os.environ, TMPDIR=str(S / "tmp_int"))
T3 = S7 / CAND / "Exterior-study.blend"; C6 = S6 / "t10e/Exterior-study.blend"
CARD16 = S7 / "packet/ctl/card16/Exterior-study.blend"
EV = {k: S7 / k / "Exterior-study.blend" for k in ("t1", "t1x", "t1q", "t1z", "t2", "t2a")}
O7, O6 = P / "ctl/open_c7/Antares.blend", P / "ctl/open_c6/Antares.blend"
F = 1.0200238725679893; XO = -1.5017904043197632
fx = lambda x: x * F + XO
ux = lambda x: (x - XO) / F
AX7, AX6 = 39.08623266232655, 40.8
ARC_Z, AR = 9.35, 11.6
DX = (AX7 - AX6) * F   # -1.748084 finished
WHEEL = r"[LR] rear (tyre|rim lip|perforated wheel face|wheel nuts|brake disc|disc hat)"


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def jh(o):
    return hashlib.sha256(json.dumps(o, sort_keys=True, default=str).encode()).hexdigest()[:16]


# ------------------------------------------------------------------------------------------------- probe runner
def run_probe(tag, blend, tasks, muts=(), axle=AX7, **kw):
    d = W / tag; d.mkdir(parents=True, exist_ok=True)
    job = {"out": str(d), "muts": list(muts), "axle": axle, "tasks": list(tasks), **kw}
    key = jh([str(blend), sha(blend, 16), job, sha(TOOLS / "c7probe.py", 16)])
    jf = d / "job.json"
    if (d / "probe.json").exists() and (d / "key").exists() and (d / "key").read_text() == key:
        return tag, "cached"
    jf.write_text(json.dumps(job, indent=1))
    with open(d / "blender.log", "w") as lg:
        r = subprocess.run([BL, "-b", "--factory-startup", str(blend), "--python-exit-code", "1", "-P", str(TOOLS / "c7probe.py"),
                            "--", str(jf)], stdout=lg, stderr=subprocess.STDOUT, env=ENV)
    if r.returncode or not (d / "probe.json").exists():
        return tag, f"FAILED rc {r.returncode}"
    (d / "key").write_text(key)
    return tag, "ran"


def pr(tag):
    return json.loads((W / tag / "probe.json").read_text())


def dump(tag):
    return np.load(W / tag / "dump.npz", allow_pickle=False)


# ------------------------------------------------------------------------------------------------- cameras
def cam(path):
    return json.loads(Path(path).read_text())


CAM_AUD, CAM_LEG = REF / "cameras/photo-side.json", REF / "legacy-c6/cameras/photo-side.json"


def project(c, X):
    q = np.asarray(c["rotation_quat_wxyz"], float); w, x, y, z = q / np.linalg.norm(q)
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                  [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                  [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
    Wd, H = c["width"], c["height"]
    vf = Wd if (c.get("sensor_fit") or "AUTO").upper() != "VERTICAL" else H
    k = float(c["lens_mm"]) / float(c.get("sensor_width_mm", 36.0)) * vf
    Pc = (np.atleast_2d(X) - np.asarray(c["location"], float)) @ R
    u = k * Pc[:, 0] / -Pc[:, 2] + Wd / 2 - c.get("shift_x", 0.0) * vf
    v = H / 2 + c.get("shift_y", 0.0) * vf - k * Pc[:, 1] / -Pc[:, 2]
    return np.column_stack([u, v])


def backproject(c, uv, yplane):
    """pixel -> point on the plane y = yplane (finished)"""
    q = np.asarray(c["rotation_quat_wxyz"], float); w, x, y, z = q / np.linalg.norm(q)
    R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
                  [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)],
                  [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])
    Wd, H = c["width"], c["height"]
    vf = Wd if (c.get("sensor_fit") or "AUTO").upper() != "VERTICAL" else H
    k = float(c["lens_mm"]) / float(c.get("sensor_width_mm", 36.0)) * vf
    uv = np.atleast_2d(uv)
    xs = (uv[:, 0] - Wd / 2 + c.get("shift_x", 0.0) * vf) / k
    ys = (H / 2 - uv[:, 1] + c.get("shift_y", 0.0) * vf) / k
    D = np.stack([xs, ys, -np.ones_like(xs)], -1) @ R.T
    O = np.asarray(c["location"], float)
    t = (yplane - O[1]) / D[:, 1]
    return O + D * t[:, None]


def camid_box(c):
    X = np.array([[x, -27.5, z] for x in (20.0, 58.0) for z in (-1.0, 26.0)])
    uv = project(c, X)
    return [int(uv[:, 0].min()) - 20, int(uv[:, 0].max()) + 20, int(uv[:, 1].min()) - 20, int(uv[:, 1].max()) + 20, 1]


# ------------------------------------------------------------------------------------------------- probe jobs
def ring_spec(ax):
    A = sorted(set(np.round(np.r_[np.arange(41.25, 178.0, 0.5), [41.25, 50.42, round(G["a_arch"], 3), 168.83, 177.995]], 4).tolist()))
    return {"c": [fx(ax), ARC_Z * F], "angles": A, "r": [10.0, 15.0, 0.02]}


TRIM_FIXED = ["{L} rear rolled arch lip", "{L} rear arch flange", "{L} rear quarter", "{L} quarter sliver"]


def trim_pairs():
    return [[f"{L} rear door {t}", f.replace("{L}", L)] for L in "LR" for t in ("rubbing strip", "strip chrome") for f in TRIM_FIXED]


WF_FIXED = ["{L} rear rolled arch lip", "{L} rear arch flange", "{L} quarter sliver", "{L} rear quarter", "{L} rear wheel tub",
            "{L} rear inner arch liner", "{L} rocker", "{L} rear door skin", "{L} rear door card", "Rear bumper cover",
            "Rear floor pan", "Cabin floor", "{L} rear wheel well", "{L} rear wheelhouse web", "{L} rear shut flange"]
SW = {"door": ["{L} rear door skin", "{L} rear door card", "{L} rear door rubbing strip", "{L} rear door strip chrome"],
      "fixed": ["{L} rear quarter", "{L} quarter sliver", "{L} rear rolled arch lip", "{L} rear arch flange", "{L} rear shut flange",
                "{L} rear shut face", "{L} rocker", "{L} rear wheel tub", "{L} rear tyre"],
      "angles": list(range(0, 35))}
THICK = [{"key": "{L} card bottom wall (free 0.60)", "names": ["{L} rear door card"], "box": {"x": [fx(26.0), fx(38.6)], "z": [7.0, 16.5]}},
         {"key": "{L} door skin heel (free 0.60)", "names": ["{L} rear door skin"], "box": {"x": [fx(30.0), fx(38.6)], "z": [7.0, 24.4]}},
         {"key": "{L} strip end (integral 0.45)", "names": ["{L} rear door rubbing strip"], "box": {"x": [fx(26.0), fx(28.0)]}},
         {"key": "{L} chrome end (integral 0.45)", "names": ["{L} rear door strip chrome"], "box": {"x": [fx(26.0), fx(28.0)]}},
         {"key": "{L} door skin+card heel (free 0.60)", "names": ["{L} rear door skin", "{L} rear door card"],
          "box": {"x": [fx(30.0), fx(38.6)], "z": [7.0, 24.4]}},
         {"key": "{L} corner fixed green group (free 0.60)", "names": ["{L} quarter sliver", "{L} rear quarter", "{L} rear arch flange",
          "{L} rear rolled arch lip", "{L} rear shut face", "{L} rear shut flange"], "box": {"x": [fx(35.5), fx(39.5)], "z": [19.5, 26.0]}},
         {"key": "{L} tub roof (free 0.60)", "names": ["{L} rear wheel tub", "{L} rear inner arch liner"], "box": {"z": [13.5, 22.5]}}]
LAYER_NAMES = ["{L} rear door card", "{L} rear door skin", "{L} rear door rubbing strip", "{L} rear door strip chrome",
               "{L} quarter sliver", "{L} rear quarter", "{L} rear arch flange", "{L} rear rolled arch lip", "{L} rear wheel tub",
               "{L} rear inner arch liner", "{L} rear shut flange", "{L} rear wheel well"]
LZ = sorted(set(np.round(np.r_[np.arange(13.50 - 0.12, 16.50 + 1e-9, 0.12), np.arange(13.50 - 0.08, 16.50 + 1e-9, 0.08)], 4).tolist()))


def both(lst):
    return [n.replace("{L}", L) for L in "LR" for n in lst]


def thick_both():
    return [{**t, "key": t["key"].replace("{L}", L), "names": [n.replace("{L}", L) for n in t["names"]],
             "box": {**t["box"], "absy": [0, 99]}} for L in "LR" for t in THICK]


def main_jobs(tag, blend, ax):
    ca, cl = cam(CAM_AUD), cam(CAM_LEG)
    J = [(f"{tag}_a", blend, ["ax", "fit", "seat", "stock", "ext", "shut", "follow", "rockwheel", "pairs"], (), ax,
          {"pairs": trim_pairs() + [["L rear door card", "L rear wheel tub"], ["R rear door card", "R rear wheel tub"]]}),
         (f"{tag}_b", blend, ["vis", "nog", "ring"], (), ax, {"ring": ring_spec(ax)}),
         (f"{tag}_c", blend, ["camid"], (), ax, {"camid": {"aud": {"cam": ca, "box": camid_box(ca)}, "leg": {"cam": cl, "box": camid_box(cl)}}}),
         (f"{tag}_d", blend, ["ax", "wheelfit", "sweep"], (), ax, {"wheelfit": WF_FIXED, "sweep": SW}),
         (f"dump_{tag}", blend, ["ax"], (), ax, {"dump": str(W / f"dump_{tag}/dump.npz")})]
    return J


def ctl_jobs():
    D = dump("dump_t3")
    J = []
    A = lambda tag, blend, tasks, muts=(), ax=AX7, **kw: J.append((tag, blend, tasks, list(muts), ax, kw))
    # G-AX
    A("ax_b", T3, ["ax"], [{"op": "move", "obj": WHEEL, "d": [-0.045, 0, 0]}])
    A("ax_c", T3, ["ax"], [{"op": "empty_x", "obj": r"[LR] rear wheel • pivot", "x": fx(AX6)}])
    A("ax_e", C6, ["ax"], [{"op": "move", "obj": WHEEL.replace("[LR]", "L"), "d": [DX, 0, 0]}], AX6)
    tc = [38.367099, 9.450035]
    A("ax_f", T3, ["ax"], [{"op": "radial", "obj": r"[LR] rear tyre", "c": tc, "s": (9.666 + 0.05) / 9.666}], dump=str(W / "ax_f/dump.npz"),
      dump_names=r"[LR] rear tyre")
    A("ax_g", T3, [], [{"op": "move", "obj": r"[LR] rear inner arch liner", "d": [3e-4, 0, 0]}], dump=str(W / "ax_g/dump.npz"),
      dump_names=r"[LR] rear inner arch liner")
    A("o_c7", O7, ["open"]); A("o_c6", O6, ["open"], ax=AX6)
    A("ax_d", O7, ["open"], [{"op": "move", "obj": r"[LR]_rear_wheel wheel spindle", "d": [-DX, 0, 0]}])
    A("seat_d", O7, ["open"], [{"op": "delete_obj", "obj": r"[LR]_rear_wheel wheel race"}])
    # G-BUMPEND (the cover has no base vertex at design 58.5 or 60: stations at finished 57.66, 58.93, 60.36, so the
    # controls take the first protected station aft of 58.5 (design 59.25) and one vertex of the station nearest x 60 (60.65))
    A("be_a", T3, [], [{"op": "move", "obj": r"Rear bumper cover", "d": [0, 0, 0.10], "where": {"x": [fx(58.5), fx(59.5)]}}],
      dump=str(W / "be_a/dump.npz"), dump_names=r"Rear bumper cover")
    A("be_b", T3, [], [{"op": "move", "obj": r"Rear bumper cover", "d": [0, 0, 1e-3], "where": {"x": [fx(60) - 0.7, fx(60) + 0.7]}, "limit": 1}],
      dump=str(W / "be_b/dump.npz"), dump_names=r"Rear bumper cover")
    # G-TRIM
    sx = max(D[f"{L} rear door rubbing strip|BV"][:, 0].max() for L in "LR"); cxm = max(D[f"{L} rear door strip chrome|BV"][:, 0].max() for L in "LR")
    A("trim_a", T3, ["ext", "pairs"], [{"op": "move", "obj": r"[LR] rear door strip chrome", "d": [(27.7 - 27.198824) * F, 0, 0], "where": {"x": [cxm - 0.02, 99]}}],
      pairs=trim_pairs())
    A("trim_b", T3, ["ext", "pairs"], [{"op": "move", "obj": r"[LR] rear door rubbing strip", "d": [(28.050 - 27.549058) * F, 0, 0], "where": {"x": [sx - 0.02, 99]}},
                                        {"op": "move", "obj": r"[LR] rear door strip chrome", "d": [(28.050 - 27.549058) * F, 0, 0], "where": {"x": [cxm - 0.02, 99]}}],
      pairs=trim_pairs())
    A("trim_c", T3, ["ext", "pairs"], [{"op": "move", "obj": r"[LR] rear door rubbing strip", "d": [0.30, 0, 0], "where": {"x": [sx - 0.02, 99]}}],
      pairs=trim_pairs())
    # G-RING
    A("ring_c", T3, ["ring"], [{"op": "delete_obj", "obj": r"[LR] rear rolled arch lip"}], ring=ring_spec(AX7))
    A("ring_e", T3, ["ring"], [{"op": "absy_to_idx", "obj": r"[LR] rear arch flange", "n": 7, "k": [2, 3, 4], "j": 5, "d": 0.0}], ring=ring_spec(AX7))  # profile idx 5 = outer face (|y| 28.02)
    # G-CUT / kerf / ledge: fine section rays (radial pitch 0.002 finished)
    zc7, cx, rc, aa = G["zc"], G["cx"], G["rc"], round(G["a_arch"], 3)
    dang = sorted(set(np.round(np.r_[np.arange(aa, 168.83, 0.5), [aa, 168.83]], 4).tolist()))
    A("cut_t3k", T3, ["ring"], ring={"c": [fx(AX7), ARC_Z * F], "angles": dang, "r": [11.6, 13.2, 0.002]})
    A("cut_c6k", C6, ["ring"], ax=AX6, ring={"c": [fx(AX7), ARC_Z * F], "angles": dang, "r": [11.6, 14.8, 0.002]})
    A("cut_t3c", T3, ["ring"], ring={"c": [fx(cx), zc7 * F], "angles": list(np.round(np.arange(math.ceil(G["a_cnr"]), 0.01, 1.0), 3))
                                     + [round(G["a_cnr"], 1)], "r": [round(rc - 0.3, 6) * F, round(rc + 0.8, 6) * F, 0.002]})
    A("cut_t3v", T3, ["ring"], ring={"c": [fx(cx), (zc7 + 0.3) * F], "angles": [0.0], "r": [round(rc - 0.5, 6) * F, round(rc + 1.1, 6) * F, 0.002]})
    # vertical shut sampled at many heights: a far centre 100 finished forward, so each "angle" is a near-horizontal x scan at one z
    far = lambda zc, cx=36.1, rc=2.5: {"c": [fx(cx) - 100.0, zc * F], "angles": [round(math.degrees(math.atan2(dz, 100.0 + rc)), 6)
                                                                              for dz in np.arange(0.0, 6.01, 0.25)],
                                       "r": [100.0 + round(rc - 0.5, 6) * F, 100.0 + round(rc + 1.1, 6) * F, 0.002]}
    A("cutv_t3", T3, ["ring"], ring=far(zc7, cx, rc))
    A("cutc_c6", C6, ["ring"], ax=AX6, ring={"c": [fx(36.1), 24.99 * F], "angles": list(np.round(np.arange(-90.0, 0.01, 1.0), 3)),
                                             "r": [2.2 * F, 3.3 * F, 0.002]})
    A("cutv_c6", C6, ["ring"], ax=AX6, ring=far(24.99))
    # G-STOCK
    cz = [fx(AX7), ARC_Z * F]
    A("st_a", T3, ["stock"], [{"op": "radial_idx", "obj": r"[LR] rear arch flange", "n": 7, "k": [4, 5], "c": cz, "r": (AR + 0.30) * F}])
    A("st_b", T3, ["stock"], [{"op": "move", "obj": r"L rear rolled arch lip", "d": [0, -5.0, 0]},
                               {"op": "move", "obj": r"R rear rolled arch lip", "d": [0, 5.0, 0]}])
    # G-SIDE
    ca, cl = cam(CAM_AUD), cam(CAM_LEG)
    cid = {"aud": {"cam": ca, "box": camid_box(ca)}, "leg": {"cam": cl, "box": camid_box(cl)}}
    A("side_a", C6, ["camid", "fit"], [{"op": "move", "obj": WHEEL, "d": [DX, 0, 0]}], AX6, camid=cid)
    A("side_b", T3, ["camid"], [{"op": "radial_add", "obj": r"L rear (rolled arch lip|arch flange|quarter|door skin|door card)|L quarter sliver",
                                 "c": cz, "a": [140, 160], "d": 0.60, "where": {"r": [cz[0], cz[1], 10.5, 14.0]}}], camid=cid)
    # G-REGRESS
    A("reg_a", T3, [], [{"op": "move", "obj": "Rear floor pan", "d": [0, 0, 0.10], "where": {"x": [fx(30), 99]}}],
      dump=str(W / "reg_a/dump.npz"), dump_names="Rear floor pan")
    A("reg_b", T3, [], [{"op": "out", "obj": "R rear quarter", "d": 0.10, "where": {"x": [44.0, 46.0], "z": [24.0, 27.0]}}],
      dump=str(W / "reg_b/dump.npz"), dump_names="R rear quarter")
    A("reg_c", T3, [], [{"op": "retri", "obj": "Rear bumper cover", "at": [fx(66.0), 0.0, 14.0]}],
      dump=str(W / "reg_c/dump.npz"), dump_names="Rear bumper cover")
    bake = 150.0 / 150.5
    A("reg_d", T3, [], [{"op": "move", "obj": r"Rear bumper cover", "d": [0.5, 0, 0], "where": {"x": [74.0, 99]}},
                        {"op": "affine", "obj": ".*", "A": [[bake, 0, 0], [0, 1, 0], [0, 0, 1]], "b": [-0.25 * bake, 0, 0]}],
      dump=str(W / "reg_d/dump.npz"), dump_names=r"Rear bumper cover|Boot floor|R rear quarter")
    A("reg_e", T3, [], [{"op": "out", "obj": "R rear quarter", "d": 0.10, "where": {"x": [52.865 - 1.2, 52.865 + 1.2], "z": [21.675 - 1.2, 21.675 + 1.2]}}],
      dump=str(W / "reg_e/dump.npz"), dump_names="R rear quarter")
    A("reg_skin", T3, [], [{"op": "out", "obj": "R rear door skin", "d": 0.10, "where": {"x": [fx(33) - 0.4, fx(33) + 0.4], "z": [27 * F - 0.4, 27 * F + 0.4]}}],
      dump=str(W / "reg_skin/dump.npz"), dump_names="R rear door skin")
    # print screen fixtures
    A("prn", T3, ["thick", "layers"], [{"op": "add_box", "name": "CTL island 0.45", "c": [fx(31.0), -30.5, 15.2], "d": [0.45, 0.45, 0.45]},
                                        {"op": "add_box", "name": "CTL free wall 0.50", "c": [fx(31.0), -40.0, 15.0], "d": [3.0, 0.50, 3.0]},
                                        {"op": "add_box", "name": "CTL integral 0.50", "c": [fx(31.0), -45.0, 15.0], "d": [3.0, 0.50, 3.0]},
                                        {"op": "add_box", "name": "CTL heel 0.30", "c": [fx(31.0), -50.0, 15.0], "d": [3.0, 0.30, 3.0]}],
      thick=thick_both() + [{"key": k, "names": [k]} for k in ("CTL free wall 0.50", "CTL integral 0.50", "CTL heel 0.30")],
      layers={"names": both(LAYER_NAMES) + ["CTL island 0.45"], "z": LZ})
    A("prn_c6", C6, ["thick"], ax=AX6, thick=thick_both())
    # G-SEAT
    A("seat_a", T3, ["seat"], [{"op": "delete_obj", "obj": r"[LR] rear inner arch liner"}])
    A("seat_c", T3, ["seat"], [{"op": "subdivide", "obj": r"[LR] rear inner arch liner", "cuts": 2},
                               {"op": "move", "obj": r"L rear inner arch liner", "d": [0, -0.5, 0]},
                               {"op": "move", "obj": r"R rear inner arch liner", "d": [0, 0.5, 0]}])
    # G-FIT
    A("fit_a", C6, ["ax", "wheelfit"], [{"op": "move", "obj": WHEEL, "d": [DX, 0, 0]}], AX6, wheelfit=["{L} rear wheel tub", "{L} rear inner arch liner"])
    A("fit_b", T3, ["fit"], [{"op": "out", "obj": r"[LR] rear arch flange", "d": 0.12}])
    A("fit_e", T3, ["fit"], [{"op": "out", "obj": r"[LR] rear arch flange", "d": 0.08}])
    sk = D["L rear door skin|BV"]; pv = np.array([5.5874, -25.1436])
    k = np.argmax(sk[:, 0] - 0.2 * np.abs(sk[:, 2] - 16.0)); p = sk[k]
    a = math.radians(-17); d2 = p[:2] - pv
    q = pv + np.array([d2[0] * math.cos(a) - d2[1] * math.sin(a), d2[0] * math.sin(a) + d2[1] * math.cos(a)])
    A("fit_c", T3, ["sweep"], [{"op": "add_box", "name": "CTL catch 17", "c": [float(q[0]), float(q[1]) - 0.4, float(p[2])], "d": [0.4, 0.4, 0.4]}],
      sweep={"door": ["{L} rear door skin"], "fixed": ["CTL catch 17"], "angles": list(range(0, 35))})
    for t in ("t1", "t1x"):
        A(f"ev_{t}", EV[t], ["fit"])
    A("ev_card16", CARD16, ["fit"])   # dispute1 1(c): T3 build with the card stations back at 16 columns (scratch, packet/ctl/card16)
    # G-ROCKEND / G-FLOOREND / G-SEETHRU / G-FOLLOW evidence and fixtures
    xr = max(D[f"{L} rocker|BV"][:, 0].max() for L in "LR")
    A("rk_b", T3, ["ext"], [{"op": "move", "obj": r"[LR] rocker", "d": [0.5 * F, 0, 0], "where": {"x": [xr - 0.6, 99]}}])
    A("rk_c", T3, ["ext"], [{"op": "move", "obj": r"[LR] rocker", "d": [0, 0, 0.10], "where": {"x": [xr - 0.6, 99]}}])
    A("fl_c", T3, ["ext"], [{"op": "move", "obj": "Rear floor pan", "d": [0.10, 0, 0], "where": {"x": [fx(41.0), 99]}}],
      dump=str(W / "fl_c/dump.npz"), dump_names="Rear floor pan")
    for t in ("t1z", "t2"):
        A(f"ev_{t}", EV[t], ["ext", "follow", "shut", "vis", "nog"])
    A("ev_t2a", EV["t2a"], ["ext", "nog"])
    sf = D["L rear shut flange|BV"]; zmin = sf[:, 2].min(); ymax = np.abs(sf[:, 1]).max()
    A("fo_c", T3, ["follow", "shut", "vis"], [{"op": "move", "obj": r"[LR] rear shut flange", "d": [0, 0, -0.6 * F], "where": {"z": [zmin - 0.01, zmin + 0.05]}}])
    A("fo_d", T3, ["follow", "shut", "vis"], [{"op": "out", "obj": r"[LR] rear shut flange", "d": 0.30,
                                               "where": {"absy": [ymax - 0.05, 99], "z": [zmin - 0.01, zmin + 1.5]}}])
    # fo_d as ruled cannot reach the q34 window (+0.30 leaves every outboard face >= 0.82 behind the rear quarter along the q34 ray);
    # fo_d2: the same face (z 26.29) pushed outboard past the quarter skin, the smallest step that injects a q34 hit
    for k, dd, zz in (("fo_d2", 1.30, [23.6, 25.5]),):
        A(k, T3, ["follow", "vis"], [{"op": "out", "obj": r"[LR] rear shut flange", "d": dd, "where": {"z": zz, "absy": [26.5, 99]}}])
    # dispute4 C SF(d): the shut flange moved 0.30 radially toward the arch centre (must FAIL SF item 4, clear >= 0.2178)
    A("fo_r", T3, ["follow", "shut"], [{"op": "radial_add", "obj": r"[LR] rear shut flange", "c": [fx(AX7), ARC_Z * F], "a": [0, 360], "d": -0.30}])
    # two-way surface distance against the c6 dump (G-AX boolean faces, G-REGRESS skin/card above 24.99, quarter, G-ROCKEND cap,
    # G-FLOOREND pan): the T3 row and the same specs on the mutated controls
    base = str(W / "dump_c6/dump.npz"); J_MUT = {j[0]: j[3] for j in J}
    for tag, blend, muts in (("tw_t3", T3, []), ("tw_reg_b", T3, J_MUT["reg_b"]), ("tw_reg_e", T3, J_MUT["reg_e"]),
                             ("tw_reg_skin", T3, J_MUT["reg_skin"]), ("tw_rk_c", T3, J_MUT["rk_c"]), ("tw_fl_c", T3, J_MUT["fl_c"])):
        A(tag, blend, [], muts, base_npz=base, tw=tw_specs(xr))
    A("tw_c6", C6, [], [], AX6, base_npz=base, tw=tw_specs(xr - DX, shift=False))
    return J


def tw_specs(xr, shift=True):
    s = [DX, 0, 0] if shift else [0, 0, 0]
    T = []
    for L in "LR":
        T += [{"key": f"{L} perforated wheel face", "name": f"{L} rear perforated wheel face", "shift": s},
              {"key": f"{L} skin above 24.99", "name": f"{L} rear door skin", "box": {"z": [24.99 * F, 99]}},
              {"key": f"{L} card above 24.99", "name": f"{L} rear door card", "box": {"z": [24.99 * F, 99]}},
              {"key": f"{L} quarter x<48", "name": f"{L} rear quarter", "box": {"x": [-99, fx(48)]}},
              {"key": f"{L} quarter x<48 z>=crown band", "name": f"{L} rear quarter", "box": {"x": [-99, fx(48)], "z": [(ARC_Z + 13.6) * F, 99]}},
              {"key": f"{L} quarter E7a x48-57.08 z>=19", "name": f"{L} rear quarter", "box": {"x": [fx(48), 57.08], "z": [19.0, 99]}},
              {"key": f"{L} quarter flap envelope", "name": f"{L} rear quarter",
               "box": {"x": [52.865 - 2.55, 52.865 + 2.55], "z": [21.675 - 2.55, 21.675 + 2.55]}},
              {"key": f"{L} rocker end cap", "name": f"{L} rocker", "shift": s, "box": {"x": [xr - 0.40, 99]}},
              {"key": f"{L} rocker fwd of 27.0", "name": f"{L} rocker", "box": {"x": [-99, fx(27.0)]}}]
    T += [{"key": "Rear floor pan x>=27.6", "name": "Rear floor pan", "box": {"x": [fx(27.6), 99]}}]
    return T


def all_jobs():
    return main_jobs("t3", T3, AX7) + main_jobs("c6", C6, AX6) + ctl_jobs()


def probes(only=None):
    J = [j for j in all_jobs() if not only or re.fullmatch(only, j[0])]
    with cf.ThreadPoolExecutor(4) as ex:
        fs = {ex.submit(run_probe, t, b, ts, m, ax, **kw): t for t, b, ts, m, ax, kw in J}
        for f in cf.as_completed(fs):
            print(*f.result(), flush=True)


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "probes":
    probes(sys.argv[2] if len(sys.argv) > 2 else None)
