"""N11 G1v2 (lead ruling S3/N11-lead-g1alt.md, binding; replaces ruling §3 G1): asymmetric wheel dish on all 22 outer faces.

Print frame, outer face on the bed (Z 0), axis vertical; the alloy is solid to Z_bed 0.66 and the tyre is unchanged
(charcoal = tyre - the R x 0.66 envelope). Revolved profile (r, z), main wheels (20, rim R 1.625):
    (0,0) (0.75,0) (1.078,0.391) (1.238,0.200) (1.238,0) (1.625,0) (1.625,0.66) (0,0.66)
  = hubcap R 0.75 on the bed; inner flank 40 deg (r = 0.75 + 0.839 z) to the apex R 1.078 Z 0.391; rim lip R 1.238-1.625
    on the bed with a VERTICAL wall at r_o0 1.238 for Z 0-0.20, then the 40 deg outer flank to the apex.
NLG wheels (2, rim R 1.55): every r between 0.70 and 1.238 less 0.05 (hubcap 0.70, apex 1.028, lip 1.188-1.55).
Hubcap sweep (g1alt §3, one run): N11_G1V2_HUB = main hubcap R (0.75 -> 0.80 -> 0.70; nose = main - 0.05), r_o0 = r_i0 + 0.488.
Fallbacks (N11_G1V2_FB): 1 = F1, inner flank 35 deg (tan 0.700), r_o0 = r_i0 + 0.452 (lip >= 0.36 else r_i0 down by <= 0.05);
2 = F2, flat bed face: alloy hubcap R 0.75 + lip R 1.238-1.625, a CHARCOAL ring R 0.75-1.238 for Z_bed <= 0.32, alloy above.

Gate G-RIM v2 (deposited G1A = kit P6, alloy = T2), per wheel (22): first-layer owned rim R 1.625 +- 0.06 (N 1.55); hubcap
cover >= 0.95 inside R 0.45; lip cover >= 0.90 on R_rim - 0.10; layer 1 alloy-free (<= 0.005 mm2) in R [r_i0 + 0.10,
r_o0 - 0.05]; deposited depth >= 0.30 on the apex ring; flank <= 45 deg on every step; last-open-layer closure <= 0.42.
INFO: bead overhang = void-edge step / 0.42 (max, expected <= 0.35).
Controls (must FAIL): N10 G1A (r9e flat disc); K-FILL (groove filled in the parsed stock); K-FLANK (d2 stock); K-LIP (d1
stock); K-PIN (a 0.30-diameter hole punched at one hubcap centre in the parsed stock).
G-BYTE-WHEEL (CAD): per G1A part and colour, XOR(d9, base) outside every wheel cylinder (R_rim, Z <= 0.66) = 0 mm3
(float tolerance 1e-6 mm3); control: the tyre nudged 0.05 in X must FAIL.
usage: python -m items.g1v2_wheels gate PROD [--json OUT]
       python -m items.g1v2_wheels byte PROD BASE_PROD
       python -m items.g1v2_wheels f2gate PROD [--json OUT]       (fallback F2 only)"""
import json
import math
import sys
from pathlib import Path

import numpy as np

R11 = Path(__file__).resolve().parents[1]
SEGS = 128
TAN40, TAN35 = 0.839, 0.700
ZV, TOP = 0.20, 0.66
RULED_MAIN = [(0, 0), (0.75, 0), (1.078, 0.391), (1.238, 0.200), (1.238, 0), (1.625, 0), (1.625, 0.66), (0, 0.66)]


