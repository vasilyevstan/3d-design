# c20 I3 gate G3r: photo-side signed inner rear-arch-lip edge (challenger C6), crown and aft witnesses, lip-to-tyre clearance.
# Blender -b <blend> --python c20lip.py -- out.json [ctl]
#   ctl: the defender's negative control, the lip's inner rows (k%8 in 2..6) moved 1.00 forward, the outer rows kept.
import bpy, json, sys, bisect, re, math
import numpy as np
from pathlib import Path
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/"tools"))
from compare import _w_tris, _w_body, EXCLUDE_DEFAULT
ref = root/"ref"
args = sys.argv[sys.argv.index("--")+1:]; out = args[0]; ctl = "ctl" in args[1:]
LIP = "L rear rolled arch lip"
if ctl:
    me = bpy.data.objects[LIP].data
    for i, v in enumerate(me.vertices):
        if 2 <= i % 8 <= 6: v.co.x -= 1.00
    me.update()
dg = bpy.context.evaluated_depsgraph_get()
body, _ = _w_body(bpy, EXCLUDE_DEFAULT)
parts = [(o.name, _w_tris(o, dg)) for o in body]
t = np.concatenate([t for n, t in parts]); ends = np.cumsum([len(t) for n, t in parts])
bvh = BVHTree.FromPolygons(t.reshape(-1, 3).tolist(), np.arange(len(t)*3).reshape(-1, 3).tolist(), all_triangles=True)
a = json.loads((ref/"cameras"/"photo-side.json").read_text())
O, Q = Vector(a["location"]), Quaternion(a["rotation_quat_wxyz"])
F = a["width"]*a["lens_mm"]/a["sensor_width_mm"]; CX = a["width"]*(.5-a["shift_x"]); CY = a["height"]*.5+a["width"]*a["shift_y"]
DD = Q @ Vector((0, 0, -1))
def hit(u, v):
    d = Q @ Vector(((u-CX)/F, (CY-v)/F, -1)); p, _, ii, _ = bvh.ray_cast(O, d)
    if p is None: return None
    return parts[bisect.bisect_right(ends, ii)][0], (p-O).dot(DD)/F
def lip_row(v, lo, hi):
    return [(i, s) for i in range(lo, hi+1) for r in [hit(i+.5, v)] if r and r[0] == LIP for s in [r[1]]]
def proj(p):
    c = Q.inverted() @ (Vector(p)-O); return CX+F*c.x/-c.z, CY-F*c.y/-c.z
tyre = bpy.data.objects["L rear tyre"]; tv = [tyre.matrix_world @ w.co for w in tyre.data.vertices]
AXX = (min(w.x for w in tv)+max(w.x for w in tv))/2; AXZ = (min(w.z for w in tv)+max(w.z for w in tv))/2
lip = bpy.data.objects[LIP]; lv = [lip.matrix_world @ w.co for w in lip.data.vertices]
R = {"ctl": ctl}
ST = [(1189.36, 2482.48), (1213.75, 2441.49), (1246.91, 2406.78), (1285.92, 2377.74)]
g = []
for v, tu in ST:
    z = lip_row(v, 2250, 2510)
    if not z: g.append((v, None)); continue
    u, s = z[-1]; g.append((v, round((u+.5-tu)*s, 4)))
R["G3r"] = g; R["G3r_max"] = max(abs(e) if e is not None else 9 for v, e in g)
uc, _ = proj((AXX, min(w.y for w in lv), AXZ+10))
col = [(j, h[1]) for j in range(900, 1300) for h in [hit(uc, j+.5)] if h and h[0] == LIP]
R["crown_u"] = round(uc, 1); R["crown"] = (col[-1][0], round(col[-1][0]*col[-1][1], 4)) if col else None   # inner (lowest) lip edge at the crown column
R["aft"] = []
for v, tu in ST:
    z = lip_row(v, int(uc), int(uc)+400)
    R["aft"].append((v, round(z[0][0]*z[0][1], 4) if z else None))   # inner aft edge: first lip hit aft of the crown
tb = BVHTree.FromObject(tyre, dg)
cl = []
for i, w in enumerate(lv):
    if 2 <= i % 8 <= 6:
        ang = math.degrees(math.atan2(w.z-AXZ, w.x-AXX))
        if 105 <= ang <= 155:
            p, n, _, dd = tb.find_nearest(w); cl.append((dd, round(ang, 1), i))
R["clear_min"] = (round(min(cl)[0], 4), min(cl)[1]) if cl else None
R["axle"] = (round(AXX, 3), round(AXZ, 3))
print("C20LIP", json.dumps(R))
json.dump(R, open(out, "w"))
