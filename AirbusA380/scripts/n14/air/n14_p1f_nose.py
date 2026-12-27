"""N14 S2 (N14-lead-ruling §3 + N14-lead-final A7): nose receiver cut in P1F, on the N13 P1F slicer input (n13/air/p1f/s1/fore.3mf,
63a3f276..., the ee27a449 slice input; already carries the B pockets). Derived from n13_p1f_pocket.py (verbatim splice v3).

Body frame (X aft, Y stbd, Z up, mm 1:200); bed = body @ RB + OFF (f139c a0-spec); 3MF local = bed - C (C from n13 p1f run1 pocket-info).
Order (A7.2): (1) fill the N12 socket solid: box X 26.25-29.2, Y +-2.0, Z 19.88-24.95 (white);
  (2) receiver: rounded rect 2.66 (X) x 3.66 (Y) r 0.25 (tube 2.56 x 3.56 r 0.20 + 0.05 radial), axis X 24.85 Y 0, from the bay up to
      the flat bridged roof Z 27.50 (spigot top datum); 3 axial crush ribs 0.30 wide x 0.11 proud (0.06 interference) kept in the
      bands Z 19.88-21.0 and 26.4-27.5: -X face at Y 0, +Y and -Y faces at X 24.85;
  (3) inverted-V (A7.3): cut only within the tube prism + 0.30 (3.16 x 4.16) from Z 14.0 to the bay roof 19.88;
  (4) settings parts: NSOCK collar (100 % infill modifier) retargeted to the receiver + 1.0 collar, Z 19.77-28.5; Blocker-N retargeted to
      the receiver void bbox + 0.20 (no support on the receiver roof); Blocker-NBAY trimmed to exclude the tube + 0.52 above the bay roof
      (the bay below stays blocked).
Locality: every N13 triangle outside the nose box X 21.5-30.5, Y +-4.6, Z 12.0-28.6 is kept verbatim (splice v3).
usage: n14_p1f_nose.py OUTDIR [--no-fill] [--offset-void dx,dy,dz] [--no-write3mf]   (controls write nothing unless asked)
"""
import sys, re, json, zipfile, hashlib, numpy as np, trimesh, manifold3d as M, shapely
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from pathlib import Path

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC = RR / "n13/air/p1f/s1"
A = sys.argv
OUT = Path(A[1]); OUT.mkdir(parents=True, exist_ok=True)
NOFILL = "--no-fill" in A
PLANT_BUMP = None
OFFV = np.array([float(q) for q in A[A.index("--offset-void") + 1].split(",")]) if "--offset-void" in A else np.zeros(3)
spec = json.load(open(RR / "n10/air/a2/b15/f139c/a0-spec.json"))["place"]["fore"]
RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"])
C = np.array(json.load(open(RR / "n13/air/p1f/run1/pocket-info.json"))["C"])
AXX, AXY = 24.85, 0.0
REC = dict(w=2.66, d=3.66, r=0.25, roof=27.50, z0=14.0, rib_w=0.30, rib_h=0.11, bands=((19.88, 21.0), (26.4, 27.5)))
TUBE = dict(w=2.56, d=3.56, r=0.20)
FILL = dict(x=(26.25, 29.2), y=(-2.0, 2.0), z=(19.88, 24.95))
VCUT = dict(m=0.30, z=(14.0, 19.88))
ROOFZ = 19.88
NOSEBOX = dict(x=(21.5, 30.5), y=(-4.6, 4.6), z=(12.0, 28.6))
LINES = []
def emit(s): LINES.append(s); print(s, flush=True)
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


def body_to_local(p): return np.asarray(p) @ RB + OFF - C
def local_to_body(q): return (np.asarray(q) + C - OFF) @ RB.T
MT = np.c_[RB.T, OFF - C]


