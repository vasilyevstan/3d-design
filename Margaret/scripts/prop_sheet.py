"""Propeller sheet: three close-ups of the fitted unit plus the unit as printed and in half section.
usage: python3 prop_sheet.py <closeup dir> <unit dir> <out.png>"""
import sys
from PIL import Image, ImageDraw, ImageFont
cdir, udir, out = sys.argv[1:4]
tiles = [(f"{cdir}/prop_side.png", "Side: strut, hub 0.2 mm off the boss"),
         (f"{cdir}/prop_q.png", "Three-quarter: head in its counterbore"),
         (f"{cdir}/prop_aft.png", "From aft"),
         (f"{udir}/unit_printed.png", "One-piece unit as printed (pin orange)"),
         (f"{udir}/unit_section.png", "Half section: 0.30-0.40 mm running gaps")]
W, H, PAD, LAB = 600, 450, 12, 34
try:
    font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
    big = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 30)
except OSError:
    font = big = ImageFont.load_default()
sheet = Image.new("RGB", (3*W + 4*PAD, 60 + 2*(H + LAB) + 3*PAD), "white")
d = ImageDraw.Draw(sheet)
d.text((PAD, 14), "Margaret - one-piece print-in-place propeller (plate 5, black)", fill="black", font=big)
for i, (p, lab) in enumerate(tiles):
    im = Image.open(p).convert("RGB")
    im.thumbnail((W, H))
    r, c = divmod(i, 3)
    if r == 1:
        c += 0.5
    x, y = int(PAD + c*(W + PAD)), 60 + PAD + r*(H + LAB + PAD)
    sheet.paste(im, (x + (W - im.width)//2, y + (H - im.height)//2))
    d.text((x, y + H + 4), lab, fill="black", font=font)
sheet.save(out)
print("SHEET", out, sheet.size)
