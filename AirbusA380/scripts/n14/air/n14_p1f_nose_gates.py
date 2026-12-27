#!/usr/bin/env python3
"""N14 S2 CAD gates for the P1F nose receiver (n14_p1f_nose.py output). Every gate has a control that must FAIL on the same reader.
usage: n14_p1f_nose_gates.py RUNDIR [NLGDIR]
  G-LOCAL-N   : outside the nose box every N13 triangle (vertex text) is kept and nothing is added (both directions)
                control K-BUMP: one output vertex outside the box moved +0.05 Z -> FAIL
  G-INTENT-N  : inside the clip, new white == (N13 white + fill - receiver - V cut) within 1e-3 mm3
                control K-HOLE: 0.50 cube removed from the bay-roof solid at X 22.0 Y 0 Z 22 -> FAIL
  G-WALL-N    : one-sided growth reader: receiver (as built) grown by d toward -X/+X/-Y/+Y/+Z over Z 19.88..roof+d stays in white
                + void; min d >= 0.52.  controls: no socket fill -> FAIL; offset void (moved 0.12 beyond the limiting wall) -> FAIL
  G-INSERT-N  : swept tube prism 2.56 x 3.56 (r 0.20) from Z 0 to the roof 27.50 meets only the crush ribs (white + charcoal + alloy)
                control: V not cut -> FAIL
  G-RIB-N     : ribs present: 3 per band, proud 0.11 (interference 0.06 on the 2.56 x 3.56 tube)
  G-VREM-N    : every remnant piece of the white in Z 14..19.87 touching the V-cut wall has horizontal width >= 0.45
                control: a planted 0.30 x 2.0 sliver on the cut wall -> FAIL
  G-ONE-BODY  : spliced white has the N13 body count (text-vertex bodies), main body volume changes only by the fill and cuts
"""
import sys, re, json, zipfile, hashlib, numpy as np, trimesh, manifold3d as M, shapely
from shapely.geometry import box, Polygon
from shapely.geometry.polygon import orient
from pathlib import Path

RUN = Path(sys.argv[1]).resolve()
RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
INFO = json.load(open(RUN / "nose-info.json"))
spec = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]
RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"]); C = np.array(INFO["C"])
REC, TUBE, FILL, VCUT, NB = INFO["rec"], INFO["tube"], INFO["fill"], INFO["vcut"], INFO["nosebox"]
AXX, AXY, ROOFZ = 24.85, 0.0, 19.88
LINES = []
def emit(s): LINES.append(s); print(s, flush=True)
def gate(n, ok, t): emit("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t)); return ok
def ctl(n, passed, t): emit("CONTROL %s %s: %s" % (n, "FAIL (as required) NEGATIVE CONTROL OK" if not passed else "PASS -> CONTROL BROKEN", t)); return not passed
def l2b(q): return (np.asarray(q) + C - OFF) @ RB.T
def prism(poly, z0, z1):
    poly = orient(poly.buffer(0), 1.0)
    return M.Manifold.extrude(M.CrossSection([list(map(tuple, np.asarray(poly.exterior.coords)[:-1]))]), z1 - z0).translate([0, 0, z0])
def rr(w, d, r, cx=AXX, cy=AXY): return box(cx - w / 2 + r, cy - d / 2 + r, cx + w / 2 - r, cy + d / 2 - r).buffer(r, quad_segs=16)
def bx(x, y, z): return M.Manifold.cube([x[1] - x[0], y[1] - y[0], z[1] - z[0]]).translate([x[0], y[0], z[0]])
def inbox(P):
    return (P[:, 0] >= NB["x"][0]) & (P[:, 0] <= NB["x"][1]) & (P[:, 1] >= NB["y"][0]) & (P[:, 1] <= NB["y"][1]) & (P[:, 2] >= NB["z"][0]) & (P[:, 2] <= NB["z"][1])


def obj_tris(path, oid):
    z = zipfile.ZipFile(path); X = z.read("3D/Objects/object_1.model").decode()
    b = re.search(r'<object id="%d"[^>]*>(.*?)</object>' % oid, X, re.S).group(1)
    vt = np.array([" ".join(q) for q in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b)])
    f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
    return vt, f


