"""N15 A19 V01 figure: c994 | A19 at the 4 present-cams.json close cameras (W/B side + oblique), plus |diff| x4.
Also proves the cameras match: the c994 render here vs the run6 close-*-n15.png (same gear-dep, same camera) pixel compare.
usage: fig_v01.py RENDER_DIR RUN6_PRESENT_DIR OUT_PNG"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

R, P6, OUTP = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
rows = []
for u in ("W", "B"):
    for v in ("side", "oblique"):
        nm = "close-%s-%s" % (u, v)
        a = np.asarray(Image.open(R / (nm + "-c994.png")).convert("RGB")).astype(int)
        b = np.asarray(Image.open(R / (nm + "-n15.png")).convert("RGB")).astype(int)
        o = np.asarray(Image.open(P6 / (nm + "-n15.png")).convert("RGB")).astype(int)
        dm = np.abs(a - o).max(axis=2)
        print("CAM-MATCH %-16s c994 render vs run6 %s-n15.png: %d px differ (> 0), %d px > 8, max %d" % (nm, nm, (dm > 0).sum(), (dm > 8).sum(), dm.max()))
        d = np.abs(a - b).max(axis=2)
        ys, xs = np.nonzero(d > 8)
        bb = (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else None
        print("V01-DIFF %-16s c994 vs A19: %d px > 8 (bbox %s)" % (nm, (d > 8).sum(), tuple(int(t) for t in bb) if bb else None))
        H, W = a.shape[:2]
        if bb:
            cx, cy = (bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2
            hw, hh = max(220, (bb[2] - bb[0]) // 2 + 80), max(160, (bb[3] - bb[1]) // 2 + 60)
        else:
            cx, cy, hw, hh = W // 2, H // 2, 350, 250
        x0, y0 = max(0, cx - hw), max(0, cy - hh); x1, y1 = min(W, cx + hw), min(H, cy + hh)
        ims = [Image.fromarray(a[y0:y1, x0:x1].astype(np.uint8)), Image.fromarray(b[y0:y1, x0:x1].astype(np.uint8)),
               Image.fromarray((255 - np.clip(d[y0:y1, x0:x1] * 4, 0, 255)).astype(np.uint8)).convert("RGB")]
        full = [Image.fromarray(a.astype(np.uint8)).resize((W // 4, H // 4)), Image.fromarray(b.astype(np.uint8)).resize((W // 4, H // 4))]
        rows.append((nm, ims, full, tuple(int(t) for t in (x0, y0, x1, y1))))
cw = max(sum(i.width for i in r[1]) for r in rows) + 40
fh = sum(max(i.height for i in r[1]) + 40 for r in rows) + 40
fig = Image.new("RGB", (cw, fh), (255, 255, 255)); dr = ImageDraw.Draw(fig); y = 10
dr.text((10, y), "N15 A19 V01: c994 (left) | A19 run_v01 (centre) | |diff| x4 (right); present-cams.json close cameras, crop shown in px", fill=(0, 0, 0)); y += 20
for nm, ims, full, crop in rows:
    dr.text((10, y), "%s  crop %s" % (nm, crop), fill=(0, 0, 0)); y += 16
    x = 10
    for i in ims:
        fig.paste(i, (x, y)); dr.rectangle((x - 1, y - 1, x + i.width, y + i.height), outline=(0, 0, 0)); x += i.width + 8
    y += max(i.height for i in ims) + 20
fig.save(OUTP)
print("FIG", OUTP, fig.size)
