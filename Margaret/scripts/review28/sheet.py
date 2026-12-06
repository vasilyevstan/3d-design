import sys
from PIL import Image, ImageDraw, ImageFont
B, A, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
views = sys.argv[4].split(",")
W = 600
f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 26)
rows = []
for v in views:
    a, b = (Image.open(f"{d}/{v}.png").convert("RGB") for d in (B, A))
    h = int(a.height * W / a.width)
    rows.append((v, a.resize((W, h)), b.resize((W, h))))
H = sum(r[1].height + 36 for r in rows) + 40
s = Image.new("RGB", (2 * W + 10, H), "white"); d = ImageDraw.Draw(s)
d.text((10, 6), "BEFORE (v7v)", fill="black", font=f); d.text((W + 20, 6), "AFTER (v7w)", fill="black", font=f)
y = 40
for v, a, b in rows:
    d.text((10, y), v, fill=(80, 80, 80), font=f); y += 32
    s.paste(a, (0, y)); s.paste(b, (W + 10, y)); y += a.height + 4
s.save(OUT)
