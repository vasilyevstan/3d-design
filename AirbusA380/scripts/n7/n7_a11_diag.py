"""A11 diagnosis (read-only): white (T0) and P1 host intervals along z at given as-seated XY columns, shipped bytes."""
import sys, json, math
from pathlib import Path
import numpy as np, shapely as sh
sys.path.insert(0, str(Path(__file__).parent))
import n7_u10_insert as I
import n7_a11_r3pd as V
GT, UA9, C = I.GT, I.UA9, I.C
R = Path(sys.argv[1]); un = sys.argv[2]; cols = json.loads(sys.argv[3])
units, p4, gjlog = R/"u10/units", R/"u10/kit20/p4gates/p4-u10-reopened", R/"u10/kit20/p4gates/gjoint.log"
seats = json.loads((R/"u10/gates/gjoint/seats.json").read_text())
inf = json.loads((units/"units.json").read_text())[un]; lay = json.loads((p4/"layout.json").read_text())
UL = C.layers(p4/"sliced.3mf"); absoff = float(seats["absolute_offset"][un]); g = I.gj_sides(gjlog, un)
sx, sy = round((g["xp"]-g["xm"])/2/.01)*.01, round((g["yp"]-g["ym"])/2/.01)*.01
h = un.split("-")[0]; hg = inf["u9_hinge"]; zf = inf["seat_face_body_z"]+absoff+hg["flange_dz"]; zu = inf["flange_under_body_z"]+absoff+hg["flange_dz"]
PM = np.array(inf["print_M"], float); off = np.array(lay[un]["offset"], float); v = np.load(units/f"parts/{un}.npz")["v"].astype(float)
Uw = I.StockT(UL, PM[:3, :3], PM[:3, 3]+off, v.min(0)-.3, v.max(0)+.3, tools=(0,))
Ua = I.StockT(UL, PM[:3, :3], PM[:3, 3]+off, v.min(0)-.3, v.max(0)+.3, tools=None)
HS = I.p1_setup(); H = I.host_stock(h, (140, -15, zu-3), (155, 15, zf+3), HS)
mem = {}
for f in sorted((units/"u9members").glob("%s-*.npz" % un)):
    mem[f.stem] = V.fp_all(GT.tris(GT.mload(f, absoff)))
WT = GT.tris(GT.mload(units/"parts"/("%s-white.npz" % un), absoff)); FT = GT.tris(GT.mload(units/"parts"/("%s.npz" % un), absoff))
airT = UA9.air_tris()
zz = np.arange(zu-1.4, zf+0.8, .01)
def iv(m):
    d = np.diff(np.r_[0, m.astype(int), 0]); s0 = np.where(d == 1)[0]; e0 = np.where(d == -1)[0]
    return [(round(float(zz[a]), 3), round(float(zz[b-1]), 3)) for a, b in zip(s0, e0)]
print("unit", un, "zu %.3f zf %.3f window bottom zu-1.00 = %.3f; shift %s %s absoff %.3f" % (zu, zf, zu-1, sx, sy, absoff))
for c in cols:
    Q = np.c_[np.full(len(zz), c[0]), np.full(len(zz), c[1]), zz]
    w = Uw(Q-np.array([0, 0, absoff])); al = Ua(Q-np.array([0, 0, absoff])); hh = H(Q+np.array([sx, sy, 0.]))
    pt = sh.Point(*c)
    hw = UA9.hits(WT, np.array([c])); hf = UA9.hits(FT, np.array([c])); ha = UA9.hits(UA9.crop(airT-np.array([sx, sy, 0.]), np.r_[np.array(c)-1, zu-4], np.r_[np.array(c)+1, zf+6]), np.array([c]))
    print("COL", c, "| white T0 stock", iv(w), "| all-tool unit stock", iv(al), "| P1 host", iv(hh))
    print("    CAD white-mesh crossings", [(round(z, 3), s) for z, s in hw[0]], "| CAD full-unit crossings", [(round(z, 3), s) for z, s in hf[0]][:12], "| host CAD skin", [(round(z, 3), s) for z, s in ha[0]][:6])
    print("    member distances", {k: round(p.distance(pt), 3) for k, p in mem.items()})
