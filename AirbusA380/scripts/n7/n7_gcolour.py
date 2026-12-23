"""N7 R6 G-COLOUR on the sliced gear G-code: actual tool per path (T0 white = slot 1, T1 charcoal = slot 2, T2 alloy =
slot 3; flush, tower, purge, support excluded).
usage: n7_gcolour.py OUTDIR CACHE_DIR PLATE_DIR [PLATE_DIR ...]
Per wheel face (axle along print y): visible-colour image = outermost deposited material seen along the face normal,
per layer row x 0.02 mm column, inside the wheel's own width. Hub: alloy coverage of the target disc (main 2.70, nose
2.50) >= 75 %, centroid of the visible alloy component <= 0.10 from the axle axis, equivalent diameter within +-0.15.
Charcoal ring: annulus hub/2 + 0.15 .. tyre/2 - 0.15 >= 75 % charcoal and <= 10 % alloy. Tread band: deposited stock at
radius >= tyre/2 - 0.30 from the axle >= 95 % charcoal. Piston (exposed band) alloy and cylinder white >= 95 % by
deposited area at every station (F1: cylinder alloy). Inventory: 44 faces per set (2 nose + 20 main wheels x 2 faces),
ids must match. Exit 1 on any FAIL or any passing control."""
import json, math, sys
from pathlib import Path
import numpy as np
import shapely as sh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n7_gwidth as W   # noqa: E402
import n7_units as U    # noqa: E402

COV, CEN, DTOL, RING, RING_AL, TREAD, BAND = .75, .10, .15, .75, .10, .95, .95
DX = .02
LOG = None
F1 = False


def log(s):
    print(s, flush=True)
    if LOG:
        with open(LOG, "a") as f:
            f.write(s+"\n")


def face_image(P, tl, fc):
    """rows: layers crossing the wheel; returns list of (zm, hh, xs, tool ids (-1 none))."""
    cx, cy, cz = fc["c"]
    Rt = fc["d"]/2
    yw = fc["yface"]-fc["s"]*(fc["w"]/2-U.RECESS)          # wheel centre y
    ys = np.arange(yw-fc["w"]/2-.06, yw+fc["w"]/2+.06+1e-9, DX)
    if fc["s"] > 0:
        ys = ys[::-1]                                           # outermost first
    xs = np.arange(cx-Rt, cx+Rt+1e-9, DX)
    rows = []
    for i, (z, hh) in enumerate(zip(P["z"], P["h"])):
        zm = z-hh/2
        if abs(zm-cz) > Rt:
            continue
        X, Y = np.meshgrid(xs, ys)                             # (ny, nx)
        ids = np.full(X.shape, -1)
        for t in (2, 1, 0):
            g = tl[t][i]
            if g.is_empty:
                continue
            hit = sh.contains_xy(g, X, Y)
            ids[hit] = t
        first = np.argmax(ids >= 0, axis=0)
        anyhit = (ids >= 0).any(axis=0)
        col = np.where(anyhit, ids[first, np.arange(len(xs))], -1)
        rows.append((zm, hh, xs, col))
    return rows


def hub_stats(rows, fc):
    cx, cz = fc["c"][0], fc["c"][2]
    Rh, Rt = fc["hub"]/2, fc["d"]/2
    tot = al = 0.
    ring_n = ring_c = ring_a = 0.
    ax = az = aa = 0.
    for zm, hh, xs, col in rows:
        r = np.hypot(xs-cx, zm-cz)
        w = DX*hh
        disc = r <= Rh
        tot += disc.sum()*w
        al += (disc & (col == 2)).sum()*w
        ann = (r >= Rh+.15) & (r <= Rt-.15)
        ring_n += ann.sum()*w
        ring_c += (ann & (col == 1)).sum()*w
        ring_a += (ann & (col == 2)).sum()*w
        comp = (col == 2) & (r <= Rh+.50)
        aa += comp.sum()*w
        ax += (xs[comp]).sum()*w
        az += comp.sum()*zm*w
    cov = al/tot if tot else 0.
    return dict(cov=cov, al_vis=aa, ring_c=ring_c/ring_n if ring_n else 0., ring_a=ring_a/ring_n if ring_n else 1.,
                deq=2*math.sqrt(aa/math.pi) if aa > 0 else 0.)
    if aa > 0:
        mx, mz = ax/aa, az/aa
        off = float(np.hypot(mx-cx, mz-cz))
        deq = 2*math.sqrt(aa/math.pi)
    else:
        off, deq = 9., 0.
    return dict(cov=cov, off=off, deq=deq, ring_c=ring_c/ring_n if ring_n else 0., ring_a=ring_a/ring_n if ring_n else 1.)


