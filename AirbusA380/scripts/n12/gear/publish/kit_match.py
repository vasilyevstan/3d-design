"""N12 kit match vs the kit or the N12 pre-kit print set (stand-env python): PY kit_match.py objects-verify.json <R> <OUT/kit-match.txt>
Kit, print STL dir and handoff from inputs.json (final_run.sh / mk_inputs.py). CONDUCTOR DECISION: the blend shows exactly what prints.
(1) SOURCE: every object of the saved AirbusA380.blend (objects-verify.json = verify_objects.py readout of the blend's custom properties
    source_path / source_sha256) is re-hashed and must be its KIT ROW (kit-rows.json, kit_rows.py): the kit print STL of its part
    (print_part(name), sha = <stl-dir>/SHA256SUMS) registered rigidly into the body frame, same path and full sha256, the row covering
    this object and scene. The row's body-frame reference must be the handoff row for the handoff's 7 parts (aft-white/charcoal/alloy/red,
    Stabilizer-L/R-3, the stand row inputs.json stand_obj: path and full sha256); for a gear part (WR/WL/BR/BL/N-...) the N12 gear
    reference: inputs.json gear_dir/<part>__<hang|table|fixed>__<colour>.stl (hang on the Stand, table on the Table for the bogies) listed
    in <gear_round>/assembly-ready.ok with that sha256 prefix; for every other part the N11 published kit-b18 row (git AirbusA380/scripts/
    n11/gear/publish/kit-rows.json, sha recorded in AirbusA380/data/n11/gear/SHA256SUMS-staged): same part and scene, path and sha256.
(2) PRINT FRAME: every kit mesh vs its <stl-dir> part (re-hashed against SHA256SUMS). Geometry equal up to a proper rigid transform,
    without assuming facet order or count: exact surface integrals (area, signed volume about the area centroid, inertia eigenvalues)
    within 1e-5; a rigid fit body -> print (rotation det +1: 24 axis rotations + principal axes, axial sweep for near-symmetric parts,
    then ICP on the vertices); then two-sided: every vertex of one mesh lies on a vertex of the other (nearest vertex) or, if not, on its
    surface (exact point-triangle distance), max <= 1e-3 mm both ways. Equal facet counts also need equal sorted edge lengths (<= 1e-3 mm).
Negative controls (each must FAIL): flipped source sha; the N10 display nacelle GP7270-InL-1 (no intake plug) as source (source rule) and
vs the kit print (geometry); a non-kit stabiliser (withdrawn t1/vis T5/T6) as source; mirrored partner (Stabilizer-L-3 kit row vs the
kit Stabilizer-R-3 print); one shared vertex moved 0.05 mm along its normal; a superseded aft-body-1 (run10, else kit-b16 T3o: the first whose oriented
facet set differs from the kit's aft-white row) vs Fuselage-aft-1; when the kit replaces the N10 stabilisers, the superseded N10
Stabilizer-L-3 (kit-b16 verbatim row) vs the kit Stabilizer-L-3 print. N12 adds: the d9 (N11) WR-bogie-A hang alloy as the N12 gear
reference (gear rule); the kit-b18 WR-bogie-A-3 print vs the N12 WR-bogie-A-alloy [Stand] kit row (geometry: the r8 pads); the N11 kit-b18
stand s3c handoff row as the stand reference."""
import hashlib, itertools, json, os, re, sys, time
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree

OV, R, OUTF = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
_IN = json.loads(Path(__file__).with_name("inputs.json").read_text())
HO = R / _IN["kit_handoff"]
KIT = R / _IN["kit"]
SB = R / _IN["kit_stl_dir"]
KT, SBN = _IN["kit_tag"], Path(_IN["kit_stl_dir"]).name
N11KR = Path(_IN["n11_kitrows_json"])
N11OM = Path(_IN["n11_objects_manifest"])
STAND_OBJ = _IN["stand_obj"]
TOL_E, TOL_D, TOL_REL = 1e-3, 1e-3, 1e-5
DT = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
_sha = {}


def sha(p):
    p = str(p)
    if p not in _sha:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 22), b""):
                h.update(b)
        _sha[p] = h.hexdigest()
    return _sha[p]


def rel(p):
    return str(p).replace(str(R) + "/", "")


