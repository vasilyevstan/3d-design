"""Does slicer support land inside any small enclosed pocket/bore of a part (what jammed the v7m mast)?
Maps every support extrusion segment of the sliced multi-plate 3MF back to model coordinates and casts 4 horizontal
(bed-plane) rays; a support point walled in on all 4 sides within 4 mm is 'pocketed'. Clusters are reported per part.
Run: ASM_TAG=v7o blender -b --factory-startup -P review19/support_pockets.py"""
import os, re, json, math, bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
TAG = os.environ.get("ASM_TAG", "v7o"); D = os.path.join(os.getcwd(), "yacht-build", TAG)
lay = json.load(open(os.path.join(D, "plate", "layout.json")))
PARTS = {"Hull_upper": ["Upper_white", "Upper_teak", "Upper_ink", "Window_ink"], "Hull_lower": ["Lower_blue", "Lower_white", "Lower_ink"]}


def tree(names):
    V, T = [], []
    for n in names:
        p = os.path.join(D, n+".stl")
        if not os.path.exists(p):
            continue
        bpy.ops.wm.stl_import(filepath=p); o = bpy.context.selected_objects[0]; m = o.data; b = len(V)
        V += [tuple(v.co) for v in m.vertices]; T += [tuple(i+b for i in f.vertices) for f in m.polygons]
        bpy.data.objects.remove(o)
    return BVHTree.FromPolygons(V, T)


out = {}
for obj in list(lay):
    names = PARTS.get(obj, [obj])
    if not any(os.path.exists(os.path.join(D, n+".stl")) for n in names):
        continue
    L = lay[obj]; R = np.array(L["rotation"])[:3, :3]; off = np.array(L["offset"]); bx = L["box"]
    t = tree(names); pts = []; z = 0.0; feat = ""; x = y = 0.0
    for line in open(os.path.join(D, "plate", "x", "Metadata", "plate_%d.gcode" % L["plate"])):
        if line.startswith("; Z_HEIGHT:"): z = float(line.split(":")[1]); continue
        if line.startswith("; FEATURE:"): feat = line.split(":", 1)[1].strip(); continue
        if not line.startswith("G1"): continue
        mx = re.search(r" X([-\d.]+)", line); my = re.search(r" Y([-\d.]+)", line); me = re.search(r" E([-\d.]+)", line)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if "upport" in feat and me and float(me.group(1)) > 0:
            cx, cy = (x+nx)/2, (y+ny)/2
            if bx[0]-1 < cx < bx[2]+1 and bx[1]-1 < cy < bx[3]+1:
                pts.append((cx, cy, z, math.hypot(nx-x, ny-y)))
        x, y = nx, ny
    pocket = []
    dirs = [R.T@np.array(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0))]
    for cx, cy, cz, Lseg in pts:
        p = R.T@(np.array((cx, cy, cz))-off)
        if all(t.ray_cast(Vector(p), Vector(d), 4.0)[0] is not None for d in dirs):
            pocket.append((p, Lseg, cz))
    cl = []
    for p, Lseg, cz in pocket:
        for c in cl:
            if np.linalg.norm(c["c"]-p) < 4.0:
                c["n"] += 1; c["mm"] += Lseg; c["zmax"] = max(c["zmax"], cz); break
        else:
            cl.append({"c": p, "n": 1, "mm": Lseg, "zmax": cz})
    out[obj] = {"plate": L["plate"], "support_segments": len(pts), "pocketed_segments": len(pocket),
                "clusters_model_xyz": [{"at": [round(float(v), 1) for v in c["c"]], "support_mm": round(c["mm"], 1),
                                        "up_to_bed_z": round(c["zmax"], 2)} for c in cl]}
    print("POCKET", obj, json.dumps(out[obj]), flush=True)
json.dump(out, open(os.path.join(D, "support_pockets.json"), "w"), indent=1)
print("POCKETS DONE")


# decisive test: support material lying where a mating part sits once assembled
def inside(t, p):
    hit = t.find_nearest(Vector(p))
    return hit[0] is not None and (Vector(p)-hit[0]).dot(hit[1]) < 0 and hit[3] < 3.0


mates = {n: tree([n]) for n in ("Fin_cap", "Mast", "Shrouds", "Rudder", "Furler")}
st = json.load(open(os.path.join(D, "stats.json"))); SEAM_Z = 2.5
inter = {}
for obj in ("Hull_upper", "Hull_lower"):
    L = lay[obj]; R = np.array(L["rotation"])[:3, :3]; off = np.array(L["offset"]); bx = L["box"]
    z = 0.0; feat = ""; x = y = 0.0; found = {}
    for line in open(os.path.join(D, "plate", "x", "Metadata", "plate_%d.gcode" % L["plate"])):
        if line.startswith("; Z_HEIGHT:"): z = float(line.split(":")[1]); continue
        if line.startswith("; FEATURE:"): feat = line.split(":", 1)[1].strip(); continue
        if not line.startswith("G1"): continue
        mx = re.search(r" X([-\d.]+)", line); my = re.search(r" Y([-\d.]+)", line); me = re.search(r" E([-\d.]+)", line)
        nx = float(mx.group(1)) if mx else x; ny = float(my.group(1)) if my else y
        if "upport" in feat and me and float(me.group(1)) > 0 and bx[0]-1 < nx < bx[2]+1 and bx[1]-1 < ny < bx[3]+1:
            for k in range(3):
                q = (k+0.5)/3; p = R.T@(np.array((x+(nx-x)*q, y+(ny-y)*q, z-0.08))-off)
                who = [n for n, t in mates.items() if inside(t, p)]
                if any(math.hypot(p[0]-lx, p[1]-ly) < 1.0 and abs(p[2]-SEAM_Z) < 3.25 for lx, ly in st["lugs"]):
                    who.append("lug_pin")
                for n in who:
                    f = found.setdefault(n, {"pts": 0, "bed_z": [99, -99], "model_x": [999, -999]})
                    f["pts"] += 1; f["bed_z"] = [min(f["bed_z"][0], z), max(f["bed_z"][1], z)]
                    f["model_x"] = [round(min(f["model_x"][0], p[0]), 1), round(max(f["model_x"][1], p[0]), 1)]
        x, y = nx, ny
    inter[obj] = found
    print("INTERFERE", obj, json.dumps(found), flush=True)
out["support_inside_mating_parts"] = inter
json.dump(out, open(os.path.join(D, "support_pockets.json"), "w"), indent=1)
print("INTERFERE DONE")
