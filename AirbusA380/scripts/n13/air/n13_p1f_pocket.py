"""N13 A2: cut the BR/BL body-gear receiver pockets into P1F (fore body) from handoff-B.json.

Patches the exact N12/kit-b18 P1F slicer input (n10/air/a2/b15/f139c/fore.3mf): only the white body mesh (part 1, and the
charcoal/alloy parts if the void reaches them) and the BR/BL support blockers (parts 8/9) are replaced; every other byte of
3D/Objects/object_1.model, model_settings.config and project_settings.config is copied verbatim.

usage: n13_p1f_pocket.py HANDOFF.json OUTDIR [--plant-hole BR|BL] [--plant-bump x,y,z] [--no-write3mf]
  --plant-hole H : CONTROL (A2 locality): 0.50 x 0.50 through-hole in the outer skin inside H's box, outside the swept void
  --plant-bump P : CONTROL K-BUMP2 (CAD): +0.20 bump, r 1.2, on the skin nearest P (body frame), outside both boxes
Frames: body (X aft, Y stbd, Z up, mm 1:200); bed = body @ RB + off (a0-spec place.fore); 3MF local = bed - C.

handoff schema (per hand "BR"/"BL" under "pocket"; body frame):
  section_xy : closed polygon of the pocket section at the socket axis (body X,Y), already including the A2 0.10/side offset
  axis_point : [x,y,z] on the socket axis;  axis_dir : unit vector (default [0,0,1])
  z_mouth    : start of the cut (below the skin; default box z0)      roof_z : chamber roof incl. the 0.15 tip (body Z)
  roof       : "flat" (bridge) | "gable45" (45 deg self-closing above roof_z along the long axis)   [default flat]
  key_xy     : polygon of the 0.60 x 0.60 key (material kept inside the section)        [required]
  box        : ignored for the gate: the amend2 B2.5 ruled box (X +-4.5, Y +-2.5, Z 7.0-20.5 about X 184.875, Y +-13.160) is used
  stages     : prism | loft (45-deg flares) | gable;  or pocket_stl : the hand-off pocket solid (body frame)
  --z2 : amend2 Z2 fallback (flat bridged roof);  --offset-void HAND:dx,dy,dz : wall-gate control
"""
import sys, os, re, json, zipfile, hashlib, numpy as np, trimesh, manifold3d as M
from shapely.geometry import Polygon, Point
from pathlib import Path

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC = RR / "n10/air/a2/b15/f139c"
A = sys.argv
HO, OUT = Path(A[1]), Path(A[2]); OUT.mkdir(parents=True, exist_ok=True)
PLANT_HOLE = A[A.index("--plant-hole") + 1] if "--plant-hole" in A else None
PLANT_BUMP = np.array([float(v) for v in A[A.index("--plant-bump") + 1].split(",")]) if "--plant-bump" in A else None
spec = json.load(open(SRC / "a0-spec.json"))["place"]["fore"]
RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"])
H = json.load(open(HO))
POCK = H["pocket"]
for k in ("BR", "BL"): assert k in POCK, "handoff lacks pocket[%s] (negative hand-off)" % k
# amend2 B2.5 ruled locality box per B hand (replaces A2 +-3.6 / Z 7-16): centred on the leg axis, X +-4.5, Y +-2.5, Z 7.0-20.5
RULED_BOX = {"BR": dict(c=[184.875, 13.160], u=[1.0, 0.0], half_u=4.5, half_v=2.5, z=[7.0, 20.5]),
             "BL": dict(c=[184.875, -13.160], u=[1.0, 0.0], half_u=4.5, half_v=2.5, z=[7.0, 20.5])}
for k in ("BR", "BL"):
    hb = POCK[k].get("box")
    if hb is not None:
        hc = hb.get("c", POCK[k].get("axis_point", [0, 0])[:2])
        same = np.allclose(hc, RULED_BOX[k]["c"], atol=1e-3) and abs(hb.get("half_u", 0) - 4.5) < 1e-6 and abs(hb.get("half_v", 0) - 2.5) < 1e-6 \
            and np.allclose(hb.get("z", [0, 0]), [7.0, 20.5])
        print("handoff box %s %s the ruled amend2 box (the ruled box is used)" % (k, "==" if same else "DIFFERS from"))
    POCK[k]["box"] = RULED_BOX[k]