def load(p):
    b = Path(p).read_bytes()
    n = int.from_bytes(b[80:84], "little")
    assert len(b) == 84 + 50 * n, ("not a binary STL", p)
    return np.ascontiguousarray(np.frombuffer(b, dtype=DT, count=n, offset=84)["v"])


def moments(T):
    """Exact surface integrals (independent of how the surface is triangulated): area, area centroid, inertia eigen-axes, signed
    volume about the area centroid."""
    o = T.reshape(-1, 3).mean(0)
    v0, v1, v2 = T[:, 0] - o, T[:, 1] - o, T[:, 2] - o
    a = 0.5 * np.linalg.norm(np.cross(v1 - v0, v2 - v0), axis=1)
    A = a.sum()
    s = v0 + v1 + v2
    c = (a[:, None] * s).sum(0) / (3.0 * A)
    S = sum(np.einsum("i,ij,ik->jk", a, x, x) for x in (v0, v1, v2, s)) / 12.0
    lam, E = np.linalg.eigh(S / A - np.outer(c, c))
    w0, w1, w2 = v0 - c, v1 - c, v2 - c
    V = np.einsum("ij,ij->i", w0, np.cross(w1, w2)).sum() / 6.0
    return dict(A=float(A), V=float(V), c=c + o, lam=lam, E=E)


def mesh(T32):
    T32 = np.ascontiguousarray(T32, dtype=np.float32)
    u, iv = np.unique(T32.reshape(-1, 3).view(np.dtype((np.void, 12))).ravel(), return_inverse=True)
    iv = iv.ravel()
    T = T32.astype(np.float64)
    m = dict(T=T, U=np.ascontiguousarray(u).view(np.float32).reshape(-1, 3).astype(np.float64), n=len(T),
             order=np.argsort(iv, kind="stable"), counts=np.bincount(iv, minlength=len(u)))
    m["starts"] = np.concatenate([[0], np.cumsum(m["counts"])[:-1]])
    m.update(moments(T))
    e = np.sort(np.concatenate([np.linalg.norm(T[:, (i + 1) % 3] - T[:, i], axis=1) for i in range(3)]))
    m["edges"] = e
    return m


AX24 = [M for M in (np.array([[sg[i] if j == perm[i] else 0.0 for j in range(3)] for i in range(3)])
                    for perm in itertools.permutations(range(3)) for sg in itertools.product((1.0, -1.0), repeat=3)) if np.linalg.det(M) > 0]


def rodrigues(k, th):
    k = k / np.linalg.norm(k)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def fit_rt(P, Q):
    """proper rigid fit (det +1) of point pairs P -> Q."""
    pc, qc = P.mean(0), Q.mean(0)
    U, S, Vt = np.linalg.svd((P - pc).T @ (Q - qc))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    Rm = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    return Rm, qc - Rm @ pc


def register(mB, mP, treeP):
    """rigid transform body -> print (det +1): candidates, then ICP on vertices from the best three."""
    rng = np.random.default_rng(0)
    base = [Rm for Rm in (mP["E"] @ np.diag(sg) @ mB["E"].T for sg in itertools.product((1.0, -1.0), repeat=3)) if np.linalg.det(Rm) > 0]
    cands = AX24 + base
    lam = mB["lam"]
    ax = mB["E"][:, 2] if (lam[1] - lam[0]) < 2e-3 * lam[2] else mB["E"][:, 0] if (lam[2] - lam[1]) < 2e-3 * lam[2] else None
    if ax is not None:
        cands += [Rm @ rodrigues(ax, th) for Rm in base for th in np.radians(np.arange(2.0, 360.0, 2.0))]
    s1 = mB["U"][rng.choice(len(mB["U"]), min(2000, len(mB["U"])), replace=False)]
    sc = []
    for Rm in cands:
        t = mP["c"] - Rm @ mB["c"]
        sc.append((float(np.median(treeP.query(s1 @ Rm.T + t, k=1)[0])), Rm, t))
    sc.sort(key=lambda x: x[0])
    s2 = mB["U"][rng.choice(len(mB["U"]), min(50000, len(mB["U"])), replace=False)]
    best, seen = None, []
    for _, Rm, t in sc:
        if any(np.abs(Rm - R0).max() < 1e-3 for R0 in seen):
            continue
        seen.append(Rm)
        for _ in range(60):
            d, j = treeP.query(s2 @ Rm.T + t, k=1)
            keep = d <= max(3.0 * np.percentile(d, 90), 1e-6)
            Rn, tn = fit_rt(s2[keep], mP["U"][j[keep]])
            step = np.abs(Rn - Rm).max() + np.abs(tn - t).max()
            Rm, t = Rn, tn
            if step < 1e-12:
                break
        q = float(np.percentile(treeP.query(s2 @ Rm.T + t, k=1)[0], 99))
        if best is None or q < best[0]:
            best = (q, Rm, t)
        if len(seen) == 3:
            break
    return best[1], best[2]