def hub_slab(P, tl, fc):
    """alloy deposited in the hub slab (face .. face-0.60, r <= hub/2+0.5): centroid offset and projected diameter."""
    cx, cy, cz = fc["c"]
    Rh = fc["hub"]/2+.5
    ya, yb = sorted((fc["yface"], fc["yface"]-fc["s"]*.60))
    A = X = Z = proj = 0.
    for i, (z, hh) in enumerate(zip(P["z"], P["h"])):
        zm = z-hh/2
        if abs(zm-cz) >= Rh:
            continue
        g = tl[2][i].intersection(sh.box(cx-Rh, ya, cx+Rh, yb))
        if g.is_empty or g.area <= 0:
            continue
        c = g.centroid
        A += g.area*hh; X += c.x*g.area*hh; Z += zm*g.area*hh
        b = g.bounds
        proj += (b[2]-b[0])*hh
    if A <= 0:
        return 9., 0.
    return float(np.hypot(X/A-cx, Z/A-cz)), 2*math.sqrt(proj/math.pi)


def tread_frac(P, tl, fc):
    """deposited charcoal fraction at radius >= tyre/2 - 0.30 from the axle, over the wheel width."""
    cx, cy, cz = fc["c"]
    Rt = fc["d"]/2
    r0 = Rt-.30
    yw = fc["yface"]-fc["s"]*(fc["w"]/2-U.RECESS)
    a = {t: 0. for t in (0, 1, 2)}
    for i, (z, hh) in enumerate(zip(P["z"], P["h"])):
        zm = z-hh/2
        dz = zm-cz
        if abs(dz) >= Rt:
            continue
        x1 = math.sqrt(Rt*Rt-dz*dz)+.10
        x0 = math.sqrt(max(r0*r0-dz*dz, 0.))
        reg = sh.union_all([sh.box(cx+x0, yw-fc["w"]/2, cx+x1, yw+fc["w"]/2), sh.box(cx-x1, yw-fc["w"]/2, cx-x0, yw+fc["w"]/2)])
        for t in a:
            g = tl[t][i]
            if not g.is_empty:
                a[t] += g.intersection(reg).area*hh
    s = sum(a.values())
    return a[1]/s if s else 0.


def band_frac(P, tl, info, off, name):
    """piston exposed band alloy and cylinder white, min fraction over stations (deposited area in a 0.8 r disc).
    A9 5.1: the piston value is INFO only (the horizontal disc double-counts where the alloy and white capsule unions
    overlap: both colours' areas are summed in the denominator); the cylinder white value stays binding."""
    mbs = {m["name"]: m for m in W.members(name, info, off)}
    out = {}
    for key, want in (("piston (exposed)", 2), ("cylinder", 2 if F1 else 0)):
        mb = mbs[key]
        r = .4*mb["nom"]
        worst = (1., None, 0., 0.)
        for t, c in W.stations(mb):
            if t < .05 or t > .95:
                continue
            i = W.layer_of(P, c[2])
            if i is None:
                continue
            d = sh.Point(c[0], c[1]).buffer(r, quad_segs=8)
            a = {k: tl[k][i].intersection(d).area for k in (0, 1, 2)}
            s = sum(a.values())
            v = a[want]/s if s > 0 else 0.
            if v < worst[0] or worst[1] is None:
                ov = tl[0][i].intersection(tl[2][i]).intersection(d).area
                wo = tl[0][i].difference(tl[2][i]).intersection(d).area
                worst = (min(v, worst[0]), (round(float(t), 5), i+1), ov, wo) if v < worst[0] else (worst[0], (round(float(t), 5), i+1), ov, wo)
        out[key] = (round(worst[0], 3), worst[1], W.TOOL[want], round(worst[2], 5), round(worst[3], 5))
    return out


