"""N7 R6 G-WIDTH on the sliced gear G-code (deposited stock, print orientation).
usage: n7_gwidth.py OUTDIR PLATE_DIR [PLATE_DIR ...]      (PLATE_DIR holds sliced.3mf + layout.json)
Deposited stock = union of object beads (radius - arc error), tools T0 white / T1 charcoal / T2 alloy; support beads apart.
Members are the n7_units.py centrelines (units.json info + MEM/SL/TENON constants), body -> print (print_M) -> plate
(layout offset). Per station (0.05 mm along each member): the layer that holds the centreline point, the deposited
component within 0.15 of it clipped to a disc, width = 2 x max inscribed radius; members > 45 deg from vertical also
take the contiguous vertical stack through the point x cos(elevation). Connectivity: the member capsule region per layer,
layer components linked when they share a >= 0.03 landing; root A (t = 0) and root B (t = 1) must share a component.
Also: one body per unit, isolated starts (no >= 0.03 landing on the unit's own prior layer), bridge landings (air spans
> 0.20 of an object bead need >= 0.03 on prior-layer stock at both ends), support zones (tenon, link web, between twins,
hub/tyre seam), first-layer tread landings >= 0.45. Exit 1 on any FAIL or any passing control."""
import hashlib, io, json, math, pickle, sys, time, zipfile
from pathlib import Path
import numpy as np
import shapely as sh
import shapely.affinity as sa

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from coupon_paths import parse_gcode  # noqa: E402
import n7_units as U                  # noqa: E402
import n5_gear as G                   # noqa: E402

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
UNITS_JSON = R/"n7/r1/units"/__import__("os").environ.get("N7_UNITS","u1")/"units.json"
TOOL = {0: "white", 1: "charcoal", 2: "alloy"}
WMIN, LAND, STEP = .45, .03, .05
LOG = None


def log(s):
    print(s, flush=True)
    if LOG:
        with open(LOG, "a") as f:
            f.write(s+"\n")


# ------------------------------------------------------------------ deposited stock
def load_plate(pdir, cache):
    pdir = Path(pdir)
    p3 = pdir/"sliced.3mf"
    sha = hashlib.sha256(p3.read_bytes()).hexdigest()
    cf = Path(cache)/("dep-%s-%s.pkl" % (pdir.name, sha[:12]))
    if cf.exists():
        return pickle.loads(cf.read_bytes())
    layout = json.loads((pdir/"layout.json").read_text())
    with zipfile.ZipFile(p3) as z, z.open("Metadata/plate_1.gcode") as st:
        layers, _ = parse_gcode(io.TextIOWrapper(st))
    boxes = {k: (v["bbox"][0][0]-2., v["bbox"][0][1]-2., v["bbox"][1][0]+2., v["bbox"][1][1]+2.) for k, v in layout.items()}
    dep = {k: dict(obj=[], sup=[], tool={t: [] for t in TOOL}, beads=[]) for k in layout}
    for L in layers:
        per = {k: dict(o=[], s=[]) for k in layout}
        for q in L.beads:
            if q.path.length <= 0:
                continue
            mx, my = q.mid
            k = next((k for k, b in boxes.items() if b[0] <= mx <= b[2] and b[1] <= my <= b[3]), None)
            if k is None:
                continue
            f = q.feature.lower()
            if "support" in f:
                per[k]["s"].append(q)
            elif not q.auxiliary:
                per[k]["o"].append(q)
        for k in layout:
            o, s = per[k]["o"], per[k]["s"]
            rad = [max(q.radius-q.error, 1e-3) for q in o]
            d = dep[k]
            d["obj"].append(sh.union_all(sh.buffer([q.path for q in o], rad, quad_segs=8)) if o else sh.Polygon())
            for t in TOOL:
                sel = [(q.path, r) for q, r in zip(o, rad) if q.tool == t]
                d["tool"][t].append(sh.union_all(sh.buffer([a for a, _ in sel], [b for _, b in sel], quad_segs=8)) if sel else sh.Polygon())
            d["sup"].append(sh.union_all(sh.buffer([q.path for q in s], [q.radius for q in s], quad_segs=6)) if s else sh.Polygon())
            d["beads"].append([(np.asarray(q.path.coords), max(q.radius-q.error, 1e-3), q.tool, q.feature) for q in o])
    res = dict(z=[L.z for L in layers], h=[L.h for L in layers], dep=dep, layout=layout, sha=sha, name=pdir.name)
    cf.write_bytes(pickle.dumps(res))
    return res


def layer_of(P, zc):
    for i, (z, h) in enumerate(zip(P["z"], P["h"])):
        if z-h-1e-9 < zc <= z+1e-9:
            return i
    return None


def plate_M(info, off):
    T = np.eye(4); T[:3, 3] = off
    return T@np.asarray(info["print_M"])


