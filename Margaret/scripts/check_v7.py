"""Assembled-geometry clearance checks for Margaret v7 (run in Blender with MARGARET_OUT)."""
import os, json, math, bpy, bmesh
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

OUT = os.environ["MARGARET_OUT"]
st = json.load(open(os.path.join(OUT, "stats.json")))
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)


def load(name):
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, name+".stl"))
    ob = bpy.context.selected_objects[0]
    ob.name = name
    return ob


class M:
    def __init__(self, ob, mat=None):
        me = ob.data
        self.verts = [(mat @ v.co) if mat is not None else v.co.copy() for v in me.vertices]
        self.tris = [tuple(p.vertices) for p in me.polygons]


def bm_of(ob, mat=None):
    return M(ob, mat)


def tree(m):
    return BVHTree.FromPolygons(m.verts, m.tris)


hull_names = ["Lower_blue", "Lower_white", "Lower_ink", "Upper_white", "Upper_ink", "Upper_teak", "Window_ink"]
hull = {n: load(n) for n in hull_names}
hull_trees = {n: tree(bm_of(o)) for n, o in hull.items()}
res = {}


def min_dist(points, trees, cap=5.0):
    best = (cap, None, None)
    for p in points:
        for n, t in trees.items():
            hit = t.find_nearest(p, cap)
            if hit[0] is not None and hit[3] < best[0]:
                best = (hit[3], n, tuple(round(c, 2) for c in p))
    return best


def overlaps(bm_a, trees):
    ta = tree(bm_a)
    return {n: len(ta.overlap(t)) for n, t in trees.items() if ta.overlap(t)}


# 1 rudder blade vs hull (stock passes through its bore)
rud = load("Rudder"); rbm = bm_of(rud)
rx = st["rudder_x"]
blade = [v for v in rbm.verts if math.hypot(v.x-rx, v.y) > 1.2]
d, n, p = min_dist(blade, hull_trees)
res["rudder"] = {"blade_min_gap_mm": round(d, 3), "nearest_part": n, "at": p,
                 "triangle_overlaps": overlaps(rbm, hull_trees)}

# 2 wheels vs binnacles/deck (stub sits in its bore)
for wn in ("Wheel_Port", "Wheel_Starboard"):
    w = load(wn); wbm = bm_of(w)
    wx, wy, wz = st["wheel"]["x"], (1 if wn.endswith("Port") else -1)*st["wheel"]["y"], st["wheel"]["z"]
    rim = [v for v in wbm.verts if math.hypot(v.y-wy, v.z-wz) > 1.3]
    d, n, p = min_dist(rim, hull_trees)
    res[wn] = {"rim_min_gap_mm": round(d, 3), "nearest_part": n, "triangle_overlaps": overlaps(wbm, hull_trees)}

for wn in ("WheelSpokes_Port", "WheelSpokes_Starboard"):
    res[wn] = {"triangle_overlaps": overlaps(bm_of(load(wn)), hull_trees)}
res["Rudder_ink_overlaps"] = overlaps(bm_of(load("Rudder_ink")), hull_trees)

# 2b printed rig: the shroud frame's tabs drop into the chainplate pockets and the display furler sits in the
# stemhead pocket with its tang in the masthead slot (rev18); none may touch the hull except through clearance gaps
rig = st["rig"]
shr = load("Shrouds"); sbm = bm_of(shr)
low = [v for v in sbm.verts if v.z < max(c["top_z"] for c in rig["chainplates"])+3.0]
d, n, p = min_dist(low, hull_trees, 3.0)
res["shrouds"] = {"triangle_overlaps": overlaps(sbm, hull_trees), "foot_and_tab_min_gap_mm": round(d, 3),
                  "nearest_part": n, "at": p}
