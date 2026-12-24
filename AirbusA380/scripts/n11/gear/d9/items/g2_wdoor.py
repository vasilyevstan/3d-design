"""N11 G2 (ruling N11 §3 G2, crit. G04; AMENDED by N11-lead-addendum §2-G2): WLG leg door, brick -> door (GEOM upper_leg hook
"wdoor", R-hand body frame; WL is GEOM's mirror). Thickness 1.00 -> 0.65 keeping the inner plane Y 31.815, outer face Y 32.465;
the outer-face fore and aft edges get a 0.30 x 45 deg chamfer; addendum taper: the lower 5.30 (Z 7.674 -> 12.974) tapers linearly
in X from 5.00 at Z 12.974 to 3.60 at Zg, symmetric about X 168.10 (bottom X 166.30-169.90, edge angle 7.5 deg); X 165.6-170.6 and
Z Zg-17.75 otherwise unchanged; no stand-off arms. Ruled thickness fallbacks (§6): (1) 0.75 thick; (2) the 1.00 brick plus the
chamfers only. Addendum taper fallbacks: (1) if C02 W > 0.75, bottom X 166.30-170.60 (N11_G2_DX_A=0: the addendum's numbers, which
keep the aft edge and taper the fore edge; its words say "aft edge only" - numbers followed, disclosed); (2) no taper
(N11_G2_DX_F=0 N11_G2_DX_A=0). The ruling's 4.2 taper (N11_G2_TAPER_H=3.0 N11_G2_DX_F=0.4 N11_G2_DX_A=0.4) is the G-DOOR-W+ control.

Gate G-DOOR-W (§4), WR and WL:
  CAD (body STL sections every 0.10 in Z): door thickness = the Y-run through the outer face at X stations over the unchamfered
  span (xa + ch + 0.05 .. xb - ch - 0.05) where the run is the door alone (inner end >= Y 31.795; stations through the leg are
  counted, not measured); every such station within t +- 0.02; chamfer present: the material at Y_top - 0.03 is inset from the
  free edges by 0.27 +- 0.03 at both ends (0.30 x 45 deg); free edges at xa(z), xb(z) within 1e-3 (the taper).
  Deposited (G1W G-code, body frame): minimum Y width through the outer face over the same span >= 0.55 on every door layer, at
  the stations where this round's CAD door stands alone (outside the leg chord of the nearest CAD row +-0.10: behind the leg the
  outer-face run meets sparse-infill voids, which is not the door's width).
  Head rows: from the first CAD row of THIS round where other leg stock rises above the door face (Y > Y_IN + t + 0.02; the
  upper-leg head flare, Z ~16.43) the door is buried: those rows/layers (z > zhead - 0.10) are counted, not measured, for the
  gate and both controls alike (the controls use this round's zhead).
Gate G-DOOR-W+ (addendum, absolute numbers, not the spec): CAD bottom width (section Zg + 0.01) 3.60 +- 0.05 and the width at
  every row Z >= Zg + 5.30 (below zhead) 5.00 +- 0.05. Control (must FAIL): the ruling's 4.2 taper (round d3, --ctl-taper).
Controls (must FAIL): the N10 brick (r9e prod STL + G1W deposits); a CAD 0.40 variant (this round's door squeezed to 0.40 about
the inner plane, deposits eroded by (t - 0.40)/2 per side).
usage: python -m items.g2_wdoor gate PROD [--json OUT] [--ctl-taper PROD_4.2]"""
import json
import math
import sys
from pathlib import Path

import numpy as np

X0, X1, Y_IN, Z_TOP = 165.6, 170.6, 31.815, 17.75
R11 = Path(__file__).resolve().parents[1]


def spec(fb=0):
    s = dict(t=0.65, ch=0.30, taper_h=5.30, dx_f=0.70, dx_a=0.70, fb=fb)
    if fb == 1:
        s["t"] = 0.75
    elif fb >= 2:
        s.update(t=1.00, dx_f=0.0, dx_a=0.0)
    return finish(s)


def finish(s):
    s["overhang_deg"] = math.degrees(math.atan2(max(dx(s)), s["taper_h"]))
    return s


def dx(s):
    return (s.get("dx_f", s.get("taper_dx", 0.0)), s.get("dx_a", s.get("taper_dx", 0.0)))


def xedges(z, Zg, s):
    df, da = dx(s)
    f = min(1.0, max(0.0, (Zg + s["taper_h"] - z) / s["taper_h"])) if (df or da) else 0.0
    return X0 + df * f, X1 - da * f