def spec(fb=0, over=None, nose=False):
    over = over or {}
    R = 1.55 if nose else 1.625
    hub_main = float(over.get("hub", 0.75))
    ri = hub_main - (0.05 if nose else 0.0)
    t_in, dlt = (TAN35, 0.452) if fb == 1 else (TAN40, 0.488)
    ro = ri + dlt
    lip_cut = 0.0
    if fb == 1:
        while R - ro < 0.36 - 1e-9 and lip_cut < 0.05 - 1e-9:      # F1: keep the lip >= 0.36 by moving r_i0 in (<= 0.05)
            lip_cut = round(lip_cut + 0.01, 3); ri -= 0.01; ro -= 0.01
    za = (ro - ri + TAN40 * ZV) / (t_in + TAN40)
    ra = ri + t_in * za
    s = dict(R=R, ri=ri, ro=ro, apex=ra, za=za, t_in=t_in, t_out=TAN40, zv=ZV, top=TOP, fb=fb, nose=nose, hub=ri, lip=R - ro,
             lip_cut=lip_cut, flank_in_deg=math.degrees(math.atan(t_in)), flank_out_deg=math.degrees(math.atan(TAN40)))
    if fb == 0 and abs(hub_main - 0.75) < 1e-9:
        d = 0.05 if nose else 0.0                                   # the ruled points literally (nose: r in 0.70..1.238 less 0.05)
        pts = [(r - d if 0.70 - 1e-9 <= r <= 1.238 + 1e-9 else r, z) for r, z in RULED_MAIN]
        pts[5] = (R, 0.0); pts[6] = (R, TOP)
        s.update(apex=pts[2][0], za=pts[2][1], ro=pts[3][0], ri=pts[1][0], hub=pts[1][0], lip=R - pts[3][0])
    else:
        pts = [(0, 0), (ri, 0), (ra, za), (ro, ZV), (ro, 0), (R, 0), (R, TOP), (0, TOP)]
    s["pts"] = [(round(r, 6), round(z, 6)) for r, z in pts]
    s["band_l1"] = (s["ri"] + 0.10, s["ro"] - 0.05)
    return s


def rim(md, c, s):
    """(alloy rim solid, envelope cut from the tyre) at print-frame axle centre c, outer face on z 0"""
    env = md.Manifold.revolve(md.CrossSection([[(0.0, 0.0), (s["R"], 0.0), (s["R"], s["top"]), (0.0, s["top"])]]), SEGS)
    env = env.translate((c[0], c[1], 0.0))
    if s["fb"] == 2:                                                # F2: flat face, charcoal ring R hub..ro for Z <= 0.32
        ring = md.Manifold.revolve(md.CrossSection([[(s["hub"], 0.0), (s["ro"], 0.0), (s["ro"], 0.32), (s["hub"], 0.32)]]), SEGS)
        ring = ring.translate((c[0], c[1], 0.0))
        return env - ring, env - ring
    solid = md.Manifold.revolve(md.CrossSection([s["pts"]]), SEGS).translate((c[0], c[1], 0.0))
    return solid, env


def nlg_bore_wall(s):
    """g1alt §3 NLG bore check: Euclidean (r, z) wall between the groove void and the keyed bore (r <= 0.65, Z_bed >= 0.56)"""
    from shapely.geometry import Polygon, box
    if s["fb"] == 2:
        groove = box(s["hub"], 0.0, s["ro"], 0.32)
    else:
        p = s["pts"]
        groove = Polygon([p[1], p[2], p[3], p[4]])
    bore = box(0.0, 0.56, 1.20 / 2 + 0.05, 3.0)
    return float(groove.distance(bore))


def build(parts, cfg):
    import manifold3d as md
    fb, over = cfg["fb"], cfg["over"]
    sm, sn = spec(fb, over, False), spec(fb, over, True)
    parts["main_wheel"] = lambda c: rim(md, c, sm)
    parts["nose_wheel"] = lambda c: rim(md, c, sn)
    wall = nlg_bore_wall(sn)
    if fb < 2 and wall < 0.30 - 1e-9:                               # F2 has no void (charcoal ring), so no groove wall
        raise RuntimeError("G1v2 NLG bore wall %.3f < 0.30 (g1alt §3: use r_i0 = bore R + 0.30)" % wall)
    return dict(main=sm, nose=sn, fb=fb, nlg_bore_wall=wall)


# ------------------------------------------------------------------------------------------------ gate (deposited G1A)
def _g1():
    from items import g1_wheels as G1
    return G1


