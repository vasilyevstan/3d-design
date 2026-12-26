"""N13 amend3 W1.4 / amend4 B12: cut the W receiver pockets into P2 (Wing-R obj 6, Wing-L obj 4) from handoff-W.json.

Patches the exact kit-b18 P2 slicer input (n11/air/t1/w4/B-P2/P2.3mf): only the two wing mesh blocks change; every other byte of
3D/Objects/object_1.model and project_settings.config is copied verbatim (model_settings face_count updated).
Cut in 64-bit (manifold3d Mesh64) in the 3MF local frame; verbatim splice: N12 triangles stay as exact text except whole connected
change patches that touch the ruled W box; far re-triangulations revert verbatim (closure proof asserted).

Frames: body (X aft, Y stbd, Z up, 1:200 mm). P2 prints the wings standing on the root: local = R_h @ body + t_h
  WR (obj 6): local = ( x, -z, y) + t ;  WL (obj 4): local = ( x, z, -y) + t   (proper rotations; t fitted on kit-n12 Wing STLs)
Box per hand (amend3 W1.4 + amend4 B12): X 167.875 +-3.2, Y +-31.14 +-2.2, Z 16.8-22.20.

usage: n13_p2_pocket.py HANDOFF-W.json OUTDIR [--plant-hole WR|WL] [--plant-bump x,y,z,h] [--offset-void H:dx,dy,dz] [--no-write3mf]
  --plant-hole : CONTROL 0.50 x 0.50 through-hole in the lower skin inside the box, outside the pocket (dX +2.90, dY -1.90)
  --plant-bump : CONTROL skin bump of height h (spherical cap r 0.6) on the wing surface nearest body point x,y,z
  --offset-void: CONTROL the pocket moved by (dx,dy,dz)"""
import sys, re, json, zipfile, hashlib, numpy as np, trimesh, manifold3d as M, shapely
from shapely.geometry import Polygon
from scipy.spatial import cKDTree
from pathlib import Path
from collections import Counter

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC = RR / "n11/air/t1/w4/B-P2"
KIT12 = RR / "n12/gear/kitrows/kit-n12"
A = sys.argv
HO, OUT = Path(A[1]), Path(A[2]); OUT.mkdir(parents=True, exist_ok=True)
PLANT_HOLE = A[A.index("--plant-hole") + 1] if "--plant-hole" in A else None
PLANT_BUMP = np.array([float(v) for v in A[A.index("--plant-bump") + 1].split(",")]) if "--plant-bump" in A else None
OFFS = {}
if "--offset-void" in A:
    h_, d_ = A[A.index("--offset-void") + 1].split(":"); OFFS[h_] = [float(q) for q in d_.split(",")]
H = json.load(open(HO))
AXW = {"WR": tuple(H["p2_pocket"]["axis_WR"]), "WL": tuple(H["p2_pocket"]["axis_WL"])}
BOX = {h: dict(c=AXW[h], hx=3.2, hy=2.2, z=(16.8, 22.20)) for h in ("WR", "WL")}   # amend4 B12: top 22.20
OID = {"WR": 6, "WL": 4}
ROT = {"WR": np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), "WL": np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)}
STLN = {"WR": "Wing-R", "WL": "Wing-L"}


def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()


