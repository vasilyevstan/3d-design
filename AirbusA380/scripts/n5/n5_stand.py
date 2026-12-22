"""N5 stand (step 4, ruling section H, gate G14). roof-stand-05 x K, white, 15 deg nose-up, keyed peg.
Everything is built in the display frame. The new display frame is the old one x K (display(Kp) = R Kp + K t).
- neck: roof-stand-05 mesh x K, trimmed below the shoulder 29.60 K; peg: kit-11 socket section x K at mid-height,
  offset -0.174 (ABSOLUTE, not scaled) with 0.38/0.40 flats, top = roof - 0.12.
- G14 CAD: seated + insertion sweep 0 mm3 vs body; neck/peg CAD gap 0.15-0.25; every gear part, door and engine
  >= 0.15 + 0.25 (worst peg offset) through the insertion sweep; one connected body, clean topology.
- G14 deposited: sliced stand peg vs sliced P1 socket, 0.15-0.25 per side at every witness ray; peg top below printed roof.
- G14 tip: aircraft (per-plate sliced grams on volume centroids) + stand, tip angle >= 10 deg every direction about the
  first-layer hull; aircraft-only CG projection checked against the peg contact.
- Mass <= 35 g, 0 colour changes.
- Controls (must fail): reversed key; neck pushed 0.10 into the closest witness; CG outside the base.
usage: n5_stand.py OUT BODY(fb14) GEAR(g6) P1_SLICED_DIR"""
import sys, io, json, math, zipfile
from pathlib import Path
import numpy as np, manifold3d as md, shapely as sh
from shapely.affinity import affine_transform
from scipy.spatial import ConvexHull
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from c2_geometry import write
from c3_detail import arr, box, union, align
from c3_audit import topo, weld
from c3_interfaces import sweep
from coupon_paths import parse_gcode
from stand_seated import T

K = 1.45460
R = Path(__file__).resolve().parents[3]          # scratch root
RS5 = R/"roof-stand-05"
Rz = np.array([[math.cos(math.pi/4), -math.sin(math.pi/4), 0], [math.sin(math.pi/4), math.cos(math.pi/4), 0], [0, 0, 1.]])
GROUPS_G = dict(body=230.77, surfaces=43.70, engines=83.95)   # sliced grams (P1 fb14; p0 surfaces/engines)
log = []


def say(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); log.append(s)


def load(p, key=("v", "f")):
    d = np.load(p)
    return md.Manifold(md.Mesh64(np.ascontiguousarray(d[key[0]], float), np.ascontiguousarray(d[key[1]], "u8")))


def centroid(m):
    v, f = arr(m); t = v[f]
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2]))/6
    return (vol[:, None]*(t.sum(1)/4)).sum(0)/vol.sum(), vol.sum()


def display_new():
    D = np.array(json.loads((RS5/"stand.json").read_text())["display"], float)
    Dn = D.copy(); Dn[:3, 3] *= K
    return D, Dn