Z2 = "--z2" in A   # amend2 B3 Z2 fallback: drop every gable stage -> flat bridged roof at the eaves
OFFS = {}          # wall-gate control: --offset-void HAND:dx,dy,dz (pocket moved 0.10 toward its nearest neighbour)
if "--offset-void" in A:
    h_, d_ = A[A.index("--offset-void") + 1].split(":"); OFFS[h_] = [float(q) for q in d_.split(",")]


def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ---------- read the 3MF meshes verbatim ----------
zin = zipfile.ZipFile(SRC / "fore.3mf")
OBJ = zin.read("3D/Objects/object_1.model").decode()
blocks = {int(m.group(1)): (m.start(), m.end()) for m in re.finditer(r'  <object id="(\d+)"[^>]*>.*?</object>\n', OBJ, re.S)}
VRE = re.compile(r'<vertex x="([-0-9.e]+)" y="([-0-9.e]+)" z="([-0-9.e]+)"/>')
TRE = re.compile(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"/>')


def mesh_of(oid):
    s, e = blocks[oid]; b = OBJ[s:e]
    v = np.array(VRE.findall(b), np.float64); f = np.array(TRE.findall(b), np.int64)
    return v, f


VW, FW = mesh_of(1)
# 3MF local = bed - C: C from the exported body STL (same parts[1] array) -> exact up to the %.6f rounding
stl1 = trimesh.load(SRC / "fore-body-1.stl", process=False)
bedmin = (np.asarray(stl1.vertices) @ RB + OFF).min(0)
C = bedmin - VW.min(0)
print("3MF local offset C =", np.round(C, 6), "(object origin)")
def body_to_local(p): return np.asarray(p) @ RB + OFF - C
def local_to_body(q): return (np.asarray(q) + C - OFF) @ RB.T


# ---------- build the swept void per hand (body frame) ----------
def prism(poly, z0, z1, axis_pt, axis_dir):
    """extrude a body-XY polygon from z0 to z1 along axis_dir (sheared prism about axis_pt)"""
    from shapely.geometry.polygon import orient
    poly = orient(Polygon(poly).buffer(0), 1.0)   # CCW for manifold
    cs = M.CrossSection([list(map(tuple, np.asarray(poly.exterior.coords)[:-1]))])
    assert cs.area() > 1e-6, "empty cross-section" 
    m = M.Manifold.extrude(cs, z1 - z0).translate([0, 0, z0])
    d = np.asarray(axis_dir, float); d = d / d[2]
    if abs(d[0]) > 1e-9 or abs(d[1]) > 1e-9:   # shear about the axis point (z)
        zp = axis_pt[2]
        m = m.warp(lambda v: [v[0] + d[0] * (v[2] - zp), v[1] + d[1] * (v[2] - zp), v[2]])
    return m


def slab(poly, z, ap, ad, t=1e-3):
    return prism(poly, z - t, z + t, ap, ad)


def void_of(hand):
    """stages (union, body frame, all sheared along axis_dir):
      {"type":"prism","section_xy":P,"z0":a,"z1":b}
      {"type":"loft","lo":{"section_xy":P,"z":a},"hi":{"section_xy":Q,"z":b}}      (convex hull: 45 deg flares)
      {"type":"gable","section_xy":P,"z_eaves":a,"ridge_z":b,"ridge_u":[ux,uy]}    (hull of the eaves slab and the ridge segment)
    legacy: section_xy + z_mouth + roof_z (+ roof flat|gable45) -> one prism (+ gable).  key_xy (+ key_z [a,b]) is material kept."""
    p = POCK[hand]; bx = p["box"]
    ap = p["axis_point"]; ad = p.get("axis_dir", [0, 0, 1])
    if "pocket_stl" in p:   # amend2 hand-off "pocket solid" (body frame, closed): used verbatim
        t = trimesh.load(p["pocket_stl"]); t.merge_vertices(); assert t.is_volume, "pocket_stl not a closed volume"
        v = M.Manifold(M.Mesh64(vert_properties=np.asarray(t.vertices, np.float64), tri_verts=np.asarray(t.faces, np.uint64)))
        sec = Polygon(p["section_xy"]) if "section_xy" in p else Polygon()
        key = Polygon(p["key_xy"]) if "key_xy" in p else Polygon()
        return v, sec, sec, key
    st = p.get("stages")
    if Z2: st = [g for g in st if g["type"] != "gable"]
    if st is None:
        st = [dict(type="prism", section_xy=p["section_xy"], z0=p.get("z_mouth", bx["z"][0]), z1=p["roof_z"])]
        if p.get("roof", "flat") == "gable45":
            sec = Polygon(p["section_xy"]); u = np.array(bx["u"], float); u /= np.linalg.norm(u); w = np.array([-u[1], u[0]])
            cxy = np.array(sec.centroid.coords[0]); hv = max(abs((np.array(q) - cxy) @ w) for q in sec.exterior.coords)
            st.append(dict(type="gable", section_xy=p["section_xy"], z_eaves=p["roof_z"], ridge_z=p["roof_z"] + hv, ridge_u=list(u)))
    v = None; secs = []
    for g in st:
        if g["type"] == "prism":
            m = prism(g["section_xy"], g["z0"], g["z1"], ap, ad); secs.append(Polygon(g["section_xy"]))
        elif g["type"] == "loft":
            m = M.Manifold.batch_hull([slab(g["lo"]["section_xy"], g["lo"]["z"], ap, ad), slab(g["hi"]["section_xy"], g["hi"]["z"], ap, ad)])
            secs += [Polygon(g["lo"]["section_xy"]), Polygon(g["hi"]["section_xy"])]
        elif g["type"] == "gable":
            sec = Polygon(g["section_xy"]); u = np.array(g["ridge_u"], float); u /= np.linalg.norm(u); w = np.array([-u[1], u[0]])
            cxy = np.array(sec.centroid.coords[0]); pts = np.array(sec.exterior.coords)
            hv = max(abs((pts - cxy) @ w)); su = (pts - cxy) @ u; rise = g["ridge_z"] - g["z_eaves"]
            r0, r1 = su.min() + rise, su.max() - rise    # hip ends at 45 deg when rise == hv
            if r1 < r0: r0 = r1 = (su.min() + su.max()) / 2
            ridge = [list(cxy + r0 * u) + [g["ridge_z"]], list(cxy + r1 * u) + [g["ridge_z"]]]
            dd = np.asarray(ad, float) / ad[2]
            ridge = [[q[0] + dd[0] * (q[2] - ap[2]), q[1] + dd[1] * (q[2] - ap[2]), q[2]] for q in ridge]
            sv = np.asarray(slab(g["section_xy"], g["z_eaves"], ap, ad).to_mesh().vert_properties)[:, :3]
            m = M.Manifold.hull_points(np.vstack([sv, np.array(ridge)]))
            secs.append(sec)
        else:
            raise SystemExit("unknown stage type %s" % g["type"])
        v = m if v is None else v + m
    if "key_xy" in p:
        key = Polygon(p["key_xy"]).buffer(0)
        assert key.area > 0.30, "key area %.3f (0.60 x 0.60 required)" % key.area
        kz = p.get("key_z", [v.bounding_box()[2] - 0.1, v.bounding_box()[5] + 0.1])
        v = v - prism(p["key_xy"], kz[0], kz[1], ap, ad)
    else:
        key = Polygon(); print("WARN %s: no key_xy in the hand-off (A2 key) -> recorded as a deviation" % hand)
    sec = secs[0]
    for q in secs[1:]: sec = sec.union(q)
    return v, sec.difference(key), sec, key


def box_of(hand):
    bx = POCK[hand]["box"]
    u = np.array(bx["u"], float); u /= np.linalg.norm(u); w = np.array([-u[1], u[0]])
    c = np.array(bx["c"], float); hu, hv = bx["half_u"], bx["half_v"]
    pts = [c + s * hu * u + t * hv * w for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return Polygon(pts), bx["z"]


def in_box(P, hand):
    poly, (z0, z1) = box_of(hand); P = np.atleast_2d(P)
    import shapely
    return shapely.contains_xy(poly, P[:, 0], P[:, 1]) & (P[:, 2] >= z0) & (P[:, 2] <= z1)


def man_of(v, f):   # 64-bit: untouched vertices round-trip bit-exactly
    return M.Manifold(M.Mesh64(vert_properties=np.asarray(v, np.float64), tri_verts=np.asarray(f, np.uint64)))


MT = np.c_[RB.T, OFF - C]   # body -> 3MF local as a 3x4 affine (x_local = RB^T x + OFF - C)


VOID_B, INFO = {}, {}
for hand in ("BR", "BL"):
    v, osec, sec, key = void_of(hand)
    if hand in OFFS: v = v.translate(OFFS[hand]); print("CONTROL offset-void %s by %s" % (hand, OFFS[hand]))
    VOID_B[hand] = v
    assert v.volume() > 1.0, "%s void empty" % hand
    poly, zr = box_of(hand)
    vb = v.bounding_box()
    vm = v.to_mesh(); vv = np.asarray(vm.vert_properties)[:, :3]
    INFO[hand] = dict(z2=Z2, section_area=sec.area, key_area=key.area, open_area=osec.area, void_vol=v.volume(),
                      void_bounds=[list(vb[:3]), list(vb[3:])], box_poly=list(poly.exterior.coords), box_z=zr,
                      void_in_box=bool(in_box(vv, hand).all()))
    print("%s void vol %.3f mm3 section %.3f key %.3f bounds %s inside box %s" % (hand, v.volume(), sec.area, key.area,
          np.round(vb, 3), INFO[hand]["void_in_box"]))
    assert INFO[hand]["void_in_box"], "STOP RULE A2: the %s envelope does not fit the locality box -> F3, do not slice" % hand

# ---------- cut (in body frame, on the 3MF mesh mapped back to body) ----------
def tri_of(m):
    mm = m.to_mesh64(); return np.asarray(mm.vert_properties)[:, :3][np.asarray(mm.tri_verts)]


VOID = VOID_B["BR"] + VOID_B["BL"]
CUT = VOID
if PLANT_HOLE:   # control: 0.50 x 0.50 through-hole in the outer skin inside the box, outside the swept void
    poly, zr = box_of(PLANT_HOLE); p = POCK[PLANT_HOLE]
    u = np.array(p["box"]["u"], float); u /= np.linalg.norm(u)
    cxy = np.array(p["box"]["c"]) + u * (p["box"]["half_u"] - 0.45)   # 0.45 inside the box end, beyond the void
    hole = M.Manifold.cube([0.50, 0.50, zr[1] - zr[0]]).translate([cxy[0] - 0.25, cxy[1] - 0.25, zr[0]])
    hole = hole - (VOID_B[PLANT_HOLE] ^ hole)
    assert (VOID_B[PLANT_HOLE] ^ hole).volume() < 1e-6, "planted hole overlaps the void"
    CUT = CUT + hole
    print("CONTROL plant-hole %s at body XY %s (0.50 x 0.50, Z %.1f-%.1f)" % (PLANT_HOLE, np.round(cxy, 3), *zr))

def splice(v, f, rt, nb, name):
    """Locality by construction: N12 triangles stay verbatim except whole connected change patches that touch a ruled box
    (body frame). Patches manifold re-triangulates elsewhere (N12 nose, X 22-29) revert to N12 text. Accepted patch
    vertices outside the boxes are counted and left for G-LOCAL-CAD to judge (never hidden). Proof: edge parity equals N12's plus the patch, the spliced mesh is a manifold with the boolean's volume
    and body count."""
    txt = np.array(["%.6f %.6f %.6f" % tuple(q) for q in v])
    otri = txt[f]                                                   # (n,3) texts, N12 order and orientation
    # exact float -> N12 text for untouched vertices; new vertices get shortest round-trip repr (injective, no 1e-6 merges)
    o2t = {tuple(q): t for q, t in zip(np.asarray(v, np.float64).tolist(), txt)}
    rtx = np.array([o2t.get(tuple(q)) or "%r %r %r" % tuple(q) for q in rt.reshape(-1, 3).tolist()]).reshape(-1, 3)
    def key(t): return ["|".join(sorted(r)) for r in t]
    ok_, rk_ = key(otri), key(rtx); so, sr = set(ok_), set(rk_)
    def inbox(t):
        P = np.array([[float(x) for x in c.split()] for c in t.reshape(-1)]); P = local_to_body(P)
        return (in_box(P, "BR") | in_box(P, "BL")).reshape(-1, 3).all(1)
    rem = np.array([k not in sr for k in ok_]); add = np.array([k not in so for k in rk_])
    # whole connected change patches (removed N12 + added triangles joined by shared vertex text): a patch is accepted if any
    # vertex lies in a ruled box (K-BUMP2 control: or within 2.0 of the bump site); every other patch reverts to N12 verbatim
    ri, ai = np.nonzero(rem)[0], np.nonzero(add)[0]
    T = np.concatenate([otri[ri], rtx[ai]]); par = {}
    def fd(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a_, b_, d_ in T: ra = fd(a_); par[fd(b_)] = ra; par[fd(d_)] = ra
    root = np.array([fd(t[0]) for t in T]) if len(T) else np.array([])
    uv = np.unique(T.reshape(-1)) if len(T) else np.array([])
    P = local_to_body(np.array([[float(x) for x in c.split()] for c in uv])) if len(uv) else np.zeros((0, 3))
    near = in_box(P, "BR") | in_box(P, "BL")
    if PLANT_BUMP is not None: near |= np.linalg.norm(P - PLANT_BUMP, axis=1) < 2.0
    acc = {fd(t) for t, n_ in zip(uv, near) if n_}
    keep = np.array([r_ in acc for r_ in root], bool)
    rem_in = np.zeros(len(otri), bool); add_in = np.zeros(len(rtx), bool)
    rem_in[ri] = keep[:len(ri)]; add_in[ai] = keep[len(ri):]
    print("part %s patches: %d changed patches, %d accepted; accepted vertices outside the boxes %d"
          % (name, len(set(root.tolist())) if len(T) else 0, len(acc), int(sum(1 for t, n_ in zip(uv, near) if fd(t) in acc and not n_))))
    fin = np.concatenate([otri[~rem_in], rtx[add_in]])
    print("part %s splice: N12 %d tris; boolean changed %d removed / %d added; in-box patch %d removed / %d added; far changes reverted %d / %d"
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
            print("  unpaired edge body", np.round(P2, 4).tolist(), "in box", bool((in_box(P2, "BR") | in_box(P2, "BL")).all()))
    uv, inv = np.unique(fin.reshape(-1), return_inverse=True)
    P = np.array([[float(x) for x in c.split()] for c in uv])
    ms = M.Manifold(M.Mesh64(vert_properties=P, tri_verts=inv.reshape(-1, 3).astype(np.uint64)))
    st = ms.status(); dv = abs(ms.volume() - nb.volume()) if st == M.Error.NoError else float("nan")
    nbod = len(ms.decompose()) if st == M.Error.NoError else -1
    # body count is compared like for like: N12 built the same way (shared-text vertices), not the boolean's raw-index count
    uv0, inv0 = np.unique(otri.reshape(-1), return_inverse=True)
    m0 = M.Manifold(M.Mesh64(vert_properties=np.array([[float(x) for x in c.split()] for c in uv0]), tri_verts=inv0.reshape(-1, 3).astype(np.uint64)))
    nbod0 = len(m0.decompose())
    print("part %s splice proof: unpaired directed edges N12 %d -> %d; manifold %s; |vol - boolean| %.2e; bodies (shared-text vertices) N12 %d -> spliced %d (boolean raw-index count %d, INFO)"
          % (name, o0, o1, st, dv, nbod0, nbod, len(nb.decompose())))
    assert o1 == o0 and st == M.Error.NoError and dv < 1e-6 and nbod == nbod0, "splice not closed"
    INFO.setdefault("splice", {})[name] = dict(bodies_text_n12=nbod0, bodies_text_spliced=nbod, removed_in=int(rem_in.sum()), added_in=int(add_in.sum()),
                                               reverted_removed=int(rem.sum() - rem_in.sum()), reverted_added=int(add.sum() - add_in.sum()))
    return fin


new_parts = {}
CUTL = CUT.transform(MT)
for oid, name in ((1, "white"), (2, "charcoal"), (3, "alloy")):
    v, f = (VW, FW) if oid == 1 else mesh_of(oid)
    mb = man_of(v, f)   # 3MF local frame, exact parsed values
    if mb.status() != M.Error.NoError: raise SystemExit("part %d not manifold: %s" % (oid, mb.status()))
    hit = (mb ^ CUTL).volume()
    if hit < 1e-9 and PLANT_BUMP is None: print("part %s: void does not reach it (unchanged)" % name); continue
    if oid == 1 and PLANT_BUMP is not None:   # K-BUMP2 CAD control on the white skin: +0.20, r 1.2 spherical cap outward
        q = trimesh.Trimesh(local_to_body(v), f, process=False)
        cp, dd, tid = trimesh.proximity.closest_point(q, [PLANT_BUMP]); nrm = q.face_normals[tid[0]]
        cap = M.Manifold.sphere((1.2 ** 2 + 0.2 ** 2) / 0.4, 96).translate(list(cp[0] + nrm * (0.2 - (1.2 ** 2 + 0.2 ** 2) / 0.4)))
        mb = mb + cap.transform(MT); print("CONTROL K-BUMP2 at", np.round(cp[0], 3), "normal", np.round(nrm, 3))
    nb = mb - CUTL
    new_parts[oid] = splice(v, f, tri_of(nb), nb, name)   # text triangles, 3MF local frame
    INFO.setdefault("parts", {})[name] = dict(removed=mb.volume() - nb.volume(), genus_before=mb.genus(), genus_after=nb.genus(),
                                               components=len(nb.decompose()))
    print("part %s: removed %.4f mm3, genus %d -> %d, components %d" % (name, mb.volume() - nb.volume(), mb.genus(), nb.genus(),
                                                                        INFO["parts"][name]["components"]))
    nb0 = len(mb.decompose()); INFO["parts"][name]["components_before"] = nb0
    assert INFO["splice"][name]["bodies_text_spliced"] == INFO["splice"][name]["bodies_text_n12"], "part %s: bodies %d -> %d (the cut split or merged a body)" % (name, nb0, INFO["parts"][name]["components"])

# ---------- support blockers: old N9 box U (void bounds + 0.20), body frame ----------
BLK = {}
for oid, hand in ((8, "BR"), (9, "BL")):
    v, f = mesh_of(oid); ob = local_to_body(v); lo, hi = ob.min(0), ob.max(0)
    vb = np.array(VOID_B[hand].bounding_box()); lo2 = np.minimum(lo, vb[:3] - 0.20); hi2 = np.maximum(hi, vb[3:] + 0.20)
    lo2[2] = lo[2]   # keep the old blocker floor (below the mouth)
    BLK[oid] = trimesh.creation.box(bounds=np.array([lo2, hi2])).triangles
    INFO["blocker_%s" % hand] = dict(old=[lo.tolist(), hi.tolist()], new=[lo2.tolist(), hi2.tolist()])
    print("Blocker-%s body box %s -> %s" % (hand, np.round([lo, hi], 3).tolist(), np.round([lo2, hi2], 3).tolist()))


# ---------- write ----------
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


rep = dict(new_parts); rep.update(BLK)
out_obj, last, nfaces = [], 0, {}
for oid in sorted(blocks):
    s, e = blocks[oid]
    if oid not in rep: continue
    b = OBJ[s:e]; ms = b.index("    <vertices>\n"); me = b.index("    </triangles>\n") + len("    </triangles>\n")
    xml, nf = mesh_xml(rep[oid], local=oid in new_parts); nfaces[oid] = nf
    out_obj += [OBJ[last:s], b[:ms], xml, b[me:]]; last = e
out_obj.append(OBJ[last:]); NEWOBJ = "".join(out_obj)
cfg = zin.read("Metadata/model_settings.config").decode()
for oid, nf in nfaces.items():   # keep the part face_count stat consistent
    cfg = re.sub(r'(<part id="%d" subtype="[^"]+">.*?<mesh_stat face_count=")\d+' % oid, lambda m: m.group(1) + str(nf), cfg, count=1, flags=re.S)
INFO["nfaces"] = nfaces
for hand in ("BR", "BL"):
    trimesh.Trimesh(*(lambda t: (t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3)))(tri_of(VOID_B[hand]))).export(OUT / ("void-%s.stl" % hand))
if "--no-write3mf" not in A:
    with zipfile.ZipFile(OUT / "fore.3mf", "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            data = NEWOBJ.encode() if it.filename == "3D/Objects/object_1.model" else (cfg.encode() if it.filename == "Metadata/model_settings.config" else zin.read(it.filename))
            zo.writestr(it.filename, data)
    INFO["fore3mf_sha256"] = sha(OUT / "fore.3mf")
    for oid, t in new_parts.items():
        t = local_to_body(np.array([[float(x) for x in c.split()] for c in t.reshape(-1)]))
        trimesh.Trimesh(t, np.arange(len(t)).reshape(-1, 3)).export(OUT / ("fore-body-%d.stl" % oid))
INFO.update(handoff=str(HO), handoff_sha256=sha(HO), src_fore3mf_sha256=sha(SRC / "fore.3mf"), C=C.tolist(),
            plant_hole=PLANT_HOLE, plant_bump=None if PLANT_BUMP is None else PLANT_BUMP.tolist())
json.dump(INFO, open(OUT / "pocket-info.json", "w"), indent=1)
print("WROTE", OUT)
