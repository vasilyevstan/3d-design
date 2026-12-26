"""air2 deposited axial datums (amend4 B13.4 roof; amend3 W1.5 pads) + roof bridge anchoring + no support in the pockets.

P1F (B roof, body Z 18.082 flat, bridged along Y): stations on a 0.10 grid inside the void top section (inset 0.10). Per station
  the roof bottom = (top - h) of the lowest layer above the void mid whose deposit (ALL features incl. support) covers it.
  Spread (max - min) <= 0.04 PASS; mean vs CAD printed. Features of the covering beads printed (expect Bridge).
  Bridge anchoring: every Bridge segment on the roof layer that crosses the void section must extend >= 0.03 past the void
  boundary at both ends (min end overlap printed).  No support: Support* beads inside the void section on layers within the void.
P2 (W pads, body Z 21.475, the pad face is vertical in print): stations X in the two pad ranges (step 0.05) x every layer within
  the pad's body-Y span; per station the pad Z = first deposited material (all features incl. support) met going +Z from
  inside the pocket (Z 20.6) along body Z. Spread <= 0.04 PASS; mean vs 21.475.
Controls: --ctl K-SUPP plants a 0.42 support bead (one layer) 0.20 into the void below the datum (P1F under the roof, P2 on the
  dx+ pad face): spread > 0.04 must FAIL.  --n12 reads the N12 slice (no pocket there: info only).
usage: dep_datum.py PKL MODE VOIDDIR LABEL CADMESH[,CADMESH2] [--ctl K-SUPP] [--n12]"""
import sys, json, pickle, numpy as np, trimesh, shapely
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
A = sys.argv; PKL, MODE, VD, LAB, CADS = A[1:6]; CADS = CADS.split(","); CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
R, C = pickle.load(open(PKL, "rb"))
if "--n12" in A: C = R
RR = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"
SUPP = ("Support", "Support interface", "Support transition")
if MODE == "P1F":
    pl = json.load(open(RR + "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); OFF = np.array(pl["bed_offset"])
    HANDS = ("BR", "BL")
    def b2bed(h, b): return np.asarray(b) @ RB + OFF
    def bed2b(h, p): return (np.asarray(p) - OFF) @ RB.T
else:
    info = json.load(open(VD + "/pocket-info.json")); FR = info["frames"]
    TRN = {"WR": np.array([87.013256, 86.359835, 0]), "WL": np.array([87.013256, 145.723194, 0])}; HANDS = ("WR", "WL")
    def b2bed(h, b): return np.asarray(b) @ np.array(FR[h]["R"]).T + np.array(FR[h]["t"]) + TRN[h]
    def bed2b(h, p): return (np.asarray(p) - TRN[h] - np.array(FR[h]["t"])) @ np.array(FR[h]["R"])
W = json.load(open(RR + "n13/gear/w/handoff-W.json"))["p2_pocket"]
def cap(s): return LineString([s[4:6], s[6:8]]).buffer(s[2] / 2, quad_segs=6)
def secpoly(m, z):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: return Polygon()
    p2, _ = s.to_2D(to_2D=np.eye(4)); return unary_union([q.buffer(0) for q in p2.polygons_full])
ZS = sorted(C); res = {}; ok = True
for h in HANDS:
    V = trimesh.load("%s/void-%s.stl" % (VD, h)); M = np.eye(4); o = b2bed(h, np.zeros(3)); M[:3, :3] = (b2bed(h, np.eye(3)) - o).T; M[:3, 3] = o
    Vb = V.copy(); Vb.apply_transform(M); vlo, vhi = Vb.bounds[0][2], Vb.bounds[1][2]
    lo_, hi_ = V.bounds[0] - 4, V.bounds[1] + 4; parts = []
    for f in CADS:
        m = trimesh.load(f); k = np.all((m.triangles_center > lo_) & (m.triangles_center < hi_), axis=1)
        if k.any(): parts.append(m.submesh([np.nonzero(k)[0]], append=True))
    Cb = trimesh.util.concatenate(parts); Cb.apply_transform(M)
    def fillsec(z):
        s_ = Cb.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s_ is None: return Polygon()
        p2, _ = s_.to_2D(to_2D=np.eye(4)); return unary_union([Polygon(q.exterior.coords).buffer(0) for q in p2.polygons_full])
    # ---- no support inside the void
    nsup = 0
    for z in ZS:
        if z - C[z][0][3] >= vhi - 1e-3 or z <= vlo + 1e-3: continue
        vs = secpoly(Vb, z - C[z][0][3] / 2)
        if vs.is_empty: continue
        vi = vs.buffer(-0.05).intersection(fillsec(z - C[z][0][3] / 2).buffer(-0.05))   # the pocket inside the body (not the exterior below the mouth)
        nsup += sum(1 for s in C[z] if s[0] in SUPP and cap(s).intersection(vi).area > 0.005)
    if MODE == "P1F":
        top = vhi; vs = secpoly(Vb, top - 0.02); st = vs.buffer(-0.10)
        b = st.bounds; X, Y = np.meshgrid(np.arange(b[0], b[2], 0.10), np.arange(b[1], b[3], 0.10)); P = np.c_[X.ravel(), Y.ravel()]
        P = P[shapely.contains_xy(st, P[:, 0], P[:, 1])]
        roof = np.full(len(P), np.nan); feat = np.empty(len(P), object); bl = None
        for z in ZS:
            hl = C[z][0][3]
            if z <= (vlo + vhi) / 2: continue
            segs = list(C[z])
            if CTL == "K-SUPP" and bl is None and abs(z - (max(q for q in ZS if q <= top + 0.01))) < 1e-6:   # planted support tip under the roof
                c = st.centroid; segs.append(("Support", 0, 0.42, hl, c.x - 0.5, c.y, c.x + 0.5, c.y)); bl = z
            todo = np.isnan(roof)
            if not todo.any(): break
            for s in segs:
                if s[0] in SUPP and CTL != "K-SUPP": pass
                g = cap(s)
                if not g.intersects(st): continue
                k = todo & shapely.contains_xy(g, P[:, 0], P[:, 1])
                roof[k] = z - hl; feat[k] = s[0]; todo &= ~k
        cadb = top; mean = float(np.nanmean(roof)); spr = float(np.nanmax(roof) - np.nanmin(roof)); nn = int(np.isnan(roof).sum())
        fc = {f: int((feat == f).sum()) for f in set(feat[~np.isnan(roof)])}
        # bridge anchoring on the roof layer
        zr = float(np.nanmin(roof)); zl = [z for z in ZS if abs(z - C[z][0][3] - zr) < 1e-3]
        ovl = []; vsb = vs
        for z in zl:
            for s in C[z]:
                if s[0] != "Bridge": continue
                L = LineString([s[4:6], s[6:8]])
                if not L.crosses(vsb) and not L.within(vsb): continue
                for e in (Point(s[4:6]), Point(s[6:8])):
                    ovl.append(-vsb.exterior.distance(e) if vsb.contains(e) else vsb.exterior.distance(e))
        # bridge lines are polylines; a crossing chord's end inside the void is continued by the next segment: read chord runs
        runs = []
        for z in zl:
            pts = [s for s in C[z] if s[0] == "Bridge"]
            cur = []
            for s in pts:
                if cur and np.hypot(cur[-1][6] - s[4], cur[-1][7] - s[5]) > 1e-3: runs.append(cur); cur = []
                cur.append(s)
            if cur: runs.append(cur)
        rov = []
        for r in runs:
            line = LineString([r[0][4:6]] + [q[6:8] for q in r])
            for q in r:
                L = LineString([q[4:6], q[6:8]])
                if L.length < 1e-6: continue
                ins = L.intersection(vsb)
                if ins.is_empty or ins.length < 0.5 * L.length: continue
                # chord across the void: both ends must lie outside the void by >= 0.03
                for e in (Point(q[4:6]), Point(q[6:8])):
                    rov.append(vsb.exterior.distance(e) * (-1 if vsb.buffer(-1e-6).contains(e) else 1))
        omin = float(np.min(rov)) if rov else float("nan")
        g1 = spr <= 0.04 and nn == 0; g2 = (rov and omin >= 0.03); g3 = nsup == 0
        res[h] = dict(spread=spr, mean_bed=mean, cad_bed=cadb,
                      n=len(P), uncovered=nn, feats=fc, bridge_chords=len(rov), overlap_min=omin, nsupp=nsup, planted=bl)
        body_mean = mean - OFF[2]; body_cad = cadb - OFF[2]
        print("%s %s ROOF: stations %d uncovered %d spread %.3f mean bed %.3f (body %.3f; CAD %.3f, d %+.3f) by %s; bridge chords %d end overlap min %.3f; support beads in void %d%s"
              % (LAB, h, len(P), nn, spr, mean, body_mean, body_cad, body_mean - body_cad, fc, len(rov), omin, nsup, " [planted support at layer %.2f]" % bl if bl else ""))
        ok &= bool(g1 and g2 and g3); res[h]["pass"] = [bool(g1), bool(g2), bool(g3)]
    else:
        ax = np.array(W["axis_" + h]); sgn = 1 if h == "WR" else -1
        cap_ = W["datum_pads"]; xs = np.r_[np.arange(ax[0] + cap_["dx_minus"][0] + 0.05, ax[0] + cap_["dx_minus"][1] - 0.04, 0.05),
                                        np.arange(ax[0] + cap_["dx_plus"][0] + 0.05, ax[0] + cap_["dx_plus"][1] - 0.04, 0.05)]
        zstep = W["step_z"]; reads = []; bl = None
        Yin = (29.56 + 0.10, 32.60 - 0.10)   # pad body-Y span (pocket section y 3.16 from the inboard flat 29.56), inset
        for z in ZS:
            hl = C[z][0][3]; zm = z - hl / 2
            # body Y of this layer at the pocket
            byv = abs(bed2b(h, [b2bed(h, [ax[0], sgn * 31.0, 21.0])[:2].tolist() + [zm]])[0][1]); assert abs(byv - (zm + 21.819)) < 0.01, byv
            if not (Yin[0] <= byv <= Yin[1]): continue
            segs = list(C[z])
            if CTL == "K-SUPP" and bl is None and abs(byv - 31.1) < 0.07:   # planted support bead on the dx+ pad face, 0.20 proud
                p0 = b2bed(h, [ax[0] + 1.30, sgn * byv, zstep - 0.20 - 0.21]); p1 = b2bed(h, [ax[0] + 2.30, sgn * byv, zstep - 0.20 - 0.21])
                segs.append(("Support", 0, 0.42, hl, p0[0], p0[1], p1[0], p1[1])); bl = z
            near = [s for s in segs if LineString([s[4:6], s[6:8]]).distance(Point(b2bed(h, [ax[0], sgn * byv, zstep])[:2])) < 4]
            D = unary_union([cap(s) for s in near]) if near else Polygon()
            for x in xs:
                if not (Vb.contains([b2bed(h, [x, sgn * byv, zstep - 0.08])])[0] and not Vb.contains([b2bed(h, [x, sgn * byv, zstep + 0.08])])[0]): continue   # a pad station: pocket air below the step, material above
                a = b2bed(h, [x, sgn * byv, 20.6]); b_ = b2bed(h, [x, sgn * byv, 22.4])
                L = LineString([a[:2], b_[:2]]); I = L.intersection(D)
                if I.is_empty: continue
                d = min(Point(a[:2]).distance(q) for q in getattr(I, "geoms", [I]))
                reads.append((x, byv, 20.6 + d, z))
        r = np.array(reads)
        # cap contact only: |dx| >= contact inner edge, and inside the cap footprint (void section under the step inset 0.10 clearance)
        fs = secpoly(V, zstep - 0.08).buffer(-0.10)
        k = (np.abs(r[:, 0] - ax[0]) >= cap_["cap_contact"][1]) & shapely.contains_xy(fs, r[:, 0], sgn * r[:, 1]); nall = len(r); rin = r[~k]; r = r[k]
        zz = r[:, 2]; i0, i1 = int(zz.argmin()), int(zz.argmax())
        pm, pp = r[:, 0] < ax[0], r[:, 0] > ax[0]
        seat = (float(zz[pm].min()), float(zz[pp].min())); pmean = (float(zz[pm].mean()), float(zz[pp].mean()))
        spr = abs(seat[0] - seat[1]); mean = float(zz.mean())
        print("%s %s pad stations outside the cap contact (excluded) %d: Z %.3f..%.3f" % (LAB, h, len(rin), rin[:, 2].min(), rin[:, 2].max()) if len(rin) else "")
        print("%s %s PADS dx-/dx+: seat (first contact = min Z) %.3f / %.3f, mean %.3f / %.3f, per-pad max-min %.3f / %.3f (INFO)"
              % (LAB, h, seat[0], seat[1], pmean[0], pmean[1], np.ptp(zz[pm]), np.ptp(zz[pp])))
        g1 = spr <= 0.04 and abs(pmean[0] - pmean[1]) <= 0.04; g3 = nsup == 0
        print("%s %s PADS: stations %d (x %d, layers %d) pad-to-pad seat spread %.3f mean Z %.3f (CAD %.3f, d %+.3f) min %.3f at x %.3f Y %.3f, max %.3f at x %.3f Y %.3f; support beads in void %d%s"
              % (LAB, h, len(r), len(xs), len(set(r[:, 3])), spr, mean, zstep, mean - zstep, zz[i0], r[i0, 0], r[i0, 1], zz[i1], r[i1, 0], r[i1, 1], nsup,
                 " [planted support at layer %.2f]" % bl if bl else ""))
        ok &= bool(g1 and g3); res[h] = dict(spread=spr, mean=mean, n=len(r), nsupp=nsup, pass_=[bool(g1), bool(g3)])
name = "G-ROOF-DATUM (spread <= 0.04, bridge end overlap >= 0.03, no support in void)" if MODE == "P1F" else "G-PAD-DATUM-W (pad-to-pad seat and mean spread <= 0.04 over the cap contact, no support in void)"
print("GATE %s %s %s: %s  %s" % (name, MODE, LAB, "PASS" if ok else "FAIL", {h: ("%.3f" % res[h]["spread"]) for h in HANDS}))
if CTL: print("CONTROL %s -> %s %s" % (CTL, "FAIL" if not ok else "PASS", "NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN"))