fur = load("Furler"); fbm = bm_of(fur)
mast_ob = load("Mast"); mtree0 = {"Mast": tree(bm_of(mast_ob))}
mh = st["masthead"]
dbm = bm_of(load("Furler_ink"))              # drum + foot tab (navy) sit in the stemhead pocket
d2, n2, p2 = min_dist(dbm.verts, hull_trees, 3.0)
eye = [v for v in fbm.verts if v.z > mh["furler_eye_z"][0]-0.01 and v.x < mh["cap_x"][1]]
d, n, p = min_dist(eye, mtree0, 3.0)
res["furler"] = {"hull_overlaps": overlaps(fbm, hull_trees), "mast_overlaps": overlaps(fbm, mtree0),
                 "drum_overlaps": overlaps(dbm, hull_trees), "eye_min_gap_to_mast_mm": round(d, 3), "eye_at": p,
                 "drum_tab_min_gap_to_hull_mm": round(d2, 3), "foot_at": p2}
# rev23 fit path: the eye slides down the vertical pin while the foot tab slides down the pocket (the stay axis);
# for each foot travel u the furler is translated u up the axis and turned about the foot so the eye stays on the pin
A = Vector(st["furler"]["axis_foot"]); B = Vector(st["furler"]["axis_head"])
T = (B-A).normalized()
H0 = Vector((mh["pin_xc"], mh["pin_furler"][0], 0.5*sum(mh["furler_eye_z"])))
both = {**hull_trees, **mtree0}
sweep = {}
for u in [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 3.9, 4.5, 5.0]:
    F1 = A+T*u; H1 = H0+T*u
    a1 = math.atan2(H1.z-F1.z, H1.x-F1.x); r_ = (H1-F1).xz.length
    a2 = math.acos(max(-1, min(1, (H0.x-F1.x)/r_)))         # same radius, head back on the pin's x
    phi = a2-a1
    m = Matrix.Translation(F1) @ Matrix.Rotation(-phi, 4, "Y") @ Matrix.Translation(-F1) @ Matrix.Translation(T*u)
    mb = bm_of(fur, m); md = M.__new__(M); md.verts = [m @ v for v in dbm.verts]; md.tris = dbm.tris
    Hm = m @ H0
    sweep[u] = {"turn_deg": round(math.degrees(phi), 3), "eye_dx": round(Hm.x-H0.x, 3), "eye_lift": round(Hm.z-H0.z, 2),
                "pin_engaged_mm": round(mh["pin_furler"][1]-mh["pin_r"]*0+0-(mh["furler_eye_z"][0]+Hm.z-H0.z), 2),
                "overlaps": {**overlaps(mb, both), **{"drum_"+k: v for k, v in overlaps(md, both).items()}}}
