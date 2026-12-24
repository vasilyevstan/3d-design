"""C05 G-SPAR-JOINT (stabilizer joint family, deposited no-regression): the Tail-spar seated in its three sockets
(P1A aft body; P2 Stabilizer-L and Stabilizer-R roots). The seated spar is the n9x125 body-frame Tail-spar-3, mapped to each
plate's bed with the plate's own body->bed transform (P1A: the verified OFF/45deg map; P2: plates-spec tail_detail R,t, bed = body@R+t).
Per layer crossing the spar: deposited bead union B (flow width, all model roles; support beads are excluded from B and their
area inside the spar section is reported separately - socket support is removed by the owner and is gated by SUP) in a 1.0 mm window around the spar section S. Readings: intrusion = area(B & S), clearance = dist(S, B outside S).
GATE per socket: every layer intrusion_N11 <= intrusion_N10 + 0.02 mm2 AND min clearance N11 >= min clearance N10 - 0.02; the
input G-code shas are printed (hash-bound). XOR(B_N11, B_N10) per layer is reported.
CONTROL (--plant SOCKET): one 0.42-wide, 0.60-long bead planted 0.10 deep into the spar section on the socket's mid layer of the
N11 slice; must FAIL.  usage: g_spar_joint.py LABEL [--plant P1A|STAB-L|STAB-R]"""
import sys, re, json, math, zipfile, hashlib, numpy as np, trimesh, shapely
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/scripts/n9")
from l2_probe import arc, NUM, PREFIX
ROOT = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"; T1 = ROOT + "n11/air/t1/"
PACK = ROOT + "n10/publish/air/AirbusA380.gcode.3mf"
LAB = sys.argv[1]; PLANT = sys.argv[sys.argv.index("--plant")+1] if "--plant" in sys.argv else None
D = np.load(ROOT + "n11/air/air-prep/work/n9x125.npz"); SP = D["Tail-spar-3"].reshape(-1, 3)
c = math.sqrt(.5); OFF = np.array((-86.51286869302052, -86.51284171903748, -16.090604782104492))
def p1a(b): return np.c_[c*(b[:, 0]-b[:, 1]), c*(b[:, 0]+b[:, 1]), b[:, 2]] + OFF
TS = json.load(open(T1 + "run8/a1/plates-spec.json"))["tail_detail"]
def p2(nm):
    R = np.array(TS[nm]["R"]); t = np.array(TS[nm]["t"]); return lambda b: b @ R + t
# socket = (plate, body->bed map, body |Y| range of the spar inside the host)
SOCK = {"P1A": ("P1A", p1a, (0.0, 10.91)), "STAB-L": ("P2", p2("Stabilizer-L"), (10.91, 99)), "STAB-R": ("P2", p2("Stabilizer-R"), (10.91, 99))}
SRC = {"N10": {"P1A": (PACK, 2), "P2": (PACK, 3)}, "N11": {"P1A": (T1 + "run9/aft.gcode.3mf", 1), "P2": (T1 + "run8/a1/P2/P2.gcode.3mf", 1)}}
SKIP = ("prime", "purge", "skirt", "brim", "tower", "flush", "custom", "wipe")
def gcode(f, k):
    raw = zipfile.ZipFile(f).read("Metadata/plate_%d.gcode" % k); return raw, hashlib.sha256(raw).hexdigest()
def segs(raw, win):
    """deposited segments (z, role, polyline, width) whose bbox meets win=(x0,y0,x1,y1)"""
    out = []; h = .12; w = .42; xy = np.zeros(2); E = 0.; zt = 0.; role = ""; rel = True
    for line in raw.decode().splitlines():
        line = line.strip()
        if line.startswith(";"):
            if line.startswith("; Z_HEIGHT:"): zt = float(line.split(":")[1])
            elif line.startswith("; LAYER_HEIGHT:"): h = float(line.split(":")[1])
            elif line.startswith("; LINE_WIDTH:"): w = float(line.split(":")[1])
            elif line.startswith("; FEATURE:"): role = line.split(":", 1)[1].strip()
            continue
        m = PREFIX.match(line)
        if not m: continue
        cmd = m[1]
        if cmd in ("M82", "M83"): rel = cmd == "M83"; continue
        s = line.split(";", 1)[0]; v = {a: float(b) for a, b in NUM.findall(s)}
        if cmd == "G92":
            if "E" in v: E = v["E"]
            continue
        if cmd not in ("G0", "G1", "G2", "G3"): continue
        nxt = np.array([v.get(a, xy[j]) for j, a in enumerate("XY")])
        e = v.get("E", 0.) if rel else v.get("E", E)-E
        if "E" in v and not rel: E = v["E"]
        if e > 0 and (np.any(nxt != xy) or cmd in ("G2", "G3")) and not any(k in role.lower() for k in SKIP):
            path = arc(xy, nxt, v, 1 if cmd == "G3" else -1) if cmd in ("G2", "G3") else np.stack((xy, nxt))
            if path[:, 0].max() >= win[0] and path[:, 0].min() <= win[2] and path[:, 1].max() >= win[1] and path[:, 1].min() <= win[3]:
                ln = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
                if ln > 1e-6:
                    ew = e*(math.pi*1.75**2/4)/ln/h+(1-math.pi/4)*h
                    out.append((round(zt, 3), h, role, path, float(np.clip(ew, .6*w, 1.35*w))))
        xy = nxt
    return out
