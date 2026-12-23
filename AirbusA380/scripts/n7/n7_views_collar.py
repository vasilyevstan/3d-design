"""N7 R7 views side-check: how far the white seat flange / main fitting of each unit shows below the airframe skin (R3 rule 1:
at most 0.60; N6 about 4.0). Body frame (table scene objects sit at identity).
usage: Blender -b --factory-startup views/n7-r1-scene.blend --python-exit-code 1 -P n7_views_collar.py -- N7R1_DIR OUT_JSON"""
import sys, json, math
from pathlib import Path
import numpy as np, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--")+1:]
N7, OUT = Path(a[0]), Path(a[1])
UJ = json.load(open(N7/"units/u1/units.json"))
TB = bpy.data.scenes["Table (level set)"]; TB.view_layers[0].update()


def bvh(names):
    V, F, o = [], [], 0
    for n in names:
        me = bpy.data.objects[n].data; v = np.empty((len(me.vertices), 3)); me.vertices.foreach_get("co", v.ravel())
        me.calc_loop_triangles(); f = np.empty((len(me.loop_triangles), 3), int); me.loop_triangles.foreach_get("vertices", f.ravel())
        V.append(v); F.append(f+o); o += len(v)
    V, F = np.vstack(V), np.vstack(F)
    return BVHTree.FromPolygons([tuple(p) for p in V], [tuple(t) for t in F])


AIR = bvh([o.name for o in bpy.data.collections["Airframe (table)"].objects if o.type == "MESH"])
rows = {}
for st in ("stand", "table"):
    for u in ("N", "WR", "WL", "BR", "BL"):
        k = "%s-%s" % (u, st); J = UJ[k]
        d = np.load(N7/("units/u1/parts/%s-white.npz" % k)); v = d["v"].astype(float)
        P, T = np.array(J["P"]), np.array(J["top"])
        ax = (T-P)/np.linalg.norm(T-P)
        # skin: rays straight up from below at 3.2 mm fore/aft/in/out of the top point (outside the seat footprint)
        hits = []
        for dx, dy in ((3.2, 0), (-3.2, 0), (0, 3.2), (0, -3.2)):
            h = AIR.ray_cast(Vector((T[0]+dx, T[1]+dy, -5.0)), Vector((0, 0, 1)), 60.0)
            if h[0] is not None: hits.append(h[0].z)
        skin = float(np.median(hits)) if hits else None
        # radial distance of white vertices from the leg axis line, and their z
        rel = v-P; s = rel @ ax; rad = np.linalg.norm(rel-np.outer(s, ax), axis=1)
        od = {"N": 1.50, "W": 1.70, "B": 2.05}[u[0]]
        wide = (rad > od/2+0.10+0.02) & (rad < 2.2) & (v[:, 2] > (skin-8.0 if skin else -99))
        # exclude the gland collar band (0.30 high at the cylinder bottom) by requiring s above it
        sg = J.get("s_gland", 0.0)
        wide &= s > sg+0.40
        zlow = float(v[wide, 2].min()) if wide.any() else None
        rows[k] = dict(skin_z=None if skin is None else round(skin, 3), skin_hits=[round(z, 3) for z in hits], top=list(map(float, T)),
                       wider_than_OD_plus_0p10_lowest_z=None if zlow is None else round(zlow, 3),
                       shows_below_skin=None if (zlow is None or skin is None) else round(skin-zlow, 3), n_wide=int(wide.sum()))
        print("COLLAR", k, rows[k]["skin_z"], rows[k]["wider_than_OD_plus_0p10_lowest_z"], "shows", rows[k]["shows_below_skin"], "n", rows[k]["n_wide"])
json.dump(rows, open(OUT, "w"), indent=1)
