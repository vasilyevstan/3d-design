"""N13 A2 CAD gates on a patched P1F (fore.3mf) against N12 (kit-b18 f139c fore.3mf).

G-LOCAL-CAD (A2 locality, interior mask = the swept void, not the box):
  (a) every white/charcoal/alloy triangle with any vertex outside both locality boxes is present verbatim (exact 3MF text) in N12,
      and every N12 triangle outside both boxes is present in the candidate;
  (b) removed volume outside the swept void  vol((N12 - cand) - VOID) <= 1e-3 mm3;  added volume  vol(cand - N12) <= 1e-3 mm3.
G-WALL-CAD: CAD wall from every pocket face (enclosed part, Z >= skin + 0.45 at that XY) to the nearest other surface >= 0.45.
G-INSTALL (2D, A2 mounting key): insert outer section (handoff insert_section_xy, which carries the key notch) placed correctly
  must clear the pocket section by >= 0.0; rotated 180 deg about the axis and mirrored (wrong hand) it must show >= 0.30
  interference (penetration depth of the key into the insert) before seating.

usage: n13_p1f_cad_gates.py CAND_DIR HANDOFF.json [--n12-as-cand] [--label L]
CAND_DIR holds fore.3mf + void-BR.stl + void-BL.stl from n13_p1f_pocket.py."""
import sys, re, json, zipfile, numpy as np, trimesh, manifold3d as M, shapely
from shapely.geometry import Polygon, Point
from shapely import affinity
from pathlib import Path

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC = RR / "n10/air/a2/b15/f139c"
A = sys.argv; CD = Path(A[1]); HO = json.load(open(A[2])); POCK = HO["pocket"]
LAB = A[A.index("--label") + 1] if "--label" in A else CD.name
N12C = "--n12-as-cand" in A
spec = json.load(open(SRC / "a0-spec.json"))["place"]["fore"]
RB = np.array(spec["bed_rot_body_to_bed"]); OFF = np.array(spec["bed_offset"])
info = json.load(open(CD / "pocket-info.json")); C = np.array(info["C"])
def local_to_body(q): return (np.asarray(q) + C - OFF) @ RB.T
VRE = re.compile(r'<vertex x="([-0-9.e]+)" y="([-0-9.e]+)" z="([-0-9.e]+)"/>')
TRE = re.compile(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"/>')


def parts(p3mf):
    obj = zipfile.ZipFile(p3mf).read("3D/Objects/object_1.model").decode(); out = {}
    for m in re.finditer(r'  <object id="(\d+)"[^>]*>(.*?)</object>\n', obj, re.S):
        oid = int(m.group(1))
        if oid not in (1, 2, 3): continue
        vs = VRE.findall(m.group(2)); f = np.array(TRE.findall(m.group(2)), np.int64)
        out[oid] = (np.array(vs), np.array(vs, np.float64), f)
    return out


RULED_BOX = {"BR": dict(c=[184.875, 13.160], u=[1.0, 0.0], half_u=4.5, half_v=2.5, z=[7.0, 20.5]),   # amend2 B2.5
             "BL": dict(c=[184.875, -13.160], u=[1.0, 0.0], half_u=4.5, half_v=2.5, z=[7.0, 20.5])}


def box_poly(hand):
    bx = RULED_BOX[hand]; ap = np.array(bx["c"] + [0.0], float)
    u = np.array(bx["u"], float); u /= np.linalg.norm(u); w = np.array([-u[1], u[0]])
    return Polygon([ap[:2] + s * bx["half_u"] * u + t * bx["half_v"] * w for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), bx["z"]


def in_any_box(P):
    r = np.zeros(len(P), bool)
    for h in ("BR", "BL"):
        poly, (z0, z1) = box_poly(h); r |= shapely.contains_xy(poly, P[:, 0], P[:, 1]) & (P[:, 2] >= z0) & (P[:, 2] <= z1)
    return r


REF = parts(SRC / "fore.3mf"); CAN = REF if N12C else parts(CD / "fore.3mf")
VOID = None
for h in ("BR", "BL"):
    t = trimesh.load(POCK[h]["pocket_stl"] if "pocket_stl" in POCK[h] else CD / ("void-%s.stl" % h)); t.merge_vertices()   # air2: the hand-off solid itself
    m = M.Manifold(M.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
    VOID = m if VOID is None else VOID + m
ok_all = True; lines = []
for oid, nm in ((1, "white"), (2, "charcoal"), (3, "alloy")):
    (sr, vr, fr), (sc, vc, fc) = REF[oid], CAN[oid]
    def keyset(s, v, f):
        out = in_any_box(local_to_body(v))   # per vertex: True if inside a box
        tri_out = ~np.all(out[f], axis=1)     # triangle has any vertex outside both boxes
        k = ["|".join(sorted(",".join(s[i]) for i in tri)) for tri in f[tri_out]]
        return set(k), int(tri_out.sum())
    kr, nr = keyset(sr, vr, fr); kc, nc = keyset(sc, vc, fc)
    miss, extra = len(kr - kc), len(kc - kr)
    # air2: box-boundary straddlers (vertices both sides of the box face) that the cut must split pass only if the outside-box
    # surface is geometrically identical both ways (<= 1e-6); a wholly-outside changed triangle is never excused
    def tris_of(keys, s, v, f):
        d = {"|".join(sorted(",".join(s[i]) for i in tri)): tri for tri in f}; return [local_to_body(v[d[k]]) for k in keys]
    TM, TE = tris_of(kr - kc, sr, vr, fr), tris_of(kc - kr, sc, vc, fc)
    strad_ok = all(in_any_box(T).any() and (~in_any_box(T)).any() for T in TM + TE)
    def bary(T, n=120):
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); k = (u + v) <= 1; u, v = u[k], v[k]
        return np.vstack([T_[0] + np.outer(u, T_[1] - T_[0]) + np.outer(v, T_[2] - T_[0]) for T_ in T]) if len(T) else np.zeros((0, 3))
    def cover(S, T):
        P = bary(S); P = P[~in_any_box(P)]
        if not len(P): return 0.0
        if not len(T): return np.inf
        tm = trimesh.Trimesh(np.vstack(T), np.arange(3 * len(T)).reshape(-1, 3), process=False)
        return float(trimesh.proximity.closest_point(tm, P)[1].max())
    sdiff = max(cover(TM, TE), cover(TE, TM)) if strad_ok and (TM or TE) else (0.0 if strad_ok else np.inf)
    strad_ok &= sdiff < 1e-6
    ms_, me_ = miss, extra
    if strad_ok: miss = extra = 0
    mr = M.Manifold(M.Mesh(vert_properties=local_to_body(vr).astype(np.float32), tri_verts=fr.astype(np.uint32)))
    mc = M.Manifold(M.Mesh(vert_properties=local_to_body(vc).astype(np.float32), tri_verts=fc.astype(np.uint32)))
    rem_out = ((mr - mc) - VOID).volume(); added = (mc - mr).volume(); rem = (mr - mc).volume()
    ok = miss == 0 and extra == 0 and rem_out <= 1e-3 and added <= 1e-3
    ok_all &= ok
    lines.append("  %s: box-boundary straddlers N12 %d -> cand %d, outside-box surface max deviation both ways %.1e (excused: %s)" % (nm, ms_, me_, sdiff, strad_ok))
    lines.append("  %s: outside-box triangles N12 %d cand %d, missing %d, extra %d; removed %.4f mm3 (outside the swept void %.4f), added %.4f -> %s"
                 % (nm, nr, nc, miss, extra, rem, rem_out, added, "PASS" if ok else "FAIL"))
print("GATE G-LOCAL-CAD %s%s: %s" % (LAB, " (N12 as candidate)" if N12C else "", "PASS" if ok_all else "FAIL"))
print("\n".join(lines))

# ---------- G-WALL-CAD ----------
if not N12C:
    sc, vc, fc = CAN[1]; mc = trimesh.Trimesh(local_to_body(vc), fc, process=False)
    worst = []
    for h in ("BR", "BL"):
        vt = trimesh.load(CD / ("void-%s.stl" % h)); lo, hi = vt.bounds - 4.0, vt.bounds + 4.0
        sel = np.all((mc.triangles_center >= lo[0]) & (mc.triangles_center <= hi[1]), axis=1)
        crop = mc.submesh([np.nonzero(sel)[0]], append=True)
        # pocket faces = crop faces lying on the void surface; other faces = the rest
        dv = np.abs(trimesh.proximity.signed_distance(vt, crop.triangles_center))
        onv = dv < 1e-3
        pk = crop.submesh([np.nonzero(onv)[0]], append=True); oth = crop.submesh([np.nonzero(~onv)[0]], append=True)
        pts, fid = trimesh.sample.sample_surface_even(pk, 20000, radius=0.03)
        ray = trimesh.ray.ray_triangle.RayMeshIntersector(oth)
        n_out = pk.face_normals[fid]   # cand normals point out of material = into the void; material is along -n
        loc, ir, _ = ray.intersects_location(pts - n_out * 1e-4, -n_out, multiple_hits=False)
        d = np.full(len(pts), np.inf); d[ir] = np.linalg.norm(loc - pts[ir], axis=1)
        sk = json.load(open(RR / "n11/air/sockets/sockets.json"))["sockets"][h]["rim_skin_z_0p30_outside"]["max"]
        zen = POCK[h].get("z_enclosed", sk + 0.45)
        enc = pts[:, 2] >= zen
        k = np.argmin(np.where(enc, d, np.inf))
        worst.append((h, float(d[enc].min()) if enc.any() else np.nan, pts[k].round(3).tolist(), int(enc.sum()), zen))
    okw = all(w[1] >= 0.45 for w in worst)
    print("GATE G-WALL-CAD %s: %s" % (LAB, "PASS" if okw else "FAIL") + "".join("; %s min wall %.3f at %s (%d enclosed samples, Z >= %.3f)" % w for w in worst))

# ---------- G-INSTALL ----------
def depth_into(a, b):
    """penetration depth: max over a's points inside b of the distance to b's boundary"""
    inter = a.intersection(b)
    if inter.is_empty or inter.area < 1e-8: return 0.0
    g = inter if inter.geom_type == "Polygon" else max(inter.geoms, key=lambda q: q.area)
    pts = np.array(g.buffer(0).exterior.coords); best = 0.0
    xs = np.linspace(g.bounds[0], g.bounds[2], 60); ys = np.linspace(g.bounds[1], g.bounds[3], 60)
    for x in xs:
        for y in ys:
            p = Point(x, y)
            if g.contains(p): best = max(best, min(p.distance(a.exterior), p.distance(b.exterior)))
    return 2 * best   # inscribed-circle diameter of the overlap = interference across the key


for h in ("BR", "BL"):
    p = POCK[h]
    if "insert_section_xy" not in p:
        print("GATE G-INSTALL %s: NOT RUN (handoff has no insert_section_xy)" % h); continue
    ins = Polygon(p["insert_section_xy"]).buffer(0); key = Polygon(p["key_xy"]).buffer(0); ax = tuple(p["axis_point"][:2])
    ok0 = depth_into(key, ins)
    r180 = affinity.rotate(ins, 180, origin=ax); mir = affinity.scale(ins, 1, -1, origin=ax) if False else affinity.scale(ins, -1, 1, origin=ax)
    d180, dmir = depth_into(key, r180), depth_into(key, mir)
    okk = ok0 <= 1e-6 and d180 >= 0.30 and dmir >= 0.30
    print("GATE G-INSTALL %s %s: correct %.3f (0), 180 deg %.3f, wrong hand %.3f (>= 0.30 each) -> %s" % (LAB, h, ok0, d180, dmir, "PASS" if okk else "FAIL"))

# ---------- G-FIT (amend2 B2.6: the s1 pocket for the new head must FAIL) ----------
for h in ("BR", "BL"):
    p = POCK[h]
    if "tube_section_xy" not in p or "section_xy" not in p:
        print("GATE G-FIT %s: NOT RUN (handoff lacks tube_section_xy/section_xy)" % h); continue
    tube = Polygon(p["tube_section_xy"]).buffer(0); pk = Polygon(p["section_xy"]).buffer(0)
    if "key_xy" in p: pk = pk.difference(Polygon(p["key_xy"]))
    clr = pk.exterior.distance(tube) if pk.contains(tube) else -tube.difference(pk).area
    okf = pk.contains(tube) and min(pk.exterior.distance(Point(q)) for q in tube.exterior.coords) >= 0.10 - 1e-3
    print("GATE G-FIT %s %s: tube section inside the pocket with clearance %.3f (>= 0.10) -> %s" % (LAB, h, clr, "PASS" if okf else "FAIL"))
    if "--fit-ctl-s1" in A:   # s1 double-D 4.14 x 3.14 pocket about the axis
        ax = p["axis_point"][:2]; s1 = Point(ax).buffer(4.14 / 2, quad_segs=64).intersection(shapely.geometry.box(ax[0] - 3, ax[1] - 1.57, ax[0] + 3, ax[1] + 1.57))
        f1 = s1.contains(tube)
        print("CONTROL G-FIT s1 pocket %s: tube %s inside -> %s" % (h, "is" if f1 else "is NOT", "PASS (control BROKEN)" if f1 else "FAIL (as required) NEGATIVE CONTROL OK"))
