"""A9 s1-s4 CAD gates on a u9 stand set, as-seated (CAD + gjoint seats dz along body z, applied once):
  G-V1  BLG BTA/brace aft of the leg axis, main BTA |beam_pos| <= 0.65 wb/2, BTA length <= 6.0, every new member
        axis <= 44.0 deg from print vertical, tyres >= 0.30, torque links >= 0.30 or a deliberate union (overlap)
  R3-P  max(skin - flange underside) over the flange outline (0.02) + interior grid (0.05; grid B phase-shifted
        0.025/0.025) <= 0.60 on all five units, spread <= 0.010; BLG sheared top >= 0.03 below the skin
  G-V3  member end gap to the airframe in [0.03, 0.10], zero intersection; vertical-insertion sweep: end region
        >= 0.03, rest of the member >= 0.15; N brace >= 0.30 from the N doors
  G-V4  NLG white section at s 4.2..5.2: dY >= 1.90; lamp >= 0.40 forward of the D1.50 cylinder
Negative controls (each must FAIL): u8-fb2 BR (G-V1, R3-P), brace end X 149.80 (G-V1 44 deg), u9 beta 0, u9 flange
lowered (0.60 - max + 0.02), u7 as-seated (R3-P), u8-fb2 WR stay, +0.10 extension (G-V3), u8-fb2 N (G-V4).
u9f: a member reverted to u8-fb2 under A9 s7 (N brace: N7_U9_NBRACE=0; W side stay: N7_U9_STAY=0) is reported as FAIL -> FALLBACK
with its evidence (never counted as a pass); a revert whose ruled form would pass is a gate FAIL.
Exit 1 on any gate FAIL or any control that does not fail.
u10p (post-STOP): A10 s2 supersedes A9 s3. The production G-V3 'end gap in [0.03, 0.10]' rows and the '+0.10 extension must
intersect' controls are retired with a printed 'SUPERSEDED by A10 s2' line that cites the A10-S2 gate (--a10s2 LOG, the
n7_u10_endgap.py log) for the same member; a missing or unmet A10-S2 replacement counts as a gate FAIL / BAD control.
The ruled-N evidence path (A9 revert evidence) is unchanged.
usage: n7_u9_gates.py --units DIR --seats JSON --u8 DIR --u8-seats JSON --u7 DIR --u7-seats JSON --beta0 DIR --bx DIR
       [--lower DIR] --out JSON
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np, manifold3d as md, shapely as sh

sys.path.insert(0, str(Path(__file__).parent))
import n7_u9_air as UA9
import n7_units_u9 as U
import n5_gear as G
from c3_detail import box, union
from n7_stand import sweep_gap

UNITS = ("N-stand", "WR-stand", "WL-stand", "BR-stand", "BL-stand")
ROWS, CTL = [], []


def row(gate, name, val, ok, note=""):
    ROWS.append(dict(gate=gate, name=name, val=val, ok=bool(ok), note=note))
    print("GATE %-5s %-44s %-28s %s %s" % (gate, name, val if isinstance(val, str) else json.dumps(val, default=float), "PASS" if ok else "FAIL", note), flush=True)
    return ok


def ctl(name, failed, detail):
    CTL.append(dict(name=name, failed=bool(failed), detail=detail))
    print("NEGATIVE CONTROL %-44s %s -> %s" % (name, detail, "OK (fails as required)" if failed else "BAD (control passed)"), flush=True)


FB = []
SUP, A10S2 = [], {"lines": None, "path": None}


def superseded(name, val, nm, n, is_ctl):
    """u10p: A10 s2 supersedes A9 s3 (end gaps). The A9 [0.03, 0.10] band row and the A9 '+0.10 extension must intersect'
    control are retired with a printed reference to the A10-S2 gate (n7_u10_endgap.py log) for the same member. Not a silent skip:
    if the A10-S2 log is missing, or its production row for this member is not PASS (row) / its controls for this member do not all
    FAIL as required (control), the retired item is counted as a gate FAIL / a BAD control."""
    L = A10S2["lines"] or []
    key = lambda l: ("/%s/" % nm) in l and ("/%s/" % n) in l
    gl = [l.strip() for l in L if l.startswith("GATE A10-S2 ") and key(l)]
    cl = [l.strip() for l in L if l.startswith("NEGATIVE CONTROL A10-S2 ") and key(l)]
    summ = [l.strip() for l in L if l.startswith("A10-S2 production ") or l.startswith("exit ")]
    if not is_ctl:
        ok = len(gl) == 1 and gl[0].endswith("-> PASS")
        ref = (gl[0] if gl else "no A10-S2 row for %s %s" % (nm, n))
    else:
        ok = len(cl) >= 1 and all(l.endswith("-> FAIL -> OK") for l in cl)
        ref = ("; ".join(l.replace("NEGATIVE CONTROL A10-S2 ", "") for l in cl) if cl else "no A10-S2 control for %s %s" % (nm, n))
    src = "%s [%s]" % (A10S2["path"], ", ".join(summ)) if A10S2["path"] else "A10-S2 log not given (--a10s2)"
    SUP.append(dict(name=name, val=val, control=is_ctl, ok=ok, ref=ref, src=src))
    print("SUPERSEDED by A10 s2: %s%s %s -> retired (A9 s3 superseded by A10 s2); replacement %s %s: %s; %s"
          % ("NEGATIVE CONTROL " if is_ctl else "GATE G-V3 ", name, val if isinstance(val, str) else json.dumps(val, default=float),
             "A10-S2 controls" if is_ctl else "A10-S2 gate", "OK" if ok else "NOT MET", ref, src), flush=True)
    if not ok:
        if is_ctl:
            ctl(name + " [A10-S2 replacement not met]", False, ref)
        else:
            row("G-V3", name + " [A10-S2 replacement not met]", val, False)


def fallback(gate, name, val, note):
    """a ruled item that failed and was reverted to u8-fb2 under the ruled fallback: printed as FAIL -> FALLBACK, disclosed, not a pass."""
    FB.append(dict(gate=gate, name=name, val=val, note=note))
    print("GATE %-5s %-44s %-28s FAIL -> FALLBACK %s" % (gate, name, val if isinstance(val, str) else json.dumps(val, default=float), note), flush=True)


def mload(p, dz=0.):
    z = np.load(p); v = np.array(z["v"], float); v[:, 2] += dz
    return md.Manifold(md.Mesh64(np.ascontiguousarray(v, float), np.ascontiguousarray(np.asarray(z["f"]), "u8")))


def tris(m):
    a = m.to_mesh64(); return np.asarray(a.vert_properties[:, :3], float)[np.asarray(a.tri_verts, int)]


AIRP = None


def air_parts():
    global AIRP
    if AIRP is None:
        AIRP = [mload(f) for f in sorted((UA9.G9/"air").glob("*.npz")) if not f.stem.startswith(("Stabilizer", "Tail"))]
    return AIRP


def air_crop(lo, hi):
    b = box(tuple(lo), tuple(hi)); out = []
    for p in air_parts():
        bb = np.asarray(p.bounding_box())
        if (bb[3:] >= lo).all() and (bb[:3] <= hi).all():
            q = p ^ b
            if not q.is_empty():
                out.append(q)
    return union(out) if out else md.Manifold()


def unitinfo(d):
    return json.loads((Path(d)/"units.json").read_text())


def seats(p):
    return json.loads(Path(p).read_text())["stand"]


def angle_print(M, d):
    w = np.asarray(M)[:3, :3]@np.asarray(d, float); w = w/np.linalg.norm(w)
    return math.degrees(math.acos(min(1., abs(w[2]))))


def axis_x_at(inf, z):
    P, u = np.asarray(inf["P"]), np.asarray(inf["u"])
    return float((P+((z-P[2])/u[2])*u)[0])


# ---------------------------------------------------------------- G-V1
def gv1_unit(nm, inf, d, ctl_mode=False):
    """returns list of (name, val, ok); members from info (u9 when present, else the u8 forward BTA/brace)."""
    out = []
    P = np.asarray(inf["P"]); b = G.rot_y(inf["trim"])@np.array([1., 0, 0])
    loc = inf["loc"]; wb = max(loc)-min(loc); lim = .65*wb/2
    u9 = inf.get("u9", {})
    if "bta" in u9:
        be, bt = np.asarray(u9["bta"]["p0"]), np.asarray(u9["bta"]["p1"])
    else:
        be, bt = np.asarray(inf["bta"][0]), np.asarray(inf["bta"][1])
    bpos = float((be-P)@b)
    out.append(("%s BTA |beam_pos| <= %.2f" % (nm, lim), round(bpos, 3), abs(bpos) <= lim+1e-9))
    L = float(np.linalg.norm(bt-be))
    out.append(("%s BTA length <= 6.0" % nm, round(L, 3), L <= 6.0))
    ang = angle_print(inf["print_M"], bt-be)
    out.append(("%s BTA print angle <= 44.0" % nm, round(ang, 2), ang <= 44.0))
    if nm.startswith("B"):
        c = (be+bt)/2; ax = axis_x_at(inf, c[2])
        out.append(("%s BTA centroid X > leg axis X" % nm, "%.3f vs %.3f" % (c[0], ax), c[0] > ax))
        if "brace" in u9:
            p0, E = np.asarray(u9["brace"]["p0"]), np.asarray(u9["brace"]["E"])
        else:
            u = np.asarray(inf["u"]); p0 = P+((6.30-P[2])/u[2])*u; E = np.asarray(inf["brace_end"], float)
            if P[1] < 0:   # u9f: info brace_end is stored R-side; mirror it to the L unit's P
                E = E*np.array([1., -1., 1.])
        c = (p0+E)/2; ax = axis_x_at(inf, c[2])
        out.append(("%s brace centroid X > leg axis X" % nm, "%.3f vs %.3f" % (c[0], ax), c[0] > ax))
        ang = angle_print(inf["print_M"], E-p0)
        out.append(("%s brace print angle <= 44.0" % nm, round(ang, 2), ang <= 44.0))
        out.append(("%s brace end X <= 149.70" % nm, round(float(E[0]), 3), E[0] <= 149.70+1e-9))
    for mem in ("stay", "brace"):
        if nm.startswith("W") and mem in u9:
            ang = angle_print(inf["print_M"], u9[mem]["d"])
            out.append(("%s %s print angle <= 44.0" % (nm, mem), round(ang, 2), ang <= 44.0))
    if nm.startswith("N") and "brace" in u9:
        ang = angle_print(inf["print_M"], u9["brace"]["d"])
        out.append(("%s brace print angle <= 44.0" % nm, round(ang, 2), ang <= 44.0))
    return out


def leg_cyl(nm, inf):
    """the leg's main cylinder (s >= exposed, r = cyl/2 - 0.002): members and links are unioned into it, so gaps hidden inside it do not count."""
    h = nm.split("-")[0]; rc = U.MEM[h if h in U.MEM else h[0]+"R"]["cyl"]/2-.002
    P, u = np.asarray(inf["P"], float), np.asarray(inf["u"], float); u = u/np.linalg.norm(u)
    a = np.cross(u, [0, 1., 0]); a /= np.linalg.norm(a); y = np.cross(u, a)
    s0 = float(inf["exposed"])
    return md.Manifold.cylinder(14.-s0, rc, rc, 96).transform(np.column_stack([a, y, u, P+s0*u]))