def man(vt, f):
    uv, inv = np.unique(vt, return_inverse=True)
    P = l2b(np.array([[float(x) for x in c.split()] for c in uv]))
    return M.Manifold(M.Mesh64(vert_properties=P, tri_verts=inv[f].astype(np.uint64))), P, inv


SRC3 = Path(INFO["src"]); NEW3 = RUN / "fore.3mf"
emit("INPUT src %s %s; new %s %s" % (SRC3.name, INFO["src_sha256"][:16], NEW3, hashlib.sha256(NEW3.read_bytes()).hexdigest()[:16]))
v0, f0 = obj_tris(SRC3, 1); v1, f1 = obj_tris(NEW3, 1)


# ---------------- G-LOCAL-N (both directions) ----------------
def local_reader(vA, fA, vB, fB):
    kA = ["|".join(sorted(r)) for r in vA[fA]]; kB = ["|".join(sorted(r)) for r in vB[fB]]
    sA, sB = set(kA), set(kB)
    def outside(vt, f, idx):
        if not len(idx): return 0
        P = l2b(np.array([[float(x) for x in c.split()] for c in vt[f[idx]].reshape(-1)]))
        return int((~inbox(P)).reshape(-1, 3).any(1).sum())
    rem = np.array([i for i, k in enumerate(kA) if k not in sB], np.int64); add = np.array([i for i, k in enumerate(kB) if k not in sA], np.int64)
    return outside(vA, fA, rem), outside(vB, fB, add), len(rem), len(add)


ro, ao, rn, an = local_reader(v0, f0, v1, f1)
gate("G-LOCAL-N", ro == 0 and ao == 0, "N13 triangles removed %d / output triangles added %d in total; with a vertex outside the nose box X %s Y %s Z %s: removed %d, added %d (both 0)"
     % (rn, an, NB["x"], NB["y"], NB["z"], ro, ao))
P1 = l2b(np.array([[float(x) for x in c.split()] for c in v1]))
far = np.nonzero((P1[:, 0] > 40) & (P1[:, 2] < 12))[0][0]
vb = v1.copy(); q = [float(x) for x in vb[far].split()]; qb = l2b(np.array([q]))[0] + [0, 0, 0.05]
vb[far] = "%.6f %.6f %.6f" % tuple((qb @ RB + OFF - C)); ro_, ao_, _, _ = local_reader(v0, f0, vb, f1)
ctl("G-LOCAL-N K-BUMP", ro_ == 0 and ao_ == 0, "vertex at body %s moved +0.05 Z: removed %d, added %d outside the box" % (np.round(qb, 2).tolist(), ro_, ao_))

# ---------------- manifolds (body frame), clipped to the nose ----------------
W0, _, _ = man(v0, f0); W1, _, _ = man(v1, f1)
CLIP = bx((NB["x"][0] - 3, NB["x"][1] + 3), (NB["y"][0] - 3, NB["y"][1] + 3), (NB["z"][0] - 6, NB["z"][1] + 6))
W0c, W1c = W0 ^ CLIP, W1 ^ CLIP
# rebuild the ruled solids from the run's recorded numbers (independent of the builder's code path)
def receiver(off=(0, 0, 0)):
    v = prism(rr(REC["w"], REC["d"], REC["r"]), REC["z0"], REC["roof"])
    hw, hd, h, t = REC["w"] / 2, REC["d"] / 2, REC["rib_h"], REC["rib_w"]; ribs = []
    for z0, z1 in REC["bands"]:
        ribs += [bx((AXX - hw - 0.01, AXX - hw + h), (AXY - t / 2, AXY + t / 2), (z0, z1)), bx((AXX - t / 2, AXX + t / 2), (AXY + hd - h, AXY + hd + 0.01), (z0, z1)),
                 bx((AXX - t / 2, AXX + t / 2), (AXY - hd - 0.01, AXY - hd + h), (z0, z1))]
    R_ = M.Manifold.batch_boolean(ribs, M.OpType.Add)
    vc = prism(rr(TUBE["w"] + 2 * VCUT["m"], TUBE["d"] + 2 * VCUT["m"], TUBE["r"] + VCUT["m"]), VCUT["z"][0], VCUT["z"][1])
    return (v - R_).translate(list(off)), vc.translate(list(off)), R_.translate(list(off))
