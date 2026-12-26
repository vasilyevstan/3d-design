"""N13 CAD gates on a patched P2 (P2.3mf from n13_p2_pocket.py) against kit-b18 P2 (n11/air/t1/w4/B-P2/P2.3mf).

G-LOCAL-CAD-P2 (W1.4 / B12 box: X 167.875 +-3.2, |Y| 31.14 +-2.2, Z 16.8-22.20):
  (a) every wing triangle with any vertex outside the box is present verbatim (exact 3MF text) in N12 and vice versa; every
      non-wing object block byte-identical;
  (b) removed volume outside the HAND-OFF pocket solid <= 1e-3 mm3; added volume <= 1e-3 mm3.
G-WALL-CAD-P2 >= 0.52: ray along -n (into material) from every pocket face sample to the nearest other surface; enclosed samples
  are >= 0.52 above the lower skin under the sample (lip band 0.20-0.52 printed as INFO).
G-FIT-W: block 4.76 x 2.96 r0.88 on the axis inside the wing section at every Z of the block span, clearance >= 0.10 - 1e-3.
G-INSTALL-W (swept): the block section passes from below the skin to the step with clearance >= 0.05 at every Z 16.80-21.465.
G-PAD-W: cap (block section) at Z 21.475 + 0.01 rests on material at both X ends, contact >= 0.80 per end (on the axis line).
usage: n13_p2_cad_gates.py CAND_DIR HANDOFF-W.json [--n12-as-cand] [--label L]"""
import sys, re, json, zipfile, numpy as np, trimesh, manifold3d as M, shapely
from shapely.geometry import Polygon, LineString, box as sbox
from shapely.ops import unary_union
from pathlib import Path

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
SRC = RR / "n11/air/t1/w4/B-P2"
A = sys.argv; CD = Path(A[1]); HOP = Path(A[2]); HO = json.load(open(HOP))
LAB = A[A.index("--label") + 1] if "--label" in A else CD.name
N12C = "--n12-as-cand" in A
info = json.load(open(CD / "pocket-info.json"))
FR = {h: (np.array(info["frames"][h]["R"]), np.array(info["frames"][h]["t"])) for h in ("WR", "WL")}
OID = {"WR": 6, "WL": 4}
AX = {"WR": tuple(HO["p2_pocket"]["axis_WR"]), "WL": tuple(HO["p2_pocket"]["axis_WL"])}
BOX = {h: dict(c=AX[h], hx=3.2, hy=2.2, z=(16.8, 22.20)) for h in AX}
STEP = HO["p2_pocket"]["step_z"]
BX, BY, BR_ = HO["section"]["block_outer"]["x"], HO["section"]["block_outer"]["y"], HO["section"]["block_outer"]["r"]
def l2b(h, q): return (np.asarray(q) - FR[h][1]) @ FR[h][0]
def in_box(P, h):
    bx = BOX[h]
    return (np.abs(P[:, 0] - bx["c"][0]) <= bx["hx"]) & (np.abs(P[:, 1] - bx["c"][1]) <= bx["hy"]) & (P[:, 2] >= bx["z"][0]) & (P[:, 2] <= bx["z"][1])
