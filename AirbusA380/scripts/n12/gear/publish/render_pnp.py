"""N12 R2.6 owner-board renders (headless Blender, read-only: the blend is never saved).
usage:
  Blender -b N11.blend --factory-startup -P render_pnp.py -- landmarks OUT.json
  Blender -b X.blend --factory-startup -P render_pnp.py -- render TAG SRC_DIR PNP_CAMS.json OWNER_CAM.json N11_LM.json [N11_BLEND]
landmarks (N11 blend): world points of the owner-camera landmarks (owner-picks.json: the port WL / BL outboard wheel hubs, the InL and OutL
  exhaust plug tips, the Stabilizer-L root leading edge, the aft-most port main-deck and upper-deck windows), the Stand airframe pose T_air, the Stand bogie objects and the Stand bbox.
render TAG n12 (N12 blend): the critic's photo cameras re-fitted on the model (pnp_cams_n12.py; body-attached: world = T_air12 . M_cam_body),
  full photo resolution, stand hidden, AMS look: 'N12' (the blend as saved) and 'N12-RL' (the N11 Stand bogie objects appended from N11_BLEND
  and re-posed with the N12 airframe, M = T_air12 . inv(T_air11) . M11; the N12 bogies hidden). Bogie lines: per hand the tyre vertices in the
  body frame, beam direction = principal axis in body x-z, axles = 1-D k-means along the beam (2 wing, 3 body), line = front axle centre ->
  rear axle centre, projected (2-D angle front-low +, nose left) -> SRC_DIR/pnp-render-n12.json.
render TAG n11 / n12: side view from port (one ortho camera for both blends, framing the union of both Stand bboxes) with the runway line
  (min z of the main tread) and the tail low point (min z of the external airframe aft of the rearmost main-tyre vertex), a tail zoom at a
  common scale, and the owner camera (owner_cam_n12.py fit on the N11 blend, a world camera: the same viewport in both blends)."""
import bpy, sys, json, math
import numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

A = sys.argv[sys.argv.index("--") + 1:]
MODE = A[0]
SC = bpy.data.scenes["Stand"]
HANDS = ("WR", "WL", "BR", "BL")


def part(o):
    return o.get("part", o.name.split(" [")[0])


def grp(o):
    g = o.get("kit_group", "")
    if g:
        return g
    p = part(o)
    return "stand" if p.startswith("stand") else "gear" if any(t in p for t in ("bogie", "leg", "N-wheel")) else "airframe"


def V(o, M=None):
    me = o.data
    a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", a); a = a.reshape(-1, 3)
    M = np.array(o.matrix_world if M is None else M)
    return a @ M[:3, :3].T + M[:3, 3]


def mesh_obs(sc=SC):
    return [o for o in sc.objects if o.type == "MESH"]


FW = next(o for o in mesh_obs() if part(o) == "fore-white")
TAIR = np.array(FW.matrix_world)
TI = np.linalg.inv(TAIR)


def body(P, Ti=TI):
    return P @ Ti[:3, :3].T + Ti[:3, 3]


def world(P, T=TAIR):
    return np.atleast_2d(P) @ T[:3, :3].T + T[:3, 3]


def kmeans1(t, k):
    c = np.percentile(t, np.linspace(100 / (2 * k), 100 - 100 / (2 * k), k))
    for _ in range(50):
        lab = np.argmin(np.abs(t[:, None] - c[None, :]), 1)
        c2 = np.array([t[lab == i].mean() if (lab == i).any() else c[i] for i in range(k)])
        if np.allclose(c2, c):
            break
        c = c2
    return lab, c


def axles(Pw, k, Tair=TAIR):
    """axle centres (world) front -> rear of one bogie's tyre vertices; beam direction in body x-z"""
    Ti = np.linalg.inv(Tair)
    B = body(Pw, Ti)
    xz = B[:, [0, 2]]; m = xz.mean(0)
    w, U = np.linalg.eigh(np.cov((xz - m).T)); d = U[:, -1]; d = d if d[0] > 0 else -d
    t = (xz - m) @ d
    lab, c = kmeans1(t, k)
    cen = []
    for i in np.argsort(c):
        q = B[lab == i]
        cen.append((q.min(0) + q.max(0)) / 2)
    cen = np.array(cen)
    ang_b = math.degrees(math.atan2(cen[-1, 2] - cen[0, 2], cen[-1, 0] - cen[0, 0]))
    return world(cen, Tair), cen, ang_b


def tread_objs(objs, hand=None):
    return [o for o in objs if "-bogie-" in part(o) and part(o).endswith("charcoal") and (hand is None or part(o).startswith(hand + "-"))]


