"""N13 A2/amend2 deposited P1F gates: G-REROUTE-P1F (locality) and G-WALL-DEP (walls >= 0.45 deposited), N12 as reference.

Reads Metadata/plate_1.gcode of the candidate and of N12 (kit-b18 P1F = n10/air/a2/b15/f139c/fore.gcode.3mf).
Extrusion segments per layer (feature, tool, width); identical segments in both cancel; residual segments are sampled at 0.05.
Frames: bed XY + Z_HEIGHT -> body via a0-spec place.fore (body = (bed - off) @ RB^T).

G-REROUTE-P1F (amend2 B2.5/B2.6; interior mask = the swept void per layer, not the box):
  masked = within MASK (1.30 = 3 walls x 0.42 + 0.04) in-plane of the void section at that layer (body Z of the layer mid-height).
  O1 outer wall, outside the mask: every cand outer-wall sample within 0.05 of a N12 outer-wall sample of the layer and vice versa.
  O2 any class, outside both boxes: every cand sample within 0.21 of N12 (any class) and no N12 run > 0.30 without a cand sample
     within 0.21 (and vice versa).
  O3 any class, inside a box but outside the mask: same as O2 (the box is not an exemption; only the void mask is).
G-WALL-DEP: per layer inside each box: deposited material D = union of segment capsules (width w); gaps = crop - D;
  P = gap component(s) overlapping the void section; N = gap components overlapping CAD air other than the pocket (outside skin,
  other sockets, bays). wall = min distance P..N >= 0.45 on every layer where P exists and is enclosed.
Controls (planted in the deposit, must FAIL): K-BUMP2 (+0.20 outward, r 1.2, cap profile, on the outer wall outside both boxes),
  K-HOLE (0.50 x 0.50 through-hole in the skin inside the box, outside the mask: outer-wall samples deleted on every layer there),
  K-WALL (the deposited pocket boundary paths moved 0.10 toward the nearest neighbour).
usage: n13_p1f_dep_gates.py CAND.gcode.3mf VOID_DIR LABEL [--n12-as-cand] [--ctl K-BUMP2|K-HOLE|K-WALL] [--at x,y,z] [--wall]
  --wall: also run G-WALL-DEP (needs VOID_DIR/fore-body-1.stl = the candidate CAD white body, body frame)
  K-WALL (deposit): the pocket gap grown 0.10 (deposited pocket wall moved 0.10 toward every neighbour) -> must FAIL"""
import sys, re, json, math, zipfile, collections, numpy as np, shapely, trimesh
from shapely.geometry import Polygon, Point, LineString, MultiLineString, box as sbox
from shapely.ops import unary_union
from scipy.spatial import cKDTree
from pathlib import Path

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC = RR / "n10/air/a2/b15/f139c"
A = sys.argv; CAND, VD, LAB = A[1], Path(A[2]), A[3]
CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
AT = np.array([float(v) for v in A[A.index("--at") + 1].split(",")]) if "--at" in A else None
pl = json.load(open(SRC / "a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); OFF = np.array(pl["bed_offset"])
def to_body(xy, zbody): return (np.c_[xy, np.full(len(xy), zbody + OFF[2])] - OFF) @ RB.T   # bed XY + body Z -> body
def to_bed(b): return np.asarray(b) @ RB + OFF
RULED_BOX = {"BR": ([184.875, 13.160], 4.5, 2.5, (7.0, 20.5)), "BL": ([184.875, -13.160], 4.5, 2.5, (7.0, 20.5))}
MASK = 1.30; TOL_O = 0.05; TOL_P = 0.21; RUN = 0.30; STEP = 0.05
NUM = re.compile(r"([XYZEIJ])(-?\d*\.?\d+)")


def read(p3):
    g = zipfile.ZipFile(p3).read("Metadata/plate_1.gcode").decode(errors="ignore")
    L = collections.defaultdict(list); z = 0.0; h = 0.2; w = 0.42; feat = ""; tool = 0; x = y = 0.0
    for l in g.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); continue
        if l.startswith("; LAYER_HEIGHT:"): h = float(l.split(":")[1]); continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): feat = l.split(":", 1)[1].strip(); continue
        if l[:1] == "T" and l[1:].strip().isdigit(): tool = int(l[1:]); continue
        if not (l.startswith("G1 ") or l.startswith("G0 ") or l.startswith("G2 ") or l.startswith("G3 ")): continue
        c = l.split(";")[0]; v = dict((k, float(q)) for k, q in NUM.findall(c))
        nx, ny = v.get("X", x), v.get("Y", y)
        if v.get("E", 0) > 0 and (nx != x or ny != y):
            if c[:2] in ("G2", "G3"):
                cx, cy = x + v.get("I", 0), y + v.get("J", 0); r = math.hypot(x - cx, y - cy)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx); sg = -1 if c[:2] == "G2" else 1
                sw = ((a1 - a0) * sg) % (2 * math.pi) or 2 * math.pi; n = max(2, int(math.ceil(sw * r / 0.05)) + 1)
                th = a0 + sg * np.linspace(0, sw, n); pts = np.c_[cx + r * np.cos(th), cy + r * np.sin(th)]
                for i in range(n - 1): L[z].append((feat, tool, w, h, *pts[i], *pts[i + 1]))
            else:
                L[z].append((feat, tool, w, h, x, y, nx, ny))
        x, y = nx, ny
    return L


