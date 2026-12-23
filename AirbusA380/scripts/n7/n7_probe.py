import sys, numpy as np, manifold3d as md
from pathlib import Path
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
G9 = R/"n5/gear/g9s"


def load(p):
    d = np.load(p)
    return md.Manifold(md.Mesh(d["v"].astype(np.float32), d["f"].astype(np.uint32)))


air = [load(f) for f in sorted((G9/"air").glob("*.npz")) if not f.stem.startswith(("Stabilizer", "Tail"))]
A = air[0]
for m in air[1:]:
    A = A+m


def low(x, y):
    """lowest airframe z above z 0 on the vertical line (x,y)"""
    r = md.Manifold.cylinder(40, .01, .01, 6).translate((x, y, 0))
    s = (A ^ r)
    if s.is_empty():
        return None
    return np.asarray(s.bounding_box())[2]


for x in np.arange(10, 26, 1.):
    print("nose x %.1f y0 low %s y2.1 %s y-2.1 %s" % (x, low(x, 0), low(x, 2.1), low(x, -2.1)))
for x in np.arange(128, 158, 1.):
    print("main x %.1f  y24.9 %s y22 %s y27.6 %s | y10.5 %s y7.4 %s y13.6 %s" % (x, low(x, 24.912), low(x, 22.2), low(x, 27.6), low(x, 10.528), low(x, 7.45), low(x, 13.6)))
for nm in ("WR", "BR", "N"):
    m = load(G9/"parts"/(nm+"-leg.npz"))
    print(nm, np.round(np.asarray(m.bounding_box()), 3))