def bbox(objs):
    P = np.vstack([V(o) for o in objs if not o.hide_render])
    return P.min(0), P.max(0)


if MODE == "landmarks":
    OUT = Path(A[1])
    obs = mesh_obs()
    lm = {}
    for hand, k in (("WL", 2), ("BL", 3)):
        tyres = np.vstack([V(o) for o in tread_objs(obs, hand)])
        B = body(tyres)
        out = B[B[:, 1] < np.median(B[:, 1])]  # port hands: outboard = more negative y
        xz = out[:, [0, 2]]; m = xz.mean(0); w, U = np.linalg.eigh(np.cov((xz - m).T)); d = U[:, -1]; d = d if d[0] > 0 else -d
        lab, c = kmeans1((xz - m) @ d, k)
        for j, i in enumerate(np.argsort(c)):
            q = out[lab == i]
            hub = (q.min(0) + q.max(0)) / 2; hub[1] = q[:, 1].min()
            lm["%s_hub_%d" % (hand, j + 1)] = world(hub)[0].tolist()
    for en in ("InL", "OutL"):
        EB = body(np.vstack([V(o) for o in obs if part(o).startswith("GP7270-%s-" % en)]))
        ring = EB[EB[:, 0] < EB[:, 0].min() + 0.25]; yc, zc = ring[:, 1].mean(), ring[:, 2].mean()
        ax = EB[np.hypot(EB[:, 1] - yc, EB[:, 2] - zc) < 2.5]
        lm["%s_plug_tip" % en] = world(ax[np.argmax(ax[:, 0])])[0].tolist()
    st = body(np.vstack([V(o) for o in obs if part(o).startswith("Stabilizer-L")]))
    lm["StabL_root_le"] = world(st[np.argmin(st[:, 0])])[0].tolist()
    fc = body(np.vstack([V(o) for o in obs if part(o) == "fore-charcoal"]))
    for nm, z0, z1 in (("MD_win_aft", 29.5, 33.0), ("UD_win_aft", 43.3, 46.5)):  # port window rows (body z bands of the airframe)
        q = fc[(fc[:, 1] < -5) & (fc[:, 2] > z0) & (fc[:, 2] < z1)]
        xs = np.sort(q[:, 0])[::-1]; gp = np.where(-np.diff(xs) > 0.4)[0]
        w = q[q[:, 0] >= (xs[gp[0]] if len(gp) else xs[-1])]
        c = (w.min(0) + w.max(0)) / 2; c[1] = w[:, 1].min()
        lm[nm] = world(c)[0].tolist()
    lo, hi = bbox(obs)
    bog = {o.name: [list(r) for r in o.matrix_world] for o in obs if "-bogie-" in part(o)}
    OUT.write_text(json.dumps(dict(blend=bpy.data.filepath, T_air=TAIR.tolist(), landmarks_world=lm, stand_bbox=[lo.tolist(), hi.tolist()],
                                   bogie_objects=bog), indent=1))
    print("PNP-LANDMARKS", OUT, " ".join("%s (%.1f %.1f %.1f)" % (k, *v) for k, v in lm.items()), flush=True)
    sys.exit(0)

# ---------------------------------------------------------------- render
TAG, SRC, PNPC, OWNC, N11LM = A[1], Path(A[2]), json.loads(Path(A[3]).read_text()), json.loads(Path(A[4]).read_text()), json.loads(Path(A[5]).read_text())
N11B = A[6] if len(A) > 6 else None
SRC.mkdir(parents=True, exist_ok=True)
s = SC
s.render.engine = "BLENDER_WORKBENCH"; s.display.render_aa = "16"
wd = bpy.data.worlds.new("pnp world"); wd.color = (.93, .93, .93); s.world = wd
sh = s.display.shading; sh.light = "STUDIO"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = False
s.view_settings.view_transform = "AgX"; s.view_settings.look = "None"; s.render.resolution_percentage = 100; s.render.film_transparent = False
sh.color_type = "MATERIAL"; sh.studio_light = "paint.sl"; s.view_settings.exposure = 0.
cd = bpy.data.cameras.new("pnp-cam"); co = bpy.data.objects.new("pnp-cam", cd); s.collection.objects.link(co); s.camera = co
cd.clip_start, cd.clip_end = .5, 20000
OBS = mesh_obs()
STAND = [o for o in OBS if grp(o) == "stand"]
info = dict(blend=bpy.data.filepath, tag=TAG, T_air=TAIR.tolist(), look="Workbench AMS (MATERIAL, paint.sl, exposure 0, aa 16, world .93)", renders={})


