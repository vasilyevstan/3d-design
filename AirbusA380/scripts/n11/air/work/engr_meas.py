"""N11 prep: deposited minimums of the engraved lines on P1A (aft body + fin) and P2 (wings, stabilisers).  Measure only.

Method (the same for CAD and G-code, so the two read on one scale):
  frame F: P1A = body frame (bed -> body with a0-spec.json), P2 = bed frame per object (the surfaces stand vertical).
  For every printed layer z (G-code Z_HEIGHT, CAD section at z - h/2) and each side s = +/-y, the skin map
  S_s(x, z) = outermost s*y of material on the column x (grid DX).  CAD: the section rings sampled at DX/2.
  G-code: the Outer wall / Overhang wall beads as capsules of the flow-derived width ew (clip 0.6..1.35 w).
  Recess r = baseline - S, baseline = median of S over a WIN window (along x for steep lines, along z for flat ones).
  CAD lines = connected components of r_CAD >= RMIN (>= MINPIX cells).  For each line, rows across it:
    depth = max r in the row; width = cells with r >= depth/2 times the cell pitch, projected to the line normal.
  Reported per line: CAD and deposited depth/width (median, min over rows that hold the line), and 'held' = share of
  rows where the deposited recess >= RMIN.  The deposited minimum of a plate = the min over the lines that print
  (held >= 0.9).
usage: engr_meas.py P1A|P2 OUTJSON [--ctl-fill]   (--ctl-fill: control, the CAD recess is filled on the deposits -> must read 0 held)
"""
import sys, os, json, math, zipfile, re, numpy as np, trimesh
from pathlib import Path
from scipy.ndimage import median_filter, label
sys.path.insert(0, str(Path(__file__).parent))
from dep_read import moves
AIR = Path(__file__).resolve().parent.parent
DX = 0.02; WIN = 1.6; RMIN = 0.03; MINPIX = 40
PLATE = sys.argv[1]; OUTJ = Path(sys.argv[2]); CTL = "--ctl-fill" in sys.argv
PROBES = json.load(open(os.environ["ENGR_PROBES"])) if os.environ.get("ENGR_PROBES") else []

def ew_of(e, L, h, w):
    v = e*math.pi*(1.75/2)**2/max(L, 1e-9)/h+(1-math.pi/4)*h
    return float(np.clip(v, .6*w, 1.35*w))

def load_layers(g3mf, to_frame, keep):
    raw = zipfile.ZipFile(g3mf).read("Metadata/plate_1.gcode")
    L = {}
    for i, obj, z, h, role, tool, w, e, path in moves(raw):
        if role not in (b"Outer wall", b"Overhang wall"): continue
        xy = path; L_ = np.linalg.norm(np.diff(xy, axis=0), axis=1).sum()
        P = to_frame(np.c_[xy, np.full(len(xy), z)])
        if not keep(P): continue
        L.setdefault(round(z, 4), dict(h=h, segs=[]))["segs"].append((P, ew_of(e, L_, h, w)))
    return L

def skin_from_segs(segs, xs, z):
    up = np.full(len(xs), -np.inf); dn = np.full(len(xs), np.inf)
    A = np.concatenate([P[:-1, :2] for P, _ in segs]); B = np.concatenate([P[1:, :2] for P, _ in segs])
    R = np.concatenate([np.full(len(P)-1, ew/2) for P, ew in segs])
    n = np.maximum(2, (np.linalg.norm(B-A, axis=1)/DX*2).astype(int)+1)
    k = np.repeat(np.arange(len(A)), n); t = np.concatenate([np.linspace(0, 1, m) for m in n])
    q = A[k]+t[:, None]*(B[k]-A[k]); r = R[k]
    for off in np.arange(-0.6, 0.6+1e-9, DX):
        ok = np.abs(off) <= r
        if not ok.any(): continue
        dy = np.sqrt(np.maximum(r[ok]**2-off**2, 0)); j = np.rint((q[ok, 0]+off-xs[0])/DX).astype(int); g = (j >= 0) & (j < len(xs))
        np.maximum.at(up, j[g], (q[ok, 1]+dy)[g]); np.minimum.at(dn, j[g], (q[ok, 1]-dy)[g])
    return up, dn

