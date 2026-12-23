"""A12 s2.3 T-CLIP (CAD, binding likeness gate) + A12 s1.3 lip-identity proof.
usage: n7_u11_tclip.py OUT_JSON UNITS_u11 UNITS_u10 UNITS_gap060
Frame: body CAD (parts/*.npz); as-seated z = CAD z + absolute_offset (seats.json, frozen -0.075 for BR/BL).
Skin: the N6 P1 loft skin before the socket cut = the builder's robust cubic fit (n7_units_u11.u11_skin_fit) of the
airframe first-up columns; 'outside the socket footprint' = columns whose actual P1 first-up equals the fit (|d| <= 0.003).
(a) white volume outside the leg-axis cylinder r 1.025+0.005 (also reported at r 1.0275 = D 2.055) for |Y| >= 10.00 and
    as-seated z in [7.80, 8.95], the B aft brace member subtracted (separate scale member; knee is below 7.80) <= 0.001 mm3.
(b) cylinder-top vertical gap skin - white top (as seated) within GAP +- 0.02 on >= 95 % of disc columns (horizontal
    r <= 1.015 about the axis at the top) outside the socket footprint.
(c) no horizontal white face (|nz| >= 0.999) with centroid |Y| >= 10.00, as-seated z >= 7.80 and below the skin, other than
    the cylinder top (faces of the cylinder-top heightfield: inside the disc and within 0.03 of skin - GAP).
Controls: u10 must FAIL (a) and (c); the u11 twin with skin - 0.60 must FAIL (b)."""
import json, sys, os
from pathlib import Path
import numpy as np, manifold3d as md
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.setdefault("N7_U9", "1"); os.environ.setdefault("N7_U10", "1"); os.environ.setdefault("N7_U11", "1")
import n7_units_u11 as U
import n7_u9_air as UA9

