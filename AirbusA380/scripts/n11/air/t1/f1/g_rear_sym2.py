"""F1 G-REAR-SYM v2 (lead ruling appended to S3/N11-lead-fixes.md): regions CHANGED vs the N10 render at the same 800 % rear-ams camera
(Table 'rear' ortho, 421.834 mm / 12800 px; border crop origin 5920,3520 full-res px; image right = body +Y). Changed = |L_cand - L_N10| > 0.05
(Rec.709 luminance of the sRGB PNG); 8-connected regions inside |Y| <= 6, |Z - Z_T7| <= 6 (APU nozzle axis Y 0, Z from a0-spec T7) and |Y| >= 1.5
applied to the REGION CENTROID (the T7 nozzle/collar regions are centred at Y ~0; a per-pixel |Y| cut would split them into two
side fragments of 0.65 mm2 -- the reading that reproduces the ruled expectations run10 = 1, run9 = 2, N10 = 0 is the centroid one); area >= 0.4 mm2. PASS: exactly 1 region, centroid on +Y.  usage: g_rear_sym2.py CAND_PNG N10_PNG A0SPEC LABEL [--expect-fail]"""
import sys, json, numpy as np
from PIL import Image
from scipy import ndimage
cp, np10, spec, LAB = sys.argv[1:5]; EF = "--expect-fail" in sys.argv
MPP = 421.834 / 12800; CX, CY, Z0 = 6400 - 5920, 4000 - 3520, 43.638
zc = json.load(open(spec))["info"]["tail_detail"]["T7"]["axis_yz"][1]
def lum(p):
    im = np.asarray(Image.open(p).convert("RGB")).astype(float) / 255; return 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
a, b = lum(cp), lum(np10); assert a.shape == b.shape == (960, 960)
yy, xx = np.mgrid[0:960, 0:960]; Yb = (xx - CX) * MPP; Zb = Z0 - (yy - CY) * MPP
win = (np.abs(Yb) <= 6) & (np.abs(Zb - zc) <= 6)
lab, n = ndimage.label(win & (np.abs(a - b) > 0.05), structure=np.ones((3, 3)))
R = []
for i in range(1, n + 1):
    m = lab == i; ar = m.sum() * MPP ** 2
    cy = float(Yb[m].mean())
    if ar >= 0.4 and abs(cy) >= 1.5: R.append(dict(area_mm2=round(float(ar), 3), Y=round(float(Yb[m].mean()), 2), Z=round(float(Zb[m].mean()), 2)))
ok = len(R) == 1 and R[0]["Y"] > 0
print("%s G-REAR-SYM v2 %s: changed vs N10 (|dL| > 0.05) regions >= 0.4 mm2 within +-6 mm of the T7 axis (Z %.2f), centroid |Y| >= 1.5: %d %s (need exactly 1, on +Y) -> %s"
      % ("CONTROL" if EF else "GATE", LAB, zc, len(R), R, "PASS" if ok else "FAIL"))
if EF: print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
