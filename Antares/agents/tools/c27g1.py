"""G27 (round 18 c27): the bonnet-to-screen line at the audited photo-side camera, with its guards.

  python3 c27g1.py mtop PALETTE_photo-side.png OUT.json          model silhouette top v per u (alpha > 128) and the photo top
  Blender -b X.blend --python c27g1.py -- hit MTOP.json OUT.json   ray-cast every silhouette pixel: object, (x, y, z), dv/dz, e
  Blender -b X.blend --python c27g1.py -- probe OUT.json           G27-E edge/shut rows, G27-P intersections, manifold, slots, join
  python3 c27g1.py front PALETTE_photo-front.png OUT.json         G27-F: trace-to-model-edge distance per line, lip band rows
  python3 c27g1.py gate NEW_DIR C23_DIR [--hash NEW C23] [--out J]  NEW_DIR/C23_DIR hold hit.json, probe.json, front.json

e = (v_model - v_photo)/(dv/dz) in finished mm, + = the model must rise. Ported from the lead's c27 top.py and hit2.py.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "..", "ref")
sys.path.insert(0, HERE)
CHANGED = ("Bonnet skin", "Cowl louvre panel", "Cowl louvre ribs", "Cowl louvre ledge", "L cowl", "R cowl")


def mtop(png, out):
    import numpy as np
    from PIL import Image
    L = json.load(open(os.path.join(REF, "lines", "photo-side.json")))["lines"]
    o = np.array(L["outline"]["pts"]); rf = np.array(L["roof"]["pts"])
    a = np.array(Image.open(png))[..., 3] > 128

    def ptop(u):
        vs = []
        for i in range(len(o)):
            p, q = o[i], o[(i + 1) % len(o)]
            if (p[0] - u) * (q[0] - u) <= 0 and p[0] != q[0]:
                vs.append(p[1] + (u - p[0]) / (q[0] - p[0]) * (q[1] - p[1]))
        r = np.interp(u, rf[:, 0], rf[:, 1]) if rf[0, 0] <= u <= rf[-1, 0] else np.nan
        c = [v for v in vs + [r] if v == v]
        return min(c) if c else float("nan")
    res = {}
    for u in range(300, 3240, 10):
        c = np.where(a[:, u])[0]
        if len(c): res[str(u)] = [int(c.min()), float(ptop(u))]
    json.dump(res, open(out, "w"))
    print("mtop", len(res))


def hit(mt, out):
    import bpy, numpy as np, compare
    from mathutils import Vector
    cam = json.load(open(os.path.join(REF, "cameras", "photo-side.json")))
    mt = json.load(open(mt)); dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene
    res = []
    for u, (v, vp) in mt.items():
        o, d = compare.cam_ray(cam, (float(u), v + 1.5))
        r = sc.ray_cast(dg, Vector(o), Vector(d))
        if not r[0]: continue
        P = np.array(r[1])
        a = compare.project(cam, np.array([P]))[0][0]; b = compare.project(cam, np.array([P + [0, 0, 1.0]]))[0][0]
        dvdz = float(a[1] - b[1])
        res.append([int(u), v, vp, r[4].name, *[round(float(c), 3) for c in P], round(dvdz, 2), round((v - vp) / dvdz, 3) if vp == vp else None])
    json.dump(res, open(out, "w"), indent=0)
    print("hit", len(res))


def probe(out):
    import bpy, bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); sc = bpy.context.scene

    def down(x, y, want=None):
        o = Vector((x, y, 60)); hs = []
        for _ in range(12):
            r = sc.ray_cast(dg, o, Vector((0, 0, -1)))
            if not r[0] or r[1].z < 20: break
            if want is None or r[4].name == want: hs.append((r[1].z, r[4].name))
            o = r[1] - Vector((0, 0, 1e-4))
        return hs
    res = {"lead": {}, "shut": {}, "join": {}, "slots": {}}
    for a in (0, 8, 14, 20):   # G27-E: the leading edge's (x, z): the first Bonnet skin hit scanning back along x
        for i in range(6000):
            x = -76 + .005 * i; h = down(x, -a, "Bonnet skin")
            if h: res["lead"][str(a)] = [round(x, 3), round(h[0][0], 3)]; break
    for x in (-64, -60, -56, -52, -48, -44, -40, -38):   # the side shut row: the first Bonnet skin hit scanning in from |y| 27
        for i in range(2400):
            y = 27 - .005 * i; h = down(x, -y, "Bonnet skin")
            if h: res["shut"][str(x)] = [round(y, 3), round(h[0][0], 3)]; break
    for k in (0, 4, 8, 12, 14, 16, 18, 20):   # G27-P join: the bonnet's rear-edge top minus the louvre top surface at the ribs' front ends (rib k at |y| 0.9 k)
        a = .9 * k
        for i in range(1000):
            x = -35.8 - .005 * i; h = down(x, -a, "Bonnet skin")
            if h: break
        xr = x; B = h[0][0]; rf = None
        for i in range(400):
            t = [z for z, n in down(xr + .005 * i, -a) if n == "Cowl louvre ribs"]
            if t: rf = (round(xr + .005 * i, 3), max(t)); break
        pl = [z for z, n in down(xr + .47, -a) if n == "Cowl louvre panel"]
        res["join"][str(k)] = [round(xr, 3), round(B, 3), round(B - rf[1], 3) if rf else None, rf and rf[0], round(B - max(pl), 3) if pl else None]
    for k in (0, 5, 10, 15, 19):   # slot depth: rib top minus the slot floor, mid-rib vs mid-slot, at the panel's middle
        for xf in (-35.6, -34.0, -33.0):
            rt = [z for z, n in down(xf, -k * .9, "Cowl louvre ribs")]; sf = [z for z, n in down(xf, -(k * .9 + .45), "Cowl louvre panel")]
            res["slots"]["%d@%g" % (k, xf)] = round(max(rt) - max(sf), 3) if rt and sf else None
    obs = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and "shadow floor" not in o.name.lower()]
    trees, boxes, nm = {}, {}, {}
    for o in obs:
        e = o.evaluated_get(dg); me = e.to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world)
        if any(o.name.startswith(c) for c in CHANGED) or o.name in CHANGED:
            nm[o.name] = sum(1 for ed in bm.edges if not ed.is_manifold)
        if len(bm.verts):
            cs = [v.co for v in bm.verts]
            boxes[o.name] = ([min(c[i] for c in cs) for i in range(3)], [max(c[i] for c in cs) for i in range(3)])
            trees[o.name] = BVHTree.FromBMesh(bm)
        bm.free(); e.to_mesh_clear()
    pairs = []
    for c in [n for n in trees if n in CHANGED]:
        lo, hi = boxes[c]
        for n in trees:
            if n == c: continue
            l2, h2 = boxes[n]
            if any(h2[i] < lo[i] - 1e-3 or l2[i] > hi[i] + 1e-3 for i in range(3)): continue
            if trees[c].overlap(trees[n]): pairs.append(sorted([c, n]))
    res["pairs"] = sorted(set(tuple(p) for p in pairs)); res["nonmanifold"] = nm
    json.dump(res, open(out, "w"), indent=1)
    print("probe", json.dumps({k: res[k] for k in ("lead", "join", "nonmanifold")}))


def front(png, out):
    import numpy as np
    from PIL import Image
    import compare
    cam = json.load(open(os.path.join(REF, "cameras", "photo-front.json")))
    L = json.load(open(os.path.join(REF, "lines", "photo-front.json")))["lines"]
    im = np.array(Image.open(png)).astype(float); g = im[..., :3].mean(2) * (im[..., 3] / 255.0)
    P = np.array([[-72.0, 0, 20.0], [-72.0, 0, 21.0]]); pr = compare.project(cam, P)[0]; ppm = abs(pr[0][1] - pr[1][1])
    res = {"px_per_mm": round(float(ppm), 3)}
    for k in ("bonnet_front_edge", "lamp_opening_R", "shut_bonnet_R"):
        pts = np.array(L[k]["pts"], float); closed = L[k].get("closed")
        ds = []
        for i in range(len(pts)):
            p = pts[i]; q = pts[(i + 1) % len(pts)] if (closed or i + 1 < len(pts)) else pts[i - 1]
            t = q - p; t = t / (np.hypot(*t) or 1); nrm = np.array([-t[1], t[0]])
            s = np.arange(-30, 31); xy = p[None, :] + s[:, None] * nrm[None, :]
            xi = np.clip(np.round(xy[:, 0]).astype(int), 0, g.shape[1] - 1); yi = np.clip(np.round(xy[:, 1]).astype(int), 0, g.shape[0] - 1)
            prof = g[yi, xi]; gr = np.abs(np.diff(prof)); j = int(gr.argmax())
            ds.append(abs(s[j] + .5))
        res[k] = round(float(np.mean(ds)) / ppm, 4)
    # lip band over the near lamp: per column over the lamp's top run, the rows of the strongest edges (lip top and lip bottom)
    lp = np.array(L["lamp_opening_R"]["pts"], float); u0, u1 = int(lp[:, 0].min()) + 20, int(lp[:, 0].max()) - 20
    top = {}
    for u in range(u0, u1, 10):
        vt = lp[np.abs(lp[:, 0] - u) < 60][:, 1]
        if not len(vt): continue
        v0 = int(vt.min()); col = g[v0 - 80:v0 + 10, u]; gr = np.abs(np.diff(col)); idx = sorted(np.argsort(gr)[-2:])
        top[str(u)] = [int(v0 - 80 + i) for i in idx] + [v0 - 80] + [round(float(x), 2) for x in gr]
    res["lip_rows"] = top
    json.dump(res, open(out, "w"), indent=1); print("front", {k: res[k] for k in res if k != "lip_rows"})


def gate(nd, cd, hashes=None, out=None):
    import numpy as np
    rep = []; ok = {}

    def band(h, lo, hi): return [r for r in h if lo <= r[0] <= hi and r[8] is not None]
    H = json.load(open(os.path.join(nd, "hit.json"))); H0 = json.load(open(os.path.join(cd, "hit.json")))
    b = [r[8] for r in band(H, 480, 1080)]; m, rms, mx = np.mean(b), math.sqrt(np.mean(np.square(b))), np.max(np.abs(b))
    ok["B"] = abs(m) <= .25 and rms <= .30 and mx <= .50
    rep.append("G27-B u480-1080 (%d): mean %+.3f rms %.3f max %.3f (|mean|<=0.25, rms<=0.30, max<=0.50) %s" % (len(b), m, rms, mx, "PASS" if ok["B"] else "FAIL"))
    c = [r[8] for r in band(H, 1090, 1170)]; ma, mx = np.mean(np.abs(c)), np.max(np.abs(c))
    ok["C"] = ma <= .30 and mx <= .50
    rep.append("G27-C u1090-1170 (%d): mean|e| %.3f max %.3f (<=0.30, <=0.50) %s   e: %s" % (len(c), ma, mx, "PASS" if ok["C"] else "FAIL",
               " ".join("%d:%+.2f(%s)" % (r[0], r[8], r[3][:10]) for r in band(H, 1090, 1170))))
    s = sorted([r for r in H if 960 <= r[0] <= 1170], key=lambda r: r[0]); vmin = None; fall = 0; fz = 0; bz = None; at = None
    for r in s:   # the silhouette never falls more than 0.15 mm after a local maximum: screen v below the highest v so far, over dv/dz
        vmin = r[1] if vmin is None else min(vmin, r[1])
        if (r[1] - vmin) / r[7] > fall: fall, at = (r[1] - vmin) / r[7], r[0]
        if bz is None or r[6] > bz: bz = r[6]
        fz = max(fz, bz - r[6])
    ok["L"] = fall <= .15
    rep.append("G27-L u960-1170: max fall %.3f mm at u%s (<=0.15) %s   [hit-z fall %.3f]" % (fall, at, "PASS" if ok["L"] else "FAIL", fz))
    e0 = {r[0]: r[8] for r in H0 if r[8] is not None}; dn = []
    for lo, hi in ((300, 460), (1170, 1600), (1630, 2280)):
        d = [abs(r[8] - e0[r[0]]) for r in band(H, lo, hi) if r[0] in e0]; dn.append((lo, hi, max(d) if d else 0, len(d)))
    ok["N_sil"] = all(x[2] <= .05 for x in dn)
    rep.append("G27-N silhouette: " + "; ".join("u%d-%d max|de| %.3f (%d)" % x for x in dn) + " (<=0.05) %s" % ("PASS" if ok["N_sil"] else "FAIL"))
    if hashes:
        a = json.load(open(hashes[0]))["hashes"]; z = json.load(open(hashes[1]))["hashes"]
        diff = sorted(n for n in set(a) | set(z) if a.get(n) != z.get(n)); extra = [n for n in diff if n not in CHANGED]
        kinds = {n: sorted(k for k in set(a.get(n, {})) | set(z.get(n, {})) if a.get(n, {}).get(k) != z.get(n, {}).get(k)) for n in diff}
        ok["N_hash"] = not extra
        rep.append("G27-N hash: %d objects differ; outside the roster: %s %s" % (len(diff), extra or "none", "PASS" if ok["N_hash"] else "FAIL"))
        rep.append("  differing: " + "; ".join("%s %s" % (n, ",".join(kinds[n])) for n in diff))
    P = json.load(open(os.path.join(nd, "probe.json"))); P0 = json.load(open(os.path.join(cd, "probe.json")))
    de = []
    for k in P0["lead"]:
        de.append(max(abs(P["lead"][k][i] - P0["lead"][k][i]) for i in (0, 1)) if k in P["lead"] else 9)
    for k in P0["shut"]:
        de.append(max(abs(P["shut"][k][i] - P0["shut"][k][i]) for i in (0, 1)) if k in P["shut"] else 9)
    ok["E"] = max(de) <= .02
    rep.append("G27-E lead a 0/8/14/20 %s vs c23 %s; shut rows max |d| %.3f; overall max %.3f (<=0.02) %s" % (
        P["lead"], P0["lead"], max(de[len(P0["lead"]):]), max(de), "PASS" if ok["E"] else "FAIL"))
    new = [p for p in map(tuple, P["pairs"]) if p not in set(map(tuple, P0["pairs"]))]
    newfix = [p for p in new if not (p[0] in CHANGED and p[1] in CHANGED)]
    nmd = {k: P["nonmanifold"].get(k, 0) - P0["nonmanifold"].get(k, 0) for k in P["nonmanifold"]}
    sl = [v for v in P["slots"].values() if v is not None]
    jn = [v[2] for v in P["join"].values() if v[2] is not None]
    ok["P"] = not newfix and all(v <= 0 for v in nmd.values()) and min(sl) >= .30 - 1e-3 and all(.05 <= v <= .30 for v in jn)
    rep.append("G27-P new intersecting pairs with fixed neighbours: %s; changed-changed new: %s; non-manifold delta %s; slot depth min %.3f (>=0.30, width 0.45 by construction); join %s (0.05-0.30) %s" % (
        newfix or "none", [p for p in new if p not in newfix] or "none", nmd, min(sl), [round(v, 3) for v in jn], "PASS" if ok["P"] else "FAIL"))
    if os.path.exists(os.path.join(nd, "front.json")):
        F = json.load(open(os.path.join(nd, "front.json"))); F0 = json.load(open(os.path.join(cd, "front.json")))
        fl = {k: (F[k], F0[k]) for k in ("bonnet_front_edge", "lamp_opening_R", "shut_bonnet_R")}
        def peaks(g, th=20):   # the lip's edges in the column (top and bottom, gradient >= 20; the lip's are 50-117, the bonnet's shading <= 6), 3 px non-maximum suppression
            a = max(range(len(g)), key=lambda i: g[i])
            if g[a] < th: return []
            r = [i for i in range(len(g)) if abs(i - a) > 3 and g[i] >= th]
            return sorted([a] + ([max(r, key=lambda i: g[i])] if r else []))
        lp = []   # per column over the lamp: where the lip band's two edges are in the new render vs c23 (same rows, same window)
        for u, r0 in F0["lip_rows"].items():
            if u not in F["lip_rows"]: continue
            p0, p1 = peaks(r0[3:]), peaks(F["lip_rows"][u][3:])
            if not p0: continue   # no lip edge in c23's column (past the lamp's end)
            if len(p1) != len(p0): lp.append(9.99); continue   # an edge appeared or vanished
            lp += [abs(a - b) / F["px_per_mm"] for a, b in zip(p0, p1)]
        ok["F"] = all(a <= b + .05 for a, b in fl.values()) and max(lp) <= .05
        rep.append("G27-F photo-front match mm (new, c23): %s; lip band rows max shift %.3f mm (<=0.05) %s" % (
            {k: (round(a, 3), round(b, 3)) for k, (a, b) in fl.items()}, max(lp), "PASS" if ok["F"] else "FAIL"))
    res = "PASS" if all(ok.values()) else "FAIL"
    rep.append("RESULT G27: %s (%s)" % (res, " ".join("%s=%s" % (k, "P" if v else "F") for k, v in ok.items())))
    print("\n".join(rep))
    if out: json.dump({"ok": {k: bool(v) for k, v in ok.items()}, "lines": rep, "result": res}, open(out, "w"), indent=1)
    return res


if __name__ == "__main__":
    av = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if av[0] == "mtop": mtop(av[1], av[2])
    elif av[0] == "hit": hit(av[1], av[2])
    elif av[0] == "probe": probe(av[1])
    elif av[0] == "front": front(av[1], av[2])
    elif av[0] == "gate":
        hs = av[av.index("--hash") + 1:av.index("--hash") + 3] if "--hash" in av else None
        o = av[av.index("--out") + 1] if "--out" in av else None
        r = gate(av[1], av[2], hs, o); sys.exit(0 if r == "PASS" else 1)