def key(s): return (s[0], s[1], round(s[4], 3), round(s[5], 3), round(s[6], 3), round(s[7], 3))


def sample(segs):
    out = []
    for s in segs:
        p, q = np.array(s[4:6]), np.array(s[6:8]); n = max(1, int(math.ceil(np.linalg.norm(q - p) / STEP)))
        t = np.linspace(0, 1, n + 1)[:, None]; P = p + t * (q - p)
        out.append(np.c_[P, np.full(len(P), 1.0 if "Outer wall" in s[0] else 0.0)])
    return np.vstack(out) if out else np.zeros((0, 3))


# voids (body frame) -> per-layer bed-XY sections
VOIDS = {h: trimesh.load(VD / ("void-%s.stl" % h)) for h in ("BR", "BL")}
def void_sec(h, zb):
    s = VOIDS[h].section(plane_origin=[0, 0, zb], plane_normal=[0, 0, 1])
    if s is None: return Polygon()
    pl2, _ = s.to_2D(to_2D=np.eye(4)); polys = [Polygon(to_bed(np.c_[np.asarray(pp.exterior.coords), np.full(len(pp.exterior.coords), zb)])[:, :2]) for pp in pl2.polygons_full]
    return unary_union(polys)
def box_bed(h):
    c, hu, hv, zr = RULED_BOX[h]; P = np.array([[c[0] - hu, c[1] - hv, 0], [c[0] + hu, c[1] - hv, 0], [c[0] + hu, c[1] + hv, 0], [c[0] - hu, c[1] + hv, 0]])
    return Polygon(to_bed(P)[:, :2]), zr


