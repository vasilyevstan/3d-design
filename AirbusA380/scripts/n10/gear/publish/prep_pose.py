"""PUBLISH (N10 gear publish staging, kit-b15G: f139c airframe, gear r9e prod, stand b10 s2c; gate lines = inputs.json gate_lines = gear/g1/r9/e/gate-lines.txt). Was: B14-r9d owner renders (copy of gear/owner/b14-s2/prep_pose.py; inputs from inputs.json: b10 s2c stand, S-AXIS pitch, r9/d seat-solved
G-REARLOW re-read, r9/d pin-seat solved hang seats from g_r9d.json), pose step (stand-env python): body->world matrices and the posed bogies' world pitch theta_w.
Stand: stand-body.stl -> stand-world.stl by a rigid fit (same face order), base flat at z 0.
Aircraft: world pitch inputs.json pitch_world = 14.88 (b10 s2c S-AXIS, air/b10/gates-s2c/gates-sock.json:20) about the socket mouth M, i.e. the stand fit
rotated by (14.88 - stand pitch) about M. Bogies: hang STLs (CAD +4.0) rotated about their pin to the r9/d pin-seat solved seat
FINAL: seats/theta_w parsed from gear/g1/r9/d/gate-lines.txt (G-SEAT converged seat 3.5782/3.6034/3.7268/3.6367, G-STOP v2 seat-solved
world -11.302/-11.277/-11.153/-11.243, G-REARLOW -11.30/-11.28/-11.15/-11.24); NOT the stale prod/g-rearlow.json (pitch 15.0, seats 4.0).
theta_w per bogie from the posed charcoal hang STLs: axle-centre line and lowest-point drop (G-REARLOW method)."""
import hashlib, json, math, os, re, sys
from pathlib import Path
import numpy as np, trimesh

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10")
OUT = Path(os.environ.get("B14R9D_OUT", Path(__file__).resolve().parent))
IN = json.loads((OUT / "inputs.json").read_text())
GEAR = R / IN["gear_dir"]
SB, SW = R / IN["b10s2_dir"] / "stand-body.stl", R / IN["b10s2_dir"] / "stand-world.stl"
REREAD = json.loads((R / IN["reread_json"]).read_text())
PITCH = IN["pitch_world"]
assert abs(REREAD["pitch"] - PITCH) < 1e-9, (REREAD["pitch"], PITCH)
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
# FINAL: seats and theta_w from the r9/d gate lines (G-SEAT solved seat, G-STOP v2 seat-solved world, G-REARLOW), not prod/g-rearlow.json
GL = (R / IN["gate_lines"]).read_text().splitlines()
GSRC, seats, TW = {}, {}, {}
for g in ("WR", "WL", "BR", "BL"):
    i_seat = [i for i, l in enumerate(GL) if l.startswith("GATE G-SEAT %s PASS " % g)]
    i_stop = [i for i, l in enumerate(GL) if re.search(r"GATE G-STOP v2 seat-solved %s PASS hang seat" % g, l)]
    i_rl = [i for i, l in enumerate(GL) if l.startswith("GATE G-REARLOW %s PASS: theta_w" % g)]
    assert len(i_seat) == len(i_stop) == len(i_rl) == 1, (g, i_seat, i_stop, i_rl)
    ls, lt, lr = GL[i_seat[0]], GL[i_stop[0]], GL[i_rl[0]]
    seat4 = float(re.findall(r"np\.float64\(([-0-9.]+)\)\)\]\)", ls)[-1])  # last solve iteration = converged seat
    m = re.search(r"hang seat ([-0-9.]+) deg body .*?world ([-0-9.]+) at S-AXIS pitch ([-0-9.]+)", lt)
    seat3, tw3, pg = float(m.group(1)), float(m.group(2)), float(m.group(3))
    m2 = re.search(r"theta_w ([-0-9.]+) deg \(seat ([-0-9.]+) body", lr)
    tw2, seat2 = float(m2.group(1)), float(m2.group(2))
    assert abs(pg - PITCH) < 1e-9 and abs(seat4 - seat3) <= 0.0005 and abs(seat4 - seat2) <= 0.005, (g, seat4, seat3, seat2, pg)
    assert abs(tw3 - (seat4 - PITCH)) <= 0.0005 and abs(tw3 - tw2) <= 0.005, (g, tw3, tw2, seat4)
    seats[g], TW[g] = seat4, tw3
    GSRC[g] = {"G-SEAT line %d" % (i_seat[0] + 1): ls, "G-STOP v2 seat-solved line %d" % (i_stop[0] + 1): lt,
               "G-REARLOW line %d" % (i_rl[0] + 1): lr}
bog = {}
for gh in ("WR", "WL", "BR", "BL"):
    d = seats[gh] - HANG
    bog[gh] = Ta @ about(roty(-d), np.array([PIN[gh[0]], 0.0, PZ]))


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
    TH[gh]["seat_body"] = round(seats[gh], 4); TH[gh]["seat_body_g_rearlow_seatjson"] = REREAD["seats"][gh]
    TH[gh]["g_rearlow"] = round(REREAD["results"]["round"][gh]["theta_w"], 3)
    TH[gh]["theta_w_gate_line"] = TW[gh]
    TH[gh]["g_stop_seat_solved_world"] = round(seats[gh] - PITCH, 3)
    TH[gh]["delta_vs_g_rearlow"] = round(TH[gh]["theta_w_axle"] - TH[gh]["g_rearlow"], 3)
    TH[gh]["delta_vs_gate_line"] = round(TH[gh]["theta_w_axle"] - TW[gh], 3)
P = dict(pitch_world=PITCH, stand_fit_pitch=round(pitch_s, 4), stand_fit_resid_mm=resid, aircraft_pitch_check=round(pa, 4),
         M_body=M.tolist(), M_world=(Ts[:3, :3] @ M + Ts[:3, 3]).tolist(), T_stand=Ts.tolist(), T_air=Ta.tolist(),
         T_bogie={k: v.tolist() for k, v in bog.items()}, theta=TH,
         theta_source=dict(file=IN["gate_lines"], sha256=hashlib.sha256((R / IN["gate_lines"]).read_bytes()).hexdigest(),
                           not_used=IN["gear_round"] + "/g-rearlow.json (centred-seat model; superseded by the seat-solved lines)", lines=GSRC))
(OUT / "pose.json").write_text(json.dumps(P, indent=1))
print(json.dumps(dict(stand_fit_pitch=P["stand_fit_pitch"], resid=resid, aircraft_pitch=P["aircraft_pitch_check"], M_world=P["M_world"], theta=TH), indent=1))
ok = all(abs(TH[g]["delta_vs_gate_line"]) <= 0.005 and abs(TH[g]["theta_w_lowpoint"] - TW[g]) <= 0.005 and abs(TH[g]["delta_vs_g_rearlow"]) <= 0.005
         for g in TH)
print("THETA CHECK (posed theta_w = gate-line G-STOP seat-solved world within +-0.005, = G-REARLOW-seat json within +-0.005):", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
