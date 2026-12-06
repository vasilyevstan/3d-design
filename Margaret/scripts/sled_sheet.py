"""Compose Margaret-transport.png from the sled renders.  Usage: python3 sled_sheet.py <render dir> <sled.json> <times.txt> <out>"""
import sys, json, re
from PIL import Image, ImageDraw, ImageFont
R, J, TT, OUT = sys.argv[1:5]
j = json.load(open(J)); t = open(TT).read()
g = re.search(r"total filament weight \[g\] : ([\d.]+)", t).group(1)
tm = re.search(r"total estimated time: ([^\n]+)", t).group(1)
def im(n, w):
    a = Image.open(f"{R}/{n}.png").convert("RGBA"); a = a.crop(a.getbbox())
    return a.resize((w, int(a.height*w/a.width)))
f = lambda s: ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", s)
A, B, C = im("sled-1", 1100), im("sled-2", 900), im("sled-4", 2040)
H = 120+max(A.height, B.height)+80+C.height+260
S = Image.new("RGB", (2120, H), "white"); d = ImageDraw.Draw(S)
d.text((40, 30), "Margaret - transport sled (separate print, black PLA)", fill=(15, 30, 70), font=f(54))
y = 120
S.paste(A, (40, y), A); S.paste(B, (1180, y+60), B)
d.text((40, y+A.height+10), "Seated on four half-saddles; one #33 rubber band over the coachroof", fill="black", font=f(30))
d.text((1180, y+60+B.height+10), "Rig as printed, under the boat; two keeper bands", fill="black", font=f(30))
y += max(A.height, B.height)+80
S.paste(C, (40, y), C); y += C.height+30
lines = [f"Print: one piece, flat, no supports - {g} g, {tm} (P2S, 0.16 mm, 3 walls, 15 %).  {j['length']:.1f} x {j['width']:.0f} x {j['height']:.0f} mm.",
         f"Checked: lowers straight in with zero overlap; fore/aft play 1-2 mm; rig clash 0 mm3; bulb {j['bulb_to_rig_gap']:.1f} mm above the rig; band stretch {j['band_stretch_33']:.2f}x.",
         "Pack: unsnap boom, lift off furler and mast; lay mast (masthead to the guard rib), furler and boom in their lanes; two bands round the floor;",
         "then lower the boat, stern to the guard rib, onto the saddles (bulb fitted, rudder may stay) and hook one band over the coachroof onto the two ears."]
for L in lines:
    d.text((40, y), L, fill="black", font=f(30)); y += 46
S.save(OUT); print("SHEET OK", S.size)
