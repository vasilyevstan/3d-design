"""N7 R1 stand probe: D15 pitch, socket-shoulder centre, neck sections (read-only)."""
import sys, json, math
from pathlib import Path
import numpy as np
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
sys.path[:0] = [str(R/"n6/src/scripts")]
import manifold3d as md, shapely as sh
import n5_stand as S

D, Dn = S.display_new()
fwd = Dn[:3, :3]@np.r_[-1., 0, 0]
print("D15 pitch", math.degrees(math.asin(fwd[2]/np.linalg.norm(fwd))), "det", np.linalg.det(Dn[:3, :3]))
print("Dn", np.round(Dn, 5).tolist())
K = S.K
sc = lambda m: m.scale((K, K, K))
section = [(-3.10, -1.58), (2.25, -1.58), (3.10, -.73), (3.10, 1.58), (-3.10, 1.58)]
socket = sc(md.CrossSection([section]).extrude(11).translate((95.5, 0, 26)))
shoulder = 29.60*K
for z in (shoulder, 34.*K):
    p = sh.Polygon(socket.slice(z).to_polygons()[0]); print("socket slice z %.3f centroid %s area %.3f" % (z, np.round(p.centroid.coords[0], 5), p.area))
original = sc(S.load(S.RS5/"stand.npz"))
print("original bbox", np.round(original.bounding_box(), 3))
for z in (0.1, 10, 20, 26, 27., 30, 35, 40, 42, shoulder-.13, shoulder):
    ps = original.slice(z).to_polygons()
    print("neck z %.3f: %d polys, areas %s, bounds %s" % (z, len(ps), [round(sh.Polygon(p).area, 3) for p in ps],
          [np.round(sh.Polygon(p).bounds, 2).tolist() for p in ps]))
s7 = np.load(R/"n5/stand/s7/stand.npz")
print("s7 stand.npz", s7["v"].shape, s7["f"].shape, np.round(s7["v"].min(0), 3), np.round(s7["v"].max(0), 3))
g = json.loads((R/"n5/stand/s7/g14.json").read_text())
print("s7 offset", g["offset"])
for name in ("Fuselage-1", "Wing-L", "GP7270-InL-1"):
    v = np.load(R/f"n5/gear/g9s/air/{name}.npz")["v"]; print(name, np.round(v.min(0), 2), np.round(v.max(0), 2))
v = np.load(R/"n5/body/fb14/parts/Fuselage-1.npz")["v"]; print("fb14 Fuselage-1 x K", np.round(v.min(0)*K, 2), np.round(v.max(0)*K, 2))