def pt_tri(p, a, b, c):
    """exact point-triangle distance (Ericson), vectorised; degenerate triangles give inf (conservative)."""
    dot = lambda x, y: np.einsum("ij,ij->i", x, y)
    ab, ac, ap, bp, cp = b - a, c - a, p - a, p - b, p - c
    d1, d2, d3, d4, d5, d6 = dot(ab, ap), dot(ac, ap), dot(ab, bp), dot(ac, bp), dot(ab, cp), dot(ac, cp)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    with np.errstate(divide="ignore", invalid="ignore"):
        den = va + vb + vc
        res = a + ab * (vb / den)[:, None] + ac * (vc / den)[:, None]
        m = (va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0)
        res[m] = (b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None])[m]
        m = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
        res[m] = (a + ac * (d2 / (d2 - d6))[:, None])[m]
        m = (d6 >= 0) & (d5 <= d6)
        res[m] = c[m]
        m = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
        res[m] = (a + ab * (d1 / (d1 - d3))[:, None])[m]
        m = (d4 <= d3) & (d3 >= 0)
        res[m] = b[m]
        m = (d1 <= 0) & (d2 <= 0)
        res[m] = a[m]
        d = np.linalg.norm(p - res, axis=1)
    return np.where(np.isfinite(d), d, np.inf)


def surf_dist(Q, tree, M, Rt=None, k=8):
    """distance from points Q to the surface of mesh M (optionally mapped by Rt), over the triangles incident to the k nearest
    vertices of M (tree = KD-tree of M's unique vertices in the same frame). A too-small candidate set can only over-estimate."""
    out = np.full(len(Q), np.inf)
    k = min(k, len(M["U"]))
    for s in range(0, len(Q), 20000):
        q = Q[s:s + 20000]
        J = tree.query(q, k=k)[1].reshape(len(q), -1)
        vid = J.ravel()
        cnt = M["counts"][vid]
        qi = np.repeat(np.repeat(np.arange(len(q)), J.shape[1]), cnt)
        tri = M["order"][np.repeat(M["starts"][vid], cnt) + np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)] // 3
        pr = np.unique(np.stack([qi, tri], 1), axis=0)
        qi, tri = pr[:, 0], pr[:, 1]
        a, b, c = (M["T"][tri, i] for i in range(3))
        if Rt is not None:
            a, b, c = (x @ Rt[0].T + Rt[1] for x in (a, b, c))
        o = np.full(len(q), np.inf)
        np.minimum.at(o, qi, pt_tri(q[qi], a, b, c))
        out[s:s + 20000] = o
    return out