def mic(g, cap=2.0):
    """2 x max inscribed radius (bisection on negative buffer)."""
    if g.is_empty:
        return 0.
    lo, hi = 0., cap/2
    for _ in range(11):
        m = (lo+hi)/2
        if g.buffer(-m, quad_segs=4).is_empty:
            hi = m
        else:
            lo = m
    return 2*lo


# ------------------------------------------------------------------ members (body frame -> plate)
def members(name, info, off):
    h = info["unit"]
    left = name[1] == "L"
    sgn = -1. if left else 1.
    M = plate_M(info, off)

    def tp(p):
        p = np.asarray(p, float)
        return (M@np.r_[p, 1.])[:3]

    def my(p):                      # R-frame constant -> this hand
        p = np.asarray(p, float).copy(); p[1] *= sgn; return p
    Ax = U.Axis(info["P"], info["top"])
    m = U.MEM[h]
    rp, rc = m["pis"]/2, m["cyl"]/2
    sl, sg = info["s_lug"], info["s_gland"]
    lw, lt = (.70, .75) if h == "N" else (.60, .60)
    a0 = rp+.20
    lo_s, up_s = sl-.20, sg+.15
    d = info["link_apex_offset"]
    apex = ((lo_s+up_s)/2, a0+d)
    out = []

    def add(nm, p0, p1, nom, kind="rod", new=True):
        out.append(dict(name=nm, p0=tp(p0), p1=tp(p1), nom=nom, kind=kind, new=new))
    add("piston (exposed)", Ax.pt(sl), Ax.pt(sg), 2*rp, new=False)
    zc = U.CUT[h]
    s_cut = (zc-Ax.P[2])/Ax.u[2]
    add("cylinder", Ax.pt(sg+.30), Ax.pt(s_cut-.05), 2*rc, new=False)
    add("torque link lower", Ax.pt(lo_s, a0), Ax.pt(*apex), min(lw, lt))
    add("torque link upper", Ax.pt(*apex), Ax.pt(up_s, a0), min(lw, lt))
    if h == "N":
        sb = info["brace_root_s"]
        add("drag brace", Ax.pt(sb), U.NOSE_BRACE_END, .80)
    elif h == "WR":
        sb = (9.2-Ax.P[2])/Ax.u[2]
        add("forward drag brace", Ax.pt(sb), my(info["brace_end"]), .75)
        X = U.STRUT["WR"][0]
        # u3 method note: sample the stay as built (its end is trimmed below the wing, units.json stay_end); u1/u2 path otherwise
        add("side stay", my((X, 24.9, 7.5)), my(tuple(info.get("stay_end", (X, 19.5, 13.0)))), .85)
    else:
        sb = (6.30-Ax.P[2])/Ax.u[2]
        add("drag brace lower", Ax.pt(sb), my(info["knee"]), .75)
        add("drag brace upper", my(info["knee"]), my(info["brace_end"]), .75)
    if h != "N":
        be, bt = info["bta"]
        add("BTA", my(be), my(bt), .65)
        Mb = np.c_[G.rot_y(info["trim"]), Ax.P]
        x0, x1 = info["beam"]
        add("bogie beam", Mb@np.r_[x0+.30, 0, 0, 1.], Mb@np.r_[x1-.30, 0, 0, 1.], 1.00)
    if h == "WR":
        out.append(dict(name="leg door", kind="plate", nom=.80, new=True,
                        pts=[tp(my((x, 25.852, z))) for x in np.arange(132.8, 136.3, .25) for z in np.arange(7.0, 14.0, .12)
                             if "door" not in info or sh.Polygon(info["door"]).buffer(-.20).contains(sh.Point(x, z))]))   # u3: inside the built door
    return out


def stations(mb):
    if mb["kind"] == "plate":
        return [(i/(len(mb["pts"])-1), p) for i, p in enumerate(mb["pts"])]
    p0, p1 = mb["p0"], mb["p1"]
    n = max(2, int(np.linalg.norm(p1-p0)/STEP)+1)
    return [(t, p0+(p1-p0)*t) for t in np.linspace(0, 1, n)]


def elev(mb):
    if mb["kind"] == "plate":
        return 90.
    d = mb["p1"]-mb["p0"]
    return math.degrees(math.atan2(abs(d[2]), np.hypot(d[0], d[1])))


def width_at(P, obj, mb, c):
    i = layer_of(P, c[2])
    if i is None:
        return 0., None
    g = obj[i]
    rl = .5*mb["nom"]+.35
    loc = g.intersection(sh.Point(c[0], c[1]).buffer(rl, quad_segs=8))
    near = sh.Point(c[0], c[1]).buffer(max(.15, .5*mb["nom"]-.05), quad_segs=8)
    parts = [sh.Polygon(q.exterior) for q in sh.get_parts(loc) if q.intersects(near)]
    if not parts:
        return 0., i
    w = max(mic(q, 2*rl) for q in parts)
    e = elev(mb)
    if e < 45.:                      # near-horizontal: vertical stack through the point
        pt = sh.Point(c[0], c[1]).buffer(.03, quad_segs=4)
        j0 = j1 = i
        while j0-1 >= 0 and obj[j0-1].intersects(pt):
            j0 -= 1
        while j1+1 < len(obj) and obj[j1+1].intersects(pt):
            j1 += 1
        depth = (P["z"][j1]-(P["z"][j0]-P["h"][j0]))*math.cos(math.radians(e))
        w = min(w, depth)
    return w, i