zin = zipfile.ZipFile(SRC / "P2.3mf")
OBJ = zin.read("3D/Objects/object_1.model").decode()
blocks = {int(m.group(1)): (m.start(), m.end()) for m in re.finditer(r'  <object id="(\d+)"[^>]*>.*?</object>\n', OBJ, re.S)}
VRE = re.compile(r'<vertex x="([-0-9.e]+)" y="([-0-9.e]+)" z="([-0-9.e]+)"/>')
TRE = re.compile(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"/>')


def mesh_of(oid):
    s, e = blocks[oid]; b = OBJ[s:e]
    return np.array(VRE.findall(b)), np.array(TRE.findall(b), np.int64)


# ---------- frames: fit t per hand on the kit-n12 wing STL (body frame) ----------
FR = {}
for h in ("WR", "WL"):
    vs, f = mesh_of(OID[h]); v = vs.astype(np.float64)
    b = np.asarray(trimesh.load(KIT12 / ("%s.stl" % STLN[h]), process=False).vertices, np.float64)
    q = b @ ROT[h].T
    t0 = (v.min(0) + v.max(0)) / 2 - (q.min(0) + q.max(0)) / 2
    d, i = cKDTree(v).query(q + t0); t = np.median(v[i] - q, axis=0)
    d2, _ = cKDTree(v).query(q + t)
    FR[h] = dict(R=ROT[h], t=t); print("frame %s: t %s, kit-n12 STL -> 3MF max residual %.2e (n %d)" % (h, np.round(t, 6), d2.max(), len(q)))
    assert d2.max() < 1e-4, "frame fit"


def b2l(h, p): return np.asarray(p) @ FR[h]["R"].T + FR[h]["t"]
def l2b(h, q): return (np.asarray(q) - FR[h]["t"]) @ FR[h]["R"]
def in_box(P, h, eps=0.0):
    bx = BOX[h]; P = np.atleast_2d(P)
    return (np.abs(P[:, 0] - bx["c"][0]) <= bx["hx"] + eps) & (np.abs(P[:, 1] - bx["c"][1]) <= bx["hy"] + eps) & (P[:, 2] >= bx["z"][0] - eps) & (P[:, 2] <= bx["z"][1] + eps)


def man(v, f): return M.Manifold(M.Mesh64(vert_properties=np.asarray(v, np.float64), tri_verts=np.asarray(f, np.uint64)))
def tri_of(m): mm = m.to_mesh64(); return np.asarray(mm.vert_properties)[:, :3][np.asarray(mm.tri_verts)]
def affine(h): return np.c_[FR[h]["R"], FR[h]["t"]]


INFO = dict(box=BOX, handoff=str(HO), handoff_sha256=sha(HO), src_p2_3mf_sha256=sha(SRC / "P2.3mf"),
            frames={h: dict(R=FR[h]["R"].tolist(), t=FR[h]["t"].tolist()) for h in FR})
VOID_B = {}
for h in ("WR", "WL"):
    t = trimesh.load(HO.parent / H["p2_pocket"]["stl"][h]); t.merge_vertices()
    assert t.is_volume and t.volume > 1.0, "%s pocket solid not a closed positive volume" % h
    v = man(t.vertices, t.faces)
    if h in OFFS: v = v.translate(OFFS[h]); print("CONTROL offset-void %s by %s" % (h, OFFS[h]))
    VOID_B[h] = v
    vv = np.asarray(v.to_mesh64().vert_properties)[:, :3]
    INFO[h] = dict(void_vol=v.volume(), void_bounds=np.round(np.array(v.bounding_box()), 4).tolist(), void_in_box=bool(in_box(vv, h, 1e-6).all()), void_min_z=float(vv[:, 2].min()))
    print("%s pocket void vol %.3f bounds %s inside box %s" % (h, v.volume(), INFO[h]["void_bounds"], INFO[h]["void_in_box"]))
    assert INFO[h]["void_in_box"], "STOP (W-P/F4): the %s pocket does not fit the ruled box" % h
    trimesh.Trimesh(*(lambda T: (T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3)))(tri_of(v))).export(OUT / ("void-%s.stl" % h))


