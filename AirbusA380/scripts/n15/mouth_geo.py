"""N15 F8 helper: the N12 P1F white around the forward spar mouths, body frame, clipped (saved as STL for the pad build and readers).
usage: mouth_geo.py IN.3mf OUTDIR"""
import sys, re, zipfile, json, numpy as np, trimesh, manifold3d as M
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.argv = sys.argv[:1] + sys.argv[1:]
import p1f_mouths as PM
src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
X = zipfile.ZipFile(src).read("3D/Objects/object_1.model").decode()
b = re.search(r'<object id="1"[^>]*>(.*?)</object>', X, re.S).group(1)
V = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b), float)
F = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
Vb = (V + PM.C - PM.OFF) @ PM.RB.T
W = M.Manifold(M.Mesh64(vert_properties=Vb, tri_verts=F.astype(np.uint64)))
print("white status", W.status(), "vol", W.volume())
for side, s in (("R", 1), ("L", -1)):
    clip = M.Manifold.cube([16, 14, 10]).translate([115.5, (10 if s > 0 else -24), 14.5])
    c = W ^ clip; m = c.to_mesh64()
    t = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)); t.export(out / ("white-%s.stl" % side))
    print(side, "clip vol", c.volume(), "bounds", np.round(t.bounds, 3).tolist())
