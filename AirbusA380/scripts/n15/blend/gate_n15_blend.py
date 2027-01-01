"""Gates on the REOPENED N15 display blend (fresh Blender process on the saved file; world frame; each gate with a negative control).
usage:
  Blender -b <repo AirbusA380.blend> --python-exit-code 1 -P gate_n15_blend.py -- digest OUT.json
        per-object facet digests and matrices of a blend (run once on the repo blend = the reference for the kept objects)
  Blender -b <saved N15 blend> --python-exit-code 1 -P gate_n15_blend.py -- gate REPO_DIGEST.json OUT.json [TABLE_COPY.blend]
        the gates below; with TABLE_COPY it finally saves a copy of the opened file with every window on scene Table (for the
        C-DEFAULT-SCENE control) - the gated file itself is never saved
  Blender -b <TABLE_COPY.blend> --python-exit-code 1 -P gate_n15_blend.py -- scene-ctl OUT.json
        C-DEFAULT-SCENE: the G-DEFAULT-SCENE predicate on the Table copy must fail
Gates:
  G-BLEND-SET     object set per scene = repo set - 30 N12 gear + 19 run_v01 gear + 2 mouth pads (+ table plate, + A6 camera);
                  every gear / P1F object's mesh facets = its source STL's facets (blendlib digest, file read now), its
                  source_sha256 prop = the file's sha now, its source path = run_v01/stl/body or blend/p1f-1Rb; the 1Rb project
                  and plate G-code shas match kit/a19 P1F; every other object keeps the repo facets and matrix (Table: +drop Z)
                  controls C-SET-C994 (WR truck alloy vs the pre-A19 run_c994 file), C-SET-N12P1F (fore-white vs the repo N12
                  fore-white), C-SET-LEFTOVER (one N12 gear name added to the set)
  G-STAND-POSE    Stand: airframe pitch (fore-white) within 9.859-9.967 (A2 S-STAND range, 3 dp), all legs / nose / airframe on
                  the fore-white matrix, fore-white and stand matrices = the repo seat pose, stand base level (base verts within
                  0.02 of world Z 0, base plane tilt <= 0.05 deg)
                  controls C-STAND-PITCH (+0.2 deg), C-STAND-LEVEL (stand tilted 0.5 deg)
  G-BOGIE-WORLD   Stand: axle line of each main truck (tyre-island centroids, least squares) front-low at hang_cad - pitch
                  (+ the table-pose line angle), |error| <= 0.02 deg: W 18.402 - 9.859 = 8.543, B 12.004 - 9.859 = 2.145
                  controls C-BOGIE-ROT (WR +0.5 deg about its pin), C-BOGIE-TABLE (WR at the table pose on the stand)
  G-BOGIE-SRC     Stand: every truck charcoal vertex (airframe frame) lies on the stand-chain mk_gear15 CAD hang file
                  (gear/run6/stand/gear-cad; same tyres and stops) within 0.001 mm
                  control C-BOGIE-SRC-TABLE (the table pose against the hang files)
  G-TABLE-22      Table: 22 tyre islands (W 4 x 2, B 6 x 2, N 2), every tyre min Z within 0.02 of the table plane Z 0
                  control C-TABLE-22 (WR truck +0.10)
  G-DEFAULT-SCENE every window of the reopened file shows scene Stand and the context scene is Stand
                  control C-DEFAULT-SCENE (a copy saved with the windows on Table, reopened in a fresh process)
  G-LOOK          both scenes Workbench, MATERIAL, STUDIO, cavity BOTH, shadows OFF, AgX      control C-LOOK (Stand shadows on)
  G-CLIP          every camera and 3D view clip 1 / 2000                                  control C-CLIP (A6 camera clip start 0.01)
  G-CAM-FRAME     (run2) render cameras: A6 = owner_n14_cam.json, table-side = the repo EVALUATED matrix + drop Z; >= 0.98 of the
                  aircraft sample vertices (every 97th) inside the frame and clip range of each
                  control C-CAM-STALE (the table camera at the run1 pose: identity + drop, the stale stored repo matrix raised)
All matrices are read after view_layer.update() of both scenes (the repo Table scene stores a stale table-camera matrix)."""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blendlib as BL  # noqa: E402