OUT = Path(sys.argv[1]); U11, U10, G60 = (Path(a) for a in sys.argv[2:5])
SEATS = json.loads(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n7/r1/u11/gates/gjoint/seats.json").read_text())
ZLO, ZHI, YC = 7.80, 8.95, 10.00
log = lambda s: print(s, flush=True)


def load(p):
    d = np.load(p)
    return md.Manifold(md.Mesh64(np.ascontiguousarray(d["v"], float), np.ascontiguousarray(d["f"], "u8")))


def axis(units, name):
    info = json.loads((units/"units.json").read_text())[name]
    info = info.get("info", info)
    sgn = -1. if name.startswith("BL") else 1.
    P, T = np.array(info["P"], float), np.array(info["top"], float)
    P[1], T[1] = sgn*abs(P[1]), sgn*abs(T[1])
    return U.Axis(P, T)


def skin(sgn):
    f, st = U.u11_skin_fit((148.00, 10.528))
    return (lambda x, y: f(x, sgn*np.asarray(y, float))), st


def gate(units, name, gap):
    sgn = -1. if name.startswith("BL") else 1.
    dz = SEATS["absolute_offset"][name]
    W = load(units/"parts"/("%s-white.npz" % name))
    br = load(units/"u9members"/("%s-brace.npz" % name))
    Ax = axis(units, name)
    fz, st = skin(sgn)
    Bx = 1e3
    zlo, zhi = ZLO-dz, ZHI-dz
    reg = U.box((-Bx, YC, zlo), (Bx, Bx, zhi)) if sgn > 0 else U.box((-Bx, -Bx, zlo), (Bx, -YC, zhi))
    s0, s1 = (zlo-1-Ax.P[2])/Ax.u[2], (zhi+1-Ax.P[2])/Ax.u[2]
    out = {}
    for r in (1.030, 1.0275):
        rest = (W ^ reg) - br - Ax.cyl(r, s0, s1, 128)
        out["a_vol_r%.4f" % r] = rest.volume()
        out["a_bbox_r%.4f" % r] = np.round(np.asarray(rest.bounding_box()), 4).tolist() if rest.volume() > 0 else None
    a_ok = out["a_vol_r1.0275"] <= .001
    # (b) disc columns at the cylinder top
    zt = 8.6
    c = Ax.P+(zt-Ax.P[2])/Ax.u[2]*Ax.u
    st_ = .01
    xs = np.arange(c[0]-1.03, c[0]+1.03, st_); ys = np.arange(c[1]-1.03, c[1]+1.03, st_)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    k = np.hypot(X-c[0], Y-c[1]) <= 1.015
    P = np.c_[X[k], Y[k]]
    T = UA9.crop(UA9.air_tris(), np.r_[P.min(0)-.3, 6.5], np.r_[P.max(0)+.3, 13.])
    zair = UA9.first_up(T, P, 7.0)
    zsk = fz(P[:, 0], P[:, 1])
    outside = np.abs(zair-zsk) <= .003
    TW = UA9.tris_of(units/"parts"/("%s-white.npz" % name))
    TW = UA9.crop(TW, np.r_[P.min(0)-.1, 6.0], np.r_[P.max(0)+.1, 12.5])
    H = UA9.hits(TW, P[outside])
    wtop = np.array([max([z for z, s in h], default=-np.inf) for h in H])+dz
    g = zsk[outside]-wtop
    inb = np.abs(g-gap) <= .02
    out.update(b_cols=int(outside.sum()), b_cols_disc=int(len(P)), b_in=int(inb.sum()), b_frac=float(inb.mean()) if len(g) else 0.,
               b_gap_min=float(g.min()) if len(g) else None, b_gap_med=float(np.median(g)) if len(g) else None,
               b_gap_max=float(g.max()) if len(g) else None, gap=gap)
    b_ok = len(g) > 0 and inb.mean() >= .95
    # (c) horizontal faces
    d = np.load(units/"parts"/("%s-white.npz" % name)); v, f = np.asarray(d["v"], float), np.asarray(d["f"], int)
    tri = v[f]; n = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); A = .5*np.linalg.norm(n, axis=1)
    nz = n[:, 2]/np.maximum(2*A, 1e-30)
    cen = tri.mean(1); zas = cen[:, 2]+dz
    hz = (np.abs(nz) >= .999) & (sgn*cen[:, 1] >= YC) & (zas >= ZLO) & (A > 1e-9)
    sk = fz(cen[:, 0], cen[:, 1])
    below = hz & (zas < sk-1e-4)
    rr = np.hypot(cen[:, 0]-(Ax.P[0]+(cen[:, 2]-Ax.P[2])/Ax.u[2]*Ax.u[0]), cen[:, 1]-(Ax.P[1]))
    cyltop = (rr <= 1.026) & (np.abs(zas-(sk-gap)) <= .03)
    flag = below & ~cyltop
    grp = {}
    for i in np.where(flag)[0]:
        key = (round(zas[i], 3), "up" if nz[i] > 0 else "down")
        gg = grp.setdefault(key, dict(area=0., depth_max=0., ymin=9e9, ymax=-9e9, xmin=9e9, xmax=-9e9))
        gg["area"] += A[i]; gg["depth_max"] = max(gg["depth_max"], float(sk[i]-zas[i]))
        gg["ymin"] = min(gg["ymin"], float(tri[i, :, 1].min())); gg["ymax"] = max(gg["ymax"], float(tri[i, :, 1].max()))
        gg["xmin"] = min(gg["xmin"], float(tri[i, :, 0].min())); gg["xmax"] = max(gg["xmax"], float(tri[i, :, 0].max()))
    out["c_groups"] = [dict(z_as=k[0], facing=k[1], **{q: round(w, 4) for q, w in v_.items()}) for k, v_ in sorted(grp.items())]
    out["c_area"] = float(A[flag].sum())
    out["c_cyltop_faces"] = int((hz & cyltop).sum())
    c_ok = not flag.any()
    out.update(a_ok=bool(a_ok), b_ok=bool(b_ok), c_ok=bool(c_ok), fit=dict(rms=st["rms"], max=st["max"], n=st["kept"]))
    return out


def lip_identity(name):
    """A12 s1.3: u11 vs u10 white inside the inboard lip zone (|Y| <= 10.00 - 0.001, as-seated z 7.80..8.40, r <= 1.45 about
    (148.0, +-10.528) + the lip extent): XOR volume, seat-face slice polygons at the seat face."""
    sgn = -1. if name.startswith("BL") else 1.
    a, b = load(U10/"parts"/("%s-white.npz" % name)), load(U11/"parts"/("%s-white.npz" % name))
    dz = SEATS["absolute_offset"][name]
    Bx = 1e3
    zone = U.box((140., -Bx, 7.80-dz), (156., YC-.001, 8.40-dz)) if sgn > 0 else U.box((140., -YC+.001, 7.80-dz), (156., Bx, 8.40-dz))
    zone = zone ^ (U.box((140., 8.0, -Bx), (156., 12.5, Bx)) if sgn > 0 else U.box((140., -12.5, -Bx), (156., -8.0, Bx)))
    A_, B_ = a ^ zone, b ^ zone
    x1, x2 = (A_-B_).volume(), (B_-A_).volume()
    import shapely as sh
    res = dict(vol_u10=A_.volume(), vol_u11=B_.volume(), xor_u10_minus_u11=x1, xor_u11_minus_u10=x2)
    for zf in (8.3102, 8.3000, 8.2000, 8.0000, 7.9500):
        pa = sh.union_all([sh.Polygon(p).buffer(0) for p in A_.slice(zf).to_polygons() if len(p) > 2])
        pb = sh.union_all([sh.Polygon(p).buffer(0) for p in B_.slice(zf).to_polygons() if len(p) > 2])
        res["slice_%.4f" % zf] = dict(area_u10=pa.area, area_u11=pb.area, symdiff=pa.symmetric_difference(pb).area)
    va = np.load(U10/"parts"/("%s-white.npz" % name)); vb = np.load(U11/"parts"/("%s-white.npz" % name))
    def faceset(d):
        v, f = np.asarray(d["v"], float), np.asarray(d["f"], int); t = v[f]
        k = (sgn*t[:, :, 1].max(1) < YC-.001) & (t[:, :, 2].min(1) >= 7.80-dz) & (t[:, :, 2].max(1) <= 8.40-dz)
        return set(tuple(sorted(tuple(np.round(p, 6)) for p in tt)) for tt in t[k])
    fa, fb = faceset(va), faceset(vb)
    res.update(faces_u10=len(fa), faces_u11=len(fb), faces_common=len(fa & fb))
    res["ok"] = bool(x1 <= 1e-6 and x2 <= 1e-6 and all(res["slice_%.4f" % z]["symdiff"] <= 1e-6 for z in (8.3102, 8.3000, 8.2000, 8.0000, 7.9500)))
    return res


