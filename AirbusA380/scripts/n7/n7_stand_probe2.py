"""probe 2: topology of N6 vs D8 stands, seam-clean variants, CrossSection.bounds order, exact sweep minimum."""
import sys, time
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).parent)]
import n7_stand as N
from n7_stand import md, arr, topo, weld, box, union, align, S

g, h = N.build()
st6, st8 = g["stand"], h["stand"]


def flags(m):
    v, f = arr(m); out = []
    for row in (topo(v.astype("f4"), f), topo(*weld(v.astype("f4"), f))):
        out.append({k: row[k] for k in ("open", "three", "four", "higher", "duplicates", "zero", "bowties", "crossings")})
    return out


print("N6 st6", flags(st6), flush=True)
print("D8 st8", flags(st8), flush=True)
raw = union([h["base"], h["loft"], h["head"]])
print("D8 raw union", flags(raw), flush=True)
for tol in (1e-4, 5e-4, 1e-3):
    m = raw.simplify(tol)
    a = m.trim_by_plane((0, 0, -1), -(N.Z0-.01)); b = st6.trim_by_plane((0, 0, -1), -(N.Z0-.01))
    print("simplify", tol, flags(m), "xor below 27", (a-b).volume()+(b-a).volume(), "vol", m.volume(), flush=True)
cs = st8.slice(34.77)
print("bounds()", cs.bounds(), flush=True)