def section_pts(xa, xb, s):
    yo = Y_IN + s["t"]; c = s["ch"]
    return [(xa, Y_IN), (xb, Y_IN), (xb, yo - c), (xb - c, yo), (xa + c, yo), (xa, yo - c)]


def door(md, Zg, s):
    zt = Zg + s["taper_h"]
    up = md.CrossSection([section_pts(X0, X1, s)]).extrude(Z_TOP - zt).translate((0, 0, zt))
    if any(dx(s)):
        pts = [(x, y, Zg) for x, y in section_pts(*xedges(Zg, Zg, s), s)] + [(x, y, zt) for x, y in section_pts(X0, X1, s)]
        low = md.Manifold.hull_points(pts)
    else:
        low = md.CrossSection([section_pts(X0, X1, s)]).extrude(s["taper_h"]).translate((0, 0, Zg))
    m = up + low
    return m, dict(X=(X0, X1), Y=(Y_IN, Y_IN + s["t"]), Z=(Zg, Z_TOP), t=s["t"], chamfer=s["ch"],
                   taper=dict(h=s["taper_h"], dx_f=dx(s)[0], dx_a=dx(s)[1], bottom_X=xedges(Zg, Zg, s), overhang_deg=s["overhang_deg"]),
                   volume=m.volume())


def build(parts, cfg):
    import manifold3d as md
    s = spec(cfg["fb"])
    s.update({k: v for k, v in cfg["over"].items() if k in s})
    finish(s)
    parts["wdoor"] = lambda Zg: door(md, Zg, s)
    return dict(spec=s)


# ------------------------------------------------------------------------------------------------ gate
def _section(m, z):
    import shapely as sh
    from shapely import affinity as af
    from shapely.geometry import Polygon
    p3 = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if p3 is None:
        return Polygon()
    p2, T = p3.to_planar(to_2D=np.eye(4), check=False)
    g = sh.union_all(list(p2.polygons_full)) if len(p2.polygons_full) else Polygon()
    return af.translate(g, T[0][3], T[1][3]) if np.any(np.abs(T[:2, 3]) > 0) else g


def runs(g, x, y0, y1):
    import shapely as sh
    from shapely.geometry import LineString
    q = g.intersection(LineString([(x, y0), (x, y1)]))
    return sorted(((min(p.coords[0][1], p.coords[-1][1]), max(p.coords[0][1], p.coords[-1][1])) for p in sh.get_parts(q)
                   if p.geom_type == "LineString" and p.length > 1e-9), key=lambda r: r[1])


def analyse(g, z, Zg, s, dep=False):
    """one section/layer (R-hand frame): free edges, door thickness over the unchamfered span, chamfer insets"""
    import shapely as sh
    from shapely.geometry import box, LineString
    yb0, yb1 = Y_IN - 0.40, Y_IN + 1.40
    gb = g.intersection(box(X0 - 0.6, yb0, X1 + 0.6, yb1))
    if gb.is_empty or gb.area < 0.05:
        return None
    ytop = gb.bounds[3]
    face = gb.intersection(box(X0 - 0.6, Y_IN + 0.10, X1 + 0.6, yb1))     # door band outboard of the leg's door-plane chord
    if face.is_empty:
        return None
    xa, xb = xedges(z, Zg, s)
    xs = np.arange(xa + s["ch"] + 0.05, xb - s["ch"] - 0.05 + 1e-9, 0.02)
    th, free, leg, legx = [], [], 0, []
    for x in xs:
        rr = runs(gb, x, yb0, yb1)
        if not rr or rr[-1][1] < ytop - 0.05:
            th.append((round(float(x), 3), 0.0)); free.append((round(float(x), 3), 0.0)); continue
        lo, hi = rr[-1]
        th.append((round(float(x), 3), hi - lo))
        if lo >= Y_IN - 0.02:
            free.append((round(float(x), 3), hi - lo))
        else:
            leg += 1; legx.append(float(x))
    ex = face.bounds[0], face.bounds[2]
    out = dict(z=round(float(z), 3), ytop=ytop, edges=(ex[0] - xa, ex[1] - xb), xa=xa, xb=xb,
               tmin=min(th, key=lambda r: r[1]) if th else (None, 0.0), free=free, leg_stations=leg, th=th,
               legx=(min(legx), max(legx)) if legx else None)
    if not dep:
        yl = ytop - 0.03
        q = gb.intersection(LineString([(X0 - 0.6, yl), (X1 + 0.6, yl)]))
        if q.is_empty:
            out["chamfer"] = (None, None)
        else:
            bx = q.bounds
            yi = Y_IN + 0.10
            qi = gb.intersection(LineString([(X0 - 0.6, yi), (X1 + 0.6, yi)])).bounds
            out["chamfer"] = (bx[0] - qi[0], qi[2] - bx[2])
    return out


