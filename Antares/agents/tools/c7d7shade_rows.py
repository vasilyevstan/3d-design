"""dispute7 §3 shade rows: c6 | T4b and c6 | control on the rear door skin above z 24.99 design, kerf band excluded."""
import json, sys
from pathlib import Path
import numpy as np
from scipy import ndimage as nd
import matplotlib.image as mpimg

O = Path(sys.argv[1]); R = {}
g = lambda p: (mpimg.imread(p)[..., :3].astype(np.float64) * np.array([0.2126, 0.7152, 0.0722])).sum(-1) * 255.0
for view in ("photo-side", "R_raking"):
    info = json.loads((O / "c6/info.json").read_text())[view]
    m = None
    for t in ("c6", "t4b"):
        mm = (mpimg.imread(O / t / f"{view}-id.png")[..., 0] > 0.5) & np.load(O / t / f"{view}-proj.npy")
        m = mm if m is None else m & mm
    m = nd.binary_erosion(m, iterations=3)
    G6 = g(O / "c6" / f"{view}.png"); k = max(2, int(round(2 * info["px_per_mm"])))
    R[view] = {"door": info["door"], "mask_px": int(m.sum()), "px_per_mm": info["px_per_mm"], "window_px": k}
    for t in ("t4b", "ctl", "ctl2"):
        d = np.abs(g(O / t / f"{view}.png") - G6) * m
        num = nd.uniform_filter(d, k); den = nd.uniform_filter(m.astype(float), k)
        w = np.where(den >= 0.5, num / np.maximum(den, 1e-9), 0)
        i = np.unravel_index(np.argmax(w), w.shape)
        R[view][t] = {"mean": float(d.sum() / m.sum()), "max_2x2mm_window": float(w.max()), "at_px": [int(i[1]), int(i[0])],
                      "px_gt_2.5": int(((d > 2.5) & m).sum())}
json.dump(R, open(O / "shade.json", "w"), indent=1); print(json.dumps(R, indent=1))