def skin_from_mesh(mesh, xs, z):
    up = np.full(len(xs), -np.inf); dn = np.full(len(xs), np.inf)
    sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if sec is None: return up, dn
    for d in sec.discrete:
        d = d[:, :2]
        for a, b in zip(d[:-1], d[1:]):
            n = max(2, int(np.linalg.norm(b-a)/(DX/2))+1); q = a+np.linspace(0, 1, n)[:, None]*(b-a)
            j = np.rint((q[:, 0]-xs[0])/DX).astype(int); ok = (j >= 0) & (j < len(xs))
            np.maximum.at(up, j[ok], q[ok, 1]); np.minimum.at(dn, j[ok], q[ok, 1])
    return up, dn

def recess(S, axis):
    n = int(round(WIN/DX)) if axis == 1 else max(5, int(round(WIN/0.12)))
    good = np.isfinite(S); Sf = np.where(good, S, np.nan)
    fill = np.where(good, S, np.nanmedian(Sf) if good.any() else 0)
    base = median_filter(fill, size=(1, n) if axis == 1 else (n, 1), mode="nearest")
    r = base-fill; r[~good] = 0
    # only interior cells: the baseline window must sit on skin on both sides
    from scipy.ndimage import minimum_filter
    inside = minimum_filter(good.astype(np.uint8), size=(1, n) if axis == 1 else (n, 1), mode="constant") > 0
    r[~inside] = 0
    return r

