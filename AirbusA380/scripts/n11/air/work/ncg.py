"""A2 N-CG on deposits. Mass from G-code extrusion (reader v2: E>0 moves with XY length > 0 only; zero-length E moves skipped),
features excluding support/brim/skirt/tower/purge/flush/custom; filament 1.75, density 1.26 g/cm3 (project).
Each segment is mapped to the body frame (assembled table pose; T-stance |pitch| <= 0.10 deg so body X = table X):
 fore/aft by the a0 placement (bed = body@RB + off); P2/P3 objects by rigid fits of the bed meshes to n9x125 (residual reported).
usage: ncg.py LABEL FORE_DIR AFT_DIR P2_DIR P3_DIR"""
import sys, re, math, json, zipfile, itertools, hashlib, numpy as np, trimesh
from scipy.spatial import cKDTree
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/scripts/n9")
from l2_probe import arc, NUM, PREFIX
lab, FD, AD, P2D, P3D = sys.argv[1:6]
AF = math.pi*1.75**2/4; RHO = 1.26e-3
AUX = ("support", "brim", "skirt", "tower", "purge", "flush", "custom", "prime")
def segs(g3):
    raw = zipfile.ZipFile(g3).read("Metadata/plate_1.gcode").decode(errors="ignore")
    out = []; xy = np.zeros(2); E = 0.; zt = 0.; h = .2; role = ""; rel = True; t = 0
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith(";"):
            if line.startswith("; Z_HEIGHT:"): zt = float(line.split(":")[1])
            elif line.startswith("; LAYER_HEIGHT:"): h = float(line.split(":")[1])
            elif line.startswith("; FEATURE:"): role = line.split(":", 1)[1].strip().lower()
            continue
        if re.fullmatch("T[0-9]+", line): t = int(line[1:]); continue
        m = PREFIX.match(line)
        if not m: continue
        cmd = m[1]
        if cmd in ("M82", "M83"): rel = cmd == "M83"; continue
        s = line.split(";", 1)[0]; v = {a: float(b) for a, b in NUM.findall(s)}
        if cmd == "G92": E = v.get("E", E); continue
        if cmd not in ("G0", "G1", "G2", "G3"): continue
        nxt = np.array([v.get(a, xy[j]) for j, a in enumerate("XY")])
        e = v.get("E", 0.) if rel else v.get("E", E)-E
        if "E" in v and not rel: E = v["E"]
        if e > 0 and not any(k in role for k in AUX):
            path = arc(xy, nxt, v, 1 if cmd[-1] == "3" else -1) if cmd[-1] in "23" else np.stack((xy, nxt))
            sl = np.linalg.norm(np.diff(path, axis=0), axis=1); L = sl.sum()
            if L > 1e-9:                                        # reader v2: zero-length E moves skipped
                mid = (path[:-1]+path[1:])/2; w = sl/L
                for p, ww in zip(mid, w): out.append((p[0], p[1], zt-h/2, e*ww*AF*RHO, t))
        xy = nxt
    return np.array(out), hashlib.sha256(raw.encode()).hexdigest()
def body_part(d, part):
    spec = json.load(open(f"{d}/a0-spec.json"))["place"][part]; RB = np.array(spec["bed_rot_body_to_bed"]); off = np.array(spec["bed_offset"])
    S, sha = segs(f"{d}/{part}.gcode.3mf")
    B = (S[:, :3]-off)@RB.T
    return [dict(name="P1-"+part, m=S[:, 3], X=B, sha=sha)]