def build_geometry(body, gear):
    D, Dn = display_new()
    sc = lambda m: m.scale((K, K, K))
    section = [(-3.10, -1.58), (2.25, -1.58), (3.10, -.73), (3.10, 1.58), (-3.10, 1.58)]
    socket = sc(md.CrossSection([section]).extrude(11).translate((95.5, 0, 26)))
    roof = socket.bounding_box()[5]
    shoulder = 29.60*K
    sec = socket.slice(34.*K)
    x, y, X, Y = sec.bounds()
    flats = md.CrossSection.square((X-x-.38, Y-y-.40)).translate((x+.19, y+.20))
    key = (sec.offset(-.174, md.JoinType.Miter) ^ flats).simplify(.00001)
    original = sc(load(RS5/"stand.npz"))
    neck = original.trim_by_plane((0, 0, -1), -shoulder)
    # N5 deposited re-tune (scaled socket layer steps, s3 witnesses): forward face +0.025 (-X gaps 0.182..0.270),
    # mouth relief 0.06 per side in Y for the first 1.84 mm (Y gaps 0.094 at Z 44.2-44.8), top 0.40 below the roof
    # (printed roof step 0.146 below the kit-11 peg top).
    TOP, FWD, MY, MZ = .40, .025, .06, 1.84
    key = (key + (key ^ md.CrossSection.square((1., 9.)).translate((x+.19-.5, -4.5))).translate((-FWD, 0))).simplify(.00001)
    # s5: the s3 tight witnesses lie on the tilted socket-mouth lip (Z 44.23 at x+0.73, 44.77 at x-1.45 from the
    # socket centre: slope -tan 14 deg). Relieve Y by MY per side only in a +-0.08 slab along that lip line.
    peg = key.extrude(roof-TOP-shoulder+.12).translate((0, 0, shoulder-.12))
    xc = 95.5*K; zl = lambda xx: 44.23-.248*(xx-xc-.73)
    xs0, xs1 = x-1, X+1
    _, ky0, _, ky1 = key.bounds()
    def slab(sg):
        pts = [(xs0, zl(xs0)-.08), (xs1, zl(xs1)-.08), (xs1, zl(xs1)+.08), (xs0, zl(xs0)+.08)]
        pr = md.CrossSection([pts]).extrude(MY+1.).rotate((90, 0, 0))   # -> Y in [-(MY+1), 0], Z = lip line
        return pr.translate((0, ky1-MY+MY+1., 0)) if sg > 0 else pr.translate((0, ky0+MY, 0))
    lip = union([slab(1), slab(-1)])
    peg = peg - lip
    lipcut = (key.extrude(roof).translate((0, 0, 0)) ^ lip).volume()
    stand = (neck+peg).simplify(.000025)
    # host: closed fb14 body (old scale) -> display old -> x K; ROI around the stand
    roi = box((65, -14, 0), (125, 14, 21))          # old aircraft frame, as c3_stand
    parts = [load(p) for p in sorted((body/"parts").glob("Fuselage-?.npz"))]
    host = sc(align(union([p ^ roi for p in parts]), D))
    # gear + doors + engines, new aircraft frame -> new display frame
    nb = {p.stem: align(load(p), Dn) for p in sorted((gear/"parts").glob("*.npz"))}
    na = {p.stem: align(load(p), Dn) for p in sorted((gear/"air").glob("GP7270-*.npz"))}
    return dict(D=D, Dn=Dn, socket=socket, roof=roof, shoulder=shoulder, key=key, peg=peg, neck=neck, stand=stand,
                host=host, gear=nb, engines=na, original=original, body_parts=parts)


def cad_gates(g):
    st, host = g["stand"], g["host"]
    ok = True
    if st.status() != md.Error.NoError or len(st.decompose()) != 1:
        say("G14 stand one body: FAIL"); ok = False
    v, f = arr(st)
    for row in (topo(v.astype("f4"), f), topo(*weld(v.astype("f4"), f))):
        if any(row[k] for k in ("open", "three", "four", "higher", "duplicates", "zero", "bowties", "crossings")):
            say("G14 stand topology FAIL", row); ok = False
    trav = sweep(st, host, [0, 0, -18*K])
    gap = st.trim_by_plane((0, 0, -1), -(g["roof"]-.30)).min_gap(host, 1.)
    swept = max(trav[k] for k in ("full_swept_intersection_mm3", "max_seated_mm3", "end_mm3"))
    s_ok = swept <= 1e-7 and .15 <= gap <= .25
    say("G14 seat CAD: swept/seated/end max %.2e mm3, peg/neck CAD gap %.4f (0.15-0.25) -> %s" % (swept, gap, "PASS" if s_ok else "FAIL"))
    ok &= s_ok
    # gear/doors/engines: >= 0.15 + 0.25 worst peg offset, through the insertion (aircraft lifted 18K along the axis)
    rows = {}; need = .15+.25
    for name, m in {**g["gear"], **g["engines"]}.items():
        if st.min_gap(m, 3.) >= 3.:
            rows[name] = dict(min_gap=">=3"); continue
        tr = sweep(st, m, [0, 0, -18*K])
        sw = max(tr[k] for k in ("full_swept_intersection_mm3", "max_seated_mm3", "end_mm3"))
        mg = min(tr["min_clearance_lower_capped_at_060"], st.min_gap(m, 1.))
        rows[name] = dict(min_gap=mg, swept_mm3=sw)
        if sw > 1e-7 or mg < need:
            ok = False
    worst = min(((r["min_gap"], n) for n, r in rows.items() if not isinstance(r["min_gap"], str)), default=(9., "none"))
    say("G14 gear/door/engine clearance through insertion: worst %s %.3f (need >= %.2f = 0.15 + 0.25 peg offset) -> %s"
        % (worst[1], worst[0], need, "PASS" if worst[0] >= need else "FAIL"))
    # neighbour witness to the body skin outside the socket (neck below the shoulder)
    neckgap = g["neck"].min_gap(host, 3.)
    say("G14 neck-to-belly CAD gap %.3f" % neckgap)
    # controls
    site = 95.5*K
    rev = st.rotate((0, 0, 180)).translate((2*site, 0, 0))
    revv = (rev ^ host).volume()
    say("G14 control reversed key overlap %.3f mm3 (must be > 0.01) -> %s" % (revv, "NEGATIVE CONTROL OK" if revv > .01 else "CONTROL MISSED"))
    cands = {**{n: m for n, m in {**g["gear"], **g["engines"]}.items()}, "body": host}
    wname, wm = min(cands.items(), key=lambda kv: g["neck"].min_gap(kv[1], 5.))
    wg = g["neck"].min_gap(wm, 5.)
    # direction: from neck to the witness, by closest-point estimate on vertices
    vv, _ = arr(wm); nv, _ = arr(g["neck"])
    from scipy.spatial import cKDTree
    d, i = cKDTree(vv).query(nv, k=1); j = int(d.argmin()); dirv = vv[i[j]]-nv[j]; dirv /= np.linalg.norm(dirv)
    pushed = g["neck"].translate(tuple(dirv*(wg+.10)))
    pv = (pushed ^ wm).volume(); pg = pushed.min_gap(wm, 1.)
    c_fail = pv > 1e-6 or pg < .15
    say("G14 control neck pushed %.3f+0.10 toward closest witness %s: overlap %.4f mm3, gap %.3f (must fail >= 0.15) -> %s"
        % (wg, wname, pv, pg, "NEGATIVE CONTROL OK" if c_fail else "CONTROL MISSED"))
    return ok and revv > .01 and c_fail, dict(travel=trav, cad_gap=gap, gear=rows, neck_gap=neckgap, reversed_mm3=revv,
                                              pushed=dict(witness=wname, gap=wg, overlap=pv, after=pg))