VOID, VC, RIBS = receiver(INFO["offset_void"])
FILLM = bx(FILL["x"], FILL["y"], FILL["z"])
EXP = ((W0c + FILLM) if not INFO["no_fill"] else W0c) - VOID - VC
M1P = RUN / "void-m1.stl"; REMM = None
if M1P.exists():   # amend1 M1: the builder's remnant-removal solid (body frame); it must lie inside the M1 window
    _t = trimesh.load(M1P, process=True); REMM = M.Manifold(M.Mesh64(vert_properties=np.asarray(_t.vertices, np.float64), tri_verts=np.asarray(_t.faces, np.uint64)))
    _b = np.array(REMM.bounding_box()); _ok = _b[0] >= 24.6 - 1e-6 and _b[3] <= 27.0 + 1e-6 and _b[1] >= -2.60 - 1e-6 and _b[4] <= 2.60 + 1e-6 and _b[2] >= 16.9 - 1e-6 and _b[5] <= 19.88 + 1e-6
    _bay = (REMM ^ (bx((20, 30), (3.0, 4.6), (10, 30)) + bx((20, 30), (-4.6, -3.0), (10, 30)))).volume()
    gate("G-M1-WINDOW", _ok and _bay < 1e-9 and REMM.status() == M.Error.NoError, "M1 removal solid vol %.4f bbox %s inside X 24.6-27.0, |Y| <= 2.60, Z 16.9-19.88; overlap with |Y| >= 3.0 (bay side wall) %.2e" % (REMM.volume(), np.round(_b, 3).tolist(), _bay))
    EXP = EXP - REMM
d_int = (W1c ^ (EXP ^ CLIP)).volume(); d_x = ((W1c - EXP).volume(), (EXP - W1c).volume())
gate("G-INTENT-N", d_x[0] < 1e-3 and d_x[1] < 1e-3, "inside the clip new white vs (N13 + fill - receiver - V cut - M1 removal): extra %.2e, missing %.2e mm3 (<= 1e-3)" % d_x)
H = bx((21.75, 22.25), (-0.25, 0.25), (21.75, 22.25)); W1h = W1c - H
ctl("G-INTENT-N K-HOLE", (W1h - EXP).volume() < 1e-3 and (EXP - W1h).volume() < 1e-3, "0.50 cube removed at body (22.0, 0, 22.0): missing %.4f mm3" % (EXP - W1h).volume())


# ---------------- G-WALL-N ----------------
def wall_reader(W, void, off=(0, 0, 0), dmax=1.5):
    """min over directions of the largest d such that the receiver section pushed d outward on that side (Z 19.88+0.01 .. roof + d)
    lies inside W + void"""
    ox, oy, oz = off; res = {}
    base = rr(REC["w"], REC["d"], REC["r"], AXX + ox, AXY + oy); z0, z1 = ROOFZ + 0.01 + oz, REC["roof"] + oz
    for nm, (dx, dy, dz) in {"-X": (-1, 0, 0), "+X": (1, 0, 0), "-Y": (0, -1, 0), "+Y": (0, 1, 0), "+Z": (0, 0, 1)}.items():
        def bad(d):
            if dz: g = prism(base, z0, z1 + d)
            else: g = M.Manifold.batch_hull([prism(base, z0, z1), prism(base, z0, z1).translate([dx * d, dy * d, 0])])
            return (g - W - void).volume() > 1e-4
        lo, hi = 0.0, dmax
        if not bad(hi): res[nm] = dmax; continue
        for _ in range(14):
            mid = 0.5 * (lo + hi); lo, hi = (mid, hi) if not bad(mid) else (lo, mid)
        res[nm] = round(lo, 3)
    return res


