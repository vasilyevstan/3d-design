"""G-DIFF v2 (lead N11-lead-chal-air, G-DIFF ruling, option A amended). All clauses: candidate C against s3a A. Pad top = 61.08.
 1 in band Z 54.08..61.08: CAD XOR depth normal to the surface <= 0.09
 2 out of band, CAD: each side (C-A, A-C), below 54.08 and above 61.08: depth <= 0.05 and volume <= 0.05 mm3
 3 out of band, deposited (bead-union XOR per layer, declared widths, model roles): Z > 61.22 <= 0.03 mm2;
   Z < 54.08 <= 0.10 mm2 with at most 3 layers > 0.01 mm2, all at Z >= 53.60
 4 peg function: PEG-FIT X/Y, S-AXIS (seat pitch, roll, dx, dz) and S-YAW (free/fixed psi, slack0, fixed slack0) equal to A within 0.001
usage: g_diff_v2.py A_WORLD C_WORLD LABEL [--dep A_SLICED C_SLICED] [--sock A_JSON C_JSON] [--expect-fail]
Clauses whose inputs are not given are printed N/A (a control may bind on any one failing clause; the candidate must give all four)."""
import sys, hashlib, json, zipfile, collections, numpy as np, trimesh, manifold3d as md, shapely as sh
sys.path.insert(0, "../work"); sys.path.insert(0, "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/work")
ZB, PT = 54.08, 61.08
a_, c_, lab = sys.argv[1:4]; EF = "--expect-fail" in sys.argv
def opt(k): return sys.argv[sys.argv.index(k)+1:sys.argv.index(k)+3] if k in sys.argv else None
for f in (a_, c_): print(lab, "INPUT %s sha256 %s" % (f, hashlib.sha256(open(f, "rb").read()).hexdigest()[:16]))
A = trimesh.load(a_, force="mesh"); C = trimesh.load(c_, force="mesh")
M = lambda m: md.Manifold(md.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
mA, mC = M(A), M(C)
def tm(x):
    o = x.to_mesh(); return trimesh.Trimesh(np.asarray(o.vert_properties)[:, :3], np.asarray(o.tri_verts), process=False)
def crop(m, b):
    T = m.vertices[m.faces]; k = ((T >= b[0] - 1.0) & (T <= b[1] + 1.0)).all(2).any(1); return m.submesh([np.nonzero(k)[0]], append=True)
def cp(m, p): return np.concatenate([trimesh.proximity.closest_point(m, p[i:i + 4000])[1] for i in range(0, len(p), 4000)]) if len(p) else np.zeros(0)
BIG = 1e4
def slab(lo, hi): return md.Manifold.cube((2*BIG, 2*BIG, hi-lo)).translate((-BIG, -BIG, lo))
REG = {"below": slab(-BIG, ZB), "band": slab(ZB, PT), "above": slab(PT, BIG)}
res = {}
for side, X, src, oth in (("C-A", mC - mA, C, A), ("A-C", mA - mC, A, C)):
    for rg, S in REG.items():
        P = X ^ S; v = P.volume(); d = 0.0; at = None
        if v > 1e-9:
            T = tm(P); b = T.bounds; pts = np.vstack([T.vertices, trimesh.sample.sample_surface_even(T, 40000)[0]])
            s_ = crop(src, b); o_ = crop(oth, b); on = pts[cp(s_, pts) < 1e-4]
            if len(on): do = cp(o_, on); k = int(np.argmax(do)); d, at = float(do[k]), np.round(on[k], 3).tolist()
        res[(side, rg)] = (v, d, at); print(lab, "CAD XOR %s %-5s vol %.4f mm3 depth %.4f at %s" % (side, rg, v, d, at))
c1 = max(res[(s, "band")][1] for s in ("C-A", "A-C")); ok1 = c1 <= 0.09
ob = [(s, r) + res[(s, r)][:2] for s in ("C-A", "A-C") for r in ("below", "above")]
ok2 = all(v <= 0.05 and d <= 0.05 for _, _, v, d in ob); w2 = max(ob, key=lambda q: max(q[2]/0.05, q[3]/0.05))
print("%s CLAUSE 1 in-band depth %.4f (<= 0.09) -> %s" % (lab, c1, "PASS" if ok1 else "FAIL"))
print("%s CLAUSE 2 out-of-band CAD worst %s %s vol %.4f depth %.4f (each <= 0.05) -> %s" % (lab, w2[0], w2[1], w2[2], w2[3], "PASS" if ok2 else "FAIL"))
ok3 = ok4 = None
if opt("--dep"):
    from dep_read import moves, is_aux
    def layers(f):
        raw = zipfile.ZipFile(f).read("Metadata/plate_1.gcode"); print(lab, "INPUT", f, "plate_1.gcode sha256", hashlib.sha256(raw).hexdigest()[:16])
        L = collections.defaultdict(list)
        for i, obj, z, h, role, tool, w, e, path in moves(raw):
            if is_aux(role): continue
            L[round(z, 3)].append(sh.buffer(sh.LineString(path[:, :2] if path.shape[1] > 2 else path), w/2, quad_segs=6))
        return L
    a, c = (layers(f) for f in opt("--dep")); rows = []
    for z in sorted(set(a) | set(c)):
        rows.append((z, sh.symmetric_difference(sh.union_all(a.get(z, [])), sh.union_all(c.get(z, []))).area))
    up = [r for r in rows if r[0] > 61.22]; lo = [r for r in rows if r[0] < ZB]
    mu = max(up, key=lambda r: r[1]); ml = max(lo, key=lambda r: r[1]); hot = [r for r in lo if r[1] > 0.01]
    ok3 = mu[1] <= 0.03 and ml[1] <= 0.10 and len(hot) <= 3 and all(r[0] >= 53.60 for r in hot)
    print("%s CLAUSE 3 deposited: Z > 61.22 %d layers max %.4f mm2 at Z %.2f (<= 0.03); Z < 54.08 %d layers max %.4f at Z %.2f (<= 0.10), layers > 0.01: %d at Z %s (<= 3, all >= 53.60) -> %s" % (
        lab, len(up), mu[1], mu[0], len(lo), ml[1], ml[0], len(hot), [r[0] for r in hot], "PASS" if ok3 else "FAIL"))
if opt("--sock"):
    ja, jc = (json.load(open(f)) for f in opt("--sock"))
    def flat(j):
        s = j["syaw"]["stand"]; e = j["seat"]
        return {"PEG-FIT X": j["peg_fit"]["X"], "PEG-FIT Y": j["peg_fit"]["Y"], "S-AXIS pitch": e["pitch_world"], "S-AXIS roll": e["roll_worst"],
                "S-AXIS dx": e["dx"], "S-AXIS dz": e["dz"], "S-YAW psi+": s["free"][0], "S-YAW psi-": s["free"][1], "S-YAW fixed+": s["fixed"][0],
                "S-YAW fixed-": s["fixed"][1], "S-YAW slack0": s["slack0"], "S-YAW fixed slack0": s["fixed_slack0"]}
    fa, fc = flat(ja), flat(jc); dd = {k: (abs(fc[k]-fa[k]) if fc[k] is not None and fa[k] is not None else float('inf')) for k in fa}; kw = max(dd, key=dd.get); ok4 = all(v <= 0.001 for v in dd.values()) and not jc["syaw"]["stand"]["nofit"]; nf = jc["syaw"]["stand"]["nofit"]; print("%s CLAUSE 4 note: S-YAW no-fit in C = %s (None reading = no seated pose = inf delta)" % (lab, nf))
    print("%s CLAUSE 4 peg function: worst |delta| %s %.5f (A %s, C %s); all %d readings within 0.001: %s -> %s" % (lab, kw, dd[kw], fa[kw], fc[kw], len(dd), ok4, "PASS" if ok4 else "FAIL"))
    for k in fa: print("   %-18s A %s C %s d %s" % (k, fa[k], fc[k], dd[k]))
cl = [x for x in (ok1, ok2, ok3, ok4) if x is not None]; ok = all(cl)
print("%s G-DIFF v2 %s: clauses %s -> %s" % ("CONTROL" if EF else "GATE", lab, ["PASS" if x else "FAIL" if x is not None else "N/A" for x in (ok1, ok2, ok3, ok4)], "PASS" if ok else "FAIL"))
if EF: print("NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN")