def in_box(P, hand=None):
    P = np.atleast_2d(P); b = NOSEBOX
    return (P[:, 0] >= b["x"][0]) & (P[:, 0] <= b["x"][1]) & (P[:, 1] >= b["y"][0]) & (P[:, 1] <= b["y"][1]) & (P[:, 2] >= b["z"][0]) & (P[:, 2] <= b["z"][1])


def prism(poly, z0, z1):
    poly = orient(poly.buffer(0), 1.0)
    return M.Manifold.extrude(M.CrossSection([list(map(tuple, np.asarray(poly.exterior.coords)[:-1]))]), z1 - z0).translate([0, 0, z0])


def rr(w, d, r, cx=AXX, cy=AXY):
    return box(cx - w / 2 + r, cy - d / 2 + r, cx + w / 2 - r, cy + d / 2 - r).buffer(r, quad_segs=16)


def bx(x, y, z): return M.Manifold.cube([x[1] - x[0], y[1] - y[0], z[1] - z[0]]).translate([x[0], y[0], z[0]])


PRE = 0.30   # rib lead-in: none; ribs are flush with the bay roof (the tube cap top edge carries the r 0.20 corner)


def receiver(off=np.zeros(3)):
    v = prism(rr(REC["w"], REC["d"], REC["r"]), REC["z0"], REC["roof"])
    hw, hd, h, t = REC["w"] / 2, REC["d"] / 2, REC["rib_h"], REC["rib_w"]
    ribs = None
    for z0, z1 in REC["bands"]:
        for r_ in (bx((AXX - hw - 0.01, AXX - hw + h), (AXY - t / 2, AXY + t / 2), (z0, z1)),
                   bx((AXX - t / 2, AXX + t / 2), (AXY + hd - h, AXY + hd + 0.01), (z0, z1)),
                   bx((AXX - t / 2, AXX + t / 2), (AXY - hd - 0.01, AXY - hd + h), (z0, z1))):
            ribs = r_ if ribs is None else ribs + r_
    vcut = prism(rr(TUBE["w"] + 2 * VCUT["m"], TUBE["d"] + 2 * VCUT["m"], TUBE["r"] + VCUT["m"]), VCUT["z"][0], VCUT["z"][1])
    return (v - ribs).translate(list(off)), vcut.translate(list(off)), ribs.translate(list(off))