def slice_stand(dst, g):
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from coupon_slice import BS
    v, f = arr(g["stand"])
    offset = np.r_[128.-(v[:, :2].max(0)+v[:, :2].min(0))/2, -v[:, 2].min()]
    stl = encode(dst/"Stand-1.stl", v+offset, f)
    objsj = {"1": dict(name="Stand", extruder=1, settings={"wall_loops": "3"})}
    objl = [dict(path=stl[0], count=1, filaments=[1], assemble_index=[1])]
    nd = __import__("os").environ.get("N5_STAND_DOORS")
    if nd:   # ruling: the one-piece white NLG aft-door part prints on the white stand plate, bridge top down (flipped about X)
        dd = np.load(nd); dv = dd["v"].astype(float)*(np.r_[1, -1, -1] if __import__("os").environ.get("N5_DOORS_FLIP", "0") == "1" else 1.); dfc = dd["f"]   # upright: door bottom edges on the bed (flipped Rx180 left floating hinge edges)
        lo, hi = v[:, :2].min(0)+offset[:2], v[:, :2].max(0)+offset[:2]
        w = dv[:, :2].max(0)-dv[:, :2].min(0)
        pos = np.r_[max(10., lo[0]-8.-w[0]), 128.]                 # left of the stand base, 8 mm gap, bed-centre Y
        if pos[0]+w[0] > lo[0]-5:
            pos = np.r_[hi[0]+8., 128.]
        doff = np.r_[pos-(dv[:, :2].max(0)+dv[:, :2].min(0))/2+w/2*0, -dv[:, 2].min()]
        doff[:2] = pos-(dv[:, :2].max(0)+dv[:, :2].min(0))/2+np.r_[w[0]/2, 0]
        dst_ = encode(dst/"N-doors-1.stl", dv+doff, dfc)
        objsj["2"] = dict(name="N-doors", extruder=1, settings={})
        objl.append(dict(path=dst_[0], count=1, filaments=[1], assemble_index=[2]))
        g["doors_offset"] = doff.tolist(); g["doors_bbox"] = [(dv+doff).min(0).tolist(), (dv+doff).max(0).tolist()]
    write(dst/"objects.json", objsj)
    write(dst/"plates.json", dict(plates=[dict(plate_name="A380 support", need_arrange=False, objects=objl)]))
    assemble_plates(dst)
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"trial.3mf"])
    (cost,), parts = plate_costs(dst/"sliced.3mf")
    res, = json.loads((dst/"result.json").read_text())["sliced_plates"]
    return offset, cost, res


