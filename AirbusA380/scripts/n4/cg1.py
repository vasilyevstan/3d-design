"""N4 C-G1 (CAD, outer skin of the Fuselage-1/Fuselage-2 colour map) + controls.
usage: cg1.py FAIR_DIR [REF_FAIR_DIR] [--controls]
Horizontal rays per z (0.01) from outside toward (12,0,z) at 0.04 deg; first hit owner (F1 white / F2 charcoal) and F2 body."""
import sys; from pathlib import Path as _P; sys.path[:0] = [str(_P(__file__).resolve().parent), str(_P(__file__).resolve().parents[1])]
import json, time
import numpy as np
from pathlib import Path
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from c3_detail import read, ref
from c2_exposure import Mesh
t0 = time.time()
BOX = lambda P: (P[..., 0] < 11.5) & (P[..., 2] > 17.6)
SILL, BROW = (18.70, 18.85), (20.30, 20.44)

def load(d):
    g = read(Path(d)/"one-piece.json"); S = {}
    for k in ("1", "2"):
        with np.load(ref(*g["slots"][k]["mesh"])[0]) as z: S[k] = (z["v"].copy(), z["f"].astype("i8"))
    return S

def bodies(v, f):
    _, inv = np.unique(v, axis=0, return_inverse=True); inv = inv.ravel(); F = inv[f]
    n = inv.max()+1; e = np.r_[F[:, [0, 1]], F[:, [1, 2]]]
    _, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    fl = lab[F[:, 0]]
    comp = {}
    for c in np.unique(fl):
        P = v[f[fl == c]].reshape(-1, 3)
        if BOX(P).all(): comp[int(c)] = P.mean(0)
    return fl, comp

def scan(S):
    v1, f1 = S["1"]; v2, f2 = S["2"]
    fl, comp = bodies(v2, f2)
    keep1 = BOX(v1[f1]).any(1) | (v1[f1][:, :, 0].min(1) < 13); keep2 = np.isin(fl, list(comp)) | (v2[f2][:, :, 0].min(1) < 13)
    tris = np.r_[v1[f1[keep1]], v2[f2[keep2]]].astype(float)
    own = np.r_[np.zeros(keep1.sum(), int), np.ones(keep2.sum(), int)]
    cid = np.r_[np.full(keep1.sum(), -1), fl[keep2]]
    T = Mesh(tris, "cg1")
    # pane names by side and x order
    names = {}
    for sg, side in ((-1, "L"), (1, "R")):
        cs = sorted([c for c, m in comp.items() if np.sign(m[1]) == sg], key=lambda c: comp[c][0])
        for i, c in enumerate(cs): names[c] = side+str(i+1)
    th = np.deg2rad(np.arange(-100., 100.0001, .04)); zs = np.round(np.arange(18.30, 20.551, .01), 3)
    rows = []
    for z in zs:
        c = np.array([12., 0., z]); a = c+30*np.c_[-np.cos(th), np.sin(th), np.zeros(len(th))]; b = np.repeat(c[None], len(th), 0)
        fr, i = T.rays(a, b); ok = i >= 0
        P = a+fr[:, None]*(b-a)
        o = np.where(ok, own[np.maximum(i, 0)], -1); k = np.where(ok, cid[np.maximum(i, 0)], -1)
        rows.append((z, P, o, k))
    return rows, names, len(comp)

