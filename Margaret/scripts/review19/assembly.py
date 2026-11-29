"""Rev 19: can the printed parts actually be put together?  Sweeps every part along its real fitting path, in the
README order, against everything already fitted, and checks the sail tie points.

  ASM_TAG=v7o blender -b --factory-startup -P review19/assembly.py      -> yacht-build/<tag>/assembly.json

Each joint is swept twice: as modelled (grow 0) and with the moving part grown 0.1 mm along its vertex normals, a
stand-in for as-printed oversize (elephant foot, seam blobs, over-extrusion).  'free' means no triangle of the moving
part intersects a fixed part at any step of the path.
"""
import os, json, math, bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

TAG = os.environ.get("ASM_TAG", "v7o")
D = os.path.join(os.getcwd(), "yacht-build", TAG)
st = json.load(open(os.path.join(D, "stats.json")))
# optional: rig (mast, shroud frame, furler, boom, display sail) from another version, e.g. v7o rig on a v7m hull
RIG = os.environ.get("ASM_RIG_TAG", TAG); DR = os.path.join(os.getcwd(), "yacht-build", RIG)
stR = json.load(open(os.path.join(DR, "stats.json")))
RIG_PARTS = {"Mast", "Shrouds", "Furler", "Furler_ink", "Boom"}
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)


def load(name, sub=""):
    bpy.ops.wm.stl_import(filepath=os.path.join(DR if (name in RIG_PARTS or sub) else D, sub, name+".stl"))
    ob = bpy.context.selected_objects[0]; ob.name = name
    me = ob.data
    V = np.array([v.co[:] for v in me.vertices]); N = np.array([v.normal[:] for v in me.vertices])
    T = [tuple(p.vertices) for p in me.polygons]
    return {"V": V, "N": N, "T": T}


def group(*names, sub=""):
    parts = [load(n, sub) for n in names]
    V, N, T, o = [], [], [], 0
    for p in parts:
        V.append(p["V"]); N.append(p["N"]); T += [tuple(i+o for i in t) for t in p["T"]]; o += len(p["V"])
    return {"V": np.vstack(V), "N": np.vstack(N), "T": T}


def tree(V, T):
    return BVHTree.FromPolygons([Vector(v) for v in V], T)


def moved(g, M, grow=0.0):
    V = g["V"]+grow*g["N"] if grow else g["V"]
    return V@M[:3, :3].T+M[:3, 3]


def T4(R=np.eye(3), t=(0, 0, 0)):
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M


def hits(g, M, fixed, grow=0.0):
    tm = tree(moved(g, M, grow), g["T"])
    out = {}
    for n, t in fixed.items():
        k = len(tm.overlap(t))
        if k:
            out[n] = k
    return out


def sweep(name, g, fixed, poses, grows=(0.0, 0.1), note=""):
    out = {"note": note, "steps": len(poses)}
    for gr in grows:
        bad = []
        for lab, M in poses:
            h = hits(g, M, fixed, gr)
            if h:
                bad.append({"at": lab, "hits": h})
        out["grow_%.2f" % gr] = {"free": not bad, "blocked_steps": len(bad), "first_blocked": bad[:3]}
    print("SWEEP", name, json.dumps({k: v["free"] for k, v in out.items() if isinstance(v, dict)}), flush=True)
    return out


def steps(a, b=0.05, h=0.1):
    return list(np.r_[np.arange(a, b, -h), b])


res = {"tag": TAG, "rig_tag": RIG}
L = group("Lower_blue", "Lower_white", "Lower_ink")
U = group("Upper_white", "Upper_ink", "Upper_teak", "Window_ink")
tL, tU = tree(L["V"], L["T"]), tree(U["V"], U["T"])
hull = {"lower": tL, "upper": tU}
zmin_hull = float(L["V"][:, 2].min())

# 1 upper half lowered onto the lower half (lug pins are loose rods, not modelled); stop 0.05 mm above the seam
res["1_hull_halves"] = sweep("hull", U, {"lower": tL}, [("+%.2f" % z, T4(t=(0, 0, z))) for z in steps(8.0, 0.05, 0.25)],
                             grows=(0.0,), note="upper half lowered straight onto the lower half")

