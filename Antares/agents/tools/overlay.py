"""Draw the model's outline (and window openings) over a real photo so shape differences can be measured.

same-frame (fitted camera, render = photo size x N):
  overlay.py same <photo> <alpha_render> <out.png>
side (align by the two wheel hubs; rulers in model mm):
  overlay.py side <photo> <alpha_render> <out.png> <photo_fw x,y> <photo_rw x,y> <render_fw x,y> <render_rw x,y> <wheelbase_mm> <front_hub_x_mm> <hub_z_mm> [ghost.png]
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_dilation, binary_erosion

CYAN = (0, 235, 255)


def font(n):
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        try:
            return ImageFont.truetype(p, n)
        except OSError:
            pass
    return ImageFont.load_default()


def edge_of(mask, t):
    e = mask & ~binary_erosion(mask)
    return binary_dilation(e, iterations=t) if t else e


def paint(img, edge, rgb):
    a = np.asarray(img).copy()
    a[edge] = rgb
    return Image.fromarray(a)


def shifted(arr, tx, ty, size):
    """Place arr (h,w[,c]) into a zero canvas of size (w,h) at offset (tx,ty), clipping."""
    w, h = size
    out = np.zeros((h, w) + arr.shape[2:], arr.dtype)
    sx0, sy0 = max(0, -tx), max(0, -ty)
    dx0, dy0 = max(0, tx), max(0, ty)
    cw, ch = min(arr.shape[1] - sx0, w - dx0), min(arr.shape[0] - sy0, h - dy0)
    if cw > 0 and ch > 0:
        out[dy0:dy0 + ch, dx0:dx0 + cw] = arr[sy0:sy0 + ch, sx0:sx0 + cw]
    return out


mode, photo_p, alpha_p, out_p = sys.argv[1:5]
photo = Image.open(photo_p).convert("RGB")
al = np.asarray(Image.open(alpha_p).convert("RGBA"))
if mode == "same":
    base = photo.resize((al.shape[1], al.shape[0]), Image.LANCZOS)
    paint(base, edge_of(al[:, :, 3] > 127, 1), CYAN).save(out_p)
    print("OVERLAY", out_p, base.size)
    sys.exit(0)

pfw, prw, rfw, rrw = [tuple(float(t) for t in s.split(",")) for s in sys.argv[5:9]]
wb_mm, x0_mm, z0_mm = (float(s) for s in sys.argv[9:12])
k = (rrw[0] - rfw[0]) / (prw[0] - pfw[0])  # render px per photo px
base = photo.resize((round(photo.width * k), round(photo.height * k)), Image.LANCZOS)
tx, ty = round(pfw[0] * k - rfw[0]), round(pfw[1] * k - rfw[1])
mask = shifted(al[:, :, 3] > 127, tx, ty, base.size)
rgba = shifted(al, tx, ty, base.size)
mmpp = wb_mm / (rrw[0] - rfw[0])  # model mm per canvas px
hx, hy = pfw[0] * k, pfw[1] * k
gy = hy + z0_mm / mmpp  # ground line

if len(sys.argv) > 12:
    g = base.convert("RGBA")
    layer = Image.fromarray(rgba)
    la = np.asarray(layer).copy()
    la[:, :, 3] = (la[:, :, 3] * 0.55).astype(np.uint8)
    g.alpha_composite(Image.fromarray(la))
    g.convert("RGB").save(sys.argv[12])

img = paint(base, edge_of(mask, 1), CYAN).convert("RGBA")
ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
f = font(max(14, img.width // 110))
W, H = img.size
for xm in range(-80, 90, 10):
    cx = hx + (xm - x0_mm) / mmpp
    if 0 <= cx < W:
        d.line([(cx, 0), (cx, H)], fill=(255, 255, 255, 70 if xm % 50 else 130), width=1)
        d.text((cx + 3, H - 3 - f.size * 1.2), f"x{xm}", fill=(255, 255, 0, 255), font=f)
for zm in range(0, 60, 5):
    cy = gy - zm / mmpp
    if 0 <= cy < H:
        d.line([(0, cy), (W, cy)], fill=(255, 255, 255, 70 if zm % 10 else 130), width=1)
        if zm % 10 == 0:
            d.text((3, cy - f.size * 1.2), f"z{zm}", fill=(255, 255, 0, 255), font=f)
for px, py in ((pfw[0] * k, pfw[1] * k), (prw[0] * k, prw[1] * k)):
    d.line([(px - 14, py), (px + 14, py)], fill=(255, 0, 0, 255), width=2)
    d.line([(px, py - 14), (px, py + 14)], fill=(255, 0, 0, 255), width=2)
img.alpha_composite(ov)
img.convert("RGB").save(out_p)
print("OVERLAY", out_p, img.size, "mm per px", round(mmpp, 4), "shift", tx, ty)