def capsule_layer(mb, zm, rc):
    """xy region of layer mid-plane zm within rc of the member (sampled)."""
    discs = []
    if mb["kind"] == "plate":
        return sh.Polygon()
    for _, c in stations(mb):
        dz = abs(c[2]-zm)
        if dz < rc:
            discs.append(sh.Point(c[0], c[1]).buffer(math.sqrt(rc*rc-dz*dz), quad_segs=6))
    return sh.union_all(discs) if discs else sh.Polygon()


def landing(a, b):
    x = a.intersection(b)
    return (not x.is_empty) and not x.buffer(-LAND/2, quad_segs=4).is_empty


def connected(P, obj, mb):
    """member capsule region: root A (t=0) and root B (t=1) in one landing-linked component."""
    rc = .5*mb["nom"]+.10
    comps, idx = [], {}
    lay = sorted(set(i for i in (layer_of(P, c[2]) for _, c in stations(mb)) if i is not None))
    if not lay:
        return False, "no layers"
    lo, hi = max(0, lay[0]-int(rc/.12)-1), min(len(obj)-1, lay[-1]+int(rc/.12)+1)
    for i in range(lo, hi+1):
        zm = P["z"][i]-P["h"][i]/2
        reg = obj[i].intersection(capsule_layer(mb, zm, rc))
        for q in sh.get_parts(reg):
            if q.area > 1e-5:
                idx.setdefault(i, []).append(len(comps)); comps.append((i, q))
    par = list(range(len(comps)))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for i in idx:
        for a in idx[i]:
            for b in idx.get(i+1, []):
                if landing(comps[a][1], comps[b][1]):
                    par[f(a)] = f(b)
    ends = []
    for t in (0., 1.):
        c = mb["p0"]+(mb["p1"]-mb["p0"])*t
        i = layer_of(P, c[2])
        pt = sh.Point(c[0], c[1]).buffer(max(.15, .5*mb["nom"]-.05))
        ends.append(set(f(k) for k in idx.get(i, []) if comps[k][1].intersects(pt)))
    ok = bool(ends[0] & ends[1])
    return ok, "rootA comps %d rootB comps %d" % (len(ends[0]), len(ends[1]))


def bodies(obj):
    comps, idx = [], {}
    for i, g in enumerate(obj):
        for q in sh.get_parts(g):
            if q.area > 1e-5:
                idx.setdefault(i, []).append(len(comps)); comps.append(q)
    par = list(range(len(comps)))

    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    for i in idx:
        for a in idx[i]:
            for b in idx.get(i+1, []):
                if comps[a].intersects(comps[b]) and comps[a].intersection(comps[b]).area > 1e-6:
                    par[f(a)] = f(b)
    return len(set(f(k) for k in range(len(comps))))


def isolated(P, obj, sup, off):
    errs = []
    for i in range(1, len(obj)):
        prev = obj[i-1]
        for q in sh.get_parts(obj[i]):
            if q.area < 1e-4 or landing(q, prev):
                continue
            c = np.asarray(q.centroid.coords[0])
            sp = sh.union_all(sup[max(0, i-3):i])
            errs.append(dict(layer=i+1, z=round(P["z"][i], 3), area=round(q.area, 4), on_support=bool(landing(q, sp)),
                             xy_print=(c-np.asarray(off[:2])).round(2).tolist()))
    return errs


