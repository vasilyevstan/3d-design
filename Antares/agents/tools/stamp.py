"""Copy images with a random 4-character code burnt into the bottom-left corner, under neutral shuffled file names.

Usage: python3 stamp.py <out_dir> <key.json> name=path [name=path ...]
Writes <out_dir>/cal_01.png ... (shuffled, so the number says nothing about the content) and <key.json> mapping
file -> {code, name, source}. A reviewer can only report the code by opening the image, which is the receipt.
The key stays with the builder; reviewers only get <out_dir>.
"""
import json
import os
import random
import string
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CODE_CHARS = "ACDGHKMNPRTUVWXYZ234679"


def font(size):
    for path in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def code(rng, used):
    while True:
        c = "".join(rng.choice(CODE_CHARS) for _ in range(4))
        if c not in used:
            used.add(c)
            return c


def stamp(src, dst, label):
    im = Image.open(src).convert("RGB")
    size = max(30, im.height // 22)
    f = font(size)
    d = ImageDraw.Draw(im)
    box = d.textbbox((0, 0), label, font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    pad = size // 3
    x0, y0 = pad, im.height - h - 3 * pad
    d.rectangle((x0 - pad, y0 - pad, x0 + w + pad, y0 + h + pad * 2), fill=(0, 0, 0))
    d.text((x0, y0 - box[1]), label, fill=(255, 255, 255), font=f)
    im.save(dst)


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    key_path = Path(sys.argv[2])
    pairs = [a.split("=", 1) for a in sys.argv[3:]]
    rng = random.Random()
    keep = os.environ.get("STAMP_KEEP")  # "1": keep the given names and order instead of shuffled neutral names
    if not keep:
        rng.shuffle(pairs)
    used = set()
    key = {}
    for i, (name, path) in enumerate(pairs, 1):
        c = code(rng, used)
        fname = f"{name}.png" if keep else f"{os.environ.get('STAMP_PREFIX', 'cal')}_{i:02d}.png"
        stamp(path, out / fname, c)
        key[fname] = {"code": c, "name": name, "source": path}
    key_path.write_text(json.dumps(key, indent=2))
    for f, v in key.items():
        print(f, v["code"], v["name"])
