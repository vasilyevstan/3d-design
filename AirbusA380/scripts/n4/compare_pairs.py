"""Before/after pairs kit-10c (scene-13c cameras, re-rendered with the N4 scene script) -> kit-11 (scene-14), same cameras.
usage: compare_pairs.py BEFORE_SCENE AFTER_SCENE OUT_DIR
Prints, per view, the changed-pixel count and bounding box (|RGB diff| > 24) so the change can be located."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

VIEWS = ("cockpit-front", "cockpit-side", "cockpit", "gear-nose", "side", "front", "q34-low", "liftoff")
b, a, out = (Path(x) for x in sys.argv[1:4])
out.mkdir(parents=True, exist_ok=False)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 34)
except OSError:
    font = ImageFont.load_default()
for v in VIEWS:
    for mode in ("grey", "ams"):
        ib = Image.open(b/"views"/f"{v}-{mode}.png").convert("RGB")
        ia = Image.open(a/"views"/f"{v}-{mode}.png").convert("RGB")
        assert ib.size == ia.size, v
        w, h = ib.size
        c = Image.new("RGB", (2*w+20, h+50), "white")
        c.paste(ib, (0, 50)); c.paste(ia, (w+20, 50))
        d = ImageDraw.Draw(c)
        d.text((12, 8), f"BEFORE kit-10c (published)  {v} {mode}", fill="black", font=font)
        d.text((w+32, 8), f"AFTER kit-11 (N4: cockpit 6 panes, nose leg v7)  {v} {mode}", fill="black", font=font)
        c.save(out/f"{v}-{mode}-before-after.png")
        diff = np.abs(np.asarray(ib).astype(int)-np.asarray(ia).astype(int)).max(2) > 24
        ys, xs = np.nonzero(diff)
        box = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None
        print(f"PAIR {v}-{mode}: changed px {int(diff.sum())} bbox {box} ({w}x{h})", flush=True)