def spar_mesh(fn, yr):
    m = trimesh.Trimesh(fn(SP), np.arange(len(SP)).reshape(-1, 3)); m.merge_vertices(digits_vertex=6)
    return m, yr
def section(m, z):
    s = m.section([0, 0, 1], [0, 0, z])
    if s is None: return None
    p, _ = s.to_2D(to_2D=np.eye(4)); g = [q.buffer(0) for q in p.polygons_full]; return unary_union(g) if g else None
res = {}; ok_all = True
for sk, (pl, fn, yr) in SOCK.items():
    # host-restricted spar: clip the body-frame spar to its |Y| range, then map
    bspar = trimesh.Trimesh(SP, np.arange(len(SP)).reshape(-1, 3)); bspar.merge_vertices(digits_vertex=6)
    sgn = -1 if sk == "STAB-L" else 1
    lo, hi = (yr[0], yr[1]) if sk != "STAB-L" else (-yr[1], -yr[0])
    if sk == "P1A": lo, hi = -yr[1], yr[1]
    cl = trimesh.intersections.slice_mesh_plane(bspar, [0, 1, 0], [0, lo, 0], cap=True)
    cl = trimesh.intersections.slice_mesh_plane(cl, [0, -1, 0], [0, hi, 0], cap=True)
    M = trimesh.Trimesh(fn(cl.vertices), cl.faces)
    zlo, zhi = M.bounds[0, 2], M.bounds[1, 2]; bb = M.bounds; win = (bb[0, 0]-1.2, bb[0, 1]-1.2, bb[1, 0]+1.2, bb[1, 1]+1.2)
    rd = {}
    for ver in ("N10", "N11"):
        f, k = SRC[ver][pl]; raw, sha = gcode(f, k); S = segs(raw, win)
        print(LAB, sk, ver, "INPUT", f.replace(ROOT, ""), "plate_%d" % k, "sha256", sha[:16], "segments in window", len(S))
        zs = sorted({s[0] for s in S if s[0] - s[1] < zhi - 1e-6 and s[0] > zlo + 1e-6})
        if PLANT == sk and ver == "N11": zp = zs[len(zs)//2]
        rows = {}
        for z in zs:
            zc = z - [s for s in S if s[0] == z][0][1]/2
            Sx = section(M, zc)
            if Sx is None or Sx.area < 1e-4: continue
            Wn = Sx.buffer(1.0)
            beads = [LineString(p).buffer(w/2, quad_segs=6) for (zz, hh, r, p, w) in S if zz == z and "support" not in r.lower()]
            sup = [LineString(p).buffer(w/2, quad_segs=6) for (zz, hh, r, p, w) in S if zz == z and "support" in r.lower()]
            if PLANT == sk and ver == "N11" and z == zp:   # control: a bead 0.10 deep into the section
                ex = Sx.exterior; pt = ex.interpolate(ex.length*0.25); cen = Sx.centroid
                d = np.array([cen.x-pt.x, cen.y-pt.y]); d /= np.linalg.norm(d); t_ = np.array([-d[1], d[0]])
                q = np.array([pt.x, pt.y]) + d*(0.10-0.21)
                beads.append(LineString([q-t_*0.30, q+t_*0.30]).buffer(0.21, quad_segs=6)); print(LAB, sk, "PLANT bead at z", z, "0.10 deep")
            B = unary_union(beads).intersection(Wn) if beads else shapely.Polygon()
            intr = B.intersection(Sx).area; outside = B.difference(Sx.buffer(1e-4))
            gap = Sx.distance(outside) if not outside.is_empty else 9.9
            rows[z] = (intr, gap, B, (unary_union(sup).intersection(Sx).area if sup else 0.0))
        rd[ver] = rows
    zz = sorted(set(rd["N10"]) & set(rd["N11"])); only = sorted(set(rd["N10"]) ^ set(rd["N11"]))
    bad = [(z, rd["N10"][z][0], rd["N11"][z][0]) for z in zz if rd["N11"][z][0] > rd["N10"][z][0] + 0.02]
    g10 = min(rd["N10"][z][1] for z in zz); g11 = min(rd["N11"][z][1] for z in zz)
    i10 = max(rd["N10"][z][0] for z in zz); i11 = max(rd["N11"][z][0] for z in zz)
    xr = [(rd["N11"][z][2].symmetric_difference(rd["N10"][z][2]).area, z) for z in zz]; xm = max(xr)
    s11 = max(rd["N11"][z][3] for z in zz)
    ok = not bad and g11 >= g10 - 0.02 and not only
    ok_all &= ok
    print("%s %s: %d layers (Z %.3f..%.3f), unmatched %d | intrusion max N10 %.4f N11 %.4f mm2, layers worse by >0.02: %d %s | min clearance N10 %.3f N11 %.3f (need >= %.3f) | support-in-socket N11 %.4f | XOR max %.4f mm2 at z %.3f -> %s" % (
        LAB, sk, len(zz), zz[0], zz[-1], len(only), i10, i11, len(bad), bad[:2], g10, g11, g10-0.02, s11, xm[0], xm[1], "PASS" if ok else "FAIL"))
print("GATE G-SPAR-JOINT %s -> %s" % (LAB, "PASS" if ok_all else "FAIL"))
if PLANT: print("NEGATIVE CONTROL OK" if not ok_all else "NEGATIVE CONTROL BROKEN")