def geo(TB, TP, rt=None):
    """body-frame triangles TB vs print-frame triangles TP (float32 arrays); rt = a given body -> print transform (no registration)."""
    mB, mP = mesh(TB), mesh(TP)
    r = dict(facets=[mB["n"], mP["n"]], vol=[round(mB["V"], 4), round(mP["V"], 4)], area=[round(mB["A"], 4), round(mP["A"], 4)])
    r["dvol_rel"] = abs(mB["V"] - mP["V"]) / max(abs(mB["V"]), 1e-9)
    r["darea_rel"] = abs(mB["A"] - mP["A"]) / max(mB["A"], 1e-9)
    r["dlam_rel"] = float(np.abs(mB["lam"] - mP["lam"]).max() / max(mB["lam"].max(), 1e-12))
    r["dedge_max"] = float(np.abs(mB["edges"] - mP["edges"]).max()) if mB["n"] == mP["n"] else None
    treeP = cKDTree(mP["U"])
    Rm, t = register(mB, mP, treeP) if rt is None else (np.asarray(rt[0], float), np.asarray(rt[1], float))
    X = mB["U"] @ Rm.T + t
    treeX = cKDTree(X)
    dBP = treeP.query(X, k=1)[0]
    dPB = treeX.query(mP["U"], k=1)[0]
    uB, uP = dBP > TOL_D, dPB > TOL_D
    sBP = dBP.copy()
    sBP[uB] = np.minimum(dBP[uB], surf_dist(X[uB], treeP, mP))
    sPB = dPB.copy()
    sPB[uP] = np.minimum(dPB[uP], surf_dist(mP["U"][uP], treeX, mB, Rt=(Rm, t)))
    r.update(rot_det=round(float(np.linalg.det(Rm)), 9), rot_deg=round(float(np.degrees(np.arccos(np.clip((np.trace(Rm) - 1) / 2, -1, 1)))), 3),
             verts=[len(mB["U"]), len(mP["U"])], vert_only_body=int(uB.sum()), vert_only_print=int(uP.sum()),
             dmax_body_to_print=float(sBP.max()), dmax_print_to_body=float(sPB.max()),
             vert_off_surface=[int((sBP > TOL_D).sum()), int((sPB > TOL_D).sum())])
    r.update(R=Rm.tolist(), t=t.tolist(), p50_body_to_print=float(np.median(sBP)), frac_body_on_print=float((sBP <= TOL_D).mean()),
             p50_print_to_body=float(np.median(sPB)), frac_print_on_body=float((sPB <= TOL_D).mean()))
    offB, offP = sBP > TOL_D, sPB > TOL_D
    if offB.any():
        r["off_body_bbox"] = [mB["U"][offB].min(0).round(2).tolist(), mB["U"][offB].max(0).round(2).tolist()]
    if offP.any():
        PB = (mP["U"][offP] - t) @ Rm
        r["off_print_bbox_body_frame"] = [PB.min(0).round(2).tolist(), PB.max(0).round(2).tolist()]
    r["ok"] = bool(r["dvol_rel"] <= TOL_REL and r["darea_rel"] <= TOL_REL and r["dlam_rel"] <= TOL_REL
                   and r["dmax_body_to_print"] <= TOL_D and r["dmax_print_to_body"] <= TOL_D
                   and (r["dedge_max"] is None or r["dedge_max"] <= TOL_E))
    return r


def print_part(part):
    m = {"fore-white": "Fuselage-fore-1", "fore-charcoal": "Fuselage-fore-2", "fore-alloy": "Fuselage-fore-3",
         "aft-white": "Fuselage-aft-1", "aft-charcoal": "Fuselage-aft-2", "aft-alloy": "Fuselage-aft-3", "aft-red": "Fuselage-aft-tail-4",
         "Wing-L": "Wing-L-3", "Wing-R": "Wing-R-3", "N-doors": "N-doors-1", "stand-b10-s3c": "Stand-1", STAND_OBJ: "Stand-1"}
    if part in m:
        return m[part] + ".stl"
    g = re.fullmatch(r"(.+)-(white|charcoal|alloy)", part)
    if g and re.match(r"(WR|WL|BR|BL|N)-", part):
        return "%s-%d.stl" % (g.group(1), {"white": 1, "charcoal": 2, "alloy": 3}[g.group(2)])
    return part + ".stl"


# --- handoff rows (body frame, full sha256)
txt = HO.read_text()
kit_sha = re.search(r"\b(?:kit|printset) (\S+) sha256 ([0-9a-f]{64})", txt).group(2)
HROW = {}
for m in re.finditer(r"^([0-9a-f]{64})  (\S+\.stl)  (\S+)", txt, re.M):
    q = next((b / m.group(2) for b in (R, R / "n11/air") if (b / m.group(2)).exists()), R / m.group(2))
    HROW[m.group(3)] = dict(sha256=m.group(1), path=rel(q))
assert sorted(HROW) == sorted(["aft-white", "aft-charcoal", "aft-alloy", "aft-red", "Stabilizer-L-3", "Stabilizer-R-3", STAND_OBJ]), HROW
N11 = {}
for r in json.loads(N11KR.read_text())["rows"]:
    for part in r["parts"]:
        for sc in r["scenes"]:
            N11[(part, sc)] = r
CAM11 = {o["name"]: o for o in json.loads(N11OM.read_text())["objects"] if o["type"] == "CAMERA"}
GD, GR = _IN["gear_dir"], R / _IN["gear_round"]
E1 = {}
for ln in (GR / "assembly-ready.ok").read_text().splitlines():
    g = re.match(r"^(\S+)\s+(hang|table|fixed)\s+(white|charcoal|alloy)\s+(\S+\.stl)\s+sha256 ([0-9a-f]{16})", ln)
    if g:
        E1[rel(g.group(4))] = dict(base=g.group(1), pose=g.group(2), colour=g.group(3), sha16=g.group(5))