def near_miss(be, le, target=.15):
    """moves the exposed links toward the member until the gap is ~target with no overlap (G-V1 links control)."""
    cb, cl = np.asarray(be.bounding_box()), np.asarray(le.bounding_box())
    v = (cb[:3]+cb[3:])/2-(cl[:3]+cl[3:])/2; v /= np.linalg.norm(v)
    lo, hi = 0., 3.
    for _ in range(30):
        t = (lo+hi)/2; m = le.translate(tuple(t*v))
        if (be ^ m).volume() > 0 or be.min_gap(m, 2.) < target:
            hi = t
        else:
            lo = t
    m = le.translate(tuple(lo*v))
    return be.min_gap(m, 2.), (be ^ m).volume()


def gv1_clear(nm, d, inf, controls=True):
    """tyres >= 0.30 and torque links >= 0.30 or a deliberate union, for the new members of a u9 unit.
    The links test uses the exposed parts (outside the leg cylinder); the full-member value is printed beside it."""
    out = []
    mem = Path(d)/"u9members"
    tyre = mload(Path(d)/"parts"/("%s-charcoal.npz" % nm))
    links = mload(mem/("%s-links.npz" % nm))
    leg = leg_cyl(nm, inf); le = links-leg
    names = [n for n in ("bta", "brace", "stay") if (mem/("%s-%s.npz" % (nm, n))).exists()]
    for n in names:
        m = mload(mem/("%s-%s.npz" % (nm, n)))
        if n == "brace" and "knee" in inf.get("u9", {}):
            k = inf["u9"]["knee"]; m = union([m, md.Manifold.sphere(k["r"], 48).translate(tuple(k["c"]))])
        g = m.min_gap(tyre, 1.0)
        out.append(("%s %s gap to tyres >= 0.30" % (nm, n), round(g, 3), g >= .30))
        be = m-leg
        gl = be.min_gap(le, 1.0); ov = (be ^ le).volume(); gf = m.min_gap(links, 1.0)
        ok = gl >= .30 or ov >= .01
        out.append(("%s %s torque links >= 0.30 or union" % (nm, n), "gap %.3f overlap %.4f (full %.3f)" % (gl, ov, gf), ok))
        if controls and n == "brace" and nm.startswith("BR"):
            gc, oc = near_miss(be, le)
            ctl("G-V1 links near-miss %s %s" % (nm, n), not (gc >= .30 or oc >= .01), "exposed links moved to gap %.3f overlap %.4f" % (gc, oc))
    return out


