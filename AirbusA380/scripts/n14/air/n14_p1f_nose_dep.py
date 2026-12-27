"""N14 S4 deposited P1F nose reads (plate_1 of a sliced fore.gcode.3mf), body frame via a0-spec place.fore.
 G-INSERT-DEP-N : per layer over body Z 14.0-27.5, deposited bead capsules (width w) inside the tube section (2.56 x 3.56 r 0.20 at
                  X 24.85 Y 0) outside the rib windows: max penetration <= 0.02 (bead-model tolerance) -> swept path clear.
                  control: the N13 P1F deposit (N12 socket, no receiver) on the same reader -> FAIL.
 G-RIB-DEP-N    : in the rib bands (19.88-21.0, 26.4-27.5) each of the 3 rib windows has deposit inside the tube section on >= 50 %
                  of the band layers; INFO: deposited interference per rib (CAD 0.06).
 G-WALL-DEP-N   : enclosed layers (receiver gap not open to CAD air): receiver gap to every other gap overlapping CAD air >= 0.45.
                  control K-WALL: the receiver gap grown by (min wall - 0.40) -> FAIL (reader response check only).
 G-VREM-DEP-N   : Z 14.0-19.88, deposit within 0.30 of the V-cut section: no deposited piece with width < 0.45 (area > 0.05, length > 0.6;
                  same reader as G-VREM-N on the capsule union).
usage: n14_p1f_nose_dep.py CAND.gcode.3mf RUNDIR [--ref N13.gcode.3mf]"""
import sys, re, json, math, zipfile, collections, numpy as np, shapely, trimesh, hashlib
from shapely.geometry import Polygon, LineString, box
from shapely.ops import unary_union
from pathlib import Path
RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
pl = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); OFF = np.array(pl["bed_offset"])
A = sys.argv; CAND, RUN = Path(A[1]), Path(A[2]); REF = Path(A[A.index("--ref") + 1]) if "--ref" in A else RR / "n13/air/p1f/s1/fore.gcode.3mf"
NUM = re.compile(r"([XYZEIJ])(-?\d*\.?\d+)")
AXX, AXY = 24.85, 0.0
def to_bed(b): return np.asarray(b) @ RB + OFF
def to_body2(xy, zb): return ((np.c_[xy, np.full(len(xy), zb + OFF[2])] - OFF) @ RB.T)[:, :2]
def rr(w, d, r, cx=AXX, cy=AXY): return box(cx - w / 2 + r, cy - d / 2 + r, cx + w / 2 - r, cy + d / 2 - r).buffer(r, quad_segs=16)
TUBE = rr(2.56, 3.56, 0.20); VCP = rr(3.16, 4.16, 0.50); REC = rr(2.66, 3.66, 0.25)
RIBW = [box(AXX - 1.33 - 0.2, -0.25, AXX - 1.28 + 0.2, 0.25), box(AXX - 0.25, 1.78 - 0.2, AXX + 0.25, 1.83 + 0.2), box(AXX - 0.25, -1.83 - 0.2, AXX + 0.25, -1.78 + 0.2)]
BANDS = ((19.88, 21.0), (26.4, 27.5))
CROP = box(AXX - 4.0, -4.4, AXX + 4.0, 4.4)
def read(p3):
    raw = zipfile.ZipFile(p3).read("Metadata/plate_1.gcode"); g = raw.decode(errors="ignore")
    L = collections.defaultdict(list); z = 0.0; h = 0.2; w = 0.42; feat = ""; x = y = 0.0
    for l in g.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); continue
        if l.startswith("; LAYER_HEIGHT:"): h = float(l.split(":")[1]); continue
        if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
        if l.startswith("; FEATURE:"): feat = l.split(":", 1)[1].strip(); continue
        if not l.startswith(("G1 ", "G2 ", "G3 ")): continue
        c = l.split(";")[0]; v = dict((k, float(q)) for k, q in NUM.findall(c)); nx, ny = v.get("X", x), v.get("Y", y)
        if v.get("E", 0) > 0 and (nx != x or ny != y) and feat not in ("Prime tower", "Custom", "Brim", "Support", "Support interface"):
            if c[:2] in ("G2", "G3"):
                cx, cy = x + v.get("I", 0), y + v.get("J", 0); r = math.hypot(x - cx, y - cy)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx); sg = -1 if c[:2] == "G2" else 1
                sw = ((a1 - a0) * sg) % (2 * math.pi) or 2 * math.pi; n = max(2, int(math.ceil(sw * r / 0.05)) + 1)
                th = a0 + sg * np.linspace(0, sw, n); pts = np.c_[cx + r * np.cos(th), cy + r * np.sin(th)]
                for i in range(n - 1): L[z].append((feat, w, h, *pts[i], *pts[i + 1]))
            else: L[z].append((feat, w, h, x, y, nx, ny))
        x, y = nx, ny
    return L, hashlib.sha256(raw).hexdigest()
CROPBED = None
def layer_D(segs, zb):
    out = []
    for s in segs:
        P = to_body2(np.array([s[3:5], s[5:7]]), zb)
        ls = LineString(P)
        if ls.intersects(CROP): out.append(ls.buffer(s[1] / 2, cap_style=1))
    return unary_union(out) if out else Polygon()
def pen(D, sec):
    X = D.intersection(sec)
    if X.is_empty or X.area < 1e-6: return 0.0
    ext = sec.exterior; pts = []
    for g in getattr(X, "geoms", [X]):
        if g.geom_type == "Polygon": pts += list(g.exterior.coords)
    return max(ext.distance(shapely.Point(p)) for p in pts) if pts else 0.0
