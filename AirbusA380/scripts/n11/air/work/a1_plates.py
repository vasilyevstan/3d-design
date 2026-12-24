"""A1: N9 P2 (flying surfaces) and P3 (engines) + N-doors at x1.25, N9 per-object orientation and layout scaled x1.25 about the plate footprint centre."""
import zipfile, re, numpy as np, sys, json, os
R9 = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air/air-prep/work/n9x125.npz"
sys.path.insert(0, "work"); import air3mf
z = zipfile.ZipFile(air3mf.REPO3MF)
top = z.read("3D/3dmodel.model").decode(); ms = z.read("Metadata/model_settings.config").decode()
def mat(s): a = np.array(s.split(), float); return a[:9].reshape(3, 3), a[9:]
items = {o: mat(t) for o, t in re.findall(r'<item objectid="(\d+)"[^>]*transform="([^"]*)"', top)}
objs = dict(re.findall(r'<object id="(\d+)"[^>]*>\s*<components>(.*?)</components>', top, re.S))
cfg = {}
for oid, b in re.findall(r'<object id="(\d+)">(.*?)</object>', ms, re.S):
    head = b.split("<part")[0]; kv = dict(re.findall(r'key="(\w+)" value="([^"]*)"', head))
    parts = [(pid, st, dict(re.findall(r'key="(\w+)" value="([^"]*)"', pb))) for pid, st, pb in re.findall(r'<part id="(\d+)" subtype="(\w+)"[^>]*>(.*?)</part>', b, re.S)]
    cfg[oid] = (kv, parts)
cache = {}
def obj_tris(oid):
    out = []
    Mi, ti = items[oid]
    kv, parts = cfg[oid]
    for k, (path, cid, tr) in enumerate(re.findall(r'p:path="([^"]*)" objectid="(\d+)"[^>]*transform="([^"]*)"', objs[oid])):
        if path not in cache: cache[path] = z.read(path.lstrip("/")).decode()
        mm = re.search(r'<object id="%s"[^>]*>.*?<vertices>(.*?)</vertices>.*?<triangles>(.*?)</triangles>' % cid, cache[path], re.S)
        V = np.array(re.findall(r'x="([^"]+)" y="([^"]+)" z="([^"]+)"', mm[1]), float)
        T = np.array(re.findall(r'v1="(\d+)" v2="(\d+)" v3="(\d+)"', mm[2]), int)
        Mc, tc = mat(tr); W = (V@Mc+tc)@Mi+ti
        pid, st, pk = parts[k] if k < len(parts) else (cid, "normal_part", {})
        ex = pk.get("extruder", kv.get("extruder", "1"))
        out.append(dict(name=pk.get("name", kv["name"]), tri=W[T], extruder=ex, subtype=st))
    return kv, out
NAME = {v[0]["name"]: k for k, v in cfg.items()}
PLATES = {2: ["Forward-spar", "Aft-spar", "Tail-spar", "Wing-L", "Stabilizer-L", "Wing-R", "Stabilizer-R"],
          3: ["GP7270-InL", "GP7270-OutL", "GP7270-InR", "GP7270-OutR", "N-doors"]}