D = np.load("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/air-prep/work/n9x125.npz")
def bed_objects(p3mf):
    z = zipfile.ZipFile(p3mf); top = z.read("3D/3dmodel.model").decode(); om = z.read("3D/Objects/object_1.model").decode()
    ms = z.read("Metadata/model_settings.config").decode()
    names = [n for _, n in re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]*)"', ms)]
    comps = re.findall(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', top, re.S)
    it = dict(re.findall(r'<item objectid="(\d+)"[^>]*transform="[^"]*? ([-\d.]+ [-\d.]+ [-\d.]+)"', top))
    meshes = {i: np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', b), float) for i, b in re.findall(r'<object id="(\d+)"[^>]*>\s*<mesh>(.*?)</mesh>', om, re.S)}
    return {nm: np.concatenate([meshes[i] for i in re.findall(r'objectid="(\d+)"', c)])+np.array(it[oid].split(), float) for (oid, c), nm in zip(comps, names)}
def fit(nm, Q):
    keys = [k for k in D.files if k == nm or re.fullmatch(re.escape(nm)+r"-\d", k)]
    P = np.unique(np.concatenate([D[k].reshape(-1, 3) for k in keys]).round(5), axis=0); T = cKDTree(Q); best = None
    for perm in itertools.permutations(range(3)):
        for sg in itertools.product([1, -1], repeat=3):
            R = np.zeros((3, 3))
            for i, (p, s) in enumerate(zip(perm, sg)): R[i, p] = s
            if np.linalg.det(R) < 0: continue
            X = P@R.T; t = Q.min(0)-X.min(0)
            if np.abs(X.max(0)+t-Q.max(0)).max() > 0.5: continue
            d, _ = T.query(X[::max(1, len(X)//3000)]+t)
            if best is None or d.mean() < best[0]: best = (d.mean(), R, t)
    if best is None: return None, None, None, keys          # not an axis-permutation pose (outer engines): centroid fallback
    R, t = best[1], best[2]
    for _ in range(5):
        X = P[::max(1, len(P)//5000)]@R.T+t; d, i = T.query(X); t = t+np.median(Q[i]-X, axis=0)
    d, _ = T.query(P[::max(1, len(P)//5000)]@R.T+t)
    return R, t, float(np.percentile(d, 95)), keys
def plate_parts(d, nm3):
    objs = bed_objects(f"{d}/{nm3}.3mf"); S, sha = segs(f"{d}/{nm3}.gcode.3mf")
    names = list(objs); boxes = np.array([[objs[n][:, 0].min(), objs[n][:, 1].min(), objs[n][:, 0].max(), objs[n][:, 1].max()] for n in names])
    # assign by distance to each object's bbox in XY (objects are disjoint on the plate)
    dx = np.maximum(0, np.maximum(boxes[None, :, 0]-S[:, None, 0], S[:, None, 0]-boxes[None, :, 2]))
    dy = np.maximum(0, np.maximum(boxes[None, :, 1]-S[:, None, 1], S[:, None, 1]-boxes[None, :, 3]))
    own = np.argmin(dx**2+dy**2, axis=1); far = np.sqrt((dx**2+dy**2)[np.arange(len(S)), own])
    out = []
    for j, n in enumerate(names):
        sel = own == j; R, t, r95, keys = fit(n, objs[n])
        Bp = np.c_[S[sel, :2], S[sel, 2]]
        if R is None:   # deposited mass at the solid-volume centroid of the body-frame mesh (all colour parts)
            tm = [trimesh.Trimesh(D[k].reshape(-1, 3), np.arange(D[k].shape[0]*3).reshape(-1, 3)) for k in keys]
            for q in tm: q.merge_vertices()
            vol = np.array([q.volume for q in tm]); cm = (vol[:, None]*np.array([q.center_mass for q in tm])).sum(0)/vol.sum()
            X = np.repeat(cm[None], sel.sum(), axis=0); r95 = "centroid-fallback"
        else: X = (Bp-t)@R
        out.append(dict(name=n, m=S[sel, 3], X=X, sha=sha, fit_p95=r95, keys=keys, far_max=float(far[sel].max())))
    return out
parts = body_part(FD, "fore")+body_part(AD, "aft")+plate_parts(P2D, "P2")+plate_parts(P3D, "P3")
# gear: ESTIMATES (G0 deposited bogie halves; legs/NLG = N9 STL volume x1.25^3 x 1.26, solid; positions = STL volume centroid x1.25)
REPO = "/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/stl/"
gear = []   # assembled pose: X/Y from the socket datums (sockets/sockets.json), bogie X at the ruled pins, table Z ~ wheel centre
SK = json.load(open("sockets/sockets.json")); PIN = SK["pins"]; SO = SK["sockets"]
def ax(k): return SO[k]["axis_point_at_enclosed_z"]
for g, half, px in (("WL", .597, PIN["WLG_mid_wheelbase_X"]), ("WR", .597, PIN["WLG_mid_wheelbase_X"]), ("BL", .951, PIN["BLG_mid_wheelbase_X"]), ("BR", .951, PIN["BLG_mid_wheelbase_X"])):
    a_ = ax(g); gear.append(dict(name=f"{g}-bogie", mass=2*half, X=[px, a_[1], 4.0], src="G0 deposited 2 halves; X mid-wheelbase, Y socket axis"))
    l = trimesh.load(REPO+f"{g}-leg-3.stl"); gear.append(dict(name=f"{g}-leg", mass=l.volume*1.25**3*RHO, X=[a_[0], a_[1], 8.0], src="ESTIMATE N9 STL vol x1.25^3 solid; at socket axis"))
a_ = ax("N")
for nm, z in (("N-leg-3", 14.0), ("N-wheels-2", 4.0)):
    l = trimesh.load(REPO+nm+".stl"); gear.append(dict(name=nm, mass=l.volume*1.25**3*RHO, X=[PIN["NLG_axle_X"] if "wheels" in nm else a_[0], 0.0, z], src="ESTIMATE N9 STL vol x1.25^3 solid; at NLG socket/axle"))
rows = []; Mt = 0; Mx = np.zeros(3)
for p in parts:
    m = p["m"].sum(); c = (p["m"][:, None]*p["X"]).sum(0)/m; Mt += m; Mx += m*c
    rows.append(dict(name=p["name"], grams=round(float(m), 3), cg=np.round(c, 3).tolist(), fit_p95=p.get("fit_p95"), far_max=p.get("far_max")))
for g in gear:
    Mt += g["mass"]; Mx += g["mass"]*np.array(g["X"]); rows.append(dict(name=g["name"], grams=round(g["mass"], 3), cg=np.round(g["X"], 3).tolist(), src=g["src"]))
cg = Mx/Mt
XW = 169.975-0.40*1.38; XB = 186.355-0.40*1.38; XN = 24.85; LIM = XW-0.02*(XW-XN)
def share(f): XM = (1-f)*XW+f*XB; return (XM-cg[0])/(XM-XN)
sh = {f: share(f) for f in (0, .5, 1)}
ok = cg[0] <= 166.53 and all(v >= .02 for v in sh.values())
line = "N-CG %s: deposited X_CG %.3f (<= 166.53; limit formula %.3f; target 165.5), Y %.3f Z %.3f, total %.2f g (airframe %.2f deposited + gear %.2f, gear ESTIMATE), nose share f=0 %.2f%% f=0.5 %.2f%% f=1 %.2f%% (each >= 2.0%%), solved stance: pending G3 -> %s" % (
    lab, cg[0], LIM, cg[1], cg[2], Mt, sum(r["grams"] for r in rows[:len(parts)]), sum(g["mass"] for g in gear), 100*sh[0], 100*sh[.5], 100*sh[1], "PASS" if ok else "FAIL")
print(line)
if lab.startswith("ctl"): print(("NEGATIVE CONTROL OK N-CG %s" % lab) if not ok else "NEGATIVE CONTROL BROKEN N-CG %s" % lab)
for r in rows: print("  ", r)
json.dump(dict(line=line, cg=cg.tolist(), total_g=Mt, shares={str(k): v for k, v in sh.items()}, X_Weff=XW, X_Beff=XB, rows=rows,
               slices={p["name"]: p["sha"] for p in parts}), open(f"a2/ncg-{lab}.json", "w"), indent=1)
