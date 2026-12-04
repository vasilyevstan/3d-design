"""Close-up pair: the same fractional box cut from the real photo and from the matched model render, stacked.

usage: python3 crop_match.py <render.png> <photo.png> <x0> <y0> <x1> <y1> <out.png> [width=1400]
The box is in pixels of the render (the photo is resized to the render first, as pair_sheet.py does), so the two crops
show the same part of the car on the same grid. Prints both source sizes so a differing aspect ratio is visible.
Optional env RULER=<step>: draw a labelled line every <step> render pixels in both halves (horizontal lines are labelled
with the render y, vertical lines with the render x), so a reader can compare heights and positions on the same numbers.
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

render, photo, out = sys.argv[1], sys.argv[2], sys.argv[7]
x0, y0, x1, y1 = (int(v) for v in sys.argv[3:7])
W = int(sys.argv[8]) if len(sys.argv) > 8 else 1400
RULER = int(os.environ.get("RULER", "0"))

model = Image.open(render).convert("RGB")
real = Image.open(photo).convert("RGB")
print("render", model.size, "photo", real.size, "aspect render/photo", round(model.width / model.height / (real.width / real.height), 3))
real = real.resize(model.size, Image.LANCZOS)
H = round((y1 - y0) * W / (x1 - x0))
tiles = [im.crop((x0, y0, x1, y1)).resize((W, H), Image.LANCZOS) for im in (real, model)]
try:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 26)
except OSError:
    font = ImageFont.load_default()
sheet = Image.new("RGB", (W, H * 2 + 8), (20, 20, 20))
for i, (tile, text) in enumerate(zip(tiles, ("REAL PHOTO (close-up)", "MODEL (same box)"))):
    d = ImageDraw.Draw(tile)
    if RULER:
        k = W / (x1 - x0)
        small = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 15) if font != ImageFont.load_default() else font
        for ry in range(-(-y0 // RULER) * RULER, y1, RULER):
            py = round((ry - y0) * k)
            d.line([(0, py), (W, py)], fill=(255, 60, 60) if ry % (RULER * 2) == 0 else (60, 200, 255), width=1)
            d.text((W - 44, py - 16), str(ry), fill=(255, 255, 0), font=small)
        for rx in range(-(-x0 // RULER) * RULER, x1, RULER):
            px = round((rx - x0) * k)
            d.line([(px, 0), (px, H)], fill=(255, 60, 60) if rx % (RULER * 2) == 0 else (60, 200, 255), width=1)
            d.text((px + 3, H - 18), str(rx), fill=(255, 255, 0), font=small)
    box = d.textbbox((0, 0), text, font=font)
    d.rectangle((0, 0, box[2] + 16, box[3] + 12), fill=(0, 0, 0))
    d.text((8, 4), text, fill=(255, 235, 0), font=font)
    sheet.paste(tile, (0, i * (H + 8)))
sheet.save(out)
print(out, sheet.size)
