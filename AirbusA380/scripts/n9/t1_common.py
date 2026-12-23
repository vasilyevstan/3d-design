"""T1 tail builder common helpers: STL io, body frame, N6 inputs."""
import numpy as np, math, hashlib
from pathlib import Path
REPO = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380")
N6STL = REPO/"stl"
T1 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1")
NAMES = ["Fuselage-1", "Fuselage-2", "Fuselage-3", "Fuselage-4"]
c, s = math.cos(-math.pi/4), math.sin(-math.pi/4)
RZ = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])      # bed -> body rotation (-45 deg about z)

def read_stl(p):
    b = Path(p).read_bytes(); n = int.from_bytes(b[80:84], "little")
    a = np.frombuffer(b, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return a["v"].copy()            # (n,3,3) float32

def write_stl(p, tri):
    tri = np.asarray(tri, np.float32); n = len(tri)
    a = np.zeros(n, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    a["v"] = tri
    nr = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]).astype(np.float64)
    l = np.linalg.norm(nr, axis=1); l[l == 0] = 1; a["n"] = (nr/l[:, None]).astype(np.float32)
    Path(p).write_bytes(b"MERIDIAN380 N7 T1".ljust(80, b" ")+n.to_bytes(4, "little")+a.tobytes())

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
