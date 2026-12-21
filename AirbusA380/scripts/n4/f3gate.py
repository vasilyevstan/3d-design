"""N4 F3-G: both hands, full fold sweep (0.5 deg exact intersection; fold() lower bound with the N3-A6 metric: hub
exclusion + chord bound) of leg + BR1-3 against the outboard door (given print STL, mapped to its +90 stop; L = the
y-mirror, as the kit mirrors the R STL), the inboard door at its stop, hull, bracket, wing and wing-gear rotors.
Usage: f3gate.py ROOT LABEL R_STL L_STL   (L_STL is the STL whose mirror is the BL door)."""
import sys, json, time
from pathlib import Path
R = Path(sys.argv[1]); LABEL, RS, LS = sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]; sys.argv = [sys.argv[0], str(R), "pose-13"]
import step0 as S
import numpy as np, manifold3d as md, trimesh
from c3_axles import fold
from c3_detail import union
t0 = time.time()
H = json.load(open(R/"sg01-main/run10/doors-BR.json"))["outboard"]["hinge"]
OFF = np.array(json.load(open(R/"sg01-main/run10/slice/layout.json"))["door_outboard"]["offset"])
HP, HA, OD = np.array(H["point"]), np.array(H["axis"], float), H["open_deg"]
def pose_door(stl):
    tm = trimesh.load(stl); m = md.Manifold(md.Mesh64(tm.vertices.copy(), tm.faces.astype(np.uint64)))
    return S.rot(m.translate(-OFF), HP, HA, OD)
MIR = np.c_[np.diag([1., -1., 1.]), np.zeros(3)]
res = {}
for side, door in (("BR", pose_door(RS)), ("BL", pose_door(LS).transform(MIR))):
    Ps, As, sense, mov, fixed = S.load(side, door)
    vol, worst = 0., (0., None, None, None)
    for k in range(int(abs(sense)/.5)+1):
        ang = np.sign(sense)*k*.5
        for mk, m in mov.items():
            mm = S.rot(m, Ps, As, ang)
            for fk, f in fixed.items():
                v = (mm ^ f).volume(); vol += v
                if v > worst[0]: worst = (v, ang, mk, fk)
    mu = union(list(mov.values()))
    cl = {fk: fold(mu, f, Ps, As, sense) for fk, f in fixed.items()}
    low = min(cl.items(), key=lambda kv: kv[1]["lower_mm"])
    res[side] = dict(intersection_sum_mm3=vol, worst_intersection=worst, lower={k: (round(v["lower_mm"], 4), round(v["witness_deg"], 2)) for k, v in cl.items()},
                     min_lower=(low[0], low[1]["lower_mm"], low[1]["witness_deg"]))
    ok = vol <= 1e-9 and low[1]["lower_mm"] >= .15 and cl["hull"]["lower_mm"] >= .209 - 5e-4
    res[side]["ok"] = ok
    print(f"F3-G[{LABEL}] {side}: exact intersection sum {vol:.6f} mm3 over 181 samples (worst {worst[0]:.6f} {worst[2]} x {worst[3]} at {worst[1]}),"
          f" min lower {low[1]['lower_mm']:.3f} vs {low[0]} at {low[1]['witness_deg']:.1f} deg (>= 0.15); door_out {cl['door_out']['lower_mm']:.3f} at {cl['door_out']['witness_deg']:.1f},"
          f" door_in {cl['door_in']['lower_mm']:.3f}, hull {cl['hull']['lower_mm']:.3f} (>= 0.209), bracket {cl['bracket']['lower_mm']:.3f} -> {'PASS' if ok else 'FAIL'} [{time.time()-t0:.0f}s]", flush=True)
allok = all(r["ok"] for r in res.values())
print(f"F3-G[{LABEL}] {'PASS' if allok else 'FAIL'}", flush=True)
json.dump(dict(label=LABEL, r_stl=str(RS), l_stl=str(LS), sides=res, ok=allok), open(R/f"n4/F3/f3g-{LABEL}.json", "w"), indent=1, default=str)
