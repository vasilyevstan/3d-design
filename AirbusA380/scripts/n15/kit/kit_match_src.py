"""N14 KIT-MATCH-SRC (N14 refs: P1F = n14/nose/p1f/run2/fore.3mf; gear = n14/gear/final/parts.json; STAND = n14/stand/c070/stand-print.stl)
N13 KIT-MATCH-SRC (kit-time subset of KIT-MATCH; the blend<->kit KIT-MATCH runs in the step-5 publish chain).
Every mesh part of every packed plate's source 3MF (the recipe the kit G-code was sliced from) must equal its release reference up to a
rigid transform, by exact surface invariants: facet count (raw, or
  excluding exactly-zero-area facets, which the slicer drops on import), area, signed volume, inertia eigenvalues about the centroid (rel <= 1e-6,
abs floor 1e-6). References: P1F, P2 = the CAD-gated unsliced build 3MF (n13/air/p1f/s1/fore.3mf, n13/air/p2/s1/P2.3mf), part by part
name; gear plates = every mesh instance vs the gear release manifest g6/run5/parts.json (stl path + sha256 re-hashed; parts absent from it
  are NOREF and FAIL);
P1A, P3, STAND = BYTE-ID to kit-n12 (inherits N12 KIT-MATCH), not re-read. Controls (must FAIL): P2 vs the K-BUMP build (0.05 skin bump);
P1F with one vertex of the first part moved 0.05 mm (in memory); G1A WL-rod vs the WR-fork reference.
usage: kit_match_src.py SPEC.json"""
import sys, re, json, zipfile, struct, os
import numpy as np
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/"
SPEC = json.load(open(sys.argv[1]))
def meshes3mf(path):
    z = zipfile.ZipFile(path); ms = z.read("Metadata/model_settings.config").decode(); out = {}
    for n in z.namelist():
        if not n.startswith("3D/Objects/"): continue
        x = z.read(n).decode()
        for oid, body in re.findall(r'<object id="(\d+)"[^>]*>(.*?)</object>', x, re.S):
            v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', body), float)
            t = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', body), int)
            out[(n, int(oid))] = (v, t)
    names = {}
    for ob in re.findall(r'<object id="\d+">.*?</object>', ms, re.S):
        for pid, pb in re.findall(r'<part id="(\d+)" subtype="normal_part".*?>(.*?)</part>', ob, re.S):
            sf = re.search(r'key="source_file" value="([^"]*)"', pb); nm = re.search(r'key="name" value="([^"]*)"', pb).group(1)
            names[int(pid)] = (sf.group(1) if sf else nm, nm)
    res = {}
    for (n, oid), m in out.items():
        if oid in names: res.setdefault(names[oid][0], []).append(m)
    return res
