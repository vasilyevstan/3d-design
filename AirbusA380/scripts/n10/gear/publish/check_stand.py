"""B14-r9d: the rendered stand (b10 s2c stand-body.stl, placed by pose.json T_stand) is the shipped stand-print.stl.
Rigid (Kabsch) fit of stand-body.stl onto stand-print.stl and stand-world.stl, same facet order; writes stand-check.json."""
import json
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
IN = json.loads((OUT / "inputs.json").read_text())
S2 = Path(IN["R"]) / IN["b10s2_dir"]
POSE = json.loads((OUT / "pose.json").read_text())
DT = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def verts(p):
    n = int(np.fromfile(p, dtype="<u4", count=1, offset=80)[0])
    return np.fromfile(p, dtype=DT, offset=84, count=n)["v"].reshape(-1, 3).astype(float)


def kabsch(a, b):
    ca, cb = a.mean(0), b.mean(0)
    U, _, Vt = np.linalg.svd((a - ca).T @ (b - cb))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    Rm = Vt.T @ np.diag([1, 1, d]) @ U.T
    T = np.eye(4); T[:3, :3] = Rm; T[:3, 3] = cb - Rm @ ca
    return T, float(np.abs(a @ Rm.T + T[:3, 3] - b).max())


body = verts(S2 / "stand-body.stl")
rep = {}
for nm in ("stand-print.stl", "stand-world.stl"):
    other = verts(S2 / nm)
    T, res = kabsch(body, other)
    rep[nm] = dict(facets=len(other) // 3, same_facet_count=len(other) == len(body), max_residual_mm=res,
                   pitch_deg=round(float(np.degrees(np.arctan2(T[0, 2], T[0, 0]))), 4), T=T.tolist())
Tw = np.array(POSE["T_stand"])
rep["pose_T_stand_vs_fit_maxdiff"] = float(np.abs(Tw - np.array(rep["stand-world.stl"]["T"])).max())
rep["ok"] = all(v["same_facet_count"] and v["max_residual_mm"] < 1e-3 for k, v in rep.items() if k.endswith(".stl")) \
    and rep["pose_T_stand_vs_fit_maxdiff"] < 1e-6
(OUT / "stand-check.json").write_text(json.dumps(rep, indent=1))
for k, v in rep.items():
    if k.endswith(".stl"):
        print("stand-body -> %s: facets %d, rigid fit residual %.2e mm, pitch %.4f" % (k, v["facets"], v["max_residual_mm"], v["pitch_deg"]))
print("pose.json T_stand vs fit max diff %.2e -> %s" % (rep["pose_T_stand_vs_fit_maxdiff"], "PASS" if rep["ok"] else "FAIL"))