def splice(h, vs, f, rt, nb):
    otri = vs[f]
    v64 = vs.astype(np.float64)
    o2t = {tuple(q): "%s %s %s" % tuple(s) for q, s in zip(v64.tolist(), vs.tolist())}
    rtx = np.array([o2t.get(tuple(q)) or "%r %r %r" % tuple(q) for q in rt.reshape(-1, 3).tolist()]).reshape(-1, 3)
    otx = np.array(["%s %s %s" % tuple(s) for s in vs])[f]
    def key(t): return ["|".join(sorted(r)) for r in t]
    ok_, rk_ = key(otx), key(rtx); so, sr = set(ok_), set(rk_)
    rem = np.array([k not in sr for k in ok_]); add = np.array([k not in so for k in rk_])
    ri, ai = np.nonzero(rem)[0], np.nonzero(add)[0]
    T = np.concatenate([otx[ri], rtx[ai]]) if len(ri) + len(ai) else np.zeros((0, 3), "U1"); par = {}
    def fd(x):
        while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
        return x
    for a_, b_, d_ in T: ra = fd(a_); par[fd(b_)] = ra; par[fd(d_)] = ra
    root = np.array([fd(t[0]) for t in T]) if len(T) else np.array([])
    uv = np.unique(T.reshape(-1)) if len(T) else np.array([])
    P = l2b(h, np.array([[float(x) for x in c.split()] for c in uv])) if len(uv) else np.zeros((0, 3))
    near = in_box(P, h)
    if PLANT_BUMP is not None: near |= np.linalg.norm(P - PLANT_BUMP[:3], axis=1) < 1.5
    acc = {fd(t) for t, n_ in zip(uv, near) if n_}
    keep = np.array([r_ in acc for r_ in root], bool)
    rem_in = np.zeros(len(otx), bool); add_in = np.zeros(len(rtx), bool)
    rem_in[ri] = keep[:len(ri)]; add_in[ai] = keep[len(ri):]
    n_out = int(sum(1 for t, n_ in zip(uv, near) if fd(t) in acc and not n_))
    fin = np.concatenate([otx[~rem_in], rtx[add_in]])
    print("%s splice: N12 %d tris; boolean changed %d removed / %d added; accepted patch %d / %d; far reverted %d / %d; accepted vertices outside box %d"
          % (h, len(otx), rem.sum(), add.sum(), rem_in.sum(), add_in.sum(), rem.sum() - rem_in.sum(), add.sum() - add_in.sum(), n_out))
    def odd(t):
        c = Counter()
        for a, b, d in t:
            for e in ((a, b), (b, d), (d, a)): c[e] += 1; c[(e[1], e[0])] -= 1
        return sum(1 for k, n in c.items() if n != 0)
    o0, o1 = odd(otx), odd(fin)
    uv2, inv = np.unique(fin.reshape(-1), return_inverse=True)
    Pq = np.array([[float(x) for x in c.split()] for c in uv2])
    ms = M.Manifold(M.Mesh64(vert_properties=Pq, tri_verts=inv.reshape(-1, 3).astype(np.uint64)))
    st = ms.status(); dv = abs(ms.volume() - nb.volume()) if st == M.Error.NoError else float("nan")
    nbod = len(ms.decompose()) if st == M.Error.NoError else -1
    print("%s splice proof: unpaired directed edges N12 %d -> %d; manifold %s; |vol - boolean| %.2e; bodies %d (boolean %d)"
          % (h, o0, o1, st, dv, nbod, len(nb.decompose())))
    assert o1 == o0 and st == M.Error.NoError and dv < 1e-6 and nbod == len(nb.decompose()), "splice not closed"  # (control runs may split bodies; closure still asserted)
    INFO[h]["splice"] = dict(removed_in=int(rem_in.sum()), added_in=int(add_in.sum()), reverted_removed=int(rem.sum() - rem_in.sum()),
                             reverted_added=int(add.sum() - add_in.sum()), accepted_vertices_outside_box=n_out)
    return fin


