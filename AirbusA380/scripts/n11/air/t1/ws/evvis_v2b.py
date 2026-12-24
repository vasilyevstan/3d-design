"""W-SKIN v7 final bound (S3/N11-lead-fixes.md C05-WSKIN-2): per failing N10-skin event, the owner-camera pixel diff of the DEPOSITED
outer walls, candidate against N10, at the matched tail-ams / rear-ams / plan-ams cameras (t1/vis/render-cams.json: 'tail', 'rear', 'plan';
body frame), 800 % crop (960 x 960 px border around the event centre).  Bound: < 0.50 mm2 per event per camera (B14i: changed pixel =
any channel |d| > 6/255; Workbench STUDIO, no shadows/cavity/AA, backface culling).
Deposits: every outer-wall edge sample (wskin7 --dump: the outward bead edge, 0.10 mm along the path) becomes a 0.12 x h quad facing its
outward normal (h = the layer height, from the layer top down), in the body frame.  Only samples within the event box (failing window
centres +- 3.2 mm, the v7 window) are drawn, for both slices.  Pixels where the candidate shows an ITEM edge (wskin7 class) are masked:
the item itself is judged by its own gates (G-VIS etc.).  Control (must FAIL): the candidate + a +0.5 mm spherical-cap bump (r 1.5) on
the skin samples at the event centre.  Sanity: N10 against itself = 0.
usage: Blender -b --factory-startup -P evvis.py -- DUMP.npz V7.json CAMS.json OUTDIR LABEL PLATE"""
import bpy, sys, json, math, numpy as np
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view
A = sys.argv[sys.argv.index("--") + 1:]; DUMP, V7, CAMS, OUT, LAB, PL = A[:6]
import os; os.makedirs(OUT, exist_ok=True)
D = np.load(DUMP); CAD = np.load(A[A.index("--cad") + 1]); DIL = int(A[A.index("--dil") + 1]) if "--dil" in A else 2; V = json.load(open(V7)); C = json.load(open(CAMS)); C = C.get("cameras", C)
C = C if isinstance(C, dict) else {v["name"]: v for v in C}
TH = 6 / 255.0; RAD = 3.2; HALF = 480
# ---- events: failing window centres linked within 3.0 mm (body frame)
F = np.array([f["body"] for f in V["fails"]]); ex = np.array([max(f["cand_out"] - f["n10_out"], f["cand_in"] - f["n10_in"]) for f in V["fails"]])
lab = -np.ones(len(F), int); k = 0
for i in range(len(F)):
    if lab[i] >= 0: continue
    st = [i]; lab[i] = k
    while st:
        j = st.pop(); nb = np.nonzero((lab < 0) & (np.linalg.norm(F - F[j], axis=1) <= 3.0))[0]; lab[nb] = k; st += nb.tolist()
    k += 1
EV = []
for e in range(k):
    P = F[lab == e]; EV.append(dict(id=e, n=int(len(P)), lo=(P.min(0) - RAD).tolist(), hi=(P.max(0) + RAD).tolist(), centre=P[np.argmax(ex[lab == e])].tolist(),
                                    worst_excess=round(float(ex[lab == e].max()), 4)))
print("EVENTS %s %s: %d failing windows -> %d events" % (LAB, PL, len(F), len(EV)))
# ---- scene
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = "BLENDER_WORKBENCH"; s = sc.display.shading
s.light = "STUDIO"; s.color_type = "MATERIAL"; s.show_shadows = False; s.show_cavity = False; s.show_object_outline = False; s.show_backface_culling = True
sc.display.render_aa = "OFF"; sc.render.film_transparent = False; sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
mat = bpy.data.materials.new("grey"); mat.diffuse_color = (0.8, 0.8, 0.8, 1)
def up_of(B):
    if PL == "P1A": return np.tile([0.0, 0.0, 1.0], (len(B), 1))
    return np.c_[np.zeros(len(B)), np.sign(B[:, 1]), np.zeros(len(B))]