# ------------------------------------------------------------------ A9 5.1 shaft-normal exterior probe (binding, piston)
PR_NAZ, PR_DR, PR_DS, PR_RM, PR_GLAND, PR_UNS = 360, .005, .02, .30, .12, .10


def _probe_frame(mb):
    p0, p1 = np.asarray(mb["p0"], float), np.asarray(mb["p1"], float)
    L = float(np.linalg.norm(p1-p0))
    a = (p1-p0)/L
    e1 = np.cross(a, [0., 1., 0.])
    if np.linalg.norm(e1) < 1e-6:
        e1 = np.cross(a, [1., 0., 0.])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(a, e1)
    return p0, p1, L, a, e1, e2


def shaft_probe(P, tl, mb):
    """stations every <= 0.02 along the whole exposed piston (t 0 at the lug .. 1 at the gland interface); at each,
    360 azimuths in the shaft-normal plane x 0.005 radial steps from the axis to nom/2 + 0.30. Each sample is looked up
    in the deposited tool unions of the layer containing its z. Per azimuth the outermost deposited sample decides the
    colour: alloy only if it is inside the alloy union and in no other tool's union (overlap = not alloy). Azimuths
    with no deposit in the searched radii are 'unsampled'. Returns one row per station."""
    p0, p1, L, a, e1, e2 = _probe_frame(mb)
    rmax = mb["nom"]/2+PR_RM
    rs = np.arange(0., rmax+1e-9, PR_DR)
    th = np.radians(np.arange(PR_NAZ)*360./PR_NAZ)
    dirs = np.cos(th)[:, None]*e1[None, :]+np.sin(th)[:, None]*e2[None, :]
    zt = np.asarray(P["z"], float)
    zb = zt-np.asarray(P["h"], float)
    half = 1.2*rmax+.05
    gc = {}

    def geo(li, k):
        if (li, k) not in gc:
            zm = (zt[li]+zb[li])/2
            c = p0+a*((zm-p0[2])/a[2])
            g = tl[k][li]
            g = sh.Polygon() if g.is_empty else g.intersection(sh.box(c[0]-half, c[1]-half, c[0]+half, c[1]+half))
            if not g.is_empty:
                sh.prepare(g)
            gc[(li, k)] = g
        return gc[(li, k)]

    ns = max(2, int(math.ceil(L/PR_DS))+1)
    rows = []
    ar = np.arange(PR_NAZ)
    for t in np.linspace(0., 1., ns):
        c = p0+(p1-p0)*t
        pts = c[None, None, :]+rs[None, :, None]*dirs[:, None, :]
        li = np.searchsorted(zt, pts[..., 2], side="left")
        lic = np.minimum(li, len(zt)-1)
        valid = (li < len(zt)) & (pts[..., 2] > zb[lic]-1e-9)
        hit = np.zeros((3,)+pts.shape[:2], bool)
        for l in np.unique(lic[valid]):
            m = valid & (lic == l)
            X, Y = pts[..., 0][m], pts[..., 1][m]
            for k in (0, 1, 2):
                g = geo(int(l), k)
                if not g.is_empty:
                    hit[k][m] = sh.contains_xy(g, X, Y)
        anyh = hit.any(0)
        has = anyh.any(1)
        jo = anyh.shape[1]-1-np.argmax(anyh[:, ::-1], axis=1)
        h0, h1, h2 = hit[0][ar, jo], hit[1][ar, jo], hit[2][ar, jo]
        al = has & h2 & ~h0 & ~h1
        wh = has & h0 & ~h1 & ~h2
        mix = has & h2 & (h0 | h1)
        n = int(has.sum())
        dg = (1.-t)*L
        rows.append(dict(t=round(float(t), 5), s_gland=round(dg, 4), z=round(float(c[2]), 4), sampled=n,
                         unsampled=PR_NAZ-n, alloy=int(al.sum()), white=int(wh.sum()), mixed=int(mix.sum()),
                         other=n-int(al.sum())-int(wh.sum())-int(mix.sum()), frac=(al.sum()/n if n else 0.),
                         binding=bool(dg >= PR_GLAND-1e-9)))
    return rows