def set_cam(M=None, lens=None, ortho=None, res=(1600, 1000), shift=(0., 0.), fit="AUTO", loc=None, rot=None):
    cd.sensor_fit = fit; cd.sensor_width = 36.0
    if ortho:
        cd.type = "ORTHO"; cd.ortho_scale = ortho
    else:
        cd.type = "PERSP"; cd.lens = lens
    cd.shift_x, cd.shift_y = shift
    if M is not None:
        co.matrix_world = Matrix(M)
    else:
        co.location = Vector(loc); co.rotation_euler = [math.radians(a) for a in rot]
    s.render.resolution_x, s.render.resolution_y = res
    bpy.context.view_layer.update() if bpy.context.scene == s else s.view_layers[0].update()


def px(P):
    W, H = s.render.resolution_x, s.render.resolution_y
    out = []
    for p in np.atleast_2d(P):
        c = world_to_camera_view(s, co, Vector(p))
        out.append([c.x * W, (1 - c.y) * H])
    return out


def render(name):
    f = SRC / ("%s.png" % name)
    s.render.filepath = str(f)
    bpy.ops.render.render(write_still=True, scene=s.name)
    print("RENDER", name, f, flush=True)
    return str(f)


def lines(objs, Tair):
    out = {}
    for hand in HANDS:
        ty = tread_objs(objs, hand)
        if not ty:
            continue
        P = np.vstack([V(o) for o in ty])
        k = 2 if hand[0] == "W" else 3
        wc, bc, ang_b = axles(P, k, Tair)
        uv = px(wc[[0, -1]])
        (uf, vf), (ur, vr) = uv
        hz = math.hypot(wc[-1, 0] - wc[0, 0], wc[-1, 1] - wc[0, 1])
        out[hand] = dict(front_px=[uf, vf], rear_px=[ur, vr], angle_2d_front_low_deg=math.degrees(math.atan2(vf - vr, ur - uf)),
                         body_hang_front_low_deg=ang_b, world_front_low_deg=math.degrees(math.atan2(wc[-1, 2] - wc[0, 2], hz)),
                         axles_world=wc.tolist())
    return out


def tail(objs, Tair):
    Ti = np.linalg.inv(Tair)
    tr = np.vstack([V(o) for o in tread_objs(objs) if not o.hide_render])
    zr = tr[:, 2].min(); xr = body(tr, Ti)[:, 0].max()
    air = np.vstack([V(o) for o in objs if grp(o) == "airframe" and "spar" not in part(o).lower()])
    ab = body(air, Ti); aft = air[ab[:, 0] > xr]
    i = np.argmin(aft[:, 2])
    return dict(runway_z=float(zr), rear_tyre_body_x=float(xr), tail_low_world=aft[i].tolist(), delta_mm=float(aft[i, 2] - zr))


# photo cameras (n12 only)
if TAG == "n12":
    for pid, pc in PNPC["photos"].items():
        W, H = pc["size"]
        set_cam(M=TAIR @ np.array(pc["cam_body_matrix"]), lens=pc["lens_mm"], res=(W, H), shift=(pc["shift_x"], pc["shift_y"]), fit="HORIZONTAL")
        for o in STAND:
            o.hide_render = True
        r = dict(camera=dict(matrix_world=[list(x) for x in co.matrix_world], lens=cd.lens, shift=[cd.shift_x, cd.shift_y], res=[W, H], sensor_fit="HORIZONTAL"))
        lp = {k: px(world(np.array(PNPC["landmarks"][k])))[0] for k in pc["fit"]["fit_uv"]}
        dmax = max(math.hypot(lp[k][0] - u[0], lp[k][1] - u[1]) for k, u in pc["fit"]["fit_uv"].items())
        print("PNP-CAMCHECK %s: Blender camera vs the fit projection, max %.3f px over %d landmarks -> %s" % (pid, dmax, len(lp), "PASS" if dmax < 0.5 else "FAIL"), flush=True)
        r["camcheck_max_px"] = dmax
        r["n12"] = dict(png=render("pnp-%s-n12-ams" % pid), lines=lines(OBS, TAIR), landmarks_px=lp)
        info["renders"][pid] = r
    # N12-RL: N11 Stand bogies appended, re-posed with the N12 airframe
    T11 = np.array(N11LM["T_air"])
    names = sorted(N11LM["bogie_objects"])
    with bpy.data.libraries.load(N11B, link=False) as (src, dst):
        req = [n for n in src.objects if n in names]
        dst.objects = list(req)
    assert len(req) == len(names) == 16, (len(req), len(names))
    RL = []
    for n, o in zip(req, dst.objects):
        s.collection.objects.link(o)
        M = TAIR @ np.linalg.inv(T11) @ np.array(N11LM["bogie_objects"][n])
        o.matrix_world = Matrix(M.tolist()); RL.append(o)
    bpy.context.view_layer.update() if bpy.context.scene == s else s.view_layers[0].update()
    N12B = [o for o in OBS if "-bogie-" in part(o)]
    for o in N12B:
        o.hide_render = True
    RLOBS = [o for o in OBS if o not in N12B] + RL
    for pid, pc in PNPC["photos"].items():
        W, H = pc["size"]
        set_cam(M=TAIR @ np.array(pc["cam_body_matrix"]), lens=pc["lens_mm"], res=(W, H), shift=(pc["shift_x"], pc["shift_y"]), fit="HORIZONTAL")
        info["renders"][pid]["n12rl"] = dict(png=render("pnp-%s-n12rl-ams" % pid), lines=lines(RL, TAIR), appended=[o.name for o in RL],
                                            note="N11 Stand bogies (N11 blend %s) re-posed M = T_air12 inv(T_air11) M11" % Path(N11B).name)
    for o in RL:
        bpy.data.objects.remove(o)
    for o in N12B:
        o.hide_render = False
    for o in STAND:
        o.hide_render = False
    for pid in info["renders"]:
        for v in ("n12", "n12rl"):
            print("PNP-LINES %s %s %s" % (pid, v, " ".join("%s 2d %+.2f world %+.2f body %+.2f" % (h, d["angle_2d_front_low_deg"], d["world_front_low_deg"],
                                                                                                    d["body_hang_front_low_deg"]) for h, d in info["renders"][pid][v]["lines"].items())), flush=True)