def bridges(P, obj, sup, beads):
    """object-bead air spans > 0.20 over prior-layer stock: both ends need >= 0.03 landing."""
    bad, n = [], 0
    for i in range(1, len(obj)):
        prior = obj[i-1].union(sh.union_all(sup[max(0, i-3):i]))
        sh.prepare(prior)
        cand = [(sh.LineString(co), co, t, feat) for co, r, t, feat in beads[i] if len(co) > 1]
        if not cand:
            continue
        inside = sh.contains(prior, [c[0] for c in cand])
        pb = prior.buffer(1e-6)
        sh.prepare(pb)
        for (ln, co, t, feat), ins in zip(cand, inside):
            if ins or ln.length < .2:
                continue
            rr = float(np.mean([r for c2, r, t2, f2 in beads[i] if c2 is co] or [.2]))
            air = ln.difference(prior.buffer(rr, quad_segs=4))
            for a in sh.get_parts(air):
                if a.length <= .20:
                    continue
                n += 1
                lands = []
                closed_loop = bool(np.allclose(co[0], co[-1]))
                for e in (a.coords[0], a.coords[-1]):
                    ep = sh.Point(e)
                    d0 = ln.project(ep)
                    # contiguous on-stock length adjacent to this end, on the far side from the span
                    mid = ln.project(a.interpolate(.5, normalized=True))
                    sgn = -1 if d0 < mid else 1
                    L, started = 0., False
                    for k in range(1, int((2*rr+.10)/.01)+1):
                        s = d0+sgn*k*.01
                        if closed_loop and s < 0:
                            s += ln.length
                        if closed_loop and s > ln.length:
                            s -= ln.length
                        if s < 0 or s > ln.length:
                            break
                        inn = pb.contains(ln.interpolate(s))
                        if inn:
                            started = True
                            L += .01
                            if L >= .08:
                                break
                        elif started:
                            break
                    closed = np.allclose(co[0], co[-1])
                    if closed and L < LAND:
                        L = max(L, 0.)
                    lands.append(L)
                if min(lands) < LAND:
                    c = a.interpolate(.5, normalized=True)
                    bad.append(dict(layer=i+1, z=round(P["z"][i], 3), span=round(a.length, 3), lands=[round(x, 3) for x in lands],
                                    feature=feat, tool=t, xy=(round(c.x, 2), round(c.y, 2))))
    return n, bad


# ------------------------------------------------------------------ support zones (R3 rule 3)
def zones(name, info, off, P):
    """forbidden-support regions per layer: tenon hull, link web, between twins, hub/tyre seam ring."""
    import trimesh
    h = info["unit"]
    left = name[1] == "L"
    M = plate_M(info, off)
    zs = {}
    udir = UNITS_JSON.parent/"print"
    W = np.load(udir/("%s-white.npz" % name))
    tm = trimesh.Trimesh(W["v"]+np.asarray(off), W["f"], process=True)
    zc = U.CUT[h]
    Rm = M[:3, :3]
    n_pl = Rm@np.array([0, 0, 1.])
    p_pl = (M@np.r_[0, 0, zc, 1.])[:3]
    tenon = []
    for i, (z, hh) in enumerate(zip(P["z"], P["h"])):
        zm = z-hh/2
        if zm < tm.bounds[0][2] or zm > tm.bounds[1][2]:
            tenon.append(sh.Polygon()); continue
        sec = tm.section(plane_origin=[0, 0, zm], plane_normal=[0, 0, 1])
        polys = [sh.Polygon(e).buffer(0) for e in (sec.discrete if sec is not None else []) if len(e) >= 3]
        if not polys:
            tenon.append(sh.Polygon()); continue
        g = sh.union_all(polys)
        # half-plane n.x >= n.p at this z: nx x + ny y >= n.p - nz zm
        nx, ny, nz = n_pl
        rhs = n_pl@p_pl-nz*zm
        bx = g.bounds
        cs = [(bx[0]-1, bx[1]-1), (bx[2]+1, bx[1]-1), (bx[2]+1, bx[3]+1), (bx[0]-1, bx[3]+1)]
        keep = [c for c in cs if nx*c[0]+ny*c[1] >= rhs]
        if len(keep) == 4:
            hp = sh.box(bx[0]-1, bx[1]-1, bx[2]+1, bx[3]+1)
        elif not keep:
            hp = sh.Polygon()
        else:
            big = sh.box(bx[0]-1, bx[1]-1, bx[2]+1, bx[3]+1)
            hp = sh.Polygon([(x, y) for x in np.linspace(bx[0]-1, bx[2]+1, 60) for y in (bx[1]-1, bx[3]+1)]).convex_hull
            # exact clip: sample grid half-plane as polygon via line split
            import shapely.ops as so
            if abs(ny) > 1e-9:
                xa, xb = bx[0]-1, bx[2]+1
                ln = sh.LineString([(xa, (rhs-nx*xa)/ny), (xb, (rhs-nx*xb)/ny)])
            else:
                xv = rhs/nx
                ln = sh.LineString([(xv, bx[1]-1), (xv, bx[3]+1)])
            parts = list(so.split(big, ln.buffer(0).boundary if False else ln).geoms) if big.intersects(ln) else [big]
            hp = sh.union_all([q for q in parts if nx*q.representative_point().x+ny*q.representative_point().y >= rhs])
        tenon.append(filled(g.intersection(hp)) if not hp.is_empty else sh.Polygon())
    zs["tenon"] = tenon
    # link web: polygon between the straps and the piston in the leg plane, y +-lt/2 (strap thickness)
    Ax = U.Axis(info["P"], info["top"])
    m = U.MEM[h]
    rp = m["pis"]/2
    sl, sg = info["s_lug"], info["s_gland"]
    lw, lt = (.70, .75) if h == "N" else (.60, .60)
    a0 = rp+.20
    lo_s, up_s = sl-.20, sg+.15
    d = info["link_apex_offset"]
    ap = ((lo_s+up_s)/2, a0+d)
    # web = triangle (lo_s,a0)-(apex)-(up_s,a0) shrunk by half the strap width, plus the band down to the piston surface
    tri = sh.Polygon([(lo_s, a0), ap, (up_s, a0)]).buffer(-lw/2-.05)
    band = sh.Polygon([(lo_s+.35, rp+.05), (lo_s+.35, a0), (up_s-.35, a0), (up_s-.35, rp+.05)])
    web2 = (tri.union(band) if not tri.is_empty else band).buffer(0)
    if web2.geom_type != "Polygon":
        web2 = max(sh.get_parts(web2), key=lambda g: g.area)
    web = []
    for i, (z, hh) in enumerate(zip(P["z"], P["h"])):
        zm = z-hh/2
        pts = []
        for (s, a) in np.asarray(web2.exterior.coords) if web2.geom_type == "Polygon" else []:
            pts.append((M@np.r_[Ax.pt(s, a), 1.])[:3])
        web.append(_prism_slice(pts, Ax, M, zm, lt/2))
    zs["link web"] = web
    # between twins (mains) / twin nose wheels: per axle, box between the inner tyre faces, below the axle top
    tw = []
    axles = [np.asarray(a) for a in info["axles"]]
    T = U.TYRE["nose" if h == "N" else "main"]
    if h == "N":
        gaps = [(-U.NOSE_TY+T["w"]/2, U.NOSE_TY-T["w"]/2)]
        offs = None
    else:
        offs = U.OFF[h]
    boxes = []
    for k, a in enumerate(axles):
        if h == "N":
            y0, y1 = gaps[0]
        else:
            y0, y1 = -offs[k]+T["w"]/2, offs[k]-T["w"]/2
        c = (M@np.r_[a, 1.])[:3]
        boxes.append((c, y0+.10, y1-.10, T["d"]/2*.80))
    for i, (z, hh) in enumerate(zip(P["z"], P["h"])):
        zm = z-hh/2
        g = [sh.box(c[0]-rr, c[1]+min(y0, y1), c[0]+rr, c[1]+max(y0, y1)) for c, y0, y1, rr in boxes if zm < c[2]+.0]
        tw.append(sh.union_all(g) if g else sh.Polygon())
    zs["between twins"] = tw
    # hub/tyre colour seam: every wheel face, ring hub/2 +- 0.30 projected (axle along print y), 0.6 deep from the face
    sm = []
    faces = wheel_faces(name, info, off)
    for i, (z, hh) in enumerate(zip(P["z"], P["h"])):
        zm = z-hh/2
        g = []
        for fc in faces:
            dz = zm-fc["c"][2]
            r1 = fc["hub"]/2+.30
            if abs(dz) >= r1:
                continue
            r0 = fc["hub"]/2-.30
            x1 = math.sqrt(r1*r1-dz*dz)
            x0 = math.sqrt(max(r0*r0-dz*dz, 0.))
            ya, yb = sorted((fc["yface"], fc["yface"]-fc["s"]*.60))
            for s in (-1, 1):
                g.append(sh.box(fc["c"][0]+min(s*x0, s*x1), ya, fc["c"][0]+max(s*x0, s*x1), yb))
        sm.append(sh.union_all(g) if g else sh.Polygon())
    zs["hub/tyre seam"] = sm
    return zs


