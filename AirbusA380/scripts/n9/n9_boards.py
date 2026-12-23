"""N9 informational boards: photo | N6 | t1r2d, same camera and crop, AMS and grey rows."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
V = Path(__file__).resolve().parents[1]; RD = V/"renders"; O = V/"boards"; O.mkdir(exist_ok=True)
C = json.load(open("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/t1/cams-tail.json"))["cameras"]
F = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 24); PW = 640; HDR = 38
def panel(im, label, h):
    im = im.convert("RGB").resize((PW, h), Image.LANCZOS); p = Image.new("RGB", (PW, h+HDR), "white"); p.paste(im, (0, HDR))
    d = ImageDraw.Draw(p); d.text((10, 6), label, font=F, fill="black"); d.rectangle([0, 0, PW-1, h+HDR-1], outline="#999999"); return p
def grid(rows, title):
    W = max(sum(p.width for p in r)+8*(len(r)-1) for r in rows); H = sum(max(p.height for p in r) for r in rows)+8*len(rows)+46
    b = Image.new("RGB", (W, H), "white"); ImageDraw.Draw(b).text((10, 8), title, font=F, fill="black"); y = 46
    for r in rows:
        x = 0
        for p in r: b.paste(p, (x, y)); x += p.width+8
        y += max(p.height for p in r)+8
    return b
allb = []
for k, c in C.items():
    w, h = c["image_size"]; ph = int(round(PW*h/w))
    src = Image.open(c["source_image"]).crop(tuple(c["crop_box"]))
    rows = []
    for look, L in (("ams", "AMS colours"), ("grey", "grey")):
        rows.append([panel(src, f"photo {k} (RMS {c['rms_px']:.2f} px)", ph),
                     panel(Image.open(RD/f"N6_{look}_{k}.png"), f"N6 P1 (published N7) - {L}", ph),
                     panel(Image.open(RD/f"N9V1b_{look}_{k}.png"), f"N9 V1b (HOLD, informational) - {L}", ph)])
    b = grid(rows, f"MERIDIAN 380 tail, camera {k}: photo | N6 P1 | N9 V1b HOLD (same camera, same crop; Workbench, shadows off)")
    b.save(O/f"board_{k}.png"); print("board", k, b.size)
