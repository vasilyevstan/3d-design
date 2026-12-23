"""N7 R7 views helper: build the AFTER scene from the published N6 blend (never saved over), measure world bogie angles and
mesh clashes in the posed stand scene.
usage: Blender -b --factory-startup PUBLISHED.blend --python-exit-code 1 -P n7_views_build.py -- N7R1_DIR VIEWS_DIR
- Stand scene: display rig D15 -> D8 (run4/d8.json), stand mesh -> run4/stand.npz (display world frame), N6 gear legs/wheels/
  bogies moved to a hidden collection, N7 u1 stand units (body frame x K, rig-parented like the airframe) added, N-doors kept
  (P6 nose aft-door pair, unchanged by the ruling). Camera 'stand-side' is pinned to its published WORLD matrix (level port
  elevation, stand base fixed in frame); all other cameras stay rig-parented as published (body-relative).
- Table scene: same swap with the *-table units at identity (body frame = table frame); adds 'gear-nose (table)' = the
  published gear-nose camera's rig-local matrix in the table frame (same convention as gear-body/gear-wing (table)).
Writes VIEWS_DIR/world-angles.json, VIEWS_DIR/clashes.json, VIEWS_DIR/n7-r1-scene.blend. No mesh of the model is changed."""
import sys, json, math
from pathlib import Path
import numpy as np, bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index("--")+1:]
N7, OUT = Path(a[0]), Path(a[1]); OUT.mkdir(parents=True, exist_ok=True)
PARTS = N7/"units/u1/parts"
DJ = json.load(open(N7/"stand/run4/d8.json")); UJ = json.load(open(N7/"units/u1/units.json"))
D8, D15 = Matrix(DJ["D8"]), Matrix(DJ["D15"])
SC, TB = bpy.data.scenes["Stand (take-off)"], bpy.data.scenes["Table (level set)"]
rig = bpy.data.objects["Display rig (stand base level)"]
SC.view_layers[0].update(); TB.view_layers[0].update()  # the non-active scene's matrix_world is stale at load
dev = lambda A, B: max(abs(A[i][j]-B[i][j]) for i in range(4) for j in range(4))
if dev(rig.matrix_world, D15) > 2e-3: raise RuntimeError("published rig is not D15: %s" % rig.matrix_world)
MAT = {"white": bpy.data.materials["AMS 1 warm white"], "charcoal": bpy.data.materials["AMS 2 charcoal"],
       "alloy": bpy.data.materials["AMS 3 alloy"]}
UNITS = ("N", "WR", "WL", "BR", "BL")
OLD_S = ["N-leg", "N-wheels"] + ["%s-leg" % u for u in UNITS[1:]] + ["%s-bogie-T" % u for u in UNITS[1:]]
OLD_T = ["N-leg.001", "N-wheels.001"] + ["%s-leg.001" % u for u in UNITS[1:]] + ["%s-bogie" % u for u in UNITS[1:]]

cam_w0 = {o.name: o.matrix_world.copy() for o in SC.objects if o.type == "CAMERA"}
cam_local = {k: D15.inverted() @ M for k, M in cam_w0.items()}
# convention check: published table close-up cameras == rig-local matrices of the stand ones
for k in ("gear-body", "gear-wing"):
    d = dev(bpy.data.objects[k + " (table)"].matrix_basis, cam_local[k])
    if d > 2e-3: raise RuntimeError("table camera convention differs for %s: %.4f" % (k, d))
stand = bpy.data.objects["Stand"]
if dev(stand.matrix_world, Matrix.Identity(4)) > 2e-3: raise RuntimeError("published Stand is not at world identity")


def hide_old(scene, names, cname):
    c = bpy.data.collections.new(cname); scene.collection.children.link(c)
    for n in names:
        o = bpy.data.objects[n]
        for uc in list(o.users_collection): uc.objects.unlink(o)
        c.objects.link(o)
    c.hide_render = True; c.hide_viewport = True
    return c


def mesh_obj(coll, name, v, f, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v, float).tolist(), [], np.asarray(f, int).tolist())
    me.validate(); me.update(); me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob); return ob