# 2 fin tenon pushed up into its socket (hull upside down)
fin = group("Fin_cap"); travel = float(fin["V"][:, 2].max()-zmin_hull)+1.0
res["2_fin"] = sweep("fin", fin, hull, [("-%.2f" % z, T4(t=(0, 0, -z))) for z in steps(travel)],
                     note="fin tenon pushed straight up into the hull socket, travel %.1f mm" % travel)
tF = tree(fin["V"], fin["T"])

# 3 rudder stock pushed up through its tube from below, into the modelled seated pose
rud = group("Rudder", "Rudder_ink"); travel = float(rud["V"][:, 2].max()-zmin_hull)+1.0
res["3_rudder"] = sweep("rudder", rud, hull, [("-%.2f" % z, T4(t=(0, 0, -z))) for z in steps(travel, 0.0)],
                        note="rudder stock pushed up through the tube from below, travel %.1f mm" % travel)

# 4 wheels: stub axle along x into the binnacle bore
w = st["wheel"]
for side, sy in (("Port", 1), ("Starboard", -1)):
    g = group("Wheel_"+side, "WheelSpokes_"+side)
    r = np.hypot(g["V"][:, 1]-sy*w["y"], g["V"][:, 2]-w["z"])
    stub, rim = g["V"][r < 0.85], g["V"][r > 1.3]
    sgn = 1.0 if stub[:, 0].mean() > rim[:, 0].mean() else -1.0
    tip = stub[:, 0].max() if sgn > 0 else stub[:, 0].min()
    face = rim[:, 0].max() if sgn > 0 else rim[:, 0].min()
    length = float(abs(tip-face)); travel = length+1.0
    res["4_wheel_"+side] = sweep("wheel_"+side, g, hull, [("%.2f" % z, T4(t=(-sgn*z, 0, 0))) for z in steps(travel, 0.0)],
                                 note="stub axle pushed along %sx into the binnacle bore" % ("+" if sgn > 0 else "-"))
    res["4_wheel_"+side]["stub_beyond_rim_mm"] = round(length, 2)

# 5 ballast cup pressed onto the fin cap (posts up into the cap holes); stop 0.05 mm below the glue plane
cup = group("Ballast_cup")
res["5_cup"] = sweep("cup", cup, {"fin_cap": tF}, [("-%.2f" % z, T4(t=(0, 0, -z))) for z in steps(4.0)],
                     note="cup pushed straight up onto the fin cap")

# 6 mast with its shroud frame (one print) lowered into the socket while the frame tabs drop into the chainplates
mast = group("Mast", "Shrouds")
rig = stR["rig"]
travel = 23.2-rig["mast_heel_z"]+1.0
res["6_mast"] = sweep("mast", mast, dict(hull, fin=tF), [("+%.2f" % z, T4(t=(0, 0, z))) for z in steps(travel)],
                      note="mast + shroud frame lowered straight down from %.1f mm" % travel)
tM = tree(mast["V"], mast["T"])

# 7 boom at its lashed pose; 8 display sail at its tied pose
boom = group("Boom"); tB = tree(boom["V"], boom["T"])
res["7_boom_pose_hits"] = hits(boom, T4(), dict(hull, mast=tM))
sail = group("Display_sail", "Display_sail_ink", sub="dsail")
res["8_sail_pose"] = {"hits": hits(sail, T4(), dict(hull, mast=tM, boom=tB)),
                      "z_range": [round(float(sail["V"][:, 2].min()), 2), round(float(sail["V"][:, 2].max()), 2)],
                      "x_range": [round(float(sail["V"][:, 0].min()), 2), round(float(sail["V"][:, 0].max()), 2)],
                      "y_range": [round(float(sail["V"][:, 1].min()), 3), round(float(sail["V"][:, 1].max()), 3)]}


def clear_ray(t, o, d, length):
    return t.ray_cast(Vector(o), Vector(d), length)[0] is None


mz = rig["masthead_hole_z"]; xa = rig["mast_aft_x"]
# the stay hole runs fore-aft (rod along x, d 0.84 at y 0): cast along +x through the masthead
res["9_masthead_hole"] = {"z": mz, "axis": "x", "d_mm": 0.84,
                          "through_on_axis": clear_ray(tM, (xa-3.0, 0.0, mz), (1, 0, 0), 12.0),
                          "blocked_at_y_0.6": not clear_ray(tM, (xa-3.0, 0.6, mz), (1, 0, 0), 12.0),
                          "blocked_at_z_0.6": not clear_ray(tM, (xa-3.0, 0.0, mz+0.6), (1, 0, 0), 12.0)}
