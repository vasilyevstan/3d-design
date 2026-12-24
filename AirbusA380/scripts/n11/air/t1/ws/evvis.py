"""W-SKIN v7 final bound (S3/N11-lead-fixes.md C05-WSKIN-2): per failing N10-skin event, the owner-camera pixel diff of the DEPOSITED
outer walls, candidate against N10, at the matched tail-ams / rear-ams / plan-ams cameras (t1/vis/render-cams.json: 'tail', 'rear', 'plan';
body frame), 800 % crop (960 x 960 px border around the event centre).  Bound: < 0.50 mm2 per event per camera (B14i: changed pixel =
any channel |d| > 6/255; Workbench STUDIO, no shadows/cavity/AA, backface culling).
Deposits: every outer-wall edge sample (wskin7 --dump: the outward bead edge, 0.10 mm along the path) becomes a 0.12 x h quad facing its
outward normal (h = the layer height, from the layer top down), in the body frame.  Only samples within the event box (failing window
centres +- 3.2 mm, the v7 window) are drawn, for both slices.  Pixels where the candidate shows an ITEM edge (wskin7 class) are masked:
the item itself is judged by its own gates (G-VIS etc.).  Control (must FAIL): the candidate + a +0.5 mm spherical-cap bump (r 1.5) on
the skin samples at the event centre.  Sanity: N10 against itself = 0.
v3 (C05-WSKIN-3): the mask is a flat render of the P(item) samples (pmask.py, both slices), dilated 1 px; CAD-diff area INFO only.
Per event/camera: in-P changed area (INFO), outside-P changed area (bound < 0.50), largest outside-P blob.  K-OUT: +0.5 r 1.5 cap
centred >= 1.6 mm from P on N10 skin nearest the event's worst window; must read >= 0.50 at every camera where the candidate outside-P
area > 0.10, else that camera is VOID.  K-OUT2 (event 98): +0.20 r 0.75 at --kout2 x,y,z; must read >= 0.50 at >= 1 camera.
usage: Blender -b --factory-startup -P evvis.py -- DUMP.npz V7.json CAMS.json OUTDIR LABEL PLATE"""
import bpy, sys, json, math, numpy as np
from mathutils import Vector, Euler
from bpy_extras.object_utils import world_to_camera_view
A = sys.argv[sys.argv.index("--") + 1:]; DUMP, V7, CAMS, OUT, LAB, PL = A[:6]
import os; os.makedirs(OUT, exist_ok=True)
D = np.load(DUMP); CAD = np.load(A[A.index("--cad") + 1]); DIL = int(A[A.index("--dil") + 1]) if "--dil" in A else 2; V = json.load(open(V7)); C = json.load(open(CAMS)); C = C.get("cameras", C)
C = C if isinstance(C, dict) else {v["name"]: v for v in C}
PM = np.load(A[A.index("--pmask") + 1]); PCm, PRm = PM["PC"], PM["PR"]; DIL = 1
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
if "--kout2" in A:
    q = np.array([float(x) for x in A[A.index("--kout2") + 1].split(",")]); EV.append(dict(id=98, n=0, lo=(q - 4).tolist(), hi=(q + 4).tolist(), centre=q.tolist(), worst_excess=0.0, kout2=True))
if "--only" in A: EV = [e for e in EV if e["id"] in [int(x) for x in A[A.index("--only") + 1].split(",")]]
def blobs(m):   # largest 4-connected component (pixels), min-label propagation
    H_, W_ = m.shape; L = np.where(m, np.arange(H_ * W_).reshape(H_, W_), H_ * W_ + 1).astype(np.int64); BIG = H_ * W_ + 1
    for _ in range(4000):
        P_ = np.pad(L, 1, constant_values=BIG); N_ = np.minimum.reduce([L, P_[:-2, 1:-1], P_[2:, 1:-1], P_[1:-1, :-2], P_[1:-1, 2:]]); N_ = np.where(m, N_, BIG)
        if np.array_equal(N_, L): break
        L = N_
    if not m.any(): return 0
    return int(np.bincount(L[m].ravel() - L[m].min()).max())
