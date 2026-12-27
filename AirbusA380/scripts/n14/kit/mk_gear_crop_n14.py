"""N12 | N14 owner-camera (A6) gear crop at 2.5x: main and nose boxes = union of both projected gear bboxes + 8 px, cut from the 250 % board
renders (R14/blend/run2/board, the same renders as the owner board). usage: python3 mk_gear_crop_n14.py OUT.png"""
import json, sys
from PIL import Image, ImageDraw, ImageFont
B = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n14/blend/run2/board/"
V = {t: json.load(open(B + "views_%s.json" % t))["views"]["A6"] for t in ("N12", "N14")}
F = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22)
im = {t: Image.open(V[t]["png"]).convert("RGB") for t in V}
cells = []
for g in ("main", "nose"):
    a, b = V["N12"]["gear_px"][g], V["N14"]["gear_px"][g]; s = V["N12"]["scale"]
    bx = [int((min(a[0], b[0]) - 8) * s), int((min(a[1], b[1]) - 8) * s), int((max(a[2], b[2]) + 8) * s), int((max(a[3], b[3]) + 8) * s)]
    for t in ("N12", "N14"):
        c = im[t].crop(bx); h = Image.new("RGB", (c.size[0], c.size[1] + 34), "white"); h.paste(c, (0, 34))
        ImageDraw.Draw(h).text((6, 5), "%s %s A6 2.5x" % (t, g), fill="black", font=F); cells.append(h)
W = max(cells[0].size[0] + cells[1].size[0], cells[2].size[0] + cells[3].size[0]) + 24
H = max(cells[0].size[1], cells[1].size[1]) + max(cells[2].size[1], cells[3].size[1]) + 24
o = Image.new("RGB", (W, H), (200, 200, 200)); y = 8
for i in (0, 2):
    o.paste(cells[i], (8, y)); o.paste(cells[i + 1], (16 + cells[i].size[0], y)); y += max(cells[i].size[1], cells[i + 1].size[1]) + 8
o.save(sys.argv[1], optimize=True); print("CROP", sys.argv[1], o.size)
