"""Rev 29 study: slice the one-piece hull alone, upright, with given object / modifier settings.
usage: python3 op_test.py <build dir> <work dir> '<object settings json>' ['<cavity modifier settings json>']
"""
import json, os, struct, subprocess, sys
import numpy as np

BD, W = sys.argv[1], sys.argv[2]
OBJ = json.loads(sys.argv[3])
MOD = json.loads(sys.argv[4]) if len(sys.argv) > 4 else None
F = os.path.dirname(os.path.abspath(__file__))
BS = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
os.makedirs(W, exist_ok=True)
HULL = [(os.environ.get("OP_BLUE", "Lower_blue"), 2), ("Lower_white", 1), ("Lower_ink", 3), ("Upper_white", 1), ("Upper_ink", 3),
        ("Window_ink", 3), ("Upper_teak", 4)] + [(n, f) for n, f in json.loads(os.environ.get("OP_EXTRA", "[]"))]


def load(p):
    b = open(p, "rb").read(); n = struct.unpack("<I", b[80:84])[0]
    return np.frombuffer(b[84:84+n*50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3, 3).astype(float)


def save(p, t):
    with open(p, "wb") as f:
        f.write(bytes(80)+struct.pack("<I", len(t)))
        for a, b, c in t:
            n = np.cross(b-a, c-a); L = np.linalg.norm(n); n = n/L if L else n
            f.write(struct.pack("<12fH", *n, *a, *b, *c, 0))


def box(x0, x1, y0, y1, z0, z1):
    v = np.array([(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)], float)
    q = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return np.array([(v[a], v[b], v[c]) for a, b, c, d in q]+[(v[a], v[c], v[d]) for a, b, c, d in q])


by_fil = {}
for n, f in HULL:
    by_fil.setdefault(f, []).append(load(os.path.join(BD, n+".stl")))
by_fil = {f: np.concatenate(t) for f, t in by_fil.items()}
pts = np.concatenate([t.reshape(-1, 3) for t in by_fil.values()])
lo, hi = pts.min(0), pts.max(0)
off = np.array([128.0-(lo[0]+hi[0])/2, 150.0-(lo[1]+hi[1])/2, -lo[2]])
st = json.load(open(os.path.join(BD, "stats.json")))
xs = st["x_scale"]; rx = st["rudder_x"]
fin_c = (-1.0-3.160)*xs
recipe = []
for f, t in sorted(by_fil.items()):
    p = os.path.join(W, "Hull-%d.stl" % f); save(p, t+off)
    recipe.append({"path": p, "count": 1, "filaments": [f], "assemble_index": [1]})
blk = [box(fin_c-9.41-0.6, fin_c+9.41+0.6, -2.4, 2.4, lo[2]-1, -6.0), box(rx-2.0, rx+2.0, -2.0, 2.0, lo[2]-1, 12.0)]
blk += [box(*b) for b in json.loads(os.environ.get("OP_BLOCK", "[]"))]
for k, b in enumerate(blk):
    p = os.path.join(W, "Hull-blk%d.stl" % k); save(p, b+off)
    recipe.append({"path": p, "count": 1, "filaments": [1], "assemble_index": [1], "subtype": "support_blocker"})
spec = {"1": {"name": "Hull", "extruder": 1, "settings": OBJ}}
if MOD is not None:
    spec["1"]["parts"] = {}
    for fil in (2, 1, 3):
        p = os.path.join(W, "Hull-mod%d.stl" % fil); save(p, load(os.path.join(BD, "_Cavity_%d.stl" % fil))+off)
        recipe.append({"path": p, "count": 1, "filaments": [fil], "assemble_index": [1], "subtype": "modifier_part"})
        spec["1"]["parts"]["Hull-mod%d.stl" % fil] = dict(MOD, extruder=str(fil))
json.dump({"plates": [{"plate_name": "hull", "need_arrange": False, "objects": recipe}]}, open(os.path.join(W, "plate.json"), "w"))
json.dump(spec, open(os.path.join(W, "objects.json"), "w"))
json.dump({"offset": off.tolist()}, open(os.path.join(W, "offset.json"), "w"))
env = dict(os.environ, MARGARET_WORK=W)
subprocess.run(["python3", os.path.join(F, "prepare_slice.py")], env=env, check=True, capture_output=True)
for f in ("op.3mf", "asm.3mf", "pat.3mf"):
    if os.path.exists(os.path.join(W, f)):
        os.remove(os.path.join(W, f))
subprocess.run([BS, "--load-settings", "machine.json;process.json", "--load-filaments", "f1.json;f2.json;f3.json;f4.json",
                "--load-assemble-list", "plate.json", "--arrange", "0", "--orient", "0", "--export-3mf", os.path.join(W, "asm.3mf")],
               cwd=W, capture_output=True)
r = subprocess.run(["python3", os.path.join(F, "patch3mf.py"), "asm.3mf", "pat.3mf", "objects.json"], cwd=W, capture_output=True, text=True)
print(r.stdout.strip(), r.stderr.strip())
subprocess.run([BS, "--slice", "0", "--export-3mf", os.path.join(W, "op.3mf"), os.path.join(W, "pat.3mf")], cwd=W,
               capture_output=True)
subprocess.run("rm -rf x && mkdir x && cd x && unzip -q ../op.3mf", shell=True, cwd=W, check=True)
mass = json.loads(subprocess.run(["python3", os.path.join(F, "gcode_mass.py"), os.path.join(W, "x")], capture_output=True, text=True).stdout)
times = subprocess.run(["python3", os.path.join(F, "plate_times.py"), os.path.join(W, "x")], capture_output=True, text=True).stdout
json.dump(mass, open(os.path.join(W, "mass.json"), "w"), indent=1)
print("MASS", json.dumps(mass)[:600])
print("TIMES", times.strip()[:400])