def measure(name, mesh, layers, xs, zoff=0.0):
    # layer keys are bed Z; the CAD mesh is in the deposit frame, whose Z = bed Z + zoff
    zk = sorted(layers); zs = [z+zoff for z in zk]; out = []
    res = {}
    for side, sg in (("+y", 1), ("-y", -1)):
        C = np.full((len(zs), len(xs)), np.nan); Dp = np.full((len(zs), len(xs)), np.nan)
        for i, (z, zb) in enumerate(zip(zk, zs)):
            h = layers[z]["h"]
            cu, cd = skin_from_mesh(mesh, xs, zb-h/2); du, dd = skin_from_segs(layers[z]["segs"], xs, zb)
            C[i] = cu if sg > 0 else -cd; Dp[i] = du if sg > 0 else -dd
        C[~np.isfinite(C)] = np.nan; Dp[~np.isfinite(Dp)] = np.nan
        Dc = Dp-np.nanmedian(Dp-C)   # register the deposited skin to CAD (the outer-wall bead centre sits ew/2 inside)
        for axis in (1, 0):
            rc = recess(C, axis); rd = recess(Dc, axis)
            if CTL: rd = np.where(rc >= RMIN, 0.0, rd)
            if axis == 0:   # N11 probes: a known flat line (object, x0, x1, z) read directly on the maps, for lines merged into a crossing CAD component
                for pr in PROBES:
                    if pr["object"] != name: continue
                    jj_ = np.nonzero((xs >= pr["x"][0]) & (xs <= pr["x"][1]))[0]; zr = np.array(zs)
                    ii_ = np.nonzero(np.abs(zr-pr["z"]) <= 0.45)[0]
                    if len(jj_) == 0 or len(ii_) == 0: continue
                    pitch = float(np.median(np.diff(zs))); lo, hi = max(ii_.min()-2, 0), ii_.max()+3
                    cd_, dd_, dw_, held, cols = [], [], [], 0, 0
                    for j in jj_:
                        prc = rc[ii_, j]; dc = float(np.nanmax(prc)) if np.isfinite(prc).any() else 0.0
                        if dc < RMIN: continue
                        cols += 1; prd = rd[lo:hi, j]; dd = float(np.nanmax(prd)) if np.isfinite(prd).any() else 0.0
                        cd_.append(dc); dd_.append(max(dd, 0)); dw_.append(float((prd >= max(dd, 1e-9)/2).sum())*pitch if dd >= RMIN else 0.0); held += dd >= RMIN
                    out.append(dict(object=name, side=side, axis="probe", probe=pr["id"], x=pr["x"], z=[pr["z"], pr["z"]], cols=cols, cad_cols_share=round(cols/len(jj_), 3),
                                    cad_depth=dict(med=round(float(np.median(cd_)), 3) if cd_ else 0), dep_depth=dict(med=round(float(np.median(dd_)), 3) if dd_ else 0),
                                    dep_width=dict(med=round(float(np.median(dw_)), 3) if dw_ else 0), held=round(held/max(cols, 1), 3), length=float(np.ptp(pr["x"])), angle_from_vertical_deg=90.0))
            lab, n = label(rc >= RMIN)
            for k in range(1, n+1):
                ii, jj = np.nonzero(lab == k)
                if len(ii) < MINPIX: continue
                P = np.c_[xs[jj], np.array(zs)[ii]]; c = P.mean(0)
                w_, v_ = np.linalg.eigh(np.cov((P-c).T)); d = v_[:, -1]          # line direction in (x, z)
                steep = abs(d[1]) >= abs(d[0])
                if (axis == 1) != steep: continue                                 # each line once, on its own axis
                length = float(np.ptp((P-c)@d))
                if length < 1.0: continue
                proj = abs(d[1]) if axis == 1 else abs(d[0])                     # row cut -> normal width factor
                pitch = DX if axis == 1 else float(np.median(np.diff(zs)))
                rows = np.unique(ii) if axis == 1 else np.unique(jj)
                cd_, cw_, dd_, dw_, held = [], [], [], [], 0
                for r_ in rows:
                    if axis == 1: sel = jj[ii == r_]; lo, hi = sel.min()-3, sel.max()+4; prc = rc[r_, lo:hi]; prd = rd[r_, lo:hi]
                    else: sel = ii[jj == r_]; lo, hi = max(sel.min()-2, 0), sel.max()+3; prc = rc[lo:hi, r_]; prd = rd[lo:hi, r_]
                    dc = float(np.nanmax(prc)); dd = float(np.nanmax(prd)) if np.isfinite(prd).any() else 0.0
                    cd_.append(dc); cw_.append(float((prc >= dc/2).sum())*pitch*proj)
                    dd_.append(max(dd, 0.0)); dw_.append(float((prd >= max(dd, 1e-9)/2).sum())*pitch*proj if dd >= RMIN else 0.0)
                    held += dd >= RMIN
                X0, X1 = float(P[:, 0].min()), float(P[:, 0].max()); Z0, Z1 = float(P[:, 1].min()), float(P[:, 1].max())
                out.append(dict(object=name, side=side, axis="steep" if axis == 1 else "flat", x=[round(X0, 2), round(X1, 2)], z=[round(Z0, 2), round(Z1, 2)],
                                length=round(length, 2), angle_from_vertical_deg=round(math.degrees(math.atan2(abs(d[0]), abs(d[1]))), 1), rows=int(len(rows)),
                                cad_depth=dict(med=round(float(np.median(cd_)), 3), min=round(float(np.min(cd_)), 3)),
                                cad_width=dict(med=round(float(np.median(cw_)), 3), min=round(float(np.min(cw_)), 3)),
                                dep_depth=dict(med=round(float(np.median(dd_)), 3), min=round(float(np.min(dd_)), 3)),
                                dep_width=dict(med=round(float(np.median(dw_)), 3), min=round(float(np.min([w for w in dw_ if w > 0] or [0])), 3)),
                                held=round(held/len(rows), 3)))
    return out