def measure(c, s, lay, fill=False, pin=False, early=None):
    """G-RIM v2 measures for one wheel; lay: sorted [(ztop, h, {tool: geom})]"""
    import shapely as sh
    from shapely.geometry import Point
    G1 = _g1()
    AL = G1.ALLOY_T
    R = s["R"]
    disc = Point(c).buffer(2.6, quad_segs=32)
    rows = []
    for z, h, by in lay:
        al = by.get(AL)
        al = al.intersection(disc) if al is not None else sh.Polygon()
        an = sh.union_all([g.intersection(disc) for g in by.values()]) if by else sh.Polygon()
        if fill and z <= 0.44 + 1e-6:
            ann = Point(c).buffer(s["ro"] + 0.21, quad_segs=32).difference(Point(c).buffer(s["ri"] - 0.15, quad_segs=32))
            al = al.union(ann); an = an.union(ann)
        rows.append([z, h, al, an])
    if pin:
        hole = Point(c).buffer(0.15, quad_segs=32)
        rows[0][2] = rows[0][2].difference(hole); rows[0][3] = rows[0][3].difference(hole)
    z1, h1, al1, an1 = rows[0]
    early_g = sh.union_all([g.intersection(disc) for t, g in lay[0][2].items() if t in (early or ())]) if lay[0][2] else sh.Polygon()
    al1o = al1.difference(early_g)
    th = np.linspace(0, 2 * np.pi, 72, endpoint=False)

    def outer_r(g):
        rr = []
        for t in th:
            ray = sh.LineString([c, (c[0] + 2.6 * math.cos(t), c[1] + 2.6 * math.sin(t))])
            x = ray.intersection(g)
            rr.append(max((math.dist(c, q) for q in sh.get_coordinates(x)), default=0.0) if not x.is_empty else 0.0)
        return float(np.median(rr)), float(min(rr)), float(max(rr))
    r_raw, r_own = outer_r(al1), outer_r(al1o)
    hub = Point(c).buffer(0.45, quad_segs=32)
    hubcap = al1.intersection(hub).area / hub.area
    lip = float(np.mean([al1.contains(p) for p in G1.ring_pts(c, R - 0.10)]))
    b0, b1 = s["band_l1"]
    band = Point(c).buffer(b1, quad_segs=32).difference(Point(c).buffer(b0, quad_segs=32))
    l1_alloy = al1.intersection(band).area
    ap = G1.ring_pts(c, s["apex"])
    depth = 0.0; open_rows = []
    for z, h, al, an in rows:
        if float(np.mean([an.contains(p) for p in ap])) <= 0.10:
            depth = z; open_rows.append((z, h, an))
        else:
            break
    edges = []
    for z, h, an in open_rows:
        lo_, hi_ = [], []
        for t in th:
            ray = sh.LineString([(c[0] + 0.3 * math.cos(t), c[1] + 0.3 * math.sin(t)), (c[0] + 2.0 * math.cos(t), c[1] + 2.0 * math.sin(t))])
            gap = ray.difference(an)
            rr = None
            for g in [g for g in getattr(gap, "geoms", [gap]) if not g.is_empty]:
                d = sorted(math.dist(q, c) for q in g.coords)
                if d[0] - 1e-6 <= s["apex"] <= d[-1] + 1e-6:
                    rr = (d[0], d[-1])
            if rr:
                lo_.append(rr[0]); hi_.append(rr[1])
        edges.append((z - h / 2, float(np.median(lo_)) if lo_ else None, float(np.median(hi_)) if hi_ else None))
    flank, steps = [], []
    for (za, la, ha), (zb, lb, hb) in zip(edges, edges[1:]):
        if None in (la, ha, lb, hb):
            continue
        dz = zb - za
        flank.append(max(math.degrees(math.atan2(lb - la, dz)), math.degrees(math.atan2(ha - hb, dz))))
        steps += [lb - la, ha - hb]
    closure = (edges[-1][2] - edges[-1][1]) if edges and None not in edges[-1][1:] else None
    return dict(z1=z1, rmax=r_own[0], r_raw=r_raw, r_own=r_own, hubcap=hubcap, lip=lip, l1_alloy=l1_alloy, band_l1=[b0, b1],
                depth=depth, flank=flank, closure=closure, edges=edges, R=R, bead_overhang=(max(steps) / 0.42) if steps else None)


def verdict(m):
    ok = dict(rim=abs(m["rmax"] - m["R"]) <= 0.06, hubcap=m["hubcap"] >= 0.95, lip=m["lip"] >= 0.90,
              groove_l1=m["l1_alloy"] <= 0.005, depth=m["depth"] >= 0.30 - 1e-9,
              flank=bool(m["flank"]) and max(m["flank"]) <= 45.0, closure=m["closure"] is not None and m["closure"] <= 0.42)
    return all(ok.values()), ok