def _prism_slice(pts, Ax, M, zm, hy):
    """slice of the prism (polygon pts in the leg plane, +-hy along body y) at plate z zm."""
    if len(pts) < 3:
        return sh.Polygon()
    pts = np.asarray(pts)
    # the leg plane maps to a plate plane containing the print y axis; intersect each polygon edge with z = zm
    xs = []
    n = len(pts)
    for k in range(n):
        a, b = pts[k], pts[(k+1) % n]
        if (a[2]-zm)*(b[2]-zm) <= 0 and abs(b[2]-a[2]) > 1e-9:
            t = (zm-a[2])/(b[2]-a[2])
            xs.append(a+(b-a)*t)
    if len(xs) < 2:
        return sh.Polygon()
    xs = np.asarray(xs)
    yc = xs[:, 1].mean()
    return sh.box(xs[:, 0].min(), yc-hy, xs[:, 0].max(), yc+hy)


def wheel_faces(name, info, off):
    """44-face inventory helper: every wheel face of the unit in plate coords (axle along print y)."""
    h = info["unit"]
    M = plate_M(info, off)
    out = []
    if h == "N":
        T = U.TYRE["nose"]
        a = np.asarray(info["axles"][0])
        for k, s in enumerate((1, -1)):
            yc = s*U.NOSE_TY
            for f in (1, -1):
                c = (M@np.r_[a[0], a[1]+yc, a[2], 1.])[:3]
                yface = c[1]+f*(T["w"]/2-U.RECESS)
                out.append(dict(id="%s ax0 w%s f%s" % (name, "R" if s > 0 else "L", "+" if f > 0 else "-"), c=c, yface=yface,
                                s=f, hub=T["hub"], d=T["d"], w=T["w"], ring=(T["d"]-T["hub"])/2-.0, outer=(f*s > 0)))
        return out
    T = U.TYRE["main"]
    for k, a in enumerate(info["axles"]):
        a = np.asarray(a)
        for s in (1, -1):
            yc = s*U.OFF[h][k]
            for f in (1, -1):
                c = (M@np.r_[a[0], a[1]+yc, a[2], 1.])[:3]
                yface = c[1]+f*(T["w"]/2-U.RECESS)
                out.append(dict(id="%s ax%d w%s f%s" % (name, k, "+" if s > 0 else "-", "+" if f > 0 else "-"), c=c, yface=yface,
                                s=f, hub=T["hub"], d=T["d"], w=T["w"], outer=(f*s > 0)))
    return out


