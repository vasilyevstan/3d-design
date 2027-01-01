#!/usr/bin/env python3
"""f12_a9 thick(): polylabel(tolerance 1e-5) diameter vs bisection on the inward offset (the A9 reader's R5 thickness)."""
import time
from shapely.geometry import Polygon, Point, box
from shapely.ops import polylabel
import sys; sys.path.insert(0, __import__("os").path.dirname(__file__))
import f12_a9 as A
def t_pl(p):
    c = polylabel(p, tolerance=1e-5); return 2 * p.boundary.distance(c)
tests = {"channel 0.008 x 3": box(0, 0, 3, 0.008),
         "bent channel": box(0, 0, 2, 0.012).union(box(1.99, 0, 2.002, 1.5)).union(box(0, -0.004, 0.5, 0.0)),
         "crescent": Point(0, 0).buffer(1.0, quad_segs=64).difference(Point(0.15, 0).buffer(0.92, quad_segs=64)),
         "wedge": Polygon([(0, 0), (2, 0), (0, 0.3)]), "L 0.3": box(0, 0, 1, 0.3).union(box(0, 0, 0.3, 1)),
         "sliver 0.010 tapered": Polygon([(0, 0), (1.5, 0.002), (1.5, 0.012), (0, 0.010)])}
worst = 0.0
for n, p in tests.items():
    t0 = time.time(); a = t_pl(p); t1 = time.time(); b = A.thick(p); t2 = time.time(); worst = max(worst, abs(a - b))
    print("INFO %-22s polylabel %.6f (%.2f s)  bisection %.6f (%.4f s)  diff %.1e" % (n, a, t1 - t0, b, t2 - t1, a - b))
print("CHECK THICK-EQUIV %s: max |polylabel - bisection| %.1e <= 1e-5" % ("PASS" if worst <= 1e-5 else "FAIL", worst))