def probe_fails(name, rows):
    bad = []
    for r in rows:
        if not r["binding"]:
            continue
        if r["frac"] < BAND:
            bad.append("%s piston probe t %.5f (%.3f from gland, z %.3f): alloy %d/%d sampled = %.1f%% < 95%% "
                       "(white %d mixed %d other %d)" % (name, r["t"], r["s_gland"], r["z"], r["alloy"], r["sampled"],
                                                         100*r["frac"], r["white"], r["mixed"], r["other"]))
        if r["unsampled"] > PR_UNS*PR_NAZ:
            bad.append("%s piston probe t %.5f: unsampled %d/360 > 10%%" % (name, r["t"], r["unsampled"]))
    return bad


def probe_summary(name, rows):
    b = [r for r in rows if r["binding"]]
    x = [r for r in rows if not r["binding"]]
    w = min(b, key=lambda r: (r["frac"], -r["unsampled"]))
    u = max(b, key=lambda r: r["unsampled"])
    s = ("%s piston probe: %d binding stations t %.3f..%.3f (%.4f mm apart), worst alloy %d/%d = %.1f%% at t %.5f, "
         "max unsampled %d/360 at t %.5f" % (name, len(b), b[0]["t"], b[-1]["t"], rows[0]["s_gland"]*(rows[1]["t"]-rows[0]["t"]),
                                             w["alloy"], w["sampled"], 100*w["frac"], w["t"], u["unsampled"], u["t"]))
    if x:
        s += " | report-only within 0.12 of gland: " + ", ".join(
            "t %.4f alloy %d white %d mixed %d uns %d" % (r["t"], r["alloy"], r["white"], r["mixed"], r["unsampled"]) for r in x)
    return s


def run_plate(P, info, ctl=None, piston_only=False):
    fails, faces, bands, probes = [], [], {}, {}
    for name in P["layout"]:
        d = P["dep"][name]
        off = P["layout"][name]["offset"]
        tl = {t: list(d["tool"][t]) for t in (0, 1, 2)}
        fcs = W.wheel_faces(name, info[name], off)
        if ctl:
            tl = ctl(P, name, fcs, tl)
        if piston_only:
            mb = next(m for m in W.members(name, info[name], off) if m["name"] == "piston (exposed)")
            probes[name] = shaft_probe(P, tl, mb)
            fails += probe_fails(name, probes[name])
            continue
        for fc in fcs:
            rows = face_image(P, tl, fc)
            st = hub_stats(rows, fc)
            st["off"], st["dbody"] = hub_slab(P, tl, fc)
            st["tread"] = tread_frac(P, tl, fc) if fc["s"] > 0 else None
            st["id"] = fc["id"]
            st["target"] = fc["hub"]
            faces.append(st)
            bad = []
            if st["cov"] < COV:
                bad.append("coverage %.1f%% < 75%%" % (100*st["cov"]))
            if st["off"] > CEN:
                bad.append("centre %.3f > 0.10" % st["off"])
            if abs(st["deq"]-fc["hub"]) > DTOL:
                bad.append("diameter %.3f vs %.2f +-0.15" % (st["deq"], fc["hub"]))
            if st["ring_c"] < RING or st["ring_a"] > RING_AL:
                bad.append("ring charcoal %.1f%% alloy %.1f%%" % (100*st["ring_c"], 100*st["ring_a"]))
            if st["tread"] is not None and st["tread"] < TREAD:
                bad.append("tread charcoal %.1f%% < 95%%" % (100*st["tread"]))
            if bad:
                fails.append("%s: %s" % (fc["id"], ", ".join(bad)))
        bands[name] = band_frac(P, tl, info[name], off, name)
        for k, (fr, at, want, _ov, _wo) in bands[name].items():
            if fr < BAND and k != "piston (exposed)":
                fails.append("%s %s %s fraction %.3f at (t, layer) %s" % (name, k, want, fr, at))
        mb = next(m for m in W.members(name, info[name], off) if m["name"] == "piston (exposed)")
        probes[name] = shaft_probe(P, tl, mb)
        fails += probe_fails(name, probes[name])
    return faces, bands, fails, probes


