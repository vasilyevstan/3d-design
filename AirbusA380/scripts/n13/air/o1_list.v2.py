"""air2: list outer-wall (visible skin) deposit differences candidate vs N12 per layer, outside the void masks (MASK 1.30), 0.05 tol."""
import sys, json, pickle, collections, numpy as np, trimesh, shapely
from shapely.ops import unary_union
from shapely.geometry import Polygon
from scipy.spatial import cKDTree
sys.path.insert(0, "scripts"); from gread import key
R, C = pickle.load(open(sys.argv[1], "rb")); MODE = sys.argv[2]; VD = sys.argv[3]
RR = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"
if MODE == "P1F":
    pl = json.load(open(RR + "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); OFF = np.array(pl["bed_offset"])
    def to_body(xy, zbed): return (np.c_[xy, np.full(len(xy), zbed)] - OFF) @ RB.T
    def to_bed(b): return np.asarray(b) @ RB + OFF
    VO = {h: trimesh.load("%s/void-%s.stl" % (VD, h)) for h in ("BR", "BL")}
    def masks(zbed):
        out = []
        for h, m in VO.items():
            s = m.section(plane_origin=[0, 0, zbed - OFF[2]], plane_normal=[0, 0, 1])
            if s is None: continue
            p2, _ = s.to_2D(to_2D=np.eye(4))
            for q in p2.polygons_full: out.append(Polygon(to_bed(np.c_[np.asarray(q.exterior.coords), np.zeros(len(q.exterior.coords))])[:, :2]))
        return unary_union(out).buffer(1.30) if out else Polygon()
else:
    info = json.load(open(VD + "/pocket-info.json")); FR = info["frames"]; TRN = {"WR": np.array([87.013256, 86.359835, 0]), "WL": np.array([87.013256, 145.723194, 0])}
    def hand(xy): return np.where(xy[:, 1] < 116, "WR", "WL")
    def to_body(xy, zbed):
        out = np.zeros((len(xy), 3)); hh = hand(xy)
        for h in ("WR", "WL"):
            k = hh == h; q = np.c_[xy[k], np.full(k.sum(), zbed)] - TRN[h]; out[k] = (q - FR[h]["t"]) @ np.array(FR[h]["R"])
        return out
    def to_bed(b):
        b = np.atleast_2d(b); h = "WR" if b[0, 1] > 0 else "WL"; return b @ np.array(FR[h]["R"]).T + FR[h]["t"] + TRN[h]
    VO = {h: trimesh.load("%s/void-%s.stl" % (VD, h)) for h in ("WR", "WL")}
    def masks(zbed):
        out = []
        for h, m in VO.items():
            Rm = np.array(FR[h]["R"]); t = np.array(FR[h]["t"]) + TRN[h]
            mb = m.copy(); mb.apply_transform(np.r_[np.c_[Rm, t], [[0, 0, 0, 1]]])
            s = mb.section(plane_origin=[0, 0, zbed], plane_normal=[0, 0, 1])
            if s is None: continue
            p2, _ = s.to_2D(to_2D=np.eye(4)); out += list(p2.polygons_full)
        return unary_union(out).buffer(1.30) if out else Polygon()
def samp(segs):
    o = []
    for s in segs:
        p, q = np.array(s[4:6]), np.array(s[6:8]); n = max(1, int(np.ceil(np.linalg.norm(q - p) / 0.05))); t = np.linspace(0, 1, n + 1)[:, None]; o.append(p + t * (q - p))
    return np.vstack(o) if o else np.zeros((0, 2))
A_ = sys.argv; CTL = A_[A_.index("--ctl") + 1] if "--ctl" in A_ else None
AT = np.array([float(v) for v in A_[A_.index("--at") + 1].split(",")]) if "--at" in A_ else None
if "--n12-as-cand" in A_: C = R
planted = 0
if CTL:
    import copy; C = {z: list(v) for z, v in C.items()}
    ab = np.atleast_2d(to_bed(AT))[0]
    for z in C:
        if abs(z - ab[2]) > 1.3: continue
        out = []
        for s_ in C[z]:
            if s_[0] in ("Outer wall", "Overhang wall"):
                P_ = np.array([s_[4:6], s_[6:8]]); dz = z - 0.06 - ab[2]
                if CTL == "K-BUMP2":
                    rr = np.sqrt(np.sum((P_ - ab[:2]) ** 2, 1) + dz ** 2)
                    if (rr < 1.2).any():   # +0.20 cap, pushed away from the local part (perpendicular to the segment, outward = away from the box centroid side)
                        t = P_[1] - P_[0]; n = np.array([-t[1], t[0]]) / (np.linalg.norm(t) + 1e-12)
                        n = n if np.dot(n, ab[:2] - P_.mean(0)) < 0 else -n
                        # resample so the cap profile is real
                        k = max(2, int(np.ceil(np.linalg.norm(t) / 0.05)) + 1); Q = P_[0] + np.linspace(0, 1, k)[:, None] * t
                        rq = np.sqrt(np.sum((Q - ab[:2]) ** 2, 1) + dz ** 2); Q = Q + n * (0.20 * np.maximum(0, 1 - (rq / 1.2) ** 2))[:, None]
                        if (rq < 1.2).any(): planted += 1
                        for i in range(k - 1): out.append((s_[0], s_[1], s_[2], s_[3], *Q[i], *Q[i + 1]))
                        continue
                if CTL == "K-HOLE" and abs(dz) <= 0.25:
                    from shapely.geometry import LineString, box as sbox
                    hb = sbox(ab[0] - 0.25, ab[1] - 0.25, ab[0] + 0.25, ab[1] + 0.25); ls = LineString(P_)
                    if ls.intersects(hb):
                        planted += 1; rest = ls.difference(hb)
                        for g in getattr(rest, "geoms", [rest]):
                            if not g.is_empty and g.length > 1e-6: q = np.array(g.coords); out.append((s_[0], s_[1], s_[2], s_[3], *q[0], *q[-1]))
                        continue
            out.append(s_)
        C[z] = out
rows = []; SEAM = []; ENDS = []
SKINF = ("Outer wall",) if "--outer-only" in sys.argv else ("Outer wall", "Overhang wall")
for z in sorted(set(R) | set(C)):
    r = [s for s in R.get(z, []) if s[0] in SKINF]; c = [s for s in C.get(z, []) if s[0] in SKINF]
    kr, kc = collections.Counter(map(key, r)), collections.Counter(map(key, c))
    if kr == kc: continue
    mk = masks(z - (r or c)[0][3] / 2)
    for nm, A_, B_ in (("cand", c, r), ("N12", r, c)):
        kb = collections.Counter(map(key, B_)); res = [s for s in A_ if kb.get(key(s), 0) == 0]
        if not res: continue
        S = samp(res); S = S[~shapely.contains_xy(mk, S[:, 0], S[:, 1])] if not mk.is_empty else S
        if not len(S): continue
        # air2 v2: exact in-plane distance to the other slice's outer-wall polylines (no resampling error)
        from shapely.geometry import MultiLineString
        ML = MultiLineString([[s[4:6], s[6:8]] for s in B_]) if B_ else None
        d = shapely.distance(ML, shapely.points(S)) if ML is not None else np.full(len(S), np.inf)
        # seam/end gap: endpoints of continuous runs (a segment start not equal to the previous segment end) in either slice
        def ends(L):
            e = []; prev = None
            for s in L:
                if prev is None or abs(prev[0] - s[4]) > 1e-6 or abs(prev[1] - s[5]) > 1e-6: e.append(s[4:6]);
                if prev is not None and (abs(prev[0] - s[4]) > 1e-6 or abs(prev[1] - s[5]) > 1e-6): e.append(prev)
                prev = s[6:8]
            if prev is not None: e.append(prev)
            return np.array(e, float).reshape(-1, 2)
        E_ = np.vstack([ends(A_), ends(B_)]); de = cKDTree(E_).query(S)[0] if len(E_) else np.full(len(S), np.inf)
        bad = d > 0.05
        if nm == "cand":
            def _out(P): return int((~shapely.contains_xy(mk, P[:, 0], P[:, 1])).sum()) if (len(P) and not mk.is_empty) else len(P)
            nc_, nr_ = _out(ends(A_)), _out(ends(B_))   # skin run ends outside the void masks: a relocated seam keeps the count, a new gap adds 2
            if nc_ > nr_: ENDS.append((z, nc_, nr_))
        SEAM.append((z, nm, int((bad & (de <= 1.0)).sum()), float(d[bad & (de <= 1.0)].max()) if (bad & (de <= 1.0)).any() else 0.0))
        bad &= de > 1.0
        if bad.any():
            b = to_body(S[bad], z); rows.append((z, nm, int(bad.sum()), float(d.max()), b.min(0).round(2).tolist(), b.max(0).round(2).tolist()))
print("%s outer-wall residual outside masks (> 0.05): %d layer-entries, %d samples" % (MODE, len(rows), sum(r[2] for r in rows)))
for r in rows: print("  z %.3f %s n %d dmax %.3f body %s..%s" % r)
sm = [q for q in SEAM if q[2]]
print("seam/loop-end relocations (residual within 1.0 of a run end, INFO): %d layer-entries, %d samples, max %.3f" % (len(sm), sum(q[2] for q in sm), max([q[3] for q in sm] or [0])))
for q in sm: print("  seam z %.3f %s n %d dmax %.3f" % q)
smx = max([q[3] for q in sm] or [0]); ok = len(rows) == 0 and smx <= 0.21 and not ENDS
print("extra run ends (new gaps) in the candidate: %s" % ENDS[:10])
lab = sys.argv[4] if len(sys.argv) > 4 and not sys.argv[4].startswith("--") else ""
print("GATE G-REROUTE-SKIN %s %s%s: %s (skin = outer + overhang wall, outside the void masks 1.30, box no exemption; exact in-plane <= 0.05; run-end relocation <= 0.21 with no extra run ends)" % (MODE, lab, " (N12 as candidate)" if "--n12-as-cand" in sys.argv else "", "PASS" if ok else "FAIL"))
if CTL: print("CONTROL %s planted %d segments at body %s -> %s" % (CTL, planted, AT.tolist(), "FAIL (as required) NEGATIVE CONTROL OK" if (not ok and planted) else "CONTROL BROKEN"))
