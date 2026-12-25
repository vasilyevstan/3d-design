"""N11 B15-STAND G10 G-LIFT: lift-off straight up the peg. Rigid aircraft at the stand pose (bogies at the +4.0 hang stops; repeated with
every bogie at each end of its free swing -7 / stop+1), from the centred seat (peg axis on the socket axis, seat dz) translated along
the peg axis (5 deg off world vertical) to the peg tip clear + 2.0 in 0.05 steps.
 peg vs socket: deposited peg (non-rib extremes, the PEG-FIT reader) vs the deposited socket rows (s-axis-s10.json): no overlap, min >= 0.10
 every other aircraft part (gear units, doors, belly off the pad seat patch) vs the deposited stand cloud: min >= 0.30
Controls: L1 pure world-vertical lift must overlap; L2 the stand moved along the closest non-peg pair normal by (gap - 0.20) reads 0.20+-0.01 -> FAIL.
Reuses the production readers verbatim: g2_gates_b10_sock.py (to the socket corners) and g2_gates_b10_world.py (to the stand cloud), exec'd.
usage: g_lift.py RUN --gear DIR --out DIR (OUT holds gates-sock.json)"""
import sys, json, time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import shapely as sh
SRC = Path(__file__).resolve().parent
argv = sys.argv[1:]


def run_part(fn, stop_marker, extra=()):
    s = (SRC / fn).read_text(); i = s.index(stop_marker); i = s.index("\n", i) + 1
    g = {"__name__": "glift_" + fn, "__file__": str(SRC / fn)}
    sys.argv = [fn] + argv + list(extra)
    exec(compile(s[:i], str(SRC / fn), "exec"), g); return g


t0 = time.time()
S = run_part("g2_gates_b10_sock.py", "PC, KC = corners(RW)")
print("INFO sock part loaded %.0fs: peg %s" % (time.time() - t0, {k: round(v, 3) for k, v in S["PEG_NR"].items()}), flush=True)
W = run_part("g2_gates_b10_world.py", "SC = stand_cloud(SL); T = cKDTree(SC)", ["--tip-min", "15", "--mass-g", "30"])
print("INFO world part loaded %.0fs: stand cloud %d pts" % (time.time() - t0, len(W["SC"])), flush=True)
LINES = []


def log(s): print(s, flush=True); LINES.append(s)


seat_s = W["seat_s"]; dz_s = float(seat_s["dz"]); Rsw = W["Rsw"]
d_s_ax = np.array([0.0, 0.0, 1.0]); d_w_ax = d_s_ax @ Rsw            # peg axis in the world (5 deg off vertical)
d_w_v = np.array([0.0, 0.0, 1.0]); d_s_v = d_w_v @ Rsw.T               # L1: world vertical in the socket frame
log("INFO peg axis in the world %s (%.3f deg off vertical); centred seat dx 0, seat dz %+.3f (socket frame)" % (
    d_w_ax.round(5).tolist(), np.degrees(np.arccos(d_w_ax[2])), dz_s))
P0 = S["pose_pts"](S["PC"], S["PITCH"], 0.0, dz_s); KC = S["KC"]; PEG = S["PEG_NR"]; PEGR = S["PEG"]
t_clear = (PEG["top"] - P0[:, 2].min()) / 1.0
T = np.round(np.arange(0.0, t_clear + 2.0 + 1e-9, 0.05), 4); TMAX = float(T[-1])


def peg_sweep(d_s, peg):
    out = []
    for t in T:
        g = S["peg_gaps"](P0 + t * d_s, KC, peg); out.append((min(g), t, int(np.argmin(g))))
    return out


SIDES = ["front", "rear", "+y", "-y"]
ps = peg_sweep(d_s_ax, PEG); pm = min(ps); print("INFO peg sweep done %.0fs (%d steps)" % (time.time() - t0, len(T)), flush=True)
pr = min(peg_sweep(d_s_ax, PEGR))
# ------------------------------------------------------------ other parts
pose = W["pose"]; HM = W["HM"]; Rw = W["rot"]
off_c = np.array([0.0, 0.0, dz_s]) @ Rsw                              # centred seat offset (world)
from shapely.geometry import Polygon
padP = Polygon(S["B"]["pad"])                                          # same as the sock S-AXIS reader (L254, L268-271)
bd = np.load(S["RUN"] / "belly-dep.npz"); BXm, BYm = np.meshgrid(bd["GX"], bd["GY"], indexing="ij"); okb = ~np.isnan(bd["zb"])
BELLY = np.c_[BXm[okb], BYm[okb], bd["zb"][okb]]
bs = S["pose_pts"](BELLY, S["PITCH"], 0.0, dz_s)
onpad = sh.contains_xy(padP.buffer(0.5), bs[:, 0], bs[:, 1])
log("INFO belly deposits %d pts (%d over the pad seat patch + 0.5, excluded = the seat interface; their separation is the lift itself)" % (len(BELLY), onpad.sum()))
VAR = {"hang +4.0": 0, "swing lo": 1, "swing hi": -1}


