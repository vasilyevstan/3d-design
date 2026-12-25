"""F8-LIFT probe: C31 run76kit P3 meshes vs the surrogate plate-3 objects at the surrogate poses (rotation, bbox, surface diff)."""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c31m3f as X  # noqa: E402

ROOT = CP.C31_ROOT
SRC = ROOT / "review/challenger/run9-160/input.3mf"
PL = json.loads((ROOT / "review/challenger/run9-160/placement.json").read_text())
kit = Path(sys.argv[1])
geo = json.loads((kit / "geometry.json").read_text())
sur = X.bed_parts(SRC, 3)
rep = {}
for nm in ("Wing_L", "Wing_R", "Engine_L_In", "Engine_L_Out", "Engine_R_In", "Engine_R_Out"):
    RW = np.array(geo["rotations"][nm])[:3, :3]
    R = X.rz(PL[nm]["yaw"]) @ RW
    sv = np.vstack([v for v, _ in sur[nm].values()])
    new, t = X.c31_bed_parts(kit, nm, R, sv.min(0))
    nv = np.vstack([v for v, _ in new.values()])
    a = trimesh.Trimesh(sv, np.vstack([f + o for f, o in zip([f for _, f in sur[nm].values()],
                                                             np.cumsum([0] + [len(v) for v, _ in sur[nm].values()])[:-1])]), process=False)
    b = trimesh.Trimesh(nv, np.vstack([f + o for f, o in zip([f for _, f in new.values()],
                                                             np.cumsum([0] + [len(v) for v, _ in new.values()])[:-1])]), process=False)
    rs = np.random.default_rng(1)
    pa, _ = trimesh.sample.sample_surface(a, 20000, seed=1)
    pb, _ = trimesh.sample.sample_surface(b, 20000, seed=2)
    dab = np.abs(trimesh.proximity.signed_distance(b, pa))
    dba = np.abs(trimesh.proximity.signed_distance(a, pb))
    rep[nm] = dict(yaw=PL[nm]["yaw"], bbmax_diff=np.round(nv.max(0) - sv.max(0), 4).tolist(),
                   parts_sur=sorted(sur[nm]), slots_c31=sorted(new), vol_sur=round(a.volume, 2), vol_c31=round(b.volume, 2),
                   surf_p50=round(float(np.median(np.r_[dab, dba])), 4), surf_p99=round(float(np.percentile(np.r_[dab, dba], 99)), 4),
                   surf_max=round(float(max(dab.max(), dba.max())), 4))
    print(nm, json.dumps(rep[nm]), flush=True)
