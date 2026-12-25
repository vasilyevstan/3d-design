"""N12: deposited-hang gear dir for the stand gates = the gear builder's e1/prod (symlinks) with the __hang__ STLs replaced by the
handoff's seat-solved hung meshes (hung-bogies-body.npz <hand>_<A|B>_<tyre|alloy>_hang, seat throw included; KEY may be hang_p05 /
hang_m05). usage: mk_gear_dep.py PROD HANDOFF OUT [KEY]"""
import sys, os, json, hashlib
from pathlib import Path
import numpy as np, trimesh
prod, ho, out = (Path(a).resolve() for a in sys.argv[1:4]); key = sys.argv[4] if len(sys.argv) > 4 else "hang"
(out / "stl/body").mkdir(parents=True, exist_ok=True)
Z = np.load(ho / "hung-bogies-body.npz"); rec = {}
for p in sorted((prod / "stl/body").glob("*.stl")):
    nm, pose, col = p.stem.split("__")
    dst = out / "stl/body" / p.name
    if pose == "hang":
        hand, half = nm.split("-bogie-"); part = "tyre" if col == "charcoal" else "alloy"
        tb = trimesh.load(prod / "stl/body" / ("%s__table__%s.stl" % (nm, col)), process=False)
        V0 = Z["%s_%s_%s_table" % (hand, half, part)]; F = Z["%s_%s_%s_faces" % (hand, half, part)]
        m = trimesh.Trimesh(Z["%s_%s_%s_%s" % (hand, half, part, key)].astype(float), F, process=False); m.export(dst)
        rec[p.name] = dict(key=key, table_match=float(np.abs(np.sort(np.asarray(tb.vertices), 0) - np.sort(V0.astype(float), 0)).max()), zmin=float(m.vertices[:, 2].min()))
    elif not dst.exists(): os.symlink(p, dst)
for f in ("deposits.pkl", "sliced.3mf", "parts.json", "masses.json", "plates.json"):
    if (prod / f).exists() and not (out / f).exists(): os.symlink(prod / f, out / f)
json.dump(dict(prod=str(prod), handoff=str(ho), npz_sha=hashlib.sha256((ho / "hung-bogies-body.npz").read_bytes()).hexdigest(), files=rec), open(out / "dep.json", "w"), indent=1)
print("DEP gear %s (%s): %d hang STLs; table-vs-npz max sorted diff %.2e" % (out, key, len(rec), max(v["table_match"] for v in rec.values())))
