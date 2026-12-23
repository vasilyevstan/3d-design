"""N9 final macro boards: N6 | N9 V1b (kit-23), rear-3/4 and under tip macros, AMS and grey rows. Panels are the tail
critic's Workbench renders in n9/r1/critic/ (no camera definition file exists; used as delivered)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
C = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n9/r1/critic"); O = Path(__file__).resolve().parents[1]/"boards"
F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 22); HDR = 36
def panel(p, label):
    im = Image.open(p).convert("RGB"); q = Image.new("RGB", (im.width, im.height+HDR), "white"); q.paste(im, (0, HDR))
    d = ImageDraw.Draw(q); d.text((10, 6), label, font=F, fill="black"); d.rectangle([0, 0, q.width-1, q.height-1], outline="#999999"); return q
for v in ("rear34", "under"):
    rows = [[panel(C/f"n6_{l}_tip_{v}.png", f"N6 P1 (published N7) - {L}"), panel(C/f"v1b_{l}_tip_{v}.png", f"N9 V1b (kit-23) - {L}")] for l, L in (("ams", "AMS colours"), ("grey", "grey"))]
    W = sum(p.width for p in rows[0])+8; H = sum(r[0].height for r in rows)+8*2+44
    b = Image.new("RGB", (W, H), "white"); ImageDraw.Draw(b).text((10, 8), f"MERIDIAN 380 tail tip, macro {v}: N6 P1 | N9 V1b kit-23 (same camera; critic renders, Workbench)", font=F, fill="black"); y = 44
    for r in rows:
        x = 0
        for p in r: b.paste(p, (x, y)); x += p.width+8
        y += r[0].height+8
    b.save(O/f"board_macro_{v}.png"); print("board macro", v, b.size)
