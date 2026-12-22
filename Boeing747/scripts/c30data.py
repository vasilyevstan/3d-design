"""C30 Z8: write RUN/data/{geometry,mass,times,layout,paths}.json from the shipped run's slice/gate outputs.
usage: python c30data.py RUN TAG"""
import hashlib, json, sys
from pathlib import Path
run, tag = Path(sys.argv[1]), sys.argv[2]
_ALIAS = {f"g9_{tag}.json": "gates/g9.json"}
def _find(f):
    for c in (run / f, run / "gates" / f, run / _ALIAS.get(f, f)):
        if c.exists():
            return c
    raise FileNotFoundError(f)
J = lambda f: json.loads(_find(f).read_text())
sl, g11, cg = J(f"slice_c30_{tag}.json"), J(f"Boeing747_{tag}_g11.json"), J(f"cg_{tag}.json")
d = run / "data"; d.mkdir(exist_ok=True)
pack = run / f"Boeing747_{tag}.gcode.3mf"
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
W = lambda n, o: (d / n).write_text(json.dumps(o, indent=1, default=str))
W("geometry.json", J("geometry.json") | {"scale": "1:200", "S_from_C29": 1.766575, "stl_sha256": {p.name: sha(p) for p in sorted((run / "stl").glob("*.stl"))}})
W("mass.json", {"cg": cg["cg"], "mass": cg["mass"], "flush_into_infill": cg["flush_into_infill"], "g8": J("g8.json")})
W("times.json", {"costs": sl["costs"], "g11": g11["g11"], "plates": g11["plates"], "breaches": g11["breaches"]})
W("layout.json", {"layout": sl["layout"], "gear": sl["gear"], "process": sl["process"], "cg_mod": sl["cg_mod"], "wing_set": sl.get("wing_set"), "p2_profile": sl["p2_profile"], "argv": sl["argv"]})
W("paths.json", {"g11b": g11["g11b"], "g11b_rows": g11["g11b_rows"], "kitseam": J(f"kitseam_{tag}.json"), "g9": J(f"g9_{tag}.json"), "islands_p3": J(f"islands_p3_{tag}.json"),
                 "g10": json.loads(next(c for c in (run / "views/g10.json", run / "g10/views/g10.json", run / "g10/g10.json") if c.exists()).read_text()), "pack": {"file": pack.name, "sha256": sha(pack)}})
print("DATA", sorted(p.name for p in d.iterdir()), "pack sha256", sha(pack))
