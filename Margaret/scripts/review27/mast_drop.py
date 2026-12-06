# Drop test: how far can the mast + shroud frame still slide straight down, and what does it land on?
import bpy, bmesh, json, os
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B = os.environ["B"]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def load(n):
    bpy.ops.wm.stl_import(filepath=f"{B}/{n}.stl")
    bm = bmesh.new(); bm.from_mesh(bpy.context.selected_objects[0].data); bm.normal_update(); return bm
MOV = {n: load(n) for n in ("Mast", "Shrouds")}
HULL = {n: load(n) for n in ("Upper_white", "Upper_ink", "Upper_teak", "Lower_white", "Lower_blue_strut", "Lower_ink")}
st = json.load(open(f"{B}/stats.json"))
def cast(tree, p, d, keep):
    """first hit along d whose face normal passes keep(n); steps past vertical faces"""
    q, travelled = Vector(p), 0.0
    for _ in range(20):
        loc, n, i, dist = tree.ray_cast(q, d, 40.0)
        if loc is None: return None
        travelled += dist
        if keep(n): return travelled, loc
        q = loc + d*1e-4; travelled += 1e-4
    return None
def free_drop(dz, hull_names):
    """mast lifted by dz above the design pose: distance it can still drop, and the first contact"""
    best = (1e9, None)
    down, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    mov_tree = {}
    for mn, bm in MOV.items():
        b2 = bm.copy(); b2.transform(__import__("mathutils").Matrix.Translation((0, 0, dz))); b2.normal_update()
        mov_tree[mn] = (b2, BVHTree.FromBMesh(b2))
    for hn in hull_names:
        ht = BVHTree.FromBMesh(HULL[hn])
        for mn, (b2, mt) in mov_tree.items():
            for v in b2.verts:              # moving vertices falling onto upward-facing hull faces
                h = cast(ht, v.co, down, lambda n: n.z > 0.15)
                if h and h[0] < best[0]: best = (h[0], (mn, hn, tuple(round(c, 2) for c in h[1])))
            lo = min(v.co.z for v in b2.verts) - 1; xs = [v.co.x for v in b2.verts]; ys = [v.co.y for v in b2.verts]
            for v in HULL[hn].verts:        # hull corners rising into downward-facing faces of the moving part
                c = v.co
                if not (min(xs)-1 < c.x < max(xs)+1 and min(ys)-1 < c.y < max(ys)+1 and c.z > lo - 40): continue
                h = cast(mt, c, up, lambda n: n.z < -0.15)
                if h and h[0] < best[0]: best = (h[0], (mn, hn, tuple(round(k, 2) for k in h[1])))
    return round(best[0], 3), best[1]
upper = ["Upper_white", "Upper_ink", "Upper_teak"]
glued = upper + ["Lower_white", "Lower_blue_strut", "Lower_ink"]
heel = min(v.co.z for v in MOV["Mast"].verts)
tab = min(v.co.z for v in MOV["Shrouds"].verts)
cp = st["rig"]["chainplates"][0]
out = {"design_pose": {"mast_heel_z": round(heel, 3), "seam_z": 2.5, "frame_tab_bottom_z": round(tab, 3),
                        "chainplate_top_z": cp["top_z"], "chainplate_pocket_floor_z": round(cp["top_z"]-cp["pocket_depth"], 3),
                        "deck_collar_top_z": st["marks"]["deck_collar_top"], "home_bar_z": st["marks"]["home_bar_z"]}}
for tag, hs in (("upper_half_only", upper), ("glued_hull", glued)):
    out[tag] = {}
    for dz in (25.0, 10.0, 5.8, 2.0, 0.0):
        d, contact = free_drop(dz, hs)
        out[tag]["start %+.1f mm" % dz] = {"heel_z": round(heel+dz, 2), "can_drop_mm": d,
                                           "stops_at_dz": round(dz-d, 3), "first_contact": contact}
print("DROP", json.dumps(out, indent=1))
