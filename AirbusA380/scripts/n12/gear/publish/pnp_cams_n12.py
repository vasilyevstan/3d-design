"""N12 PnP cameras for the R2.6 owner board (stand-env python): the critic's solved photo cameras (n12/critic/pnp_results_v3.json, TO2_A6EOC
and TO4_DAIMA) re-solved on the model. The critic's camera is relative to the aircraft (az, el, pitch, bank, dist, f_px, cx, cy) on an AC-p34/287
landmark model that is not deposited, so the camera is re-fitted here: the model's own rigid-airframe landmarks (body frame = Table scene world,
model mm) are fitted to the critic's projected landmarks uv_pred with the critic's intrinsics (f_px, cx, cy, photo size) held fixed; 6 DOF pose,
least squares in pixels, multi-start. Landmarks: nose (fore-* min x), tail_cone (aft-* centre slice |y| < 1, max x below the fin root),
fin_top_le / fin_top_te (aft-* vertices within 0.4 mm of the fin top, min / max x), engN_in (GP7270 nacelle inlet: lip-ring centroid within
0.25 mm of the nacelle's min x; eng1 OutL, eng2 InL, eng3 InR, eng4 OutR). The gear landmarks (nlg_hub, wlg/blg) are not fitted (in-flight
oleo extension differs from the static model); their residuals are reported as information.
usage: PY pnp_cams_n12.py DISPLAY_INPUTS.json PNP_RESULTS.json OUT.json"""
import ast, json, sys
from pathlib import Path
import numpy as np
import trimesh
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

DI = json.loads(Path(sys.argv[1]).read_text())
R = Path(DI["R"])
PNP = json.loads(Path(sys.argv[2]).read_text())
OUTP = Path(sys.argv[3])
T = {o["part"]: o for o in DI["objects"] if o["scene"] == "Table"}


def verts(*parts):
    return np.vstack([trimesh.load(R / T[p]["stl"], process=False).vertices for p in parts if p in T])


fore = verts("fore-white", "fore-charcoal", "fore-alloy")
aft = verts("aft-white", "aft-charcoal", "aft-alloy", "aft-red", "Tail-spar-3")
LM = {}
i = np.argmin(fore[:, 0]); LM["nose"] = fore[i]
ztop = aft[:, 2].max()
top = aft[aft[:, 2] > ztop - 0.4]
LM["fin_top_le"] = top[np.argmin(top[:, 0])]; LM["fin_top_te"] = top[np.argmax(top[:, 0])]
c = aft[np.abs(aft[:, 1]) < 1.0]
# the tail cone tip: the aft-most centre-slice vertex below the fin trailing edge root (the TE leaves the cone where the profile's max-x
# jumps upward); take the max x over the slice below the z where max-x stops increasing monotonically from the bottom
zs = np.linspace(c[:, 2].min(), c[:, 2].max(), 120)
mx = [c[(c[:, 2] >= a) & (c[:, 2] < b), 0].max() if ((c[:, 2] >= a) & (c[:, 2] < b)).any() else -1e9 for a, b in zip(zs[:-1], zs[1:])]
k = int(np.argmax(mx[:60]))  # lower half of the slice: the cone
band = c[(c[:, 2] >= zs[k]) & (c[:, 2] < zs[k + 1])]
LM["tail_cone"] = band[np.argmax(band[:, 0])]
ENG = {"eng1_in": "OutL", "eng2_in": "InL", "eng3_in": "InR", "eng4_in": "OutR"}
for k_, s in ENG.items():
    v = verts("GP7270-%s-1" % s, "GP7270-%s-2" % s, "GP7270-%s-3" % s)
    ring = v[v[:, 0] < v[:, 0].min() + 0.25]
    LM[k_] = np.array([v[:, 0].min(), ring[:, 1].mean(), ring[:, 2].mean()])
gear = {}
for k_, p in (("nlg_hub", ("N-wheel-L-charcoal", "N-wheel-R-charcoal")), ("wlg_l", ("WL-bogie-A-charcoal", "WL-bogie-B-charcoal")),
              ("wlg_r", ("WR-bogie-A-charcoal", "WR-bogie-B-charcoal")), ("blg_l", ("BL-bogie-A-charcoal", "BL-bogie-B-charcoal")),
              ("blg_r", ("BR-bogie-A-charcoal", "BR-bogie-B-charcoal"))):
    v = verts(*p)
    gear[k_] = (v.min(0) + v.max(0)) / 2
port = "-y" if LM["eng2_in"][1] < 0 else "+y"
FIT = ["nose", "tail_cone", "fin_top_le", "fin_top_te", "eng1_in", "eng2_in", "eng3_in", "eng4_in"]