# ---------------------------------------------------------------- R3-P
def footprint(T):
    t2 = T[:, :, :2]; a = 0.5*np.abs((t2[:, 1, 0]-t2[:, 0, 0])*(t2[:, 2, 1]-t2[:, 0, 1])-(t2[:, 2, 0]-t2[:, 0, 0])*(t2[:, 1, 1]-t2[:, 0, 1]))
    t2 = t2[a > 1e-10]
    polys = sh.polygons(np.concatenate([t2, t2[:, :1]], 1))
    U_ = sh.union_all(sh.buffer(polys, 1e-5)).buffer(-1e-5)
    geoms = list(U_.geoms) if hasattr(U_, "geoms") else [U_]
    g = max(geoms, key=lambda q: q.area)
    return sh.Polygon(g.exterior)


def r3p_unit(nm, d, inf, dz, airT, seat=True):
    h = nm.split("-")[0]
    hg = inf.get("u9_hinge")
    fdz = hg["flange_dz"] if hg else 0.
    t = math.tan(math.radians(hg["beta"])) if hg else 0.
    hy = hg["hinge"] if hg else 99.
    zf = inf["seat_face_body_z"]+dz+fdz; zu = inf["flange_under_body_z"]+dz+fdz
    Wm = mload(Path(d)/"parts"/("%s-white.npz" % nm), dz)
    WT = tris(Wm)
    sp = Path(d)/"u9members"/("%s-seat.npz" % nm)
    if seat and sp.exists():
        poly = footprint(tris(mload(sp, dz))); src = "seat mesh"
    else:
        ST = WT[((WT[:, :, 2] >= zu-.005) & (WT[:, :, 2] <= zf+.005)).all(1)]
        poly = footprint(ST); src = "band"
    inner = poly.buffer(-.005)
    ring = inner.exterior
    so = sh.line_interpolate_point(ring, np.arange(0, ring.length, .02))
    P_out = np.c_[sh.get_x(so), sh.get_y(so)]
    x0, y0, x1, y1 = inner.bounds

    def grid(ph):
        xs = np.arange(math.floor(x0/.05)*.05+ph, x1, .05); ys = np.arange(math.floor(y0/.05)*.05+ph, y1, .05)
        X, Y = np.meshgrid(xs, ys); p = np.c_[X.ravel(), Y.ravel()]
        return p[sh.contains_xy(inner, p[:, 0], p[:, 1])]

    res = {}
    lo, hi = np.r_[np.asarray(poly.bounds[:2])-1, zu-4], np.r_[np.asarray(poly.bounds[2:])+1, zf+6]
    A = UA9.crop(airT, lo, hi)
    UT = UA9.crop(WT, lo, hi)
    for gname, ph in (("A", 0.), ("B", .025)):
        pts = np.vstack([P_out, grid(ph)])
        sh_ = t*np.maximum(np.abs(pts[:, 1])-hy, 0.)
        zul, ztl = zu+sh_, zf+sh_
        skin = np.full(len(pts), np.inf)
        for q, hq in enumerate(UA9.hits(A, pts)):
            zz = [z for z, s in hq if z >= zul[q]-.3]
            if zz:
                skin[q] = zz[0]
        und = np.full(len(pts), np.inf); ins = np.zeros(len(pts), bool); top = np.full(len(pts), np.inf); above = np.zeros(len(pts), bool)
        H = UA9.hits(UT, pts)
        for q, hq in enumerate(H):
            depth = 0; ent = None
            for z, s in hq:
                if z < zul[q]-.02:
                    depth += (1 if s < 0 else -1); continue
                if depth > 0 and ent is None:
                    ins[q] = True; break
                if ent is None and s < 0:
                    ent = z; continue
                if ent is not None and s > 0 and not np.isfinite(top[q]):
                    top[q] = z
            und[q] = ent if ent is not None else np.inf
            above[q] = any(z > ztl[q]+.05 for z, s in hq)
        bore = (skin-ztl) > 1.0
        keep = np.isfinite(und) & ~ins & ~above & ~bore & np.isfinite(skin)
        gap = skin-und
        k = np.argmax(np.where(keep, gap, -9))
        r = dict(max=float(gap[k]), at=pts[k].tolist(), n=int(len(pts)), kept=int(keep.sum()), inside=int(ins.sum()),
                 tenon=int(above.sum()), bore=int(bore.sum()), outline_max=float(np.max(np.where(keep[:len(P_out)], gap[:len(P_out)], -9))))
        if hg:
            sk = keep & (np.abs(pts[:, 1]) >= hy) & np.isfinite(top)
            c = skin-top
            r["top_min"] = float(np.min(np.where(sk, c, 9))); r["top_n"] = int(sk.sum())
            if sk.any():
                r["top_at"] = pts[np.argmin(np.where(sk, c, 9))].tolist()
        res[gname] = r
    res["src"] = src; res["spread"] = abs(res["A"]["max"]-res["B"]["max"]); res["max"] = max(res["A"]["max"], res["B"]["max"])
    res["area"] = poly.area
    return res