REF = read(SRC / "fore.gcode.3mf")
CAN = REF if "--n12-as-cand" in A else read(CAND)
zs = sorted(set(REF) | set(CAN))
print("layers N12 %d cand %d" % (len(REF), len(CAN)))
fails = collections.Counter(); worst = collections.defaultdict(float); ex = {}
BOXB = {h: box_bed(h) for h in ("BR", "BL")}
planted = False
for z in zs:
    r, c = REF.get(z, []), CAN.get(z, [])
    h_ = (r or c)[0][3]; zb = z - h_ / 2 - OFF[2]   # body Z of the layer mid-height
    if CTL == "K-BUMP2" and AT is not None and abs(zb - AT[2]) <= 1.2:   # +0.20 cap profile on the outer wall, r 1.2 about AT
        c2 = []; ab = to_bed(AT)[:2]; nrm_xy = None
        for s in c:
            if "Outer wall" in s[0]:
                pts = np.array([s[4:6], s[6:8]]); d = np.linalg.norm(pts - ab, axis=1); rr = np.sqrt(np.maximum(0, d ** 2 + (zb - AT[2]) ** 2))
                if (rr < 1.2).any():
                    dirv = pts - np.array([128.0, 128.0]); dirv /= np.linalg.norm(dirv, axis=1)[:, None]   # outward ~ away from plate centre
                    bump = 0.20 * np.maximum(0, 1 - (rr / 1.2) ** 2); pts = pts + dirv * bump[:, None]; planted = True
                    s = (s[0], s[1], s[2], s[3], *pts[0], *pts[1])
            c2.append(s)
        c = c2
    if CTL == "K-HOLE" and AT is not None and RULED_BOX["BR"][3][0] <= zb <= RULED_BOX["BR"][3][1]:   # 0.50 x 0.50 site, box Z only
        ab = to_bed(AT)[:2]; hb = sbox(ab[0] - 0.25, ab[1] - 0.25, ab[0] + 0.25, ab[1] + 0.25); c2 = []
        for s in c:
            if "Outer wall" in s[0]:
                ls = LineString([s[4:6], s[6:8]])
                if ls.intersects(hb):
                    planted = True; rest = ls.difference(hb)
                    for g in getattr(rest, "geoms", [rest]):
                        if not g.is_empty and g.length > 1e-6: q = np.array(g.coords); c2.append((s[0], s[1], s[2], s[3], *q[0], *q[-1]))
                    continue
            c2.append(s)
        c = c2
    kr = collections.Counter(map(key, r)); kc = collections.Counter(map(key, c))
    dr = kr - kc; dc = kc - kr
    if not dr and not dc: continue
    rr_ = [s for s in r if dr.get(key(s), 0) > 0]; cc_ = [s for s in c if dc.get(key(s), 0) > 0]
    SR, SC = sample(rr_), sample(cc_)
    # context: all samples of the layer near the residual (for distance queries)
    AR, AC = sample(r), sample(c)
    masks = [void_sec(h, zb).buffer(MASK) for h in ("BR", "BL")]; mk = unary_union(masks)
    def inmask(P): return shapely.contains_xy(mk, P[:, 0], P[:, 1]) if not mk.is_empty else np.zeros(len(P), bool)
    def inbox(P):
        o = np.zeros(len(P), bool)
        for hh in ("BR", "BL"):
            poly, zr = BOXB[hh]
            if zr[0] <= zb <= zr[1]: o |= shapely.contains_xy(poly, P[:, 0], P[:, 1])
        return o
    tR, tC = cKDTree(AR[:, :2]), cKDTree(AC[:, :2]) if len(AC) else None
    tRo = cKDTree(AR[AR[:, 2] > 0, :2]) if (AR[:, 2] > 0).any() else None; tCo = cKDTree(AC[AC[:, 2] > 0, :2]) if len(AC) and (AC[:, 2] > 0).any() else None
    for nm, S_, tOther, tOtherO in (("cand", SC, tR, tRo), ("N12", SR, tC, tCo)):
        if not len(S_): continue
        m = inmask(S_); b = inbox(S_); keep = ~m
        if not keep.any(): continue
        P = S_[keep]; bb = b[keep]
        d = tOther.query(P[:, :2])[0] if tOther is not None else np.full(len(P), np.inf)
        o = P[:, 2] > 0
        if o.any():
            do = tOtherO.query(P[o, :2])[0] if tOtherO is not None else np.full(o.sum(), np.inf)
            bad = do > TOL_O
            if bad.any():
                fails["O1 outer wall %s" % nm] += int(bad.sum()); worst["O1"] = max(worst["O1"], float(do.max()))
                ex.setdefault("O1", (z, to_body(P[o][bad][:1, :2], zb)[0].round(3).tolist(), float(do.max())))
        bad = d > TOL_P
        for lab_, sel in (("O2 outside boxes", ~bb), ("O3 in box outside the void mask", bb)):
            k = bad & sel
            if k.any():
                fails["%s %s" % (lab_, nm)] += int(k.sum()); worst[lab_[:2]] = max(worst[lab_[:2]], float(d[k].max()))
                ex.setdefault(lab_[:2], (z, to_body(P[k][:1, :2], zb)[0].round(3).tolist(), float(d[k].max())))
        # run rule: contiguous (<= 0.15 steps) samples > 0.30 long without a counterpart within 0.21
        if bad.any():
            Q = P[bad][:, :2]; tq = cKDTree(Q); pairs = tq.query_pairs(0.15)
            par = list(range(len(Q)))
            def f(i):
                while par[i] != i: par[i] = par[par[i]]; i = par[i]
                return i
            for i, j in pairs: par[f(i)] = f(j)
            grp = collections.defaultdict(list)
            for i in range(len(Q)): grp[f(i)].append(i)
            for g_ in grp.values():
                ext = np.ptp(Q[g_], axis=0).max() if len(g_) > 1 else 0
                if ext > RUN: fails["RUN > 0.30 %s" % nm] += 1; worst["RUN"] = max(worst["RUN"], float(ext))