def run(prod, sm, sn, fill=False, pin=False):
    G1 = _g1()
    pj, wheels = G1.wheel_centres(prod)
    sha, layers = G1.deposits(prod, pj)
    res = []
    for i, w in enumerate(wheels):
        L = layers.get(w["part"], {})
        zs = sorted({(z, h) for (z, h, t) in L})
        lay = [(z, h, {t: L[(z, h, t)] for (zz, hh, t) in L if (zz, hh) == (z, h)}) for z, h in zs if z <= 1.0]
        m = measure(w["c"], sn if w["kind"] == "nose_wheel" else sm, lay, fill, pin and i == 0, G1.EARLY.get(lay[0][0], ()))
        ok, parts_ok = verdict(m)
        res.append(dict(w, m=m, ok=ok, checks=parts_ok))
    return sha, res


def line(kind, tag, sha, res):
    n_ok = sum(r["ok"] for r in res)
    passed = n_ok == len(res) == 22
    word = ("PASS" if passed else "FAIL") if kind == "GATE" else ("NEGATIVE CONTROL OK (fails as required)" if not passed else "CONTROL DID NOT FAIL")
    w = lambda k, f: f(r["m"][k] for r in res)
    fl = [max(r["m"]["flank"]) for r in res if r["m"]["flank"]]
    cl = [r["m"]["closure"] for r in res if r["m"]["closure"] is not None]
    bad = {}
    for r in res:
        for k, v in r["checks"].items():
            if not v:
                bad[k] = bad.get(k, 0) + 1
    return ("%s %s %s %d/%d wheels pass (22 needed): first-layer owned rim R %.3f-%.3f (main 1.625, N 1.55, +-0.06); hubcap cover "
            "(R 0.45) min %.3f (>= 0.95); lip cover min %.2f (>= 0.90); layer-1 groove-band alloy max %.4f mm2 (<= 0.005); deposited "
            "depth min %.2f (>= 0.30); flank max %s deg (<= 45); closure max %s (<= 0.42)%s [G1A %s]" % (
                kind, tag, word, n_ok, len(res), w("rmax", min), w("rmax", max), w("hubcap", min), w("lip", min), w("l1_alloy", max),
                w("depth", min), ("%.1f" % max(fl)) if fl else "n/a", ("%.3f" % max(cl)) if cl else "n/a",
                ("; failing " + ", ".join("%s x%d" % kv for kv in sorted(bad.items()))) if bad else "", sha[:12]))


def specs_of(prod):
    """the G1v2 bands: the round's own G1v2 spec (parts.json n11_items) or the ruled default"""
    pj = json.loads((Path(prod) / "parts.json").read_text())
    it = (pj.get("n11_items") or {}).get("g1v2")
    if it:
        return it["info"]["main"], it["info"]["nose"]
    return spec(0, {}, False), spec(0, {}, True)


