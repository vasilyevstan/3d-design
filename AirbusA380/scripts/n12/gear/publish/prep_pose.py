"""N12 PUBLISH pose (stand-env python), from the N11 chain: stand inputs.json b10s2_dir (stand-body -> stand-world rigid fit, same face
order, base flat at z 0); aircraft at world pitch inputs.json pitch_world (the stand builder's settled S-AXIS pitch) about the socket mouth M,
i.e. the stand fit rotated by (pitch_world - stand pitch) about M. Bogies: the gear dir hang STLs (CAD +4.0) rotated about their pin to the
deposited hang (n12/gear/handoff/hang.json body_hang_seat_solved) and moved by the loaded seat throw (dx, dz body frame); HANG CHECK: the
posed hang STLs = the handoff's hung-bogies-body.npz (<= 0.001 mm; controls: no throw, seat + 0.5 must FAIL). theta_w per bogie from the
posed charcoal hang STLs (axle-centre line and lowest-point drop) = seat - pitch within +-0.005 (THETA CHECK)."""
import hashlib, json, math, os, re, sys
from pathlib import Path
import numpy as np, trimesh

OUT = Path(os.environ.get("B14R9D_OUT", Path(__file__).resolve().parent))
IN = json.loads((OUT / "inputs.json").read_text())
R = Path(IN["R"])   # read-only inputs (n10/..., n11/...)
GEAR = R / IN["gear_dir"]
SB, SW = R / IN["b10s2_dir"] / "stand-body.stl", R / IN["b10s2_dir"] / "stand-world.stl"
PITCH = IN["pitch_world"]
M = np.array([173.615, 0.0, 8.3])
PIN = {"W": 169.975, "B": 186.355}; PZ = 3.50; HANG = 4.0


def roty(b):
    """Blender rotation about +Y by b degrees (positive = nose-up for the body)."""
    b = math.radians(b); c, s = math.cos(b), math.sin(b)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def h(Rm, t):
    T = np.eye(4); T[:3, :3] = Rm; T[:3, 3] = t; return T


def about(Rm, p):
    return h(Rm, p - Rm @ p)


a = trimesh.load(SB, process=False); b = trimesh.load(SW, process=False)
A = a.triangles.reshape(-1, 3); B = b.triangles.reshape(-1, 3)
ca, cb = A.mean(0), B.mean(0); U, S, Vt = np.linalg.svd((A - ca).T @ (B - cb))
D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Rs = Vt.T @ D @ U.T; ts = cb - Rs @ ca
Ts = h(Rs, ts); resid = float(np.abs(A @ Rs.T + ts - B).max())
pitch_s = math.degrees(math.atan2(Rs[0, 2], Rs[0, 0]))
Ta = Ts @ about(roty(PITCH - pitch_s), M)
pa = math.degrees(math.atan2(Ta[0, 2], Ta[0, 0]))
# N12: seats = the deposited hang (handoff hang.json body_hang_seat_solved) + the loaded seat throw (dx, dz body frame); checked
# against the handoff's hung meshes (hung-bogies-body.npz <hand>_<half>_<tyre|alloy>_hang, throw included)
HJ = json.loads((R / IN["hang_json"]).read_text())
NPZ = np.load(R / IN["hang_npz"])
seats, THR, GSRC = {}, {}, {}
for g in ("WR", "WL", "BR", "BL"):
    hh = HJ["hands"][g]
    seats[g] = float(hh["body_hang_seat_solved"])
    THR[g] = np.array([hh["seat_throw"]["dx"], 0.0, hh["seat_throw"]["dz"]])
    GSRC[g] = dict(body_hang_seat_solved=seats[g], seat_throw=hh["seat_throw"], pivot=hh["pivot"])
    assert abs(hh["pivot"]["x"] - PIN[g[0]]) < 1e-9 and abs(hh["pivot"]["z"] - PZ) < 1e-9, (g, hh["pivot"])


def body_pose(gh, seat, thr):
    return h(np.eye(3), thr) @ about(roty(-(seat - HANG)), np.array([PIN[gh[0]], 0.0, PZ]))


def hang_dev(gh, Tb):
    """max distance (mm) of the posed body-frame hang STL vertices to the handoff's hung mesh vertices (both halves, tyre + alloy)."""
    from scipy.spatial import cKDTree
    worst = 0.0
    for half in ("A", "B"):
        for col, part in (("charcoal", "tyre"), ("alloy", "alloy")):
            v = trimesh.load(GEAR / ("%s-bogie-%s__hang__%s.stl" % (gh, half, col)), process=False).vertices
            w = v @ Tb[:3, :3].T + Tb[:3, 3]
            d, _ = cKDTree(NPZ["%s_%s_%s_hang" % (gh, half, part)]).query(w)
            worst = max(worst, float(d.max()))
    return worst