def splice(v, f, rt, nb, name, vt=None):
    """Locality by construction: N13 triangles stay verbatim except whole connected change patches that touch a ruled box
    (body frame). Patches manifold re-triangulates elsewhere (N13 nose, X 22-29) revert to N13 text. Accepted patch
    vertices outside the boxes are counted and left for G-LOCAL-CAD to judge (never hidden). Proof: edge parity equals N13's plus the patch, the spliced mesh is a manifold with the boolean's volume
    and body count."""
    txt = np.array(["%.6f %.6f %.6f" % tuple(q) for q in v]) if vt is None else vt   # N14: the source's own vertex texts (N13 has repr texts)
    otri = txt[f]                                                   # (n,3) texts, N13 order and orientation
    # exact float -> N13 text for untouched vertices; new vertices get shortest round-trip repr (injective, no 1e-6 merges)
    o2t = {tuple(q): t for q, t in zip(np.asarray(v, np.float64).tolist(), txt)}
    rtx = np.array([o2t.get(tuple(q)) or "%r %r %r" % tuple(q) for q in rt.reshape(-1, 3).tolist()]).reshape(-1, 3)
    def key(t): return ["|".join(sorted(r)) for r in t]
    ok_, rk_ = key(otri), key(rtx); so, sr = set(ok_), set(rk_)
    def inbox(t):
        P = np.array([[float(x) for x in c.split()] for c in t.reshape(-1)]); P = local_to_body(P)
        return (in_box(P)).reshape(-1, 3).all(1)
    rem = np.array([k not in sr for k in ok_]); add = np.array([k not in so for k in rk_])
    # whole connected change patches (removed N13 + added triangles joined by shared vertex text): a patch is accepted if any
    # vertex lies in a ruled box (K-BUMP2 control: or within 2.0 of the bump site); every other patch reverts to N13 verbatim
    ri, ai = np.nonzero(rem)[0], np.nonzero(add)[0]
    T = np.concatenate([otri[ri], rtx[ai]]); par = {}
    def fd(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a_, b_, d_ in T: ra = fd(a_); par[fd(b_)] = ra; par[fd(d_)] = ra
    root = np.array([fd(t[0]) for t in T]) if len(T) else np.array([])
    uv = np.unique(T.reshape(-1)) if len(T) else np.array([])
    P = local_to_body(np.array([[float(x) for x in c.split()] for c in uv])) if len(uv) else np.zeros((0, 3))
    near = in_box(P)
    if PLANT_BUMP is not None: near |= np.linalg.norm(P - PLANT_BUMP, axis=1) < 2.0
    acc = {fd(t) for t, n_ in zip(uv, near) if n_}
    keep = np.array([r_ in acc for r_ in root], bool)
    rem_in = np.zeros(len(otri), bool); add_in = np.zeros(len(rtx), bool)
    rem_in[ri] = keep[:len(ri)]; add_in[ai] = keep[len(ri):]
    _ov = np.array([fd(t) in acc and not n_ for t, n_ in zip(uv, near)], bool) if len(uv) else np.zeros(0, bool)
    if _ov.any(): print("  accepted-outside vertices body bbox", np.round(P[_ov].min(0), 3).tolist(), np.round(P[_ov].max(0), 3).tolist())
    print("part %s patches: %d changed patches, %d accepted; accepted vertices outside the boxes %d"
          % (name, len(set(root.tolist())) if len(T) else 0, len(acc), int(sum(1 for t, n_ in zip(uv, near) if fd(t) in acc and not n_))))
    fin = np.concatenate([otri[~rem_in], rtx[add_in]])
    print("part %s splice: N13 %d tris; boolean changed %d removed / %d added; in-box patch %d removed / %d added; far changes reverted %d / %d"
          % (name, len(otri), rem.sum(), add.sum(), rem_in.sum(), add_in.sum(), rem.sum() - rem_in.sum(), add.sum() - add_in.sum()))
    # closure proof
    from collections import Counter
    def odd(t):
        c = Counter()
        for a, b, d in t:
            for e in ((a, b), (b, d), (d, a)): c[e] += 1; c[(e[1], e[0])] -= 1
        return sum(1 for k, n in c.items() if n != 0)
    o0, o1 = odd(otri), odd(fin)
    if o1 != o0:   # dump the unpaired edges for diagnosis
        c = Counter()
        for a_, b_, d_ in fin:
            for e in ((a_, b_), (b_, d_), (d_, a_)): c[e] += 1; c[(e[1], e[0])] -= 1
        bad = [k for k, n in c.items() if n > 0][:40]
        for e in bad[:12]:
            P2 = local_to_body(np.array([[float(x) for x in t.split()] for t in e]))
            print("  unpaired edge body", np.round(P2, 4).tolist(), "in box", bool(in_box(P2).all()))
    uv, inv = np.unique(fin.reshape(-1), return_inverse=True)
    P = np.array([[float(x) for x in c.split()] for c in uv])
    ms = M.Manifold(M.Mesh64(vert_properties=P, tri_verts=inv.reshape(-1, 3).astype(np.uint64)))
    st = ms.status(); dv = abs(ms.volume() - nb.volume()) if st == M.Error.NoError else float("nan")
    nbod = len(ms.decompose()) if st == M.Error.NoError else -1
    # body count is compared like for like: N13 built the same way (shared-text vertices), not the boolean's raw-index count
    uv0, inv0 = np.unique(otri.reshape(-1), return_inverse=True)
    m0 = M.Manifold(M.Mesh64(vert_properties=np.array([[float(x) for x in c.split()] for c in uv0]), tri_verts=inv0.reshape(-1, 3).astype(np.uint64)))
    nbod0 = len(m0.decompose())
    nvol0 = sum(1 for c in m0.decompose() if abs(c.volume()) > 1e-6); nvol1 = sum(1 for c in ms.decompose() if abs(c.volume()) > 1e-6) if st == M.Error.NoError else -1
    print("part %s bodies with |vol| > 1e-6: N13 %d -> spliced %d (zero-volume sliver bodies %d -> %d)" % (name, nvol0, nvol1, nbod0 - nvol0, nbod - nvol1))
    print("part %s splice proof: unpaired directed edges N13 %d -> %d; manifold %s; |vol - boolean| %.2e; bodies (shared-text vertices) N13 %d -> spliced %d (boolean raw-index count %d, INFO)"
          % (name, o0, o1, st, dv, nbod0, nbod, len(nb.decompose())))
    assert o1 == o0 and st == M.Error.NoError and dv < 1e-6 and nvol1 == nvol0, "splice not closed"
    INFO.setdefault("splice", {})[name] = dict(bodies_text_n12=nbod0, bodies_text_spliced=nbod, removed_in=int(rem_in.sum()), added_in=int(add_in.sum()),
                                               reverted_removed=int(rem.sum() - rem_in.sum()), reverted_added=int(add.sum() - add_in.sum()))
    return fin


def mesh_xml(tri, local=False):
    if tri.dtype.kind == "U":   # spliced text triangles: write the exact texts, keep every triangle
        uv, inv = np.unique(tri.reshape(-1), return_inverse=True); f = inv.reshape(-1, 3)
        vs = "".join('     <vertex x="%s" y="%s" z="%s"/>\n' % tuple(q.split()) for q in uv)
        fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in f)
        return "    <vertices>\n%s    </vertices>\n    <triangles>\n%s    </triangles>\n" % (vs, fs), len(f)
    loc = tri.reshape(-1, 3) if local else body_to_local(tri.reshape(-1, 3))
    v, inv = np.unique(loc.round(6), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3); f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    vs = "".join('     <vertex x="%.6f" y="%.6f" z="%.6f"/>\n' % tuple(q) for q in v)
    fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in f)
    return "    <vertices>\n%s    </vertices>\n    <triangles>\n%s    </triangles>\n" % (vs, fs), len(f)