# ---------------------------------------------------------------- G-V3
def gv3_unit(nm, d, inf, dz, H=2.5, controls=True):
    out = []
    mem = Path(d)/"u9members"; u9 = inf.get("u9", {})
    for n in ("stay", "brace"):
        if n not in u9 or not (mem/("%s-%s.npz" % (nm, n))).exists():
            continue
        m = mload(mem/("%s-%s.npz" % (nm, n)), dz)
        rec = u9[n]; nn = np.asarray(rec["n"]); Q = np.asarray(rec["Q"])+np.array([0, 0, dz]); dd = np.asarray(rec["d"])
        bb = np.asarray(m.bounding_box()); lo, hi = bb[:3]-np.array([1.5, 1.5, H+1.5]), bb[3:]+1.5
        air = air_crop(lo, hi)
        B = UA9.frame(nn)
        endhs = box((-20, -20, -.30), (20, 20, 40)).transform(np.c_[B, Q])
        endp, rest = m ^ endhs, m-endhs
        g = m.min_gap(air, 1.0); iv = (m ^ air).volume()
        if controls:
            superseded("%s %s end gap in [0.03,0.10]" % (nm, n), round(g, 4), nm, n, False)
        else:
            out.append(("%s %s end gap in [0.03,0.10]" % (nm, n), round(g, 4), .03 <= g <= .10))
        out.append(("%s %s intersection volume == 0" % (nm, n), round(iv, 6), iv <= 1e-9))
        se = sweep_gap(endp, air, (0, 0, -H), cap=.6)[0]
        sr = sweep_gap(rest, air, (0, 0, -H), cap=.6)[0]
        out.append(("%s %s sweep end >= 0.03" % (nm, n), round(se, 4), se >= .03))
        out.append(("%s %s sweep rest >= 0.15" % (nm, n), round(sr, 4), sr >= .15))
        mx = m.translate(tuple(.10*dd)); ivx = (mx ^ air).volume()
        if controls:
            superseded("G-V3 +0.10 extension %s %s (A9: must intersect)" % (nm, n), "intersection %.5f" % ivx, nm, n, True)
        if nm.startswith("N"):
            dr = mload(UA9.G9/"parts"/"N-doors.npz")
            gd = m.min_gap(dr, 1.0)
            out.append(("%s brace gap to N doors >= 0.30" % nm, round(gd, 3), gd >= .30))
    return out


