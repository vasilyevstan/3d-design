"""N11 lead fixes F1 gate 4: G-REAR-SYM (render). rear-ams (the shared Table-scene ortho 'rear' camera: location X 1090.95 looking -X,
ortho 421.834 mm over 1600 px -> 0.26365 mm/px, image right = body +Y, up = +Z; the Table scene frame is the body frame, checked by the
swap.json aft-white centre). Window: |Y| <= 6 and |Z - Z_T7| <= 6 about the T7 axis (Y 0, Z from the build INFO axis_yz).
Dark = luminance (Rec.709 on the sRGB PNG, 0..1) < 0.35 x the white-skin mean, where the white-skin mean = the mean luminance of the
brightest half of the pixels in a +-12 mm window around the axis (the white tailcone dominates that window). Blobs = 8-connected dark
components of >= 0.4 mm2 (>= 5.75 px at 100 %; --scale S --origin OX,OY for the same camera rendered at S x 100 % with a border crop) inside the +-6 window. Pass: exactly 1 blob, centroid on +Y.
usage: g_rear_sym.py PNG A0SPEC LABEL [--expect-fail]"""
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
png, spec, LAB = sys.argv[1:4]; EXPF = "--expect-fail" in sys.argv
SC = float(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else 1.0   # render percentage / 100 (same camera)
OX, OY = ([float(v) for v in sys.argv[sys.argv.index("--origin") + 1].split(",")] if "--origin" in sys.argv else (0.0, 0.0))  # border crop origin, full-res px
MPP = 421.834 / (1600 * SC); CX, CY, Z0 = 800.0 * SC - OX, 500.0 * SC - OY, 43.638
zc = json.load(open(spec))["info"]["tail_detail"]["T7"]["axis_yz"][1]
im = np.asarray(Image.open(png).convert("RGB")).astype(float) / 255.0
L = 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
H, W = L.shape; yy, xx = np.mgrid[0:H, 0:W]; Yb = (xx - CX) * MPP; Zb = Z0 - (yy - CY) * MPP
w12 = (np.abs(Yb) <= 12) & (np.abs(Zb - zc) <= 12); v = np.sort(L[w12]); white = float(v[len(v) // 2:].mean())
w6 = (np.abs(Yb) <= 6) & (np.abs(Zb - zc) <= 6); dark = w6 & (L < 0.35 * white)
lab, n = ndimage.label(dark, structure=np.ones((3, 3)))
blobs = []
for i in range(1, n + 1):
    m = lab == i; a = m.sum() * MPP ** 2
    if a >= 0.4: blobs.append(dict(area_mm2=round(float(a), 3), Y=round(float(Yb[m].mean()), 2), Z=round(float(Zb[m].mean()), 2), minL=round(float(L[m].min()), 3)))
ok = len(blobs) == 1 and blobs[0]["Y"] > 0
print("%s G-REAR-SYM %s: %s; T7 axis Z %.2f; white-skin mean L %.3f, dark < %.3f; blobs >= 0.4 mm2 within +-6 mm: %d %s (need exactly 1, on +Y) -> %s"
      % ("CONTROL" if EXPF else "GATE", LAB, png.split("/t1/")[-1], zc, white, 0.35 * white, len(blobs), blobs, "PASS" if ok else "FAIL"))
if EXPF: print("NEGATIVE CONTROL OK" if (not ok and len(blobs) == 2) else "NEGATIVE CONTROL BROKEN (ruling: control must read 2 and FAIL; reads %d)" % len(blobs))