def quads(B, N, H):
    """continuous strips: consecutive samples (dump order = path order) of the same layer, <= 0.15 apart, joined; wall face + 0.6 layer-top step"""
    if len(B) < 2: return np.zeros((0, 4, 3))
    U = up_of(B); N = N / np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    j = np.nonzero((np.linalg.norm(B[1:] - B[:-1], axis=1) <= 0.15) & (np.abs(H[1:] - H[:-1]) < 1e-6))[0]
    p0, p1, n0, n1, u0, h0 = B[j], B[j + 1], N[j], N[j + 1], U[j], H[j]
    v = np.stack([p0, p1, p1 - u0 * h0[:, None], p0 - u0 * h0[:, None]], 1)
    fn = np.cross(v[:, 1] - v[:, 0], v[:, 3] - v[:, 0]); flip = (fn * (n0 + n1)).sum(1) < 0; v[flip] = v[flip][:, ::-1]
    t = np.stack([p0, p1, p1 - 0.6 * n1, p0 - 0.6 * n0], 1)
    fn = np.cross(t[:, 1] - t[:, 0], t[:, 3] - t[:, 0]); flip = (fn * u0).sum(1) < 0; t[flip] = t[flip][:, ::-1]
    return np.concatenate([v, t])
def mesh(name, v, color=None):
    me = bpy.data.meshes.new(name); n = len(v); k = v.shape[1]
    me.from_pydata(v.reshape(-1, 3).tolist(), [], np.arange(n * k).reshape(-1, k).tolist()); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); m = bpy.data.materials.new(name + "m"); m.diffuse_color = color or (0.8, 0.8, 0.8, 1)
    o.data.materials.append(m); return o
def cam(c):
    cd = bpy.data.cameras.new("c"); cd.type = c["type"]
    if c["type"] == "ORTHO": cd.ortho_scale = c["ortho_scale"]
    else: cd.lens = c["lens"]; cd.sensor_width = 36; cd.sensor_fit = "AUTO"
    cd.shift_x, cd.shift_y = c.get("shift", [0, 0]); cd.clip_start = 0.1; cd.clip_end = 5000
    o = bpy.data.objects.new("cam", cd); sc.collection.objects.link(o); o.location = c["location"]; o.rotation_euler = Euler([math.radians(a) for a in c["rotation_euler_deg"]])
    sc.camera = o; sc.render.resolution_x, sc.render.resolution_y = c["res"]; sc.render.resolution_percentage = 800; return o
def render(objs, path, flat=False):
    for o in bpy.data.objects:
        if o.type == "MESH": o.hide_render = o not in objs
    s.light = "FLAT" if flat else "STUDIO"; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path); W, H = im.size; a = np.array(im.pixels[:], np.float32).reshape(H, W, 4)[:, :, :3]; bpy.data.images.remove(im); return a
def sel(B, e): return np.all((B >= np.array(e["lo"])) & (B <= np.array(e["hi"])), axis=1)
DROP = float(A[A.index("--drop") + 1]) if "--drop" in A else 0.35
def near(P, Q, r):   # P points within r of any Q point (brute force, chunked)
    out = np.zeros(len(P), bool)
    if len(Q) == 0 or len(P) == 0: return out
    for i in range(0, len(P), 2000):
        d = ((P[i:i + 2000, None, :] - Q[None, :, :]) ** 2).sum(2).min(1); out[i:i + 2000] = d <= r * r
    return out
if "--noise" in A:   # reader noise control: an N10-skin box far from every item (must read ~0)
    q = np.array([float(x) for x in A[A.index("--noise") + 1].split(",")]); EV.append(dict(id=99, n=0, lo=(q - 4).tolist(), hi=(q + 4).tolist(), centre=q.tolist(), worst_excess=0.0))
