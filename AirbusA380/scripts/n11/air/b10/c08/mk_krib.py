"""G-DIFF v2 control K-RIB (lead C08 ruling): s3a with the peg ribs offset +0.02 outward (socket frame, rib windows |x-xc| <= 0.70,
rib faces beyond the non-rib peg half-width, peg z range). STL transform of s3a/build/stand-world.stl; print = world + BED_C."""
import sys, json, hashlib, shutil, numpy as np, trimesh
from pathlib import Path
sys.path.insert(0, "src"); from g2_common import b2w, w2b, PITCH, PITCH_SOCK
S = Path("s3a/build"); O = Path("c08/k-rib"); B10 = json.loads((S/"build.json").read_text()); HMW = B10["HM"]
B9 = json.loads((Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear/g2/b9/s1")/"build.json").read_text()); HM = B9["HM"]
RIBS = [tuple(r) for r in B9["b9"]["ribs"]]
W = trimesh.load(S/"stand-world.stl", process=False); Pp = trimesh.load(S/"stand-print.stl", process=False)
BED = Pp.bounds[0] - W.bounds[0]; assert np.allclose(Pp.bounds[1] - W.bounds[1], BED, atol=1e-5)
v = np.asarray(W.vertices, float); s = b2w(w2b(v, HMW, PITCH), HM, PITCH_SOCK)
NR = 5.355/2   # PEG-FIT non-rib deposited half-width (s3a gate line)
ztop, zlo = B9.get("peg_top_z", 34.81), 24.0
mv = np.zeros(len(v), bool)
for side, xc in RIBS:
    k = (np.abs(s[:, 0]-xc) <= 0.70) & (side*s[:, 1] > NR - 0.05) & (side*s[:, 1] < 5.728/2 + 0.05) & (np.abs(s[:, 0]) < 5.6) & (s[:, 2] >= zlo) & (s[:, 2] <= ztop + 0.01)
    s[k, 1] += side*0.02; mv |= k; print("rib %+d@%+.2f: %d vertices moved +0.02" % (side, xc, k.sum()))
v2 = b2w(w2b(s, HM, PITCH_SOCK), HMW, PITCH)
print("unmoved vertices round-trip err %.2e" % np.abs(v2[~mv] - v[~mv]).max())
v2[~mv] = v[~mv]
m = trimesh.Trimesh(v2, W.faces, process=False); m.export(O/"stand-world.stl"); trimesh.Trimesh(v2 + BED, W.faces, process=False).export(O/"stand-print.stl")
for f in ("build.json", "plates.json", "ctl-peg-print.stl", "f1.json", "f2.json", "f3.json", "machine.json", "process.json", "belly.npz", "belly-dep.npz", "stand-body.stl"):
    if (S/f).exists(): shutil.copy(S/f, O/f)
print("watertight", m.is_watertight, "vol %.3f (s3a %.3f)" % (m.volume, W.volume), "sha", hashlib.sha256(open(O/"stand-print.stl", "rb").read()).hexdigest()[:16])