assert len(E1) == 46, len(E1)
GEAR = re.compile(r"(WR|WL|BR|BL|N)-(?!doors)")


def ref_check(part, sc, body_ref, body_sha):
    """-> (ok, text): the body-frame reference rule of one object (part, scene) for a non-handoff part."""
    if GEAR.match(part):
        base, colour = part.rsplit("-", 1)
        pose = ("hang" if sc == "Stand" else "table") if "-bogie-" in part else "fixed"
        want = "%s/%s__%s__%s.stl" % (GD, base, pose, colour)
        e = E1.get(body_ref)
        ok = body_ref == want and bool(e) and body_sha.startswith(e["sha16"]) and (R / body_ref).exists() and sha(R / body_ref) == body_sha
        return ok, "N12 gear %s %s (%s assembly-ready.ok %s)" % (body_ref, body_sha[:12], _IN["gear_round"], e["sha16"] if e else "NOT LISTED")
    r = N11.get((part, sc))
    ok = bool(r) and r["body_ref"] == body_ref and r["body_ref_sha256"] == body_sha
    return ok, "N11 kit-b18 row %s %s" % (r["body_ref"] if r else "MISSING", r["body_ref_sha256"][:12] if r else "-")


KRJ = json.loads(Path(__file__).with_name("kit-rows.json").read_text())
KRP = {str((R / r["registered"]).resolve()): r for r in KRJ["rows"]}
SUMS = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in (SB / "SHA256SUMS").read_text().splitlines() if ln.strip()))
ov = json.loads(Path(OV).read_text())
objs = ov["objects"]


def src_check(o, hrow=HROW):
    """-> (ok, reference text) for one kit mesh object of the blend: its source must be the kit row of its part and scene."""
    part, sc = o["name"][:-1].rsplit(" [", 1)
    p, s = o["source_path"], o["source_sha256"]
    file_ok = sha(p) == s
    k = KRP.get(str(Path(p).resolve()))
    if not k:
        return False, "NOT A KIT ROW (%s)" % rel(p)
    ok = (file_ok and s == k["registered_sha256"] and part in k["parts"] and sc in k["scenes"] and k["ok"]
          and k["print_file"] == print_part(part) and k["print_sha256"] == SUMS.get(k["print_file"]))
    if part in hrow:
        h = hrow[part]
        ok = ok and k["body_ref"] == h["path"] and k["body_ref_sha256"] == h["sha256"]
        ref = "handoff %s %s" % (h["path"], h["sha256"][:12])
    else:
        rok, ref = ref_check(part, sc, k["body_ref"], k["body_ref_sha256"])
        ok = ok and rok
    return ok, "kit row %s %s = %s %s in the body frame of %s (%s)" % (k["registered"], k["registered_sha256"][:12], SBN, k["print_file"],
                                                                        ref, k["deviation"]["class"])


def _geo(key):
    return key, geo(load(key[0]), load(key[1]))


L, rows = [], []
t0 = time.time()
MO = sorted((o for o in objs if o["type"] == "MESH"), key=lambda o: o["name"])
keys = sorted({(o["source_path"], str(SB / print_part(o["name"].rsplit(" [", 1)[0]))) for o in MO if (SB / print_part(o["name"].rsplit(" [", 1)[0])).exists()},
              key=lambda k: -os.path.getsize(k[0]))
import multiprocessing as mp
with mp.get_context("fork").Pool(int(os.environ.get("KM_JOBS", "6"))) as pool:
    GEO = dict(pool.map(_geo, keys, chunksize=1))
for o in MO:
    part = o["name"].rsplit(" [", 1)[0]
    sok, ref = src_check(o)
    pp = print_part(part)
    pf = SB / pp
    psha_ok = pf.exists() and SUMS.get(pp) == sha(pf)
    g = GEO.get((o["source_path"], str(pf)), dict(ok=False, facets=None, dvol_rel=None, dedge_max=None))
    ok = sok and psha_ok and g["ok"]
    rows.append(dict(object=o["name"], source=rel(o["source_path"]), source_sha256=o["source_sha256"], source_ok=sok, reference=ref,
                     print_part=SBN + "/" + pp, print_sha256=SUMS.get(pp), print_sha_ok=psha_ok,
                     geometry={k: v for k, v in g.items() if k not in ("R", "t")}, ok=ok))
