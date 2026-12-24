#!/usr/bin/env python3
"""N10 G1 gates on the DEPOSITED paths of a sliced round (n10_g1_slice.py). Each gate has an in-domain control that
must FAIL. Exit 1 on any gate FAIL or any passing control.
usage: n10_g1_gates.py ROUND_DIR [--run4 R/g0/run4]"""
import argparse
import json, os
import math
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import shapely as sh
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polylabel

HERE = Path(__file__).resolve().parent
RR = HERE.parents[3]
sys.path.insert(0, str(RR / "src")); sys.path.insert(0, str(HERE))
import n10_g0_geom as G                     # noqa: E402
import n10_g0_screen as S                   # noqa: E402
import n10_g0_r5 as R5                      # noqa: E402
import n10_g1_geom as K                     # noqa: E402
import n10_g1_slice as SL                   # noqa: E402

OWNER = np.array([0.169, 0.966, 0.196])
SIDE = np.array([0.0, 1.0, 0.0])
TOOL = {0: "white", 1: "charcoal", 2: "alloy"}
LINES, FAILS = [], [0]
CTL_HALF_A = [None]
# r9 (B14 s1.2 / s4): gravity at the stand's 15.0 deg pitch (b10 S-AXIS nominal, until the deposited S-AXIS is in) for the
# hang seat, the resultant and the world angles; the table seats keep the r8 10 deg formula (B14: the table geometry is
# unchanged except for the pad); G-STOP v2 ruled at body +4.0 on WLG and BLG.
G.PITCH = float(os.environ.get("G1_PITCH", "15.0"))
TPITCH = 10.0
TDOWN = np.array([math.sin(math.radians(TPITCH)), -math.cos(math.radians(TPITCH))])
RULED = dict(W=4.0, B=4.0)
REF_H2 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear") / "g1" / "r8" / "h2" / "g1-gates.json"
_ctx0 = R5.ctx


def _ctx_r9(*a, **k):
    C = _ctx0(*a, **k)
    C["seats"]["table"] = -C["c"] * TDOWN
    return C


R5.ctx = _ctx_r9


def log(msg):
    line = "g1 %s %s" % (time.strftime("%H:%M"), msg)
    print(line, flush=True)
    with open(Path(os.environ.get("G1_LOG", str(RR / "progress.log"))), "a") as f:
        f.write(line + "\n")


def gate(name, ok, txt):
    s = "GATE %s %s %s" % (name, "PASS" if ok else "FAIL", txt)
    LINES.append(s); print(s, flush=True)
    if not ok: FAILS[0] += 1
    return ok


def ctl(name, passed, txt):
    s = "CONTROL %s %s %s" % (name, "PASSED (BAD)" if passed else "NEGATIVE CONTROL OK", txt)
    LINES.append(s); print(s, flush=True)
    if passed: FAILS[0] += 1


def f2(x):
    return "none" if x is None else "%.2f" % x


# ---------------------------------------------------------------- inputs
def load(out):
    cache = out / "deposits.pkl"
    P = {r["name"]: r for r in json.loads((out / "parts.json").read_text())["parts"]}
    args = json.loads((out / "parts.json").read_text())["args"]
    if cache.exists():
        D = pickle.loads(cache.read_bytes())
    else:
        D = SL.read_round(out)
        cache.write_bytes(pickle.dumps(D))
    layers, mass = {}, {}
    for plate, d in D.items():
        layers.update(d["layers"]); mass.update(d["mass"])
    meta = {}
    for n, r in P.items():
        k, info, t = r["kind"], r["info"], r["t"]
        if k in ("bogie_half", "ctl_stop", "ctl_free"):
            gear = info["gear"]
            trim = info.get("trim", args["trim" + gear])
            kw = dict(pad_extra=0.30) if k == "ctl_stop" else dict(closed=True) if k == "ctl_free" else {}
            meta[n] = dict(cx=t[0], cy=t[1], s=info.get("s", G.side_signs("R")[0]), kind="half", bbox=r["bbox"],
                           params=K.params(gear, stop_trim=trim, **kw), gear=gear)
        elif k in ("leg_lower", "ctl_lower"):
            gear = "W" if k == "ctl_lower" else n[0]
            p = K.params(gear, stop_trim=args["trim" + gear], **info.get("kw", {}))
            meta[n] = dict(cx=t[0], cy=t[1], kind="paddle", bbox=r["bbox"], params=p, gear=gear,
                           mirror=(k == "leg_lower" and n[1] == "L"))
            if meta[n]["mirror"] and n in layers:          # L hand printed X-mirrored: R-equivalent print frame
                layers[n] = {kk: affinity.scale(g, -1.0, 1.0, origin=(t[0], t[1])) for kk, g in layers[n].items()}
    return P, args, D, layers, mass, meta


def mass_g0(mass):
    out = {}
    for n, d in mass.items():
        v = sum(x[0] for x in d.values()); mom = sum(x[1] for x in d.values())
        out[n] = [v, mom]
    return out


# ---------------------------------------------------------------- B1 hang seat: resultant of weight + stop reaction
def resultant_dir(p, rr, where, a_hang):
    c, s_ = math.cos(math.radians(a_hang)), math.sin(math.radians(a_hang))
    r = np.array(rr["cg_b"]) - np.array(rr["pin_b"])
    r = np.array([c * r[0] - s_ * r[1], s_ * r[0] + c * r[1]])
    g = np.array([math.sin(math.radians(G.PITCH)), -math.cos(math.radians(G.PITCH))])
    tw = r[0] * g[1] - r[1] * g[0]
    th = math.radians(G.stop_geo(p))
    ns = np.array([math.sin(th), -math.cos(th)])
    cpt = np.array([where["x"], where["z"]])
    ts = cpt[0] * ns[1] - cpt[1] * ns[0]
    Fs = -tw / ts
    d = g + Fs * ns
    return math.atan2(d[1], d[0]), Fs, tw


def sector(C, bogkey, pad, phi0, c, stop):
    rows = []
    for k in range(-3, 4):
        ph = phi0 + math.radians(10 * k)
        seat = c * np.array([math.cos(ph), math.sin(ph)])
        a = S.contact_angle(C[bogkey], pad, C["piv_b"], C["eye"], seat, 0.0, stop + 10, +1)[0]
        rows.append(dict(dphi=10 * k, phi=math.degrees(ph), hang=a))
    return rows


# ---------------------------------------------------------------- concealment (side + owner camera)
def y_half(m, z):
    p = m["params"]
    Ym = p["Ys"] + p["paddle"] / 2 - p["z_ax"]
    return (1 if m["hand"] == "R" else -1) * Ym + m["s"] * (p["Zt"] - z)


def y_paddle(m, z):
    p = m["params"]
    Ym = p["Ys"] + p["paddle"] / 2 - p["z_ax"]
    return (1 if m["hand"] == "R" else -1) * (z + Ym - p["paddle"] / 2)