def gate(prod, jout=None):
    sys.path.insert(0, str(R11 / "tools")); import cfg
    sm, sn = specs_of(prod)
    out, J = [], {}
    sha, res = run(prod, sm, sn)
    for r in res:
        m = r["m"]
        out.append("INFO G-RIM-v2 %s %s c (%.2f, %.2f): R %.3f (owned median; ray min %.3f; raw %.3f) hubcap %.3f lip %.2f L1-band "
                   "alloy %.4f depth %.2f flank %s closure %s bead-overhang %s edges %s -> %s %s" % (
                       r["part"], "N" if r["kind"] == "nose_wheel" else "main", r["c"][0], r["c"][1], m["rmax"], m["r_own"][1],
                       m["r_raw"][0], m["hubcap"], m["lip"], m["l1_alloy"], m["depth"], [round(f, 1) for f in m["flank"]],
                       None if m["closure"] is None else round(m["closure"], 3),
                       None if m["bead_overhang"] is None else round(m["bead_overhang"], 3),
                       [(round(a, 2), None if b is None else round(b, 3), None if c is None else round(c, 3)) for a, b, c in m["edges"]],
                       "PASS" if r["ok"] else "FAIL", ",".join(k for k, v in r["checks"].items() if not v)))
    out.append(line("GATE", "G-RIM-v2", sha, res)); J["gate"] = res
    bo = [r["m"]["bead_overhang"] for r in res if r["m"]["bead_overhang"] is not None]
    out.append("INFO G-RIM-v2 bead overhang (void-edge step / 0.42) max %s (expected <= 0.35); hubcap R main %.3f N %.3f; lip main "
               "%.3f-%.3f N %.3f-%.3f; apex main R %.3f Z %.3f N R %.3f; fb %d" % (
                   ("%.3f" % max(bo)) if bo else "n/a", sm["hub"], sn["hub"], sm["ro"], sm["R"], sn["ro"], sn["R"], sm["apex"],
                   sm["za"], sn["apex"], sm["fb"]))
    ref = cfg.get("ref.prod")
    ctl = [("CONTROL", "G-RIM-v2 N10-G1A(r9e flat disc)", ref, {}), ("CONTROL", "G-RIM-v2 K-FILL(groove filled in the parsed stock)", prod, dict(fill=True)),
           ("CONTROL", "G-RIM-v2 K-FLANK(d2 stock, symmetric 45 deg V)", str(R11 / "d2" / "prod"), {}),
           ("CONTROL", "G-RIM-v2 K-LIP(d1 stock, 0.20 lip)", str(R11 / "d1" / "prod"), {}),
           ("CONTROL", "G-RIM-v2 K-PIN(0.30 hole at one hubcap centre in the parsed stock)", prod, dict(pin=True))]
    for kind, tag, p, kw in ctl:
        s_, r_ = run(p, sm, sn, **kw)
        out.append(line(kind, tag, s_, r_)); J[tag] = r_
    print("\n".join(out), flush=True)
    if jout:
        Path(jout).write_text(json.dumps(dict(lines=out, spec=dict(main=sm, nose=sn), **{k: [dict(part=r["part"], c=r["c"], ok=r["ok"], checks=r["checks"], m=r["m"])
                                                                   for r in v] for k, v in J.items()}), indent=1, default=str))
    return out


# ------------------------------------------------------------------------------------------------ F2 gate (colour dish)
CHAR_T = 1


def f2gate(prod, jout=None):
    """F2: charcoal cover >= 0.90 in R 0.85-1.15 (N 0.80-1.10) on layers 1-2; hubcap/lip as G-RIM v2; control: ring recoloured"""
    import shapely as sh
    from shapely.geometry import Point
    sys.path.insert(0, str(R11 / "tools")); import cfg
    G1 = _g1()
    sm, sn = specs_of(prod)
    out = []

    def one(p, recolour=False):
        pj, wheels = G1.wheel_centres(p)
        sha, layers = G1.deposits(p, pj)
        res = []
        for w in wheels:
            s = sn if w["kind"] == "nose_wheel" else sm
            L = layers.get(w["part"], {})
            zs = sorted({(z, h) for (z, h, t) in L})[:2]
            c = w["c"]
            d = 0.05 if w["kind"] == "nose_wheel" else 0.0
            ann = Point(c).buffer(1.15 - d, quad_segs=32).difference(Point(c).buffer(0.85 - d, quad_segs=32))
            cov = []
            for z, h in zs:
                ch = L.get((z, h, CHAR_T)) or sh.Polygon()
                if recolour:
                    ch = ch.difference(ann)
                cov.append(ch.intersection(ann).area / ann.area)
            al1 = (L.get((zs[0][0], zs[0][1], G1.ALLOY_T)) or sh.Polygon())
            if recolour:
                al1 = al1.union(ann)
            hub = Point(c).buffer(0.45, quad_segs=32)
            hubcap = al1.intersection(hub).area / hub.area
            lip = float(np.mean([al1.contains(q) for q in G1.ring_pts(c, s["R"] - 0.10)]))
            ok = min(cov) >= 0.90 and hubcap >= 0.95 and lip >= 0.90
            res.append(dict(part=w["part"], c=c, cov=cov, hubcap=hubcap, lip=lip, ok=ok))
        return sha, res

    for kind, tag, p, rc in (("GATE", "G-RIM-F2", prod, False), ("CONTROL", "G-RIM-F2 N10-G1A", cfg.get("ref.prod"), False),
                             ("CONTROL", "G-RIM-F2 ring-recoloured-alloy", prod, True)):
        sha, res = one(p, rc)
        n = sum(r["ok"] for r in res)
        passed = n == len(res) == 22
        word = ("PASS" if passed else "FAIL") if kind == "GATE" else ("NEGATIVE CONTROL OK (fails as required)" if not passed else "CONTROL DID NOT FAIL")
        out.append("%s %s %s %d/%d: charcoal cover (R 0.85-1.15, L1-2) min %.3f (>= 0.90); hubcap min %.3f (>= 0.95); lip min %.2f [G1A %s]" % (
            kind, tag, word, n, len(res), min(min(r["cov"]) for r in res), min(r["hubcap"] for r in res), min(r["lip"] for r in res), sha[:12]))
    print("\n".join(out), flush=True)
    if jout:
        Path(jout).write_text(json.dumps(dict(lines=out), indent=1))
    return out


