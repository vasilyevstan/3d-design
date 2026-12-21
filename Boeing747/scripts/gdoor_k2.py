"""C29 FINAL-K K2 G-DOOR: STL (skin-normal depth/open along every passenger-door outline, geodesic H on the door centreline,
W, sill) and the real P1 G-code (deposited recess and opening at 0.10 pitch, floor tool = surface tool), with controls.
usage: python gdoor_k2.py OUT [CONTROL_RUN (run33)]"""
import hashlib, json, re, sys, zipfile
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))  # roads_c26.py (from C26) lives beside this script
import roads_c26 as rd  # noqa: E402

out = Path(sys.argv[1]).resolve()
r33 = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else out.parent / "run33"
HX, R_C, EXC = 3.15 / 2, .36, .25          # half width, outline corner radius, corner exception
CORNER = R_C + EXC
fails, cfail = [], []


def gate(name, ok, msg):
    print(f"{name} {'PASS' if ok else 'FAIL'}: {msg}", flush=True)
    ok or fails.append(name)


def ctl(name, failed, msg):
    print(f"{'NEGATIVE CONTROL OK' if failed else 'NEGATIVE CONTROL FAILED'}: {name} -> {msg}", flush=True)
    failed or cfail.append(name)


def doors_of(build):
    t = (build / "build.log").read_text()
    m = re.search(r"C29 B4 doors \(outline centreline\): (.*)", t).group(1)
    return [(float(x), -1 if s == "L" else 1, float(a), float(b))
            for x, s, a, b in re.findall(r"x([\d.]+)([LR]) sill ([\d.]+) head ([\d.]+)", m)]


def fus_mesh(build):
    ms = [trimesh.load(p, force="mesh") for p in sorted((build / "stl").glob("Fuselage_*.stl"))]
    return trimesh.util.concatenate(ms)


def first_hit(I, O, D):
    if not (np.isfinite(O).all() and np.isfinite(D).all()):
        raise ValueError(f"nonfinite ray {O[:2]} {D[:2]}")
    loc, ri, _ = I.intersects_location(O, D, multiple_hits=True)
    d = np.full(len(O), np.nan)
    for p, r in zip(loc, ri):
        v = float(np.dot(p - O[r], D[r]))
        if v > 0 and not (v >= d[r]):
            d[r] = v
    return d


# ------------------------------------------------------------------ STL
def groove_centre(u, h, lim=.9):
    """centre of the half-depth run holding the deepest point below a quadratic skin fit (|u| <= lim)"""
    ok = np.isfinite(h)
    c0 = np.polyfit(u[ok], h[ok], 2)
    dd0 = np.where(ok & (np.abs(u) <= lim), np.polyval(c0, u) - h, -9)
    j = int(np.argmax(dd0)); hm = dd0 >= .5 * dd0[j]
    j0 = j1 = j
    while j0 > 0 and hm[j0 - 1]: j0 -= 1
    while j1 < len(u) - 1 and hm[j1 + 1]: j1 += 1
    return (u[j0] + u[j1]) / 2