def cad_rows(stl, side, s):
    import trimesh
    from shapely import affinity as af
    m = trimesh.load(stl, force="mesh", process=False)
    v = m.vertices
    zg = float(v[(np.abs(np.abs(v[:, 1]) - Y_IN) < 1.5) & (v[:, 0] > X0 - 0.01) & (v[:, 0] < X1 + 0.01)][:, 2].min())
    rows = []
    for z in np.arange(zg + 0.06, Z_TOP - 0.06, 0.10):
        g = _section(m, z)
        if side == "WL":
            g = af.scale(g, 1, -1, origin=(0, 0))
        r = analyse(g, z, zg, s)
        if r:
            rows.append(r)
    return zg, rows, m


def dep_rows(prod, side, zg, s, erode=0.0, plate=1):
    sys.path.insert(0, str(R11 / "g1" / "r9" / "n11" / "val"))
    import n10_val_deposit as D
    import shapely as sh
    from shapely import affinity as af
    pj = json.loads((Path(prod) / "parts.json").read_text())
    P = {q["name"]: q for q in pj["parts"]}
    name = "%s-leg-upper" % side
    sha, layers, supp, mass = D.gear_plate(Path(prod) / "sliced.3mf", plate, {name: dict(bbox=P[name]["bbox"])})
    Mb = np.array(P[name]["maps"]["fixed"])
    L = {}
    for (z, h, t), g in layers.get(name, {}).items():
        L.setdefault((z, h), []).append(g)
    rows = []
    for (z, h), gs in sorted(L.items()):
        zb = z + Mb[2][3]
        if not (zg + 0.06 <= zb <= Z_TOP):
            continue
        g = af.affine_transform(sh.union_all(gs), [Mb[0][0], Mb[0][1], Mb[1][0], Mb[1][1], Mb[0][3], Mb[1][3]])
        if erode:
            g = g.buffer(-erode, join_style="mitre")
        if side == "WL":
            g = af.scale(g, 1, -1, origin=(0, 0))
        r = analyse(g, zb - h / 2, zg, s, dep=True)
        rows.append(r if r else dict(z=round(float(zb), 3), tmin=(None, 0.0), edges=(9.9, 9.9), free=[], leg_stations=0))
    return sha, rows


def squeeze_door(m, t_to, s):
    import trimesh
    v = m.vertices.copy()
    yy = np.abs(v[:, 1])
    sel = (v[:, 0] > X0 - 1e-4) & (v[:, 0] < X1 + 1e-4) & (yy >= Y_IN - 1e-4) & (yy <= Y_IN + s["t"] + 1e-4)
    k = t_to / s["t"]
    v[sel, 1] = np.sign(v[sel, 1]) * (Y_IN + (yy[sel] - Y_IN) * k)
    return trimesh.Trimesh(v, m.faces, process=False)


def head_z(cad, s):
    return min((r["z"] for r in cad if r["ytop"] > Y_IN + s["t"] + 0.02), default=Z_TOP)


def below(rows, zh):
    return [r for r in rows if r["z"] <= zh - 0.10]


def plus(stl, side, zh):
    """G-DOOR-W+ on CAD: bottom width at Zg + 0.01 and widths at Z >= Zg + 5.30 (addendum numbers)"""
    import trimesh
    from shapely import affinity as af
    from shapely.geometry import box
    m = trimesh.load(stl, force="mesh", process=False)
    v = m.vertices
    zg = float(v[(np.abs(np.abs(v[:, 1]) - Y_IN) < 1.5) & (v[:, 0] > X0 - 0.01) & (v[:, 0] < X1 + 0.01)][:, 2].min())
    def width(z):
        g = _section(m, z)
        if side == "WL":
            g = af.scale(g, 1, -1, origin=(0, 0))
        f = g.intersection(box(X0 - 0.6, Y_IN + 0.10, X1 + 0.6, Y_IN + 1.40))
        return (f.bounds[2] - f.bounds[0]) if not f.is_empty else 0.0, (f.bounds[0], f.bounds[2]) if not f.is_empty else None
    wb, xb = width(zg + 0.01)
    wexp = 3.60 + 1.40 * 0.01 / 5.30
    tops = [(round(float(z), 3),) + width(z) for z in np.arange(zg + 5.30, zh - 0.10, 0.10)]
    wt = [w for z, w, x in tops]
    ok = abs(wb - wexp) <= 0.05 and bool(wt) and all(abs(w - 5.00) <= 0.05 for w in wt)
    return ok, dict(zg=zg, bottom_width=wb, bottom_X=xb, bottom_expected=wexp, top_n=len(wt), top_min=min(wt, default=0.0),
                    top_max=max(wt, default=0.0))