def rrect(x, y, r, c=(0, 0)): return sbox(c[0] - x / 2 + r, c[1] - y / 2 + r, c[0] + x / 2 - r, c[1] + y / 2 - r).buffer(r, quad_segs=32)
VRE = re.compile(r'<vertex x="([-0-9.e]+)" y="([-0-9.e]+)" z="([-0-9.e]+)"/>')
TRE = re.compile(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"/>')


def blocks(p3mf):
    obj = zipfile.ZipFile(p3mf).read("3D/Objects/object_1.model").decode()
    return {int(m.group(1)): m.group(0) for m in re.finditer(r'  <object id="(\d+)"[^>]*>.*?</object>\n', obj, re.S)}


def parse(b):
    vs = np.array(VRE.findall(b)); return vs, vs.astype(np.float64), np.array(TRE.findall(b), np.int64)


BR0 = blocks(SRC / "P2.3mf"); BC = BR0 if N12C else blocks(CD / "P2.3mf")
other_same = all(BR0[k] == BC[k] for k in BR0 if k not in OID.values()) and set(BR0) == set(BC)
VOID = {}
for h in ("WR", "WL"):
    t = trimesh.load(HOP.parent / HO["p2_pocket"]["stl"][h]); t.merge_vertices()
    VOID[h] = M.Manifold(M.Mesh64(vert_properties=np.asarray(t.vertices, np.float64), tri_verts=np.asarray(t.faces, np.uint64)))
ok_all = other_same; lines = ["  non-wing object blocks byte-identical: %s" % other_same]; WING = {}
for h in ("WR", "WL"):
    sr, vr, fr = parse(BR0[OID[h]]); sc, vc, fc = parse(BC[OID[h]])
    def keyset(s, v, f):
        out = ~in_box(l2b(h, v), h); tri_out = np.any(out[f], axis=1)
        return set("|".join(sorted(",".join(s[i]) for i in tri)) for tri in f[tri_out]), int(tri_out.sum())
    kr, nr = keyset(sr, vr, fr); kc, nc = keyset(sc, vc, fc)
    miss, extra = len(kr - kc), len(kc - kr)
    # straddlers: triangles with vertices on both sides of the box boundary that the cut must split. They pass only if the
    # candidate surface OUTSIDE the box is geometrically identical to N12's (coplanar, outside-box polygons equal).
    def tris_of(keys, s, v, f):
        d = {"|".join(sorted(",".join(s[i]) for i in tri)): tri for tri in f}; return [l2b(h, v[d[k]]) for k in keys]
    TM, TE = tris_of(kr - kc, sr, vr, fr), tris_of(kc - kr, sc, vc, fc)
    strad_ok, sdiff = True, 0.0
    for T in TM + TE:
        if in_box(T, h).all() or (~in_box(T, h)).all(): strad_ok = False   # a wholly-outside changed triangle is never excused
    def bary(T, n=120):   # dense barycentric samples of each triangle
        u, v = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n)); k = (u + v) <= 1; u, v = u[k], v[k]
        return np.vstack([T_[0] + np.outer(u, T_[1] - T_[0]) + np.outer(v, T_[2] - T_[0]) for T_ in T]) if len(T) else np.zeros((0, 3))
    def cover(S, T):   # max distance of S's outside-box samples to the triangle set T
        P = bary(S); P = P[~in_box(P, h)]
        if not len(P): return 0.0, 0
        if not len(T): return np.inf, len(P)
        tm = trimesh.Trimesh(np.vstack(T), np.arange(3 * len(T)).reshape(-1, 3), process=False)
        return float(trimesh.proximity.closest_point(tm, P)[1].max()), len(P)
    if strad_ok: (d1, n1), (d2, n2) = cover(TM, TE), cover(TE, TM); sdiff = max(d1, d2)
    else: sdiff = np.inf   # wholly-outside change already disqualifies; skip the slow cover check
    strad_ok &= sdiff < 1e-6
    if strad_ok: miss_s, extra_s = miss, extra; miss = extra = 0
    else: miss_s = extra_s = 0
    mr = M.Manifold(M.Mesh64(vert_properties=l2b(h, vr), tri_verts=fr.astype(np.uint64)))
    mc = M.Manifold(M.Mesh64(vert_properties=l2b(h, vc), tri_verts=fc.astype(np.uint64)))
    rem = (mr - mc).volume(); rem_out = ((mr - mc) - VOID[h]).volume(); added = (mc - mr).volume()
    ok = miss == 0 and extra == 0 and rem_out <= 1e-3 and added <= 1e-3; ok_all &= ok
    lines.append("  %s: outside-box triangles N12 %d cand %d, missing %d, extra %d (box-boundary straddlers split by the cut: %d N12 -> %d cand, outside-box surface max deviation both ways %.1e); removed %.4f mm3 (outside the hand-off pocket %.4f), added %.4f -> %s"
                 % (h, nr, nc, miss, extra, miss_s, extra_s, sdiff, rem, rem_out, added, "PASS" if ok else "FAIL"))
    WING[h] = trimesh.Trimesh(l2b(h, vc), fc, process=False)
print("GATE G-LOCAL-CAD-P2 %s%s (box top 22.20): %s" % (LAB, " (N12 as candidate)" if N12C else "", "PASS" if ok_all else "FAIL"))
print("\n".join(lines))


def crop(m, h, pad=6.0):
    c = np.array([AX[h][0], AX[h][1], 19.5]); lo, hi = c - [pad, pad, 6], c + [pad, pad, 6]
    sel = np.all((m.triangles_center > lo) & (m.triangles_center < hi), axis=1); return m.submesh([np.nonzero(sel)[0]], append=True)