def stl_door(mesh, I, xc, s, z0, z1, force_depth=None):
    """returns per-sample (normal depth, open width), geodesic H, projected H, W"""
    def skin_pt(x, z):
        d = first_hit(I, np.array([[x, s * 30.0, z]]), np.array([[0, -s, 0.0]]))[0]
        return np.array([x, s * (30.0 - d), z])

    def normal_at(P, C):
        # skin normal from four lateral-ray skin points 0.7 fore/aft and up/down (colour partitions share coincident
        # internal faces, so nearest-face normals are not used)
        ax = skin_pt(P[0] + .7, P[2]) - skin_pt(P[0] - .7, P[2])
        az = skin_pt(P[0], P[2] + .7) - skin_pt(P[0], P[2] - .7)
        n = np.cross(az, ax)
        n = n if n[1] * s > 0 else -n
        return n / np.linalg.norm(n)

    samples = []
    cz_ = {"sill": [], "head": []}
    lines = [("side", xc - HX), ("side", xc + HX), ("sill", z0), ("head", z1)]
    for kind, c in lines:
        if kind == "side":
            ts = np.arange(z0 + CORNER, z1 - CORNER + 1e-6, .10)
            pts = [(c, z) for z in ts]; T = np.array([0, 0, 1.0])
        else:
            ts = np.arange(xc - HX + CORNER, xc + HX - CORNER + 1e-6, .10)
            pts = [(x, c) for x in ts]; T = np.array([1.0, 0, 0])
        for x, z in pts:
            P = skin_pt(x, z)
            if not np.isfinite(P).all():
                samples.append((kind, x, z, np.nan, 0.0)); continue
            C0 = np.array([1.0, 0, 0]) if kind == "side" else np.array([0, 0, 1.0])
            N = normal_at(P, C0)
            if not np.isfinite(N).all():
                samples.append((kind, x, z, np.nan, 0.0)); continue
            C = np.cross(N, T); C /= np.linalg.norm(C)
            u = np.arange(-1.3, 1.301, .02)
            O = P[None] + u[:, None] * C[None] + 2 * N[None]
            h = 2 - first_hit(I, O, np.tile(-N, (len(u), 1)))
            # adaptive groove centre (the outline follows the skin arc, so on the tapering aft body it leaves a constant-z
            # line): deepest point vs a quadratic skin fit over |u| <= 1.3, then the flanks |u - u*| in [0.40, 0.80]
            okh = np.isfinite(h)
            if okh.sum() < 20:
                samples.append((kind, x, z, np.nan, 0.0)); continue
            c0 = np.polyfit(u[okh], h[okh], 2)
            dd0 = np.where(okh & (np.abs(u) <= .9), np.polyval(c0, u) - h, -9)
            j = int(np.argmax(dd0)); hm = dd0 >= .5 * dd0[j]
            j0 = j1 = j
            while j0 > 0 and hm[j0 - 1]: j0 -= 1
            while j1 < len(u) - 1 and hm[j1 + 1]: j1 += 1
            us = (u[j0] + u[j1]) / 2                 # centre of the half-depth run holding the deepest point
            v = u - us
            fl = (np.abs(v) >= .40) & (np.abs(v) <= .65) & okh
            if fl.sum() < 6:
                samples.append((kind, x, z, np.nan, 0.0)); continue
            ref = np.polyval(np.polyfit(v[fl], h[fl], 1), v)
            d = ref - h
            if force_depth is not None:
                d = np.where(np.abs(v) <= .25, np.minimum(d, force_depth), d)
            if kind != "side":
                cz_[kind].append((abs(x - xc), float((P + us * C)[2])))
            samples.append((kind, x, z, float(np.nanmax(np.where(np.abs(v) <= .25, d, -9))),
                            float(((d >= .10) & (np.abs(v) <= .50)).sum() * .02)))
    # geodesic H on the door centreline: horizontal rays, |y|(z); groove centres = deepest point near the sill/head lines
    zs = np.arange(z0 - 1.0, z1 + 1.0, .02)
    dd = first_hit(I, np.c_[np.full(len(zs), xc), np.full(len(zs), s * 30.0), zs], np.tile([0, -s, 0.0], (len(zs), 1)))
    y = 30.0 - dd
    k = 41
    pad = np.pad(y, k // 2, mode="edge")
    ref = np.array([np.nanmax(pad[i:i + k]) for i in range(len(y))])     # skin (groove removed)
    dip = ref - y
    # groove centres on the door centreline: half-depth run of the lateral-ray profile vs a quadratic skin fit (+-0.8, points
    # more than 0.8 outside the local median, i.e. the wing-root fairing at x86.6, dropped)
    def centre(zl):
        w = (np.abs(zs - zl) <= .8) & np.isfinite(y)
        w &= y <= np.nanmedian(y[w]) + .8
        return float(zl + groove_centre(zs[w] - zl, y[w], lim=.5))
    za, zb = centre(z0), centre(z1)
    # geodesic: the raw skin profile from groove centre to groove centre, the groove zones (+-0.30) bridged linearly
    m = (zs >= za) & (zs <= zb)
    zz, yy = zs[m], y[m].copy()
    g = (np.abs(zz - za) <= .30) | (np.abs(zz - zb) <= .30)
    yy[g] = np.interp(zz[g], zz[~g], yy[~g])
    geo_h = float(np.sum(np.hypot(np.diff(zz), np.diff(yy))))
    # W: groove centres along x at mid height
    xs = np.arange(xc - HX - 1, xc + HX + 1, .02); zm = (z0 + z1) / 2
    dx = first_hit(I, np.c_[xs, np.full(len(xs), s * 30.0), np.full(len(xs), zm)], np.tile([0, -s, 0.0], (len(xs), 1)))
    yx = 30.0 - dx
    padx = np.pad(yx, k // 2, mode="edge")
    dipx = np.array([np.nanmax(padx[i:i + k]) for i in range(len(yx))]) - yx
    def cx(xl):
        w = (np.abs(xs - xl) <= .8) & np.isfinite(yx)
        return float(xl + groove_centre(xs[w] - xl, yx[w], lim=.5))
    W = cx(xc + HX) - cx(xc - HX)
    return samples, geo_h, zb - za, W, za


def stl_eval(build, which=None, force_depth=None):
    mesh = fus_mesh(build); I = trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    rows, ok = [], True
    for xc, s, z0, z1 in doors_of(build):
        if which and (xc, s) not in which:
            continue
        smp, gh, ph, W, sill = stl_door(mesh, I, xc, s, z0, z1, force_depth)
        good = [bool(d >= .40 and o >= .40) for _, _, _, d, o in smp]
        nn = sum(not np.isfinite(q[3]) for q in smp)
        frac = sum(good) / len(good)
        dmin = np.nanmin([q[3] for q in smp]); omin = min(q[4] for q in smp)
        g = frac >= .98 and abs(gh - 5.45) <= .20 and abs(W - 3.15) <= .20 and abs(sill - 13.95) <= .30
        ok &= g
        rows.append(f"x{xc}{'LR'[s > 0]} depth/open>=0.40 on {100 * frac:.1f}% of {len(smp)} (min {dmin:.2f}/{omin:.2f}; {nn} unmeasured) "
                    f"geodesic H {gh:.2f} (projected {ph:.2f}) W {W:.2f} sill {sill:.2f}{'' if g else ' FAIL'}")
    return ok, rows


# ------------------------------------------------------------------ P1 G-code
def p1(build):
    with zipfile.ZipFile(build / "Boeing747.gcode.3mf") as z:
        g = z.read("Metadata/plate_1.gcode").decode()
    lay = json.loads((build / "slice/layout.json").read_text())["Fuselage"]
    R, feats, objs = rd.parse(g, {})
    wall = np.isin(R["feat"], [i for i, f in enumerate(feats) if "wall" in f.lower() or "Overhang" in f])
    mesh = fus_mesh(build)
    zb0 = float((R["ztop"][wall] - R["h"][wall]).min())
    dz = float(mesh.bounds[0, 2]) - zb0
    Rot = np.array(lay["rot"]); off = np.array(lay["offset"])
    def air(x, y):
        P = np.c_[x - off[0], y - off[1], np.zeros(len(x))] @ Rot
        return P[:, 0], P[:, 1]
    x0, y0 = air(R["x0"][wall], R["y0"][wall]); x1, y1 = air(R["x1"][wall], R["y1"][wall])
    D = dict(x0=x0, y0=y0, x1=x1, y1=y1, zt=R["ztop"][wall] + dz, h=R["h"][wall], w=R["w"][wall], tool=R["tool"][wall])
    return D, hashlib.sha256(g.encode()).hexdigest(), dz


def surface(D, xc, s, z0, z1, step=.02):
    """outer surface |y|(x, layer) on side s over the door window: max |y| of the bead centrelines + w/2, and its tool"""
    m = (np.minimum(D["x0"], D["x1"]) <= xc + HX + 1.2) & (np.maximum(D["x0"], D["x1"]) >= xc - HX - 1.2) & \
        (D["zt"] >= z0 - 1.2) & (D["zt"] - D["h"] <= z1 + 1.2) & (s * D["y0"] > 2) & (s * D["y1"] > 2)
    idx = np.where(m)[0]
    xb = np.arange(xc - HX - 1.0, xc + HX + 1.0, step)
    layers = np.unique(np.round(D["zt"][idx], 4))
    S = np.full((len(layers), len(xb)), np.nan); T = np.full(S.shape, -1)
    li = {z: k for k, z in enumerate(layers)}
    for i in idx:
        n = max(2, int(np.hypot(D["x1"][i] - D["x0"][i], D["y1"][i] - D["y0"][i]) / (step / 2)) + 1)
        t = np.linspace(0, 1, n)
        px = D["x0"][i] + (D["x1"][i] - D["x0"][i]) * t; py = s * (D["y0"][i] + (D["y1"][i] - D["y0"][i]) * t) + D["w"][i] / 2
        b = np.round((px - xb[0]) / step).astype(int); ok = (b >= 0) & (b < len(xb))
        k = li[round(float(D["zt"][i]), 4)]
        for bb, yy in zip(b[ok], py[ok]):
            if not (S[k, bb] >= yy):
                S[k, bb] = yy; T[k, bb] = D["tool"][i]
    hz = {z: float(D["h"][idx][np.isclose(D["zt"][idx], z)][0]) for z in layers}
    zmid = np.array([z - hz[z] / 2 for z in layers])
    return xb, zmid, S, T


def gc_door(D, xc, s, z0, z1, mod=None):
    xb, zm, S, T = surface(D, xc, s, z0, z1)
    if mod:
        S, T = mod(xb, zm, S.copy(), T.copy(), xc, z0, z1)
    res = []   # (kind, pos, recess, opening, floor tool == surface tool)
    cen = {}
    for zl in (z0, z1):               # sill/head: profile across layers per 0.10 x, normal depth = horizontal x cos(tilt)
        for xv in np.arange(xc - HX + CORNER, xc + HX - CORNER + 1e-6, .10):
            j0 = int(round((xv - xb[0]) / .02)); yy = S[:, j0]; tt = T[:, j0]
            w0 = (np.abs(zm - zl) <= 1.0) & np.isfinite(yy)
            u = zm - zl; zc_ = zl
            if w0.sum() >= 8:     # the outline follows the skin arc: on the tapering aft body the rail leaves constant z
                zc_ = zl + groove_centre(u[w0], yy[w0], lim=.6); u = zm - zc_
            cen.setdefault(zl, []).append((xv, zc_))
            fl = (np.abs(u) >= .40) & (np.abs(u) <= .80) & np.isfinite(yy)
            if fl.sum() < 4:
                res.append(("rail", xv, np.nan, 0, False)); continue
            c = np.polyfit(u[fl], yy[fl], 1); ref = np.polyval(c, u); d = (ref - yy) / np.sqrt(1 + c[0] ** 2)
            inn = np.abs(u) <= .25
            j = np.nanargmax(np.where(inn, d, -9))
            ts = np.bincount(tt[fl & (tt >= 0)]).argmax()
            op = (d >= .10) & (np.abs(u) <= .5)
            opening = float((np.ptp(zm[op]) + .12) * np.sqrt(1 + c[0] ** 2)) if op.sum() else 0.0   # along the skin
            res.append(("rail", float(xv), float(d[j]), opening, tt[j] == ts))
    for xl in (xc - HX, xc + HX):     # sides: profile across x per layer
        u = xb - xl
        zlo = min(cen[z0], key=lambda q: abs(q[0] - xl))[1]; zhi = min(cen[z1], key=lambda q: abs(q[0] - xl))[1]
        for k in np.where((zm >= zlo + CORNER) & (zm <= zhi - CORNER))[0]:   # corners from the local rail centres
            yy = S[k]; fl = (np.abs(u) >= .40) & (np.abs(u) <= .75) & np.isfinite(yy)
            if fl.sum() < 6:
                res.append(("side", zm[k], np.nan, 0, False)); continue
            ref = np.polyval(np.polyfit(u[fl], yy[fl], 1), u); d = ref - yy
            inn = np.abs(u) <= .25
            j = np.nanargmax(np.where(inn, d, -9)); tf = T[k, j]
            ts = np.bincount(T[k][fl & (T[k] >= 0)]).argmax()
            res.append(("side", float(zm[k]), float(d[j]), float(((d >= .10) & (np.abs(u) <= .5)).sum() * .02), tf == ts))
    return res


def gc_eval(build, which=None, mod=None, D=None):
    D = D or p1(build)[0]
    rows, ok = [], True
    for xc, s, z0, z1 in doors_of(build):
        if which and (xc, s) not in which:
            continue
        r = gc_door(D, xc, s, z0, z1, mod)
        rec = np.array([q[2] for q in r]); op = np.array([q[3] for q in r]); tl = [q[4] for q in r]
        good = (rec >= .30) & (op >= .30)
        frac = good.mean(); rmin = np.nanmin(rec) if np.isfinite(rec).any() else np.nan
        g = frac >= .95 and rmin >= .24 and all(tl)
        ok &= bool(g)
        worst = r[int(np.nanargmin(rec))] if np.isfinite(rec).any() else r[0]
        rows.append(f"x{xc}{'LR'[s > 0]} recess/opening>=0.30 on {100 * frac:.1f}% of {len(r)} (min recess {rmin:.2f} at "
                    f"{worst[0]} {worst[1]:.2f}; min opening {op.min():.2f}); floor tool = surface tool {sum(tl)}/{len(tl)}"
                    f"{'' if g else ' FAIL'}")
    return ok, rows


ok_s, rows_s = stl_eval(out)
gate("G-DOOR K2 (STL: normal depth/open >= 0.40 on >= 98%, geodesic H 5.45+-0.20, W 3.15+-0.20, sill 13.95+-0.30)", ok_s,
     "; ".join(rows_s))
D, sha, dz = p1(out)
ok_g, rows_g = gc_eval(out, D=D)
gate(f"G-DOOR K2 (P1 G-code sha {sha[:16]}: deposited recess/opening >= 0.30 on >= 95%, >= 0.24 everywhere, floor tool = "
     f"surface tool)", ok_g, "; ".join(rows_g))
# controls
if r33.exists():
    o, rr = stl_eval(r33, which={(156.1, -1), (156.1, 1)})
    ctl("G-DOOR K2 STL run33 x156.1", not o, "; ".join(rr))
    o, rr = gc_eval(r33, which={(156.1, -1), (156.1, 1)})
    ctl("G-DOOR K2 P1 G-code run33 x156.1", not o, "; ".join(rr))
o, rr = stl_eval(out, which={(26.9, -1)}, force_depth=.20)
ctl("G-DOOR K2 STL 0.20-deep door (x26.9L)", not o, "; ".join(rr))


def shallow(xb, zm, S, T, xc, z0, z1):
    # 0.20-deep deposited door: lift every groove bead to 0.20 below the flank surface
    for xl in (xc - HX, xc + HX):
        u = xb - xl
        for k in range(len(zm)):
            yy = S[k]; fl = (np.abs(u) >= .40) & (np.abs(u) <= .75) & np.isfinite(yy)
            if fl.sum() >= 6:
                ref = np.polyval(np.polyfit(u[fl], yy[fl], 1), u)
                S[k] = np.where(np.abs(u) <= .25, np.maximum(yy, ref - .20), yy)
    for zl in (z0, z1):
        u = zm - zl
        for j0 in range(S.shape[1]):
            yy = S[:, j0]; fl = (np.abs(u) >= .40) & (np.abs(u) <= .80) & np.isfinite(yy)
            if fl.sum() >= 4:
                ref = np.polyval(np.polyfit(u[fl], yy[fl], 1), u)
                S[:, j0] = np.where(np.abs(u) <= .25, np.maximum(yy, ref - .20), yy)
    return S, T


def swap(xb, zm, S, T, xc, z0, z1):
    # floor tool swapped: every bead inside the groove band prints with another tool
    for xl in (xc - HX, xc + HX):
        T[:, np.abs(xb - xl) <= .25] = (T[:, np.abs(xb - xl) <= .25] + 1) % 4
    for zl in (z0, z1):
        T[np.abs(zm - zl) <= .25, :] = (T[np.abs(zm - zl) <= .25, :] + 1) % 4
    return S, T


o, rr = gc_eval(out, which={(26.9, -1)}, mod=shallow, D=D)
ctl("G-DOOR K2 P1 G-code 0.20-deep door (x26.9L)", not o, "; ".join(rr))
o, rr = gc_eval(out, which={(26.9, -1)}, mod=swap, D=D)
ctl("G-DOOR K2 P1 G-code floor tool swapped (x26.9L)", not o, "; ".join(rr))
print(f"G-DOOR K2 summary: {len(fails)} gate fail(s) {fails}; {len(cfail)} control(s) not failing {cfail}")
sys.exit(1 if fails or cfail else 0)