cams = [o for o in objs if o["type"] != "MESH"]
cam_ok = len(cams) == 5 and all(CAM11.get(o["name"], {}).get("source_sha256") == o["source_sha256"] and sha(o["source_path"]) == o["source_sha256"] for o in cams)

# --- negative controls (each must FAIL)
ctl = []
o0 = next(o for o in objs if o["name"] == "aft-white [Stand]")
bad = dict(o0, source_sha256=("0" if o0["source_sha256"][0] != "0" else "1") + o0["source_sha256"][1:])
ctl.append(("flipped source sha (aft-white [Stand])", src_check(bad)[0]))
on = next(o for o in objs if o["name"] == "GP7270-InL-1 [Stand]")
n10n = str(R / N11[("GP7270-InL-1", "Stand")]["body_ref"])
ctl.append(("source rule: N10 display nacelle %s (no intake plug) as the GP7270-InL-1 [Stand] source" % rel(n10n),
            src_check(dict(on, source_path=n10n, source_sha256=sha(n10n)))[0]))
ctl.append(("geometry: N10 display nacelle %s vs %s GP7270-InL-1 print" % (rel(n10n), SBN), geo(load(n10n), load(SB / "GP7270-InL-1.stl"))["ok"]))
os_ = next(o for o in objs if o["name"] == "Stabilizer-L-3 [Stand]")
t1v = R / "n11/air/t1/vis/Stabilizer-L-3.stl"
if t1v.exists():
    ctl.append(("non-kit stabiliser (withdrawn t1/vis Stabilizer-L-3, T5/T6) as source", src_check(dict(os_, source_path=str(t1v), source_sha256=sha(t1v)))[0]))
