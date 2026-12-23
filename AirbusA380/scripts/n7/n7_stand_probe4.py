"""probe 4: kept-control debug."""
import sys
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).parent)]
import n7_stand as N
md = N.md
g, h = N.build()
st6, st8 = g["stand"], h["stand"]
zbmin = 42.55
zs = np.r_[np.arange(.05, N.Z0, .5), np.arange(N.Z0, zbmin-.02, .05)]
zc = float(zs[np.abs(zs-(N.Z0+zbmin)/2).argmin()]); x0, y0, x1, y1 = (float(q) for q in st8.slice(zc).bounds())
cutter = md.Manifold.cube((x1-x0+10., .30*(y1-y0)+5., .60)).translate((x0-5., y1-.30*(y1-y0), zc-.30))
cut = st8-cutter
print("zc", zc, "bounds", x0, y0, x1, y1, "cutter bb", cutter.bounding_box(), "removed", st8.volume()-cut.volume())
for z in zs[(zs > zc-.5) & (zs < zc+.5)]:
    print("z %.3f st8 %.3f cut %.3f st6 %.3f" % (z, st8.slice(float(z)).area(), cut.slice(float(z)).area(), st6.slice(float(z)).area()))