lines = []
if PLATE == "P1A":
    d = Path(os.environ.get("ENGR_DIR", AIR/"a2/ncg")); spec = json.load(open(d/"a0-spec.json"))["place"]["aft"]
    RB = np.array(spec["bed_rot_body_to_bed"]); off = np.array(spec["bed_offset"])
    to_body = lambda P: np.c_[(np.c_[P[:, :2]-off[:2], np.zeros(len(P))]@RB.T)[:, :2], P[:, 2]-off[2]]
    mesh = trimesh.util.concatenate([trimesh.load(d/("aft-body-%d.stl" % k)) for k in (1, 2, 3, 4)])
    X0 = 263.584-0.5; X1 = float(mesh.bounds[1, 0])+0.5
    layers = load_layers(Path(os.environ.get("ENGR_GCODE", d/"aft.gcode.3mf")), to_body, lambda P: P[:, 0].max() >= X0)
    xs = np.arange(X0, X1, DX)
    lines += measure("P1A aft body", mesh, layers, xs, zoff=-float(off[2]))
    src = dict(gcode=os.environ.get("ENGR_GCODE", str(d/"aft.gcode.3mf")), stl=[str(d/("aft-body-%d.stl" % k)) for k in (1, 2, 3, 4)])
else:
    d = Path(os.environ.get("ENGR_DIR", AIR/"a2/b10/P2")); z = zipfile.ZipFile(d/"P2.3mf"); top = z.read("3D/3dmodel.model").decode(); om = z.read("3D/Objects/object_1.model").decode()
    names = [n for n in re.findall(r'key="name" value="([^"]*)"', z.read("Metadata/model_settings.config").decode()) if not n.startswith("P2-")]
    items = re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', top)
    objs = {}
    for (oid, tr), (mid, body), nm in zip(items, re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', om, re.S), names):
        V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float)+np.array(tr.split(), float)[9:]
        T = np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), int)
        objs[nm] = trimesh.Trimesh(V, T, process=False)
    for nm in os.environ.get("ENGR_OBJS", "Stabilizer-L,Stabilizer-R,Wing-L,Wing-R").split(","):
        m = objs[nm]; lo, hi = m.bounds
        others = [o.bounds for k, o in objs.items() if k != nm]
        def keep(P, lo=lo, hi=hi):
            c = P[:, :2].mean(0); return (lo[0]-0.6 <= c[0] <= hi[0]+0.6) and (lo[1]-0.6 <= c[1] <= hi[1]+0.6)
        layers = load_layers(Path(os.environ.get("ENGR_GCODE", d/"P2.gcode.3mf")), lambda P: P, keep)
        xs = np.arange(lo[0]-0.5, hi[0]+0.5, DX)
        lines += measure("P2 "+nm, m, layers, xs)
        print(nm, "done", len(lines), flush=True)
    src = dict(gcode=os.environ.get("ENGR_GCODE", str(d/"P2.gcode.3mf")), project=str(d/"P2.3mf"))
probes = [l for l in lines if l.get("axis") == "probe"]; lines = [l for l in lines if l.get("axis") != "probe"]
held = [l for l in lines if l["held"] >= 0.9]
summ = dict(plate=PLATE, control=CTL, n_lines=len(lines), n_held=len(held),
            dep_min_depth=min([l["dep_depth"]["min"] for l in held], default=None), dep_min_width=min([l["dep_width"]["min"] for l in held], default=None),
            dep_med_depth_min=min([l["dep_depth"]["med"] for l in held], default=None), dep_med_width_min=min([l["dep_width"]["med"] for l in held], default=None),
            lost=[l for l in lines if l["held"] < 0.5], params=dict(DX=DX, WIN=WIN, RMIN=RMIN, MINPIX=MINPIX), src=src)
json.dump(dict(summary=summ, lines=lines+probes), open(OUTJ, "w"), indent=1)
for p_ in probes: print("PROBE", p_)
print(json.dumps({k: v for k, v in summ.items() if k != "lost"}, indent=1)); print("lost lines:", len(summ["lost"]))
for l in sorted(lines, key=lambda l: (l["object"], l["x"][0])):
    print("%-18s %s %-5s x %7.2f-%7.2f z %6.2f-%6.2f L %6.2f ang %5.1f | CAD d %.3f w %.3f | DEP d %.3f/%.3f w %.3f/%.3f held %.2f" % (
        l["object"], l["side"], l["axis"], *l["x"], *l["z"], l["length"], l["angle_from_vertical_deg"], l["cad_depth"]["med"], l["cad_width"]["med"],
        l["dep_depth"]["med"], l["dep_depth"]["min"], l["dep_width"]["med"], l["dep_width"]["min"], l["held"]))