# ---------------- stand scene ----------------
hide_old(SC, OLD_S, "N6 gear k16 (replaced by N7, hidden)")
rig.matrix_world = D8; SC.view_layers[0].update()
if dev(rig.matrix_world, D8) > 1e-5: raise RuntimeError("rig not at D8")
sd = np.load(N7/"stand/run4/stand.npz")
old_me = stand.data; new_me = bpy.data.meshes.new("Stand N7 D8 run4")
new_me.from_pydata(sd["v"].astype(float).tolist(), [], sd["f"].astype(int).tolist()); new_me.validate(); new_me.update()
new_me.materials.append(old_me.materials[0]); stand.data = new_me
stand.matrix_world = Matrix.Identity(4)
camS = bpy.data.objects["stand-side"]; camS.matrix_world = cam_w0["stand-side"]
camS["n7_note"] = "pinned to the published N6 world matrix (level port elevation); other cameras ride with the rig"
SC.view_layers[0].update()
if dev(stand.matrix_world, Matrix.Identity(4)) > 1e-5 or dev(camS.matrix_world, cam_w0["stand-side"]) > 1e-4:
    raise RuntimeError("stand / stand-side not pinned")
cS = bpy.data.collections.new("N7 gear | stand set (r1 u1, extended, D8)"); SC.collection.children.link(cS)
obS = {}
for u in UNITS:
    for col in ("white", "alloy", "charcoal"):
        d = np.load(PARTS/("%s-stand-%s.npz" % (u, col)))
        ob = mesh_obj(cS, "N7 %s-stand %s" % (u, col), d["v"], d["f"], MAT[col])
        ob.parent = rig; ob.matrix_parent_inverse = Matrix.Identity(4); ob.matrix_basis = Matrix.Identity(4)
        obS[(u, col)] = (ob, d["v"].astype(float), d["f"].astype(int))
SC.view_layers[0].update()
Mr = rig.matrix_world.copy()

# ---------------- table scene ----------------
hide_old(TB, OLD_T, "N6 gear k16 (replaced by N7, hidden) (table)")
cT = bpy.data.collections.new("N7 gear | table set (r1 u1, static)"); TB.collection.children.link(cT)
obT = {}
for u in UNITS:
    for col in ("white", "alloy", "charcoal"):
        d = np.load(PARTS/("%s-table-%s.npz" % (u, col)))
        obT[(u, col)] = (mesh_obj(cT, "N7 %s-table %s" % (u, col), d["v"], d["f"], MAT[col]), d["v"].astype(float), d["f"].astype(int))
src = bpy.data.objects["gear-nose"]
cam = bpy.data.objects.new("gear-nose (table)", src.data.copy())
bpy.data.collections["Cameras (table)"].objects.link(cam); cam.matrix_world = cam_local["gear-nose"]
cam["n7_note"] = "published gear-nose rig-local matrix in the table frame (same convention as gear-body/gear-wing (table))"
TB.view_layers[0].update()

# ---------------- world bogie angles (posed stand scene, tyre-mesh centres) ----------------
def tyre_centres(u, M, key):
    ob, vb, _ = key[(u, "charcoal")]
    W = np.array(ob.matrix_world); vw = vb @ W[:3, :3].T + W[:3, 3]
    rows = []
    for ax in UJ["%s-%s" % (u, "stand" if key is obS else "table")]["axles"]:
        aw = np.array(M @ Vector(ax))
        dxz = np.hypot(vw[:, 0]-aw[0], vw[:, 2]-aw[2]); sel = (dxz < 3.3) & (np.abs(vw[:, 1]-aw[1]) < 4.5)
        s = vw[sel]
        cw = np.array([(s[:, 0].min()+s[:, 0].max())/2, s[:, 1].mean(), (s[:, 2].min()+s[:, 2].max())/2])
        Mi = np.array(M.inverted()); cb = Mi[:3, :3] @ cw + Mi[:3, 3]
        rows.append(dict(design_body=[round(float(x), 4) for x in ax], design_world=[round(float(x), 4) for x in aw], mesh_world=[round(float(x), 4) for x in cw],
                         mesh_body=[round(float(x), 4) for x in cb], n_vertices=int(sel.sum()), dia_x=round(float(s[:, 0].max()-s[:, 0].min()), 3),
                         dia_z=round(float(s[:, 2].max()-s[:, 2].min()), 3)))
    return rows


ang = lambda p, q: math.degrees(math.atan2(q[2]-p[2], q[0]-p[0]))  # front p, aft q; + = front axle low
pitch = math.degrees(math.atan2(-Mr[2][0], Mr[0][0]))
res = dict(source="posed after scene (rig = D8 from run4/d8.json); axle centres = x/z mid-extent of each axle's two charcoal tyres "
                  "in world, selected within 3.3 mm (xz) of the design axle; + = front axle low",
           pitch_deg=round(pitch, 4), targets=dict(WLG=[11.0, 0.5], BLG=[6.0, 0.5]), bogies={})
