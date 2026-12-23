#!/usr/bin/env python3
"""Warp the square-pixel Blender renders into the critic's P1 DLT image frame (exact affine K*Ks^-1) and build
photo-left / model-right pairs at the same crop.  usage: n7_a3_pair.py RUN_DIR PHOTO"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

run, photo = Path(sys.argv[1]), Image.open(sys.argv[2]).convert("RGB")
chk = json.loads((run / "render-check.json").read_text())
T = np.array(chk["T"]); Ti = np.linalg.inv(T)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 20)
except Exception:
    font = ImageFont.load_default()


def warp(img, win, crop, k):
    """img: square-pixel render of window win=(rx0,ry0,rx1,ry1,kr); return DLT-frame crop=(x0,y0,x1,y1) at scale k."""
    rx0, ry0, _, _, kr = win
    x0, y0, x1, y1 = crop
    # output pixel (X,Y) -> DLT u = x0 + X/k -> square-pixel s = Ti [u,v,1] -> render pixel (s - r0)*kr
    a = Ti[0, 0] * kr / k; b = Ti[0, 1] * kr / k; c = kr * (Ti[0, 0] * x0 + Ti[0, 1] * y0 + Ti[0, 2] - rx0)
    d = Ti[1, 0] * kr / k; e = Ti[1, 1] * kr / k; f = kr * (Ti[1, 0] * x0 + Ti[1, 1] * y0 + Ti[1, 2] - ry0)
    return img.transform(((x1 - x0) * k, (y1 - y0) * k), Image.AFFINE, (a, b, c, d, e, f), resample=Image.BICUBIC)


def pair(left, right, title):
    W, H = left.size
    board = Image.new("RGB", (2 * W + 12, H + 40), (24, 24, 28))
    board.paste(left, (0, 40)); board.paste(right, (W + 12, 40))
    ImageDraw.Draw(board).text((10, 10), title, fill=(235, 235, 235), font=font)
    return board


views = {"full": ((0, 0, 1200, 810), 1), "gear": ((520, 470, 720, 575), 6)}
for view, (crop, k) in views.items():
    win = chk["windows"][view]
    ph = photo.crop(crop).resize(((crop[2] - crop[0]) * k, (crop[3] - crop[1]) * k), Image.LANCZOS)
    for mode in ("ams", "grey"):
        r = Image.open(run / ("sq-P1-%s-%s.png" % (view, mode))).convert("RGB")
        m = warp(r, win, crop, k)
        m.save(run / ("model-P1-%s-%s.png" % (view, mode)))
        t = ("P1 airborne-c.jpg (A6-EDA, in flight) | N7 model, units/u1 stand set, body frame, through the critic's "
             "14-pt DLT (RMS 1.33 px); crop u %d-%d v %d-%d x%d; %s" % (crop[0], crop[2], crop[1], crop[3], k,
                                                                     "AMS white/charcoal/alloy" if mode == "ams" else "grey"))
        pair(ph, m, t).save(run / ("A3-matched-P1-%s-%s.png" % (view, mode)))
        print("wrote", run / ("A3-matched-P1-%s-%s.png" % (view, mode)))
