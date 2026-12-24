"""B14-r9d view-4 check (gear from inputs.json gear_dir = r9/d prod): in the table pose (body frame, pitch 0) every tyre bottom sits on the floor (lowest tyre z)."""
import json
from pathlib import Path
import trimesh

IN = json.loads(Path(__file__).with_name("inputs.json").read_text())
G = Path(IN["R"]) / IN["gear_dir"]
rows = []
for f in sorted(G.glob("*.stl")):
    if not f.name.endswith("charcoal.stl") or not ("__table__" in f.name or f.name.startswith("N-wheel")):
        continue
    m = trimesh.load(f, force="mesh")
    for i, c in enumerate(sorted(m.split(only_watertight=False), key=lambda c: c.bounds[0][0])):
        rows.append((f.name, i, float(c.bounds[0][2]), float(c.bounds[0][0]), float(c.bounds[1][0])))
zf = min(r[2] for r in rows)
out = []
for n, i, z, x0, x1 in rows:
    out.append(dict(file=n, tyre=i, x=[round(x0, 2), round(x1, 2)], bottom_z=round(z, 3), above_floor_mm=round(z - zf, 3)))
    print("%-34s tyre %d x %7.2f..%7.2f bottom z %8.3f  above floor %.3f mm" % (n, i, x0, x1, z, z - zf))
gap = max(r[2] for r in rows) - zf
print("TYRES %d  floor z %.3f  max tyre gap %.3f mm  -> %s" % (len(rows), zf, gap, "ALL DOWN (<=0.15 mm)" if gap <= 0.15 else "NOT ALL DOWN"))
Path(__file__).with_name("table-tyres.json").write_text(json.dumps(dict(floor_z=zf, max_gap_mm=gap, tyres=out), indent=1))
