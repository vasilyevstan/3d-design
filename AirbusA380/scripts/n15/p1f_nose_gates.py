#!/usr/bin/env python3
"""N15 F5 P1F nose receiver gates (p1f_patch.py output). Every gate has a control that must FAIL on the same reader.
usage: p1f_nose_gates.py RUNDIR [--gear RUN]
  G-LOCAL-N   identity: outside the nose box (and the F8 masks m1/m2 when present) every N12 triangle (vertex text) is kept and nothing
              is added. Control: the N13/N14 B body pockets (n13/air/p1f/s1/fore.3mf, the N14 nose input) outside the box -> FAIL.
  G-INTENT-N  inside the clip, new white == (N12 white + fill - receiver - pocket) within 1e-3 mm3. Control: 0.50 cube hole -> FAIL.
  G-FILL-N    receiver wall per side (one-sided growth reader, Z 19.89..roof) >= 0.45 (the P1F wall floor). Controls: old raked
              cavity left open (no fill) -> FAIL; receiver moved toward the limiting wall -> FAIL.
  G-PWALL-N   every white piece thinner than 0.45 that touches the new cut walls (Z 16.0..roof, step 0.05) must be N12's own (not
              thinned by the cut). Control: a cut behind the pocket wall leaving a 0.30 sheet -> FAIL.
  G-INSERT-N  vertical insertion (0 deg) of the leg, yoke and doors (N white + N alloy |Y| <= 1.45) over 12.0 mm, sections every
              0.02: intrusion 0 at every level; lateral running air >= 0.020 at every level; seated 3D overlap 0; vertical first
              contact: shoulder land first, lead >= 0.025, tip gap >= 0.250, any other face >= 0.020.
              Controls: key turned 180 deg -> FAIL; receiver roof lowered 0.40 (tip first) -> FAIL.
  G-ONE-BODY  new white is one body (vol > 1e-3), volume change = fill - cuts.
"""
import sys, re, json, zipfile, hashlib, numpy as np, trimesh, manifold3d as M, shapely
from shapely.geometry import box, Polygon
from shapely.geometry.polygon import orient
from shapely import wkt, affinity
from shapely.ops import unary_union
from pathlib import Path

