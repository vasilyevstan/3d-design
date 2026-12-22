"""F2 pairs: before (re-render of published 93d92b5 geometry) | after (N5 frozen), same camera, table hidden.
    n5_f2pair.py DIR   (DIR/before/*.png, DIR/after/*.png -> DIR/<cam>-<mode>-before-after-table-hidden.png)"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

d = Path(sys.argv[1])
try:
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
except Exception:
    font = ImageFont.load_default()
for b in sorted((d/"before").glob("*.png")):
    a = d/"after"/b.name
    A, Bm = Image.open(b).convert("RGB"), Image.open(a).convert("RGB")
    assert A.size == Bm.size, (A.size, Bm.size)
    w, h = A.size
    out = Image.new("RGB", (2*w+16, h+40), "white")
    out.paste(A, (0, 40)); out.paste(Bm, (w+16, 40))
    dr = ImageDraw.Draw(out)
    dr.text((10, 6), "BEFORE: re-render of published 93d92b5 geometry, table hidden  " + b.stem, fill="black", font=font)
    dr.text((w+26, 6), "AFTER: N5 frozen (scene sc2: g8 legs, tucked N-doors), same camera x K, table hidden  " + b.stem, fill="black", font=font)
    f = d/f"{b.stem}-before-after-table-hidden.png"
    out.save(f)
    print("F2 pair", f)