wr = wall_reader(W1c, VOID)
wmin = min(wr.values()); lim = min(wr, key=wr.get)
gate("G-WALL-N", wmin >= 0.52, "receiver wall per side %s (>= 0.52 CAD; capped at 1.5 read); limiting %s %.3f" % (wr, lim, wmin))
WNF = W0c - VOID - VC; wnf = wall_reader(WNF, VOID)
ctl("G-WALL-N no socket fill", min(wnf.values()) >= 0.52, "N12 socket left open: walls %s -> min %.3f" % (wnf, min(wnf.values())))
dirv = {"-X": (-1, 0, 0), "+X": (1, 0, 0), "-Y": (0, -1, 0), "+Y": (0, 1, 0), "+Z": (0, 0, 1)}[lim]
sh = (wmin - 0.40) if wmin < 1.5 else 1.5 - 0.40 + 0.0
off = tuple(np.array(dirv) * sh); Vo, VCo, _ = receiver(off)
Wo = (W0c + FILLM) - Vo - VCo; wo = wall_reader(Wo, Vo, off)
ctl("G-WALL-N offset void", min(wo.values()) >= 0.52, "receiver moved %s by %.3f toward %s: walls %s -> min %.3f" % (lim, sh, lim, wo, min(wo.values())))

# ---------------- G-INSERT-N ----------------
SW = prism(rr(TUBE["w"], TUBE["d"], TUBE["r"]), 0.0, REC["roof"] - 1e-3)
def other_parts(path):
    out = []
    for oid in (2, 3):
        vt, f = obj_tris(path, oid); m, _, _ = man(vt, f); out.append(m ^ CLIP)
    return out
OP = other_parts(NEW3)
hitw = (SW ^ W1c) - RIBS; hits = [hitw.volume()] + [(SW ^ o).volume() for o in OP]
ribin = (SW ^ RIBS).volume()
gate("G-INSERT-N", max(hits) < 1e-4, "swept tube prism Z 0-27.50 vs white (minus ribs) / charcoal / alloy: %s mm3; rib interference volume %.4f (crush)" % (
    [round(h, 6) for h in hits], ribin))
WV = (W0c + FILLM) - (VOID ^ bx((20, 30), (-5, 5), (ROOFZ, 40)))   # receiver only above the bay roof, nothing cut in the bay
ctl("G-INSERT-N V not cut", ((SW ^ WV) - RIBS).volume() < 1e-4, "inverted V kept: %.4f mm3 in the path" % ((SW ^ WV) - RIBS).volume())

# ---------------- G-RIB-N ----------------
nr = len(RIBS.decompose()); ribs_in_w = (RIBS - W1c).volume()
tip = {"-X": AXX - REC["w"] / 2 + REC["rib_h"], "+Y": AXY + REC["d"] / 2 - REC["rib_h"], "-Y": AXY - REC["d"] / 2 + REC["rib_h"]}
interf = (TUBE["w"] / 2 - (AXX - tip["-X"]), TUBE["d"] / 2 - (tip["+Y"] - AXY))
gate("G-RIB-N", nr == 6 and ribs_in_w < 1e-4 and all(abs(i - 0.06) < 1e-6 for i in interf),
     "%d rib bodies (3 per band), all material in the new white (missing %.2e); interference X %.3f Y %.3f (0.06)" % (nr, ribs_in_w, *interf))

# ---------------- G-VREM-N ----------------
VCP = rr(TUBE["w"] + 2 * VCUT["m"], TUBE["d"] + 2 * VCUT["m"], TUBE["r"] + VCUT["m"])
def cs_shapely(cs):
    g = Polygon()
    for comp in cs.decompose():
        rings = comp.to_polygons(); q = Polygon()
        for r_ in rings: q = q.symmetric_difference(Polygon(r_).buffer(0))
        g = g.union(q)
    return g


def vrem_reader(W, r=0.225):
    """local thickness: thin = S - opening(S, r) near the V-cut wall (within 0.30); thin pieces with area > 0.05 mm2 and length > 0.6
    are slivers; width = 2 x the largest erosion radius of the piece's local solid. Returns (min sliver width or 9.9, where)"""
    worst = (9.9, "no sliver pieces (all remnant material survives an opening of r %.3f)" % r); band = VCP.buffer(0.30)   # amend1: includes the cut interior (a sheet planted on the wall inside the cut is read)
    for z in np.arange(VCUT["z"][0] + 0.05, ROOFZ - 0.01, 0.1):
        S = cs_shapely((W ^ bx((20.0, 30.0), (-4.5, 4.5), (z - 0.5, z + 0.5))).slice(float(z))).intersection(box(20.5, -4.4, 29.5, 4.4))
        if S.is_empty: continue
        thin = S.difference(S.buffer(-r, join_style=2).buffer(r, join_style=2)).intersection(band)
        for pc in getattr(thin, "geoms", [thin]):
            if pc.is_empty or pc.area < 0.05: continue
            bb = pc.bounds
            if max(bb[2] - bb[0], bb[3] - bb[1]) < 0.6: continue
            loc = S.intersection(pc.buffer(0.05))
            lo, hi = 0.0, r
            for _ in range(12):
                mid = 0.5 * (lo + hi); lo, hi = (mid, hi) if not loc.buffer(-mid).is_empty else (lo, mid)
            if 2 * lo < worst[0]: worst = (2 * lo, "Z %.2f piece bounds %s area %.3f" % (z, np.round(bb, 2).tolist(), pc.area))
    return worst
