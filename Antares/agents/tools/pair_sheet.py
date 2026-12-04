"""Side-by-side sheets: a real photograph next to the model rendered from the same viewpoint.

usage: python3 pair_sheet.py <views.json> <render_dir> <out_dir> [clip=0.5] [height=760]
Each view needs "name" (render file <name>_c<clip>.png) and "ref" (a file in $ANTARES_REFS, default refs/ next to this
script; the real photographs stay outside the repository). Optional "crop": [x0, y0, x1, y1] in
reference pixels, applied to the photograph only, to put a detail of the photograph next to a close-up render.
"""
import json
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REFS = Path(os.environ.get("ANTARES_REFS", HERE / "refs"))
views = json.loads(Path(sys.argv[1]).read_text())
rd, out = Path(sys.argv[2]), Path(sys.argv[3])
clip = sys.argv[4] if len(sys.argv) > 4 else "0.5"
H = int(sys.argv[5]) if len(sys.argv) > 5 else 760
STACK = os.environ.get("PAIR_STACK")  # "1": real photo above the model, each at most 1500 px wide
out.mkdir(parents=True, exist_ok=True)


def tag(im, text):
    try:
        f = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 26 if STACK else 11)
    except OSError:
        f = ImageFont.load_default()
    d = ImageDraw.Draw(im)
    box = d.textbbox((0, 0), text, font=f)
    d.rectangle((0, 0, box[2] + 16, box[3] + 12), fill=(0, 0, 0))
    d.text((8, 4), text, fill=(255, 235, 0), font=f)
    return im


for v in views:
    if "ref" not in v:
        continue
    real = Image.open(REFS / v["ref"]).convert("RGB")
    if "crop" in v:
        real = real.crop(tuple(v["crop"]))
    model = Image.open(rd / f"{v['name']}_c{clip}.png").convert("RGB")
    if STACK:
        W = min(1500, model.width)
        real = real.resize((W, round(real.height * W / real.width)), Image.LANCZOS)
        model = model.resize((W, round(model.height * W / model.width)), Image.LANCZOS)
        sheet = Image.new("RGB", (W, real.height + model.height + 8), (20, 20, 20))
        sheet.paste(tag(real, "REAL PHOTO"), (0, 0))
        sheet.paste(tag(model, "MODEL"), (0, real.height + 8))
    else:
        real = real.resize((round(real.width * H / real.height), H), Image.LANCZOS)
        model = model.resize((round(model.width * H / model.height), H), Image.LANCZOS)
        sheet = Image.new("RGB", (real.width + model.width + 8, H), (20, 20, 20))
        sheet.paste(tag(real, "REAL PHOTO"), (0, 0))
        sheet.paste(tag(model, "MODEL"), (real.width + 8, 0))
    path = out / f"{v['name']}_pair.png"
    sheet.save(path)
    print(path, sheet.size)