def conceal(meta, layers, A, B, Pn, C, a, seat, cam, y0, occl=()):
    """visible stop/stub/beam-tail area outside the union of the tyre-disc silhouettes (cam = view dir, body frame)"""
    kx, kz = cam[0] / cam[1], cam[2] / cam[1]
    pa = meta[A]["params"]
    xa = [x - pa["pin_off"] for x in pa["axles"]]
    eye, piv = C["eye"], C["piv_b"]

    def place_b(g, Y):
        q = affinity.translate(g, -piv[0], -piv[1])
        q = affinity.rotate(q, a, origin=(0, 0))
        return affinity.translate(q, eye[0] + seat[0] - kx * (Y - y0), eye[1] + seat[1] - kz * (Y - y0))

    sil, chk = [], []
    for n in (A, B):
        m = meta[n]
        for x in xa:
            d0 = place_b(Point(x + piv[0], piv[1]).buffer(G.TYRE["d"] / 2, quad_segs=64), y_half(m, 0.0))
            d1 = place_b(Point(x + piv[0], piv[1]).buffer(G.TYRE["d"] / 2, quad_segs=64), y_half(m, G.TYRE["w"]))
            sil.append(sh.union_all([d0, d1]).convex_hull)
        clip = box(xa[-1] + piv[0], -30, 60, 30)
        for (z, h), g in layers[n].items():
            q = affinity.translate(g, -m["cx"], -m["cy"])
            q = affinity.scale(q, 1.0, m["s"], origin=(0, 0)).intersection(clip)
            if not q.is_empty:
                chk.append(place_b(q, y_half(m, z - h / 2)))
    mp = meta[Pn]; p = mp["params"]
    clipP = box(p["boss_d"] / 2, -30, 60, 30)
    for (z, h), g in layers[Pn].items():
        q = affinity.translate(g, -mp["cx"], -mp["cy"])
        q = affinity.scale(q, 1.0, -1.0, origin=(0, 0)).intersection(clipP)
        if not q.is_empty:
            Y = y_paddle(mp, z - h / 2)
            chk.append(affinity.translate(q, -kx * (Y - y0), -kz * (Y - y0)))
    occ = []
    for n in occl:
        m = meta[n]
        for (z, h), g in layers[n].items():
            q = affinity.scale(affinity.translate(g, -m["cx"], -m["cy"]), 1.0, m["s"], origin=(0, 0))
            occ.append(place_b(q, y_half(m, z - h / 2)))
    S_ = sh.union_all(sil + occ); Ck = sh.union_all(chk)
    outside = Ck.difference(S_)
    parts = [q for q in sh.get_parts(outside) if q.area > 1e-5]
    depth = max((max(S_.exterior.distance(Point(pt)) if hasattr(S_, "exterior") else S_.boundary.distance(Point(pt))
                     for pt in np.asarray(q.exterior.coords)) for q in parts), default=0.0)
    return float(outside.area), float(depth), parts


# ---------------------------------------------------------------- L-TYRE
def tyre_flat(layers, cx, cy, ground):
    rows = []
    for (z, h), g in layers.items():
        if not (0.30 < z < 2.275 - 0.10):
            continue
        comp = max(sh.get_parts(g), key=lambda q: q.area)
        ext = LineString(comp.exterior.coords)
        rs = []
        for phi in np.arange(0, 360, 5.0):
            u = np.array([math.cos(math.radians(phi)), math.sin(math.radians(phi))])
            ix = ext.intersection(LineString([(cx, cy), (cx + 6 * u[0], cy + 6 * u[1])]))
            pts = [np.array(q.coords[0]) for q in sh.get_parts(ix)] if not ix.is_empty else []
            if pts:
                rs.append(max(np.linalg.norm(pt - (cx, cy)) for pt in pts))
        ix = ext.intersection(LineString([(cx, cy), (cx, cy + ground * 6)]))
        rg = max(np.linalg.norm(np.array(q.coords[0]) - (cx, cy)) for q in sh.get_parts(ix))
        # flat = chord: the ground ray +-10 deg also short
        rows.append(dict(z=z, r_med=float(np.median(rs)), r_ground=float(rg), flat=float(np.median(rs) - rg)))
    return max(r["flat"] for r in rows), rows


# ---------------------------------------------------------------- G-WIDTH (member stations, 2 x inscribed radius)
def width_at(L, pt, zq):
    lay = [(z, h) for (z, h) in L if z - h - 1e-6 <= zq <= z + 1e-6]
    if not lay:
        return 0.0
    g = L[lay[0]]
    best = None
    for q in sh.get_parts(g):
        if q.distance(Point(pt)) <= 0.15:
            loc = q.intersection(Point(pt).buffer(0.8))
            for qq in sh.get_parts(loc):
                if qq.geom_type != "Polygon" or qq.area < 1e-4:
                    continue
                c = polylabel(qq, tolerance=0.002)
                w = 2 * qq.exterior.distance(c)
                best = w if best is None else max(best, w)
    return best or 0.0


def member_widths(L, pts3, step=0.05):
    pts3 = np.asarray(pts3, float)
    ws = []
    for i in range(len(pts3) - 1):
        a, b = pts3[i], pts3[i + 1]
        n = max(int(np.linalg.norm(b - a) / step), 1)
        for t in np.linspace(0.15 / max(np.linalg.norm(b - a), 0.15) if i == 0 else 0, 1, n + 1):
            q = a + t * (b - a)
            ws.append((q.tolist(), width_at(L, q[:2], q[2])))
    return ws


# ---------------------------------------------------------------- B6 G-CONCEAL v2 clause 2: bogie silhouette (deposits)
def clause2(meta, layers, A, B, piv, tol=0.05):
    p = meta[A]["params"]
    xa = [x - p["pin_off"] for x in p["axles"]]
    zlo, zhi = p["band"]
    U = []
    for n in (A, B):
        m = meta[n]
        for (z, h), g in layers[n].items():
            U.append(affinity.scale(affinity.translate(g, -m["cx"], -m["cy"]), 1.0, m["s"], origin=(0, 0)))
    U = sh.union_all(U)
    discs = sh.union_all([Point(x + piv[0], piv[1]).buffer(G.TYRE["d"] / 2 + tol, quad_segs=64) for x in xa])
    out = U.difference(discs)
    fa = box(-1e3, -1e3, xa[0] + piv[0], 1e3).union(box(xa[-1] + piv[0], -1e3, 1e3, 1e3))
    o2b = out.intersection(fa)
    band = box(xa[0] + piv[0], zlo - tol + piv[1], xa[-1] + piv[0], zhi + tol + piv[1])
    o2a = out.difference(fa).difference(band)
    o2r = o2a.difference(Point(piv).buffer(p["piv_r"] + tol, quad_segs=64))

    def big(g):
        return [q for q in sh.get_parts(g) if q.area > 1e-5]

    def desc(g):
        ps = big(g)
        if not ps:
            return "0.0000 mm2"
        bb = sh.union_all(ps).bounds
        return "%.4f mm2 (x %.2f..%.2f z %.2f..%.2f, pin frame)" % (sum(q.area for q in ps), bb[0] - piv[0], bb[2] - piv[0],
                                                                  bb[1] - piv[1], bb[3] - piv[1])
    return dict(b=sum(q.area for q in big(o2b)), a_strict=sum(q.area for q in big(o2a)), a_ruled=sum(q.area for q in big(o2r)),
                txt_b=desc(o2b), txt_a=desc(o2a), txt_r=desc(o2r), band=(zlo, zhi), piv_r=p["piv_r"],
                xa=[x + 0 for x in xa])