def stay_reverted(nm, inf, dz, airT, H=2.5):
    """u9f: the WR/WL side stay reverted to u8-fb2 (A9 s7 likeness fallback). Returns the own-axis (ruled extension) print
    angle and the as-seated measures of the shipped u8-fb2 member: whole-member min gap, axial end-to-skin distance from
    the capsule tip along the own axis, vertical end-to-skin distance, intersection volume, insertion-sweep minimum."""
    rv = inf["u9_stay_reverted"]
    e0, e1, e2 = (np.asarray(rv[k], float) for k in ("e0", "e1", "e2"))
    if inf["P"][1] < 0:
        e0, e1, e2 = (v*np.array([1., -1., 1.]) for v in (e0, e1, e2))
    d = (e1-e0)/np.linalg.norm(e1-e0)
    ang = angle_print(inf["print_M"], d)
    st = G.rod(tuple(e0), tuple(e2), .425).translate((0, 0, dz))
    bb = np.asarray(st.bounding_box()); air = air_crop(bb[:3]-np.array([1.5, 1.5, H+1.5]), bb[3:]+1.5)
    g = st.min_gap(air, 2.0); iv = (st ^ air).volume()
    tip = e2+.425*d+np.array([0, 0, dz])
    _, ax = UA9.cast(airT, tip[None, :], d)
    top = e2+np.array([0, 0, .425+dz])
    _, vz = UA9.cast(airT, top[None, :], np.array([0., 0., 1.]))
    sw = sweep_gap(st, air, (0, 0, -H), cap=.6)[0]
    cg = md.Manifold.sphere(.001, 8).translate(tuple(e2+np.array([0, 0, dz]))).min_gap(air, 2.0)+.001   # end-cap centre (critic's 0.809 measure)
    return dict(angle=ang, min_gap=g, centre=cg, axial=float(ax[0]), vertical=float(vz[0]), inter=iv, sweep=sw, e2=e2.tolist(), d=d.tolist())


REV = dict(
    bta="ruled Ø0.65 BTA not deposited on the u9 P4 (G-WIDTH: BTA min 0.00, 17-20 samples missing, not connected, islands; u9/gates/gwidth.log) -> A9 s7 revert, u8-fb2 Ø0.75 forward BTA shipped, disclosed",
    bbrace="ruled aft brace flat end meets the deposited P1 belly (G-JOINT BR/BL seat residual -0.063, first contact x 149.38-149.66 = brace end; u9/gates/gjoint-try.log) -> A9 s7 revert, u8-fb2 forward brace + knee shipped, disclosed",
    wbrace="ruled flat-cut end not deposited (G-WIDTH: t 0.98 missing, isolated start L136) and the V3 fallback gap 0.125 also fails (t 0.98 missing, isolated L135; u9/fb/A/gwidth.log) -> A9 s7 revert, u8-fb2 brace shipped, disclosed")