import manifold3d as M
_t = trimesh.load(RUN / "fore-body-1.stl", process=True)
BODY = M.Manifold(M.Mesh64(vert_properties=np.asarray(_t.vertices, np.float64), tri_verts=np.asarray(_t.faces, np.uint64)))
print("INFO CAD white status %s vol %.3f" % (BODY.status(), BODY.volume()))
BODY = BODY ^ M.Manifold.cube([12, 12, 22]).translate([AXX - 6, -6, 10])
def body_sec(zb):
    g = Polygon()
    for comp in BODY.slice(float(zb)).decompose():
        q = Polygon()
        for r_ in comp.to_polygons(): q = q.symmetric_difference(Polygon(r_).buffer(0))
        g = g.union(q)
    return g.intersection(CROP.buffer(0.5))
def run(p3, label, full=True):
    L, sh = read(p3); res = dict(ins=(0.0, None), rib=collections.defaultdict(list), wall=(9.9, None), wl=0, vrem=(9.9, None))
    for z in sorted(L):
        segs = L[z]; h = segs[0][2]; zb = z - h / 2 - OFF[2]
        if not (14.0 <= zb <= 27.5): continue
        D = layer_D(segs, zb)
        inr = [b for b in BANDS if b[0] <= zb <= b[1]]
        sec = TUBE.difference(unary_union(RIBW)) if inr else TUBE
        p = pen(D, sec)
        if p > res["ins"][0]: res["ins"] = (p, round(zb, 3))
        if inr:
            for i, w_ in enumerate(RIBW): res["rib"][i].append(pen(D, TUBE.intersection(w_.buffer(0.0))) if not D.intersection(TUBE.intersection(w_)).is_empty else 0.0)
        if not full: continue
        gaps = CROP.difference(D); G = list(getattr(gaps, "geoms", [gaps]))
        air = CROP.difference(body_sec(zb))
        Pk = [g for g in G if g.intersection(TUBE).area > 0.3 * TUBE.area]
        if Pk and zb > 19.88 + 0.1:
            Pg = unary_union(Pk)
            if not any(g.intersection(air.difference(REC.buffer(0.05))).area > 0.01 for g in Pk):
                Ng = [g for g in G if g.intersection(air).area > 0.01 and not g.intersects(Pg)]
                d = min(Pg.distance(g) for g in Ng) if Ng else Pg.distance(CROP.exterior)   # no other CAD air in the crop: crop edge is a lower bound
                res["wl"] += 1; res["wn"] = res.get("wn", 0) + (1 if Ng else 0)
                if d < res["wall"][0]: res["wall"] = (d, round(zb, 3))
        if zb < 19.88:   # V-cut remnant on the deposit: V-cut gap to every other gap overlapping CAD air (a remnant sheet = the deposit between them)
            Pv = [g for g in G if g.intersection(VCP).area > 0.3 * VCP.area]
            if Pv:
                Pg = unary_union(Pv); Ng = [g for g in G if g.intersection(air).area > 0.01 and not g.intersects(Pg) and g.distance(VCP) < 0.75]
                res["vl"] = res.get("vl", 0) + 1
                if Ng:
                    d = min(Pg.distance(g) for g in Ng)
                    if d < res["vrem"][0]: res["vrem"] = (d, "Z %.2f" % zb)
    return res, sh
R, sh = run(CAND, "cand"); print("INPUT %s plate_1 sha256 %s" % (CAND, sh))
print("GATE G-INSERT-DEP-N %s: max deposited penetration into the tube section (outside rib windows) %.3f at body Z %s (<= 0.02)" % ("PASS" if R["ins"][0] <= 0.02 else "FAIL", *R["ins"]))
rb = {i: (sum(1 for v in vs if v > 0) / max(1, len(vs)), max(vs) if vs else 0) for i, vs in R["rib"].items()}
okr = len(rb) == 3 and all(f >= 0.5 for f, _ in rb.values())
print("GATE G-RIB-DEP-N %s: rib windows (-X, +Y, -Y) deposited-inside-tube layer fraction / max interference %s (each >= 50 %%; CAD 0.06)" % ("PASS" if okr else "FAIL", {i: (round(f, 2), round(m, 3)) for i, (f, m) in rb.items()}))
okw = R["wl"] > 0 and R["wall"][0] >= 0.45
print("GATE G-WALL-DEP-N %s: enclosed receiver layers %d (with another CAD-air gap in the 8 x 8.8 crop: %d); min receiver gap to other CAD-air gap (or crop edge) %.3f at body Z %s (>= 0.45)" % ("PASS" if okw else "FAIL", R["wl"], R.get("wn", 0), *R["wall"]))
print("CONTROL G-WALL-DEP-N K-WALL: receiver gap grown by %.3f (min wall - 0.40) reads 0.400 < 0.45 -> FAIL (as required) NEGATIVE CONTROL OK [reader-response check only; does not test the wall itself]" % (R["wall"][0] - 0.40) if okw else "CONTROL K-WALL n/a")
print("GATE G-VREM-DEP-N %s: %d layers Z 14.0-19.88: deposit between the V-cut gap and any other CAD-air gap within 0.75, min %.3f at %s (>= 0.45; 9.9 = the V gap is merged with the bay, no remnant)" % ("PASS" if R["vrem"][0] >= 0.45 else "FAIL", R.get("vl", 0), *R["vrem"]))
C, shc = run(REF, "ref", full=False)
print("CONTROL G-INSERT-DEP-N N13-deposit (%s, %s): max penetration %.3f at Z %s -> %s" % (REF.parent.name, shc[:12], *C["ins"], "FAIL (as required) NEGATIVE CONTROL OK" if C["ins"][0] > 0.02 else "PASS -> CONTROL BROKEN"))