def tri_of(m):
    mm = m.to_mesh64(); return np.asarray(mm.vert_properties)[:, :3][np.asarray(mm.tri_verts)]


def man_of(v, f): return M.Manifold(M.Mesh64(vert_properties=np.asarray(v, np.float64), tri_verts=np.asarray(f, np.uint64)))


# ---------- amend1 M1: delete thin remnant pieces (< 0.45) on the V-cut wall, |Y| <= 2.60, X 24.6-27.0, Z 16.9-19.88 ----------
M1 = dict(x=(24.6, 27.0), y=2.60, z=(16.9, ROOFZ), r=0.225, dz=0.025, grow=0.02, fill_y=2.53)
MTI = np.c_[RB, (C - OFF) @ RB.T]
VCP = rr(TUBE["w"] + 2 * VCUT["m"], TUBE["d"] + 2 * VCUT["m"], TUBE["r"] + VCUT["m"])
M1WIN = box(M1["x"][0], -M1["y"], M1["x"][1], M1["y"])
def cs_shapely(cs):
    g = Polygon()
    for comp in cs.decompose():
        q = Polygon()
        for r_ in comp.to_polygons(): q = q.symmetric_difference(Polygon(r_).buffer(0))
        g = g.union(q)
    return g
def m1_pieces(Wb, z):
    S = cs_shapely(Wb.slice(float(z)))
    if S.is_empty: return []
    thin = S.difference(S.buffer(-M1["r"], join_style=2).buffer(M1["r"], join_style=2))
    out = []
    for pc in getattr(thin, "geoms", [thin]):
        if pc.is_empty or pc.area < 1e-6: continue
        if pc.distance(VCP.exterior) > 0.02 or not pc.intersects(M1WIN): continue
        out.append(pc)
    return out