res["9_boom_holes_through"] = {k: clear_ray(tB, (x, 0.0, 60.0), (0, 0, -1), 30.0) for k, x in rig["boom_holes_x"].items()}


def section_parts(g, z):
    P = g["V"][np.array(g["T"])]; s = P[:, :, 2]-z
    keep = ~((s > 0).all(1) | (s < 0).all(1))
    segs = []
    for tri, ss in zip(P[keep], s[keep]):
        pts = []
        for i in range(3):
            a, b = tri[i], tri[(i+1) % 3]; sa, sb = ss[i], ss[(i+1) % 3]
            if sa*sb < 0:
                q = sa/(sa-sb); pts.append(a+q*(b-a))
            elif sa == 0:
                pts.append(a)
        if len(pts) >= 2:
            segs.append((pts[0][:2], pts[1][:2]))
    key = lambda p: (round(float(p[0]), 4), round(float(p[1]), 4))
    par = {}

    def f(a):
        par.setdefault(a, a)
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for a, b in segs:
        ra, rb = f(key(a)), f(key(b))
        if ra != rb:
            par[ra] = rb
    comp = {}
    for a, b in segs:
        comp.setdefault(f(key(a)), []).extend([a, b])
    return [np.array(c) for c in comp.values()]


def loop_room(z):
    """Gap (mm) between the mast outline and the nearest other outline (shroud frame, spreader) at height z;
    None = no mast section; 0 = joined, a loop cannot pass round the mast alone."""
    comps = section_parts(mast, z)
    ax = rig["mast_aft_x"]+0.8
    holds = lambda c: c[:, 0].min() <= ax <= c[:, 0].max() and c[:, 1].min() <= 0 <= c[:, 1].max()
    mc = [c for c in comps if holds(c)]
    if not mc:
        return None
    m = np.vstack(mc); others = [c for c in comps if not holds(c)]
    if not others:
        return 99.0
    o = np.vstack(others)
    return round(float(np.sqrt(((m[:, None, :]-o[None, :, :])**2).sum(-1)).min()), 3)


sl = st["sail"]; z0 = sl["tack_z"]-3.0
holes = json.load(open(os.path.join(D, "dsail", "display_sail.json")))["holes"]
ties = []
for h in holes:
    z = z0+h["v"]; x = sl["luff_x"]-h["u"]
    ties.append({"hole": h["name"], "z": round(z, 2), "x": round(x, 2), "d": h["d"],
                 "loop_gap_to_frame_mm": loop_room(z) if h["name"] in ("luff", "tack") else None,
                 "in_spreader_root_band": any(a <= z <= b for a, b in st["luff_tie_z_avoid"]),
                 "gap_hole_centre_to_mast_mm": round(tM.find_nearest(Vector((x, 0.0, z)), 500.0)[3], 2)})
res["10_sail_ties"] = ties
hz = z0+[h for h in holes if h["name"] == "head"][0]["v"]
res["10_head_hole_below_masthead_hole_mm"] = round(rig["masthead_hole_z"]-hz, 2)
res["10_clew_hole_vs_boom_hole1_x_mm"] = round(sl["luff_x"]-[h for h in holes if h["name"] == "clew"][0]["u"]-rig["boom_holes_x"]["clew"], 2)

# 11 furler: the foot tab slides in its stemhead pocket (along the stay); the head goes where the hand puts it.
fu = stR["furler"]
F, H = np.array(fu["axis_foot"]), np.array(fu["axis_head"])
u = (H-F)/np.linalg.norm(H-F); r0 = H-F; Lr = float(np.linalg.norm(r0))
furl = group("Furler", "Furler_ink")


def rot_between(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); v = np.cross(a, b); c = float(a@b)
    if np.linalg.norm(v) < 1e-12:
        return np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3)+K+K@K/(1+c)


def pose_head(d):
    """Rigid pose with the head axis point moved by d and the foot axis point slid s along the stay line."""
    w = r0+np.asarray(d, float); bq = -2*float(u@w); cq = float(w@w)-Lr*Lr
    sq = math.sqrt(max(bq*bq-4*cq, 0.0)); s = min(((-bq-sq)/2, (-bq+sq)/2), key=abs)
    R = rot_between(r0, w-s*u)
    return T4(R, F+s*u-R@F), s