def measure(rows, names, nbodies):
    res = dict(bodies=nbodies, fails=[])
    if nbodies != 6: res["fails"].append("bodies %d != 6" % nbodies)
    pane = {n: [] for n in names.values()}; posts = {"C": [], "L12": [], "L23": [], "R12": [], "R23": []}
    for z, P, o, k in rows:
        inb = BOX(P) & (o >= 0); ch = (o == 1) & inb
        # charcoal runs (contiguous in theta), named by majority body
        runs = []; j = 0; n = len(ch)
        while j < n:
            if ch[j]:
                e = j
                while e+1 < n and ch[e+1]: e += 1
                kk = k[j:e+1]; kk = kk[kk >= 0]
                nm = names.get(int(np.bincount(kk).argmax())) if len(kk) else None
                runs.append((j, e, nm)); j = e+1
            else: j += 1
        for s, e, nm in runs:
            if nm: pane[nm].append((z, P[s], P[e], P[s:e+1]))
        # posts: white gap between adjacent runs; edge point = midpoint of the last charcoal and first white hit
        byn = {nm: (s, e) for s, e, nm in runs if nm}
        edge = lambda a, b: (P[a]+P[b])/2
        for key, A, B in (("C", "L1", "R1"), ("L12", "L2", "L1"), ("L23", "L3", "L2"), ("R12", "R1", "R2"), ("R23", "R2", "R3")):
            if A in byn and B in byn:
                ea = byn[A][1]; sb = byn[B][0]
                if sb > ea: posts[key].append((z, float(np.linalg.norm(edge(sb-1, sb)-edge(ea, ea+1))), int(sb-ea-1)))
            elif A in byn or B in byn:
                posts[key].append((z, None, 0))
    for nm, L in pane.items():
        if not L: res["fails"].append(nm+" missing"); continue
        z = np.array([r[0] for r in L]); res[nm] = dict(sill=float(z.min()), brow=float(z.max()))
        if not SILL[0] <= z.min() <= SILL[1]: res["fails"].append("%s sill %.2f" % (nm, z.min()))
        if not BROW[0] <= z.max() <= BROW[1]: res["fails"].append("%s brow %.2f" % (nm, z.max()))
        if nm[1] == "2":
            for X in (7.5, 8.5):
                cov = [r[0] for r in L if min(r[1][0], r[2][0]) <= X <= max(r[1][0], r[2][0])]
                h = (max(cov)-min(cov)+.01) if cov else 0.; res[nm]["height_X%.1f" % X] = round(h, 3)
                if not 1.55 <= h <= 1.65: res["fails"].append("%s height at X%.1f = %.3f" % (nm, X, h))
        if nm[1] == "3":
            zz = np.array([r[0] for r in L]); xf = np.array([r[3][:, 0].min() for r in L]); xa = np.array([r[3][:, 0].max() for r in L])
            sel = (zz >= zz.min()+.05) & (zz <= zz.max()-.35)
            if sel.sum() > 5:
                pf = np.polyfit(zz[sel], xf[sel], 1); pa = np.polyfit(zz[sel], xa[sel], 1); zb, zt = zz.min(), zz.max()
                ws, wb = np.polyval(pa, zb)-np.polyval(pf, zb), np.polyval(pa, zt)-np.polyval(pf, zt)
                res[nm].update(dX_sill=round(float(ws), 3), dX_brow_lines=round(float(wb), 3), ratio=round(float(wb/ws), 3),
                               raw_w_sill02=round(float((xa-xf)[np.argmin(abs(zz-zb-.02))]), 3), raw_w_brow031=round(float((xa-xf)[np.argmin(abs(zz-zt+.31))]), 3),
                               x_sill=[round(float(np.polyval(pf, zb)), 3), round(float(np.polyval(pa, zb)), 3)], x_brow=[round(float(np.polyval(pf, zt)), 3), round(float(np.polyval(pa, zt)), 3)])
                if not .25 <= wb/ws <= .45: res["fails"].append("%s ratio %.3f" % (nm, wb/ws))
            else: res["fails"].append(nm+" ratio unmeasurable")
        if nm[1] == "1":
            res[nm]["y_in_out_sill"] = [round(float(abs(L[0][3][:, 1]).min()), 3), round(float(abs(L[0][3][:, 1]).max()), 3)]
            res[nm]["y_in_out_brow"] = [round(float(abs(L[-1][3][:, 1]).min()), 3), round(float(abs(L[-1][3][:, 1]).max()), 3)]
    sills = [res[n]["sill"] for n in pane if n in res]
    if sills:
        res["sill_step"] = round(max(sills)-min(sills), 3)
        if res["sill_step"] > .12: res["fails"].append("sill step %.2f" % res["sill_step"])
    for key, L in posts.items():
        zr = [r for r in L if r[1] is not None]
        if not L: res["fails"].append("post %s unmeasured" % key); continue
        # missing = one neighbour pane present without the other, counted in the common band only (the
        # ruling allows a 0.12 sill step, so a row where one pane starts 0.01 lower is not a missing post)
        miss = [r for r in L if r[1] is None and 18.79 <= r[0] <= 20.35]
        if miss: res["fails"].append("post %s missing on %d rows" % (key, len(miss)))
        if not zr: continue
        w = np.array([r[1] for r in zr]); zz = np.array([r[0] for r in zr])
        band = (zz >= 18.79) & (zz <= (20.05 if key.endswith("23") else 20.35))
        wb = w[band] if band.any() else w
        res["post_"+key] = dict(min=round(float(wb.min()), 3), max=round(float(wb.max()), 3), wedge=round(float(wb.max()-wb.min()), 3), rows=int(band.sum()))
        if wb.min() < .47 or wb.max() > .53: res["fails"].append("post %s chord %.3f..%.3f" % (key, wb.min(), wb.max()))
        if wb.max()-wb.min() > .05: res["fails"].append("post %s wedge %.3f" % (key, wb.max()-wb.min()))
    return res

