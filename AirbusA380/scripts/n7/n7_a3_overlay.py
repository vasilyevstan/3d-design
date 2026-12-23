#!/usr/bin/env python3
"""A3 overlay on P1 (airborne-c.jpg): critic's hub lines vs projected N7 / N6 axles and N7 pistons.
usage: n7_a3_overlay.py A3_JSON PHOTO OUT_PNG"""
import json, sys
from PIL import Image, ImageDraw, ImageFont

rep = json.load(open(sys.argv[1]))
im = Image.open(sys.argv[2]).convert("RGB")
x0, y0, x1, y1, K = 520, 470, 720, 575, 6
crop = im.crop((x0, y0, x1, y1)).resize(((x1 - x0) * K, (y1 - y0) * K), Image.LANCZOS)
d = ImageDraw.Draw(crop)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 22)
    big = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 24)
except Exception:
    font = big = ImageFont.load_default()


def P(u, v):
    return ((u - x0) * K, (v - y0) * K)


def line(a, b, col, w=3, dash=False):
    if not dash:
        d.line([P(*a), P(*b)], fill=col, width=w); return
    n = 14
    for i in range(0, n, 2):
        p = [a[j] + (b[j] - a[j]) * i / n for j in (0, 1)]
        q = [a[j] + (b[j] - a[j]) * (i + 1) / n for j in (0, 1)]
        d.line([P(*p), P(*q)], fill=col, width=w)


def dot(a, col, r=7):
    x, y = P(*a); d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=3)


ph = rep["photo"]
for kind, col in (("W", (255, 220, 0)), ("B", (255, 140, 0))):
    h = ph[kind]["hubs_px"]
    line(h[0], h[-1], col, 3)
    for q in h:
        dot(q, col, 9)
for name, col in (("WL", (0, 230, 255)), ("BL", (255, 60, 255))):
    r = rep["n7"][name]; a, b = r["axle_uv"]
    line(a, b, col, 3); dot(a, col, 5); dot(b, col, 5)
    r6 = rep["n6"][name]; a6, b6 = r6["axle_uv"]
    line(a6, b6, (150, 150, 150), 2, dash=True)
    g, l = r["piston"]["uv"]
    line(g, l, (0, 255, 90), 5)
    dot(g, (0, 255, 90), 4); dot(l, (0, 255, 90), 4)
W = crop.width
board = Image.new("RGB", (W, crop.height + 250), (20, 22, 26))
board.paste(crop, (0, 0))
t = ImageDraw.Draw(board)
y = crop.height + 10
n7, n6 = rep["n7"], rep["n6"]
lines = [
    ("P1 airborne-c.jpg (A6-EDA), critic's linear 14-pt DLT x%.4f: RMS %.3f px, holdouts %.2f / %.2f px, camera %s mm"
     % (4.0 / (200 / 72.73), rep["camera"]["rms_px"], rep["camera"]["holdout_px"][0], rep["camera"]["holdout_px"][1],
        [round(c, 1) for c in rep["camera"]["centre_mm"]]), (230, 230, 230)),
    ("yellow / orange = critic's photo hub centres and fitted lines: WLG %.2f deg, BLG %.2f deg (projected, toward aft axle)"
     % (ph["W"]["angle_deg"], ph["B"]["angle_deg"]), (255, 200, 0)),
    ("cyan / magenta = N7 projected axles: WLG %.2f deg (d %+.2f, ok)   BLG %.2f deg (d %+.2f, OUT of +-2.0)"
     % (n7["WL"]["angle_deg"], n7["WL"]["d_angle"], n7["BL"]["angle_deg"], n7["BL"]["d_angle"]), (120, 230, 255)),
    ("grey dashed = N6 pose (control): WLG %.2f deg, BLG %.2f deg, exposed piston 0.00 mm -> FAILS"
     % (n6["WL"]["angle_deg"], n6["BL"]["angle_deg"]), (180, 180, 180)),
    ("green = N7 exposed piston, gland bottom to lower-lug top: WLG %.3f mm (2.87 +-0.30 ok), BLG %.3f mm (2.80-4.50 +-0.30 ok)"
     % (n7["WL"]["piston"]["len_mm_dlt"], n7["BL"]["piston"]["len_mm_dlt"]), (0, 255, 90)),
    ("GATE A3 %s: BLG projected angle %.2f deg steeper than the photo (body trim 14.00 vs photo-DLT %.2f)"
     % ("PASS" if rep["gate_pass"] else "FAIL", n7["BL"]["d_angle"], ph["B"]["body_trim_deg"]), (255, 90, 90)),
]
for s, c in lines:
    t.text((14, y), s, fill=c, font=font); y += 38
board.save(sys.argv[3])
print("wrote", sys.argv[3], board.size)