def m1_remove(nb):
    """nb: white after fill+cut (3MF local). Returns (nb2, removal solid body frame or None, info)."""
    Wb = nb.transform(MTI) ^ bx((M1["x"][0] - 0.6, M1["x"][1] + 0.6), (-M1["y"] - 0.6, M1["y"] + 0.6), (M1["z"][0] - 0.1, M1["z"][1] + 0.1))
    zs = np.round(np.arange(M1["z"][0], M1["z"][1] + 1e-9, M1["dz"]), 4)
    P = [m1_pieces(Wb, z) for z in zs]
    slabs, pinfo = [], []
    for i, z in enumerate(zs):
        g = shapely.union_all([pc for j in (i - 1, i, i + 1) if 0 <= j < len(zs) for pc in P[j]]) if any(P[j] for j in (i - 1, i, i + 1) if 0 <= j < len(zs)) else None
        if g is None or g.is_empty: continue
        g = g.buffer(M1["grow"], join_style=2).intersection(M1WIN)
        z0, z1 = max(M1["z"][0], z - M1["dz"] / 2 - 1e-4), min(M1["z"][1], z + M1["dz"] / 2 + 1e-4)
        for q in getattr(g, "geoms", [g]):
            if q.area > 1e-6 and q.geom_type == "Polygon": slabs.append(prism(q, z0, z1))
        for pc in P[i]: pinfo.append((float(z), np.round(pc.bounds, 3).tolist(), round(pc.area, 4)))
    if not slabs: return nb, None, dict(pieces=0)
    REMb = M.Manifold.batch_boolean(slabs, M.OpType.Add)
    nb2 = nb - REMb.transform(MT)
    Wb2 = nb2.transform(MTI) ^ bx((M1["x"][0] - 0.6, M1["x"][1] + 0.6), (-M1["y"] - 0.6, M1["y"] + 0.6), (M1["z"][0] - 0.1, M1["z"][1] + 0.1))
    left = [(float(z), pc) for z in zs for pc in m1_pieces(Wb2, z) if pc.area > 0.005]
    return nb2, REMb, dict(pieces=len(pinfo), slabs=len(slabs), removed_vol=(nb - nb2).volume(), removal_bbox=np.round(REMb.bounding_box(), 4).tolist(),
                           first=pinfo[:3], worst_area=max(a for _, _, a in pinfo), left_after=[(z, np.round(pc.bounds, 3).tolist(), round(pc.area, 4)) for z, pc in left][:10], n_left=len(left))