res["furler_fit_path"] = sweep
def islands(name):
    ob = bpy.data.objects.get(name) or load(name)
    me = ob.data
    parent = list(range(len(me.vertices)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for e in me.edges:
        a, b = find(e.vertices[0]), find(e.vertices[1])
        if a != b:
            parent[a] = b
    comp = {}
    for v in me.vertices:
        comp.setdefault(find(v.index), []).append(v.co)
    small = []
    for c in comp.values():
        ext = [max(p[k] for p in c)-min(p[k] for p in c) for k in range(3)]
        if max(ext) < 0.6 or sorted(ext)[1] < 0.12:
            small.append({"at": [round(sum(p[k] for p in c)/len(c), 2) for k in range(3)],
                          "extent": [round(e, 3) for e in ext]})
    return {"components": len(comp), "tiny": small[:8], "tiny_count": len(small)}


res["islands"] = {n: islands(n) for n in ("Lower_ink", "Upper_ink", "Upper_teak", "Window_ink", "Lower_white",
                                          "Rudder_ink", "WheelSpokes_Port")}

rail_trees = {}
if isinstance(st.get("railings"), dict):
    # 2c rev 11 railings: every tab sits in an open pocket (lateral clearance, floor contact allowed); the fences
    # clear the deck, toe rail and fittings above the pads and do not hit the wheels, rig or furler
    rl = st["railings"]
    rail_bm = {n: bm_of(load(n)) for n in ("Rail_Port", "Rail_Starboard", "RailAft_Port", "RailAft_Starboard")}
    rail_trees = {n: tree(m) for n, m in rail_bm.items()}
    posts = [(x, rl["pads"][k]["pad_top"]) for x, k in zip(rl["posts_x"], [str(v) for v in rl["posts_x_prescale"]])]
    RD = rl["pocket"][3]


    def inside_hull(p):
        best = None
        for t in hull_trees.values():
            h = t.find_nearest(p, 3.0)
            if h[0] is not None and (best is None or h[3] < best[3]):
                best = h
        return best is not None and (p-best[0]).dot(best[1]) < 0


    rail_res = {}
    for n, m in rail_bm.items():
        if n.startswith("RailAft"):
            sgn = 1 if n.endswith("Port") else -1
            legs = [(sgn*y, pt) for y, pt in zip(rl["returns"]["legs_y"], rl["returns"]["pad_tops"])]
            foot_of = lambda v: min(legs, key=lambda L: abs(v.y-L[0]))[1]
        else:
            foot_of = lambda v: min(posts, key=lambda P: abs(v.x-P[0]))[1]
        tabs = [v for v in m.verts if abs(v.z-(foot_of(v)-RD)) < 0.03]
        body = [v for v in m.verts if v.z > foot_of(v)+0.5]
        floor_ok = all(v.z > foot_of(v)-RD-0.03 for v in m.verts)
        # the tab corners at mid-depth must be in air (an open pocket) with a lateral gap; the tab foot rests on the floor
        mids = [Vector((v.x, v.y, foot_of(v)-RD/2)) for v in tabs]
        dt, nt, pt = min_dist(mids, hull_trees, 1.0)
        df, _, _ = min_dist(tabs, hull_trees, 1.0)
        db, nb, pb = min_dist(body, hull_trees, 3.0)
        buried = sum(1 for p in mids if inside_hull(p))
        rail_res[n] = {"tab_vertices": len(tabs), "tab_min_side_gap_mm": round(dt, 3), "tab_nearest": nt, "tab_at": pt,
                       "tab_points_buried": buried, "tab_bottom_not_below_floor": floor_ok,
                       "tab_foot_to_floor_mm": round(df, 3),
                       "fence_min_gap_above_pads_mm": round(db, 3), "fence_nearest": nb, "fence_at": pb}
    others = {"Wheel_Port": tree(bm_of(bpy.data.objects["Wheel_Port"])),
              "Wheel_Starboard": tree(bm_of(bpy.data.objects["Wheel_Starboard"])),
              "Shrouds": tree(sbm), "Furler": tree(fbm), "Mast": mtree0["Mast"]}
    for n, m in rail_bm.items():
        d, on, p = min_dist(m.verts, others, 6.0)
        rail_res[n]["min_gap_to_rig_wheels_mm"] = round(d, 3); rail_res[n]["rig_nearest"] = on
        rail_res[n]["rig_overlaps"] = overlaps(m, others)
    res["railings"] = rail_res
else:
    res["railings"] = "removed in rev 12"

# 3 boom swing about the gooseneck neck (rev23 snap jaw)
mast = bpy.data.objects["Mast"]; mtree = {"Mast": tree(bm_of(mast)), "Shrouds": tree(sbm), **rail_trees}
boom = load("Boom")
px = st["gooseneck"]["neck_xc"]
swing = {}
for ang in range(-45, 50, 5):
    m = Matrix.Translation((px, 0, 0)) @ Matrix.Rotation(math.radians(ang), 4, "Z") @ Matrix.Translation((-px, 0, 0))
    bbm = bm_of(boom, m)
    d, _, _ = min_dist(bbm.verts, {**mtree, "Upper_white": hull_trees["Upper_white"]}, 3.0)
    ov = overlaps(bbm, {**mtree, "Upper_white": hull_trees["Upper_white"]})
    swing[ang] = {"min_gap": round(d, 3), "overlaps": ov}
res["boom_swing"] = swing
res["boom_free_range_deg"] = [min(a for a, v in swing.items() if not v["overlaps"]),
                              max(a for a, v in swing.items() if not v["overlaps"])]
gn = st["gooseneck"]; bz = [v.z for v in bm_of(boom).verts]
jaw_pts = [v for v in bm_of(boom).verts if v.x > px-2.5]
res["gooseneck"] = {"snap_interference_per_side_mm": round((2*gn["neck_r"]-gn["jaw_mouth"])/2, 3),
                    "boom_z": [round(min(bz), 2), round(max(bz), 2)], "neck_z": gn["neck_z"],
                    "vertical_play_mm": round(gn["neck_z"][1]-max(bz)+min(bz)-gn["neck_z"][0], 3),
                    "jaw_min_gap_to_mast_mm": round(min_dist(jaw_pts, {"Mast": mtree["Mast"]}, 2.0)[0], 3)}

# 4 mast heel in socket
res["mast_vs_hull_overlaps"] = overlaps(bm_of(mast), hull_trees)
d, n, p = min_dist([v for v in bm_of(mast).verts if v.z < 2.0], hull_trees, 2.0)
res["mast_heel_min_gap"] = {"gap": round(d, 3), "part": n, "at": p}

# 5 bulb cup vs fin cap
cap = load("Fin_cap"); cup = load("Ballast_cup")
mc, mk = bm_of(cup), bm_of(cap)
zsplit = st["bulb"]["split_z"]
pairs = tree(mc).overlap(tree(mk))
off = [(a, b) for a, b in pairs
       if not all(abs(mc.verts[i].z-zsplit) < 0.02 for i in mc.tris[a])
       or not all(abs(mk.verts[i].z-zsplit) < 0.02 for i in mk.tris[b])]
res["cup_cap_overlaps"] = {"total": len(pairs), "off_split_plane": len(off),
                           "examples": [[tuple(round(c, 2) for c in mc.verts[mc.tris[a][0]]),
                                         tuple(round(c, 2) for c in mk.verts[mk.tris[b][0]])] for a, b in off[:4]]}
mod = cup.modifiers.new("ix", "BOOLEAN"); mod.operation = "INTERSECT"; mod.object = cap; mod.solver = "EXACT"
ev = cup.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
bmx = bmesh.new(); bmx.from_mesh(me); res["cup_cap_intersection_mm3"] = round(abs(bmx.calc_volume()), 4); bmx.free()
ev.to_mesh_clear(); cup.modifiers.remove(mod)
res["keel_vs_hull_overlaps"] = overlaps(bm_of(cap), hull_trees)
hb_ = hull["Lower_blue"]
mod = cap.modifiers.new("kx", "BOOLEAN"); mod.operation = "INTERSECT"; mod.object = hb_; mod.solver = "EXACT"
ev = cap.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
bmx = bmesh.new(); bmx.from_mesh(me); res["keel_hull_intersection_mm3"] = round(abs(bmx.calc_volume()), 4); bmx.free()
ev.to_mesh_clear(); cap.modifiers.remove(mod)



# 6 rev 27: seam ring fit, socket wall, outer skin unchanged against the reference build, Windex sweep and balance
def inter_vol(a, b):
    mod = a.modifiers.new("ix", "BOOLEAN"); mod.operation = "INTERSECT"; mod.object = b; mod.solver = "EXACT"
    ev = a.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh()
    bmx = bmesh.new(); bmx.from_mesh(me); v = abs(bmx.calc_volume()); bmx.free()
    ev.to_mesh_clear(); a.modifiers.remove(mod)
    return round(v, 4)


def centroid(ob):
    me = ob.data; V = 0.0; C = Vector()
    for p in me.polygons:
        a, b, c = [me.vertices[i].co for i in p.vertices[:3]]
        v = a.dot(b.cross(c))/6.0; V += v; C += v*(a+b+c)/4.0
    return C/V, V


if os.path.exists(os.path.join(OUT, "Seam_ring.stl")):
    sr = st["seam_ring"]; ring = load("Seam_ring"); rm = bm_of(ring)
    z0, z1 = sr["z"]
    seat = [v for v in rm.verts if v.z < z0+0.3]
    # the ring's outer face has vertices only at its chamfer top and its top: sample it at five heights
    _fz = sorted({round(v.z, 3) for v in rm.verts})[1]
    face = [Vector((v.x, v.y, zz)) for v in rm.verts if abs(v.z-_fz) < 1e-3 for zz in (1.5, 2.0, 2.45, 3.0, 3.5)]
    top = [v for v in rm.verts if v.z > z1-0.05]
    res["seam_ring"] = {"intersection_mm3": {n: inter_vol(ring, o) for n, o in hull.items() if n.startswith(("Lower", "Upper"))},
                        "seat_min_gap": round(min_dist(seat, hull_trees, 2.0)[0], 3),
                        "face_min_gap": min_dist(face, hull_trees, 2.0),
                        "top_min_gap": min_dist(top, hull_trees, 2.0),
                        "x": [round(min(v.x for v in rm.verts), 2), round(max(v.x for v in rm.verts), 2)],
                        "z": [round(min(v.z for v in rm.verts), 3), round(max(v.z for v in rm.verts), 3)]}

    REF = os.environ.get("REF_OUT", os.path.join(os.path.dirname(os.path.abspath(OUT)), "v7u"))
    ref_trees = {}
    for n in hull_names:
        bpy.ops.wm.stl_import(filepath=os.path.join(REF, n+".stl"))
        o = bpy.context.selected_objects[0]; ref_trees[n] = tree(bm_of(o)); bpy.data.objects.remove(o)

    def hits(trees, org, d, far=200.0):
        out = []
        for t in trees.values():
            o = org.copy(); travelled = 0.0
            while travelled < far:
                loc, nor, _, dist = t.ray_cast(o, d, far-travelled)
                if loc is None:
                    break
                travelled += dist; out.append((travelled, nor.dot(d) < 0, nor.copy())); o = loc+d*1e-4; travelled += 1e-4
        return sorted(out, key=lambda h: h[0])

    def wall(trees, org, d):
        """first entry distance, outer normal and the solid run (all colour parts together) from there."""
        hs = hits(trees, org, d)
        if not hs:
            return None
        depth = 0; t_in = hs[0][0]; nrm = hs[0][2]
        for k, (t, enter, _) in enumerate(hs):
            depth += 1 if enter else -1
            if depth <= 0 and not (k+1 < len(hs) and hs[k+1][0]-t < 2e-3):
                return t_in, nrm, t-t_in
        return t_in, nrm, None

    drift = {"max_mm": 0.0, "at": None, "rays": 0, "missed_changed": 0}
    rays = [(Vector((x, s*80.0, z)), Vector((0, -s, 0))) for x in range(-98, 100, 2) for z in [k*0.5+0.01 for k in range(-10, 26)]
            for s in (1, -1)]
    rays += [(Vector((x, y, s*120.0)), Vector((0, 0, -s))) for x in range(-98, 100, 2) for y in range(-32, 34, 2) for s in (1, -1)]
    for org, d in rays:
        a, b = hits(ref_trees, org, d), hits(hull_trees, org, d)
        if bool(a) != bool(b):
            drift["missed_changed"] += 1; continue
        if a:
            drift["rays"] += 1
            e = abs(a[0][0]-b[0][0])
            if e > drift["max_mm"]:
                drift["max_mm"] = round(e, 4); drift["at"] = [round(c, 1) for c in (org+d*b[0][0])]
    res["outer_skin_vs_ref"] = drift

    band = {}
    for z in (z0+0.1, sr["seat_z"]-0.35, sr["seat_z"]+0.05, 2.0, st.get("seam", 2.5)-0.05, st.get("seam", 2.5)+0.05,
              3.2, sr["upper_step_z"]-0.05, sr["upper_step_z"]+0.3):
        worst = (99.0, None); worst_ref = (99.0, None)
        for x in [sr["x_faces"][0]+1+k for k in range(int(sr["x_faces"][1]-sr["x_faces"][0]-1))]:
            for s in (1, -1):
                org, d = Vector((x, s*80.0, z)), Vector((0, -s, 0))
                for trees, key in ((hull_trees, "new"), (ref_trees, "ref")):
                    w = wall(trees, org, d)
                    if not w or w[2] is None:
                        continue
                    n = w[1]; cos = abs(n.y)/max(math.hypot(n.x, n.y), 1e-6)
                    tn = w[2]*cos
                    if key == "new" and tn < worst[0]:
                        worst = (round(tn, 3), [x, s])
                    if key == "ref" and tn < worst_ref[0]:
                        worst_ref = (round(tn, 3), [x, s])
        band["z%.2f" % z] = {"min_wall_new": worst, "min_wall_v7u": worst_ref}
    res["socket_band_wall"] = band

if st.get("one_piece"):
    # rev 29: one-piece hull. The colour parts are solids and the cavity is a slicer modifier, so the designed wall is the
    # run from the skin to the cavity. Compared ray by ray with the two-piece reference (v7w): the skin must not move, and
    # no wall may get thinner than the reference except where the reference carried the old seam land / ring fill.
    REF = os.environ.get("REF_OUT", os.path.join(os.path.dirname(os.path.abspath(OUT)), "v7w"))
    ref_trees = {}
    for n in hull_names:
        bpy.ops.wm.stl_import(filepath=os.path.join(REF, n+".stl"))
        o = bpy.context.selected_objects[0]; ref_trees[n] = tree(bm_of(o)); bpy.data.objects.remove(o)
    bpy.ops.wm.stl_import(filepath=os.path.join(OUT, "_Cavity.stl"))
    _co = bpy.context.selected_objects[0]; cav_tree = {"Cavity": tree(bm_of(_co))}

    def first(trees, org, d, far=250.0):
        best = None
        for t in trees.values():
            loc, nor, _, dist = t.ray_cast(org, d, far)
            if loc is not None and (best is None or dist < best[0]):
                best = (dist, nor.copy())
        return best

    def ref_wall(org, d, far=250.0):
        """two-piece reference: first solid run (all colour parts) from the first hit."""
        hs = []
        for t in ref_trees.values():
            o = org.copy(); tr = 0.0
            while tr < far:
                loc, nor, _, dist = t.ray_cast(o, d, far-tr)
                if loc is None:
                    break
                tr += dist; hs.append((tr, nor.dot(d) < 0)); o = loc+d*1e-4; tr += 1e-4
        hs.sort()
        depth = 0
        for k, (t, enter) in enumerate(hs):
            depth += 1 if enter else -1
            if depth <= 0 and not (k+1 < len(hs) and hs[k+1][0]-t < 2e-3):
                return hs[0][0], t-hs[0][0]
        return (hs[0][0], None) if hs else None

    drift = {"max_mm": 0.0, "at": None, "rays": 0, "missed_changed": 0}
    bands = {}; thin_out = []
    rays = [(Vector((x, s*80.0, z)), Vector((0, -s, 0)), "side") for x in range(-98, 100, 2)
            for z in [k*0.5+0.01 for k in range(-24, 46)] for s in (1, -1)]
    rays += [(Vector((x, y, 120.0)), Vector((0, 0, -1)), "top") for x in range(-98, 100, 2) for y in range(-32, 34, 2)]
    rays += [(Vector((x, y, -120.0)), Vector((0, 0, 1)), "bottom") for x in range(-98, 100, 2) for y in range(-32, 34, 2)]
    for org, d, kind in rays:
        a, b = ref_wall(org, d), first(hull_trees, org, d)
        if bool(a) != bool(b):
            drift["missed_changed"] += 1; continue
        if not a:
            continue
        drift["rays"] += 1
        e = abs(a[0]-b[0])
        if e > drift["max_mm"]:
            drift["max_mm"] = round(e, 4); drift["at"] = [round(c, 1) for c in (org+d*b[0])]
        c = first(cav_tree, org, d)
        if c is None or a[1] is None or c[0] < b[0]:
            continue
        nrm = b[1]; cos = abs(nrm.dot(d))
        w_new, w_ref = (c[0]-b[0])*cos, a[1]*cos      # wall measured along the skin normal
        if w_new > 6.0 or w_ref > 6.0:                 # bosses, keels and solid fills: not a shell wall
            continue
        z = (org+d*b[0]).z
        key = kind if kind != "side" else ("side z<0.8" if z < 0.8 else "side z0.8-2.5" if z < 2.5 else "side z2.5-4" if z < 4.0 else "side z>4")
        B = bands.setdefault(key, {"n": 0, "min_new": (9.0, None), "min_ref": (9.0, None), "thinner_than_ref_by": (0.0, None)})
        B["n"] += 1
        at = [round(v, 1) for v in (org+d*b[0])]
        if w_new < B["min_new"][0]:
            B["min_new"] = (round(w_new, 3), at)
        if w_ref < B["min_ref"][0]:
            B["min_ref"] = (round(w_ref, 3), at)
        if w_ref-w_new > B["thinner_than_ref_by"][0]:
            B["thinner_than_ref_by"] = (round(w_ref-w_new, 3), at)
        # gate: away from the old seam zone (glue land z 1.3..3.7, ring fill up to z 7.5) no wall may lose more than 0.05
        if w_ref-w_new > 0.05 and not -0.6 < z < 7.6:
            thin_out.append((round(w_ref-w_new, 3), at, kind, round(w_new, 3), round(w_ref, 3)))
    res["outer_skin_vs_ref"] = drift
    res["one_piece_walls"] = bands
    res["one_piece_thinner_outside_seam_zone"] = {"count": len(thin_out), "worst": sorted(thin_out, reverse=True)[:8]}
    res["one_piece_ref"] = os.path.basename(REF)

if os.path.exists(os.path.join(OUT, "Windex.stl")):
    mh = st["masthead"]; wx = mh["windex"]; ax, ay = mh["pin_xc"], mh["pin_furler"][0]
    wob = load("Windex"); wm = bm_of(wob)
    C, V = centroid(wob)
    rig = {"Mast": mtree["Mast"] if "mtree" in globals() and "Mast" in mtree else tree(bm_of(load("Mast")))}
    for n in ("Furler", "Furler_ink", "Shrouds"):
        rig[n] = tree(bm_of(bpy.data.objects.get(n) or load(n)))
    for n in ("Display_sail", "Display_sail_ink"):
        f = os.path.join(OUT, "dsail", n+".stl")
        if os.path.exists(f):
            bpy.ops.wm.stl_import(filepath=f); o = bpy.context.selected_objects[0]; rig[n] = tree(bm_of(o))
    outer = [v for v in wm.verts if math.hypot(v.x-ax, v.y-ay) > wx["bore_r"]+0.35]
    worst = (9.0, None, None)
    for a in range(0, 360, 10):
        m = Matrix.Translation((ax, ay, 0)) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Translation((-ax, -ay, 0))
        d, n, p = min_dist([m @ v for v in outer], rig, 3.0)
        if d < worst[0]:
            worst = (round(d, 3), n, a)
    mast_ob = bpy.data.objects.get("Mast") or load("Mast")
    res["windex"] = {"mass_g_solid": round(V/1000*1.24, 3), "com_offset_from_pin_mm": round(math.hypot(C.x-ax, C.y-ay), 3),
                     "com_dx_dy": [round(C.x-ax, 3), round(C.y-ay, 3)], "com_z": round(C.z, 2),
                     "sweep_min_gap": {"gap": worst[0], "part": worst[1], "angle_deg": worst[2]},
                     "intersection_with_mast_mm3": inter_vol(wob, mast_ob),
                     "length_mm": round(max(v.x for v in wm.verts)-min(v.x for v in wm.verts), 2)}

print("CHECK", json.dumps(res, indent=1))
json.dump(res, open(os.path.join(OUT, "checks.json"), "w"), indent=1)
