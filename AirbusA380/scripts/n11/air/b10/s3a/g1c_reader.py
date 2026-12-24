"""N11 B15-STAND G1(c) reader on side626 renders (1600 x 1000). fg = |pixel - background| > TH (background = pixel (5,5)).
Base top row = top row of the lowest band of rows with > 400 fg pixels (the base plate). Per column x: gap = base top row - lowest fg row strictly above the base
(the last fg row of the run that ends above the base top - 1). Columns every 0.025 L between x 193 and 1519; aft metric = median over
0.60..0.90 L; neck metric = column x 790.  usage: g1c_reader.py NAME=PNG[,AIRCRAFT_ONLY_PNG] ... [--th 6] [--ref 626] [--json OUT]"""
import sys, json, numpy as np
from PIL import Image
a = sys.argv[1:]; TH = float(a[a.index("--th") + 1]) if "--th" in a else 6.0
X0, X1 = 193, 1519; L = X1 - X0


def fgm(p):
    im = np.asarray(Image.open(p).convert("RGB")).astype(int); return np.abs(im - im[5, 5]).max(2) > TH


def read(p):
    pp = p.split(","); fg = fgm(pp[0])
    rows = np.nonzero(fg.sum(1) > 400)[0]; brk = np.nonzero(np.diff(rows) > 1)[0]; bt = int(rows[brk[-1] + 1] if len(brk) else rows.min())   # top of the lowest wide band (the base)
    fa = fgm(pp[1]) if len(pp) > 1 else fg      # optional aircraft-only render (stand hidden, same camera): excludes the stand neck/saddle
    def gap(x):
        c = np.nonzero(fa[:bt - 1, x])[0]
        return (bt - int(c.max())) if len(c) else None
    fr = np.arange(0, 1.0 + 1e-9, 0.025); xs = np.rint(X0 + fr * L).astype(int)
    g = [gap(x) for x in xs]
    aft = [v for f, v in zip(fr, g) if 0.60 - 1e-9 <= f <= 0.90 + 1e-9 and v is not None]
    return dict(base_top=bt, aft_median=float(np.median(aft)), neck790=gap(790), profile=dict(zip([round(f, 3) for f in fr], g)))


R = {kv.split("=")[0]: read(kv.split("=")[1]) for kv in a if "=" in kv}
for k, v in R.items(): print("READ %s: base top row %d, aft median (0.60-0.90 L) %.1f px, neck x790 %s px" % (k, v["base_top"], v["aft_median"], v["neck790"]))
if "--json" in a: json.dump(R, open(a[a.index("--json") + 1], "w"), indent=1)