res = []
CAMN = [("tail", "tail-ams"), ("rear", "rear-ams"), ("plan", "plan-ams")]
for e in EV:
    kc, kr = sel(D["BC"], e), sel(D["BR"], e)
    item = D["ITEM"][kc]; Bc, Nc, Hc = D["BC"][kc], D["NCb"][kc], D["HC"][kc]
    BRk, NRk, HRk = D["BR"][kr], D["NRb"][kr], D["HR"][kr]
    def tsel(T): c = T.mean(1); return T[np.all((c >= np.array(e["lo"]) - 1) & (c <= np.array(e["hi"]) + 1), axis=1)]
    oCC = mesh("cad_cand", tsel(CAD["TC"]).astype(float)); oCR = mesh("cad_n10", tsel(CAD["TR"]).astype(float))
    vC_s = quads(Bc[~item], Nc[~item], Hc[~item]); vC_i = quads(Bc[item], Nc[item], Hc[item]); vR = quads(BRk, NRk, HRk)   # all candidate edges (item ones too); the item is masked by its CAD footprint
    cen = np.array(e["centre"]); r = np.linalg.norm(Bc - cen, axis=1); cap = np.clip(1 - (r / 1.5) ** 2, 0, None) * 0.5 * (~item)
    Nn = Nc / np.maximum(np.linalg.norm(Nc, axis=1), 1e-12)[:, None]; Bb = Bc + Nn * cap[:, None]
    vK_s = quads(Bb[~item], Nc[~item], Hc[~item])
    oC = mesh("cand_skin", vC_s) if len(vC_s) else None; oI = mesh("cand_item", vC_i) if len(vC_i) else None; oIr = mesh("cand_item_red", vC_i, (1, 0, 0, 1)) if len(vC_i) else None
    oR = mesh("n10", vR); oK = mesh("bump_skin", vK_s) if len(vK_s) else None
    row = dict(event=e, cams={})
    for cn, tag in CAMN:
        c = C[cn]; co = cam(c); bpy.context.view_layer.update()
        p = world_to_camera_view(sc, co, Vector(e["centre"])); W, H = c["res"][0] * 8, c["res"][1] * 8
        px, py = p.x * W, p.y * H
        sc.render.use_border = True; sc.render.use_crop_to_border = True
        sc.render.border_min_x, sc.render.border_max_x = max(0, (px - HALF) / W), min(1, (px + HALF) / W)
        sc.render.border_min_y, sc.render.border_max_y = max(0, (py - HALF) / H), min(1, (py + HALF) / H)
        fp = "%s/%s-e%d-%s" % (OUT, LAB, e["id"], tag)
        a = render([x for x in (oC, oI) if x], fp + "-cand.png"); b = render([oR], fp + "-n10.png"); b2 = render([oR], fp + "-n10b.png")
        m_ = render([x for x in (oC, oIr) if x], fp + "-mask.png", flat=True)
        k_ = render([x for x in (oK, oI) if x], fp + "-bump.png")
        ca = render([oCC], fp + "-cadc.png"); cr = render([oCR], fp + "-cadr.png")
        mask = (np.abs(ca - cr).max(2) > TH) | ((m_[..., 0] > 0.5) & (m_[..., 1] < 0.2))   # item = its CAD footprint change + its own deposited (ITEM-class) strips
        for _ in range(DIL): mask = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
        if c["type"] == "ORTHO": fpx = c["ortho_scale"] / (max(c["res"]) * 8)
        else:
            dep = (Vector(e["centre"]) - co.location).dot((co.matrix_world.to_quaternion() @ Vector((0, 0, -1))).normalized()); fpx = dep * 36 / (c["lens"] * max(c["res"]) * 8)
        def ar(x, y): return float(((np.abs(x - y).max(2) > TH) & ~mask).sum() * fpx ** 2)
        aC, aK, a0 = ar(a, b), ar(k_, b), ar(b2, b)
        row["cams"][tag] = dict(cad_item_mm2=round(float(mask.sum() * fpx ** 2), 4), area_mm2=round(aC, 4), bump_mm2=round(aK, 4), n10_self=round(a0, 4), masked_px=int(mask.sum()), px_mm=round(fpx, 5))
        bpy.data.objects.remove(co)
    for o in (oC, oI, oIr, oR, oK, oCC, oCR):
        if o: bpy.data.objects.remove(o)
    worst = max(v["area_mm2"] for v in row["cams"].values())
    row["pass"] = worst < 0.50; res.append(row)
    print("EVENT %s e%d body centre %s box %s..%s n %d worst excess %.4f: %s -> %s; CONTROL +0.5 bump %s -> %s" % (
        LAB, e["id"], np.round(e["centre"], 2).tolist(), np.round(e["lo"], 1).tolist(), np.round(e["hi"], 1).tolist(), e["n"], e["worst_excess"],
        " ".join("%s %.4f" % (t, v["area_mm2"]) for t, v in row["cams"].items()), "PASS" if row["pass"] else "FAIL",
        " ".join("%s %.3f" % (t, v["bump_mm2"]) for t, v in row["cams"].items()),
        "FAIL (as required) NEGATIVE CONTROL OK" if max(v["bump_mm2"] for v in row["cams"].values()) >= 0.50 else "NEGATIVE CONTROL BROKEN"), flush=True)
json.dump(res, open("%s/%s.json" % (OUT, LAB), "w"), indent=1)
nf = sum(not r["pass"] for r in res)
print("GATE W-SKIN v7 final bound %s: %d events, %d at >= 0.50 mm2 at some owner camera -> %s" % (LAB, len(res), nf, "PASS" if nf == 0 else "FAIL"))