# side runway view: one ortho camera for both blends (union of both Stand bboxes)
lo, hi = bbox(OBS)
if TAG == "n12":
    l1, h1 = np.array(N11LM["stand_bbox"][0]), np.array(N11LM["stand_bbox"][1])
    ulo, uhi = np.minimum(lo, l1), np.maximum(hi, h1)
    RES = (2400, 1350)
    sx, sz = (uhi[0] - ulo[0]) * 1.04, (uhi[2] - ulo[2]) * 1.06
    side = dict(loc=[float((ulo[0] + uhi[0]) / 2), -3000.0, float((ulo[2] + uhi[2]) / 2)], rot=[90.0, 0.0, 0.0], ortho=float(max(sx, sz * RES[0] / RES[1])), res=RES)
else:
    side = json.loads((SRC / "pnp-render-n12.json").read_text())["side_camera"]
info["side_camera"] = side
T = tail(OBS, TAIR)
set_cam(ortho=side["ortho"], loc=side["loc"], rot=side["rot"], res=tuple(side["res"]))
T["runway_px_row"] = px(np.array([[side["loc"][0], 0, T["runway_z"]]]))[0][1]
T["tail_low_px"] = px(np.array(T["tail_low_world"]))[0]
T["side_png"] = render("runway-side-%s-ams" % TAG)
ZS = 70.0
tl = T["tail_low_world"]
set_cam(ortho=ZS, loc=[tl[0] - 18.0, -3000.0, (tl[2] + T["runway_z"]) / 2 + 8.0], rot=[90.0, 0.0, 0.0], res=(1400, 1000))
T["zoom_camera"] = dict(ortho=ZS, loc=[tl[0] - 18.0, -3000.0, (tl[2] + T["runway_z"]) / 2 + 8.0], res=[1400, 1000])
T["zoom_runway_row"] = px(np.array([[tl[0], 0, T["runway_z"]]]))[0][1]
T["zoom_tail_low_px"] = px(np.array(tl))[0]
T["zoom_mm_per_px"] = ZS / 1400
T["zoom_png"] = render("runway-tail-%s-ams" % TAG)
info["runway"] = T
print("PNP-RUNWAY %s: runway z %.3f, tail low z %.3f at world x %.2f -> delta %+.3f mm" % (TAG, T["runway_z"], tl[2], tl[0], T["delta_mm"]), flush=True)

# owner camera (world camera from the N11-blend fit)
oc = OWNC
set_cam(M=np.array(oc["cam_world_matrix"]), lens=oc["lens_mm"], res=tuple(oc["render_res"]), shift=tuple(oc["shift"]), fit="HORIZONTAL")
info["owner"] = dict(png=render("owner-cam-%s-ams" % TAG), camera=oc, landmarks_px={k: px(np.array(v))[0] for k, v in N11LM["landmarks_world"].items()} if TAG == "n11" else {})
(SRC / ("pnp-render-%s.json" % TAG)).write_text(json.dumps(info, indent=1))
print("PNP %s renders %d -> %s" % (TAG, sum(1 for _ in SRC.glob("*-%s*-ams.png" % TAG)), SRC / ("pnp-render-%s.json" % TAG)), flush=True)
