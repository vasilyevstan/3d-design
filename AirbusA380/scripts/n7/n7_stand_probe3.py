"""probe 3: neck sections N6 vs D8 near the top of the loft."""
import sys
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).parent)]
import n7_stand as N

g, h = N.build()
st6, st8, lf = g["stand"], h["stand"], h["loft"]
for z in (28, 32, 36, 40, 41, 41.5, 42, 42.3, 42.5, 42.6, 42.8, 43.0):
    a6, a8, al = st6.slice(z), st8.slice(z), lf.slice(z)
    print("z %.2f N6 %.3f %s | D8 %.3f %s | loft %.3f" % (z, a6.area(), np.round(a6.bounds(), 2).tolist(), a8.area(), np.round(a8.bounds(), 2).tolist(), al.area()), flush=True)
print(h["loft_info"])