# ------------------------------------------------------------------------------------------------ G-BYTE-WHEEL (CAD)
def _mesh(path, dx=0.0):
    import manifold3d as md
    import trimesh
    m = trimesh.load(path, force="mesh")
    m.merge_vertices()
    v = np.asarray(m.vertices, np.float32) + np.array([dx, 0, 0], np.float32)
    return md.Manifold(md.Mesh(vert_properties=v, tri_verts=np.asarray(m.faces, np.uint32)))


def byte(prod, base, nudge=0.05):
    import manifold3d as md
    G1 = _g1()
    sm, sn = specs_of(prod)
    pj, wheels = G1.wheel_centres(prod)
    pjb, wheels_b = G1.wheel_centres(base)
    P = {r["name"]: r for r in pj["parts"] if r["plate"] == "G1A" and r["kind"] in ("bogie_half", "nose_wheel")}
    B = {r["name"]: r for r in pjb["parts"]}
    tot = 0.0; ctl = 0.0; rows = []
    for name, r in sorted(P.items()):
        cyl = None
        for w in wheels:
            if w["part"] != name:
                continue
            s = sn if w["kind"] == "nose_wheel" else sm
            c = md.Manifold.cylinder(s["top"] + 1.0, s["R"] + 1e-3, s["R"] + 1e-3, SEGS).translate((w["c"][0], w["c"][1], -1.0 + 1e-3))
            cyl = c if cyl is None else cyl + c
        for col in sorted(r["vols"]):
            a = _mesh(r["vols"][col]["stl"]) - cyl
            b = _mesh(B[name]["vols"][col]["stl"]) - cyl
            x = (a - b).volume() + (b - a).volume()
            tot += x
            line_ = dict(part=name, colour=col, xor=x)
            if col == "charcoal" and not ctl:
                an = _mesh(r["vols"][col]["stl"], nudge) - cyl
                ctl = (an - b).volume() + (b - an).volume()
                line_["ctl_nudge_xor"] = ctl
            rows.append(line_)
    ok = tot <= 1e-6
    out = ["INFO G-BYTE-WHEEL %s/%s xor %.3e mm3" % (r["part"], r["colour"], r["xor"]) for r in rows]
    out.append("GATE G-BYTE-WHEEL %s: CAD XOR outside the wheel cylinders (R_rim + 0.001, Z <= 0.66) over %d part-colour volumes of the "
               "G1A wheels vs %s = %.3e mm3 (0, float tolerance 1e-6)" % ("PASS" if ok else "FAIL", len(rows), Path(base).parent.name, tot))
    out.append("CONTROL G-BYTE-WHEEL tyre nudged %.2f in X (%s charcoal): XOR %.3f mm3 -> %s" % (
        nudge, rows[0]["part"] if rows else "-", ctl, "NEGATIVE CONTROL OK (fails as required)" if ctl > 1e-6 else "CONTROL DID NOT FAIL"))
    print("\n".join(out), flush=True)
    return out


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "gate":
        gate(a[2], a[a.index("--json") + 1] if "--json" in a else None)
    elif a[1] == "f2gate":
        f2gate(a[2], a[a.index("--json") + 1] if "--json" in a else None)
    elif a[1] == "byte":
        byte(a[2], a[3])
    elif a[1] == "spec":
        for fb in (0, 1, 2):
            for hub in (0.75, 0.80, 0.70):
                for nose in (False, True):
                    s = spec(fb, dict(hub=hub), nose)
                    print(fb, hub, "N" if nose else "M", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in s.items() if k != "pts"}, s["pts"], "bore wall %.3f" % nlg_bore_wall(s) if nose else "")
