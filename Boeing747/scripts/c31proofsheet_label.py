"""C31 J-14: label the PJ-T31 proof-sheet render (c31proofsheet_render.py) with the part names and the tests each part serves.
usage: PY c31proofsheet_label.py PNG   (reads PNG.json, rewrites PNG)"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

png = Path(sys.argv[1])
pos = json.loads(Path(str(png) + ".json").read_text())
TXT = {
    "truck_wing": "design wing truck (T1 T2 T3 T5 T6 T7)",
    "truck_body": "design body truck (T1 T2 T3-B T5 T6 T7)",
    "truck_ctl": "balanced control truck (T4: must NOT self-set)",
    "leg_wing": "wing leg (obround slot)",
    "leg_body": "body leg",
    "leg_ctl": "wing leg for the control truck",
    "leg_kappa": "spare long wing leg (kappa -1.00, R7-K)",
    "J1_deck_jig": "J1 deck jig: 0 deg and 15 deg sockets, nose prop",
    "J2_stand15": "J2 15 deg stand face",
    "J3_coin_ring": "J3 cradle for 145 +- 5 g of coins (T5)",
    "angle_card": "angle card -3 / 0 / 10 / 15 / 53 / 68 deg",
}
im = Image.open(png).convert("RGB")
dr = ImageDraw.Draw(im)
try:
    f = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 22)
except OSError:
    f = ImageFont.load_default()
placed = []
for k, (x, y) in sorted(pos.items(), key=lambda kv: kv[1][1]):
    t = TXT.get(k, k)
    w = dr.textlength(t, font=f)
    tx, ty = min(max(10, x - w / 2), im.width - w - 10), max(10, y - 70)
    while any(abs(ty - py) < 28 and not (tx + w < px or px + pw < tx) for px, py, pw in placed):
        ty += 28
    placed.append((tx, ty, w))
    dr.line([(x, y), (tx + w / 2, ty + 24)], fill=(200, 40, 40), width=2)
    dr.rectangle([tx - 4, ty - 2, tx + w + 4, ty + 26], fill=(255, 255, 255), outline=(200, 40, 40))
    dr.text((tx, ty), t, fill=(20, 20, 20), font=f)
dr.text((12, 12), "PJ-T31 proof plate (mono white, sliced objects). Every test is NOT PASS until the owner films it.",
        fill=(20, 20, 20), font=f)
im.save(png)
print("PROOFSHEET labels", png, len(pos))