eng = 2.4 if RIG == "v7m" else 3.2     # seated foot-tab depth in the pocket (README / REVIEW Steps 16, 18)


def furl_path(path, e=0.0, grow=(0.0,)):
    fx = dict(hull, mast=tree(mast["V"]+np.array([0, 0, e]), mast["T"]))
    out = {}
    for gr in grow:
        bad, minleft, nin = [], 99.0, 0
        for d in path:
            M, s = pose_head(np.asarray(d)+np.array([0, 0, e]))
            if eng-s > 0:
                nin += 1
            if nin:                      # once the tab has entered, track how deep it stays
                minleft = min(minleft, eng-s)
            h = hits(furl, M, fx, gr)
            if h:
                bad.append({"d": [round(float(c), 2) for c in d], "hits": h})
        out["grow_%.2f" % gr] = {"free": not bad, "blocked_steps": len(bad), "first_blocked": bad[:2],
                                 "tab_left_in_pocket_min_mm": round(minleft, 2),
                                 "tab_in_pocket_at_end_mm": round(eng-pose_head(np.asarray(path[-1])+np.array([0, 0, e]))[1], 2)}
    return out


def line(a, b, step=0.05):
    a, b = np.array(a, float), np.array(b, float); n = max(1, int(np.linalg.norm(b-a)/step))
    return [a+(b-a)*k/n for k in range(n+1)]


fp = {}
if RIG == "v7m":
    for e in (0.0, 1.0, 1.5, 2.0, 3.0, 5.8):
        gr = (0.0, 0.1) if e == 0 else (0.0,)
        fp["mast_high_%.1f" % e] = {
            "slide_on_sideways": furl_path(line((0, 5.0, 0), (0, 0, 0)), e, gr),
            "drop_from_above": furl_path(line((0, 0, 3.0), (0, 0, 0)), e, gr),
            "slide_down_the_stay": furl_path([2.4*k/48*u for k in range(48, -1, -1)], e, gr)}
        print("FURLER e", e, json.dumps({k: v["grow_0.00"]["free"] for k, v in fp["mast_high_%.1f" % e].items()}), flush=True)
else:
    for e in (0.0, 1.0, 2.0):
        gr = (0.0, 0.1) if e == 0 else (0.0,)
        fp["mast_high_%.1f" % e] = {
            "fit_over_then_down": furl_path(line((4.0, 0, 2.0), (0, 0, 2.0))+line((0, 0, 2.0), (0, 0, 0)), e, gr),
            "remove_up_then_forward": furl_path(line((0, 0, 0), (0, 0, 1.6))+line((0, 0, 1.6), (4.0, 0, 1.6)), e, gr),
            # README step 8 from scratch: tab fully out, slid down the stay into the pocket with the head forward of the
            # mast, head brought aft 1.5 mm above the slot, then lowered straight down
            "readme_full_path": furl_path(line(np.array((4.0, 0, 1.5))+(eng+1.0)*u, (4.0, 0, 1.5))
                                          + line((4.0, 0, 1.5), (0, 0, 1.5)) + line((0, 0, 1.5), (0, 0, 0)), e, gr)}
        print("FURLER e", e, json.dumps({k: v["grow_0.00"]["free"] for k, v in fp["mast_high_%.1f" % e].items()}), flush=True)
# what holds the head once seated: push it 1 mm each way and see where it stops
held = {}
for lab, d in (("forward", (1.0, 0, 0)), ("aft", (-1.0, 0, 0)), ("port", (0, 1.0, 0)), ("starboard", (0, -1.0, 0))):
    r = furl_path(line((0, 0, 0), d, 0.02))["grow_0.00"]
    held[lab] = {"stopped": not r["free"], "stopped_at": r["first_blocked"][0]["d"] if r["first_blocked"] else None}
fp["seated_push_1mm"] = held
print("PUSH", json.dumps(held), flush=True)
res["11_furler"] = fp

json.dump(res, open(os.path.join(D, "assembly.json" if RIG == TAG else "assembly_rig_%s.json" % RIG), "w"), indent=1)
print("ASSEMBLY DONE", TAG)
