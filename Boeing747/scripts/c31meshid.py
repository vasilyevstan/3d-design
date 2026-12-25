"""C31b mesh identity of plate objects between two 3MF projects (the Bambu CLI is not byte-deterministic on every plate, so a
rerun proof is a MESH proof).

Per object name on the plate (prefixes PJT_ / PJS31_ dropped), per part (normal / modifier / enforcer / blocker, in order):
  EXACT     canonical triangle sets equal (vertices rounded 1e-4, each triangle rotated to its smallest vertex, rows sorted);
  RETRI     same vertex set (KD-tree 1e-5 both ways), same signed volume (1e-6 relative), and the triangles present in only one mesh
            are all coplanar and cover the same region (symmetric difference area <= 1e-8): one planar face triangulated differently;
  DIFF      anything else.
Gate MESH-ID: every object EXACT or RETRI, and the same object set.  The item placement is reported (INFO: a packed plate sits at
its grid offset).  --expect-diff=NAME,... names objects that must be DIFF (the change); they then must not be EXACT/RETRI.
Control (must FAIL): MI-c1 the first object's normal part with one vertex moved 0.01 mm.
usage: c31meshid.py A.3mf[:plate] B.3mf[:plate] LABEL [--expect-diff=a,b] [--json=OUT]
"""
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import Polygon
from shapely.ops import unary_union

NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
      "p": "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"}
A_, B_, LABEL = sys.argv[1:4]
OPT = dict(a[2:].split("=", 1) for a in sys.argv[4:] if a.startswith("--") and "=" in a)
EXPECT = set(filter(None, OPT.get("expect-diff", "").split(",")))
LINES, NFAIL = [], [0]


def mat(s):
    v = [float(x) for x in s.split()] if s else [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]
    M = np.eye(4); M[:3, :3] = np.array(v[:9]).reshape(3, 3).T; M[:3, 3] = v[9:12]
    return M


def meshes(z, path):
    root = ET.fromstring(z.read(path)); out = {}
    for o in root.iter("{%s}object" % NS["m"]):
        m = o.find("m:mesh", NS)
        if m is not None:
            V = np.array([[float(v.get(k)) for k in "xyz"] for v in m.find("m:vertices", NS)])
            T = np.array([[int(t.get(k)) for k in ("v1", "v2", "v3")] for t in m.find("m:triangles", NS)])
            out[o.get("id")] = ("mesh", V, T)
        else:
            out[o.get("id")] = ("comp", [(c.get("{%s}path" % NS["p"]) or path, c.get("objectid"), mat(c.get("transform")))
                                         for c in o.find("m:components", NS)])
    return root, out


def flat(z, cache, path, oid, M):
    if path not in cache:
        cache[path] = meshes(z, path)[1]
    e = cache[path][oid]
    if e[0] == "mesh":
        V = (M @ np.c_[e[1], np.ones(len(e[1]))].T).T[:, :3]
        return [V[e[2]]]
    out = []
    for p, cid, C in e[1]:
        out += flat(z, cache, p.lstrip("/"), cid, M @ C)
    return out


def meta(el):
    return {m.get("key"): m.get("value") for m in el.findall("metadata")}


def load(arg):
    f, _, plate = arg.partition(":")
    z = zipfile.ZipFile(f)
    root, objs = meshes(z, "3D/3dmodel.model")
    cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
    names = {o.get("id"): meta(o).get("name", o.get("id")) for o in cfg.findall("object")}
    partmeta = {o.get("id"): [(p.get("subtype"), meta(p).get("name")) for p in o.findall("part")] for o in cfg.findall("object")}
    ids = None
    if plate:
        for p in cfg.findall("plate"):
            if meta(p).get("plater_id") == plate:
                ids = {mi.find("metadata[@key='object_id']").get("value") for mi in p.findall("model_instance")}
    res, cache = {}, {}
    for it in root.find("m:build", NS):
        oid = it.get("objectid")
        if ids is not None and oid not in ids:
            continue
        e = objs[oid]
        comps = e[1] if e[0] == "comp" else [("3D/3dmodel.model", oid, np.eye(4))]
        parts = []
        for i, (p, cid, C) in enumerate(comps):
            T = np.concatenate(flat(z, cache, p.lstrip("/"), cid, C))
            sub = partmeta.get(oid, [])[i][0] if i < len(partmeta.get(oid, [])) else None
            parts.append((sub, T))
        nm = re.sub(r"^PJT_|^PJS31_", "", names.get(oid, oid))
        res[nm] = dict(parts=parts, transform=mat(it.get("transform")))
    return res


def canon(T):
    r = np.round(T, 4) + 0.0
    k = np.array([min(range(3), key=lambda i: tuple(tr[i])) for tr in r])
    r = np.stack([r[np.arange(len(r)), (k + j) % 3] for j in range(3)], 1)
    t = r.reshape(-1, 9)
    return t[np.lexsort(t.T[::-1])]