# ------------------------------------------------------------------ controls (on the first BR unit's face 0)
def _hub_reg(P, fc, i, grow=.05):
    cx, cy, cz = fc["c"]
    zm = P["z"][i]-P["h"][i]/2
    dz = zm-cz
    R = fc["hub"]/2+grow
    if abs(dz) >= R:
        return sh.Polygon()
    x = math.sqrt(R*R-dz*dz)
    yw = fc["yface"]-fc["s"]*(fc["w"]/2-U.RECESS)
    return sh.box(cx-x, yw-fc["w"]/2, cx+x, yw+fc["w"]/2)


def _pick(P, name, fcs):
    return name.startswith("BR") and fcs[0]


def c_suppress(P, name, fcs, tl):
    if not _pick(P, name, fcs):
        return tl
    fc = fcs[0]
    for i in range(len(P["z"])):
        reg = _hub_reg(P, fc, i)
        if not reg.is_empty:
            tl[2][i] = tl[2][i].difference(reg)
    return tl


def c_tool2(P, name, fcs, tl):
    if not _pick(P, name, fcs):
        return tl
    fc = fcs[0]
    for i in range(len(P["z"])):
        reg = _hub_reg(P, fc, i)
        if not reg.is_empty:
            moved = tl[2][i].intersection(reg)
            tl[2][i] = tl[2][i].difference(reg)
            tl[1][i] = tl[1][i].union(moved)
    return tl


def c_offaxis(P, name, fcs, tl):
    if not _pick(P, name, fcs):
        return tl
    fc = fcs[0]
    import shapely.affinity as sa
    for i in range(len(P["z"])):
        reg = _hub_reg(P, fc, i)
        if reg.is_empty:
            continue
        hub = tl[2][i].intersection(reg)
        moved = sa.translate(hub, .30, 0.)
        tl[2][i] = tl[2][i].difference(reg).union(moved)
        tl[1][i] = tl[1][i].difference(moved)
    return tl


def c_tread(P, name, fcs, tl):
    if not _pick(P, name, fcs):
        return tl
    fc = fcs[0]
    cx, cy, cz = fc["c"]
    Rt = fc["d"]/2
    r0 = Rt-.45
    yw = fc["yface"]-fc["s"]*(fc["w"]/2-U.RECESS)
    for i, (z, hh) in enumerate(zip(P["z"], P["h"])):
        dz = z-hh/2-cz
        if abs(dz) >= Rt:
            continue
        x1 = math.sqrt(Rt*Rt-dz*dz)+.10
        x0 = math.sqrt(max(r0*r0-dz*dz, 0.))
        reg = sh.union_all([sh.box(cx+x0, yw-fc["w"]/2-.1, cx+x1, yw+fc["w"]/2+.1),
                            sh.box(cx-x1, yw-fc["w"]/2-.1, cx-x0, yw+fc["w"]/2+.1)])
        moved = tl[1][i].intersection(reg)
        tl[1][i] = tl[1][i].difference(reg)
        tl[2][i] = tl[2][i].union(moved)
    return tl


