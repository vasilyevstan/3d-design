"""Lay out c31z9views.py --window-pair renders. No drawing over the renders."""
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

src, dest = map(Path, sys.argv[1:])
font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 29)
labels = (("before", "Before  /  C31b"), ("after", "After  /  C31c"))
rows = []
for view, title in (("crop", "Forward doors"), ("side", "Port profile")):
    for tag, label in labels:
        with Image.open(src / f"{tag}-{view}-MATERIAL.png") as im:
            rows.append((f"{title}     /     {label}     /     print colours", im.convert("RGB")))
for view in ("crop", "side"):
    with Image.open(src / f"before-{view}-SINGLE.png") as a, Image.open(src / f"after-{view}-SINGLE.png") as b:
        assert a.size == b.size
        pair = Image.new("RGB", (a.width, a.height // 2))
        for i, im in enumerate((a, b)):
            pair.paste(im.resize((pair.width // 2, pair.height), Image.Resampling.LANCZOS), (i * pair.width // 2, 0))
        rows.append(("Plain grey: flush surfaces     /     C31b left, C31c right", pair))
sheet = Image.new("RGB", (rows[0][1].width, sum(im.height + 54 for _, im in rows)), "#15242f")
draw = ImageDraw.Draw(sheet)
y = 0
for title, im in rows:
    assert im.width == sheet.width
    draw.text((20, y + 9), title, font=font, fill="white")
    sheet.paste(im, (0, y + 54))
    y += 54 + im.height
sheet.save(dest)