A = load(os_["source_path"])
ctl.append(("mirrored partner: Stabilizer-L-3 kit row vs %s Stabilizer-R-3" % SBN, geo(A, load(SB / "Stabilizer-R-3.stl"))["ok"]))
Bp = load(SB / "Stabilizer-L-3.stl").copy()
v = Bp[len(Bp) // 2, 0].copy()
hit = np.all(Bp == v, axis=2)
nrm = np.cross(Bp[:, 1] - Bp[:, 0], Bp[:, 2] - Bp[:, 0])[hit.any(1)].astype(np.float64).sum(0)
Bp[hit] = (v + 0.05 * nrm / np.linalg.norm(nrm)).astype(np.float32)
ctl.append(("one shared vertex (%d corners) moved 0.05 mm along its normal (Stabilizer-L-3 print)" % hit.sum(), geo(A, Bp)["ok"]))


def ofacets(T):
    """oriented facet set (each triangle rotated so that its smallest corner comes first): equal sets = identical geometry."""
    T = np.ascontiguousarray(T, dtype=np.float32)
    ar, m = np.arange(len(T)), np.zeros(len(T), int)
    for i in (1, 2):
        a, b = T[ar, m], T[:, i]
        m = np.where((b[:, 0] < a[:, 0]) | ((b[:, 0] == a[:, 0]) & ((b[:, 1] < a[:, 1]) | ((b[:, 1] == a[:, 1]) & (b[:, 2] < a[:, 2])))), i, m)
    Q = np.ascontiguousarray(np.stack([T[ar, (m + j) % 3] for j in range(3)], 1)).reshape(len(T), -1)
    return np.unique(Q.view(np.dtype((np.void, 36))).ravel())


# superseded aft-white body: a real defect only if its oriented facet set differs from the kit's aft-white handoff row. A superseded file
# with the same facet set is the same geometry (kit-b18 T3oT1 keeps the run10/T1 white skin), so it is reported and not used.
PREM = []
cur = ofacets(load(R / HROW["aft-white"]["path"]))
for lab, sp in (("run10", "n11/air/t1/run10/aft-body-1.stl"), ("kit-b16 T3o", "n11/air/t1/w4/T3o/aft-body-1.stl")):
    if not (R / sp).exists():
        continue
    f = ofacets(load(R / sp))
    nd = len(np.setdiff1d(f, cur)) + len(np.setdiff1d(cur, f))
    if nd == 0:
        PREM.append("CONTROL PREMISE superseded %s %s (sha %s): oriented facet set = the %s aft-white row %s (sha %s), %d facets: identical "
                    "geometry, not a defect -> not used as a control" % (lab, sp, sha(R / sp)[:12], KT, HROW["aft-white"]["path"],
                                                                         HROW["aft-white"]["sha256"][:12], len(f)))
        continue
    ctl.append(("superseded %s aft-body-1 (%d oriented facets differ from the %s aft-white row) vs %s Fuselage-aft-1" % (lab, nd, KT, SBN),
                geo(load(R / sp), load(SB / "Fuselage-aft-1.stl"))["ok"]))
    break
n10s = R / "n10/air/a3/blend/airframe/Stabilizer-L-3.stl"
if n10s.exists() and HROW["Stabilizer-L-3"]["path"] != rel(n10s):
    ctl.append(("superseded stabiliser: N10 %s (the kit-b16 verbatim row) vs %s Stabilizer-L-3 print" % (rel(n10s), SBN),
                geo(load(n10s), load(SB / "Stabilizer-L-3.stl"))["ok"]))
d9w = R / "n11/gear/d9/prod/stl/body/WR-bogie-A__hang__alloy.stl"
ctl.append(("gear rule: d9 (N11) %s as the WR-bogie-A-alloy [Stand] reference" % rel(d9w), ref_check("WR-bogie-A-alloy", "Stand", rel(d9w), sha(d9w))[0]))
wk = next(o for o in objs if o["name"] == "WR-bogie-A-alloy [Stand]")
b18w = R / _IN["kitb18_stl_dir"] / "WR-bogie-A-3.stl"
ctl.append(("geometry: kit-b18 %s (N11 print, no r8 pads) vs the N12 WR-bogie-A-alloy [Stand] kit row" % rel(b18w),
            geo(load(wk["source_path"]), load(b18w))["ok"]))
s11 = N11[("stand-b10-s3c", "Stand")]
ctl.append(("stand rule: N11 s3c handoff row %s as the %s reference" % (s11["body_ref"], STAND_OBJ),
            s11["body_ref"] == HROW[STAND_OBJ]["path"] and s11["body_ref_sha256"] == HROW[STAND_OBJ]["sha256"]))
ctl_ok = all(not passed for _, passed in ctl)

n = len(rows)
nok = sum(r["ok"] for r in rows)
nsrc = sum(r["source_ok"] for r in rows)
ngeo = sum(r["geometry"]["ok"] for r in rows)
npsha = sum(r["print_sha_ok"] for r in rows)
uniq = len({r["source_sha256"] for r in rows})
pparts = sorted({r["print_part"] for r in rows})
kit_ok = sha(KIT) == kit_sha
overall = nok == n and cam_ok and ctl_ok and kit_ok and n == 115 and len(pparts) == 58
now = time.strftime("%Y-%m-%d %H:%M")
L.append("%s %s %s (%s): %d/%d kit objects of AirbusA380.blend source = their kit row (the %s print STL registered into the body frame, "
         "kit-rows.json; body-frame reference = the %s handoff row (7 rows), the N12 e1 gear reference or the N11 kit-b18 row); %d/%d match their %s print part "
         "(%d parts, sha = %s/SHA256SUMS) up to a proper rigid transform; negative controls %d/%d FAIL as required" % (
             "PASS" if overall else "FAIL", KT, kit_sha[:8], now, nok, n, SBN, KT, ngeo, n, SBN, len(pparts), SBN, sum(not p for _, p in ctl), len(ctl)))
fparts = sorted({r["object"].rsplit(" [", 1)[0] for r in rows if not r["ok"]})
if fparts:
    L[-1] += "; FAIL parts (Stand+Table): %s" % ", ".join(fparts)
L.append("checked: kit %s sha256 %s (%s); handoff %s sha256 %s; kit rows %s (%s); source ok %d/%d, print sha ok %d/%d, geometry ok %d/%d, "
         "unique source STLs %d, cameras %d (not kit parts) source = N11 objects-manifest %s; tolerances: |dA|/A, |dV|/V and inertia |dlambda|/lambda_max "
         "<= %g; after a proper (det +1) rigid fit every vertex within %g mm of the other mesh's vertices or surface, both ways; sorted edges <= %g mm "
         "when facet counts are equal" % (rel(KIT), sha(KIT), "ok" if kit_ok else "MISMATCH", rel(HO), sha(HO), _IN["kitrows_dir"], KRJ["verdict"],
                                          nsrc, n, npsha, n, ngeo, n, uniq, len(cams), "ok" if cam_ok else "MISMATCH", TOL_REL, TOL_D, TOL_E))
L.append("")
L.append("object | source sha256 | kit row: print part in the body frame of its reference | src | print part (%s) | facets source/print | dA/A | "
         "dV/V | dlambda | fit rot deg | max vertex->surface mm source->print / print->source | verdict" % SBN)
f1 = lambda x: "%.1e" % x if x is not None else "-"
for r in rows:
    g = r["geometry"]
    L.append("%s | %s %s | %s | %s | %s %s | %s | %s | %s | %s | %s | %s / %s | %s" % (
        r["object"], r["source"], r["source_sha256"], r["reference"], "ok" if r["source_ok"] else "BAD", r["print_part"],
        (r["print_sha256"] or "-")[:12], "/".join(map(str, g["facets"])) if g.get("facets") else "-", f1(g.get("darea_rel")),
        f1(g.get("dvol_rel")), f1(g.get("dlam_rel")), g.get("rot_deg", "-"), f1(g.get("dmax_body_to_print")), f1(g.get("dmax_print_to_body")),
        "PASS" if r["ok"] else "FAIL"))
L.append("")
for c in cams:
    L.append("%s | camera (not a kit part) | %s %s | N11 objects-manifest %s" % (c["name"], rel(c["source_path"]), c["source_sha256"][:12],
                                                                                "ok" if CAM11.get(c["name"], {}).get("source_sha256") == c["source_sha256"] else "BAD"))
L.append("")
seen = set()
for r in rows:
    g = r["geometry"]
    if r["ok"] or (r["source"], r["print_part"]) in seen or "verts" not in g:
        continue
    seen.add((r["source"], r["print_part"]))
    L.append("GEOMETRY DIFF %s vs %s: vertices off the other surface source %d (max %.3f mm, body-frame bbox %s) / print %d (max %.3f mm, "
             "body-frame bbox %s); facets %d/%d; volume %.2f/%.2f mm3; area %.2f/%.2f mm2" % (
                 r["source"], r["print_part"], g["vert_off_surface"][0], g["dmax_body_to_print"], g.get("off_body_bbox", "-"),
                 g["vert_off_surface"][1], g["dmax_print_to_body"], g.get("off_print_bbox_body_frame", "-"), g["facets"][0], g["facets"][1],
                 g["vol"][0], g["vol"][1], g["area"][0], g["area"][1]))
L.append("")
for name, passed in ctl:
    L.append("CONTROL %s: %s" % (name, "FAIL as required (NEGATIVE CONTROL OK)" if not passed else "PASSED (control broken)"))
L.extend(PREM)
L.append("print parts not in the blend (kit-only, not matched): " + ", ".join(sorted(k for k in SUMS if k.endswith(".stl") and SBN + "/" + k not in pparts)))
L.append("KIT-MATCH %s %s %s (%d/%d objects, %d print parts, controls %d/%d, %.0f s)" % ("PASS" if overall else "FAIL", KT, kit_sha[:8], nok, n,
                                                                                       len(pparts), sum(not p for _, p in ctl), len(ctl), time.time() - t0))
OUTF.write_text("\n".join(L) + "\n")
(OUTF.parent / "data").mkdir(exist_ok=True)
(OUTF.parent / "data/kit-match.json").write_text(json.dumps(dict(overall="PASS" if overall else "FAIL", kit=rel(KIT), kit_sha256=sha(KIT),
                                                                 handoff=rel(HO), handoff_sha256=sha(HO), kit_rows=_IN["kitrows_dir"], rows=rows,
                                                                 controls=[dict(control=c, passed=p) for c, p in ctl]), indent=1, default=str))
print("\n".join(L[:2]))
print("\n".join(l for l in L if l.startswith(("CONTROL", "KIT-MATCH", "GEOMETRY DIFF"))))
for r in rows:
    if not r["ok"]:
        g = r["geometry"]
        print("FAIL", r["object"], r["print_part"], "src", r["source_ok"], r["reference"], {k: (round(v, 7) if isinstance(v, float) else v)
                                                                                           for k, v in g.items() if k not in ("vol", "area")})
sys.exit(0 if overall else 1)