def union_check(S, R):
    out = {}
    import manifold3d as md
    vol = lambda v, f: md.Manifold(md.Mesh64(np.ascontiguousarray(v, float), np.ascontiguousarray(f, "u8"))).volume()
    out["dvol_mm3"] = float(sum(vol(*S[k]) for k in "12")-sum(vol(*R[k]) for k in "12"))
    outside = lambda X: np.unique(np.vstack([v[~BOX(v)] for v, f in X.values()]), axis=0)
    a, b = outside(S), outside(R)
    out["outside_vertices"] = [len(a), len(b)]
    out["outside_vertex_diff"] = int(len(a) != len(b) or not np.array_equal(a, b)) if len(a) == len(b) else abs(len(a)-len(b))
    if len(a) == len(b): out["outside_vertex_diff"] = int((a != b).any(1).sum())
    return out

if __name__ == "__main__":
    d = sys.argv[1]; refd = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
    S = load(d); rows, names, nb = scan(S); res = measure(rows, names, nb)
    if refd:
        u = union_check(S, load(refd)); res["union"] = u
        if abs(u["dvol_mm3"]) > .001: res["fails"].append("union dvol %.5f" % u["dvol_mm3"])
        if u["outside_vertex_diff"]: res["fails"].append("outside vertex diff %d" % u["outside_vertex_diff"])
    print("C-G1", "PASS" if not res["fails"] else "FAIL", Path(d).name, json.dumps(res), "[%.0fs]" % (time.time()-t0), flush=True)
    if "--controls" in sys.argv:
        ctl = []
        # post deleted (recoloured charcoal): R 1-2 post rows become charcoal of pane R2
        rr = []
        for z, P, o, k in rows:
            o = o.copy(); k = k.copy(); ch = (o == 1) & BOX(P)
            inv = {v: kk for kk, v in names.items()}
            i1 = np.flatnonzero(k == inv["R1"]); i2 = np.flatnonzero(k == inv["R2"])
            if len(i1) and len(i2): lo, hi = sorted((i1.max(), i2.min())) if i1.max() < i2.min() else sorted((i2.max(), i1.min())); o[lo:hi+1] = 1; k[lo:hi+1] = inv["R2"]
            rr.append((z, P, o, k))
        r = measure(rr, names, nb); ctl.append(("post deleted (R 1-2 recoloured charcoal)", r["fails"]))
        # post widened by 0.15 taking it from pane R2's front edge
        rr = []
        for z, P, o, k in rows:
            o = o.copy(); k = k.copy(); inv = {v: kk for kk, v in names.items()}
            i2 = np.flatnonzero(k == inv["R2"])
            if len(i2):
                s = P[i2]; x0 = s[:, 0].min(); cut = i2[s[:, 0] < x0+.15]; o[cut] = 0; k[cut] = -1
            rr.append((z, P, o, k))
        r = measure(rr, names, nb); ctl.append(("post R1-2 widened 0.15 from pane R2", r["fails"]))
        for nm, f in ctl:
            print("C-G1 control", nm, "->", "FAIL" if f else "PASS", f[:4], "NEGATIVE CONTROL OK" if f else "CONTROL BROKEN", flush=True)