def brace_reverted(nm, inf, dz, airT, H=2.5):
    """u9f: a drag brace reverted to u8-fb2 (W: rod p0 -> e; B: rods r0 -> knee -> end), as-seated: min gap, end-cap-centre gap, intersection, sweep."""
    P, u = np.asarray(inf["P"], float), np.asarray(inf["u"], float)
    if nm.startswith("W"):
        rv = inf["u9_wbrace_reverted"]; p0, e = np.asarray(rv["p0"], float), np.asarray(rv["e"], float)
        if P[1] < 0:
            p0, e = p0*np.array([1., -1., 1.]), e*np.array([1., -1., 1.])
        m = G.rod(tuple(p0), tuple(e), .375)
    else:
        p0 = P+((6.30-P[2])/u[2])*u; K = np.asarray(inf["knee"], float); e = np.asarray(inf["brace_end"], float)
        if P[1] < 0:   # info knee / brace_end are stored R-side
            K, e = K*np.array([1., -1., 1.]), e*np.array([1., -1., 1.])
        m = union([G.rod(tuple(p0), tuple(K), .375), G.rod(tuple(K), tuple(e), .375)])
    m = m.translate((0, 0, dz))
    bb = np.asarray(m.bounding_box()); air = air_crop(bb[:3]-np.array([1.5, 1.5, H+1.5]), bb[3:]+1.5)
    g = m.min_gap(air, 2.0); iv = (m ^ air).volume()
    cg = md.Manifold.sphere(.001, 8).translate(tuple(e+np.array([0, 0, dz]))).min_gap(air, 2.0)+.001
    sw = sweep_gap(m, air, (0, 0, -H), cap=.6)[0]
    return dict(min_gap=g, centre=cg, inter=iv, sweep=sw, end=e.tolist())


def u8_stay(inf, dz):
    e0 = np.array([U.STRUT["WR"][0], 24.9, 7.5]); e2 = np.asarray(inf["stay_end"])
    if inf["P"][1] < 0:
        e0[1] = -e0[1]
    return G.rod(tuple(e0), tuple(e2), .425).translate((0, 0, dz))


# ---------------------------------------------------------------- G-V4
def gv4(nm, d, inf):
    m = mload(Path(d)/"parts"/("%s-white.npz" % nm))
    P, u = np.asarray(inf["P"]), np.asarray(inf["u"]); a = np.array([u[2], 0, -u[0]]); y = np.array([0, 1., 0])
    R = np.c_[a, y, u]; Mi = np.c_[R.T, -R.T@P]
    ml = m.transform(Mi)
    dys, fws = [], []
    for s in np.arange(4.2, 5.2001, .05):
        pts = np.vstack([np.asarray(p) for p in ml.slice(float(s)).to_polygons()] or [np.zeros((0, 2))])
        near = pts[(pts**2).sum(1) <= 1.6**2]
        dys.append(float(near[:, 1].max()-near[:, 1].min()) if len(near) else 0.)
        fz = near[np.abs(near[:, 1]) <= .80]
        fws.append(float((-fz[:, 0]).max()-.75) if len(fz) else -9)
    return min(dys), max(fws), dys