def stl(path):
    b = open(path, "rb").read()
    if b[:5] == b"solid" and b"facet" in b[:400]:
        v = np.array(re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", b), float).reshape(-1, 3, 3)
    else:
        n = struct.unpack("<I", b[80:84])[0]; a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
        v = a["v"].astype(float).reshape(-1, 3, 3)
    return v
def tri(m): v, t = m; return v[t]
def inv(T):
    n_raw = len(T); n_nz = int((np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 0).sum())
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; cr = np.cross(b - a, c - a); area = 0.5 * np.linalg.norm(cr, axis=1).sum()
    vol6 = np.einsum("ij,ij->i", a, np.cross(b, c)); V = vol6.sum() / 6
    C = ((a + b + c) / 4 * vol6[:, None]).sum(0) / (6 * V) if abs(V) > 1e-12 else np.zeros(3)
    a, b, c = a - C, b - C, c - C; S = np.zeros((3, 3))
    for i in range(3):
        for j in range(3):
            S[i, j] = (vol6 * (2 * (a[:, i] * a[:, j] + b[:, i] * b[:, j] + c[:, i] * c[:, j]) + a[:, i] * b[:, j] + a[:, j] * b[:, i] + a[:, i] * c[:, j] + a[:, j] * c[:, i] + b[:, i] * c[:, j] + b[:, j] * c[:, i])).sum() / 120
    I = np.trace(S) * np.eye(3) - S
    return np.array([n_raw, n_nz, area, V, *np.sort(np.linalg.eigvalsh(I))])
TOL = 1e-6   # tightened from 1e-5: at 1e-5 the K-BUMP control failed only on facet count (geometry 0.25x tol)
def xt(x, y): return float(np.max(np.abs(x[2:] - y[2:]) / np.maximum(TOL * np.abs(y[2:]), 1e-6)))
def eq(x, y): return np.all(np.abs(x[2:] - y[2:]) <= np.maximum(TOL * np.abs(y[2:]), 1e-6)) and (x[0] == y[0] or x[1] == y[1])
def merged(lst): return np.concatenate([tri(m) for m in lst])
cache = {}
def src_inv(p):
    if p not in cache: cache[p] = {k: inv(merged(v)) for k, v in meshes3mf(p).items()}
    return cache[p]
REFS = {"P1F": R + "n14/nose/p1f/run2/fore.3mf", "P2": R + "n13/air/p2/s1/P2.3mf"}   # N14: P1F = the CAD-gated nose build run2
GSTL = R + "n14/gear/final/stl/"
import hashlib
GREF, GSHA = {}, {}   # gear release manifest: g6/run5/parts.json (every part volume's stl + sha256)
for q in json.load(open(R + "n14/gear/final/parts.json"))["parts"] + [{"stl": R + "n14/stand/c070/stand-print.stl", "sha256": __import__("hashlib").sha256(open(R + "n14/stand/c070/stand-print.stl", "rb").read()).hexdigest()}]:
    for vv in q.get("vols", [{"stl": q["stl"], "sha256": q["sha256"]}]):
        b = os.path.basename(vv["stl"]); assert GSHA.get(b, vv["sha256"]) == vv["sha256"]; GREF[b], GSHA[b] = vv["stl"], vv["sha256"]
def check(slot, src, ref=None, plate=None):
    S = src_inv(src); rows, bad = [], []
    if slot in REFS or ref:
        Rf = src_inv(ref or REFS[slot])
        for k, x in S.items():
            y = Rf.get(k); ok = y is not None and eq(x, y); rows.append((k, ok)); bad += [] if ok else [k]
            if y is not None: WORST.append(xt(x, y))
        bad += ["missing:" + k for k in Rf if k not in S]
    else:
        ms = zipfile.ZipFile(src).read("Metadata/model_settings.config").decode()
        pr = re.findall(r"  <plate>.*?</plate>", ms, re.S)[plate - 1]; want = set()
        for oid in re.findall(r'key="object_id" value="(\d+)"', pr):
            ob = re.search(r'<object id="%s">(.*?)</object>' % oid, ms, re.S).group(1)
            want |= set(re.findall(r'key="source_file" value="([^"]*)"', ob))
        M = meshes3mf(src)
        for k in sorted(want):
            ref = GREF.get(k)
            if ref is None: rows.append((k, None)); bad.append("NOREF:" + k); continue
            if hashlib.sha256(open(ref, "rb").read()).hexdigest() != GSHA[k]: bad.append("REFSHA:" + k); continue
            y = inv(stl(ref))
            for m in M[k]:   # every instance of this part on any gear plate of this source, one mesh at a time
                x = inv(tri(m)); ok = eq(x, y); rows.append((k, ok)); bad += [] if ok else [k]; WORST.append(xt(x, y))
    return rows, bad
allbad = []; WORST = []
for p in SPEC["plates"]:
    if p["slot"] in ("P1A", "P3"): print("  %-5s BYTE-ID == kit-n12 (inherits N12 KIT-MATCH)" % p["slot"]); continue
    rows, bad = check(p["slot"], p["src"], plate=p["plate"])
    print("  %-5s %d parts matched %d, %s" % (p["slot"], len(rows), sum(1 for r in rows if r[1]), "OK" if not bad else "BAD %s" % bad[:8])); allbad += [(p["slot"], b) for b in bad]
print("GATE KIT-MATCH-SRC: every packed plate's source mesh == its release reference (rigid invariants 1e-6; worst %.3f x tol) -> %s" % (max(WORST), "PASS" if not allbad else "FAIL %d" % len(allbad)))
_, b1 = check("P2", REFS["P2"], ref=R + "n13/air/p2/k-bump/P2.3mf"); A, B = src_inv(REFS["P2"]), src_inv(R + "n13/air/p2/k-bump/P2.3mf")
print("CONTROL KIT-MATCH-SRC-P2-vs-KBUMP: %d parts differ, geometry %.2f x tol -> %s" % (len(b1), max(xt(A[k], B[k]) for k in A), "FAIL (as required) NEGATIVE CONTROL OK" if b1 else "PASS -> NEGATIVE CONTROL BROKEN"))
m = meshes3mf(REFS["P1F"]); k0 = sorted(m)[0]; v, t = m[k0][0]; v = v.copy(); i = t[0, 0]
nrm = np.cross(v[t[0, 1]] - v[i], v[t[0, 2]] - v[i]); v[i] += 0.05 * nrm / np.linalg.norm(nrm)
x = inv(np.concatenate([tri((v, t))] + [tri(q) for q in m[k0][1:]])); y = src_inv(REFS["P1F"])[k0]
print("CONTROL KIT-MATCH-SRC-P1F-vertex-0.05: %s %.1f x tol -> %s" % (k0, xt(x, y), "FAIL (as required) NEGATIVE CONTROL OK" if not eq(x, y) else "PASS -> NEGATIVE CONTROL BROKEN"))
s = [p for p in SPEC["plates"] if p["slot"] == "G1A"][0]["src"]; x = src_inv(s).get("WL-rod__alloy.stl"); y = inv(stl(GSTL + "WR-fork__alloy.stl"))
print("CONTROL KIT-MATCH-SRC-G1A-WLrod-vs-WRfork -> %s" % ("FAIL (as required) NEGATIVE CONTROL OK" if x is None or not eq(x, y) else "PASS -> NEGATIVE CONTROL BROKEN"))
sys.exit(0 if not allbad else 1)