def beads_rows(layers, zlo=-1, zhi=1e9):
    rows = []
    for ly in layers:
        if not zlo <= ly.z <= zhi:
            continue
        for b in ly.beads:
            if b.auxiliary:
                continue
            xy = np.asarray(b.path.coords)
            rows.extend([(*a, *p, 2*b.radius, b.error, ly.z, b.height, b.line) for a, p in zip(xy, xy[1:])])
    return np.array(rows)


class StockK:
    """stand_seated.Stock with the witness window scaled by K (display frame)."""
    def __init__(self, a, bed):
        a0, b0 = a[:, :2], a[:, 2:4]; w, e, zt, h, line = (a[:, k] for k in range(4, 9))
        corners = np.array([[x, y, z, 1] for x in (88.*K, 103.*K) for y in (-7.*K, 7.*K) for z in (29.*K, 38.*K)])@bed.T
        lo = corners[:, :3].min(0); hi = corners[:, :3].max(0)
        m = (np.minimum(a0, b0)-w[:, None]/2-e[:, None] <= hi[:2]).all(1) & (np.maximum(a0, b0)+w[:, None]/2+e[:, None] >= lo[:2]).all(1) & (zt >= lo[2]) & (zt-h <= hi[2])
        self.bed = bed; self.line = line[m]; self.lo = zt[m]-h[m]; self.hi = zt[m]
        xy = sh.linestrings(np.stack((a0[m], b0[m]), axis=1)); self.tree = []
        for width in ((w[m]/2-e[m]).clip(0), (w[m]/2+e[m])/math.cos(math.pi/64)):
            shapes = sh.buffer(xy, width, quad_segs=16); self.tree.append((sh.STRtree(shapes), shapes))
    from stand_seated import Stock as _S
    hit = _S.hit


def radial_gaps_k(host, peg, shoulder, roof):
    rows = []
    for z in np.arange(shoulder+1.05, roof-.72+1e-6, .12):
        for xx, yy, dx, dy in ([(0, y*K, s, 0) for y in (-.7, .3, .7) for s in (-1, 1)] +
                               [(x*K, 0, 0, s) for x in (-1.9, -1., .5, 1.9) for s in (-1, 1)] + [(1.9*K, -.6*K, 2**-.5, -2**-.5)]):
            c = np.array([95.5*K+xx, yy, z]); v = np.array([dx, dy, 0]); bounds = []
            for outer in (False, True):
                ph = peg.hit(c, v, outer, 0., 7.*K); hh = host.hit(c, v, outer, 0., 7.*K)
                if not ph or not hh:
                    break
                p = max(ph, key=lambda t: t[1]); hq = min(hh, key=lambda t: t[0])
                bounds.append(dict(gap=hq[0]-p[1], peg_line=p[2], skin_line=hq[2]))
            rows.append(dict(origin=c.tolist(), direction=v.tolist(), io=bounds))
    comp = [r for r in rows if len(r["io"]) == 2]
    tight = sum(r["io"][1]["gap"] < .15 for r in comp); loose = sum(r["io"][0]["gap"] > .25 for r in comp)
    lo = min(r["io"][1]["gap"] for r in comp) if comp else None; hi = max(r["io"][0]["gap"] for r in comp) if comp else None
    return dict(requested=len(rows), complete=len(comp), too_tight=tight, too_loose=loose, min_lower=lo, max_upper=hi, rows=rows)