A = sys.argv[sys.argv.index("--") + 1:]
MODE = A[0]
LINES = []; RES = {"file": bpy.data.filepath, "file_sha256": BL.sha(bpy.data.filepath)}
NG = NC = 0; FAILS = []


def emit(s): print(s, flush=True); LINES.append(s)
def gate(n, ok, t):
    global NG
    NG += 1; emit("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t))
    if not ok: FAILS.append(n)
    return ok
def ctl(n, passed, t):
    global NC
    NC += 1; emit("CONTROL %s %s: %s" % (n, "fails the gate as required: NEGATIVE CONTROL OK" if not passed else "PASSES -> CONTROL BROKEN", t))
    if passed: FAILS.append(n)
    return not passed
def mtx(o): return np.array(o.matrix_world, dtype=np.float64)
def verts(me):
    a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def wv(V, M): return V.astype(np.float64) @ M[:3, :3].T + M[:3, 3]
def tris(me):
    me.calc_loop_triangles(); lt = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", lt)
    return verts(me)[lt.reshape(-1, 3)]
DIG = {}
def mdig(me):
    if me.name not in DIG: DIG[me.name] = BL.digest(tris(me))
    return DIG[me.name]
def base(n): return n.rsplit(" [", 1)[0]


def digest_mode(out):
    d = {}
    for sc in bpy.data.scenes:             # evaluated matrices (a non-window scene can store stale ones)
        for vl in sc.view_layers: vl.update()
    for sc in bpy.data.scenes:
        d[sc.name] = {}
        for o in sc.objects:
            e = dict(type=o.type, matrix=mtx(o).tolist())
            if o.type == "MESH": e["digest"], e["facets"] = mdig(o.data); e["data"] = o.data.name
            d[sc.name][o.name] = e
    json.dump(d, open(out, "w"), indent=0)
    print("DIGEST %s: %s" % (out, {k: len(v) for k, v in d.items()}), flush=True)


def default_scene():
    ws = [w.scene.name for wm in bpy.data.window_managers for w in wm.windows]
    return (len(ws) >= 1 and all(s == "Stand" for s in ws) and bpy.context.scene.name == "Stand"), ws, bpy.context.scene.name


def islands(me):
    nv = len(me.vertices); e = np.empty(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    lab = np.arange(nv)
    for _ in range(100000):
        m = np.minimum(lab[e[:, 0]], lab[e[:, 1]]); new = lab.copy()
        np.minimum.at(new, e[:, 0], m); np.minimum.at(new, e[:, 1], m); new = new[new]
        if np.array_equal(new, lab): break
        lab = new
    return lab


def tyre_list(o, M):
    """[(centroid world, min z world)] of the tyre islands (Z extent >= 5 mm) of a charcoal gear object under matrix M"""
    V = verts(o.data); W = wv(V, M); lab = islands(o.data); out = []
    for k in np.unique(lab):
        w = W[lab == k]
        if np.ptp(V[lab == k][:, 2]) >= 5.0: out.append((w.mean(0), float(w[:, 2].min())))
    return out


def axle_angle(ty):
    """front-low angle (deg) of the least-squares axle line through the axle centres (tyre pairs sorted by world X)"""
    ty = sorted(ty, key=lambda t: t[0][0]); ax = [(ty[i][0] + ty[i + 1][0]) / 2 for i in range(0, len(ty), 2)]
    x = np.array([a[0] for a in ax]); z = np.array([a[2] for a in ax])
    return math.degrees(math.atan(np.polyfit(x, z, 1)[0])), len(ax)


def gate_mode(repj, out, tcopy):
    REF = json.load(open(repj)); st, tb = bpy.data.scenes["Stand"], bpy.data.scenes["Table"]
    for sc in (st, tb):
        for vl in sc.view_layers: vl.update()
    emit("INFO reopened %s sha256 %s (Blender %s)" % (bpy.data.filepath, RES["file_sha256"], bpy.app.version_string))
    gear = {BL.gear_name(h, p, c): (BL.gear_stl(h, p, c), c) for h, p, c in BL.GEAR_PARTS}
    p1f = {n: (os.path.join(BL.P1F, n + ".stl"), c) for n, c in BL.P1F_PARTS}
    n12g = {s: [n for n in REF[s] if REF[s][n]["type"] == "MESH" and any(k in n for k in ("-bogie-", "-leg-", "N-leg", "N-wheel"))] for s in REF}
    DROP = BL.hang_params("WR")["drop"]; TZ = np.eye(4); TZ[2, 3] = DROP
    # ------------------------------------------------------------ G-BLEND-SET
    def expected(s):
        e = {n: REF[s][n]["type"] for n in REF[s] if n not in n12g[s]}
        for g in gear: e["%s [%s]" % (g, s)] = "MESH"
        for n in ("Mouth-pad-R", "Mouth-pad-L"): e["%s [%s]" % (n, s)] = "MESH"
        if s == "Stand": e["View 5 A6 owner camera (owner_n14_cam)"] = "CAMERA"
        else: e["display table plate [Table]"] = "MESH"
        return e
    actual = {s: {o.name: o.type for o in bpy.data.scenes[s].objects} for s in ("Stand", "Table")}
    set_ok = all(actual[s] == expected(s) for s in actual)
    emit("INFO object sets: Stand %d (N12 gear removed %d), Table %d (removed %d); missing %s extra %s" % (
        len(actual["Stand"]), len(n12g["Stand"]), len(actual["Table"]), len(n12g["Table"]),
        {s: sorted(set(expected(s)) - set(actual[s])) for s in actual}, {s: sorted(set(actual[s]) - set(expected(s))) for s in actual}))
    src_bad = []; keep_bad = []; nsrc = nkeep = 0; sdig = {}
    for s in ("Stand", "Table"):
        sc = bpy.data.scenes[s]
        for o in sc.objects:
            b = base(o.name)
            if o.type == "MESH" and (b in gear or b in p1f):
                path, col = gear.get(b) or p1f.get(b)
                if path not in sdig: sdig[path] = BL.stl_digest(path)
                d, n, nd = sdig[path]; md, mn = mdig(o.data); nsrc += 1
                ok = (md == d and o.get("source_path") == path and o.get("source_sha256") == BL.sha(path) and o.get("ams_colour") == col
                      and o.active_material is not None and o.active_material.name == BL.MATN[col])
                if not ok: src_bad.append((o.name, md[:10], d[:10], mn, n))
            elif o.name in REF[s] and o.name not in n12g[s]:
                r = REF[s][o.name]; M = mtx(o); Mr = np.array(r["matrix"])
                if s == "Table" and o.type in ("MESH", "CAMERA"): Mr = TZ @ Mr
                ok = np.abs(M - Mr).max() <= 1e-4 and (o.type != "MESH" or mdig(o.data)[0] == r["digest"]); nkeep += 1
                if not ok: keep_bad.append((o.name, float(np.abs(M - Mr).max())))
    P = json.load(open(BL.P1F + "/p1f-1Rb.json")); import zipfile, hashlib
    kp1f = [p for p in json.load(open(BL.B + "/" + BL.KIT + "/kit-n15-totals.json"))["plates"] if p["slot"] == "P1F"][0]
    g_now = hashlib.sha256(zipfile.ZipFile(P["slice"]).read("Metadata/plate_1.gcode")).hexdigest()
    p1f_ok = BL.sha(P["src"]) == P["src_sha256"] and g_now == P["slice_plate_gcode_sha256"] == kp1f["gcode_sha256"] and P["slice"] == kp1f["src"]
    emit(("INFO 1Rb project %s sha %s (json %s); slice %s plate G-code %s = " + BL.KIT + " P1F %s: %s") % (
        os.path.relpath(P["src"], BL.B), BL.sha(P["src"])[:12], P["src_sha256"][:12], os.path.relpath(P["slice"], BL.B), g_now[:12],
        kp1f["gcode_sha256"][:12], p1f_ok))
    gate("G-BLEND-SET", set_ok and not src_bad and not keep_bad and p1f_ok and nsrc == 2 * (19 + 5),
         ("object sets exact (Stand %d, Table %d); %d gear/P1F objects carry their source facets (" + BL.RUNTAG + " body STLs, 1Rb P1F parts), "
         "shas and AMS materials (bad %s); %d kept objects keep the repo facets and matrices (Table +%.2f Z) (bad %s); 1Rb project "
         "and P1F plate G-code = " + BL.KIT + ": %s") % (len(actual["Stand"]), len(actual["Table"]), nsrc, src_bad[:3], nkeep, DROP, keep_bad[:3], p1f_ok))
    c994 = BL.B + "/gear/run6/run_c994/stl/body/WR-truck__alloy.stl"
    d94 = BL.stl_digest(c994)[0]; dwr = mdig(st.objects["WR-truck-alloy [Stand]"].data)[0]
    ctl("C-SET-C994", dwr == d94, "saved WR-truck-alloy facets %s vs the pre-A19 run_c994 WR-truck__alloy.stl %s" % (dwr[:12], d94[:12]))
    if BL.RUNTAG != "run_v01":   # A20 port (builder, added): the saved WR leg white must not be the A19 run_v01 leg
        v01 = BL.B + "/gear/run7/run_v01/stl/body/WR-leg__white.stl"
        d01 = BL.stl_digest(v01)[0]; dlw = mdig(st.objects["WR-leg-white [Stand]"].data)[0]
        ctl("C-SET-V01LEG", dlw == d01, "saved WR-leg-white facets %s vs the A19 run_v01 WR-leg__white.stl %s" % (dlw[:12], d01[:12]))
    dfw = mdig(st.objects["fore-white [Stand]"].data)[0]
    ctl("C-SET-N12P1F", dfw == REF["Stand"]["fore-white [Stand]"]["digest"], "saved fore-white facets %s vs the repo N12 fore-white %s" % (
        dfw[:12], REF["Stand"]["fore-white [Stand]"]["digest"][:12]))
    a2 = dict(actual["Stand"]); a2["WR-bogie-A-alloy [Stand]"] = "MESH"
    ctl("C-SET-LEFTOVER", a2 == expected("Stand"), "the Stand set with one N12 gear object (WR-bogie-A-alloy) left over")
    # ------------------------------------------------------------ G-STAND-POSE
    fw = st.objects["fore-white [Stand]"]; Ma = mtx(fw); pitch = BL.pitch_deg(Ma)
    rig = [o.name for o in st.objects if o.type == "MESH" and base(o.name) not in ("stand-s4a",) and "-truck-" not in o.name
           and np.abs(mtx(o) - Ma).max() > 1e-5]
    so = st.objects["stand-s4a [Stand]"]; Ms = mtx(so)
    seat = max(np.abs(Ma - np.array(REF["Stand"]["fore-white [Stand]"]["matrix"])).max(), np.abs(Ms - np.array(REF["Stand"]["stand-s4a [Stand]"]["matrix"])).max())
    Vs = verts(so.data)
    def level(M):
        W = wv(Vs, M); zmin = W[:, 2].min(); bot = W[W[:, 2] <= zmin + 0.05]
        A_ = np.c_[bot[:, 0], bot[:, 1], np.ones(len(bot))]; c = np.linalg.lstsq(A_, bot[:, 2], rcond=None)[0]
        tilt = math.degrees(math.atan(math.hypot(c[0], c[1])))
        return zmin, float(np.ptp(bot[:, 2])), tilt, np.ptp(bot[:, 0]), np.ptp(bot[:, 1]), len(bot)
    z0, sp, tilt, fx, fy, nb = level(Ms)
    def pose_ok(p, z0_, tilt_): return 9.859 <= round(p, 3) <= 9.967 and not rig and seat <= 1e-5 and abs(z0_) <= 0.02 and tilt_ <= 0.05 and min(fx, fy) >= 20
    gate("G-STAND-POSE", pose_ok(pitch, z0, tilt),
         "Stand airframe pitch %.4f deg (A2 S-STAND 9.859-9.967); objects off the fore-white matrix (trucks excepted): %s; "
         "fore-white + stand matrices vs the repo seat pose max |d| %.2e; stand base %d verts at Z %+.4f (spread %.4f), plane tilt "
         "%.4f deg (<= 0.05), footprint %.1f x %.1f mm" % (pitch, rig or "none", seat, nb, z0, sp, tilt, fx, fy))
    Rp = np.array(Matrix.Rotation(math.radians(0.2), 4, "Y")) @ Ma   # Blender +Y rotation = nose up (pitch_deg)
    ctl("C-STAND-PITCH", pose_ok(BL.pitch_deg(Rp), z0, tilt), "fore-white pitched +0.2 deg: pitch %.4f" % BL.pitch_deg(Rp))
    c_ = wv(Vs, Ms).mean(0); Rl = np.array(Matrix.Translation(Vector(c_)) @ Matrix.Rotation(math.radians(0.5), 4, "Y") @ Matrix.Translation(-Vector(c_))) @ Ms
    z1, _, t1, _, _, _ = level(Rl)
    ctl("C-STAND-LEVEL", pose_ok(pitch, z1, t1), "stand tilted 0.5 deg about Y: base Z %+.4f, tilt %.4f deg" % (z1, t1))
    # ------------------------------------------------------------ G-BOGIE-WORLD / G-BOGIE-SRC / G-TABLE-22
    Mt = mtx(tb.objects["fore-white [Table]"]); ang = {}; ok_w = True; ex = {}
    for h in BL.HANDS:
        hp = BL.hang_params(h); o = st.objects["%s-truck-charcoal [Stand]" % h]
        a, nax = axle_angle(tyre_list(o, mtx(o)))
        a0, _ = axle_angle(tyre_list(tb.objects["%s-truck-charcoal [Table]" % h], mtx(tb.objects["%s-truck-charcoal [Table]" % h])))
        want = hp["ang"] - pitch + a0; ang[h] = (a, want, a0, nax); ex[h] = want
        ok_w &= abs(a - want) <= 0.02 and abs(a0) <= 0.02 and nax == (2 if h[0] == "W" else 3)
    gate("G-BOGIE-WORLD", ok_w, "Stand axle lines front-low (world): " + "; ".join(
        "%s %.4f deg (want %.4f = hang %.4f - pitch %.4f + table line %+.4f; %d axles)" % (h, a, w, BL.hang_params(h)["ang"], pitch, a0, n)
        for h, (a, w, a0, n) in ang.items()) + "; tolerance 0.02 deg")
    o = st.objects["WR-truck-charcoal [Stand]"]; hp = BL.hang_params("WR"); pin_w = Ma @ np.r_[hp["pin"], 1.0]
    # +0.5 deg front-low about the pin: body rotation -0.5 deg about the body Y axis, expressed in world
    Rb = np.array(Matrix.Translation(Vector(hp["pin"])) @ Matrix.Rotation(math.radians(-0.5), 4, "Y") @ Matrix.Translation(-Vector(hp["pin"])))
    ar, _ = axle_angle(tyre_list(o, Ma @ Rb @ np.linalg.inv(Ma) @ mtx(o)))
    ctl("C-BOGIE-ROT", abs(ar - ex["WR"]) <= 0.02, "WR truck +0.5 deg about its pin (world %s): axle line %.4f vs %.4f" % (np.round(pin_w[:3], 3).tolist(), ar, ex["WR"]))
    at, _ = axle_angle(tyre_list(o, Ma))
    ctl("C-BOGIE-TABLE", abs(at - ex["WR"]) <= 0.02, "WR truck at the table pose on the stand: axle line %.4f vs %.4f" % (at, ex["WR"]))
    worst = 0.0; worst_t = 0.0
    for h in BL.HANDS:
        ref = np.vstack([BL.read_stl(os.path.join(BL.GEARCAD, "%s-bogie-%s__hang__charcoal.stl" % (h, hf))).reshape(-1, 3) for hf in "AB"])
        kd = KDTree(len(ref))
        for i, v in enumerate(ref): kd.insert(Vector(v.tolist()), i)
        kd.balance()
        o = st.objects["%s-truck-charcoal [Stand]" % h]; Vb = wv(verts(o.data), np.linalg.inv(Ma) @ mtx(o))
        worst = max(worst, max(kd.find(Vector(v.tolist()))[2] for v in Vb))
        if h == "WR": worst_t = max(kd.find(Vector(v.tolist()))[2] for v in verts(o.data).astype(np.float64))
    gate("G-BOGIE-SRC", worst <= 0.001, "Stand truck charcoal (airframe frame) vs gear/run6/stand/gear-cad hang charcoal files (the stand-chain "
         "CAD hang, same tyres and stops): max nearest distance %.6f mm (<= 0.001)" % worst)
    ctl("C-BOGIE-SRC-TABLE", worst_t <= 0.001, "WR truck charcoal at the table pose vs the hang files: max %.4f mm" % worst_t)
    def table_tyres(lift):
        T = []
        for o in tb.objects:
            if o.type == "MESH" and base(o.name).endswith("-charcoal") and ("-truck-" in o.name or base(o.name) == "N-charcoal"):
                M = mtx(o).copy()
                if lift and o.name.startswith(lift[0]): M[2, 3] += lift[1]
                T += [(base(o.name),) + t for t in tyre_list(o, M)]
        return T
    plate = tb.objects["display table plate [Table]"]; pz = wv(verts(plate.data), mtx(plate))[:, 2]
    def t22(T): return len(T) == 22 and max(abs(t[2]) for t in T) <= 0.02 and np.ptp(pz) == 0 and pz[0] == 0
    T = table_tyres(None); zs = [t[2] for t in T]
    for t in T: emit("INFO Table tyre %-18s min z %+.5f centre %s" % (t[0], t[2], np.round(t[1], 2).tolist()))
    gate("G-TABLE-22", t22(T), "Table: %d tyre islands (need 22), min Z %+.5f..%+.5f (|z| <= 0.02 on the table plane; plate Z %.3f..%.3f)"
         % (len(T), min(zs), max(zs), pz.min(), pz.max()))
    Tc = table_tyres(("WR-truck-charcoal", 0.10)); zc = [t[2] for t in Tc]
    ctl("C-TABLE-22", t22(Tc), "WR truck +0.10: %d tyres, min Z %+.4f..%+.4f" % (len(Tc), min(zc), max(zc)))
    # ------------------------------------------------------------ G-DEFAULT-SCENE, G-LOOK, G-CLIP
    ok, ws, cs = default_scene()
    gate("G-DEFAULT-SCENE", ok, "reopened file: window scenes %s, context scene %s (need Stand)" % (ws, cs))
    def look(sc):
        s = sc.display.shading
        return (sc.render.engine == "BLENDER_WORKBENCH" and s.color_type == "MATERIAL" and s.light == "STUDIO" and s.show_cavity and
                s.cavity_type == "BOTH" and not s.show_shadows and sc.view_settings.view_transform == "AgX")
    gate("G-LOOK", look(st) and look(tb), "Stand %s, Table %s: Workbench, MATERIAL, STUDIO %s, cavity BOTH, shadows OFF (%s/%s), AgX" % (
        look(st), look(tb), st.display.shading.studio_light, st.display.shading.show_shadows, tb.display.shading.show_shadows))
    st.display.shading.show_shadows = True
    ctl("C-LOOK", look(st) and look(tb), "Stand shadows switched on in memory")
    st.display.shading.show_shadows = False
    def clips():
        c = [(o.name, o.data.clip_start, o.data.clip_end) for o in bpy.data.objects if o.type == "CAMERA"]
        v = [(scr.name, s.clip_start, s.clip_end) for scr in bpy.data.screens for a in scr.areas for s in a.spaces if s.type == "VIEW_3D"]
        return c, v, all(abs(a - 1) < 1e-6 and abs(b - 2000) < 1e-3 for _, a, b in c + v)
    c, v, ok = clips()
    gate("G-CLIP", ok and len(c) == 6, "%d cameras, %d 3D views at clip 1 / 2000: %s" % (len(c), len(v), ok))
    a6 = bpy.data.objects["View 5 A6 owner camera (owner_n14_cam)"].data; a6.clip_start = 0.01
    ctl("C-CLIP", clips()[2], "A6 camera clip start 0.01 in memory"); a6.clip_start = 1.0
    # ------------------------------------------------------------ G-CAM-FRAME (run2: the run1 table camera was raised from a stale matrix)
    from bpy_extras.object_utils import world_to_camera_view
    J = json.load(open(BL.CAMJ))
    def frame_frac(sc, co, step=97):
        sc.render.resolution_x, sc.render.resolution_y = [int(v) for v in co["res"]]; sc.render.resolution_percentage = 100
        n = k = 0
        for o in sc.objects:
            if o.type != "MESH" or base(o.name) in ("stand-s4a", "display table plate"): continue
            W = wv(verts(o.data)[::step], mtx(o))
            for w in W:
                p = world_to_camera_view(sc, co, Vector(w)); n += 1
                k += (0 <= p.x <= 1 and 0 <= p.y <= 1 and co.data.clip_start <= p.z <= co.data.clip_end)
        return k / max(n, 1), n
    ca6 = st.objects["View 5 A6 owner camera (owner_n14_cam)"]; ctb = tb.objects["View 4 table side pitch 0"]
    a6m = np.abs(mtx(ca6) - np.array(J["cam_world_matrix"])).max()
    a6ok = (a6m <= 1e-4 and abs(ca6.data.lens - J["lens_mm"]) < 1e-4 and abs(ca6.data.shift_x - J["shift_x"]) < 1e-6
            and abs(ca6.data.shift_y - J["shift_y"]) < 1e-6 and list(ca6["res"]) == [int(J["W"]), int(J["H"])])
    tbm = np.abs(mtx(ctb) - TZ @ np.array(REF["Table"][ctb.name]["matrix"])).max()
    fa, na = frame_frac(st, ca6); ft, nt = frame_frac(tb, ctb)
    gate("G-CAM-FRAME", a6ok and tbm <= 1e-4 and fa >= 0.98 and ft >= 0.98,
         "render cameras on the evaluated reopened file: A6 = owner_n14_cam.json (matrix max |d| %.1e, lens/shift/res %s); "
         "table-side = repo evaluated matrix +%.2f Z (max |d| %.1e) at %s; aircraft sample vertices in frame and clip: A6 %.4f of %d, "
         "table-side %.4f of %d (need >= 0.98)" % (a6m, a6ok, DROP, tbm, np.round(mtx(ctb)[:3, 3], 2).tolist(), fa, na, ft, nt))
    keep = ctb.matrix_world.copy(); S = Matrix.Identity(4); S[2][3] = DROP
    ctb.matrix_world = S; tb.view_layers[0].update()            # the run1 defect: +drop applied to the repo's stale stored identity
    fs, ns = frame_frac(tb, ctb); tbs = np.abs(mtx(ctb) - TZ @ np.array(REF["Table"][ctb.name]["matrix"])).max()
    ctl("C-CAM-STALE", tbs <= 1e-4 and fs >= 0.98, "table camera at the run1 pose (identity +%.2f Z): matrix |d| %.1f, in frame %.4f of %d"
        % (DROP, tbs, fs, ns))
    ctb.matrix_world = keep; tb.view_layers[0].update()
    RES.update(pitch=pitch, axle=ang, table_tyres=[(t[0], t[2]) for t in T], window_scenes=ws, stand_base=dict(z=z0, tilt=tilt))
    if tcopy:
        for wm in bpy.data.window_managers:
            for w in wm.windows: w.scene = tb
        bpy.ops.wm.save_as_mainfile(filepath=tcopy, copy=True, compress=True)
        emit("INFO C-DEFAULT-SCENE copy saved with the windows on Table: %s (the gated file is not saved)" % tcopy)


if MODE == "digest":
    digest_mode(A[1]); sys.exit(0)
OUT = A[2] if MODE == "gate" else A[1]
if MODE == "gate":
    gate_mode(A[1], OUT, A[3] if len(A) > 3 else None)
elif MODE == "scene-ctl":
    ok, ws, cs = default_scene()
    ctl("C-DEFAULT-SCENE", ok, "copy saved with the windows on Table, reopened in a fresh process: window scenes %s, context scene %s" % (ws, cs))
emit("SUMMARY %s: %d gates, %d controls, failing %s" % (MODE, NG, NC, FAILS or "none"))
RES.update(lines=LINES, fails=FAILS)
json.dump(RES, open(OUT, "w"), indent=1, default=str)
sys.exit(1 if FAILS else 0)