bog, HDEV = {}, {}
for gh in ("WR", "WL", "BR", "BL"):
    Tb = body_pose(gh, seats[gh], THR[gh])
    HDEV[gh] = hang_dev(gh, Tb)
    bog[gh] = Ta @ Tb
CTL = dict(no_throw=hang_dev("WR", body_pose("WR", seats["WR"], np.zeros(3))), seat_plus_05=hang_dev("WR", body_pose("WR", seats["WR"] + 0.5, THR["WR"])))
TW = {g: seats[g] - PITCH for g in seats}


def theta(gh, Tm):
    comps = []
    for half in ("A", "B"):
        m = trimesh.load(GEAR / ("%s-bogie-%s__hang__charcoal.stl" % (gh, half)))
        for c in m.split(only_watertight=False):
            if len(c.faces) < 50: continue
            v = c.vertices; w = v @ Tm[:3, :3].T + Tm[:3, 3]
            comps.append(dict(xb=float(v[:, 0].mean()), cw=(w.min(0) + w.max(0)) / 2, zmin=float(w[:, 2].min())))
    xs = sorted(set(round(c["xb"], 0) for c in comps))
    fr = [c for c in comps if round(c["xb"], 0) == xs[0]]; re_ = [c for c in comps if round(c["xb"], 0) == xs[-1]]
    cf = np.mean([c["cw"] for c in fr], 0); cr = np.mean([c["cw"] for c in re_], 0)
    L = float(np.hypot(*(cr - cf)[[0, 2]]))
    th_axle = math.degrees(math.atan2(cr[2] - cf[2], cr[0] - cf[0]))
    drop = float(np.mean([c["zmin"] for c in fr]) - np.mean([c["zmin"] for c in re_]))
    return dict(theta_w_axle=round(th_axle, 3), theta_w_lowpoint=round(-math.degrees(math.asin(drop / L)), 3),
                drop=round(drop, 3), L=round(L, 3), axles=len(xs), tyres=len(comps))


TH = {gh: theta(gh, bog[gh]) for gh in bog}
for gh in TH:
    TH[gh]["seat_body"] = round(seats[gh], 4)
    TH[gh]["seat_throw_body"] = THR[gh][[0, 2]].round(5).tolist()
    TH[gh]["theta_w_seat_minus_pitch"] = round(TW[gh], 4)
    TH[gh]["delta_vs_seat"] = round(TH[gh]["theta_w_axle"] - TW[gh], 3)
    TH[gh]["hang_npz_max_dev_mm"] = HDEV[gh]
P = dict(pitch_world=PITCH, pitch_source=IN["pitch_source"], stand_fit_pitch=round(pitch_s, 4), stand_fit_resid_mm=resid, aircraft_pitch_check=round(pa, 4),
         M_body=M.tolist(), M_world=(Ts[:3, :3] @ M + Ts[:3, 3]).tolist(), T_stand=Ts.tolist(), T_air=Ta.tolist(),
         T_bogie={k: v.tolist() for k, v in bog.items()}, theta=TH, hang_controls=CTL,
         theta_source=dict(file=IN["hang_json"], sha256=hashlib.sha256((R / IN["hang_json"]).read_bytes()).hexdigest(),
                           npz=IN["hang_npz"], npz_sha256=hashlib.sha256((R / IN["hang_npz"]).read_bytes()).hexdigest(), hands=GSRC))
(OUT / "pose.json").write_text(json.dumps(P, indent=1))
print(json.dumps(dict(stand_fit_pitch=P["stand_fit_pitch"], resid=resid, aircraft_pitch=P["aircraft_pitch_check"], M_world=P["M_world"], theta=TH), indent=1))
ok_th = all(abs(TH[g]["delta_vs_seat"]) <= 0.005 and abs(TH[g]["theta_w_lowpoint"] - TW[g]) <= 0.005 for g in TH)
ok_h = all(HDEV[g] <= 1e-3 for g in HDEV)
print("HANG CHECK (posed body-frame hang STLs = handoff hung-bogies-body.npz, max vertex distance <= 0.001 mm): %s -> %s" % (
    ", ".join("%s %.1e" % (g, HDEV[g]) for g in HDEV), "PASS" if ok_h else "FAIL"))
for k, v in CTL.items():
    print("CONTROL HANG CHECK-%s (WR): max %.4f mm -> %s" % (k, v, "FAIL (as required) NEGATIVE CONTROL OK" if v > 1e-3 else "PASS (CONTROL BROKEN)"))
okc = all(v > 1e-3 for v in CTL.values())
print("THETA CHECK (posed theta_w axle line and low point = handoff seat - pitch %.3f within +-0.005): %s -> %s" % (
    PITCH, ", ".join("%s %.3f/%.3f" % (g, TH[g]["theta_w_axle"], TW[g]) for g in TH), "PASS" if ok_th and ok_h and okc else "FAIL"))
sys.exit(0 if ok_th and ok_h and okc else 1)