zin = zipfile.ZipFile(SRC / "fore.3mf")
OBJ = zin.read("3D/Objects/object_1.model").decode()
blocks = {int(m.group(1)): (m.start(), m.end()) for m in re.finditer(r'  <object id="(\d+)"[^>]*>.*?</object>\n', OBJ, re.S)}
VRE = re.compile(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"/>')
TRE = re.compile(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"/>')
CFG = zin.read("Metadata/model_settings.config").decode()
PNAME = {int(a): b for a, b in re.findall(r'<part id="(\d+)" subtype="\w+">\s*<metadata key="name" value="([^"]*)"', CFG)}
PID = {v: k for k, v in PNAME.items()}
emit("INPUT %s sha256 %s; parts %s" % (SRC / "fore.3mf", sha(SRC / "fore.3mf"), PNAME))


def mesh_of(oid):
    s, e = blocks[oid]; b = OBJ[s:e]
    vs = VRE.findall(b)
    return np.array(vs, np.float64), np.array(TRE.findall(b), np.int64), np.array([" ".join(q) for q in vs])


VOID, VC, RIBS = receiver(OFFV)
FILLM = bx(FILL["x"], FILL["y"], FILL["z"])
CUT = VOID + VC
cb = np.array(CUT.bounding_box()); fb = np.array(FILLM.bounding_box())
emit("RECEIVER void vol %.4f (ribs %.4f kept) bounds %s; V-cut prism vol %.4f; fill %s vol %.4f; offset %s; fill %s"
     % (VOID.volume(), RIBS.volume(), np.round(VOID.bounding_box(), 3).tolist(), VC.volume(), np.round(fb, 3).tolist(), FILLM.volume(),
        OFFV.tolist(), not NOFILL))
assert in_box(np.r_[cb[:3], cb[3:]].reshape(2, 3)).all() and in_box(np.r_[fb[:3], fb[3:]].reshape(2, 3)).all(), "STOP: change outside the nose box"
INFO = dict(src=str(SRC / "fore.3mf"), src_sha256=sha(SRC / "fore.3mf"), C=C.tolist(), rec=REC, tube=TUBE, fill=FILL, vcut=VCUT, nosebox=NOSEBOX,
            no_fill=NOFILL, offset_void=OFFV.tolist())
new_parts, MAN = {}, {}
for oid, name in ((1, "white"), (2, "charcoal"), (3, "alloy")):
    v, f, vt = mesh_of(oid)
    mb = man_of(v, f)
    if mb.status() != M.Error.NoError: raise SystemExit("part %d not manifold: %s" % (oid, mb.status()))
    add = FILLM.transform(MT) if (oid == 1 and not NOFILL) else None
    hit = (mb ^ CUT.transform(MT)).volume()
    if oid != 1:
        fo = (mb ^ FILLM.transform(MT)).volume()
        emit("part %s: cut overlap %.6f, fill overlap %.6f" % (name, hit, fo)); assert fo < 1e-9
        if hit < 1e-9: MAN[name] = (mb, mb); continue
    nb = (mb + add if add is not None else mb) - CUT.transform(MT)
    if oid == 1 and "--no-m1" not in A:
        REMB, INFO["m1"] = None, []
        for _pass in range(3):   # same M1 rule repeated until no thin piece touches the cut wall (slab-step residue)
            nb, rb_, m1i = m1_remove(nb); INFO["m1"].append(m1i)
            emit("M1 remnant removal pass %d: %s" % (_pass + 1, json.dumps(m1i, default=float)))
            if rb_ is not None:
                REMB = rb_ if REMB is None else REMB + rb_
            if not m1i.get("n_left"): break
        if REMB is not None:
            trimesh.Trimesh(*(lambda t: (t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3)))(tri_of(REMB))).export(OUT / "void-m1.stl")
        if m1i.get("n_left"): emit("M1 STOP: %d thin pieces left after removal (fallback fill needed)" % m1i["n_left"])
    MAN[name] = (mb, nb)
    new_parts[oid] = splice(v, f, tri_of(nb), nb, name, vt)
    INFO.setdefault("parts", {})[name] = dict(vol_before=mb.volume(), vol_after=nb.volume(), genus_before=mb.genus(), genus_after=nb.genus())
    emit("part %s: vol %.4f -> %.4f (fill %+.4f, cut+M1 %.4f), genus %d -> %d" % (name, mb.volume(), nb.volume(), 0 if add is None else (add - mb).volume(),
         ((mb + add if add is not None else mb) - nb).volume(), mb.genus(), nb.genus()))

# ---------- settings parts (body-frame boxes / prisms, written in 3MF local) ----------
SET = {}
rb = np.array(VOID.bounding_box())
SET[PID["Blocker-N"]] = bx((rb[0] - 0.2, rb[3] + 0.2), (rb[1] - 0.2, rb[4] + 0.2), (ROOFZ - 0.2, rb[5] + 0.2))
nbv, nbf, _ = mesh_of(PID["Blocker-NBAY"]); nbb = local_to_body(nbv); lo, hi = nbb.min(0), nbb.max(0)
SET[PID["Blocker-NBAY"]] = bx((lo[0], hi[0]), (lo[1], hi[1]), (lo[2], hi[2])) - prism(rr(TUBE["w"] + 1.04, TUBE["d"] + 1.04, TUBE["r"] + 0.52), ROOFZ, hi[2] + 1)
SET[PID["NSOCK-solid-collar"]] = prism(rr(REC["w"] + 2.0, REC["d"] + 2.0, REC["r"] + 1.0), 19.77, 28.5)
for k, m in SET.items():
    emit("SETTINGS part %d %s -> bbox %s vol %.3f" % (k, PNAME[k], np.round(m.bounding_box(), 3).tolist(), m.volume()))
INFO["settings"] = {PNAME[k]: np.round(m.bounding_box(), 4).tolist() for k, m in SET.items()}

rep = dict(new_parts); rep.update({k: tri_of(m.transform(MT)) for k, m in SET.items()})
LOCAL = set(SET)
out_obj, last, nfaces = [], 0, {}
for oid in sorted(blocks):
    s, e = blocks[oid]
    if oid not in rep: continue
    b = OBJ[s:e]; ms = b.index("    <vertices>\n"); me = b.index("    </triangles>\n") + len("    </triangles>\n")
    xml, nf = mesh_xml(rep[oid], local=True); nfaces[oid] = nf
    out_obj += [OBJ[last:s], b[:ms], xml, b[me:]]; last = e
out_obj.append(OBJ[last:]); NEWOBJ = "".join(out_obj)
cfg = CFG
for oid, nf in nfaces.items():
    cfg = re.sub(r'(<part id="%d" subtype="[^"]+">.*?<mesh_stat face_count=")\d+' % oid, lambda m: m.group(1) + str(nf), cfg, count=1, flags=re.S)
INFO["nfaces"] = nfaces
trimesh.Trimesh(*(lambda t: (t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3)))(tri_of(VOID))).export(OUT / "void-receiver.stl")
trimesh.Trimesh(*(lambda t: (t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3)))(tri_of(VC))).export(OUT / "void-vcut.stl")
trimesh.Trimesh(*(lambda t: (t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3)))(tri_of(RIBS))).export(OUT / "ribs.stl")
# the spliced white as a manifold (text vertices) in the body frame, for the gates
def tman(t):
    uv, inv = np.unique(t.reshape(-1), return_inverse=True)
    P = local_to_body(np.array([[float(x) for x in c.split()] for c in uv]))
    return M.Manifold(M.Mesh64(vert_properties=P, tri_verts=inv.reshape(-1, 3).astype(np.uint64)))