res = []
CAMN = [("tail", "tail-ams"), ("rear", "rear-ams"), ("plan", "plan-ams")]
for e in EV:
    kc, kr = sel(D["BC"], e), sel(D["BR"], e)
    item = PCm[kc]; pr = PRm[kr]; Bc, Nc, Hc = D["BC"][kc], D["NCb"][kc], D["HC"][kc]
    BRk, NRk, HRk = D["BR"][kr], D["NRb"][kr], D["HR"][kr]
    def tsel(T): c = T.mean(1); return T[np.all((c >= np.array(e["lo"]) - 1) & (c <= np.array(e["hi"]) + 1), axis=1)]
    oCC = mesh("cad_cand", tsel(CAD["TC"]).astype(float)); oCR = mesh("cad_n10", tsel(CAD["TR"]).astype(float))
    vC_s = quads(Bc[~item], Nc[~item], Hc[~item]); vC_i = quads(Bc[item], Nc[item], Hc[item]); vR = quads(BRk, NRk, HRk)   # all candidate edges (item ones too); the item is masked by its CAD footprint
    if e.get("kout2"):   # K-OUT2' (C05-WSKIN-8 c): +0.20 radial, r K2_R (1.2; 1.5 once), centred on the candidate skin sample >= 1.6 from P nearest --kout2
        RB, HB = float(os.environ.get("K2_R", "1.2")), 0.20; Pp = np.r_[Bc[item], BRk[pr]]; cand_ = Bc[~item]
        dP = np.concatenate([np.sqrt(((cand_[i:i + 1000, None, :] - Pp[None]) ** 2).sum(2).min(1)) for i in range(0, len(cand_), 1000)]) if len(Pp) and len(cand_) else np.full(len(cand_), np.inf); ok_ = dP >= 1.6
        cen = cand_[ok_][np.argmin(np.linalg.norm(cand_[ok_] - np.array(e["centre"]), axis=1))]
        dPc = float(np.sqrt(((Pp - cen) ** 2).sum(1)).min()) if len(Pp) else np.inf
        print("K-OUT2' %s centre %s (asked %s): distance to P %.3f; displaced samples %d, displaced inside P %d (P samples of either slice within r: %d)" % (LAB, np.round(cen, 3).tolist(), e["centre"], dPc,
              int(((np.linalg.norm(Bc - cen, axis=1) < RB) & ~item).sum()), int(((np.linalg.norm(Bc - cen, axis=1) < RB) & item).sum()), int((np.linalg.norm(Pp - cen, axis=1) < RB).sum())), flush=True)
        CL = [cen]
    else:   # K-OUT centre: candidate N10-skin sample >= 1.6 mm (3D) from every P sample, nearest the event's worst window
        RB, HB = 1.5, 0.5; Pp = np.r_[Bc[item], BRk[pr]]; cand_ = Bc[~item]
        dP = np.concatenate([np.sqrt(((cand_[i:i + 1000, None, :] - Pp[None]) ** 2).sum(2).min(1)) for i in range(0, len(cand_), 1000)]) if len(Pp) and len(cand_) else np.full(len(cand_), np.inf); ok_ = dP >= 1.6
        cen = cand_[ok_][np.argmin(np.linalg.norm(cand_[ok_] - np.array(e["centre"]), axis=1))] if ok_.any() else np.array(e["centre"])
        # per-camera re-plant (conductor, WSKIN-7): candidate centres >= 1.6 from P, nearest-first, >= 1.0 apart, up to 8; each camera uses the
        # first centre whose bump is visible there (>= 0.50), so the control is judged where that camera sees the skin
        CL = []
        if ok_.any():
            for q in cand_[ok_][np.argsort(np.linalg.norm(cand_[ok_] - np.array(e["centre"]), axis=1))]:
                if all(np.linalg.norm(q - z_) >= 1.0 for z_ in CL): CL.append(q)
                if len(CL) >= int(os.environ.get("KOUT_N", "8")): break
        if not CL: CL = [cen]
    e["kout_centre"] = np.round(cen, 3).tolist()
    r = np.linalg.norm(Bc - cen, axis=1); cap = np.clip(1 - (r / RB) ** 2, 0, None) * HB * (~item)
    Nn = Nc / np.maximum(np.linalg.norm(Nc, axis=1), 1e-12)[:, None]; Bb = Bc + Nn * cap[:, None]
    vK_s = quads(Bb[~item], Nc[~item], Hc[~item])
    oC = mesh("cand_skin", vC_s) if len(vC_s) else None; oI = mesh("cand_item", vC_i) if len(vC_i) else None; oIr = mesh("cand_item_red", vC_i, (1, 0, 0, 1)) if len(vC_i) else None
    vRp = quads(BRk[pr], NRk[pr], HRk[pr]); oRp = mesh("n10_P_red", vRp, (1, 0, 0, 1)) if len(vRp) else None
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
        if (sc.render.border_max_x - sc.render.border_min_x) * W < 8 or (sc.render.border_max_y - sc.render.border_min_y) * H < 8:   # event outside this camera's frame
            row["cams"][tag] = dict(inP_mm2=0.0, blob_mm2=0.0, cad_diff_info_mm2=0.0, cad_item_mm2=0.0, area_mm2=0.0, bump_mm2=0.0, n10_self=0.0, masked_px=0, px_mm=0.0, off_frame=True)
            bpy.data.objects.remove(co); continue
        a = render([x for x in (oC, oI) if x], fp + "-cand.png"); b = render([oR], fp + "-n10.png"); b2 = render([oR], fp + "-n10b.png")
        m_ = render([x for x in (oC, oIr, oRp) if x], fp + "-mask.png", flat=True)
        for o_ in (oRp,):
            if o_: o_.hide_render = True
        kcen = cen; k_ = None
        for qi, q in enumerate(CL):
            rq = np.linalg.norm(Bc - q, axis=1); capq = np.clip(1 - (rq / RB) ** 2, 0, None) * HB * (~item)
            vq = quads((Bc + Nn * capq[:, None])[~item], Nc[~item], Hc[~item]); oKq = mesh("bump_q", vq) if len(vq) else None
            kq = render([x for x in (oKq, oI) if x], fp + "-bump.png")
            if oKq: bpy.data.objects.remove(oKq)
            if k_ is None or np.abs(kq - b).max(2).sum() > np.abs(k_ - b).max(2).sum(): k_, kcen = kq, q
            # stop at the first centre whose bump reads >= 0.50 outside P at this camera
            mtmp = (m_[..., 0] > 0.5) & (m_[..., 1] < 0.2)
            for _ in range(DIL): mtmp = mtmp | np.roll(mtmp, 1, 0) | np.roll(mtmp, -1, 0) | np.roll(mtmp, 1, 1) | np.roll(mtmp, -1, 1)
            if c["type"] == "ORTHO": fq = c["ortho_scale"] / (max(c["res"]) * 8)
            else:
                dq = (Vector(e["centre"]) - co.location).dot((co.matrix_world.to_quaternion() @ Vector((0, 0, -1))).normalized()); fq = dq * 36 / (c["lens"] * max(c["res"]) * 8)
            if float(((np.abs(kq - b).max(2) > TH) & ~mtmp).sum() * fq ** 2) >= 0.50: k_, kcen = kq, q; break
        kout_cam = np.round(kcen, 3).tolist()
        ca = render([oCC], fp + "-cadc.png"); cr = render([oCR], fp + "-cadr.png")
        cadm = np.abs(ca - cr).max(2) > TH; mask = (m_[..., 0] > 0.5) & (m_[..., 1] < 0.2)   # v3: P samples of both slices (flat red); CAD diff INFO only
        for _ in range(DIL): mask = mask | np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
        if c["type"] == "ORTHO": fpx = c["ortho_scale"] / (max(c["res"]) * 8)
        else:
            dep = (Vector(e["centre"]) - co.location).dot((co.matrix_world.to_quaternion() @ Vector((0, 0, -1))).normalized()); fpx = dep * 36 / (c["lens"] * max(c["res"]) * 8)
        def ar(x, y): return float(((np.abs(x - y).max(2) > TH) & ~mask).sum() * fpx ** 2)
        aC, aK, a0 = ar(a, b), ar(k_, b), ar(b2, b); ch = np.abs(a - b).max(2) > TH
        inP = float((ch & mask).sum() * fpx ** 2); blob = blobs(ch & ~mask) * fpx ** 2
        row["cams"][tag] = dict(inP_mm2=round(inP, 4), blob_mm2=round(blob, 4), cad_diff_info_mm2=round(float(cadm.sum() * fpx ** 2), 4), cad_item_mm2=round(float(mask.sum() * fpx ** 2), 4), area_mm2=round(aC, 4), bump_mm2=round(aK, 4), n10_self=round(a0, 4), masked_px=int(mask.sum()), px_mm=round(fpx, 5), kout_at=kout_cam)
        bpy.data.objects.remove(co)
    for o in (oC, oI, oIr, oR, oRp, oK, oCC, oCR):
        if o: bpy.data.objects.remove(o)
    for t, v in row["cams"].items(): v["void"] = bool(v["area_mm2"] > 0.10 and v["bump_mm2"] < 0.50 and not e.get("kout2"))
    valid = [v for v in row["cams"].values() if not v["void"]]
    worst = max(v["area_mm2"] for v in row["cams"].values())
    row["pass"] = worst < 0.50; row["all_void"] = not valid; res.append(row)
    cams_txt = " ".join("%s out-P %.4f (in-P %.4f, blob %.4f, CAD-diff %.3f, n10-self %.3f)%s" % (t, v["area_mm2"], v["inP_mm2"], v["blob_mm2"], v["cad_diff_info_mm2"], v["n10_self"], " VOID" if v["void"] else "") for t, v in row["cams"].items())
    if e.get("kout2"):
        print("CONTROL K-OUT2' %s +0.20 r %.2f at %s: %s -> %s" % (LAB, float(os.environ.get("K2_R", "1.2")), e["kout_centre"], " ".join("%s %.4f" % (t, v["bump_mm2"]) for t, v in row["cams"].items()),
              "FAIL at >= 1 camera (as required) NEGATIVE CONTROL OK" if max(v["bump_mm2"] for v in row["cams"].values()) >= 0.50 else "NEGATIVE CONTROL BROKEN"), flush=True); continue
    need = [t for t, v in row["cams"].items() if v["area_mm2"] > 0.10]
    print("EVENT %s e%d body centre %s n %d worst excess %.4f: %s -> %s%s; CONTROL K-OUT +0.5 r 1.5 at %s: %s -> %s" % (
        LAB, e["id"], np.round(e["centre"], 2).tolist(), e["n"], e["worst_excess"], cams_txt, "PASS" if row["pass"] else "FAIL", " (ALL CAMERAS VOID -> critic look)" if row["all_void"] else "",
        e["kout_centre"], " ".join("%s %.3f%s" % (t, v["bump_mm2"], (" @" + str(v.get("kout_at"))) if v.get("kout_at") else "") for t, v in row["cams"].items()),
        ("FAIL at every camera with candidate > 0.10 (%s) NEGATIVE CONTROL OK" % ",".join(need) if all(row["cams"][t]["bump_mm2"] >= 0.50 for t in need) else "VOID at %s" % ",".join(t for t in need if row["cams"][t]["bump_mm2"] < 0.50)) if need else
        ("FAIL (>= 0.50 at %s) NEGATIVE CONTROL OK" % ",".join(t for t, v in row["cams"].items() if v["bump_mm2"] >= 0.50) if max(v["bump_mm2"] for v in row["cams"].values()) >= 0.50 else "NEGATIVE CONTROL BROKEN")), flush=True)
json.dump(res, open("%s/%s.json" % (OUT, LAB), "w"), indent=1)
res = [r for r in res if not r["event"].get("kout2")]; nf = sum(not r["pass"] for r in res)
print("GATE W-SKIN v7 final bound v3 (outside P) %s: %d events, %d at >= 0.50 mm2 at some owner camera -> %s" % (LAB, len(res), nf, "PASS" if nf == 0 else "FAIL"))