CONTROLS = [("a one hub suppressed", c_suppress), ("b one hub on tool 2 (charcoal)", c_tool2),
            ("c a hub 0.30 off axis", c_offaxis), ("d a tread band in alloy", c_tread)]


def make_swap(info, t0=.94, wedge=30.):
    """A9 5.1 control: a 30 deg outer-bead colour swap (alloy -> white) on the piston at t0 (near the gland), in the
    layers the t0 shaft-normal section crosses. Wedge centred on probe azimuth 90 deg (horizontal rays); its
    horizontal half-angle is atan(tan(15 deg)/a_z) so it covers 30 probe azimuths; radial band nom/2-0.45 .. +0.40."""
    def c_swap(P, name, fcs, tl):
        off = P["layout"][name]["offset"]
        mb = next(m for m in W.members(name, info[name], off) if m["name"] == "piston (exposed)")
        p0, p1, L, a, e1, e2 = _probe_frame(mb)
        c = p0+(p1-p0)*t0
        R0 = mb["nom"]/2
        r0, r1 = max(R0-.45, 0.), R0+.40
        hz = math.atan(math.tan(math.radians(wedge/2))/abs(a[2]))
        e2h = np.array([e2[0], e2[1]])/np.hypot(e2[0], e2[1])
        base = math.atan2(e2h[1], e2h[0])
        ang = np.linspace(base-hz, base+hz, 25)
        zt = np.asarray(P["z"], float)
        zb = zt-np.asarray(P["h"], float)
        n = 0
        for i in range(len(zt)):
            if zt[i] < c[2]-.07 or zb[i] > c[2]+.07:
                continue
            zm = (zt[i]+zb[i])/2
            ca = p0+a*((zm-p0[2])/a[2])
            outer = [(ca[0]+r1*math.cos(q), ca[1]+r1*math.sin(q)) for q in ang]
            inner = [(ca[0]+r0*math.cos(q), ca[1]+r0*math.sin(q)) for q in ang[::-1]]
            reg = sh.Polygon(outer+inner)
            moved = tl[2][i].intersection(reg)
            if moved.is_empty:
                continue
            n += 1
            tl[2][i] = tl[2][i].difference(reg)
            tl[0][i] = tl[0][i].union(moved)
        tl["_swapped_layers"] = n
        return tl
    return c_swap


