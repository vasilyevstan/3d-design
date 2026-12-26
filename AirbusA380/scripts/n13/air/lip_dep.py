"""air2 G-LIP on the deposit (amend4 B19.2/B19.5/B20.3): material wedge between the pocket's outboard wall and the outer skin >= 45 deg.
P1F, both hands. Stations along the straight outboard wall (body X 182.00..188.15 step 0.25, |Y| 14.63). Per layer near the mouth the
deposit (all extrusion beads except support, capsules of width w) is cut by the body line X = x0, |Y| 13.6..17.5: the material run whose
inboard edge is the pocket face gives y_p(z) (pocket face) and y_s(z) (its outboard end = the outer skin at that layer, staircase).
Lip layers = from the tip (first layer with the run) while the run width <= 2.0. Linear fits: lambda = atan(dy_p/dz) (outboard lean +),
beta = atan(dz/dy_s) (skin slope from horizontal); wedge = 90 - beta - lambda. Binding: min over stations >= 45 PASS.
Control --ctl K-LIP25: the deposited pocket face leaned 25 deg outboard (y_p += tan25 (z - z_tip)) must FAIL (CAD K-B19c analogue 38.9).
usage: lip_dep.py PKL LABEL [--ctl K-LIP25]"""
import sys, json, pickle, numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
A = sys.argv; PKL, LAB = A[1], A[2]; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
R, C = pickle.load(open(PKL, "rb"))
RR = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"
pl = json.load(open(RR + "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); OFF = np.array(pl["bed_offset"])
def b2bed(b): return np.asarray(b) @ RB + OFF
SUPP = ("Support", "Support interface", "Support transition"); YW = 14.63
XS = np.arange(182.00, 188.151, 0.25); out = {}; ok = True
BODY = trimesh.load(RR + "n13/air/p1f/run1/fore-body-1.stl")
pass   # full mesh: a cropped submesh is open and has no closed sections
def fillsec(zb):
    s_ = BODY.section(plane_origin=[0, 0, zb], plane_normal=[0, 0, 1])
    if s_ is None: return Polygon()
    p2, _ = s_.to_2D(to_2D=np.eye(4)); return unary_union([Polygon(q.exterior.coords).buffer(0) for q in p2.polygons_full])
for h, sg in (("BR", 1), ("BL", -1)):
    per = {x: [] for x in XS}
    for z in sorted(C):
        hl = C[z][0][3]; zb = z - OFF[2]   # body Z of the layer top
        if not (9.2 <= zb <= 13.5): continue
        L0 = LineString([b2bed([XS[0] - 1, sg * 13.0, 0])[:2], b2bed([XS[-1] + 1, sg * 18.0, 0])[:2]]).envelope.buffer(0.5)
        segs = [s for s in C[z] if s[0] not in SUPP and LineString([s[4:6], s[6:8]]).intersects(L0)]
        if not segs: continue
        D = unary_union([LineString([s[4:6], s[6:8]]).buffer(s[2] / 2, quad_segs=6) for s in segs]); F = fillsec(zb - hl / 2)
        for x in XS:
            a = b2bed([x, sg * 13.6, 0]); b = b2bed([x, sg * 17.5, 0]); Ln = LineString([a[:2], b[:2]]); I = Ln.intersection(D)
            runs = []
            for q in getattr(I, "geoms", [I]):
                if q.is_empty or q.length < 1e-4: continue
                c = np.array(q.coords); d = np.hypot(*(c[:, :2] - a[:2]).T) + 13.6
                runs.append((d.min(), d.max()))
            runs0 = list(runs); runs = [r_ for r_ in runs if abs(r_[0] - YW) < 0.35]
            if not runs: continue
            r_ = min(runs, key=lambda r: abs(r[0] - YW))
            # CAD outer skin crossing on this line (first exit from the CAD body section outboard of the pocket face)
            Lc = LineString([[x, sg * (r_[0] + 0.01)], [x, sg * 17.5]]).intersection(F)
            if Lc.is_empty: continue
            g0 = min(getattr(Lc, "geoms", [Lc]), key=lambda q: Point(x, sg * (r_[0] + 0.01)).distance(q))
            ycad = max(abs(np.array(g0.coords)[:, 1]))
            ends = [r2[1] for r2 in runs_all if abs(r2[1] - ycad) < 0.15] if (runs_all := [rr for rr in runs0]) else []
            if not ends: continue
            per[x].append((zb - hl / 2, r_[0], min(ends, key=lambda e: abs(e - ycad)), zb, ycad))
    W = []
    for x in XS:
        P = np.array(sorted(per[x]))[:, :5] if per[x] else np.zeros((0, 5))
        if len(P) < 3: W.append((x, np.nan, np.nan, np.nan, len(P))); continue
        z0 = P[0, 0]; wid = P[:, 2] - P[:, 1]
        k = np.ones(len(P), bool)
        if (wid > 2.0).any(): k[int(np.argmax(wid > 2.0)):] = False
        Q = P[k]
        if len(Q) < 3: Q = P[:3]
        yp = Q[:, 1] + (np.tan(np.radians(25)) * (Q[:, 0] - z0) if CTL == "K-LIP25" else 0)
        lam = np.degrees(np.arctan(np.polyfit(Q[:, 0], yp, 1)[0]))
        dys = np.polyfit(Q[:, 0], Q[:, 2], 1)[0]; beta = np.degrees(np.arctan2(1.0, dys))
        W.append((x, 90 - beta - lam, beta, lam, len(Q)))
    W = np.array(W); i = int(np.nanargmin(W[:, 1]))
    out[h] = W[i]
    for xx in (XS[0], XS[len(XS) // 2], XS[-1]):
        for q in sorted(per[xx])[:12]: print("   %s X %.2f z %.3f y_p %.3f y_s %.3f (CAD skin %.3f)" % (h, xx, q[0], q[1], q[2], q[4]))
    print("%s %s G-LIP deposit: stations %d; min wedge %.2f deg at X %.2f (skin slope %.2f, wall lean %+.2f, %d lip layers); median %.2f; lean range %+.2f..%+.2f"
          % (LAB, h, int(np.isfinite(W[:, 1]).sum()), W[i, 1], W[i, 0], W[i, 2], W[i, 3], W[i, 4], np.nanmedian(W[:, 1]), np.nanmin(W[:, 3]), np.nanmax(W[:, 3])))
    ok &= bool(W[i, 1] >= 45)
print("GATE G-LIP-DEP P1F %s: %s (>= 45 deg; CAD 63.92): BR %.2f, BL %.2f" % (LAB, "PASS" if ok else "FAIL", out["BR"][1], out["BL"][1]))
if CTL: print("CONTROL %s -> %s %s" % (CTL, "FAIL" if not ok else "PASS", "NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN"))