def fmt_plus(kind, tag, side, ok, j):
    word = ("PASS" if ok else "FAIL") if kind == "GATE" else ("NEGATIVE CONTROL OK (fails as required)" if not ok else "CONTROL DID NOT FAIL")
    return ("%s %s %s %s: CAD bottom width %.4f at Zg+0.01 X %s (3.60 +- 0.05, exp %.4f) %s; width %.4f-%.4f over %d rows Z >= Zg+5.30 "
            "(5.00 +- 0.05) %s; G-VIS side >= 2.0 in the G-VIS lines" % (
                kind, tag, side, word, j["bottom_width"], None if j["bottom_X"] is None else tuple(round(x, 3) for x in j["bottom_X"]),
                j["bottom_expected"], "ok" if abs(j["bottom_width"] - j["bottom_expected"]) <= 0.05 else "FAIL", j["top_min"], j["top_max"],
                j["top_n"], "ok" if j["top_n"] and abs(j["top_min"] - 5) <= 0.05 and abs(j["top_max"] - 5) <= 0.05 else "FAIL"))


def dep_free(dep, cadm):
    """deposited rows reduced to the stations where THIS round's CAD door stands alone (outside the leg chord of the nearest
    CAD row, +-0.10): behind the leg the run meets sparse infill voids, which is not the door's width"""
    if not cadm:
        return dep
    zs = np.array([r["z"] for r in cadm])
    out = []
    for r in dep:
        c = cadm[int(np.argmin(np.abs(zs - r["z"])))]
        lx = c.get("legx")
        th = [(x, t) for x, t in r.get("th", []) if lx is None or x < lx[0] - 0.10 or x > lx[1] + 0.10]
        q = dict(r); q["tmin"] = min(th, key=lambda u: u[1]) if th else (None, 0.0); out.append(q)
    return out


def judge(cad, dep, s, ndep_expected, cadm=None):
    dep = dep_free(dep, cadm if cadm is not None else cad)
    free = [t for r in cad for x, t in r["free"]]
    th_ok = bool(free) and all(abs(t - s["t"]) <= 0.02 for t in free)
    ch = [c for r in cad for c in r.get("chamfer", (None, None))]
    ch_ok = bool(ch) and all(c is not None and abs(c - (s["ch"] - 0.03)) <= 0.03 for c in ch)
    ed = max((max(abs(r["edges"][0]), abs(r["edges"][1])) for r in cad), default=9.9)
    ed_ok = ed <= 1e-3
    dmin = min(dep, key=lambda r: r["tmin"][1]) if dep else dict(z=None, tmin=(None, 0.0))
    dep_ok = len(dep) >= ndep_expected and dmin["tmin"][1] >= 0.55
    return th_ok and ch_ok and ed_ok and dep_ok, dict(
        free_n=len(free), free_min=min(free) if free else 0.0, free_max=max(free) if free else 0.0, th_ok=th_ok,
        chamfer_min=min((c for c in ch if c is not None), default=None), chamfer_max=max((c for c in ch if c is not None), default=None),
        ch_ok=ch_ok, edge_max=ed, ed_ok=ed_ok, dep_n=len(dep), dep_min=dmin["tmin"][1], dep_min_at=(dmin["z"], dmin["tmin"][0]),
        dep_ok=dep_ok, dep_edge_max=max((max(abs(r["edges"][0]), abs(r["edges"][1])) for r in dep), default=9.9))