new_parts = {}
for h in ("WR", "WL"):
    vs, f = mesh_of(OID[h]); v = vs.astype(np.float64)
    mb = man(v, f)
    assert mb.status() == M.Error.NoError, "%s wing not manifold: %s" % (h, mb.status())
    cut = VOID_B[h]
    if PLANT_HOLE == h:
        bx = BOX[h]; cx, cy = bx["c"][0] + 2.90, bx["c"][1] - 1.90
        hole = M.Manifold.cube([0.50, 0.50, 3.0]).translate([cx - 0.25, cy - 0.25, 16.8])   # lower skin 16.98-18.6 here
        assert (VOID_B[h] ^ hole).volume() < 1e-9, "planted hole overlaps the pocket"
        cut = cut + hole; print("CONTROL plant-hole %s at body XY (%.3f, %.3f), Z 16.8-19.8" % (h, cx, cy))
    cutl = cut.transform(affine(h))
    if PLANT_BUMP is not None and h == ("WR" if PLANT_BUMP[1] > 0 else "WL"):
        q = trimesh.Trimesh(l2b(h, v), f, process=False)
        cp, dd, tid = trimesh.proximity.closest_point(q, [PLANT_BUMP[:3]]); nrm = q.face_normals[tid[0]]; hb = PLANT_BUMP[3]; r = 0.6
        R_ = (r ** 2 + hb ** 2) / (2 * hb)
        cap = M.Manifold.sphere(R_, 128).translate(list(cp[0] + nrm * (hb - R_)))
        cap = cap.trim_by_plane(list(nrm), float(np.dot(nrm, cp[0])) - 0.10)   # keep only the cap + 0.10 root into the skin (never fill inner chambers)
        mb = mb + cap.transform(affine(h)); print("CONTROL bump %.3f on %s at body %s normal %s" % (hb, h, np.round(cp[0], 3), np.round(nrm, 3)))
        INFO[h]["bump_at"] = cp[0].tolist()
    nb = mb - cutl
    INFO[h].update(removed=mb.volume() - nb.volume(), bodies_before=len(mb.decompose()), bodies_after=len(nb.decompose()),
                   genus_before=mb.genus(), genus_after=nb.genus())
    print("%s wing: removed %.4f mm3, bodies %d -> %d, genus %d -> %d" % (h, INFO[h]["removed"], INFO[h]["bodies_before"],
          INFO[h]["bodies_after"], mb.genus(), nb.genus()))
    assert INFO[h]["bodies_after"] == INFO[h]["bodies_before"] or "--allow-split" in A, "body count changed"
    new_parts[OID[h]] = splice(h, vs, f, tri_of(nb), nb)


def mesh_xml(tri):
    uv, inv = np.unique(tri.reshape(-1), return_inverse=True); f = inv.reshape(-1, 3)
    vsx = "".join('     <vertex x="%s" y="%s" z="%s"/>\n' % tuple(q.split()) for q in uv)
    fs = "".join('     <triangle v1="%d" v2="%d" v3="%d"/>\n' % tuple(q) for q in f)
    return "    <vertices>\n%s    </vertices>\n    <triangles>\n%s    </triangles>\n" % (vsx, fs), len(f)


out_obj, last, nfaces = [], 0, {}
for oid in sorted(blocks):
    if oid not in new_parts: continue
    s, e = blocks[oid]; b = OBJ[s:e]
    ms = b.index("    <vertices>\n"); me = b.index("    </triangles>\n") + len("    </triangles>\n")
    xml, nf = mesh_xml(new_parts[oid]); nfaces[oid] = nf
    out_obj += [OBJ[last:s], b[:ms], xml, b[me:]]; last = e
out_obj.append(OBJ[last:]); NEWOBJ = "".join(out_obj)
cfg = zin.read("Metadata/model_settings.config").decode()
for oid, nf in nfaces.items():
    cfg, n = re.subn(r'(<part id="%d" subtype="[^"]+">.*?<mesh_stat face_count=")\d+' % oid, lambda m: m.group(1) + str(nf), cfg, count=1, flags=re.S)
INFO["nfaces"] = nfaces
if "--no-write3mf" not in A:
    with zipfile.ZipFile(OUT / "P2.3mf", "w", zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist():
            data = NEWOBJ.encode() if it.filename == "3D/Objects/object_1.model" else (cfg.encode() if it.filename == "Metadata/model_settings.config" else zin.read(it.filename))
            zo.writestr(it, data)
    INFO["p2_3mf_sha256"] = sha(OUT / "P2.3mf")
    for h in ("WR", "WL"):
        t = new_parts[OID[h]]; P = l2b(h, np.array([[float(x) for x in c.split()] for c in t.reshape(-1)]))
        trimesh.Trimesh(P, np.arange(len(P)).reshape(-1, 3)).export(OUT / ("wing-%s.stl" % h))
INFO.update(plant_hole=PLANT_HOLE, plant_bump=None if PLANT_BUMP is None else PLANT_BUMP.tolist(), offsets=OFFS)
json.dump(INFO, open(OUT / "pocket-info.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
print("WROTE", OUT)