def vol(T):
    return float(np.einsum("ij,ij->i", T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)


def compare(Ta, Tb):
    ca, cb = canon(Ta), canon(Tb)
    if ca.shape == cb.shape and np.array_equal(ca, cb):
        return "EXACT", {}
    va, vb = np.unique(np.round(Ta.reshape(-1, 3), 6), axis=0), np.unique(np.round(Tb.reshape(-1, 3), 6), axis=0)
    dab = cKDTree(vb).query(va)[0].max(); dba = cKDTree(va).query(vb)[0].max()
    V0, V1 = vol(Ta), vol(Tb)
    ka, kb = {tuple(r) for r in ca}, {tuple(r) for r in cb}
    oa = [np.array(r).reshape(3, 3) for r in ka - kb]; ob = [np.array(r).reshape(3, 3) for r in kb - ka]
    info = dict(vertex_hausdorff=round(float(max(dab, dba)), 7), volume=[round(V0, 6), round(V1, 6)], only_a=len(oa), only_b=len(ob))
    if max(dab, dba) > 1e-5 or abs(V0 - V1) > 1e-6 * max(1.0, abs(V0)) or not oa or not ob:
        return "DIFF", info
    allt = np.array(oa + ob)
    c = allt.reshape(-1, 3).mean(0)
    n = np.cross(allt[0, 1] - allt[0, 0], allt[0, 2] - allt[0, 0]); n = n / np.linalg.norm(n)
    off = np.abs((allt.reshape(-1, 3) - c) @ n).max()
    info["coplanar_offset"] = round(float(off), 8)
    if off > 1e-5:
        return "DIFF", info
    u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
    pr = lambda t: Polygon([((p - c) @ u, (p - c) @ w) for p in t])
    pa, pb = unary_union([pr(t) for t in oa]), unary_union([pr(t) for t in ob])
    sd = pa.symmetric_difference(pb).area
    info.update(region_area=round(pa.area, 6), sym_diff=float(sd))
    return ("RETRI" if sd <= 1e-8 else "DIFF"), info


def run(A, B, tag):
    ok_all, rows = True, {}
    if set(A) != set(B):
        ok_all = False
        rows["_objects"] = dict(only_a=sorted(set(A) - set(B)), only_b=sorted(set(B) - set(A)))
    for nm in sorted(set(A) & set(B)):
        pa, pb = A[nm]["parts"], B[nm]["parts"]
        res = []
        if len(pa) != len(pb):
            res.append(("DIFF", dict(n_parts=[len(pa), len(pb)])))
        else:
            for (sa, Ta), (sb, Tb) in zip(pa, pb):
                v, inf = compare(Ta, Tb) if sa == sb and Ta.shape == Tb.shape else ("DIFF", dict(subtype=[sa, sb], ntri=[len(Ta), len(Tb)]))
                res.append((v, dict(inf, subtype=sa)))
        verdict = "DIFF" if any(v == "DIFF" for v, _ in res) else ("RETRI" if any(v == "RETRI" for v, _ in res) else "EXACT")
        want_diff = nm in EXPECT
        good = (verdict == "DIFF") if want_diff else verdict in ("EXACT", "RETRI")
        ok_all &= good
        rows[nm] = dict(verdict=verdict, expect="DIFF" if want_diff else "same", ok=good, parts=res,
                        placement_equal=bool(np.allclose(A[nm]["transform"], B[nm]["transform"], atol=1e-3)))
    return ok_all, rows


def say(s):
    LINES.append(s); print(s, flush=True)


A, B = load(A_), load(B_)
ok, rows = run(A, B, LABEL)
cnt = {k: sum(1 for r in rows.values() if isinstance(r, dict) and r.get("verdict") == k) for k in ("EXACT", "RETRI", "DIFF")}
say(f"GATE MESH-ID {LABEL}: {'PASS' if ok else 'FAIL'} {len([r for r in rows if not r.startswith('_')])} objects: EXACT {cnt['EXACT']}, "
    f"RETRI {cnt['RETRI']}, DIFF {cnt['DIFF']} (expected DIFF {sorted(EXPECT) or 'none'})")
for nm, r in rows.items():
    if nm.startswith("_"):
        say(f"  objects differ: {r}")
        continue
    extra = "; ".join(f"{p[1].get('subtype')}: {p[0]} {({k: v for k, v in p[1].items() if k != 'subtype'})}" for p in r["parts"] if p[0] != "EXACT")
    say(f"  {nm}: {r['verdict']} ({'ok' if r['ok'] else 'NOT OK'}; placement {'equal' if r['placement_equal'] else 'differs'}) {extra}")
NFAIL[0] += 0 if ok else 1
# control: one vertex moved 0.01 mm in A's first same-expected object
nm0 = next(n for n in sorted(set(A) & set(B)) if n not in EXPECT)
Ac = {n: dict(v) for n, v in A.items()}
T0 = Ac[nm0]["parts"][0][1].copy(); T0[0, 0, 0] += 0.01
Ac[nm0] = dict(Ac[nm0], parts=[(Ac[nm0]["parts"][0][0], T0)] + Ac[nm0]["parts"][1:])
okc, _ = run(Ac, B, LABEL)
say(f"CONTROL MI-c1 {LABEL}: {'NEGATIVE CONTROL OK (gate FAILS)' if not okc else 'CONTROL DID NOT FAIL'} {nm0} one vertex +0.01 x")
NFAIL[0] += 0 if not okc else 1
if "json" in OPT:
    with open(OPT["json"], "w") as fh:
        json.dump(dict(label=LABEL, a=A_, b=B_, ok=ok, rows=rows, lines=LINES,
                       sha_a=hashlib.sha256(open(A_.partition(":")[0], "rb").read()).hexdigest(),
                       sha_b=hashlib.sha256(open(B_.partition(":")[0], "rb").read()).hexdigest()), fh, indent=1, default=str)
sys.exit(1 if NFAIL[0] else 0)