def fmt(kind, tag, side, ok, j, s, sha):
    word = ("PASS" if ok else "FAIL") if kind == "GATE" else (
        "NEGATIVE CONTROL OK (fails as required)" if not ok else "CONTROL DID NOT FAIL")
    return ("%s %s %s %s: CAD door thickness %.4f-%.4f over %d free stations (%.2f +- 0.02) %s; chamfer inset %s-%s (0.27 +- 0.03 "
            "at Y_top-0.03) %s; free edges max |d| %.4f from the ruled taper (<= 0.001) %s; deposited min width %.4f at Z %s x %s over "
            "%d layers (>= 0.55) %s; deposited free edges max |d| %.4f (info) [G1W %s]" % (
                kind, tag, side, word, j["free_min"], j["free_max"], j["free_n"], s["t"], "ok" if j["th_ok"] else "FAIL",
                None if j["chamfer_min"] is None else round(j["chamfer_min"], 4), None if j["chamfer_max"] is None else round(j["chamfer_max"], 4),
                "ok" if j["ch_ok"] else "FAIL", j["edge_max"], "ok" if j["ed_ok"] else "FAIL", j["dep_min"], j["dep_min_at"][0],
                j["dep_min_at"][1], j["dep_n"], "ok" if j["dep_ok"] else "FAIL", j["dep_edge_max"], sha[:12]))


def gate(prod, jout=None, ctl_taper=None):
    sys.path.insert(0, str(R11 / "tools")); import cfg
    prod = Path(prod)
    pj = json.loads((prod / "parts.json").read_text())
    it = (pj.get("n11_items") or {}).get("g2")
    s = it["info"]["spec"] if it else spec(0)
    out, J = [], {}
    ref = Path(cfg.get("ref.prod"))
    for side in ("WR", "WL"):
        stl = prod / "stl" / "body" / ("%s-leg-upper__fixed__white.stl" % side)
        zg, cad, m = cad_rows(stl, side, s)
        zh = head_z(cad, s)
        sha, dep = dep_rows(prod, side, zg, s)
        cad, dep = below(cad, zh), below(dep, zh)
        nexp = len(dep)
        ok, j = judge(cad, dep, s, max(1, nexp))
        j.update(zhead=zh, rows=len(cad))
        out.append(fmt("GATE", "G-DOOR-W", side, ok, j, s, sha) + " (head rows from Z %.3f counted, not measured)" % zh)
        J[side] = dict(j=j, zg=zg)
        okp, jp = plus(stl, side, zh)
        out.append(fmt_plus("GATE", "G-DOOR-W+", side, okp, jp)); J[side + "+"] = jp
        if side == "WR":
            zg0, cad0, _ = cad_rows(ref / "stl" / "body" / ("%s-leg-upper__fixed__white.stl" % side), side, s)
            sha0, dep0 = dep_rows(ref, side, zg0, s)
            ok0, j0 = judge(below(cad0, zh), below(dep0, zh), s, max(1, nexp), cadm=cad)
            out.append(fmt("CONTROL", "G-DOOR-W-N10-brick (r9e prod)", side, ok0, j0, s, sha0)); J["ctl_n10"] = j0
            mc = squeeze_door(m, 0.40, s)
            cadc = []
            for z in np.arange(zg + 0.06, Z_TOP - 0.06, 0.10):
                r = analyse(_section(mc, z), z, zg, s)
                if r:
                    cadc.append(r)
            shac, depc = dep_rows(prod, side, zg, s, erode=(s["t"] - 0.40) / 2)
            okc, jc = judge(below(cadc, zh), below(depc, zh), s, max(1, nexp), cadm=cad)
            out.append(fmt("CONTROL", "G-DOOR-W-CAD040 (door squeezed to 0.40, deposits eroded %.3f/side)" % ((s["t"] - 0.40) / 2),
                           side, okc, jc, s, shac)); J["ctl_040"] = jc
            if ctl_taper:
                okt, jt = plus(Path(ctl_taper) / "stl" / "body" / ("%s-leg-upper__fixed__white.stl" % side), side, zh)
                out.append(fmt_plus("CONTROL", "G-DOOR-W+-ruling-4.2-taper (%s)" % Path(ctl_taper).parent.name, side, okt, jt))
                J["ctl_taper"] = jt
    print("\n".join(out), flush=True)
    if jout:
        Path(jout).write_text(json.dumps(dict(lines=out, J=J, spec=s), indent=1, default=str))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "gate":
        a = sys.argv
        gate(a[2], a[a.index("--json") + 1] if "--json" in a else None, a[a.index("--ctl-taper") + 1] if "--ctl-taper" in a else None)