W1 = tman(new_parts[1]); W1.to_mesh()
NB = NOSEBOX; CLIP = bx((NB["x"][0] - 3, NB["x"][1] + 3), (NB["y"][0] - 3, NB["y"][1] + 3), (NB["z"][0] - 6, NB["z"][1] + 6))
WC = W1 ^ CLIP
wm = WC.to_mesh64(); trimesh.Trimesh(np.asarray(wm.vert_properties)[:, :3], np.asarray(wm.tri_verts)).export(OUT / "white-nose-clip.stl")
json.dump(dict(W_vol=W1.volume()), open(OUT / "white-vol.json", "w"))
if "--no-write3mf" not in A:
    with zipfile.ZipFile(OUT / "fore.3mf", "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            data = NEWOBJ.encode() if it.filename == "3D/Objects/object_1.model" else (cfg.encode() if it.filename == "Metadata/model_settings.config" else zin.read(it.filename))
            zo.writestr(it.filename, data)
    INFO["fore3mf_sha256"] = sha(OUT / "fore.3mf")
    t = new_parts[1]; t = local_to_body(np.array([[float(x) for x in c.split()] for c in t.reshape(-1)]))
    trimesh.Trimesh(t, np.arange(len(t)).reshape(-1, 3)).export(OUT / "fore-body-1.stl")
json.dump(INFO, open(OUT / "nose-info.json", "w"), indent=1, default=float)
(OUT / "build.log").write_text("\n".join(LINES) + "\n")
print("WROTE", OUT)