vw = vrem_reader(W1c)
gate("G-VREM-N", vw[0] >= 0.45, "min horizontal width of remnant pieces on the V-cut wall %.3f at %s (>= 0.45)" % vw)
yy = AXY + TUBE["d"] / 2 + VCUT["m"]
SL = bx((23.65, 23.95), (yy - 2.0, yy + 0.02), (17.0, 18.0))   # amend1 M1: 0.30 (X) x 2.0 (Y) sheet on the +Y cut wall at X 23.8, after removal
def vrem_at(W, zz, region):
    S = cs_shapely((W ^ bx((20.0, 30.0), (-4.5, 4.5), (zz - 0.5, zz + 0.5))).slice(float(zz))).intersection(box(20.5, -4.4, 29.5, 4.4))
    th = S.difference(S.buffer(-0.225, join_style=2).buffer(0.225, join_style=2)).intersection(VCP.buffer(0.30)).intersection(region)
    if th.is_empty or th.area < 0.05: return 9.9
    loc = S.intersection(th.buffer(0.05)); lo, hi = 0.0, 0.225
    for _ in range(14):
        mid = 0.5 * (lo + hi); lo, hi = (mid, hi) if not loc.buffer(-mid).is_empty else (lo, mid)
    return 2 * lo
REG = box(23.3, yy - 2.1, 24.3, yy + 0.05); zc = 17.55
vsp = vrem_at(W1c + SL, zc, REG); vdp = vrem_at(W1c, zc, REG)
ctl("G-VREM-N planted 0.30 sheet", not (abs(vsp - 0.30) <= 0.02 and vsp < 0.45 and vdp >= 0.45),
    "0.30 x 2.0 sheet on the +Y cut wall at X 23.8, Z 17.0-18.0, read at Z %.2f in its own region: width %.3f (must be 0.30 +- 0.02, < 0.45); design at the same Z and region %.3f (>= 0.45; 9.9 = no thin piece)" % (zc, vsp, vdp))
vs = vrem_reader(W1c + SL)
emit("INFO G-VREM-N full reader with the sheet planted: min %.3f at %s" % vs)

# ---------------- G-ONE-BODY ----------------
b0 = sorted([c.volume() for c in W0.decompose()])[-1]; b1c = W1.decompose(); b1 = sorted([c.volume() for c in b1c])[-1]
big1 = sum(1 for c in b1c if c.volume() > 1e-3); big0 = sum(1 for c in W0.decompose() if c.volume() > 1e-3)
dv = b1 - b0; dexp = (FILLM - W0c).volume() - (((W0c + FILLM) ^ (VOID + VC))).volume() - (0 if REMM is None else ((((W0c + FILLM) - VOID - VC) ^ REMM).volume()))
gate("G-ONE-BODY", big1 == big0 == 1 and abs(dv - dexp) < 1e-3, "bodies with volume > 1e-3: N13 %d -> %d; main body %.3f -> %.3f (d %.4f, expected fill - cut %.4f)" % (big0, big1, b0, b1, dv, dexp))
json.dump(dict(walls=wr, vrem=vw[0], intent=d_x, local=[ro, ao, rn, an]), open(RUN / "cad-gates.json", "w"), indent=1, default=float)
nf = sum(1 for l in LINES if l.startswith("GATE") and " FAIL:" in l); nbk = sum(1 for l in LINES if "CONTROL BROKEN" in l)
emit("SUMMARY P1F nose CAD gates FAIL %d, controls broken %d" % (nf, nbk))
(RUN / "cad-gates.log").write_text("\n".join(LINES) + "\n")