RUN = Path(sys.argv[1]).resolve()
A = sys.argv
RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
INFO = json.load(open(RUN / "nose-info.json"))
RUNG = Path(A[A.index("--gear") + 1]) if "--gear" in A else Path(INFO["gear"])
spec = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]
RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"]); C = np.array(INFO["C"])
REC, PK, FILL, NB = INFO["rec"], INFO["pocket"], INFO["fill"], INFO["nosebox"]
TEN = wkt.loads(INFO["tenon_poly"]); AIR = INFO["air"]; ROOFZ = INFO["roofz"]; TEN_TOP = INFO["ten_top"]; LAND = INFO["land"]
AXX, AXY = 24.85, 0.0
MASKS = INFO.get("masks", [])     # F8 m1/m2 boxes (body frame) when the mouth patch is present
LINES = []
def emit(s): LINES.append(s); print(s, flush=True)
def gate(n, ok, t): emit("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t)); return ok
def ctl(n, passed, t): emit("CONTROL %s %s: %s" % (n, "fails the gate as required: NEGATIVE CONTROL OK" if not passed else "PASSES -> CONTROL BROKEN", t)); return not passed
def l2b(q): return (np.asarray(q) + C - OFF) @ RB.T
def prism(poly, z0, z1):
    poly = orient(poly.buffer(0), 1.0)
    return M.Manifold.extrude(M.CrossSection([list(map(tuple, np.asarray(poly.exterior.coords)[:-1]))]), z1 - z0).translate([0, 0, z0])
def bx(x, y, z): return M.Manifold.cube([x[1] - x[0], y[1] - y[0], z[1] - z[0]]).translate([x[0], y[0], z[0]])
def inbox(P, b=NB): return (P[:, 0] >= b["x"][0]) & (P[:, 0] <= b["x"][1]) & (P[:, 1] >= b["y"][0]) & (P[:, 1] <= b["y"][1]) & (P[:, 2] >= b["z"][0]) & (P[:, 2] <= b["z"][1])
def allowed(P):
    ok = inbox(P)
    for m in MASKS: ok |= inbox(P, m)
    return ok
def rec_section(air=AIR, key180=False):
    t = affinity.rotate(TEN, 180, origin=(AXX, AXY)) if key180 else TEN
    return t.buffer(air, join_style=2, mitre_limit=10)
def cs_shapely(cs):
    g = Polygon()
    for comp in cs.decompose():
        q = Polygon()
        for r_ in comp.to_polygons(): q = q.symmetric_difference(Polygon(r_).buffer(0))
        g = g.union(q)
    return g
def obj_tris(path, oid):
    z = zipfile.ZipFile(path); X = z.read("3D/Objects/object_1.model").decode()
    b = re.search(r'<object id="%d"[^>]*>(.*?)</object>' % oid, X, re.S).group(1)
    vt = np.array([" ".join(q) for q in re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', b)])
    f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', b), np.int64)
    return vt, f
def man(vt, f):
    uv, inv = np.unique(vt, return_inverse=True)
    P = l2b(np.array([[float(x) for x in c.split()] for c in uv]))
    return M.Manifold(M.Mesh64(vert_properties=P, tri_verts=inv[f].astype(np.uint64)))
def ld(p):
    t = trimesh.load(p); return M.Manifold(M.Mesh64(vert_properties=np.asarray(t.vertices, np.float64), tri_verts=np.asarray(t.faces, np.uint64)))


SRC3 = Path(INFO["src"]); NEW3 = RUN / "fore.3mf"
emit("INPUT src %s %s; new %s %s; gear %s" % (SRC3, INFO["src_sha256"][:16], NEW3, hashlib.sha256(NEW3.read_bytes()).hexdigest()[:16], RUNG))
v0, f0 = obj_tris(SRC3, 1); v1, f1 = obj_tris(NEW3, 1)


# ---------------- G-LOCAL-N ----------------
def local_reader(vA, fA, vB, fB):
    kA = ["|".join(sorted(r)) for r in vA[fA]]; kB = ["|".join(sorted(r)) for r in vB[fB]]
    sA, sB = set(kA), set(kB)
    def outside(vt, f, idx):
        if not len(idx): return 0, None
        P = l2b(np.array([[float(x) for x in c.split()] for c in vt[f[idx]].reshape(-1)]))
        o = (~allowed(P)).reshape(-1, 3).any(1)
        return int(o.sum()), (np.round(P.reshape(-1, 3, 3)[o].reshape(-1, 3).min(0), 2).tolist() if o.any() else None)
    rem = np.array([i for i, k in enumerate(kA) if k not in sB], np.int64); add = np.array([i for i, k in enumerate(kB) if k not in sA], np.int64)
    (ro, rw), (ao, aw) = outside(vA, fA, rem), outside(vB, fB, add)
    return ro, ao, len(rem), len(add), rw or aw


ro, ao, rn, an, _ = local_reader(v0, f0, v1, f1)
gate("G-LOCAL-N", ro == 0 and ao == 0, "N12 triangles removed %d / added %d in total; with a vertex outside the nose box X %s Y %s Z %s%s: removed %d, added %d (both 0)"
     % (rn, an, NB["x"], NB["y"], NB["z"], " and the F8 masks" if MASKS else "", ro, ao))
N13P = RR / "n13/air/p1f/s1/fore.3mf"
vc, fc = obj_tris(N13P, 1)
ro_, ao_, rn_, an_, wh = local_reader(v0, f0, vc, fc)
ctl("G-LOCAL-N N14 body pockets outside the box", ro_ == 0 and ao_ == 0, "N12 vs %s (B body pockets, the N14 nose input): removed %d / added %d, outside the box %d / %d (first at body %s)" % (N13P.relative_to(RR), rn_, an_, ro_, ao_, wh))
del vc, fc

# ---------------- manifolds (body frame), clipped ----------------
CLIP = bx((NB["x"][0] - 3, NB["x"][1] + 3), (NB["y"][0] - 3, NB["y"][1] + 3), (NB["z"][0] - 6, NB["z"][1] + 6))
W0 = man(v0, f0); W1 = man(v1, f1)
W0c, W1c = W0 ^ CLIP, W1 ^ CLIP
FILLM = None if INFO["no_fill"] else bx(FILL["x"], FILL["y"], FILL["z"])
VOID = prism(rec_section(), REC["z0"], REC["roof"]); PKM = bx(PK["x"], PK["y"], PK["z"])
EXP = ((W0c + FILLM) if FILLM is not None else W0c) - VOID - PKM
d_x = ((W1c - EXP).volume(), (EXP - W1c).volume())
gate("G-INTENT-N", d_x[0] < 1e-3 and d_x[1] < 1e-3, "inside the clip new white vs (N12 + fill - receiver - pocket): extra %.2e, missing %.2e mm3 (<= 1e-3)" % d_x)
H = bx((21.75, 22.25), (-0.25, 0.25), (21.75, 22.25)); W1h = W1c - H
ctl("G-INTENT-N K-HOLE", (W1h - EXP).volume() < 1e-3 and (EXP - W1h).volume() < 1e-3, "0.50 cube removed at body (22.0, 0, 22.0): missing %.4f mm3" % (EXP - W1h).volume())


# ---------------- G-FILL-N (receiver walls) ----------------
def wall_reader(W, void, sec, roof, dmax=1.5):
    res = {}; z0, z1 = ROOFZ + 0.01, roof
    for nm, (dx, dy, dz) in {"-X": (-1, 0, 0), "+X": (1, 0, 0), "-Y": (0, -1, 0), "+Y": (0, 1, 0), "+Z": (0, 0, 1)}.items():
        def bad(d):
            g = prism(sec, z0, z1 + d) if dz else M.Manifold.batch_hull([prism(sec, z0, z1), prism(sec, z0, z1).translate([dx * d, dy * d, 0])])
            return (g - W - void).volume() > 1e-4
        lo, hi = 0.0, dmax
        if not bad(hi): res[nm] = dmax; continue
        for _ in range(14):
            mid = 0.5 * (lo + hi); lo, hi = (mid, hi) if not bad(mid) else (lo, mid)
        res[nm] = round(lo, 3)
    return res


RS = rec_section()
wr = wall_reader(W1c, VOID, RS, REC["roof"]); wmin = min(wr.values()); lim = min(wr, key=wr.get)
gate("G-FILL-N", wmin >= 0.45, "receiver wall per side %s (>= 0.45; read capped at 1.5); limiting %s %.3f" % (wr, lim, wmin))
WNF = W0c - VOID - PKM; wnf = wall_reader(WNF, VOID, RS, REC["roof"])
ctl("G-FILL-N old cavity left open", min(wnf.values()) >= 0.45, "N12 raked cavity not filled: walls %s -> min %.3f (N14 witness 0.131)" % (wnf, min(wnf.values())))
dirv = {"-X": (-1, 0), "+X": (1, 0), "-Y": (0, -1), "+Y": (0, 1), "+Z": (0, 0)}[lim]
sh = max(wmin - 0.30, 0.0) if wmin < 1.5 else 1.2
RSo = affinity.translate(RS, dirv[0] * sh, dirv[1] * sh); Vo = prism(RSo, REC["z0"], REC["roof"] + (sh if lim == "+Z" else 0))
Wo = ((W0c + FILLM) if FILLM is not None else W0c) - Vo - PKM; wo = wall_reader(Wo, Vo, RSo, REC["roof"] + (sh if lim == "+Z" else 0))
ctl("G-FILL-N receiver moved %.3f toward %s" % (sh, lim), min(wo.values()) >= 0.45, "walls %s -> min %.3f" % (wo, min(wo.values())))


# ---------------- G-PWALL-N (remnants on the new cut walls) ----------------
CUTB = Polygon(box(PK["x"][0], PK["y"][0], PK["x"][1], PK["y"][1]).exterior).union(Polygon(RS.exterior))
def width_of(S, pc, r=0.225, win=0.05):
    loc = S.intersection(pc.buffer(win)); lo, hi = 0.0, r
    if loc.is_empty: return 9.9
    for _ in range(12):
        mid = 0.5 * (lo + hi); lo, hi = (mid, hi) if not loc.buffer(-mid).is_empty else (lo, mid)
    return 2 * lo
PW_CLOSE = 0.01
def pwall_reader(W, Wref, zs=None, region=None, r=0.225):
    worst = (9.9, "no thinned piece"); npre = 0
    zs = np.arange(PK["z"][0] + 0.025, REC["roof"] - 0.01, 0.05) if zs is None else zs
    for z in zs:
        S = cs_shapely((W ^ bx((20.0, 31.0), (-5.0, 5.0), (z - 0.3, z + 0.3))).slice(float(z))).intersection(box(20.5, -4.9, 30.5, 4.9))
        if S.is_empty: continue
        S = S.buffer(PW_CLOSE, join_style=2).buffer(-PW_CLOSE, join_style=2)   # close zero-width boolean slits (a 0.01 closing; the slicer closes 0.049)
        bnd = (Polygon(box(PK["x"][0], PK["y"][0], PK["x"][1], PK["y"][1]).exterior).exterior if z < ROOFZ else RS.exterior)
        thin = S.difference(S.buffer(-r, join_style=2).buffer(r, join_style=2))
        if region is not None: thin = thin.intersection(region)
        S0 = None
        for pc in getattr(thin, "geoms", [thin]):
            if pc.is_empty or pc.area < 0.005 or pc.distance(bnd) > 0.05: continue
            w = width_of(S, pc)
            if w >= 0.45: continue
            if S0 is None: S0 = cs_shapely((Wref ^ bx((20.0, 31.0), (-5.0, 5.0), (z - 0.3, z + 0.3))).slice(float(z))).intersection(box(20.5, -4.9, 30.5, 4.9))
            w0 = width_of(S0, pc, win=0.30)   # reference window 0.30: a 0.05 window would cap a solid N12 at 0.40 and exempt every new sheet
            if w0 + 0.01 < 0.45 or w0 <= w + 0.01: npre += 1; continue   # N12's own thin feature, not thinned by the cut
            if w < worst[0]: worst = (w, "Z %.3f piece %s area %.3f (N12 there %.3f)" % (z, np.round(pc.bounds, 3).tolist(), pc.area, w0))
    return worst, npre
WREF = (W0c + FILLM) if FILLM is not None else W0c
pw, npre = pwall_reader(W1c, WREF)
gate("G-PWALL-N", pw[0] >= 0.45, "min width of a white piece thinned by the new cuts %.3f at %s (>= 0.45); N12-own thin pieces at the cut wall (unchanged, INFO) %d" % (pw[0], pw[1], npre))
# control: a cut behind the +Y pocket wall leaves a 0.30 (Y) x 1.40 (X) x 1.0 (Z) white sheet on the pocket wall (N12 solid there)
SLC = bx((24.8, 26.2), (PK["y"][1] + 0.30, PK["y"][1] + 1.30), (17.0, 18.0))
emit("INFO G-PWALL-N control: white removed behind the sheet %.4f mm3 (the sheet stands only if > 0)" % (W1c ^ SLC).volume())
pws, _ = pwall_reader(W1c - SLC, WREF, zs=np.arange(17.025, 18.0, 0.05))
ctl("G-PWALL-N planted 0.30 sheet on the +Y pocket wall", pws[0] >= 0.45, "0.30 (Y) x 1.40 (X) x 1.0 (Z) sheet at Y %.2f..%.2f (air cut behind it): min width %.3f at %s" % (PK["y"][1], PK["y"][1] + 0.30, *pws))


# ---------------- G-INSERT-N ----------------
G = RUNG / "stl/body"
LEG = ld(G / "N__white.stl") + (ld(G / "N__alloy.stl") ^ bx((15, 35), (-1.45, 1.45), (-5, 30)))
T, DZ = 12.0, 0.02
def sections(m, zs):
    out = []
    for z in zs:
        s = cs_shapely(m.slice(float(z))); out.append(s)
    return out
def insert_reader(W, leg, roof_cut=None):
    """2D sections every DZ (offset 0.01 off the faces): swept footprint at z = union of leg sections in [z - T, z]"""
    zlo = 0.01; ztop = float(np.array(leg.bounding_box())[5])
    zl = np.round(np.arange(zlo, ztop, DZ), 4); LS = sections(leg, zl)
    zw = np.round(np.arange(12.01, ztop + 0.3, DZ), 4)
    Wr = W ^ bx((15, 33), (-6, 6), (11, 30)); WS = sections(Wr, zw)
    worst_i, worst_air, where_i, where_a = 0.0, 9.9, None, None
    for z, ws in zip(zw, WS):
        if ws.is_empty: continue
        # insertion is +Z (from below): a leg section seated at zz crossed every plane zz - T .. zz, so plane z sees zz in [z, z + T]
        sel = [s for zz, s in zip(zl, LS) if z - 1e-9 <= zz <= z + T + 1e-9 and not s.is_empty]
        if not sel: continue
        fp = unary_union(sel)
        ia = fp.intersection(ws).area
        if ia > worst_i: worst_i, where_i = ia, "Z %.2f %s" % (z, np.round(fp.intersection(ws).bounds, 3).tolist())
        d = fp.distance(ws) if ia < 1e-9 else 0.0
        if d < worst_air: worst_air, where_a = d, "Z %.2f" % z
    seat = (leg ^ W).volume()
    def first_contact(part, dmax=1.0):
        if (part ^ W).volume() > 1e-7: return 0.0
        lo, hi = 0.0, dmax
        if (part.translate([0, 0, hi]) ^ W).volume() < 1e-7: return dmax
        for _ in range(18):
            mid = 0.5 * (lo + hi); lo, hi = (mid, hi) if (part.translate([0, 0, mid]) ^ W).volume() < 1e-7 else (lo, mid)
        return lo
    tip = leg ^ bx((15, 35), (-5, 5), (ROOFZ + 0.02, 40)); sho = leg ^ bx((15, 35), (-5, 5), (LAND - 0.30, ROOFZ + 0.02)) - bx((15, 35), (-5, 5), (ROOFZ + 0.02, 40))
    rest = leg - bx((15, 35), (-5, 5), (LAND - 0.30, 40))
    d_tip, d_sh, d_rest = first_contact(tip), first_contact(sho), first_contact(rest)
    return dict(intr=worst_i, intr_at=where_i, air=worst_air, air_at=where_a, seat=seat, d_tip=d_tip, d_sh=d_sh, d_rest=d_rest)
def insert_ok(r): return r["intr"] < 1e-6 and r["seat"] < 1e-6 and r["air"] >= 0.020 and r["d_tip"] >= 0.250 and r["d_tip"] - r["d_sh"] >= 0.025 and r["d_rest"] >= 0.020
def insert_txt(r): return ("swept %.1f mm at 0 deg, sections every %.2f: max intrusion area %.5f mm2 (%s); min lateral running air %.3f (%s, >= 0.020); seated overlap %.5f mm3; first vertical contact: shoulder land %.3f, tenon tip %.3f (tip gap >= 0.250), lead %.3f (>= 0.025), any other face %.3f (>= 0.020)"
                           % (T, DZ, r["intr"], r["intr_at"], r["air"], r["air_at"], r["seat"], r["d_sh"], r["d_tip"], r["d_tip"] - r["d_sh"], r["d_rest"]))
ir = insert_reader(W1c, LEG)
gate("G-INSERT-N", insert_ok(ir), insert_txt(ir))
LEG180 = LEG.translate([-AXX, -AXY, 0]).rotate([0, 0, 180]).translate([AXX, AXY, 0])
ir2 = insert_reader(W1c, LEG180)
ctl("G-INSERT-N key turned 180 deg", insert_ok(ir2), insert_txt(ir2))
Wlow = W1c + prism(RS, REC["roof"] - 0.40, REC["roof"] + 0.01)
ir3 = insert_reader(Wlow, LEG)
ctl("G-INSERT-N receiver roof lowered 0.40 (tip first)", insert_ok(ir3), insert_txt(ir3))

# ---------------- G-ONE-BODY ----------------
b1c = W1.decompose(); b0c = W0.decompose()
big1 = sum(1 for c in b1c if c.volume() > 1e-3); big0 = sum(1 for c in b0c if c.volume() > 1e-3)
dv = W1.volume() - W0.volume(); dexp = (0 if FILLM is None else (FILLM - W0c).volume()) - ((WREF ^ (VOID + PKM))).volume()
gate("G-ONE-BODY", big1 == big0 == 1 and abs(dv - dexp) < 1e-3, "bodies with volume > 1e-3: N12 %d -> %d (all shells %d -> %d); volume change %.4f (expected fill - cut %.4f)" % (big0, big1, len(b0c), len(b1c), dv, dexp))
json.dump(dict(walls=wr, pwall=pw[0], intent=d_x, local=[ro, ao, rn, an], insert=ir), open(RUN / "nose-gates.json", "w"), indent=1, default=float)
nf = sum(1 for l in LINES if l.startswith("GATE") and " FAIL:" in l); nbk = sum(1 for l in LINES if "CONTROL BROKEN" in l)
emit("SUMMARY P1F nose gates FAIL %d, controls broken %d" % (nf, nbk))
(RUN / "nose-gates.log").write_text("\n".join(LINES) + "\n")