ok = sum(fails.values()) == 0
print("GATE G-REROUTE-P1F %s%s: %s" % (LAB, " (N12 as candidate)" if "--n12-as-cand" in A else "", "PASS" if ok else "FAIL"))
for k_, v_ in sorted(fails.items()): print("  %s: %d" % (k_, v_))
for k_, v_ in sorted(worst.items()): print("  worst %s %.3f" % (k_, v_))
for k_, v_ in sorted(ex.items()): print("  first %s at layer Z %.3f body %s d %.3f" % (k_, *v_))
if CTL:
    print("CONTROL %s planted=%s at %s -> %s" % (CTL, planted, AT, ("FAIL (as required) NEGATIVE CONTROL OK" if (not ok and planted) else "PASS (control BROKEN)")))


# ---------- G-WALL-DEP ----------
if "--wall" in A:
    from shapely.geometry import MultiPolygon
    BODY = trimesh.load(VD / "fore-body-1.stl")
    lo_ = np.array([180.0 - 5, -20, 0]); hi_ = np.array([190.0 + 5, 20, 25])
    sel = np.all((BODY.triangles_center > lo_) & (BODY.triangles_center < hi_), axis=1); BODY = BODY.submesh([np.nonzero(sel)[0]], append=True)
    def body_sec(zb, crop_bed):
        sct = BODY.section(plane_origin=[0, 0, zb], plane_normal=[0, 0, 1])
        if sct is None: return Polygon()
        p2, _ = sct.to_2D(to_2D=np.eye(4))
        polys = [Polygon(to_bed(np.c_[np.asarray(q.exterior.coords), np.full(len(q.exterior.coords), zb)])[:, :2],
                         [to_bed(np.c_[np.asarray(r.coords), np.full(len(r.coords), zb)])[:, :2] for r in q.interiors]) for q in p2.polygons_full]
        return unary_union([q.buffer(0) for q in polys]).intersection(crop_bed)
    wmin = {}; wfail = 0; layers = 0
    ZE = json.load(open(VD / "pocket-info.json")).get("z_enclosed", 10.92) if (VD / "pocket-info.json").exists() else 10.92
    for z in sorted(CAN):
        c = CAN[z]; h_ = c[0][3]; zb = z - h_ / 2 - OFF[2]
        for hh in ("BR", "BL"):
            poly, zr = BOXB[hh]
            if not (zr[0] <= zb <= zr[1]) or zb < ZE: continue
            vs = void_sec(hh, zb)
            if vs.is_empty: continue
            crop = poly
            segs = [s_ for s_ in c if LineString([s_[4:6], s_[6:8]]).intersects(crop)]
            D = unary_union([LineString([s_[4:6], s_[6:8]]).buffer(s_[2] / 2, cap_style=1) for s_ in segs]) if segs else Polygon()
            gaps = crop.difference(D)
            G = list(getattr(gaps, "geoms", [gaps]))
            rp = vs.representative_point()
            Pk = [g for g in G if g.buffer(1e-6).contains(rp) or g.intersection(vs).area > 0.5 * vs.area]
            if not Pk: continue
            Pg = unary_union(Pk)
            air = crop.difference(body_sec(zb, crop.buffer(1.0)))
            Ng = [g for g in G if g.intersection(air).area > 0.01 and not g.intersects(Pg)]
            if any(g.intersection(air).area > 0.01 for g in Pk): continue   # pocket open to outside air on this layer (mouth)
            if CTL == "K-WALL": Pg = Pg.buffer(0.10); planted = True
            if not Ng: continue
            d = min(Pg.distance(g) for g in Ng); layers += 1
            if d < wmin.get(hh, (9, 0))[0]: wmin[hh] = (d, zb)
            if d < 0.45: wfail += 1
    okw = wfail == 0 and layers > 0
    print("GATE G-WALL-DEP %s: %s; enclosed layers %d, failing layers %d; min wall %s" % (LAB, "PASS" if okw else "FAIL", layers, wfail,
          {k: "%.3f at body Z %.2f" % v for k, v in wmin.items()}))
    if CTL == "K-WALL":
        print("CONTROL K-WALL -> %s" % ("FAIL (as required) NEGATIVE CONTROL OK" if not okw else "PASS (control BROKEN)"))
