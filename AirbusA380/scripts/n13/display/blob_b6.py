"""G-CLIP (iii) readout: per-mask differing px and largest connected blob (8-connectivity). PY blob_b6.py <dir> <tag>"""
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
D, T = sys.argv[1], sys.argv[2]
R = json.load(open("%s/%s-b5.json" % (D, T))); diff = np.load("%s/%s-diff.npy" % (D, T))
tot = 0; out = []
for rg in R["regions"]:
    m = np.flipud(np.array(Image.open("%s/%s-mask-%s.png" % (D, T, rg)))[:, :, 3] > 127)  # diff.npy is bottom-up (bpy pixels)
    x = diff & m; lab, n = ndimage.label(x, structure=np.ones((3, 3)))
    big = int(np.bincount(lab.ravel())[1:].max()) if n else 0
    tot += int(x.sum()); out.append("%s %d px (largest blob %d)" % (rg, int(x.sum()), big))
print("G-CLIP (iii) %s: %s | masked total %d -> %s" % (T, "; ".join(out), tot, "PASS" if tot <= 40 else "FAIL"))