def main():
    ap = argparse.ArgumentParser()
    for k in ("units", "seats", "u8", "u8-seats", "u7", "u7-seats", "beta0", "bx", "lower", "nruled", "out", "a10s2"):
        ap.add_argument("--"+k, default=None)
    a = ap.parse_args()
    if a.a10s2:
        A10S2.update(lines=Path(a.a10s2).read_text().splitlines(), path=a.a10s2)
    S9, S8, S7 = seats(a.seats), seats(a.u8_seats), seats(a.u7_seats)
    I9, I8, I7 = unitinfo(a.units), unitinfo(a.u8), unitinfo(a.u7)
    airT = UA9.air_tris()
    dzof = lambda S, nm: float(S[nm.split("-")[0]])
    rep = {}
    SR = {}
    # G-V1
    print("== G-V1", flush=True)
    for nm in ("WR-stand", "WL-stand", "BR-stand", "BL-stand", "N-stand"):
        if not nm.startswith("N"):
            inf = I9[nm]
            for n, v, ok in gv1_unit(nm, inf, a.units):
                k = "bta" if (" BTA " in n and inf.get("u9_bta_reverted")) else ("bbrace" if (" brace " in n and inf.get("u9_bbrace_reverted")) else None)
                if k:
                    fallback("G-V1", n + " [shipped u8-fb2 member]", v, ("passes" if ok else "fails") + " on the u8-fb2 member; " + REV[k])
                else:
                    row("G-V1", n, v, ok)
            if inf.get("u9_wbrace_reverted"):
                fallback("G-V1", "%s forward drag brace (A9 s3 own-axis extension, flat end)" % nm, "reverted", REV["wbrace"])
        else:
            if "brace" in I9[nm].get("u9", {}):
                ang = angle_print(I9[nm]["print_M"], I9[nm]["u9"]["brace"]["d"])
                row("G-V1", "%s brace print angle <= 44.0" % nm, round(ang, 2), ang <= 44.0)
            else:
                print("  G-V1 %s: drag brace is the u8-fb2 member (V3 fallback revert, see G-V3)" % nm, flush=True)
        for n, v, ok in gv1_clear(nm, a.units, I9[nm]):
            row("G-V1", n, v, ok)
        if I9[nm].get("u9_stay_reverted"):
            sv = stay_reverted(nm, I9[nm], dzof(S9, nm), airT); SR[nm] = sv
            if sv["angle"] > 44.0:
                fallback("G-V1", "%s stay (A9 s3 own-axis extension) print angle <= 44.0" % nm, round(sv["angle"], 2),
                         "own axis fails 44 deg -> stay reverted to u8-fb2 (A9 s7 likeness fallback; re-aim about the root not ruled), disclosed")
            else:
                row("G-V1", "%s stay reverted although the own axis passes 44.0" % nm, round(sv["angle"], 2), False)
    r8 = gv1_unit("BR-stand", I8["BR-stand"], a.u8)
    bad = [n for n, v, ok in r8 if not ok]
    ctl("G-V1 u8-fb2 BR", any("beam_pos" in n for n in bad) and any("centroid" in n for n in bad),
        "; ".join("%s %s" % (n, v) for n, v, ok in r8 if not ok))
    Ib = unitinfo(a.bx)["BR-stand"]
    rb = gv1_unit("BR-stand", Ib, a.bx)
    ctl("G-V1 brace end X 149.80", any(("brace print angle" in n) and not ok for n, v, ok in rb),
        "; ".join("%s %s" % (n, v) for n, v, ok in rb if "brace" in n))
    # R3-P
    print("== R3-P", flush=True)
    rr = {}
    for nm in UNITS:
        r = r3p_unit(nm, a.units, I9[nm], dzof(S9, nm), airT); rr[nm] = r
        print("  R3-P %s %s: A max %.4f at %s (outline %.4f; n %d kept %d inside %d tenon %d bore %d) B max %.4f spread %.4f%s" % (
            nm, r["src"], r["A"]["max"], np.round(r["A"]["at"], 3).tolist(), r["A"]["outline_max"], r["A"]["n"], r["A"]["kept"], r["A"]["inside"],
            r["A"]["tenon"], r["A"]["bore"], r["B"]["max"], r["spread"],
            (" sheared top min %.4f (n %d) at %s" % (r["A"]["top_min"], r["A"]["top_n"], r["A"].get("top_at"))) if "top_min" in r["A"] else ""), flush=True)
        row("R3-P", "%s max(skin - underside) <= 0.60" % nm, round(r["max"], 4), r["max"] <= .60)
        row("R3-P", "%s grid spread <= 0.010" % nm, round(r["spread"], 4), r["spread"] <= .010)
        if "top_min" in r["A"]:
            tm = min(r["A"]["top_min"], r["B"]["top_min"])
            row("R3-P", "%s sheared top >= 0.03 below skin" % nm, round(tm, 4), tm >= .03)
    rep["r3p"] = rr
    c8 = r3p_unit("BR-stand", a.u8, I8["BR-stand"], dzof(S8, "BR-stand"), airT)
    ctl("R3-P u8-fb2 BR", c8["max"] > .60, "max %.4f (%s)" % (c8["max"], c8["src"]))
    c0 = r3p_unit("BR-stand", a.beta0, unitinfo(a.beta0)["BR-stand"], dzof(S9, "BR-stand"), airT)
    ctl("R3-P u9 beta 0", c0["max"] > .60, "max %.4f (%s)" % (c0["max"], c0["src"]))
    if a.lower:
        il = unitinfo(a.lower)["BR-stand"]
        cl = r3p_unit("BR-stand", a.lower, il, dzof(S9, "BR-stand"), airT)
        ctl("R3-P u9 flange lowered %.4f" % il["u9_hinge"]["flange_dz"], cl["max"] > .60, "max %.4f (%s)" % (cl["max"], cl["src"]))
    else:
        ctl("R3-P u9 flange lowered (not built)", False, "pending: needs --lower")
    c7 = r3p_unit("BR-stand", a.u7, I7["BR-stand"], dzof(S7, "BR-stand"), airT)
    ctl("R3-P u7 as-seated BR", c7["max"] > .60, "max %.4f (%s)" % (c7["max"], c7["src"]))
    rep["r3p_ctl"] = dict(u8=c8, beta0=c0, u7=c7, lower=(cl if a.lower else None))
    # G-V3
    print("== G-V3", flush=True)
    for nm in ("WR-stand", "WL-stand", "N-stand", "BR-stand", "BL-stand"):
        for n, v, ok in gv3_unit(nm, a.units, I9[nm], dzof(S9, nm)):
            row("G-V3", n, v, ok)
        if I9[nm].get("u9_nbrace_reverted"):
            if not a.nruled:
                row("G-V3", "%s brace reverted: ruled build evidence" % nm, "missing --nruled", False)
            else:
                Ir = unitinfo(a.nruled)[nm]
                ev = gv3_unit(nm, a.nruled, Ir, dzof(S9, nm), controls=False)
                for n, v, ok in ev:
                    print("  EVIDENCE ruled own-axis %-44s %-12s %s" % (n, v, "PASS" if ok else "FAIL"), flush=True)
                bad = [(n, v) for n, v, ok in ev if not ok]
                if bad:
                    fallback("G-V3", "%s brace (A9 s3 own-axis extension)" % nm, "; ".join("%s %s" % b for b in bad),
                             "member reverted to u8-fb2 (likeness-item fallback), disclosed")
                else:
                    row("G-V3", "%s brace reverted although the ruled build passes" % nm, "revert not needed", False)
        if I9[nm].get("u9_wbrace_reverted") or I9[nm].get("u9_bbrace_reverted"):
            bv = brace_reverted(nm, I9[nm], dzof(S9, nm), airT); rep.setdefault("brace_reverted", {})[nm] = bv
            fallback("G-V3" if nm.startswith("W") else "G-V1", "%s drag brace (u8-fb2, reverted) end gap (as-seated)" % nm,
                     "centre %.4f surface %.4f inter %.6f sweep %.4f" % (bv["centre"], bv["min_gap"], bv["inter"], bv["sweep"]),
                     "disclosed 'drag brace unchanged from u8-fb2, %.3f short of the %s' (end-cap centre; surface gap %.3f)" % (bv["centre"], "wing" if nm.startswith("W") else "belly", bv["min_gap"]))
        if nm in SR:
            sv = SR[nm]
            fallback("G-V3", "%s stay (u8-fb2, reverted) end gap in [0.03,0.10]" % nm,
                     "centre %.4f surface %.4f axial %.4f vertical %.4f" % (sv["centre"], sv["min_gap"], sv["axial"], sv["vertical"]),
                     "not in the band: disclosed 'side stay unchanged from u8-fb2, %.3f short of the wing' (end-cap centre to the nearest airframe, as-seated; surface gap %.3f)" % (sv["centre"], sv["min_gap"]))
            fallback("G-V3", "%s stay (u8-fb2) intersection / sweep (info)" % nm, "inter %.6f sweep %.4f" % (sv["inter"], sv["sweep"]),
                     "shipped u8-fb2 member, reported only")
    rep["stay_reverted"] = SR
    st = u8_stay(I8["WR-stand"], dzof(S8, "WR-stand"))
    bb = np.asarray(st.bounding_box()); air = air_crop(bb[:3]-1.5, bb[3:]+1.5)
    g8 = st.min_gap(air, 2.0)
    ctl("G-V3 u8-fb2 WR stay end gap", not (.03 <= g8 <= .10), "gap %.4f" % g8)
    # G-V4
    print("== G-V4", flush=True)
    dy, fw, dys = gv4("N-stand", a.units, I9["N-stand"])
    row("G-V4", "N white dY at s 4.2-5.2 >= 1.90", round(dy, 4), dy >= 1.90)
    row("G-V4", "N lamp forward of D1.50 >= 0.40", round(fw, 4), fw >= .40)
    dy8, fw8, _ = gv4("N-stand", a.u8, I8["N-stand"])
    ctl("G-V4 u8-fb2 N", not (dy8 >= 1.90 and fw8 >= .40), "dY %.4f lamp %.4f" % (dy8, fw8))
    nf = [r for r in ROWS if not r["ok"]]; nb = [c for c in CTL if not c["failed"]]
    rep.update(rows=ROWS, controls=CTL, fallbacks=FB, superseded=SUP, gate_fail=len(nf), control_bad=len(nb))
    if a.out:
        Path(a.out).write_text(json.dumps(rep, indent=1, default=float))
    print("SUMMARY rows %d fail %d; controls %d bad %d; fallbacks %d (disclosed); superseded by A10 s2 %d (%d rows, %d controls; replacement met %d/%d) -> %s" % (
        len(ROWS), len(nf), len(CTL), len(nb), len(FB), len(SUP), sum(not s["control"] for s in SUP), sum(s["control"] for s in SUP),
        sum(s["ok"] for s in SUP), len(SUP), ("PASS" if not FB else "PASS with fallback") if not nf and not nb else "FAIL"), flush=True)
    sys.exit(0 if not nf and not nb else 1)


if __name__ == "__main__":
    main()