for u in ("WR", "WL", "BR", "BL"):
    rows = tyre_centres(u, Mr, obS)
    f, b = rows[0], rows[-1]
    wa, ta = ang(f["mesh_world"], b["mesh_world"]), ang(f["mesh_body"], b["mesh_body"])
    xs = np.array([r["mesh_world"][0] for r in rows]); zs = np.array([r["mesh_world"][2] for r in rows])
    fit = math.degrees(math.atan(np.polyfit(xs, zs, 1)[0])) if len(rows) > 2 else wa
    tgt = res["targets"]["WLG" if u[0] == "W" else "BLG"]
    res["bogies"][u] = dict(world_front_low_deg=round(float(wa), 3), world_fit_deg=round(float(fit), 3), body_trim_deg=round(float(ta), 3),
                            design_world_deg=round(ang(f["design_world"], b["design_world"]), 3),
                            pass_target=bool(abs(wa-tgt[0]) <= tgt[1]), axles=rows)
n = tyre_centres("N", Mr, obS)[0]; res["NLG_axle"] = n
res["table_level"] = {u: round(float(ang(*[r["mesh_body"] for r in (lambda rr: (rr[0], rr[-1]))(tyre_centres(u, Matrix.Identity(4), obT))])), 3)
                      for u in ("WR", "WL", "BR", "BL")}
json.dump(res, open(OUT/"world-angles.json", "w"), indent=1)
for u, r in res["bogies"].items():
    print("WORLD %s front-low %.2f deg (fit %.2f, body trim %.2f) target %s -> %s" % (u, r["world_front_low_deg"], r["world_fit_deg"],
          r["body_trim_deg"], res["targets"]["WLG" if u[0] == "W" else "BLG"], "PASS" if r["pass_target"] else "FAIL"))
print("PITCH %.3f  NLG axle body %s  table bogies %s" % (pitch, n["mesh_body"], res["table_level"]))


# ---------------- clash scan (triangle overlaps, world frame) ----------------
def bvh_of(ob, vb=None, fb=None):
    if vb is None:
        me = ob.data; vb = np.empty((len(me.vertices), 3)); me.vertices.foreach_get("co", vb.ravel())
        me.calc_loop_triangles(); fb = np.empty((len(me.loop_triangles), 3), int); me.loop_triangles.foreach_get("vertices", fb.ravel())
    W = np.array(ob.matrix_world); vw = vb @ W[:3, :3].T + W[:3, 3]
    return BVHTree.FromPolygons([tuple(p) for p in vw], [tuple(t) for t in fb], epsilon=0.0), vb, fb


def scan(scene, units, statics, tag):
    out = []
    unit_b = {k: bvh_of(o, v, f) for k, (o, v, f) in units.items()}
    for sname in statics:
        so = bpy.data.objects[sname]
        if so.type != "MESH" or so.hide_render: continue
        sb = bvh_of(so)[0]
        for k, (ub, vb, fb) in unit_b.items():
            ov = ub.overlap(sb)
            if ov:
                ti = np.array(sorted({i for i, _ in ov})); c = vb[fb[ti]].mean(1)
                out.append(dict(scene=tag, unit="%s %s" % k, other=sname, pairs=len(ov), body_x=[round(float(c[:, 0].min()), 2), round(float(c[:, 0].max()), 2)],
                                body_z=[round(float(c[:, 2].min()), 2), round(float(c[:, 2].max()), 2)]))
    ks = list(unit_b)
    for i, k1 in enumerate(ks):
        for k2 in ks[i+1:]:
            if k1[0] == k2[0]: continue
            ov = unit_b[k1][0].overlap(unit_b[k2][0])
            if ov: out.append(dict(scene=tag, unit="%s %s" % k1, other="%s %s" % k2, pairs=len(ov)))
    return out


air_s = [o.name for c in ("Airframe", "Gear down (legs glued)") for o in bpy.data.collections[c].objects] + ["Stand"]
air_t = [o.name for c in ("Airframe (table)", "Gear down (legs glued) (table)") for o in bpy.data.collections[c].objects] + ["Table"]
cl = scan(SC, obS, air_s, "stand") + scan(TB, obT, air_t, "table")
json.dump(cl, open(OUT/"clashes.json", "w"), indent=1)
for r in cl: print("CLASH", r)
print("CLASH rows", len(cl))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"n7-r1-scene.blend"), check_existing=False)
print("SAVED", OUT/"n7-r1-scene.blend")