# ------------------------------------------------------------------ gate
def first_layer(P, obj, name, info, off, clip=0.):
    """tread landings on layer 1: every tyre's first-layer footprint width (MIC) >= 0.45."""
    res = []
    for fc in wheel_faces(name, info, off):
        if fc["s"] < 0:
            continue
        c = fc["c"]
        yc = c[1]-(fc["w"]/2-U.RECESS)
        win = sh.box(c[0]-2., yc-fc["w"]/2-.3, c[0]+2., yc+fc["w"]/2+.3)
        g = obj[0].intersection(win)
        if clip:
            g = g.buffer(-clip, quad_segs=4)
        res.append((fc["id"].rsplit(" f", 1)[0], mic(g, 3.)))
    return res


def filled(g):
    """deposited layer with internal cavities filled (a clean infill/perimeter cavity is not a thin member)."""
    return sh.union_all([sh.Polygon(q.exterior) for q in sh.get_parts(g) if q.area > 1e-6]) if not g.is_empty else g


def run_unit(P, name, info, ctl=None):
    d = P["dep"][name]
    off = P["layout"][name]["offset"]
    obj = list(d["obj"])
    sup = list(d["sup"])
    mbs = members(name, info, off)
    if ctl:
        obj, sup = ctl(P, name, info, off, obj, sup, mbs)
    res = dict(unit=name, members={}, fails=[])
    objf = [filled(g) for g in obj]
    for mb in mbs:
        ws = []
        for t, c in stations(mb):
            w, i = width_at(P, objf, mb, c)
            ws.append((w, t, i, c))
        wmin = min(ws, key=lambda r: r[0])
        miss = sum(1 for r in ws if r[0] == 0.)
        ok_c, why = (True, "plate") if mb["kind"] == "plate" else connected(P, obj, mb)
        r = dict(min=round(wmin[0], 3), at_t=round(wmin[1], 3), layer=(wmin[2]+1 if wmin[2] is not None else None),
                 xyz=np.round(wmin[3], 2).tolist(), missing=miss, n=len(ws), connected=ok_c, conn=why, nom=mb["nom"],
                 elev=round(elev(mb), 1))
        res["members"][mb["name"]] = r
        if wmin[0] < WMIN or miss or not ok_c:
            res["fails"].append("%s %s: min %.3f at t %.2f layer %s xyz %s, missing %d/%d, connected %s" % (
                name, mb["name"], wmin[0], wmin[1], r["layer"], r["xyz"], miss, len(ws), ok_c))
    nb = bodies(obj)
    res["bodies"] = nb
    if nb != 1:
        res["fails"].append("%s: %d bodies" % (name, nb))
    iso = isolated(P, obj, sup, off)
    res["isolated"] = iso
    for e in iso:
        res["fails"].append("%s isolated start layer %d z %.2f area %.4f on_support %s print xy %s" % (
            name, e["layer"], e["z"], e["area"], e["on_support"], e["xy_print"]))
    nbr, bad = bridges(P, obj, sup, d["beads"]) if ctl is None else (0, [])
    res["bridges"] = dict(spans=nbr, bad=bad[:20], n_bad=len(bad))
    for b in bad[:20]:
        res["fails"].append("%s bridge landing %s" % (name, b))
    zs = zones(name, info, off, P) if ctl is None or getattr(ctl, "inject_zone", None) else None
    res["zones"] = {}
    if zs is not None:
        if getattr(ctl, "inject_zone", None):
            sup = ctl.inject_zone(P, zs, sup)
        for k, per in zs.items():
            a, worst = 0., None
            for i, g in enumerate(per):
                if g.is_empty or sup[i].is_empty:
                    continue
                x = g.intersection(sup[i]).area
                if x > 1e-4:
                    a += x
                    worst = worst or (i+1, round(P["z"][i], 2))
            res["zones"][k] = dict(area=round(a, 4), first=worst)
            if a > 1e-4:
                res["fails"].append("%s support inside %s: %.4f mm2 from layer %s" % (name, k, a, worst))
    fl = first_layer(P, objf, name, info, off, clip=getattr(ctl, "clip", 0.))
    res["first_layer"] = [(k, round(w, 3)) for k, w in fl]
    for k, w in fl:
        if w < WMIN:
            res["fails"].append("%s first-layer tread %s landing %.3f < %.2f" % (name, k, w, WMIN))
    return res