res = {}
for nm in ("BR-stand", "BL-stand"):
    r = gate(U11, nm, U.U11_GAP)
    res["u11 "+nm] = r
    log("GATE T-CLIP %s (a) white outside D2.05+0.005 cyl |Y|>=10 z_as %.2f..%.2f (brace member excluded): %.6f mm3 (r1.030) %.6f mm3 (r1.0275) (<=0.001) -> %s" % (
        nm, ZLO, ZHI, r["a_vol_r1.0300"], r["a_vol_r1.0275"], "PASS" if r["a_ok"] else "FAIL"))
    log("GATE T-CLIP %s (b) cylinder-top gap skin-top on %d/%d disc columns outside the socket footprint: in %.2f+-0.02 %d (%.1f %%, >=95 %%), min %.4f med %.4f max %.4f -> %s" % (
        nm, r["b_cols"], r["b_cols_disc"], r["gap"], r["b_in"], 100*r["b_frac"], r["b_gap_min"], r["b_gap_med"], r["b_gap_max"], "PASS" if r["b_ok"] else "FAIL"))
    log("GATE T-CLIP %s (c) horizontal white faces below the skin at |Y|>=10 z_as>=%.2f (cyl-top faces excluded %d): area %.4f groups %s -> %s" % (
        nm, ZLO, r["c_cyltop_faces"], r["c_area"], r["c_groups"], "PASS" if r["c_ok"] else "FAIL"))
for nm in ("BR-stand",):
    r = gate(U10, nm, U.U11_GAP)
    res["u10 "+nm] = r
    log("CONTROL T-CLIP u10 %s (a): %.4f mm3 (r1.0275) bbox %s -> %s" % (nm, r["a_vol_r1.0275"], r["a_bbox_r1.0275"], "NEGATIVE CONTROL OK" if not r["a_ok"] else "CONTROL PASSED (BAD)"))
    log("CONTROL T-CLIP u10 %s (c): area %.4f groups %s -> %s" % (nm, r["c_area"], r["c_groups"], "NEGATIVE CONTROL OK" if not r["c_ok"] else "CONTROL PASSED (BAD)"))
    r = gate(G60, nm, U.U11_GAP)
    res["gap060 "+nm] = r
    log("CONTROL T-CLIP twin skin-0.60 %s (b): in 0.24+-0.02 %d/%d (%.1f %%), med gap %.4f -> %s" % (
        nm, r["b_in"], r["b_cols"], 100*r["b_frac"], r["b_gap_med"], "NEGATIVE CONTROL OK" if not r["b_ok"] else "CONTROL PASSED (BAD)"))
for nm in ("BR-stand", "BL-stand"):
    li = lip_identity(nm)
    res["lip "+nm] = li
    log("GATE LIP-ID %s inboard lip zone |Y|<=9.999 z_as 7.80..8.40: vol u10 %.6f u11 %.6f, XOR %.2e / %.2e; slices symdiff %s; faces common %d/%d (u10) %d (u11) -> %s" % (
        nm, li["vol_u10"], li["vol_u11"], li["xor_u10_minus_u11"], li["xor_u11_minus_u10"],
        {k: "%.1e" % v["symdiff"] for k, v in li.items() if k.startswith("slice")}, li["faces_common"], li["faces_u10"], li["faces_u11"], "PASS" if li["ok"] else "FAIL"))
OUT.write_text(json.dumps(res, indent=1, default=float))