def cloud(th, var):
    P, lab = [], []
    for nm, lst in W["SWEEP"].items():
        p = lst[0][1] if var == 0 or lst[0][0] == "fixed" else lst[var][1] if var == -1 else lst[1][1]
        P.append(p); lab += [nm] * len(p)
    P.append(BELLY[~onpad]); lab += ["belly"] * int((~onpad).sum())
    w = W["b2w"](np.vstack(P), HM, th) + off_c
    return w, np.array(lab)


def sweep_other(tree, d_w, shift=np.zeros(3)):
    best = (np.inf,)
    for k, th in W["POSES"]:
        for vn, v in VAR.items():
            w, lab = cloud(th, v); w = w - shift
            d0 = tree.query(w, workers=-1, distance_upper_bound=TMAX + 1.0)[0]   # exact prefilter: d(p + t d) >= d(p) - t, t <= TMAX
            keep = d0 <= TMAX + 1.0; w = w[keep]; lab = lab[keep]
            if not len(w): continue
            sub = w[::8] if len(w) > 4000 else w
            dd = np.array([tree.query(sub + t * d_w, workers=-1)[0].min() for t in T])
            for j in np.argsort(dd)[:3]:
                for t in T[max(0, j - 2): j + 3]:
                    d, i = tree.query(w + t * d_w, workers=-1); m = int(np.argmin(d))
                    if d[m] < best[0]:
                        best = (float(d[m]), float(t), lab[m], vn, k, round(th, 3), (w[m] + t * d_w).round(3), int(i[m]))
    return best


TR = cKDTree(W["SC"])
ob = sweep_other(TR, d_w_ax); print("INFO other-parts sweep done %.0fs" % (time.time() - t0), flush=True)
ok = pm[0] >= 0.10 and ob[0] >= 0.30
log("GATE G-LIFT: lift along the peg axis from the centred seat to the peg tip clear %.2f + 2.0 (%d steps of 0.05; %d seat poses x bogies hang/-7/stop+1): "
    "peg vs deposited socket rows min %.3f at t %.2f (%s; seated %.3f, end %s; rib tips INFO %.3f, gated in S-YAW); other parts vs the deposited stand min %.3f (%s, %s, %s pitch %.3f, t %.2f, at %s) "
    "-> mins 0.10 / 0.30 -> %s" % (t_clear, len(T), len(W["POSES"]), pm[0], pm[1], SIDES[pm[2]], ps[0][0], "clear" if np.isinf(ps[-1][0]) else "%.3f" % ps[-1][0], pr[0],
                                   ob[0], ob[2], ob[3], ob[4], ob[5], ob[1], ob[6].tolist(), "PASS" if ok else "FAIL"))
l1 = peg_sweep(d_s_v, PEG); l1m = min(l1); first = next((t for g, t, _ in l1 if g < 0), None)
log("CONTROL G-LIFT-L1: pure world-vertical lift (%.2f deg off the axis): peg vs socket min %.3f at t %.2f (%s), first overlap at t %s -> %s" % (
    np.degrees(np.arccos(d_s_v[2])), l1m[0], l1m[1], SIDES[l1m[2]], first, "FAIL (as required) NEGATIVE CONTROL OK" if l1m[0] < 0.10 else "MISSED"))
sp = W["SC"][ob[7]]; n = (ob[6] - sp); n = n / np.linalg.norm(n)
SC2 = W["SC"] + n * (ob[0] - 0.20)
ob2 = sweep_other(cKDTree(SC2), d_w_ax)
log("CONTROL G-LIFT-L2: stand moved %.3f along the closest-pair normal %s: reads %.3f (target 0.20 +- 0.01: %s) at %s %s -> %s" % (
    ob[0] - 0.20, n.round(3).tolist(), ob2[0], abs(ob2[0] - 0.20) <= 0.01, ob2[2], ob2[3], "FAIL (as required) NEGATIVE CONTROL OK" if ob2[0] < 0.30 else "MISSED"))
out = Path(W["OUT"]); (out / "gate-lines-glift.txt").write_text("\n".join(LINES) + "\n")
bad = (not ok) or l1m[0] >= 0.10 or ob2[0] >= 0.30
print("EXIT", 1 if bad else 0); sys.exit(1 if bad else 0)
