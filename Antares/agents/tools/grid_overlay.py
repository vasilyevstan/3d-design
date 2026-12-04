"""Draw a millimetre grid on a near-orthographic Antares render (the image centre is the aim point).

usage: python3 grid_overlay.py <render.png> <out.png> <mode> <xc,yc,zc final mm> <width_mm> [step_mm=5]
modes: nose_front (camera ahead of the nose, screen right = -y), tail_rear (camera behind, screen right = +y),
       nose_top (screen up = +x, right = -y), tail_top (screen up = -x, right = +y)
px per mm = image width / width_mm. Minor lines every step mm, major (labelled) every 2 steps.
"""
import math
import sys

from PIL import Image, ImageDraw, ImageFont

src, out, mode = sys.argv[1:4]
xc, yc, zc = (float(v) for v in sys.argv[4].split(","))
width_mm = float(sys.argv[5])
step = float(sys.argv[6]) if len(sys.argv) > 6 else 5.0

AX = {
    "nose_front": (("y", -1), ("z", +1)),
    "tail_rear": (("y", +1), ("z", +1)),
    "nose_top": (("y", -1), ("x", +1)),
    "tail_top": (("y", +1), ("x", -1)),
}
(hn, hs), (vn, vs) = AX[mode]
centre = {"x": xc, "y": yc, "z": zc}

im = Image.open(src).convert("RGBA")
w, h = im.size
ppm = w / width_mm
cx, cy = w / 2, h / 2


def font(size):
    for path in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


f = font(22)
layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
d = ImageDraw.Draw(layer)


def u_of(val):
    return cx + hs * (val - centre[hn]) * ppm


def v_of(val):
    return cy - vs * (val - centre[vn]) * ppm


def labelled(val):
    return abs(val / (2 * step) - round(val / (2 * step))) < 1e-9


span = 200
for k in range(-int(span / step), int(span / step) + 1):
    val = k * step
    major = labelled(val)
    col = (255, 255, 0, 150) if major else (255, 255, 255, 70)
    u = u_of(val)
    if 0 <= u <= w:
        d.line([(u, 0), (u, h)], fill=col, width=2 if major else 1)
    v = v_of(val)
    if 0 <= v <= h:
        d.line([(0, v), (w, v)], fill=col, width=2 if major else 1)
for k in range(-int(span / step), int(span / step) + 1):
    val = k * step
    if not labelled(val):
        continue
    u = u_of(val)
    if 30 <= u <= w - 50:
        d.text((u + 3, 4), f"{hn}{val:g}", fill=(255, 255, 0, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    v = v_of(val)
    if 30 <= v <= h - 20:
        d.text((4, v + 2), f"{vn}{val:g}", fill=(255, 255, 0, 255), font=f, stroke_width=2, stroke_fill=(0, 0, 0, 255))
note = {
    "nose_front": "view from ahead of the nose; y + is the car's RIGHT (screen left); z up",
    "tail_rear": "view from behind; y + is the car's RIGHT (screen right); z up",
    "nose_top": "view from above, nose at the bottom; x -75 = front bumper end",
    "tail_top": "view from above, tail at the bottom; x +75 = rear bumper end",
}[mode]
txt = f"GRID {step:g} mm minor, {2 * step:g} mm major (mm on the 150 mm model, near-orthographic). {note}"
bb = d.textbbox((0, 0), txt, font=f)
d.rectangle((w - (bb[2] - bb[0]) - 20, h - (bb[3] - bb[1]) - 18, w - 4, h - 4), fill=(0, 0, 0, 200))
d.text((w - (bb[2] - bb[0]) - 12, h - (bb[3] - bb[1]) - 14), txt, fill=(255, 255, 255, 255), font=f)
Image.alpha_composite(im, layer).convert("RGB").save(out)
print(out, f"{ppm:.3f} px/mm")