def main():
    global LOG
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    cache = Path(sys.argv[2])
    LOG = out/"gcolour.log"
    info = json.loads(W.UNITS_JSON.read_text())
    allok, res = True, {}
    for pd in sys.argv[3:]:
        P = W.load_plate(pd, cache)
        faces, bands, fails, probes = run_plate(P, info)
        units = list(P["layout"])
        exp = sum(len(W.wheel_faces(n, info[n], P["layout"][n]["offset"])) for n in units)
        ids = [f["id"] for f in faces]
        if len(set(ids)) != len(ids) or len(ids) != exp:
            fails.append("inventory %d faces, %d expected" % (len(ids), exp))
        if len(units) == 5 and len(ids) != 44:
            fails.append("inventory %d faces != 44 per set" % len(ids))
        hub = [f for f in faces]
        log("== %s: %d faces (%s)" % (P["name"], len(ids), "44 per set" if len(units) == 5 else "coupon"))
        for tg in sorted(set(f["target"] for f in hub)):
            hs = [f for f in hub if f["target"] == tg]
            log("  hub target %.2f: %d faces, visible diameter %.3f..%.3f, deposited hub body %.3f..%.3f" % (
                tg, len(hs), min(f["deq"] for f in hs), max(f["deq"] for f in hs), min(f["dbody"] for f in hs), max(f["dbody"] for f in hs)))
        log("  hub coverage min %.1f%% | centre max %.3f | visible diameter %.3f..%.3f (main 2.70 / nose 2.50) | ring charcoal min %.1f%% "
            "alloy max %.1f%% | tread charcoal min %.1f%%" % (
                100*min(f["cov"] for f in hub), max(f["off"] for f in hub), min(f["deq"] for f in hub), max(f["deq"] for f in hub),
                100*min(f["ring_c"] for f in hub), 100*max(f["ring_a"] for f in hub),
                100*min(f["tread"] for f in hub if f["tread"] is not None)))
        for n, b in bands.items():
            fr, at, _w, ov, wo = b["piston (exposed)"]
            log("  %s cylinder white (binding, horizontal disc): %s" % (n, b["cylinder"][:3]))
            log("  INFO %s piston horizontal-disc alloy fraction %.3f at (t, layer) %s - not binding (A9 5.1): the disc "
                "denominator sums the alloy and white capsule unions, so their overlap (%.5f mm2 here) is counted twice; "
                "white-only area %.5f mm2" % (n, fr, at, ov, wo))
            log("  " + probe_summary(n, probes[n]))
        for f in fails:
            log("  FAIL " + f)
        ok = not fails
        allok &= ok
        log("GATE G-COLOUR %s %s (%d fails)" % (P["name"], "PASS" if ok else "FAIL", len(fails)))
        res[P["name"]] = dict(faces=faces, bands=bands, fails=fails, probes=probes)
        crit = {"a": lambda f: f["cov"] < COV, "b": lambda f: f["cov"] < COV, "c": lambda f: f["off"] > CEN,
                "d": lambda f: (f["tread"] is not None and f["tread"] < TREAD) or f["ring_a"] > RING_AL}
        br = next(n for n in units if n.startswith("BR"))
        fid = W.wheel_faces(br, info[br], P["layout"][br]["offset"])[0]["id"]
        f0 = next(f for f in faces if f["id"] == fid)
        for lab, fn in CONTROLS:
            cfaces, _, cf, _ = run_plate(dict(P, layout={br: P["layout"][br]}), info, ctl=fn)
            g = next(f for f in cfaces if f["id"] == fid)
            ok_base = not crit[lab[0]](f0)
            new = ["%s: cov %.1f%% centre %.3f tread %s ring alloy %.1f%%" % (fid, 100*g["cov"], g["off"],
                   "%.1f%%" % (100*g["tread"]) if g["tread"] is not None else "-", 100*g["ring_a"])] if (crit[lab[0]](g) and ok_base) else []
            if not ok_base:
                new = []
                log("  control (%s): criterion already fails at baseline on %s (uninformative)" % (lab, fid))
            failed = bool(new)
            allok &= failed
            log("  control (%s): %s -> %s" % (lab, "; ".join(new[:2])[:260] or "no new fail",
                                             "NEGATIVE CONTROL OK" if failed else "CONTROL PASSED (BAD)"))
        # A9 5.1 control e: 30 deg outer-bead colour swap at t 0.94 on each unit (each hand), must FAIL the probe
        sw = make_swap(info)
        for n in units:
            base = probe_fails(n, probes[n])
            _, _, cf, cpr = run_plate(dict(P, layout={n: P["layout"][n]}), info, ctl=sw, piston_only=True)
            new = [f for f in cf if f not in base]
            near = [r for r in cpr[n] if r["binding"] and r["frac"] < BAND]
            ok_c = bool(new) and not base
            allok &= ok_c
            log("  control (e 30 deg outer-bead colour swap at t 0.94) on %s: %d failing binding stations t %s; %s -> %s" % (
                n, len(near), ("%.3f..%.3f" % (near[0]["t"], near[-1]["t"])) if near else "-",
                (new[0][:200] if new else "no new fail") if not base else "baseline already fails (uninformative)",
                "NEGATIVE CONTROL OK" if ok_c else "CONTROL PASSED (BAD)"))
    (out/"gcolour.json").write_text(json.dumps(res, indent=1, default=str))
    log("G-COLOUR overall %s" % ("PASS" if allok else "FAIL"))
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
