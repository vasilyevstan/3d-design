import sys, json
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import numpy as np, manifold3d as md
from c2_geometry import read, array_mesh
src = Path(sys.argv[1]); g = read(src/"one-piece.json")
S = {k: array_mesh(r["native64"][0]) for k, r in g["slots"].items()}
U = md.Manifold.batch_boolean(list(S.values()), md.OpType.Add)
for k, m in list(S.items())+[("union", U)]:
    v = np.array([c.volume() for c in m.decompose()])
    v = v[v > 0]
    print(k, "n", len(v), "<1e-3", int((v < 1e-3).sum()), "<0.01", int((v < .01).sum()), "largest", np.round(np.sort(v)[-4:], 3), flush=True)