def fail_keys(r):
    """stable identity of each failing check (for baseline-relative controls)."""
    ks = []
    for k, v in r["members"].items():
        if v["min"] < WMIN or v["missing"] or not v["connected"]:
            ks.append("member " + k)
    if r["bodies"] != 1:
        ks.append("bodies %d" % r["bodies"])
    for e in r["isolated"]:
        ks.append("isolated L%d" % e["layer"])
    for b in r["bridges"]["bad"]:
        ks.append("bridge L%d %s" % (b["layer"], b["xy"]))
    for k, v in r["zones"].items():
        if v["area"] > 1e-4:
            ks.append("zone " + k)
    for k, w in r["first_layer"]:
        if w < WMIN:
            ks.append("first " + k)
    return ks


# ------------------------------------------------------------------ negative controls
def _member(mbs, key):
    return next(m for m in mbs if m["name"] == key)


PREF = {"a": ["torque link lower", "torque link upper", "drag brace lower", "forward drag brace", "drag brace"],
        "b": ["BTA", "drag brace lower", "forward drag brace", "drag brace"],
        "c": ["torque link lower", "drag brace lower", "forward drag brace", "drag brace"],
        "d": ["drag brace upper", "forward drag brace", "drag brace"]}
TARGET = {}


def _pick(mbs, key):
    """control target: the ruled member if it is present in the baseline, else the next present member (disclosed)."""
    return _member(mbs, TARGET.get(key, PREF[key][0]))


def c_delete_link(P, name, info, off, obj, sup, mbs):
    mb = _pick(mbs, "a")
    rc = .5*mb["nom"]+.25
    out = []
    for i, g in enumerate(obj):
        cut = capsule_layer(dict(mb, p0=mb["p0"]+(mb["p1"]-mb["p0"])*.25, p1=mb["p1"]), P["z"][i]-P["h"][i]/2, rc)
        out.append(g.difference(cut) if not cut.is_empty else g)
    return out, sup


def c_spur(P, name, info, off, obj, sup, mbs):
    """the member narrowed to a 0.40 spur over 3 layers (mid-span)."""
    mb = _pick(mbs, "b")
    c = (mb["p0"]+mb["p1"])/2
    i = layer_of(P, c[2])
    dxy = (mb["p1"]-mb["p0"])[:2]; dxy = dxy/np.linalg.norm(dxy)
    out = list(obj)
    for j in (i-1, i, i+1):
        zm = P["z"][j]-P["h"][j]/2
        reg = capsule_layer(mb, zm, .5*mb["nom"]+.25)
        t = (zm-mb["p0"][2])/(mb["p1"][2]-mb["p0"][2])
        cj = c
        strip = sa.rotate(sh.box(-1.5, -.20, 1.5, .20), math.degrees(math.atan2(dxy[1], dxy[0])), origin=(0, 0)).buffer(0)
        strip = sa.translate(strip, cj[0], cj[1])
        out[j] = obj[j].difference(reg).union(strip.intersection(reg))
    return out, sup


def c_rootcut(P, name, info, off, obj, sup, mbs):
    """0.06 slab perpendicular to the member at its lower root (t = 0.15)."""
    mb = _pick(mbs, "c")
    dvec = mb["p1"]-mb["p0"]; dvec = dvec/np.linalg.norm(dvec)
    c0 = mb["p0"]+(mb["p1"]-mb["p0"])*.15
    rc = .5*mb["nom"]+.12
    out = []
    for i, g in enumerate(obj):
        zm = P["z"][i]-P["h"][i]/2
        cap = capsule_layer(mb, zm, rc)
        if cap.is_empty:
            out.append(g); continue
        tol = .03+abs(dvec[2])*P["h"][i]/2
        k = dvec[2]*(zm-c0[2])
        nx, ny = dvec[0], dvec[1]
        nn = math.hypot(nx, ny)
        if nn < 1e-6:
            strip = cap if abs(k) <= tol else sh.Polygon()
        else:
            # |nx(x-c0x)+ny(y-c0y)+k| <= tol
            ux, uy = nx/nn, ny/nn
            s0 = (-tol-k)/nn
            s1 = (tol-k)/nn
            strip = sh.Polygon([(c0[0]+ux*s0-uy*5, c0[1]+uy*s0+ux*5), (c0[0]+ux*s1-uy*5, c0[1]+uy*s1+ux*5),
                                (c0[0]+ux*s1+uy*5, c0[1]+uy*s1-ux*5), (c0[0]+ux*s0+uy*5, c0[1]+uy*s0-ux*5)])
            strip = strip.intersection(cap)
        out.append(g.difference(strip) if not strip.is_empty else g)
    return out, sup


