"""air2 S-STAND (P1F): the stand-socket region of the P1F deposit must be path-identical (gread.key: feature, tool, endpoints at
0.001) between the N12 P1F slice (on which the s4a stand gates were read) and the candidate. Region: body X 165.0..182.0, Y -5..5,
Z 7.5..25.0 (socket mouth body (173.615, 0, 8.3), socket polygon 11.3 x 5.7 world, peg 14.0 long) - disjoint from the B boxes
(|Y| >= 10.66). Control --ctl K-SOCK: one candidate bead inside the region moved 0.05 must FAIL.
usage: sstand_dep.py PKL LABEL [--ctl K-SOCK]"""
import sys, json, pickle, collections, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0]); from gread import key
A = sys.argv; R, C = pickle.load(open(A[1], "rb")); LAB = A[2]; CTL = A[A.index("--ctl") + 1] if "--ctl" in A else None
RR = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"
pl = json.load(open(RR + "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); OFF = np.array(pl["bed_offset"])
def inreg(s, z):
    b = (np.array([[s[4], s[5], z], [s[6], s[7], z]]) - OFF) @ RB.T
    return bool(np.any((b[:, 0] >= 165) & (b[:, 0] <= 182) & (np.abs(b[:, 1]) <= 5) & (b[:, 2] >= 7.5) & (b[:, 2] <= 25)))
nr = nc = 0; diff = 0; layers = 0; dl = []; planted = False
for z in sorted(set(R) | set(C)):
    a = collections.Counter(key(s) for s in R.get(z, []) if inreg(s, z))
    cl = [s for s in C.get(z, []) if inreg(s, z)]
    if CTL == "K-SOCK" and not planted and cl and z > 12:
        s = cl[0]; cl[0] = (s[0], s[1], s[2], s[3], s[4] + 0.05, s[5], s[6] + 0.05, s[7]); planted = True
    b = collections.Counter(key(s) for s in cl)
    if a or b: layers += 1
    nr += sum(a.values()); nc += sum(b.values()); d = sum(((a - b) + (b - a)).values()); diff += d
    if d: dl.append(z)
ok = diff == 0 and nr > 0
print("S-STAND %s: region layers %d, N12 beads %d, candidate beads %d, differing %d%s" % (LAB, layers, nr, nc, diff, (" at layers %s" % dl[:8]) if dl else ""))
print("GATE S-STAND-DEP P1F %s: %s (stand-socket region path-identical to the N12 P1F slice)" % (LAB, "PASS" if ok else "FAIL"))
if CTL: print("CONTROL %s -> %s %s" % (CTL, "FAIL" if not ok else "PASS", "NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN"))
# ---- functional read (INFO unless the conductor rules it binding): the deposited socket-cavity air per layer, N12 vs candidate
if "--surface" in A:
    import trimesh, shapely
    from shapely.geometry import LineString, Polygon
    from shapely.ops import unary_union
    B = trimesh.load(RR + "n13/air/p1f/run1/fore-body-1.stl"); M = np.eye(4); M[:3, :3] = RB.T; M[:3, 3] = OFF; B.apply_transform(M)
    cs = np.array([[165, -5, 0], [182, -5, 0], [182, 5, 0], [165, 5, 0]]) @ RB + OFF; REG = Polygon(cs[:, :2])
    SUPP = ("Support", "Support interface", "Support transition"); hmax = 0; amax = 0; n = 0; where = None
    for z in sorted(C):
        if not (7.5 <= z - OFF[2] <= 25): continue
        hl = C[z][0][3]; s_ = B.section(plane_origin=[0, 0, z - hl / 2], plane_normal=[0, 0, 1])
        p2, _ = s_.to_2D(to_2D=np.eye(4)); holes = unary_union([Polygon(i.coords) for q in p2.polygons_full for i in q.interiors]).intersection(REG)
        if holes.is_empty: continue
        ZZ = []
        for D in (R, C):
            segs = [q for q in D.get(z, []) if q[0] not in SUPP and LineString([q[4:6], q[6:8]]).distance(holes) < 1.0]
            if CTL == "K-SOCK" and D is C and z - OFF[2] > 12 and segs and where is None:
                q = min(segs, key=lambda q: LineString([q[4:6], q[6:8]]).distance(holes)); segs.remove(q); segs.append((q[0], q[1], q[2], q[3], q[4] + 0.05, q[5] + 0.05, q[6] + 0.05, q[7] + 0.05)); where = z
            Dp = unary_union([LineString([q[4:6], q[6:8]]).buffer(q[2] / 2, quad_segs=6) for q in segs])
            ZZ.append(holes.buffer(0.5).difference(Dp))
        d = ZZ[0].symmetric_difference(ZZ[1]); n += 1
        hd = ZZ[0].boundary.hausdorff_distance(ZZ[1].boundary) if not (ZZ[0].is_empty or ZZ[1].is_empty) else 0
        if hd > hmax: hmax = hd; wz = z
        amax = max(amax, d.area)
    oks = hmax <= 0.02
    print("S-STAND-SURF %s: socket-cavity layers %d, deposited socket air N12 vs candidate: max boundary Hausdorff %.4f (layer %.2f), max symdiff %.4f mm2%s"
          % (LAB, n, hmax, wz if hmax else 0, amax, " [K-SOCK planted at %.2f]" % where if where else ""))
    print("GATE S-STAND-SURF P1F %s: %s (deposited socket surfaces within 0.02 of the N12 slice)" % (LAB, "PASS" if oks else "FAIL"))
    if CTL: print("CONTROL %s (surface) -> %s %s" % (CTL, "FAIL" if not oks else "PASS", "NEGATIVE CONTROL OK" if not oks else "NEGATIVE CONTROL BROKEN"))