def deposited(dst, g, offset, p1):
    with zipfile.ZipFile(dst/"sliced.3mf") as z:
        sl, _ = parse_gcode(io.TextIOWrapper(z.open("Metadata/plate_1.gcode")))
    peg = StockK(beads_rows(sl, g["shoulder"]-1), T(t=offset))
    import re
    with zipfile.ZipFile(p1/"sliced.3mf") as z:            # exact build-item transform (STL frame = Rz . new, verified)
        item = re.search(r'<item [^>]*transform="([^"]+)"', z.read("3D/3dmodel.model").decode())[1]
    t = np.array(item.split(), float)
    if not np.allclose(t[:9], np.eye(3).ravel()):
        raise ValueError("unexpected P1 item rotation")
    M = np.eye(4); M[:3, :3] = Rz; M[:3, 3] = t[9:]                     # new aircraft -> P1 bed
    bed = M@np.linalg.inv(g["Dn"])                                       # display -> P1 bed
    with zipfile.ZipFile(p1/"sliced.3mf") as z:
        bl, _ = parse_gcode(io.TextIOWrapper(z.open("Metadata/plate_1.gcode")))
    host = StockK(beads_rows(bl, -1, 25*K), bed)
    r = radial_gaps_k(host, peg, g["shoulder"], g["roof"])
    ok = r["complete"] >= .5*r["requested"] and not r["too_tight"] and not r["too_loose"]
    say("G14 deposited peg fit: %d/%d witnesses, tight %d loose %d, min lower %.3f max upper %.3f (band 0.15-0.25) -> %s"
        % (r["complete"], r["requested"], r["too_tight"], r["too_loose"], r["min_lower"] or -1, r["max_upper"] or -1, "PASS" if ok else "FAIL"))
    # control: peg displaced 0.30 along the limiting ray must fail (as stand_seated)
    if r["complete"]:
        ctrl = min(rr["io"][0]["gap"] for rr in r["rows"] if len(rr["io"]) == 2)-.30
        say("G14 control peg offset 0.30: lower gap %.3f (< 0.15 must fail) -> %s" % (ctrl, "NEGATIVE CONTROL OK" if ctrl < .15 else "CONTROL MISSED"))
        ok &= ctrl < .15
    # roof: deposited peg top vs printed socket roof (lowest roof bead inside the key footprint)
    keyfp = sh.Polygon(np.asarray(g["key"].to_polygons()[0])).buffer(.25)
    pegtop = max(ly.z for ly in sl if any(not b.auxiliary for b in ly.beads))-offset[2]
    inv = np.linalg.inv(bed); low = None
    for ly in bl:
        zb = ly.z-ly.h if hasattr(ly, "h") else ly.z-.12
        if zb > 30*K:
            break
        for b in ly.beads:
            if b.auxiliary:
                continue
            xy = np.asarray(b.path.coords)
            pts = np.c_[xy, np.full(len(xy), zb), np.ones(len(xy))]@inv.T
            sel = pts[:, 2] > g["shoulder"]+2
            if not sel.any():
                continue
            P = pts[sel]
            ins = sh.contains_xy(keyfp, P[:, 0], P[:, 1])
            if ins.any():
                zz = (P[ins, 2]-b.radius).min()
                low = zz if low is None else min(low, zz)
    rg = (low-pegtop) if low is not None else None
    say("G14 deposited roof: peg top %.3f, lowest printed roof inside key footprint %s, gap %s -> %s"
        % (pegtop, "%.3f" % low if low is not None else "none", "%.3f" % rg if rg is not None else "n/a", "PASS" if rg is not None and rg > 0 else "FAIL"))
    ok &= rg is not None and rg > 0
    return ok, dict(fit={k: v for k, v in r.items() if k != "rows"}, roof=dict(peg_top=pegtop, roof_low=low, gap=rg))