def outline_margin(FP, poly, step=0.02):
    """min signed distance of the densified outline of poly to the boundary of FP (+ inside)"""
    ext = LineString(poly.exterior.coords)
    pts = [ext.interpolate(t) for t in np.arange(0.0, ext.length, step)]
    d = np.array([FP.boundary.distance(q) for q in pts])
    ins = np.array([FP.covers(q) for q in pts])
    m = np.where(ins, d, -d)
    i = int(np.argmin(m))
    return float(m[i]), (pts[i].x, pts[i].y)


def mrr_yaw(g):
    rect = g.minimum_rotated_rectangle
    xy = np.asarray(rect.exterior.coords)[:4]
    e = xy[1] - xy[0]
    ang = math.degrees(math.atan2(e[1], e[0])) % 90.0
    return min(ang, 90 - ang)


def joint_eval(P, layers, SOCK, dep, depw, names):
    jres = {}
    for nm, sock in names:
        if nm not in layers:
            continue
        r = P[nm]; Mb = np.array(r["maps"]["fixed"])
        sk = SOCK[sock]
        cen = np.array(sk.get("centre_xy", Polygon(sk["profile_xy"]).centroid.coords[0]))
        spoly = Polygon(sk["profile_xy"]).buffer(0)
        z0 = sk.get("land_z", r["info"].get("land", 19.875))
        roof = sk["roof_z"]
        secs, allsec = [], []
        ztop = -9
        for (z, h), g in layers[nm].items():
            Zb = z + Mb[2][3]
            ztop = max(ztop, Zb)
            gb = affinity.affine_transform(g, [Mb[0][0], Mb[0][1], Mb[1][0], Mb[1][1], Mb[0][3], Mb[1][3]])
            allsec.append((Zb, h, gb))
            if Zb - h < (r["info"]["tenon"]["z0"] if "tenon" in r["info"] else z0) + 0.20 or Zb > roof - 0.15 - 0.10:
                continue
            q = [x for x in sh.get_parts(gb) if x.distance(Point(cen)) < 0.5]
            if q:
                secs.append((Zb, sh.union_all(q)))
        if not secs:
            jres[nm] = None
            continue
        xs = np.array([[s_.bounds[0], s_.bounds[2], s_.bounds[1], s_.bounds[3]] for _, s_ in secs])
        tb = np.median(xs, axis=0)
        mid = secs[len(secs) // 2][1]
        kzc = None
        if sock in depw:
            cy0, cy1 = sorted(depw[sock]["cad_y"])
            opn = [l for l in depw[sock]["layers"] if l["open_x"] is not None and l["open_x"] > 0
                   and cy0 - 0.3 <= l["body_y"] <= cy1 + 0.3]
            ys = sorted(l["body_y"] for l in opn)
            full = [l for l in opn if l["open_x"] >= 2.15]
            sb = np.array([np.median([l["xn"] for l in full]), np.median([l["xp"] for l in full]), ys[0] - 0.06, ys[-1] + 0.06])
            kz = []
            for l in opn:
                if l["open_x"] >= 2.15:
                    continue
                sl = mid.intersection(box(-1e3, l["body_y"] - 0.06, 1e3, l["body_y"] + 0.06))
                if not sl.is_empty:
                    kz.append(min(sl.bounds[0] - l["xn"], l["xp"] - sl.bounds[2]))
            kzc = min(kz) if kz else None
            src = "deposited wing walls (%d open layers, Y %.3f..%.3f; key-flat layers min X clearance %s); roof CAD" % (
                len(opn), sb[2], sb[3], "%.3f" % kzc if kzc is not None else "n/a")
            roof_d = roof
        elif sock in dep:
            lay = [l for l in dep[sock]["layers"] if l["xp"] and l["xn"] and l["yp"] and l["yn"]
                   and secs[0][0] - 0.1 <= l["z"] <= secs[-1][0] + 0.1]
            c0 = np.array(dep[sock]["centre"])
            sb = np.array([c0[0] - np.median([l["xn"] for l in lay]), c0[0] + np.median([l["xp"] for l in lay]),
                           c0[1] - np.median([l["yn"] for l in lay]), c0[1] + np.median([l["yp"] for l in lay])])
            src = "deposited socket (%d layers)" % len(lay)
            up = sorted((l for l in dep[sock]["layers"] if l["z"] > secs[0][0]), key=lambda l: l["z"])
            first = next((l for l in up if l["n_inside"] > 50), None)
            roof_d = first["z"] - 0.12 if first else roof
        else:
            b = spoly.bounds; sb = np.array([b[0], b[2], b[1], b[3]]); src = "CAD socket"; roof_d = roof
        cl = np.array([tb[0] - sb[0], sb[1] - tb[1], tb[2] - sb[2], sb[3] - tb[3]])
        yaws = [mrr_yaw(s_) for _, s_ in secs]
        pen = {}
        spol, cK = spoly, np.array(cen, float)
        if sock in depw:   # wing socket void centred on its deposited (layer-quantised) Y walls
            dyv = (sb[2] + sb[3]) / 2 - (spoly.bounds[1] + spoly.bounds[3]) / 2
            spol, cK = affinity.translate(spoly, 0, dyv), cK + np.array([0.0, dyv])
        for lab, gg in (("wrong hand", affinity.scale(mid, 1.0, -1.0, origin=tuple(cK))),
                        ("180 turn", affinity.rotate(mid, 180, origin=tuple(cK)))):
            outp = gg.difference(spol)
            pen[lab] = max((spol.exterior.distance(Point(pt)) for q in sh.get_parts(outp) if q.area > 1e-5
                            for pt in np.asarray(q.exterior.coords)), default=0.0)
        jres[nm] = dict(socket=sock, src=src, tenon_bounds=tb.tolist(), socket_bounds=sb.tolist(), clear=cl.tolist(),
                        yaw_max=max(yaws), pen=pen, top=ztop, roof=roof_d, n=len(secs),
                        _mid=mid, _spoly=spoly, _spol=spol, _allsec=allsec, _secs=secs)
    return jres


def shoulder_fp(allsec, Zl, depth=0.75):
    """projected (body XY) deposited shoulder footprint: layers whose top lies in (Zl - depth, Zl + 0.01]"""
    g = [gb for Zb, h, gb in allsec if Zl - depth + 1e-6 < Zb <= Zl + 0.01]
    U = sh.union_all(g) if g else Polygon()
    # footprint = projected outline: enclosed holes (sparse infill, bead gaps) cannot expose the mouth; notches stay
    return sh.union_all([Polygon(q.exterior.coords) for q in sh.get_parts(U) if q.geom_type == "Polygon"]) if not U.is_empty else U


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--run4", type=Path, default=Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear") / "g0" / "run4")
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    out = a.out.resolve()
    P, args, D, layers, mass, meta = load(out)
    for n, m in meta.items():
        m["hand"] = "R" if (n.startswith("CTL") or n[1] == "R") else "L"
    M0 = mass_g0(mass)
    res = dict(round=str(out), plates={k: dict(sha=v["sha"], stats=v["stats"]) for k, v in D.items()})
    log("gates on %s: plates %s" % (out.name, {k: v["sha"][:12] for k, v in D.items()}))
    only = set(a.only.split(",")) if a.only else None
    pivot = {}
    for gh in ("WR", "WL", "BR", "BL"):
        if only and gh not in only:
            continue
        gear = gh[0]
        A, B, Pn = gh + "-bogie-A", gh + "-bogie-B", gh + "-leg-lower"
        p = meta[A]["params"]
        r = pivot[gh] = {}
        ok, fr = S.fit(meta, layers, Pn, A, B)
        r["fit"] = fr
        gate("G-FIT %s eye %.2f" % (gh, fr["eye_d"]), ok, "radial %.3f..%.3f (0.08-0.20) axial/side %.3f (0.08-0.25) "
             "[paddle t %.2f]" % (fr["radial_cons"] or -9, fr["radial_upper"] or -9, fr["axial_side"], fr["paddle_t_dep"]))
        if gh == "WR":
            okc, frc = S.fit(meta, layers, "CTL-fit-W", A, B)
            ctl("G-FIT %s eye 2.50" % gh, okc, "radial %.3f..%.3f" % (frc["radial_cons"] or -9, frc["radial_upper"] or -9))
        okcap, cr = S.capture(meta, layers, Pn)
        gate("G-CAP %s" % gh, okcap, "closed eye on %d/%d layers, escape directions %d, min wall %.2f" % (
            sum(l["closed"] for l in cr["layers"]), len(cr["layers"]), cr["escape_dirs_total"],
            min(l["min_wall"] for l in cr["layers"])))
        if gh == "WR":
            okcc, crc = S.capture(meta, layers, "CTL-cap-W")
            ctl("G-CAP %s eye cut open 1.0" % gh, okcc, "closed on %d/%d layers, escape directions %d" % (
                sum(l["closed"] for l in crc["layers"]), len(crc["layers"]), crc["escape_dirs_total"]))
        okr0, ctl_r0, rr = S.bias(meta, M0, fr, A, B)
        r["R"] = rr
        # r9 B14 G-R: R >= 3.0 at world bogie -12 / -11 / -10 (hang) and 0 (level); B14 mu 0.30, and the r8 basis mu 0.40
        # is kept as well (stricter; never weaker): both must hold
        ALS = (-12.0, -11.0, -10.0, 0.0)
        Rf = lambda bb, al, mu: (bb * math.cos(math.radians(al)) - rr["h"] * math.sin(math.radians(al)) - rr["p"]) / (mu * rr["r"])
        R30, R40 = [Rf(rr["b"], al, 0.30) for al in ALS], [Rf(rr["b"], al, S.MU) for al in ALS]
        C30, C40 = [Rf(0.0, al, 0.30) for al in ALS], [Rf(0.0, al, S.MU) for al in ALS]
        okr = min(R30) >= S.RG_MIN and min(R40) >= S.RG_MIN and abs(rr["h"]) <= 0.40
        ctl_r = min(C30) >= S.RG_MIN and min(C40) >= S.RG_MIN and abs(rr["h"]) <= 0.40
        rr["B14"] = dict(world=ALS, R_mu030=R30, R_mu040=R40, ctl_mu030=C30, ctl_mu040=C40)
        gate("G-R %s pin 2.10" % gh, okr, "b %.3f h %.3f p %.3f r %.3f -> world -12/-11/-10/0: R(mu 0.30) %s; R(mu 0.40, r8 "
             "basis) %s (>= 3.0 both); |h| <= 0.40" % (rr["b"], rr["h"], rr["p"], rr["r"], "/".join("%.2f" % x for x in R30),
                                                       "/".join("%.2f" % x for x in R40)))
        ctl("G-R %s CG moved under the pin" % gh, ctl_r, "R(mu 0.30) %s; R(mu 0.40) %s" % (
            "/".join("%.2f" % x for x in C30), "/".join("%.2f" % x for x in C40)))
        pk = {n: S.top_at(layers[n], (meta[n]["cx"], meta[n]["cy"] + meta[n]["s"] * -1.95))
              for n in meta if meta[n]["kind"] == "half"}
        C = R5.ctx(meta, layers, fr, A, B, Pn, pk)
        c = C["c"]
        where = {}
        a_g = S.contact_angle(C["bog_raw"], C["pad"], C["piv_b"], C["eye"], C["seats"]["hang"], 0.0, p["stop"] + 10, +1,
                              where)[0]
        phi0, Fs, tw = resultant_dir(meta[Pn]["params"], rr, where, a_g)
        seat0 = c * np.array([math.cos(phi0), math.sin(phi0)])
        w0 = {}
        a0 = S.contact_angle(C["bog_raw"], C["pad"], C["piv_b"], C["eye"], seat0, 0.0, p["stop"] + 10, +1, w0)[0]
        phi0, Fs, tw = resultant_dir(meta[Pn]["params"], rr, w0, a0)
        sec = sector(C, "bog_raw", C["pad"], phi0, c, p["stop"])
        ring = [S.contact_angle(C["bog_raw"], C["pad"], C["piv_b"], C["eye"], c * np.array([math.cos(t), math.sin(t)]),
                                0.0, p["stop"] + 10, +1)[0] for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
        hs = [x["hang"] for x in sec]
        okS = all(x is not None and abs(x - RULED[gear]) <= 1.0 for x in hs)
        r["stop"] = dict(gravity_seat_hang=a_g, resultant_deg=math.degrees(phi0), Fs_over_W=Fs, seat_c=c, hang=a0,
                         contact=w0, sector=sec, ring=ring, ruled=RULED[gear], pitch=G.PITCH)
        gate("G-STOP %s" % gh, okS, "hang seat %s deg body (ruled %.1f +-1.0; world %s at pitch %.1f), resultant %.1f deg (Fs/W %.2f, "
             "seat play %.3f), sector -30..+30 hang %s..%s, contact arm %s (x %s z %s); ring %s..%s (reported)" % (
                 f2(a0), RULED[gear], f2(None if a0 is None else a0 - G.PITCH), G.PITCH, math.degrees(phi0), Fs, c,
                 f2(min(h for h in hs if h is not None) if any(h is not None for h in hs) else None),
                 f2(max(h for h in hs if h is not None) if any(h is not None for h in hs) else None),
                 f2(w0.get("arm")), f2(w0.get("x")), f2(w0.get("z")),
                 f2(min(x for x in ring if x is not None)), f2(max(x for x in ring if x is not None))))
        # G-FREE: measured first contact, sweep 60 deg, all seats + resultant seat
        C["seats"]["resultant"] = seat0
        rows = [R5.free_row(C, k) for k in ("centred", "hang", "table", "resultant")]
        frees = [x.get("free") for x in rows]
        okF = all(x["status"].startswith("no contact") or (x["status"] == "first contact" and x["free"] >= 3.0)
                  for x in rows) and a0 is not None and a0 > 0.5
        r["free"] = rows
        # r9 B14: the front-up limit is reported and its change from r8 (r8/h2 deposited, same seat) must be <= 1.0 deg
        ref = {x["seat"]: x for x in json.loads(REF_H2.read_text())["pivot"][gh]["free"]} if REF_H2.exists() else {}
        dF = []
        for x in rows:
            y = ref.get(x["seat"])
            if y is None or x.get("free") is None or y.get("free") is None:
                dF.append((x["seat"], None, x["status"] == (y or {}).get("status")))
            else:
                dF.append((x["seat"], x["free"] - y["free"], abs(x["free"] - y["free"]) <= 1.0))
        r["free_vs_r8h2"] = dF
        okF = okF and bool(ref) and all(d[2] for d in dF)
        gate("G-FREE %s" % gh, okF, "front-up past level (measured first contact, sweep %.0f): %s; change vs r8/h2 %s (<= 1.0)" % (
            R5.FREE_SWEEP, R5.free_text(rows), ", ".join("%s %s" % (d[0], "n/a" if d[1] is None else "%+.2f" % d[1]) for d in dF)))
        if gh in ("WR", "BR"):
            ca = "CTL-stop-%s" % gear
            _, frC = S.fit(meta, layers, Pn, ca, B)
            CC = R5.ctx(meta, layers, frC, ca, B, Pn, pk)
            secC = sector(CC, "bog_raw", CC["pad"], phi0, CC["c"], p["stop"])
            hsC = [x["hang"] for x in secC]
            passed = any(x is not None and abs(x - RULED[gear]) <= 1.0 for x in hsC)
            r["stop_ctl"] = secC
            ctl("G-STOP %s +0.30 stock on the pad (whole sector)" % gh, passed, "hang %s deg (ruled %.1f +-1.0)" % (
                ", ".join(f2(x) for x in hsC), RULED[gear]))
            cf = "CTL-free-%s" % gear
            _, frF = S.fit(meta, layers, Pn, cf, B)
            CF = R5.ctx(meta, layers, frF, cf, B, Pn, pk)
            CF["seats"]["resultant"] = seat0
            rowsF = [R5.free_row(CF, k, True) for k in ("centred", "hang", "table", "resultant")]
            passedF = all(x["status"].startswith("no contact") or (x["status"] == "first contact" and x["free"] >= 3.0)
                          for x in rowsF)
            r["free_ctl"] = rowsF
            ctl("G-FREE %s slot closed at level" % gh, passedF, R5.free_text(rowsF))
        # concealment: both poses, side + owner camera
        y0 = y_half(meta[A], 0.0)
        worst = []
        for pose, ang, st in (("table", 0.0, -c * TDOWN),
                              ("hang", a0 if a0 is not None else p["stop"], seat0)):
            for cn, cam in (("side", SIDE), ("owner", OWNER)):
                area, depth, _ = conceal(meta, layers, A, B, Pn, C, ang, st, cam, y0, occl=(A, B))
                worst.append((pose, cn, area, depth))
        okC = all(w[2] <= 1e-4 for w in worst)
        r["conceal"] = worst
        diag = []
        if not okC:
            for pose, ang, st in (("table", 0.0, -c * TDOWN),
                                  ("hang", a0 if a0 is not None else p["stop"], seat0)):
                for cn, cam in (("side", SIDE), ("owner", OWNER)):
                    _, _, prts = conceal(meta, layers, A, B, Pn, C, ang, st, cam, y0, occl=(A, B))
                    bb = sh.union_all(prts).bounds if prts else None
                    occA = conceal(meta, layers, A, B, Pn, C, ang, st, cam, y0, occl=(A,))[0]
                    occB = conceal(meta, layers, A, B, Pn, C, ang, st, cam, y0, occl=(B,))[0]
                    diag.append((pose + "/" + cn, bb, occA, occB))
            r["conceal_diag"] = diag
        gate("G-CONCEAL-1 %s" % gh, okC, "leg stop tail / stub / pad visible after occlusion by the assembled deposited bogie (tyre discs + both halves): " + ", ".join(
            "%s/%s %.4f mm2 (%.2f mm)" % w for w in worst) + "".join(
            "; [diag %s: visible bbox x %.2f..%.2f z %.2f..%.2f (paddle frame, eye at 0,0); with half-A cheeks as occluder %.4f mm2, half-B %.4f mm2]" % (
                d[0], d[1][0], d[1][2], d[1][1], d[1][3], d[2], d[3]) for d in diag if d[1]))
        if gh == "BR":
            cA = []
            for pose, ang, st in (("table", 0.0, -c * TDOWN),
                                  ("hang", a0 if a0 is not None else p["stop"], seat0)):
                cA.append(conceal(meta, layers, A, B, Pn, C, ang, st, OWNER, y0, occl=(A,))[0])
            r["conceal_ctl_halfA"] = cA
            CTL_HALF_A[0] = cA
        c2 = clause2(meta, layers, A, B, C["piv_b"])
        r["conceal2"] = {k: v for k, v in c2.items()}
        gate("G-CONCEAL-2 %s" % gh, c2["b"] < 5e-5 and c2["a_ruled"] < 5e-5,   # r6 B10-G3: must read 0.0000 mm2
            
             "bogie stock outside the tyre-disc union (r 3.50 +0.05): aft of the aft / fore of the front disc %s; between the "
             "axle stations outside the beam band z %.2f..%.2f (+-0.05) and the ruled pivot round r %.2f (+0.05; ruling 3.1 "
             "axle/eye dam 5.40) %s; [band-only reading with the pivot round counted: %s - lead to confirm the envelope]" % (
                 c2["txt_b"], c2["band"][0], c2["band"][1], c2["piv_r"], c2["txt_r"], c2["txt_a"]))
        # G-BTA (ruling 3.4): deposited BTA vs bogie stock in the BTA's Y band, gated over the whole 0 deg .. stop sweep; -3..0 reported
        bta = []
        for nm in ([Pn] + (["CTL-bta-W"] if gh == "WR" else [])):
            mp = meta[nm]; pp = mp["params"]
            tip = np.array([-4.60, 1.85 - pp["bta_ext"]])
            zt = K.BTA_D
            bt = [affinity.scale(affinity.translate(g, -mp["cx"], -mp["cy"]), 1.0, -1.0, origin=(0, 0)).intersection(
                Point(tip).buffer(1.6)) for (z, h), g in layers[nm].items() if z <= zt + 1e-6]
            bt = affinity.translate(sh.union_all(bt), -C["eye"][0] * 0, 0)
            Yb = [y_paddle(meta[Pn], 0.0), y_paddle(meta[Pn], zt)]
            sel = []
            for n in (A, B):
                m = meta[n]
                for (z, h), g in layers[n].items():
                    Y = y_half(m, z - h / 2)
                    if min(Yb) - 0.05 <= Y <= max(Yb) + 0.05:
                        q = affinity.scale(affinity.translate(g, -m["cx"], -m["cy"]), 1.0, m["s"], origin=(0, 0))
                        sel.append(q)
            bog = affinity.translate(sh.union_all(sel), -C["piv_b"][0], -C["piv_b"][1]) if sel else None
            dmin, amin, dneg = 99.0, None, 99.0
            if bog is not None:
                for ang in np.arange(-3.0, (a0 or p["stop"]) + 0.01, 0.25):
                    q = affinity.translate(affinity.rotate(bog, ang, origin=(0, 0)), C["eye"][0], C["eye"][1])
                    dd = q.distance(bt)
                    if ang < -1e-9:
                        dneg = min(dneg, dd)
                    elif dd < dmin: dmin, amin = dd, ang
            bta.append((nm, dmin, amin, dneg))
        r["bta"] = bta
        gate("G-BTA %s" % gh, bta[0][1] >= 0.30, "BTA tip clearance %.3f (>= 0.30) min at %.2f deg over the ruled 0..stop sweep (%.2f); reported -3..0: %.3f" % (
            bta[0][1], bta[0][2] if bta[0][2] is not None else -99, a0 or p["stop"], bta[0][3]))
        if gh == "WR":
            ctl("G-BTA %s tip extended 0.40" % gh, bta[1][1] >= 0.30, "clearance %.3f at %.1f deg" % (
                bta[1][1], bta[1][2] if bta[1][2] is not None else -99))
        for l in LINES:
            if (" %s " % gh) in l and l not in r.setdefault("_logged", []):
                log(l); r["_logged"].append(l)
    res["pivot"] = pivot
    # ---------------------------------------------------------- run4 concealment control (W, arm 6.77)
    if not only or "run4" in only:
        m4 = json.loads((a.run4 / "objects.json").read_text())
        for n, m in m4.items():
            m["params"]["Ys"] = K.LEG[m["gear"]]["Ys"]; m["params"]["z_ax"] = K.LEG[m["gear"]]["z_ax"]
            m["hand"] = "R"
        c4 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear") / "g1" / "run4_deposits.pkl"
        if c4.exists():
            sha4, L4, _ = pickle.loads(c4.read_bytes())
        else:
            sha4, L4, mass4 = S.read_deposits(a.run4, m4)
            c4.write_bytes(pickle.dumps((sha4, L4, None)))
        ok4, fr4 = S.fit(m4, L4, "W-P", "W-A", "W-B")
        pk4 = {n: S.top_at(L4[n], (m4[n]["cx"], m4[n]["cy"] + m4[n]["s"] * -1.95)) for n in m4 if m4[n]["kind"] == "half"}
        C4 = R5.ctx(m4, L4, fr4, "W-A", "W-B", "W-P", pk4)
        w4 = []
        for pose, ang in (("table", 0.0), ("hang", 18.5)):
            for cn, cam in (("side", SIDE), ("owner", OWNER)):
                area, depth, _ = conceal(m4, L4, "W-A", "W-B", "W-P", C4, ang, np.zeros(2), cam, y_half(m4["W-A"], 0.0),
                                         occl=("W-A", "W-B"))
                w4.append((pose, cn, area, depth))
        c24 = clause2(m4, L4, "W-A", "W-B", C4["piv_b"])
        res["conceal_ctl_run4"] = dict(sha=sha4, rows=w4, clause2={k: v for k, v in c24.items()})
        ctl("G-CONCEAL-2 W run4 geometry (arm 6.77; cheeks count as occluders)", c24["b"] <= 1e-4 and c24["a_ruled"] <= 1e-4,
            "aft/fore of the discs %s; outside band+pivot round %s [clause 1 with both halves as occluders, reported: %s]" % (
                c24["txt_b"], c24["txt_r"], ", ".join("%s/%s %.4f mm2" % w[:3] for w in w4)))
    # ---------------------------------------------------------- B6 controls and evidence on r4 deposits (v1 sockets, r4 collar, r4 B)
    R4 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear/g1") / "r4"          # r6: absolute (attempt folders live under r6/)
    P4 = layers4 = meta4 = None
    if (not only or "r4" in only or "joint" in only) and (R4 / "deposits.pkl").exists():
        P4, _a4, _D4, layers4, _m4, meta4 = load(R4)
        for n, m in meta4.items():
            m["hand"] = "R" if (n.startswith("CTL") or n[1] == "R") else "L"
    if CTL_HALF_A[0] is not None:
        cA = CTL_HALF_A[0]
        txt = "owner camera table %.4f / hang %.4f mm2 (must be > 0)" % tuple(cA)
        if max(cA) <= 1e-4 and P4 is not None:
            frx = S.fit(meta4, layers4, "BR-leg-lower", "BR-bogie-A", "BR-bogie-B")[1]
            pkx = {n: S.top_at(layers4[n], (meta4[n]["cx"], meta4[n]["cy"] + meta4[n]["s"] * -1.95))
                   for n in meta4 if meta4[n]["kind"] == "half"}
            Cx = R5.ctx(meta4, layers4, frx, "BR-bogie-A", "BR-bogie-B", "BR-leg-lower", pkx)
            cx_ = Cx["c"]
            ax = conceal(meta4, layers4, "BR-bogie-A", "BR-bogie-B", "BR-leg-lower", Cx, 0.0,
                         -cx_ * TDOWN, OWNER,
                         y_half(meta4["BR-bogie-A"], 0.0), occl=("BR-bogie-A",))[0]
            txt += "; r5 B stub now inside the band, so the same test on the r4 deposits (stub outside): table/owner %.4f mm2" % ax
            cA = cA + [ax]
        ctl("G-CONCEAL-1 BR occluded by half A alone", max(cA) <= 1e-4, txt)
    if P4 is not None and (not only or "r4" in only):
        fr4b = S.fit(meta4, layers4, "BR-leg-lower", "BR-bogie-A", "BR-bogie-B")[1]
        pk4b = {n: S.top_at(layers4[n], (meta4[n]["cx"], meta4[n]["cy"] + meta4[n]["s"] * -1.95))
                for n in meta4 if meta4[n]["kind"] == "half"}
        C4b = R5.ctx(meta4, layers4, fr4b, "BR-bogie-A", "BR-bogie-B", "BR-leg-lower", pk4b)
        c2r4 = clause2(meta4, layers4, "BR-bogie-A", "BR-bogie-B", C4b["piv_b"])
        res["clause2_r4_BR"] = {k: v for k, v in c2r4.items()}
        LINES.append("EVIDENCE G-CONCEAL-2 r4 BR (B stub before the B6 fallback): aft/fore of the discs %s; outside band+pivot "
                     "round %s; band-only %s -> %s" % (c2r4["txt_b"], c2r4["txt_r"], c2r4["txt_a"],
                                                        "clause 2 FAILS on r4 B: stub fallback triggered" if
                                                        (c2r4["b"] > 1e-4 or c2r4["a_ruled"] > 1e-4) else
                                                        "clause 2 passes on r4 B: fallback NOT triggered"))
        print(LINES[-1], flush=True)
    RD5 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10/gear/g1") / "r5"
    if (not only or "r4" in only) and (RD5 / "deposits.pkl").exists():
        P5_, _a5, _D5, layers5, _m5, meta5 = load(RD5)
        for n, m in meta5.items():
            m["hand"] = "R" if (n.startswith("CTL") or n[1] == "R") else "L"
        rows5 = []
        for gh in ("BR", "BL"):
            fr5 = S.fit(meta5, layers5, gh + "-leg-lower", gh + "-bogie-A", gh + "-bogie-B")[1]
            pk5 = {n: S.top_at(layers5[n], (meta5[n]["cx"], meta5[n]["cy"] + meta5[n]["s"] * -1.95))
                   for n in meta5 if meta5[n]["kind"] == "half"}
            C5 = R5.ctx(meta5, layers5, fr5, gh + "-bogie-A", gh + "-bogie-B", gh + "-leg-lower", pk5)
            c25 = clause2(meta5, layers5, gh + "-bogie-A", gh + "-bogie-B", C5["piv_b"])
            rows5.append((gh, c25))
        res["conceal2_ctl_r5"] = {gh: {k: v for k, v in c.items()} for gh, c in rows5}
        ctl("G-CONCEAL-2 B r5 untrimmed beam (CAD -1.45)", all(c["b"] < 5e-5 and c["a_ruled"] < 5e-5 for _, c in rows5),
            "; ".join("%s outside band+pivot round %s" % (gh, c["txt_r"]) for gh, c in rows5))
    # ---------------------------------------------------------- L-TYRE
    if not only or "tyre" in only:
        ty = []
        for nm, gnd in (("N-wheel-R", -1), ("N-wheel-L", +1), ("CTL-tyre-N", -1)):
            m = P[nm]
            fl, rows = tyre_flat(layers[nm], m["t"][0], m["t"][1], gnd)
            ty.append((nm, fl))
            if nm.startswith("CTL"):
                ctl("L-TYRE N7 0.125 flat", fl <= 0.05, "flat %.3f (<= 0.05)" % fl)
            else:
                gate("L-TYRE %s" % nm, fl <= 0.05, "tread flat %.3f (<= 0.05), r median %.3f, %d layers" % (
                    fl, np.median([r["r_med"] for r in rows]), len(rows)))
        res["tyre"] = ty
    # ---------------------------------------------------------- G-JOINT / KEY / YAW / INSERT / MOUTH (B6 D1, v2 sockets)
    if not only or "joint" in only:
        AIR = K.SOCK_DIR   # r6: pinned sockets v4 (r6/pin; key chamfer 1.20, N axis 27.490)
        dep = json.loads((AIR / "deposited-fore.json").read_text())
        depw = json.loads((AIR / "deposited-wings.json").read_text())
        names = (("WR-leg-upper", "WR"), ("WL-leg-upper", "WL"), ("BR-leg-upper", "BR"), ("BL-leg-upper", "BL"),
                 ("N-leg", "N"), ("CTL-joint-W", "WR"))
        J = joint_eval(P, layers, K.SOCKETS, dep, depw, names)
        jres = {}
        for nm, sock in names:
            j = J.get(nm)
            if j is None:
                gate("G-JOINT %s" % nm, False, "no tenon layers found"); continue
            cl = np.array(j["clear"]); pen = j["pen"]; tb = j["tenon_bounds"]
            jres[nm] = {k: v for k, v in j.items() if not k.startswith("_")}
            okj = bool(np.all((cl >= 0.07) & (cl <= 0.13)))
            txt = "clearance/side X- %.3f X+ %.3f Y- %.3f Y+ %.3f (0.10 +-0.03, %s); tenon %.3f x %.3f" % (
                *cl, j["src"], tb[1] - tb[0], tb[3] - tb[2])
            if nm.startswith("CTL"):
                ctl("G-JOINT tenon +0.10", okj, txt)
                continue
            info = P[nm]["info"]; shd = info.get("shoulder", {})
            Zl = info["tenon"]["z0"]
            gate("G-JOINT %s" % nm, okj, txt)
            gate("G-JOINT-YAW %s" % nm, j["yaw_max"] <= 1.0, "deposited section yaw %.2f deg max (<= 1.0)" % j["yaw_max"])
            gate("G-JOINT-KEY %s" % nm, min(pen.values()) >= 0.30, "wrong hand %.3f, 180 turn %.3f penetration (>= 0.30; v4 key chamfer %.2f)" % (
                pen["wrong hand"], pen["180 turn"], K.SOCKETS[sock].get("key_chamfer", {}).get("leg", float("nan"))
                if isinstance(K.SOCKETS[sock].get("key_chamfer"), dict) else float(K.SOCKETS[sock].get("key_chamfer", float("nan")))))
            # insert: the deposited shoulder top must reach the land before the tenon tip reaches the roof
            shl = [(Zb, gb) for Zb, h, gb in j["_allsec"] if Zl - 0.75 < Zb <= Zl + 0.30
                   and gb.difference(j["_spoly"].buffer(0.05)).area > 0.5]
            sh_top = max((Zb for Zb, _ in shl), default=None)
            rise = (max(0.0, Zl - sh_top) if sh_top is not None else 9.0) + float(shd.get("seat_gap", 0.0))
            tip = j["roof"] - j["top"] - rise
            jres[nm].update(shoulder_top=sh_top, rise=rise, tip_gap=tip)
            gate("G-INSERT %s" % nm, tip >= 0.10, "shoulder seats first: deposited shoulder top %s vs land %.3f, rise %.3f (incl. "
                 "CAD seat gap %.4f); tenon top %.3f, socket roof %.3f, tip gap %.3f (>= 0.10)" % (
                     f2(sh_top) if sh_top is None else "%.3f" % sh_top, Zl, rise, float(shd.get("seat_gap", 0.0)), j["top"], j["roof"], tip))
            # mouth coverage: the v2 socket outline inside the deposited shoulder footprint with >= 0.20 all round
            FP = shoulder_fp(j["_allsec"], Zl)
            mg = [outline_margin(FP, j["_spoly"])]
            if j["_spol"] is not j["_spoly"]:
                mg.append(outline_margin(FP, j["_spol"]))
            dmo = K.mouth_outline(sock if sock in ("N", "WR", "BR") else sock[0] + "R")
            if sock in ("WL", "BL"):
                dmo = affinity.scale(dmo, 1.0, -1.0, origin=(0, 0))
            mg.append(outline_margin(FP, dmo))     # r6 B10-G2: deposited v4 mouth outline (both hands) + CAD
            mm = min(mg, key=lambda t: t[0])
            jres[nm].update(mouth_margin=mm[0], mouth_at=mm[1], fp_area=FP.area)
            gate("G-MOUTH %s" % nm, mm[0] >= 0.20, "socket mouth (v4 CAD profile%s + deposited mouth outline) inside the deposited shoulder footprint (layers Z %.2f..%.2f, "
                 "area %.2f): min overlap %.3f (>= 0.20) at x %.2f y %.2f" % (
                     ", CAD and deposited-Y centred" if len(mg) > 1 else "", Zl - 0.75, Zl, FP.area, mm[0], mm[1][0], mm[1][1]))
            if nm == "WR-leg-upper":
                ctl("G-INSERT WR tenon +0.30", tip - 0.30 >= 0.10, "tip gap %.3f" % (tip - 0.30))
                gy = affinity.rotate(j["_mid"], 1.5, origin="centroid")
                ctl("G-JOINT-YAW WR section turned 1.5 deg", mrr_yaw(gy) <= 1.0, "yaw %.2f deg" % mrr_yaw(gy))
            if sock == "N" and sock in dep:
                c0 = np.array(dep[sock]["centre"]); rows = []
                for l in dep[sock]["layers"]:
                    if not (l["xp"] and l["xn"] and l["yp"] and l["yn"]):
                        continue
                    if not (j["_secs"][0][0] - 0.1 <= l["z"] <= j["_secs"][-1][0] + 0.1):
                        continue
                    Zb, s_ = min(j["_secs"], key=lambda t: abs(t[0] - l["z"]))
                    b = s_.bounds
                    rows.append((l["z"], b[0] - (c0[0] - l["xn"]), (c0[0] + l["xp"]) - b[2], b[1] - (c0[1] - l["yn"]),
                                 (c0[1] + l["yp"]) - b[3]))
                if rows:
                    A_ = np.array(rows)
                    jres[nm]["lean_rows"] = rows
                    LINES.append("CHECK N-LEAN N-leg vs the deposited N socket per layer (%d layers z %.3f..%.3f): X- %.3f..%.3f, "
                                 "X+ %.3f..%.3f, Y- %.3f..%.3f, Y+ %.3f..%.3f (0.10 +-0.03; median-based G-JOINT above); "
                                 "layers outside 0.07..0.13: %d" % (
                                     len(rows), A_[:, 0].min(), A_[:, 0].max(), A_[:, 1].min(), A_[:, 1].max(), A_[:, 2].min(),
                                     A_[:, 2].max(), A_[:, 3].min(), A_[:, 3].max(), A_[:, 4].min(), A_[:, 4].max(),
                                     int(np.sum(np.any((A_[:, 1:] < 0.07) | (A_[:, 1:] > 0.13), axis=1)))))
                    print(LINES[-1], flush=True)
        res["joint"] = jres
        # r6 B10-G1 control: the same r6 deposited tenons against the v3 (0.88 key chamfer) sockets must fail G-KEY
        AIR3 = AIR / "v3"
        SOCK3 = json.loads((AIR3 / "sockets.json").read_text())["sockets"]
        dep3 = json.loads((AIR3 / "deposited-fore.json").read_text())
        depw3 = json.loads((AIR3 / "deposited-wings.json").read_text())
        J3 = joint_eval(P, layers, SOCK3, dep3, depw3, names[:5])
        pens = {nm: J3[nm]["pen"] for nm in J3 if J3[nm]}
        res["key_ctl_v3"] = pens
        ctl("G-JOINT-KEY v3 0.88 sockets (r6 tenons)", len(pens) == 5 and all(min(v.values()) >= 0.30 for v in pens.values()),
            ", ".join("%s wrong hand %.3f / 180 %.3f" % (nm.split("-")[0], v["wrong hand"], v["180 turn"]) for nm, v in pens.items()))
        # r6 B10-G2 control: the r4 collar (r4 deposits) against the v4 mouth (CAD v4 profile + deposited mouth outline) must fail
        if P4 is not None:
            J4m = joint_eval(P4, layers4, K.SOCKETS, dep, depw, names[:1])
            j4 = J4m.get("WR-leg-upper")
            Zl4 = P4["WR-leg-upper"]["info"]["tenon"]["z0"]
            FP4 = shoulder_fp(j4["_allsec"], Zl4)
            m4s = [outline_margin(FP4, Polygon(K.SOCKETS["WR"]["profile_xy"]).buffer(0)), outline_margin(FP4, K.mouth_outline("WR"))]
            m4_ = min(m4s, key=lambda t: t[0])
            res["mouth_ctl_r4"] = m4_
            ctl("G-MOUTH WR r4 collar r 1.60 (v4 mouth)", m4_[0] >= 0.20, "min overlap %.3f at x %.2f y %.2f (footprint area %.2f)" % (
                m4_[0], m4_[1][0], m4_[1][1], FP4.area))
    # ---------------------------------------------------------- G-WIDTH / minimum member
    if not only or "width" in only:
        wres = {}
        for gh in ("WR", "WL", "BR", "BL"):
            nm = gh + "-leg-lower"; m = meta[nm]; info = P[nm]["info"]
            Pp = lambda x, z, zz: (x + m["cx"], -z + m["cy"], zz)
            l = info["links"]
            mem = {"torque links": [Pp(*l["up"], K.LINK_T / 2), Pp(*l["apex"], K.LINK_T / 2), Pp(*l["lo"], K.LINK_T / 2)],
                   "BTA": [Pp(*info["bta"]["root"], K.BTA_D / 2), Pp(*info["bta"]["tip"], K.BTA_D / 2)]}
            for k, pts in mem.items():
                ws = member_widths(layers[nm], pts)
                wmin = min(w for _, w in ws)
                wres["%s %s" % (gh, k)] = wmin
                gate("G-WIDTH %s %s" % (gh, k), wmin >= 0.45, "deposited width min %.3f over %d stations (>= 0.45)" % (
                    wmin, len(ws)))
            if gh == "WR":
                Le = {k: g.buffer(-0.15, join_style="mitre") for k, g in layers[nm].items()}
                ws = member_widths(Le, mem["torque links"])
                ctl("G-WIDTH WR torque links, deposits eroded 0.15/side (link 0.70 -> 0.40)",
                    min(w for _, w in ws) >= 0.45, "deposited width min %.3f over %d stations (>= 0.45)" % (
                        min(w for _, w in ws), len(ws)))
        mins = dict(links=K.LINK_W, BTA=K.BTA_D, W_drag=K.BRACE["W_drag"], W_stay=K.BRACE["W_stay"],
                    B_drag=K.BRACE["B_drag"], NLG_piston=K.NOSE["pis"], NLG_door=0.65)
        # N11: the constant-only MIN-MEMBER check is INFO; the measured member gates (N doors, W door slab, hub discs on the STLs and the
        # deposited G-code, thinned controls) are r9/e/g_members.py; links/BTA/braces/piston are measured by the G-WIDTH lines above
        s = "INFO MIN-MEMBER (CAD constants, not measured; measured gates: G-WIDTH above, MEMBER in g_members.py) %s: %s" % (
            "all >= 0.65" if min(mins.values()) >= 0.65 - 1e-9 else "BELOW 0.65", ", ".join("%s %.2f" % kv for kv in mins.items()))
        LINES.append(s); print(s, flush=True)
        res["width"] = wres
    res["lines"] = LINES; res["fails"] = FAILS[0]
    (out / "g1-gates.json").write_text(json.dumps(res, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    log("gates %s: %d failures (lines %d)" % (out.name, FAILS[0], len(LINES)))
    sys.exit(1 if FAILS[0] else 0)


if __name__ == "__main__":
    main()