# ---------- G-WALL-CAD-P2 ----------
if not N12C:
    res = []
    for h in ("WR", "WL"):
        cm = crop(WING[h], h); vt = trimesh.load(CD / ("void-%s.stl" % h))   # the cut actually made (controls move it)
        dv = np.abs(trimesh.proximity.signed_distance(vt, cm.triangles_center)); onv = dv < 1e-3
        pk = cm.submesh([np.nonzero(onv)[0]], append=True); oth = cm.submesh([np.nonzero(~onv)[0]], append=True)
        pts, fid = trimesh.sample.sample_surface_even(pk, 30000, radius=0.025); n = pk.face_normals[fid]
        ray = trimesh.ray.ray_triangle.RayMeshIntersector(oth)
        loc, ir, it = ray.intersects_location(pts - n * 1e-4, -n, multiple_hits=False)
        d = np.full(len(pts), np.inf); d[ir] = np.linalg.norm(loc - pts[ir], axis=1)
        # lower skin under each sample (just inside the material): first hit going up from Z 10
        q = pts - n * 0.02; q[:, 2] = 10.0; rl, ri2, _ = ray.intersects_location(q, np.tile([0, 0, 1.0], (len(q), 1)), multiple_hits=False)
        sk = np.full(len(pts), np.nan); sk[ri2] = rl[:, 2]; hgt = pts[:, 2] - sk
        horiz = np.abs(n[:, 2]) < 0.5
        enc = (~horiz) | (hgt >= 0.52); lip = horiz & (hgt >= 0.20) & (hgt < 0.52)
        k = np.argmin(np.where(enc, d, np.inf)); kl = np.argmin(np.where(lip, d, np.inf)) if lip.any() else None
        top = n[:, 2] < -0.5   # pad / step faces (material above)
        res.append((h, float(d[enc].min()), pts[k].round(3).tolist(), int(enc.sum()), float(d[top].min()) if top.any() else np.nan,
                    float(d[lip].min()) if lip.any() else np.nan, pts[kl].round(3).tolist() if kl is not None else None))
    okw = all(r[1] >= 0.52 for r in res)
    print("GATE G-WALL-CAD-P2 %s: %s" % (LAB, "PASS" if okw else "FAIL") + "".join(
        "; %s min wall %.3f at %s (%d enclosed samples; step pads to upper skin %.3f; INFO lip band 0.20-0.52 min %.3f at %s)" % r for r in res))


# ---------- G-FIT-W / G-INSTALL-W / G-PAD-W (sections of the candidate wing) ----------
def material(m, z):
    from shapely.ops import polygonize
    seg = trimesh.intersections.mesh_plane(m, [0, 0, 1.0], [0, 0, z])
    if len(seg) == 0: return Polygon()
    from shapely.ops import linemerge
    from shapely.geometry import MultiLineString
    ml = linemerge(MultiLineString([q[:, :2] for q in np.round(seg, 9)]))
    out = Polygon()
    for g in getattr(ml, "geoms", [ml]):
        if g.is_ring and len(g.coords) > 3: out = out.symmetric_difference(Polygon(g.coords).buffer(0))   # even-odd fill (holes)
    return out


for h in ("WR", "WL"):
    cm = WING[h]; blk = rrect(BX, BY, BR_, AX[h])
    zs = np.round(np.arange(16.80, STEP - 0.005, 0.02), 3); cl = []
    for z in zs:
        Mz = material(cm, z).intersection(sbox(AX[h][0] - 6, AX[h][1] - 6, AX[h][0] + 6, AX[h][1] + 6))
        if Mz.is_empty: cl.append(np.inf); continue
        it = blk.intersection(Mz)
        cl.append(-it.area if it.area > 1e-9 else blk.distance(Mz))
    cl = np.array(cl); kmin = int(np.argmin(cl))
    # full-section levels (above the highest lower skin in the box footprint): fit clearance
    full = zs >= 18.70
    fit = cl[full].min() if full.any() else np.nan
    okf = fit >= 0.10 - 1e-3; oki = cl.min() >= 0.05
    print("GATE G-FIT-W %s %s: block %.2f x %.2f r%.2f in the pocket, min clearance %.3f over Z 18.70-%.3f (>= 0.10) -> %s" % (
        LAB, h, BX, BY, BR_, fit, STEP, "PASS" if okf else "FAIL"))
    print("GATE G-INSTALL-W %s %s: swept block clearance min %.3f at Z %.2f over Z 16.80-%.3f (>= 0.05) -> %s" % (
        LAB, h, cl.min(), zs[kmin], zs[-1], "PASS" if oki else "FAIL"))
    Mp = material(cm, STEP + 0.01)
    ends = []
    for sg in (-1, 1):
        ln = LineString([(AX[h][0], AX[h][1]), (AX[h][0] + sg * BX / 2, AX[h][1])]); seg = ln.intersection(Mp)
        ends.append(seg.length)
    area = blk.intersection(Mp).area
    okp = min(ends) >= 0.80
    print("GATE G-PAD-W %s %s: cap on the step at Z %.3f: contact on the axis line -X %.3f / +X %.3f (>= 0.80 each), cap-on-pad area %.3f -> %s" % (
        LAB, h, STEP + 0.01, ends[0], ends[1], area, "PASS" if okp else "FAIL"))