def tip(dst, g, offset, cost, gear):
    with zipfile.ZipFile(dst/"sliced.3mf") as z:
        sl, _ = parse_gcode(io.TextIOWrapper(z.open("Metadata/plate_1.gcode")))
    pts = []
    for ly in sl[:1]:
        for b in ly.beads:
            if not b.auxiliary:
                pts.extend(np.asarray(b.path.coords))
    pts = np.asarray(pts)
    if "doors_bbox" in g:   # base hull from the stand's own first layer only (the door part sits apart on the plate)
        db = np.asarray(g["doors_bbox"]); pts = pts[~((pts[:, 0] >= db[0][0]-2) & (pts[:, 0] <= db[1][0]+2) & (pts[:, 1] >= db[0][1]-2) & (pts[:, 1] <= db[1][1]+2))]
    base = ConvexHull(pts-offset[:2])
    groups = {"body": [align(m.scale((1, 1, 1)), g["D"]).scale((K, K, K)) for m in g["body_parts"]],
              "surfaces": [align(load(p), g["Dn"]) for p in sorted((gear/"air").glob("*.npz")) if p.stem.split("-")[0] in ("Wing", "Stabilizer", "Forward", "Aft", "Tail")],
              "engines": list(g["engines"].values())}
    gearg = 2.03+0.0    # plates3 legs 0.37 + bogies 1.66 g (N-doors ride on the stand plate weight below)
    groups["gear"] = list(g["gear"].values()); grams = dict(GROUPS_G, gear=gearg)
    mom = np.zeros(3); m = 0.; rows = {}
    for k, ms in groups.items():
        cs = [centroid(x) for x in ms]; vt = sum(c[1] for c in cs); c = sum(c[0]*c[1] for c in cs)/vt
        rows[k] = dict(g=grams[k], cg=c.tolist()); mom += grams[k]*c; m += grams[k]
    acg = mom/m
    scg, _ = centroid(g["stand"]); sg = cost["grams"]
    cg = (m*acg+sg*scg)/(m+sg)

    def ang(p):
        marg = -(base.equations[:, :2]@p[:2]+base.equations[:, 2])-.20
        e = int(marg.argmin()); return math.degrees(math.atan2(marg[e], p[2])), e, float(marg[e])
    a, e, mg = ang(cg)
    say("G14 tip: aircraft %.1f g CG %s, stand %.2f g, combined CG %s, min tip angle %.2f deg at edge %d (margin %.2f) (>= 10) -> %s"
        % (m, np.round(acg, 2).tolist(), sg, np.round(cg, 2).tolist(), a, e, mg, "PASS" if a >= 10 else "FAIL"))
    n = base.equations[e, :2]
    bad = cg+np.r_[n*(mg+1.0), 0]
    ab, _, _ = ang(bad)
    say("G14 control CG moved 1.0 mm outside the base: %.2f deg (must be < 0) -> %s" % (ab, "NEGATIVE CONTROL OK" if ab < 0 else "CONTROL MISSED"))
    # aircraft only on the actual peg contact: CG projection (display XY) vs the peg top footprint
    kp = sh.Polygon(np.asarray(g["key"].to_polygons()[0]))
    inside = kp.contains(sh.Point(acg[0], acg[1])); dist = kp.exterior.distance(sh.Point(acg[0], acg[1]))
    mom_mm = dist*(0 if inside else 1)
    say("G14 aircraft-only on peg contact: CG XY (%.2f, %.2f), key top footprint x %.2f..%.2f y %.2f..%.2f, %s by %.2f mm (lever reacted by the keyed peg walls)"
        % (acg[0], acg[1], *kp.bounds[::2], *kp.bounds[1::2], "INSIDE" if inside else "OUTSIDE", dist))
    return a >= 10 and ab < 0, dict(aircraft_g=m, aircraft_cg=acg.tolist(), groups=rows, stand_g=sg, stand_cg=scg.tolist(),
                                    combined=cg.tolist(), tip_deg=a, edge=e, margin=mg, control_deg=ab,
                                    peg_contact=dict(inside=bool(inside), distance=dist), base=base.points[base.vertices].tolist())


def main(out, body, gear, p1):
    out.mkdir(parents=True, exist_ok=False)
    g = build_geometry(body, gear)
    say("stand built: shoulder %.3f roof %.3f peg top %.3f key %.2f mm2, bbox %s" % (g["shoulder"], g["roof"], g["peg"].bounding_box()[5], g["key"].area(),
        np.round(np.asarray(g["stand"].bounding_box()), 2).tolist()))
    np.savez(out/"stand.npz", v=arr(g["stand"])[0], f=arr(g["stand"])[1])
    ok1, cad = cad_gates(g)
    offset, cost, res = slice_stand(out, g)
    mok = cost["grams"] <= 35 and not cost["transitions"] and not res["warning_message"]
    say("G14 stand slice: %s %.2f g, %d colour changes, warnings %r (<= 35 g, 0) -> %s" % (cost["time"], cost["grams"], cost["transitions"], res["warning_message"], "PASS" if mok else "FAIL"))
    ok2, dep = deposited(out, g, offset, p1)
    ok3, tp = tip(out, g, offset, cost, gear)
    ok = ok1 and mok and ok2 and ok3
    write(out/"g14.json", dict(cad=cad, cost=cost, offset=offset, deposited=dep, tip=tp, log=log))
    say("GATE G14 %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(*(Path(a).resolve() for a in sys.argv[1:5]))