S = 1.25; spec = {}; WBODY = {}
OUTD = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "a1"
for pl, names in PLATES.items():
    got = [(n,)+obj_tris(NAME[n]) for n in names]
    if pl == 3:   # N-doors from the N9 stand plate: put it beside the engines (own plate col/row offset differs)
        eng = np.concatenate([p["tri"].reshape(-1, 3) for g in got[:4] for p in g[2]])
        nd = got[4][2][0]; v = nd["tri"].reshape(-1, 3)
        nd["tri"] = nd["tri"]-np.array([v[:, 0].min()-eng[:, 0].max()-8, v[:, 1].min()-eng[:, 1].min(), 0])
    allv = np.concatenate([p["tri"].reshape(-1, 3) for g in got for p in g[2]])
    c = (allv.min(0)+allv.max(0))/2; c[2] = 0
    objects = []
    for n, kv, parts in got:
        dy = {"Wing-R": -12, "Wing-L": 6, "Stabilizer-L": 6, "Forward-spar": 18, "Aft-spar": 18, "Tail-spar": 18, "Stabilizer-R": 18}.get(n, 0) if pl == 2 else 0
        for p in parts: p["tri"] = (p["tri"]-c)*S+np.array([128, 128+dy, 0])
        if "--tail" in sys.argv and pl == 2 and n.startswith("Stabilizer"):   # N11 section 2: T5/T6 on the stabilisers (tail_detail.py), body frame via ICP
            import tail_detail as TD
            if "--t6-notch-w" in sys.argv: TD.T6_NOTCH_W = float(sys.argv[sys.argv.index("--t6-notch-w")+1])
            Rb, tb, res = TD.fit_body_to_bed(np.load(R9)[n + "-3"], parts[0]["tri"])
            print(n, "body->P2 ICP residual %.2e" % res); assert res < 1e-3 and len(parts) == 1
            parts[0]["tri"] = TD.apply_stab(n, parts[0]["tri"], Rb, tb)
            spec.setdefault("tail_detail", {})[n] = dict(R=Rb.tolist(), t=tb.tolist(), residual=res)
        if n == "N-doors" and os.environ.get("NDOOR_BODY"):   # B11: door piece + rails + aft panel, body frame -> P3 pose (Kabsch on the N9 door mesh)
            from scipy.spatial import cKDTree
            Bu = np.unique(np.load(R9)["N-doors"].reshape(-1, 3).round(5), axis=0); Pu = np.unique(parts[0]["tri"].reshape(-1, 3).round(5), axis=0)
            def kab(A, B):
                ma, mb_ = A.mean(0), B.mean(0); U_, _, Vt = np.linalg.svd((A-ma).T@(B-mb_)); return U_@np.diag([1, 1, np.linalg.det(U_@Vt)])@Vt, ma, mb_
            best = None   # init from principal axes (all sign flips), refine by ICP on unique vertices
            def pax(A): w, v = np.linalg.eigh(np.cov((A-A.mean(0)).T)); return v
            Va, Vb = pax(Bu), pax(Pu); tp = cKDTree(Pu)
            for sx in (1, -1):
                for sy in (1, -1):
                    for sz in (1, -1):
                        Rk = Va@np.diag([sx, sy, sz])@Vb.T
                        if np.linalg.det(Rk) < 0: continue
                        mb, mp = Bu.mean(0), Pu.mean(0)
                        for it in range(60):
                            d, j = tp.query((Bu-mb)@Rk+mp); Rk, mb, mp = kab(Bu, Pu[j])
                        d, j = tp.query((Bu-mb)@Rk+mp)
                        if best is None or d.max() < best[0]: best = (d.max(), Rk, mb, mp)
            res, Rk, mb, mp = best; Bd = Bu
            print("N-doors body->P3 ICP residual %.2e (unique verts %d / %d)" % (res, len(Bu), len(Pu))); assert res < 1e-3
            if 0:
              mb, mp = Bd.mean(0), Pd.mean(0); U_, _, Vt = np.linalg.svd((Bd-mb).T@(Pd-mp)); Rk = U_@np.diag([1, 1, np.linalg.det(U_@Vt)])@Vt
            NEW = np.load(os.environ["NDOOR_BODY"])["tri"]; parts[0]["tri"] = (NEW.reshape(-1, 3)-mb)@Rk+mp; parts[0]["tri"] = parts[0]["tri"].reshape(-1, 3, 3)
            spec["ndoor_kabsch"] = dict(R=Rk.tolist(), mb=mb.tolist(), mp=mp.tolist(), residual=float(res))
        if "--chamfer" in sys.argv and pl == 2 and n in ("Wing-R", "Wing-L"):   # B6 D1: WR/WL key chamfer leg 0.88, in the body frame
            import chamfer
            wp = json.load(open("a1/P2/wing-place.json"))[n]; Rw = np.array(wp["R_body_to_bed"]); tw = np.array(wp["t"])
            L = float(sys.argv[sys.argv.index("--chamfer")+1])
            vols = {i: (p["tri"]-tw)@Rw for i, p in enumerate(parts)}
            vols, ci = chamfer.apply(vols, ("WR",) if n == "Wing-R" else ("WL",), L)
            for i, p in enumerate(parts): p["tri"] = vols[i]@Rw.T+tw
            WBODY[n] = np.concatenate(list(vols.values()))
            spec.setdefault("chamfer", {}).update({kk: dict(vv, host_part=parts[int(vv["host"])]["name"]) for kk, vv in ci.items()})
        st = {k: v for k, v in kv.items() if k not in ("name",)}
        if "--stab8" in sys.argv and n.startswith("Stabilizer"): st["sparse_infill_density"] = "8%"   # A2 N-CG means 2
        objects.append(dict(name=n, settings=st, parts=parts, plate=1))
    allv = np.concatenate([p["tri"].reshape(-1, 3) for o in objects for p in o["parts"]])
    lo, hi = allv.min(0), allv.max(0); marg = min(lo[0], lo[1], 256-hi[0], 256-hi[1])
    spec[pl] = dict(lo=lo.round(3).tolist(), hi=hi.round(3).tolist(), margin=round(float(marg), 3))
    print("P%d" % pl, spec[pl]); assert marg >= 3.0 and hi[2] < 256
    import pathlib; pathlib.Path("%s/P%d" % (OUTD, pl)).mkdir(parents=True, exist_ok=True)
    air3mf.write("%s/P%d/P%d.3mf" % (OUTD, pl, pl), objects, {1: {2: "P2 flying surfaces", 3: "P3 powerplants + N-doors"}[pl]})
if "--tail" in sys.argv:
    import tail_detail as TD; spec["tail_info"] = TD.INFO; json.dump(TD.LINES, open("%s/tail-lines-p2.json" % OUTD, "w"), indent=0)
json.dump(spec, open("%s/plates-spec.json" % OUTD, "w"), indent=1)
if WBODY: np.savez("%s/wings-body.npz" % OUTD, **WBODY)   # B6: chamfered wings in the body frame (socket re-extraction)