def project(p, rv, C, f, cx, cy):
    Rm = Rotation.from_rotvec(rv).as_matrix()  # world -> camera (camera looks along -z, y up)
    q = (np.atleast_2d(p) - C) @ Rm.T
    return np.c_[cx + f * q[:, 0] / -q[:, 2], cy - f * q[:, 1] / -q[:, 2]], -q[:, 2]


def look(C, tgt):
    fwd = (tgt - C) / np.linalg.norm(tgt - C)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return Rotation.from_matrix(np.vstack([right, up, -fwd])).as_rotvec()


out = dict(note=__doc__.split("\n")[0], port_side=port, landmarks={k: list(map(float, v)) for k, v in {**LM, **gear}.items()}, photos={})
for rec in PNP:
    if rec["id"] not in ("TO2_A6EOC", "TO4_DAIMA"):
        continue
    cam = ast.literal_eval(rec["cam"]) if isinstance(rec["cam"], str) else rec["cam"]
    W, H = rec["size"]; f, cx, cy = cam["f_px"], cam["cx"], cam["cy"]
    names = [n for n in FIT if n in cam["uv_pred"]]
    P3 = np.array([LM[n] for n in names]); P2 = np.array([cam["uv_pred"][n] for n in names])
    ctr = (fore.min(0) + aft.max(0)) / 2
    D = cam["dist"] * 5.0
    best = None
    for az in np.radians(np.arange(-80, 81, 20)):
        for el in np.radians([-20, -8, 0, 8]):
            sgn = -1.0 if port == "-y" else 1.0
            C0 = ctr + D * np.array([np.sin(az), sgn * np.cos(az) * np.cos(el), np.sin(el)])
            x0 = np.r_[look(C0, ctr), C0]
            fun = lambda x: (project(P3, x[:3], x[3:], f, cx, cy)[0] - P2).ravel()
            try:
                r = least_squares(fun, x0, method="lm", max_nfev=4000)
            except Exception:
                continue
            uv, dep = project(P3, r.x[:3], r.x[3:], f, cx, cy)
            if (dep <= 0).any():
                continue
            rms = float(np.sqrt(np.mean(np.sum((uv - P2) ** 2, 1))))
            if best is None or rms < best[0]:
                best = (rms, r.x)
    rms, x = best
    uv, _ = project(P3, x[:3], x[3:], f, cx, cy)
    res = {n: float(np.hypot(*(uv[i] - P2[i]))) for i, n in enumerate(names)}
    info = {}
    for n in ("nlg_hub", "wlg_l", "wlg_r", "blg_l", "blg_r"):
        if n in cam["uv_pred"]:
            u2, _ = project(gear[n], x[:3], x[3:], f, cx, cy)
            info[n] = float(np.hypot(*(u2[0] - np.array(cam["uv_pred"][n]))))
    Rm = Rotation.from_rotvec(x[:3]).as_matrix()
    M = np.eye(4); M[:3, :3] = Rm.T; M[:3, 3] = x[3:]  # camera -> body (Blender camera object matrix in the body frame)
    out["photos"][rec["id"]] = dict(size=[W, H], f_px=f, cx=cx, cy=cy, lens_mm=f * 36.0 / W, sensor_fit="HORIZONTAL", sensor_width=36.0,
                                    shift_x=(W / 2 - cx) / W, shift_y=(cy - H / 2) / W, cam_body_matrix=M.tolist(), dist_mm=float(np.linalg.norm(x[3:] - ctr)),
                                    critic=dict(az=cam["az"], el=cam["el"], pitch=cam["pitch"], bank=cam["bank"], dist_m=cam["dist"], rms_px=cam["rms_px"]),
                                    fit=dict(landmarks=names, rms_px=rms, rms_pct_width=100 * rms / W, residual_px=res, gear_info_residual_px=info,
                                             fit_uv={n: [float(uv[i, 0]), float(uv[i, 1])] for i, n in enumerate(names)}),
                                    uv_pred=cam["uv_pred"], bogies=rec["bogies"], oleo=rec["oleo"], url=rec["url"], license=rec["license"])
    print("PNP %s: %d landmarks, rms %.1f px (%.2f %% of width; critic's own rms %.1f px), max %.1f px (%s); gear (not fitted) %s; camera %.0f mm from the centre" % (
        rec["id"], len(names), rms, 100 * rms / W, cam["rms_px"], max(res.values()), max(res, key=res.get),
        " ".join("%s %.0f" % kv for kv in info.items()), np.linalg.norm(x[3:] - ctr)), flush=True)
OUTP.write_text(json.dumps(out, indent=1))
print("PNP CAMS ->", OUTP, "port side", port, "landmarks", " ".join("%s (%.1f %.1f %.1f)" % (k, *v) for k, v in LM.items()))