def c_wrong_layer(P, name, info, off, obj, sup, mbs):
    """brace lands only two layers down: remove the layer under the brace's mid-span section."""
    mb = _pick(mbs, "d")
    c = (mb["p0"]+mb["p1"])/2
    i = layer_of(P, c[2])
    out = list(obj)
    zm = P["z"][i-1]-P["h"][i-1]/2
    out[i-1] = obj[i-1].difference(capsule_layer(mb, zm, .5*mb["nom"]+.30))
    return out, sup


def c_support_tenon(P, name, info, off, obj, sup, mbs):
    return obj, sup


def _inject_tenon(P, zs, sup):
    sup = list(sup)
    for i, g in enumerate(zs["tenon"]):
        if not g.is_empty and g.area > .5:
            c = g.centroid
            sup[i] = sup[i].union(sh.Point(c.x, c.y).buffer(.15))
            break
    return sup


c_support_tenon.inject_zone = _inject_tenon


def c_first(P, name, info, off, obj, sup, mbs):
    return obj, sup


c_first.clip = .15

CONTROLS = [("a delete a torque link", c_delete_link), ("b 0.40 spur over >= 2 layers (BTA)", c_spur),
            ("c 0.06 root cut (lower link)", c_rootcut), ("d wrong-layer-only brace landing", c_wrong_layer),
            ("e support inside the tenon", c_support_tenon), ("f first layer clipped 0.15", c_first)]


def main():
    global LOG
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    LOG = out/"gwidth.log"
    info = json.loads(UNITS_JSON.read_text())
    allok, rows = True, {}
    for pd in sys.argv[2:]:
        t0 = time.time()
        P = load_plate(pd, out)
        log("== %s sliced.3mf sha %s: %d layers, units %s (load %.0f s)" % (P["name"], P["sha"][:12], len(P["z"]),
                                                                          list(P["layout"]), time.time()-t0))
        rows[P["name"]] = {}
        fails = []
        for name in P["layout"]:
            r = run_unit(P, name, info[name])
            rows[P["name"]][name] = r
            ms = ", ".join("%s %.2f" % (k, v["min"]) for k, v in r["members"].items())
            log("  %s bodies %d | min width: %s | isolated %d | bridge spans %d bad %d | support zones %s | tread L1 min %.2f" % (
                name, r["bodies"], ms, len(r["isolated"]), r["bridges"]["spans"], r["bridges"]["n_bad"],
                {k: v["area"] for k, v in r["zones"].items()}, min(w for _, w in r["first_layer"])))
            fails += r["fails"]
        for f in fails:
            log("  FAIL " + f)
        ok = not fails
        allok &= ok
        log("GATE G-WIDTH %s %s (%d fails)" % (P["name"], "PASS" if ok else "FAIL", len(fails)))
        # controls on the first stand unit with a BTA (coupon / P4: BR-stand; P5: BR-table)
        cu = next(n for n in P["layout"] if n.startswith("BR"))
        cw = next((n for n in P["layout"] if n.startswith("WR")), cu)
        base = rows[P["name"]][cu]
        bkeys = set(fail_keys(base))
        present = [k for k, v in base["members"].items() if v["connected"] and not v["missing"] and v["min"] >= WMIN]
        for key, pref in PREF.items():
            TARGET[key] = next((k for k in pref if k in present), pref[0])
            if TARGET[key] != pref[0]:
                log("  control (%s) target %s substituted for %s (absent/failing in the baseline)" % (key, TARGET[key], pref[0]))
        for lab, fn in CONTROLS:
            nm = cu
            r = run_unit(P, nm, info[nm], ctl=fn)
            new = [k for k in fail_keys(r) if k not in bkeys]
            # same member already failing in the baseline: the control must make it clearly worse
            for k, v in r["members"].items():
                b = base["members"].get(k)
                if b and ("member " + k) in bkeys and (v["missing"] > b["missing"] or (b["connected"] and not v["connected"])
                                                       or v["min"] <= b["min"]-.05):
                    new.append("member %s worse (min %.3f vs %.3f, missing %d vs %d, connected %s)" % (
                        k, v["min"], b["min"], v["missing"], b["missing"], v["connected"]))
            if lab[0] in TARGET:
                tg = TARGET[lab[0]]
                new = [k for k in new if tg in k or k.startswith("bodies")]
            failed = bool(new)
            allok &= failed
            detail = "; ".join(f for f in r["fails"] if any(k.split(" ", 1)[-1].split(" worse")[0] in f for k in new))[:260] or "; ".join(new)[:260]
            log("  control (%s) on %s: new fails %d [%s] -> %s" % (lab, nm, len(new), detail or "none",
                                                                 "NEGATIVE CONTROL OK" if failed else "CONTROL PASSED (BAD)"))
            rows[P["name"]]["control " + lab] = dict(new=new, fails=r["fails"][:8])
    (out/"gwidth.json").write_text(json.dumps(rows, indent=1, default=str))
    log("G-WIDTH overall %s" % ("PASS" if allok else "FAIL"))
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
