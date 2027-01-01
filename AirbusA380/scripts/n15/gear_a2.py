"""N15 Amendment 2 deposited readers (N15-lead-final.md A2.1-A2.5), used by paths_gear.py.
A2.1 G-STOP-AIR  merged-tool deposited air between the members of each stop pair (over-travel, hang), every course.
A2.2 G-STRAP / G-EYE wall on the net section (one connected region, enclosed voids <= 0.10, b_net, rays every 2 deg).
A2.3 G-RIM       rim per tool (alloy), dish and hub on the merged-tool deposit (G1 only).
A2.4 G-PIN       first course from the CAD (pin chord >= 0.42 at top - 0.06); every course up to Z 3.50; turning roads
                 count as foot.  G-SWING land exclusion = CAD land dilated 0.25 (set in gates_cad.LAND_DIL).
A2.5 G-IDENT     merged all-tool outline, 0.05 closing on both slices, colour-interface mask 0.25 (never inside the joint
                 zone), joint-zone wall flow |d(E/mm)| <= 0.0004."""
import math
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, Point, LineString, box
from shapely import wkt, affinity
from scipy.spatial import cKDTree
import c30paths as P
import gates_cad as G
from common_a380 import *  # noqa

ZP, PIN_R = 3.50, 0.74
SEAM_CLOSE = 0.10
BEAM_Z0 = 1.66


def polys(g):
    if g is None or g.is_empty: return []
    return [q for q in (g.geoms if hasattr(g, "geoms") else [g]) if q.geom_type == "Polygon"]


def insc(p):
    lo, hi = 0.0, 1.0
    for _ in range(16):
        m = 0.5 * (lo + hi); lo, hi = (m, hi) if not p.buffer(-m).is_empty else (lo, m)
    return 2 * lo


def courses(R, mu):
    z = np.round(R["ztop"], 4)
    return z, np.unique(z[mu])


def merged_course(R, mu, z, zc, T):
    return affinity.translate(P.capsule_union(R, mu & (z == zc)), -T[0], -T[1])


def course_h(R, mu, z, zc):
    return float(np.median(R["h"][mu & (z == zc)]))


# ------------------------------------------------------------------------------------------------ A2.1 G-STOP-AIR
def cad_leg_truck(cad, us):
    leg_al, tr_al = G.split_alloy(cad["alloy"], us)
    leg = leg_al + cad["white"]; truck = tr_al + cad["charcoal"]
    return leg, truck


def stop_air(R, mu, T, cad, meta, need=0.20):
    """per stop pair: deposited (merged-tool) components in the land window; a component overlapping both the CAD leg and the
    CAD truck sections is a weld (air 0); otherwise air = min distance between leg-side and truck-side components."""
    z, cs = courses(R, mu)
    leg, truck = cad_leg_truck(cad, meta["us"])
    out = {}
    for nm in ("over", "hang"):
        land = wkt.loads(meta["land2d"][nm])
        if land.is_empty: out[nm] = dict(air=-1, at=None, n=0); continue
        lb = land.bounds
        win = box(lb[0] - 0.80, -1.90, lb[2] + 0.80, 1.90)
        worst, at, n = 9.9, None, 0
        for zc in cs:
            h = course_h(R, mu, z, zc); zm = zc - 0.5 * h
            if zm < lb[1] - 0.15 or zm > lb[3] + 0.15: continue
            S = merged_course(R, mu, z, zc, T).intersection(win)
            Ls = G.section(leg, zm).intersection(win); Ts = G.section(truck, zm).intersection(win)
            if Ls.is_empty or Ts.is_empty: continue
            n += 1
            lc, tc = [], []
            air = None
            for q in polys(S):
                al, at_ = q.intersection(Ls).area, q.intersection(Ts).area
                if al > 2e-3 and at_ > 2e-3: air = 0.0; break
                (lc if al >= at_ else tc).append(q)
            if air is None:
                air = min((a.distance(b) for a in lc for b in tc), default=9.9)
            if air < worst: worst, at = air, zc
        out[nm] = dict(air=worst, at=at, n=n)
    ok = all(v["n"] > 0 and v["air"] >= need for v in out.values())
    return ok, out


# ------------------------------------------------------------------------------------------------ A2.2 net section
def strap_net(R, mu, T, meta, M, ctl_course_edit=None):
    """per course in the strap zone (block 1.30 x 1.16 under the bore, CAD); ctl_course_edit(zc, S) -> S for controls"""
    z, cs = courses(R, mu)
    zbb = ZP - meta["bore"] / 2
    blk = box(-0.65, -0.58, 0.65, 0.58); zone = blk.buffer(0.05, join_style=2)
    slot = box(-2.30, -0.95, 2.30, 0.95)
    rows = []
    for zc in cs:
        h = course_h(R, mu, z, zc); zm = zc - 0.5 * h        # slice plane (0.12: top - 0.06; F1 fallback 2, 0.16: top - 0.08)
        if zm <= BEAM_Z0 - 0.06 or zm >= zbb: continue
        S = merged_course(R, mu, z, zc, T).intersection(slot)
        if ctl_course_edit: S = ctl_course_edit(zc, S)
        comp = [q for q in polys(S) if q.intersects(Point(0, 0))]
        reg = S.intersection(zone)
        conn = len(polys(reg)) == 1
        if not comp:
            rows.append(dict(z=zc, ok=False, why="no deposit at the strap centre", b=0.0)); continue
        c = comp[0]
        cont = Polygon(c.exterior).buffer(1e-6).contains(blk)
        voids = [Polygon(r_) for r_ in c.interiors if Polygon(r_).intersects(zone)]
        vmax = max((insc(v) for v in voids), default=0.0)
        b = min(c.intersection(LineString([(u, -2), (u, 2)])).length for u in np.arange(-0.65, 0.65 + 1e-9, 0.02))
        ok = conn and cont and vmax <= 0.10 and b >= 1.16
        rows.append(dict(z=zc, ok=ok, b=b, conn=conn, cont=cont, vmax=vmax, nv=len(voids),
                         why="" if ok else "conn %s contained %s void %.3f b_net %.3f" % (conn, cont, vmax, b)))
    best, cur = [], []
    for r_ in rows:
        cur = cur + [r_] if r_["ok"] else []
        if len(cur) > len(best): best = list(cur)
    hc = float(np.median(R["h"][mu & (z > 1.0) & (z < 3.0)]))          # process course height (0.12, or 0.16 under F1 fallback 2)
    need = 6 if hc < 0.14 else 4                                       # F1: 6 x 0.12 = 0.72; fallback 2: >= 4 x 0.16 = 0.64
    n = len(best); bmin = min((r_["b"] for r_ in best), default=0.0); hh = round(hc, 3) * n
    sig = 6 * M / (bmin * hh * hh) if n and bmin > 0 else math.inf
    ok = n >= need and bmin >= 1.16 and sig < 15.0
    bad = [r_ for r_ in rows if not r_["ok"]]
    t = "net section (%.2f courses): %d contiguous courses (>=%d) z %s..%s of %d strap courses, b_net min %.3f (>=1.16), sigma %.2f MPa at M %.3f (<15); voids max %.3f (<=0.10)%s" % (
        hc, n, need, best[0]["z"] if best else None, best[-1]["z"] if best else None, len(rows), bmin, sig, M, max((r_.get("vmax", 0) for r_ in rows), default=0),
        ("; failing courses " + "; ".join("z %.2f %s" % (r_["z"], r_["why"]) for r_ in bad[:4])) if bad else "")
    return ok, dict(courses=n, b=bmin, h=hh, sig=sig), t


def eye_net(sol, meta, vs=(0.0, 0.30, -0.30, 0.58, -0.58), cap=1.5, step=2.0):
    """rays every 2 deg from the pin axis in the (u, z) section at each free-face band v; net material from the bore surface
    outward through enclosed voids, capped at 1.5; the bore is a closed ring (a hole of the eye polygon holding the pin)"""
    allm = sol["white"] + sol["alloy"] + sol["charcoal"]
    bore = meta["bore"]; pc = Point(0, ZP)
    worst, at, ring, vmax = 9.9, None, [], 0.0
    for v in vs:
        sv = reg_section(lambda vv: section_v(allm, vv), v, meta).intersection(box(-3.0, 0.0, 3.0, 8.0))   # A3.2 registration
        eye = None
        for q in polys(sv):
            for r_ in q.interiors:
                if Polygon(r_).contains(pc): eye = (q, Polygon(r_))
        if eye is None: ring.append(False); worst, at = 0.0, (v, None); continue
        ring.append(True)
        E, B = eye
        oth = [Polygon(r_) for r_ in E.interiors if not Polygon(r_).equals(B) and Polygon(r_).distance(pc) <= bore / 2 + 1.2]
        vmax = max([vmax] + [insc(o) for o in oth])
        ext = Polygon(E.exterior)
        for a in np.arange(0.0, 360.0, step):
            d = (math.cos(math.radians(a)), math.sin(math.radians(a)))
            seg = LineString([(0, ZP), (d[0] * (bore / 2 + cap + 0.6), ZP + d[1] * (bore / 2 + cap + 0.6))])
            pieces = sorted([(Point(0, ZP).distance(Point(g.coords[0])), Point(0, ZP).distance(Point(g.coords[-1]))) for g in
                             (seg.intersection(E).geoms if hasattr(seg.intersection(E), "geoms") else [seg.intersection(E)]) if g.length > 1e-6])
            pieces = [tuple(sorted(p_)) for p_ in pieces]
            if not pieces: net = 0.0
            else:
                net = 0.0; r0 = pieces[0][0]; prev = None
                for p0, p1 in pieces:
                    if prev is not None:
                        mid = 0.5 * (prev + p0)
                        if not ext.contains(Point(d[0] * mid, ZP + d[1] * mid)): break
                    net += min(p1, r0 + cap) - p0 if p0 < r0 + cap else 0.0
                    prev = p1
                    if p1 >= r0 + cap: break
            if net < worst: worst, at = net, (v, a)
    ok = all(ring) and worst >= 0.45 and vmax <= 0.10
    return ok, worst, "eye wall net min %.3f at v %s ray %s deg (>=0.45, rays every %.0f deg, capped %.1f), closed bore ring %s, enclosed voids max %.3f (<=0.10)" % (
        worst, None if at is None else at[0], None if at is None else at[1], step, cap, ring, vmax)


# ------------------------------------------------------------------------------------------------ A2.3 G-RIM (merged)
def rim_merged(sol, rims, nose=False):
    al = sol["alloy"]; mg = sol["alloy"] + sol["charcoal"] + sol["white"]
    want = 2.75 if nose else 2.90
    nok, det = 0, []
    for rm in rims:
        u, v, vo = rm["u"], rm["v"], rm["vo"]; s = 1 if vo > v else -1
        zc = ZP if not nose else 3.175
        win = Point(u, zc).buffer(2.2)
        a = section_v(al, vo - s * 0.50).intersection(win).area; dia = 2 * math.sqrt(a / math.pi)   # rim: per tool (colour edge)
        rc = Point(u, zc).buffer(max(dia / 2 - 0.02, 0.1), 64)
        full = rc.area
        depth = None
        for dd in np.arange(0.02, 0.70, 0.005):
            if section_v(mg, vo - s * dd).intersection(rc).area > 0.95 * full: depth = dd - 0.0025; break
        hub = section_v(mg, vo - s * 0.10).intersection(rc); hd = 2 * math.sqrt(hub.area / math.pi) if hub.area > 0 else 0
        ann = (dia - hd) / 2 if depth else 0
        ok = abs(dia - want) <= 0.05 and depth is not None and 0.30 <= depth <= 0.35 and ann >= 0.45 and abs(hd - 1.05) <= 0.05
        nok += ok
        det.append(dict(u=u, v=v, rim=dia, dish=depth, ann=ann, hub=hd, ok=ok))
    t = "%d/%d (rim per tool %.2f+-0.05; dish 0.30-0.35, hub 1.05+-0.05 on the merged deposit; annulus >=0.45); " % (nok, len(rims), want) + "; ".join(
        "u%.2f v%.2f: rim %.3f dish %s annulus %.3f hub %.3f %s" % (d["u"], d["v"], d["rim"], G.fmt(d["dish"]), d["ann"], d["hub"], "ok" if d["ok"] else "FAIL") for d in det)
    return nok == len(rims), det, t


# ------------------------------------------------------------------------------------------------ A2.4 G-PIN
def pin_first_course(tops=None, h=0.12):
    """lowest course whose pin chord at its slice plane (top - h/2) is >= 0.42 (A2.4); tops default to the 0.12 grid"""
    for zt in (G.LAYER_TOPS if tops is None else tops):
        zs = zt - 0.5 * h; dz = ZP - zs
        if dz <= 0: break
        if dz < PIN_R and 2 * math.sqrt(PIN_R ** 2 - dz ** 2) >= 0.42: return round(zt, 4)
    return None


def _chains(R, idx):
    """connected polylines: consecutive file-order roads whose end meets the next start within 0.01"""
    out, cur = [], []
    for i in idx:
        if cur and (i == cur[-1] + 1) and math.hypot(R["x0"][i] - R["x1"][cur[-1]], R["y0"][i] - R["y1"][cur[-1]]) <= 0.01: cur.append(i)
        else:
            if cur: out.append(cur)
            cur = [i]
    if cur: out.append(cur)
    return out


def _chain_pts(R, ch, T, step=0.005):
    P_, W = [], []
    for j in ch:
        a = np.array([R["x0"][j] - T[0], R["y0"][j] - T[1]]); b = np.array([R["x1"][j] - T[0], R["y1"][j] - T[1]])
        n = max(2, int(math.ceil(np.linalg.norm(b - a) / step)) + 1)
        P_.append(a + np.linspace(0, 1, n)[:-1, None] * (b - a)); W.append(np.full(n - 1, R["w"][j]))
    j = ch[-1]; P_.append(np.array([[R["x1"][j] - T[0], R["y1"][j] - T[1]]])); W.append(np.array([R["w"][j]]))
    pts = np.vstack(P_); w = np.concatenate(W)
    # N15 run4 reader fix (disclosed): a loop the slicer ends short of its start by the seam gap (measured 0.059 on PJ BR
    # z 3.08) is still one closed loop; the beads overlap across a gap <= SEAM_CLOSE (0.10, the A2.2 void scale). A real
    # break (control: 0.20) stays open.
    gap = float(np.hypot(*(pts[0] - pts[-1])))
    closed = gap <= 0.01 or (gap <= SEAM_CLOSE and len(pts) * step > 1.0)
    return pts, w, closed


def pin_net(R, mu, T, mono, drop_roads=None):
    """A2.4 G-PIN on connected chains: a crossing is a contiguous chain run inside the slot (|u| <= 0.74, |v| < 1.04)
    entering from one cheek (v <= -1.04) and leaving into the other (v >= +1.04); a road that turns into the cheek counts
    as foot. Foot per end = longest contiguous run with >= 0.030 bite into the course below, walking outward along the
    chain while it stays in the cheek band (|v| >= 1.04)."""
    z, cs = courses(R, mu)
    hc = float(np.median(R["h"][mu & (z > 1.0) & (z < 3.0)]))
    z1 = pin_first_course([float(c) for c in cs], hc)
    zprev = round(z1 - hc, 4)
    tool_ok = (np.ones_like(R["tool"], bool) if mono else (R["tool"] == 2))
    want = [float(c) for c in cs if z1 - 1e-6 <= c <= ZP + 1e-6]
    extra = zprev if zprev in cs else None
    rows = []
    for zc in ([extra] if extra is not None else []) + want:
        sel = mu & tool_ok & (z == zc)
        if drop_roads is not None:
            sel = sel.copy(); sel[np.asarray(list(drop_roads), int)] = False
        idx = np.where(sel)[0]
        ci = np.where(cs == zc)[0]
        back = P.capsule_union(R, mu & (z == cs[ci[0] - 1])) if len(ci) and ci[0] > 0 else None
        if back is not None:
            back = sh.affinity.translate(back, -T[0], -T[1]) if False else back
        n, feet = 0, {1: [0.0], -1: [0.0]}
        for ch in _chains(R, idx):
            pts, w, closed = _chain_pts(R, ch, T)
            N = len(pts)
            ins = (np.abs(pts[:, 0]) <= 0.74) & (np.abs(pts[:, 1]) < 1.04)
            if not ins.any(): continue
            # contiguous inside runs (with wrap for closed chains)
            k = 0
            runs = []
            while k < N:
                if ins[k]:
                    s0 = k
                    while k < N and ins[k]: k += 1
                    runs.append((s0, k - 1))
                else: k += 1
            if closed and len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == N - 1:
                runs = [(runs[-1][0], runs[0][1] + N)] + runs[1:-1]
            for r0, r1 in runs:
                pb, pa = pts[(r0 - 1) % N], pts[(r1 + 1) % N]
                if not closed and (r0 == 0 or r1 >= N - 1): continue
                if not (pb[1] * pa[1] < 0 and abs(pb[1]) >= 1.04 - 0.01 and abs(pa[1]) >= 1.04 - 0.01): continue
                n += 1
                for start, dirn in ((r0 - 1, -1), (r1 + 1, 1)):
                    side = 1 if pts[start % N][1] > 0 else -1
                    walk = []
                    kk = start
                    for _ in range(N):
                        if not closed and (kk < 0 or kk >= N): break
                        q = pts[kk % N]
                        if q[1] * side < 1.04 - 0.01: break
                        walk.append(kk % N); kk += dirn
                    if back is None or len(walk) < 2: feet[side].append(0.0); continue
                    wp = pts[walk] + np.asarray(T[:2])
                    okv = np.asarray(sh.distance(back, sh.points(wp))) <= w[walk] / 2 - 0.030 + 1e-9
                    best = run = 0.0
                    st = 0.005
                    for f in okv:
                        run = run + st if f else 0.0; best = max(best, run)
                    feet[side].append(best)
        if zc == extra and not n: continue
        # per pin end (F1: "each pin end bites >= 0.030 ... contiguous >= 0.40"): best connected foot on that end
        rows.append(dict(z=zc, n=n, foot=min(max(feet[1]), max(feet[-1]))))
    ok = bool(rows) and all(r_["n"] > 0 and r_["foot"] >= 0.40 for r_ in rows) and rows[0]["z"] <= z1
    return ok, rows, z1


def foot_len(R, i, side, back, T, same):
    """contiguous length with >= 0.030 bite on the end |v| >= 1.04 of road i on this side, continued through connected
    neighbouring roads of the same course (a road that turns into the cheek counts as foot)"""
    def pts_of(j, rev=False):
        a = np.array([R["x0"][j], R["y0"][j]]); b = np.array([R["x1"][j], R["y1"][j]])
        if rev: a, b = b, a
        n = int(math.ceil(np.linalg.norm(b - a) / 0.005)) + 1
        return a + np.linspace(0, 1, n)[:, None] * (b - a), R["w"][j]
    a = np.array([R["x0"][i], R["y0"][i]]); b = np.array([R["x1"][i], R["y1"][i]])
    # orient the crossing road so it runs toward this side's end
    toward_end_is_b = (b[1] - T[1]) * side > (a[1] - T[1]) * side
    pts, w = pts_of(i, rev=not toward_end_is_b)
    keep = (pts[:, 1] - T[1]) * side >= 1.04
    chain = [(pts[keep], w)]
    end = pts[-1]
    # follow connected neighbours away from the slot (file order: i+1 if toward the end is b, else i-1)
    j = i + 1 if toward_end_is_b else i - 1
    for _ in range(4):
        if j < 0 or j >= len(R["x0"]) or not same[j]: break
        s0 = np.array([R["x0"][j], R["y0"][j]]); s1 = np.array([R["x1"][j], R["y1"][j]])
        if toward_end_is_b and np.hypot(*(s0 - end)) <= 0.01: p_, w_ = pts_of(j)
        elif (not toward_end_is_b) and np.hypot(*(s1 - end)) <= 0.01: p_, w_ = pts_of(j, rev=True)
        else: break
        chain.append((p_, w_)); end = p_[-1]; j = j + 1 if toward_end_is_b else j - 1
    best = run = 0.0
    for p_, w_ in chain:
        if len(p_) < 2: continue
        okv = np.asarray(sh.distance(back, sh.points(p_))) <= w_ / 2 - 0.030 + 1e-9
        st = np.linalg.norm(p_[-1] - p_[0]) / (len(p_) - 1)
        for f in okv:
            run = run + st if f else 0.0; best = max(best, run)
    return best


# ------------------------------------------------------------------------------------------------ A2.5 G-IDENT
WALLS = ("Outer wall", "Inner wall")


JZ_V = 1.60      # A4.3 C3: joint zone |v| <= 1.60 (pin roots end at 1.55, + 0.05); the cheek band 1.60-1.82 is outside zone


def joint_zone(meta, kind):
    if kind == "N": return None
    su0, su1 = meta["stock"]
    jz = box(-3.70, -JZ_V, 2.50, JZ_V)
    # the stock-separation box (z <= 1.52) keeps its |v| <= 1.92 (not narrowed: more joint zone is the stricter reading)
    return jz, box(su0 - 0.1, -1.92, su1 + 0.1, 1.92), 7.20, 1.52


def in_jz(JZ, zc, geom):
    if JZ is None: return sh.Polygon()
    jz, st, ztop, stz = JZ
    g = sh.Polygon()
    if zc <= ztop: g = jz
    if zc <= stz: g = g.union(st)
    return g


def colour_interfaces(cad, zm, extra=None, secs=None):
    secs = dict(secs) if secs is not None else {c: G.section(m, zm) for c, m in cad.items()}
    if extra: secs.update(extra(zm))
    lines = []
    ks = [k for k in secs if not secs[k].is_empty]
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            x = secs[a].boundary.intersection(secs[b].buffer(0.01))
            if not x.is_empty: lines.append(x)
            x = secs[a].intersection(secs[b])
            if x.area > 1e-6: lines.append(x)
    return sh.union_all(lines) if lines else sh.GeometryCollection()


def close05(g): return g.buffer(0.05, quad_segs=8).buffer(-0.05, quad_segs=8)


# ---------------------------------------------------------------- Amendment 4 (A4.3) G-IDENT datums
DA_CLOSE = 0.50       # designed air = enclosed CAD air + CAD air narrower than 1.00 (closing radius 0.50) of the all-colour union
DA_TOUCH = 0.10       # C1.1: an enclosed deposit air piece touching designed air dilated 0.10 is designed air (never filled)
VM_NEAR = 0.30        # C1.2: void match for pieces within 0.30 of designed air (its bearing / stop faces) or the strap block
VM_C, VM_D, VM_FREE, VM_MIN = 0.15, 0.05, 0.10, 0.05
DEEP_WALL = 0.40      # C2: deposited wall from a deep void to every surface, both slices
FLOW_P99, FLOW_RATIO, FLOW_ROAD = 0.0004, 0.010, 0.30
HUB_SLIVER, HUB_MASK = 0.60, 0.25   # C5: hub tangent sliver courses (CAD chord < 0.60), mask within 0.25 of the boss edge
STRAP_BLK = box(-0.65, -0.58, 0.65, 0.58)


def _holes(g, amin=1e-6):
    return [Polygon(r) for p in polys(g) for r in p.interiors if Polygon(r).area > amin]


def _fill(g):
    ps = [Polygon(p.exterior) for p in polys(g)]
    return sh.union_all(ps) if ps else sh.Polygon()


def insc_pl(h):
    from shapely.ops import polylabel
    try:
        c = polylabel(h, 0.001); return 2 * h.exterior.distance(c)
    except Exception:
        return insc(h)


def hub_info(build, name):
    """CAD hub boss (A2.3) of a unit: radius, axle print Z, dish depth (from the candidate's build arguments)"""
    a = build["args"]; meta = build["units"][name]
    if name == "N":
        return dict(r=0.525 + a["hub_dn"] / 2, zax=meta["axle"][2] + a["drop"], dish=0.32 + a["dish_dn"])
    return dict(r=0.525 + a["hub_dm"] / 2, zax=ZP, dish=0.32 + a["dish_dm"])


def hub_mask(meta, hub, zm):
    """C5: on a hub's tangent sliver plane (CAD chord 0 < c < 0.60) the boss section rectangle (u +-c/2, dish floor..face)
    dilated 0.25; else empty"""
    if hub is None: return sh.Polygon(), []
    out, cs = [], []
    dz = zm - hub["zax"]
    if abs(dz) >= hub["r"]: return sh.Polygon(), []
    c = 2 * math.sqrt(hub["r"] ** 2 - dz ** 2)
    if c >= HUB_SLIVER: return sh.Polygon(), []
    for rm in meta["rims"]:
        vo = rm["vo"]; s = 1.0 if vo > 0 else -1.0; vf = vo - s * hub["dish"]
        out.append(box(rm["u"] - c / 2, min(vf, vo), rm["u"] + c / 2, max(vf, vo)).buffer(HUB_MASK, quad_segs=8))
        cs.append(round(c, 3))
    return sh.union_all(out), cs


def designed_air(secs):
    """CAD designed air of a course plane: the enclosed air of the all-colour union U plus the air narrower than 1.00 next
    to U (close(U, 0.50) - U): bore/pin gap, axial gaps, slot, stock separation, land sweep clearances"""
    gs = [g for g in secs.values() if g is not None and not g.is_empty]
    if not gs: return sh.Polygon()
    U = sh.union_all(gs).buffer(0)
    C = U.buffer(DA_CLOSE, quad_segs=8).buffer(-DA_CLOSE, quad_segs=8)
    hs = _holes(U)
    D = C.difference(U)
    if hs: D = D.union(sh.union_all(hs))
    return D.buffer(0)


def ident_net(RA, RB, ka, kb, TA, TB, cad, meta, kind, flow_scale=1.0, extra_iface=None, objA=None, objB=None, hub=None,
              plantA=None, plantB=None):
    """A4.3 G-IDENT (N15-lead-final.md Amendment 4): PJ-A15 proves G1's joint.
    C1.1 outline H: in both slices every enclosed air piece not touching CAD designed air dilated 0.10 is filled before the
         0.05 closing; designed air is never filled.
    C1.2 void match (joint zone): every enclosed piece with insc >= 0.05 within 0.30 of designed air or the strap block
         matches a piece of the other slice (centroid <= 0.15, course +-1, |d insc| <= 0.05); unmatched only if insc <= 0.10.
    C2   deep voids (joint zone, > 0.30 from designed air and the strap block): deposited wall to every surface >= 0.40, both.
    C3   joint zone |v| <= 1.60; the colour-interface mask area inside it must be 0.
    C4   flow over joint-zone wall samples matched within 0.050: p99 |d(E/mm)| <= 0.0004; mean ratio PJ/G1 1.000 +- 0.010; no
         matched G1 wall road >= 0.30 long with mean |d(E/mm)| > 0.0004 (shorter roads INFO).
    C5   outside the zone: G1 enclosed voids touching the colour interface dilated 0.25 are filled (one tool has no seam);
         the 0.25 colour-interface mask; within 0.25 of the hub boss edge on the hub's tangent sliver courses only.
    H <= 0.050 everywhere else. plantA/plantB(zc, poly)->poly edit a raw course (controls)."""
    oa = objA if objA is not None else [i for i, n in RA["names"].items() if n == "assemble_%d" % ka][0]
    ob = objB if objB is not None else [i for i, n in RB["names"].items() if n == "assemble_%d" % kb][0]
    za, zb = np.round(RA["ztop"], 4), np.round(RB["ztop"], 4)
    ma = RA["model"] & (RA["obj"] == oa); mb = RB["model"] & (RB["obj"] == ob)
    JZ = joint_zone(meta, kind)
    zbb = ZP - meta["bore"] / 2 if "bore" in meta else -1.0
    H_jz, H_out, mask_jz, worst_before = [], [], 0.0, []
    pieces = {"G1": [], "PJ": []}; deep = []; c5 = []; hubc = {}; missing = []
    cs_all = [float(c) for c in np.unique(za[ma])]
    for ci, zc in enumerate(cs_all):
        A0 = affinity.translate(P.capsule_union(RA, ma & (za == zc)), -TA[0], -TA[1])
        B0 = affinity.translate(P.capsule_union(RB, mb & (zb == zc)), -TB[0], -TB[1])
        if plantA is not None: A0 = plantA(zc, A0)
        if plantB is not None: B0 = plantB(zc, B0)
        if A0.is_empty or B0.is_empty:
            missing.append(zc); continue
        worst_before.append((float(sh.hausdorff_distance(A0.boundary, B0.boundary, densify=0.1)), zc))
        zm = zc - 0.06
        secs = {c: G.section(m, zm) for c, m in cad.items()}
        DA = designed_air(secs); DAb = DA.buffer(DA_TOUCH, quad_segs=8) if not DA.is_empty else DA
        NB = DA
        if BEAM_Z0 - 0.06 < zm < zbb: NB = NB.union(STRAP_BLK) if not NB.is_empty else STRAP_BLK
        I = colour_interfaces(cad, zm, extra_iface, secs=secs)
        Mk = I.buffer(0.25) if not I.is_empty else sh.Polygon()
        HM, hc = hub_mask(meta, hub, zm)
        if hc: hubc[zc] = hc[0]
        J = in_jz(JZ, zc, None)
        Mall = Mk.union(HM) if not HM.is_empty else Mk
        if not Mall.is_empty and not J.is_empty: mask_jz = max(mask_jz, Mall.intersection(J).area)
        outl = {}
        for side, X0 in (("G1", A0), ("PJ", B0)):
            keep = []
            for h in _holes(X0):
                touch = (not DAb.is_empty) and h.intersects(DAb)
                inj = (not J.is_empty) and h.intersects(J)
                seam = side == "G1" and not inj and (not Mk.is_empty) and h.boundary.intersects(Mk)
                if side == "G1" and not inj and h.area > 1e-3 and (seam or not touch):
                    ins_ = insc_pl(h)
                    if ins_ >= VM_MIN:
                        c = h.centroid
                        c5.append((round(ins_, 3), zc, round(c.x, 3), round(c.y, 3), None if I.is_empty else round(float(h.distance(I)), 3), "C5-seam" if seam else "C1.1"))
                if touch and not seam: keep.append(h)
                if inj:
                    c = h.centroid
                    pieces[side].append(dict(ci=ci, z=zc, c=(c.x, c.y), insc=insc_pl(h), near=(NB.is_empty is False) and h.distance(NB) <= VM_NEAR,
                                             da=touch, poly=h))
            F = _fill(X0)
            Xf = F.difference(sh.union_all(keep)) if keep else F
            outl[side] = (close05(Xf), Xf)
        # C2 deep voids: wall to every surface of the outline (exterior and designed air) on this slice
        for side in ("G1", "PJ"):
            Xf = outl[side][1]
            for p in pieces[side]:
                if p["ci"] != ci or p["near"] or p["insc"] < VM_MIN: continue
                wall = float(p["poly"].distance(Xf.boundary))
                deep.append(dict(side=side, z=zc, insc=round(p["insc"], 3), wall=round(wall, 3), c=(round(p["c"][0], 3), round(p["c"][1], 3)), ok=wall >= DEEP_WALL - 1e-9))
        A, B = outl["G1"][0], outl["PJ"][0]
        for X, Y, side in ((A, B, "G1"), (B, A, "PJ")):
            pts = sh.get_coordinates(sh.segmentize(X.boundary, 0.02))
            if not len(pts): continue
            pp = sh.points(pts)
            keepm = ~np.asarray(sh.contains(Mall, pp)) if not Mall.is_empty else np.ones(len(pts), bool)
            inj = np.asarray(sh.contains(J, pp)) if not J.is_empty else np.zeros(len(pts), bool)
            d = np.asarray(sh.distance(Y.boundary, pp))
            for sel, lst, zone in ((inj, H_jz, "joint"), (keepm & ~inj, H_out, "outside")):
                if sel.any():
                    k = int(np.argmax(np.where(sel, d, -1)))
                    lst.append((float(d[k]), zc, side, (round(float(pts[k][0]), 3), round(float(pts[k][1]), 3)), zone))
    H_jz.sort(key=lambda t: -t[0]); H_out.sort(key=lambda t: -t[0]); worst_before.sort(key=lambda t: -t[0])
    hj = H_jz[0][0] if H_jz else 0.0; ho = H_out[0][0] if H_out else 0.0
    # C1.2 void match (both directions)
    vm_bad, vm_n, vm_free, vm_worst = [], 0, [], 0.0
    for s, o in (("G1", "PJ"), ("PJ", "G1")):
        oth = pieces[o]
        for p in pieces[s]:
            if not p["near"] or p["insc"] < VM_MIN: continue
            vm_n += 1
            cands = [q for q in oth if abs(q["ci"] - p["ci"]) <= 1 and math.hypot(q["c"][0] - p["c"][0], q["c"][1] - p["c"][1]) <= VM_C]
            best = min((abs(q["insc"] - p["insc"]) for q in cands), default=None)
            if best is not None and best <= VM_D + 1e-9:
                vm_worst = max(vm_worst, best); continue
            rec = (s, p["z"], round(p["insc"], 3), (round(p["c"][0], 3), round(p["c"][1], 3)), None if best is None else round(best, 3), "DA" if p["da"] else "")
            (vm_free if p["insc"] <= VM_FREE + 1e-9 else vm_bad).append(rec)
    deep_bad = [d for d in deep if not d["ok"]]
    # C4 flow: joint-zone wall samples (every 0.10 along G1 wall roads) matched to the nearest PJ wall road within 0.050
    wa = P.feat_mask(RA, WALLS) & ma; wb = P.feat_mask(RB, WALLS) & mb
    LA = np.hypot(RA["x1"] - RA["x0"], RA["y1"] - RA["y0"]); LB = np.hypot(RB["x1"] - RB["x0"], RB["y1"] - RB["y0"])
    DE, EA, EB, roads = [], [], [], []
    dmax, where = 0.0, None
    for zc in np.unique(za[wa]):
        J = in_jz(JZ, zc, None)
        if J.is_empty: continue
        ia = np.where(wa & (za == zc) & (LA > 0.05))[0]; ib = np.where(wb & (zb == zc) & (LB > 0.05))[0]
        if not len(ia) or not len(ib): continue
        segs = sh.linestrings(np.stack([np.c_[RB["x0"][ib] - TB[0], RB["y0"][ib] - TB[1]], np.c_[RB["x1"][ib] - TB[0], RB["y1"][ib] - TB[1]]], 1))
        tree = sh.STRtree(segs)
        epb = RB["E"][ib] / LB[ib] * flow_scale
        for i in ia:
            a = np.array([RA["x0"][i] - TA[0], RA["y0"][i] - TA[1]]); b = np.array([RA["x1"][i] - TA[0], RA["y1"][i] - TA[1]])
            n = max(1, int(LA[i] / 0.10))
            s = (np.arange(n) + 0.5) / n
            pts = a + s[:, None] * (b - a)
            inside = np.asarray(sh.contains(J, sh.points(pts)))
            if not inside.any(): continue
            jj, dd = tree.query_nearest(sh.points(pts[inside]), return_distance=True, all_matches=False)
            okm = dd <= 0.050
            if not okm.any(): continue
            epa = RA["E"][i] / LA[i]
            eb = epb[jj[1][okm]]; de = np.abs(epa - eb)
            DE.append(de); EA.append(np.full(len(de), epa)); EB.append(eb)
            roads.append((float(de.mean()), float(LA[i]), float(zc), tuple(float(x) for x in np.round(0.5 * (a + b), 3)), int(len(de)),
                          round(float(RA["w"][i]), 3), round(float(np.mean(RB["w"][ib][jj[1][okm]])), 3)))
            k = int(np.argmax(de))
            if de[k] > dmax: dmax, where = float(de[k]), (float(zc), tuple(float(x) for x in np.round(pts[inside][okm][k], 3)))
    nmatch = int(sum(len(x) for x in DE))
    if nmatch:
        DEc = np.concatenate(DE); p99 = float(np.percentile(DEc, 99)); ratio = float(np.concatenate(EB).mean() / np.concatenate(EA).mean())
    else:
        p99, ratio = 0.0, 1.0
    long_bad = sorted([r for r in roads if r[1] >= FLOW_ROAD - 1e-9 and r[0] > FLOW_P99], key=lambda r: -r[0])
    short_over = sorted([r for r in roads if r[1] < FLOW_ROAD - 1e-9 and r[0] > FLOW_P99], key=lambda r: -r[0])
    flow_ok = (JZ is None) or (nmatch > 0 and p99 <= FLOW_P99 and abs(ratio - 1.0) <= FLOW_RATIO + 1e-12 and not long_bad)
    ok = hj <= 0.050 and ho <= 0.050 and mask_jz == 0.0 and not vm_bad and not deep_bad and flow_ok and not missing
    c5.sort(key=lambda t: -t[0])
    det = dict(H=max(hj, ho), H_jz=hj, H_out=ho, mask_jz=mask_jz, dE=dmax, p99=p99, ratio=ratio, n=nmatch, long_bad=long_bad[:5], n_long_bad=len(long_bad), long_bad_all=long_bad,
               short_over=len(short_over), vm_n=vm_n, vm_bad=vm_bad, vm_free=vm_free, vm_worst=vm_worst, deep=deep, deep_bad=deep_bad,
               c5=c5[:12], hub_courses=hubc, missing=missing)
    fmt = lambda L: [(round(w[0], 3), w[1], w[2], w[3]) for w in L[:3]]
    t = ("H joint zone %.3f (<=0.050) worst %s; H outside %.3f (<=0.050) worst %s; designed air never filled, other enclosed air filled "
         "before the 0.05 closing (both); JZ |v|<=%.2f mask area %.4f (must be 0); void match: %d pieces (insc>=0.05 within 0.30 of designed air/strap), "
         "failing %d %s, unmatched <=0.10 allowed %d %s, worst matched |d insc| %.3f; deep voids %d, wall min %s (>=0.40) %s; flow over %d matched samples: "
         "p99 %.5f (<=0.0004), mean ratio PJ/G1 %.4f (1+-0.010), roads >=0.30 over 0.0004: %d %s, max %.5f at %s, short roads over (INFO) %d; "
         "G1 enclosed voids (insc>=0.05) filled outside the zone [insc, z, u, v, distance to the colour interface, C5-seam or C1.1]: %d, largest %s; hub sliver masks on courses %s; %s worst before (raw) %s") % (
        hj, fmt(H_jz), ho, fmt(H_out), JZ_V, mask_jz, vm_n, len(vm_bad), vm_bad[:4], len(vm_free), vm_free[:4], vm_worst,
        len(deep), min([d["wall"] for d in deep], default=None), [(d["side"], d["z"], d["insc"], d["wall"], d["c"]) for d in sorted(deep, key=lambda d: d["wall"])[:4]],
        nmatch, p99, ratio, len(long_bad), [dict(dE=round(r[0], 5), L=round(r[1], 3), z=r[2], mid=r[3], w_G1=r[5], w_PJ=r[6]) for r in long_bad[:6]], dmax, where, len(short_over),
        len(c5), c5[:4], sorted(hubc.items()), ("missing courses %s; " % missing) if missing else "", [(round(w[0], 3), w[1]) for w in worst_before[:3]])
    if JZ is None: t = "nose (no joint zone): " + t
    return ok, det, t


# ------------------------------------------------------------------------------------------------ Amendment 3 readers
# A3.4 stock catch, A3.5 Rule 1 (F1 first-course set) and unit-wide G-SAG (F9 rule), A3.2 ledge.
CATCH_TOP = 1.76      # the course topped at 1.76 (BEAM_Z[0] 1.66 course) is caught by the stock
CATCH_D = 0.25        # F9 backing distance (centreline to a deposited stock road on the stock's top course)
CATCH_GAP = 0.245     # course bottom - stock top
SAG_D = 0.25          # F9: a sample is backed when its centreline lies within 0.25 of a prior-course road centreline
FOOT = 0.40; SPAN = 12.60; BOW = 0.15


def _lines(R, idx, T):
    if not len(idx): return sh.GeometryCollection()
    a = np.c_[R["x0"][idx] - T[0], R["y0"][idx] - T[1]]; b = np.c_[R["x1"][idx] - T[0], R["y1"][idx] - T[1]]
    return sh.multilinestrings([np.stack([a_, b_]) for a_, b_ in zip(a, b)])


def _runs_of(bad, closed):
    """contiguous True runs of bad as (s0, s1) inclusive index pairs; for a closed chain a run through the seam wraps"""
    N = len(bad); out = []; k = 0
    while k < N:
        if bad[k]:
            s0 = k
            while k < N and bad[k]: k += 1
            out.append([s0, k - 1])
        else: k += 1
    if closed and len(out) > 1 and out[0][0] == 0 and out[-1][1] == N - 1:
        out = [[out[-1][0], out[0][1] + N]] + out[1:-1]
    return out


def stock_set(R, mu, T, stock_box):
    """deposited stock roads of the unit (midpoint in the CAD stock box +0.10, xy and z) and the stock's top course"""
    if stock_box is None: return None
    lo, hi = np.asarray(stock_box[0]) - 0.10, np.asarray(stock_box[1]) + 0.10
    z = np.round(R["ztop"], 4)
    xm = 0.5 * (R["x0"] + R["x1"]) - T[0]; ym = 0.5 * (R["y0"] + R["y1"]) - T[1]
    inb = mu & (xm >= lo[0]) & (xm <= hi[0]) & (ym >= lo[1]) & (ym <= hi[1]) & (z <= hi[2] + 1e-6)
    if not inb.any(): return None
    top = float(z[inb].max())
    return dict(mask=inb, top=top, lines=_lines(R, np.where(inb & (z == top))[0], T), box=(lo, hi))


POCKET_LEN = 0.60     # A8.1 (2): the largest hatch-corner pocket a 0.412 hatch at 45 deg leaves along a wall (0.412 / sin 45)
POCKET_FOOT = FOOT    # A8.1 (1): caught or backed stretch on each side along the chain (the A3.5 foot length)


def stock_footprints(R, st, T):
    """A8.1: deposited stock footprints (capsules at road width, unit frame): the stock top course, and top + the course
    immediately below it (the pocket floor); the top-course road centrelines with widths for the exact F8 bite"""
    if st is None or "top_fp" in st: return st
    z = np.round(R["ztop"], 4)
    zs = np.unique(z[st["mask"]]); bl = zs[zs < st["top"] - 1e-6]
    st["below"] = float(bl.max()) if len(bl) else None
    mt = st["mask"] & (z == st["top"])
    mf = mt | (st["mask"] & (z == st["below"])) if st["below"] is not None else mt
    st["top_fp"] = affinity.translate(P.capsule_union(R, mt), -T[0], -T[1])
    st["floor_fp"] = affinity.translate(P.capsule_union(R, mf), -T[0], -T[1])
    it = np.where(mt)[0]
    st["top_idx"] = it
    st["top_w"] = np.clip(np.where(np.isfinite(R["w"][it]), R["w"][it], .42), .05, 1.2)
    st["top_segs"] = sh.linestrings(np.stack([np.c_[R["x0"][it] - T[0], R["y0"][it] - T[1]], np.c_[R["x1"][it] - T[0], R["y1"][it] - T[1]]], 1))
    return st


def stock_pocket(pts, w, ok, s0, s1, closed, st, gap, step=0.005):
    """A8.1 pocket datum on the stock-caught course 1.76 (main units): an uncaught run (samples s0..s1, wrapping on a closed
    chain) passes only if (1) it is bounded on both sides along its chain by caught or backed stretches >= 0.40 each, (2) its
    length <= 0.60, (3) every sample bites the deposited stock top-course bead by >= 0.030 (F8 measure, (w + w_stock)/2 -
    centreline distance, best bead), (4) every sample's centre lies inside the deposited stock footprint of the top course or
    of the course immediately below it, (5) catch gap <= 0.245. Report: coordinates, length, feet, minimum bite, floor share,
    pocket width under the bead (cross-section of width w not covered by the top-course footprint) and edges-on-stock count."""
    N = len(pts); ii = np.arange(s0, s1 + 1) % N
    nxt = lambda k: (k + 1) % N if closed else k + 1
    # (2) length: the run's samples each stand for the spacing to the next sample (36 samples at 0.005 = 0.180)
    L = 0.0
    for k in ii:
        kn = nxt(k)
        if kn < N: L += float(np.hypot(*(pts[kn] - pts[k])))
    # (1) feet: contiguous caught/backed stretch on each side along the chain (no wrap on an open chain)
    def walk(k0, d):
        if not closed and (k0 < 0 or k0 >= N): return 0.0
        if not ok[k0 % N]: return 0.0
        Lw, k = 0.0, k0
        for _ in range(N):
            kn = k + d
            if not closed and (kn < 0 or kn >= N): break
            if not ok[kn % N]: break
            Lw += float(np.hypot(*(pts[kn % N] - pts[k % N]))); k = kn
        return Lw
    fb = walk(s0 - 1, -1); fa = walk(s1 + 1, 1)
    c5 = gap is not None and gap <= CATCH_GAP + 1e-9
    q = pts[ii]; wq = w[ii]
    if st is not None and len(st.get("top_idx", [])):
        # (3) exact F8 bite on the best stock top-course bead
        bite = np.full(len(q), -np.inf)
        for a0 in range(0, len(q), 2000):
            qq = sh.points(q[a0:a0 + 2000])
            d = np.asarray(sh.distance(qq[:, None], st["top_segs"][None, :]))
            bite[a0:a0 + 2000] = np.max(0.5 * (wq[a0:a0 + 2000, None] + st["top_w"][None, :]) - d, axis=1)
        # (4) floor
        fl = np.asarray(sh.contains_xy(st["floor_fp"], q[:, 0], q[:, 1]))
        # report: pocket width (cross-section not covered by the top-course footprint) and both bead edges on the top footprint
        pw, both = [], 0
        if len(q) <= 4000:
            for k in ii:
                kp, kn = (k - 1) % N if closed or k > 0 else k, nxt(k) if nxt(k) < N else k
                t_ = pts[kn] - pts[kp]; nt = np.hypot(*t_)
                if nt < 1e-9: continue
                nrm = np.array([-t_[1], t_[0]]) / nt; hw = 0.5 * float(w[k])
                seg = LineString([pts[k] - hw * nrm, pts[k] + hw * nrm])
                pw.append(2 * hw - float(seg.intersection(st["top_fp"]).length))
                both += int(sh.contains_xy(st["top_fp"].buffer(1e-6), *(pts[k] - hw * nrm)) and sh.contains_xy(st["top_fp"].buffer(1e-6), *(pts[k] + hw * nrm)))
    else:
        bite = np.full(len(q), -np.inf); fl = np.zeros(len(q), bool); pw, both = [], 0
    c1 = fb >= POCKET_FOOT - 1e-9 and fa >= POCKET_FOOT - 1e-9
    c2 = L <= POCKET_LEN + 1e-9
    c3 = bool(np.all(bite >= P.BITE - 1e-9))
    c4 = bool(np.all(fl))
    return dict(xy0=[round(float(q[0, 0]), 3), round(float(q[0, 1]), 3)], xy1=[round(float(q[-1, 0]), 3), round(float(q[-1, 1]), 3)], n=int(len(ii)),
                length=round(L, 3), feet=(round(fb, 3), round(fa, 3)), min_bite=round(float(bite.min()), 3) if len(bite) else None,
                max_bite=round(float(bite.max()), 3) if len(bite) else None, floor_share=round(float(fl.mean()), 4) if len(fl) else 0.0,
                pocket_w=(round(min(pw), 3), round(max(pw), 3)) if pw else None, edges_both=both, gap=None if gap is None else round(gap, 4),
                c=dict(c1=bool(c1), c2=bool(c2), c3=c3, c4=c4, c5=bool(c5)), ok=bool(c1 and c2 and c3 and c4 and c5))


def _fmt_pocket(p):
    return "(%.3f,%.3f)->(%.3f,%.3f) len %.3f (%d samples) feet %s, min bite %s, floor %.0f %%, pocket width %s, both edges on stock %d/%d, gap %s: (1) %s (2) %s (3) %s (4) %s (5) %s" % (
        *p["xy0"], *p["xy1"], p["length"], p["n"], p["feet"], p["min_bite"], 100 * p["floor_share"], p["pocket_w"], p["edges_both"], p["n"], p["gap"],
        *["PASS" if p["c"][k] else "FAIL" for k in ("c1", "c2", "c3", "c4", "c5")])


def _bite_ok(R, back_poly, pts, w):
    if back_poly is None or back_poly.is_empty: return np.zeros(len(pts), bool)
    return np.asarray(sh.distance(back_poly, sh.points(pts))) <= w / 2 - P.BITE + 1e-9


def rule1(R, mu, T, zc, region=None, st=None, catch=False, step=0.005, pocket=False):
    """A3.5 Rule 1 on course zc of the unit: unbacked = bite < 0.030 into the immediately prior course (any feature of the
    unit); each unbacked run must be caught (1.76 only: centreline within 0.25 of a stock top-course road, gap <= 0.245), or
    anchored at both ends by a contiguous backed foot >= 0.40 with a free span <= 12.60 (whatever the road label; an F8 Bridge
    with bow <= 0.15 is the same test). region(pts)->bool mask limits the runs considered (ledge check)."""
    z = np.round(R["ztop"], 4); cs = np.unique(z[mu])
    ci = np.where(np.abs(cs - zc) < 1e-4)[0]
    if not len(ci): return dict(z=zc, present=False, runs=[], bad=[], n_unb=0, n_caught=0)
    ci = int(ci[0]); zc = float(cs[ci])
    back = P.capsule_union(R, mu & (z == cs[ci - 1])) if ci > 0 else None
    back = affinity.translate(back, -T[0], -T[1]) if back is not None else None
    idx = np.where(mu & (z == zc))[0]
    h = float(np.median(R["h"][idx]))
    gap = (zc - h - st["top"]) if (catch and st is not None) else None
    use_catch = catch and st is not None and gap <= CATCH_GAP + 1e-9
    out, n_unb, n_caught = [], 0, 0
    pockets = []
    if pocket and catch and st is not None: stock_footprints(R, st, T)
    for ch in _chains(R, idx):
        pts, w, closed = _chain_pts(R, ch, T, step)
        w = np.clip(np.where(np.isfinite(w), w, .42), .05, 1.2)
        ok = _bite_ok(R, back, pts, w)
        if ok.all(): continue
        n_unb += int((~ok).sum())
        bite = ok.copy()
        if use_catch:
            cg = np.zeros(len(pts), bool)
            cg[~ok] = np.asarray(sh.distance(st["lines"], sh.points(pts[~ok]))) <= CATCH_D + 1e-9
            n_caught += int(cg.sum()); ok = ok | cg
            if ok.all(): continue
        if pocket and catch:
            # A8.1 stock_pocket(): each uncaught run on the caught course either qualifies as a pocket (all of (1)-(5)) or goes
            # to the ordinary Rule-1 test below (feet on the immediately prior course)
            okp = ok.copy(); dlp = None
            for s0, s1 in _runs_of(~ok, closed):
                pk = stock_pocket(pts, w, ok, s0, s1, closed, st, gap, step)
                pk["feat"] = R["feats"][R["feat"][ch[0]]]
                pockets.append(pk)
                if pk["ok"]: okp[np.arange(s0, s1 + 1) % len(pts)] = True
            ok = okp
            if ok.all(): continue
        # anchors = contiguous BITING stretches >= FOOT (the A2.4 foot: >= 0.030 bite on the immediately prior course; the
        # longest contiguous bite run, so a shorter backed blip is not an anchor and stays inside the free span). A5 reader
        # fix (C-stock_short was BROKEN): a caught stretch is backed but is not a foot, so an uncaught sample goes to the
        # ordinary rule with real feet only (A3.4 "any sample that is not caught goes to the ordinary A3.5 rule").
        N = len(pts)
        dl = np.hypot(*np.diff(np.vstack([pts, pts[:1]]) if closed else pts, axis=0).T)   # dl[k] = |pts[k+1]-pts[k]|
        anc = np.zeros(N, bool)
        for s0, s1 in _runs_of(bite, closed):
            ii = np.arange(s0, s1 + 1) % N
            if float(np.sum(dl[ii[:-1] % len(dl)])) >= FOOT - 1e-9: anc[ii] = True
        feat = R["feats"][R["feat"][ch[0]]]
        if closed and not anc.any():
            ii = np.where(~ok)[0]
            if region is not None and not region(pts[ii]).any(): continue
            out.append(dict(z=zc, feat=feat, span=round(float(dl.sum()), 3), foot=(0.0, 0.0), bow=0.0,
                            xy=[round(float(pts[ii[0], 0]), 3), round(float(pts[ii[0], 1]), 3)], ok=False))
            continue
        def stretch(ii):
            return float(np.sum(dl[ii[:-1] % len(dl)])) if len(ii) > 1 else 0.0
        for s0, s1 in _runs_of(~anc, closed):
            ii = np.arange(s0, s1 + 1) % N
            if ok[ii].all(): continue
            if region is not None and not region(pts[ii][~ok[ii]]).any(): continue
            # span between the anchors' last/first samples
            span = stretch(ii) + (dl[(s0 - 1) % len(dl)] if (closed or s0 > 0) else 0.0) + (dl[s1 % len(dl)] if (closed or s1 + 1 < N) else 0.0)
            def anc_len(k0, d):
                if not closed and (k0 < 0 or k0 >= N): return 0.0
                L_ = 0.0; k = k0
                for _ in range(N):
                    if not closed and (k + d < 0 or k + d >= N): break
                    if not anc[(k + d) % N]: break
                    L_ += float(np.hypot(*(pts[(k + d) % N] - pts[k % N]))); k += d
                return L_ if anc[k0 % N] else 0.0
            fb = anc_len(s0 - 1, -1); fa = anc_len(s1 + 1, 1)
            a_, b_ = pts[ii[0]], pts[ii[-1]]
            dch = np.abs(np.cross(b_ - a_, pts[ii] - a_)) / max(np.linalg.norm(b_ - a_), 1e-9) if len(ii) > 2 else np.zeros(1)
            good = fb >= FOOT - 1e-9 and fa >= FOOT - 1e-9 and span <= SPAN
            out.append(dict(z=zc, feat=feat, span=round(float(span), 3), foot=(round(fb, 3), round(fa, 3)), bow=round(float(dch.max()), 3),
                            xy=[round(float(pts[ii[0], 0]), 3), round(float(pts[ii[0], 1]), 3)], ok=bool(good)))
    return dict(z=zc, present=True, runs=out, bad=[r for r in out if not r["ok"]], n_unb=n_unb, n_caught=n_caught,
                gap=None if gap is None else round(gap, 4), catch_used=use_catch, pockets=pockets)


DAB_Z = (0.32,)       # A4.1: the hole-caught dab rule reads the z 0.32 course only
DAB_LEN, DAB_HOLE, DAB_NEAR = 0.30, 0.50, 0.50


def _course1_holes(R, mu, T, z, c1, step):
    """A4.1: enclosed holes of the unit's merged first course (per contact patch) and whether a closed course-1 loop
    (a closed chain centreline) encloses each"""
    D1 = affinity.translate(P.capsule_union(R, mu & (z == c1)), -T[0], -T[1])
    loops = []
    for ch in _chains(R, np.where(mu & (z == c1))[0]):
        pts, w, closed = _chain_pts(R, ch, T, step)
        if closed and len(pts) >= 4:
            lp = Polygon(pts).buffer(0)
            if lp.area > 0: loops.append(lp.buffer(0.01))
    out = []
    for pi, p in enumerate(polys(D1)):
        for r in p.interiors:
            h = Polygon(r)
            out.append(dict(poly=h, area=float(h.area), patch=pi, looped=any(lp.contains(h) for lp in loops)))
    return out


def _dab(pts, seg, okb, holes, backed_lines):
    """A4.1 hole-caught dab: (1) length <= 0.30; (2) every unbacked sample over an enclosed course-1 hole of one contact
    patch (hole <= 0.50 mm2, a closed course-1 loop around it); (3) centreline within 0.50 of a backed road of the course"""
    L = float(seg[-1])
    unb = pts[~okb]
    hid = np.full(len(unb), -1)
    for k, h in enumerate(holes):
        inside = sh.contains_xy(h["poly"], unb[:, 0], unb[:, 1]); hid[inside & (hid < 0)] = k
    over = hid >= 0
    hs = sorted(set(int(k) for k in hid[over]))
    harea = round(sum(holes[k]["area"] for k in hs), 4) if hs else None
    patches = set(holes[k]["patch"] for k in hs)
    geom = LineString(pts) if len(pts) > 1 and L > 0 else Point(pts[0])
    dnear = float(geom.distance(backed_lines)) if backed_lines is not None and not backed_lines.is_empty else 9.9
    why = []
    if L > DAB_LEN + 1e-9: why.append("length %.3f > 0.30" % L)
    if not over.all(): why.append("%d of %d unbacked samples not over an enclosed course-1 hole" % (int((~over).sum()), len(unb)))
    if any(holes[k]["area"] > DAB_HOLE + 1e-9 for k in hs): why.append("hole %.3f > 0.50 mm2" % max(holes[k]["area"] for k in hs))
    if any(not holes[k]["looped"] for k in hs): why.append("hole without a closed course-1 loop around it")
    if len(patches) > 1: why.append("holes of %d patches" % len(patches))
    if dnear > DAB_NEAR + 1e-9: why.append("%.3f from a backed road of the course (> 0.50)" % dnear)
    return dict(ok=not why, length=round(L, 3), hole_area=harea, backed_frac=round(float(okb.mean()), 3), near=round(dnear, 3),
                why=why, bounds=np.round([pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()], 3).tolist())


def sag(R, mu, T, st=None, catch_z=CATCH_TOP, step=0.025, prior_mode="any", dab_z=DAB_Z):
    """A3.5 Rule 2, unit-wide G-SAG (F9 rule): every course above the first; chains sampled 0.025; a sample is backed when its
    centreline lies within 0.25 of a prior-course road centreline (the 1.76 course: or caught by the stock top course,
    gap <= 0.245); stock interior excluded (sacrificial). (1) 0 islands; (2) every run reaching > 1.20 anchored at both ends;
    (3) free tails reach <= 1.20 and are <= 2.00 long. Runs reaching > 0.80 are reported.
    A4.1: on z 0.32 only (dab_z), an island chain that is a hole-caught dab (_dab) is reported as INFO, not as an island."""
    z = np.round(R["ztop"], 4); cs = np.unique(z[mu])
    dabs = []; c1holes = None; backed_lines = None; backed_lines_z = None
    test = mu.copy()
    if st is not None: test &= ~st["mask"]
    # F9 reader (the lead's probe): prior = every extruding road of any kind (object, brim, support) on any lower course;
    # prior_mode "immediate" = the unit's own roads on the immediately prior course only (stricter INFO reading)
    xm = 0.5 * (R["x0"] + R["x1"]); ym = 0.5 * (R["y0"] + R["y1"])
    lo = np.array([xm[mu].min(), ym[mu].min()]) - 1.5; hi = np.array([xm[mu].max(), ym[mu].max()]) + 1.5
    anyk = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0) & (xm >= lo[0]) & (xm <= hi[0]) & (ym >= lo[1]) & (ym <= hi[1])
    zall = np.unique(z[anyk])
    islands, runs = [], []
    pall = None; done = -1.0
    for ci in range(1, len(cs)):
        zc = float(cs[ci]); idx = np.where(test & (z == zc))[0]
        if prior_mode == "any":
            for zz in zall[(zall > done + 1e-6) & (zall < zc - 1e-6)]:
                ln = _lines(R, np.where(anyk & (z == zz))[0], T)
                if ln.is_empty: continue
                bz = ln.buffer(SAG_D, quad_segs=6)
                pall = bz if pall is None else sh.union(pall, bz)
            done = max(done, float(zall[zall < zc - 1e-6].max())) if (zall < zc - 1e-6).any() else done
        if not len(idx): continue
        if prior_mode == "any":
            prior = None    # reach = distance to the buffered union of every prior road + 0.25 (= nearest prior centreline)
            pb = pall
        else:
            prior = _lines(R, np.where(mu & (z == cs[ci - 1]))[0], T)
            pb = prior.buffer(SAG_D, quad_segs=6) if not prior.is_empty else None
        if pb is not None: sh.prepare(pb)
        catch = None
        if st is not None and abs(zc - catch_z) < 1e-4:
            h = float(np.median(R["h"][idx]))
            if zc - h - st["top"] <= CATCH_GAP + 1e-9: catch = st["lines"].buffer(CATCH_D, quad_segs=6)
        for ch in _chains(R, idx):
            pts, w, closed = _chain_pts(R, ch, T, step)
            ok = sh.contains_xy(pb, pts[:, 0], pts[:, 1]) if pb is not None else np.zeros(len(pts), bool)
            if catch is not None: ok |= sh.contains_xy(catch, pts[:, 0], pts[:, 1])
            if ok.all(): continue
            seg = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
            if not ok.any():
                dab = None
                if any(abs(zc - zd) < 1e-4 for zd in dab_z):
                    if c1holes is None: c1holes = _course1_holes(R, mu, T, z, cs[0], 0.005)
                    if backed_lines_z != zc:
                        bi = []
                        for j in idx:
                            a_ = np.array([R["x0"][j] - T[0], R["y0"][j] - T[1]]); b_ = np.array([R["x1"][j] - T[0], R["y1"][j] - T[1]])
                            q_ = a_ + np.linspace(0, 1, max(2, int(np.ceil(np.hypot(*(b_ - a_)) / step)) + 1))[:, None] * (b_ - a_)
                            okq = sh.contains_xy(pb, q_[:, 0], q_[:, 1]) if pb is not None else np.zeros(len(q_), bool)
                            if catch is not None: okq |= sh.contains_xy(catch, q_[:, 0], q_[:, 1])
                            if okq.all(): bi.append(j)
                        backed_lines = _lines(R, np.asarray(bi, int), T); backed_lines_z = zc
                    dab = _dab(pts, seg, ok, c1holes, backed_lines)
                    if dab["ok"]:
                        dabs.append(dict(dab, z=zc, n=len(ch), feat=R["feats"][R["feat"][ch[0]]], roads=[int(i) for i in ch])); continue
                islands.append(dict(z=zc, n=len(ch), length=round(float(seg[-1]), 3), feat=R["feats"][R["feat"][ch[0]]],
                                    bounds=np.round([pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()], 3).tolist(),
                                    dab_why=None if dab is None else dab["why"], roads=[int(i) for i in ch]))
                continue
            N = len(pts)
            for s0, s1 in _runs_of(~ok, closed):
                ii = np.arange(s0, s1 + 1) % N
                if prior is None:
                    reach = float(np.max(sh.distance(pb, sh.points(pts[ii])))) + SAG_D if pb is not None else 9.9
                else:
                    reach = float(np.max(sh.distance(prior, sh.points(pts[ii])))) if not prior.is_empty else 9.9
                both = closed or (s0 > 0 and s1 < N - 1)
                length = float(np.sum(np.hypot(*np.diff(pts[ii], axis=0).T))) + step
                good = (reach <= 1.20 or both) and (both or (reach <= 1.20 and length <= 2.00))
                runs.append(dict(z=zc, reach=round(reach, 3), length=round(length, 3), both=bool(both), ok=bool(good),
                                 xy=[round(float(pts[ii[0], 0]), 3), round(float(pts[ii[0], 1]), 3)], feat=R["feats"][R["feat"][ch[0]]],
                                 xy1=[round(float(pts[ii[-1], 0]), 3), round(float(pts[ii[-1], 1]), 3)], closed=bool(closed), roads=[int(i) for i in ch]))
    bad = [r for r in runs if not r["ok"]]
    rep = sorted([r for r in runs if r["reach"] > 0.80], key=lambda r: -r["reach"])
    ok = not islands and not bad
    return ok, dict(islands=islands, runs=len(runs), bad=bad, report=rep, dabs=dabs,
                    worst_tail=max([r["reach"] for r in runs if not r["both"]], default=0.0),
                    worst_tail_len=max([r["length"] for r in runs if not r["both"]], default=0.0))


def first_axle_courses(R, mu, T, meta, nose=False):
    """the lowest deposited course in each axle's free span (|u - ua| <= 0.60; between the cheek face 1.82 and the tyre
    inner face for the mains, |v| < 1.4875 for the nose yoke/axle)"""
    z = np.round(R["ztop"], 4)
    xm = 0.5 * (R["x0"] + R["x1"]) - T[0]; ym = np.abs(0.5 * (R["y0"] + R["y1"]) - T[1])
    out = {}
    if nose:
        sel = mu & (np.abs(xm) <= 0.85) & (ym < 1.4875)
        if sel.any(): out["yoke"] = float(z[sel].min())
        return out
    for rm in meta["rims"]:
        if rm["v"] < 0: continue
        vin = rm["v"] - 2.65 / 2        # tyre inner face (row - TYRE_W/2)
        sel = mu & (np.abs(xm - rm["u"]) <= 0.60) & (ym > 1.82 + 0.05) & (ym < vin)
        if sel.any(): out["axle u%.2f" % rm["u"]] = float(z[sel].min())
    return out


def slot_course(R, mu, T, zc):
    """A3.3: roads of the unit on course zc with any sample in the slot gap over the pin (|u| <= 0.74, |v| < 1.04)"""
    z = np.round(R["ztop"], 4)
    idx = np.where(mu & (np.abs(z - zc) < 1e-4))[0]
    n = []
    for i in idx:
        a = np.array([R["x0"][i] - T[0], R["y0"][i] - T[1]]); b = np.array([R["x1"][i] - T[0], R["y1"][i] - T[1]])
        s = a + np.linspace(0, 1, 50)[:, None] * (b - a)
        if ((np.abs(s[:, 0]) <= 0.74) & (np.abs(s[:, 1]) < 1.04)).any(): n.append(int(i))
    return n


def _fmt_bad(rs, k=3):
    return "; ".join("z %.2f %s span %.3f feet %s bow %.3f at %s" % (r["z"], r["feat"], r["span"], r["foot"], r["bow"], r["xy"]) for r in rs[:k])


def a3_unit(R, mu, T, meta, name, stock_box=None):
    """all Amendment 3 course reads of one unit; returns dict(catch, rule1, slot, ledge, sag) each with ok and text"""
    z = np.round(R["ztop"], 4); cs = np.unique(z[mu])
    out = {}
    nose = name == "N"
    st = None if nose else stock_set(R, mu, T, stock_box)
    r1 = []
    if not nose:
        # A3.4 caught course (1.76)
        c = rule1(R, mu, T, CATCH_TOP, st=st, catch=True, pocket=True)     # A8.1 pocket datum
        gap = c.get("gap")
        okc = c["present"] and gap is not None and gap <= CATCH_GAP + 1e-9 and not c["bad"]
        out["catch"] = dict(ok=okc, det=c, t="course %.2f over the stock (top course %s): catch gap %s (<=0.245); unbacked samples %d, caught %d (centreline <=0.25 of a stock top-course road); uncaught runs to Rule 1: %d, failing %d%s" % (
            CATCH_TOP, None if st is None else "%.2f" % st["top"], gap, c["n_unb"], c["n_caught"], len(c["runs"]), len(c["bad"]),
            (" e.g. " + _fmt_bad(c["bad"])) if c["bad"] else "") + "; A8.1 pocket runs %d, qualifying %d%s" % (
            len(c["pockets"]), sum(p_["ok"] for p_ in c["pockets"]), (" [" + "; ".join(_fmt_pocket(p_) for p_ in c["pockets"][:3]) + "]") if c["pockets"] else ""))
        r1.append(("caught 1.76", c))
        # A2.4 pin courses (first from the CAD) up to Z 3.50
        hc = float(np.median(R["h"][mu & (z > 1.0) & (z < 3.0)]))
        z1 = pin_first_course([float(x) for x in cs], hc)
        for zc in [float(x) for x in cs if z1 - 1e-6 <= x <= ZP + 1e-6]:
            r1.append(("pin %.2f" % zc, rule1(R, mu, T, zc)))
        # A3.3 the course below the first pin course holds no truck road in the slot gap
        zb = round(z1 - hc, 4)
        sl = slot_course(R, mu, T, zb)
        out["slot"] = dict(ok=not sl, n=len(sl), t="course %.2f (below the first pin course %.2f): %d roads in the slot gap over the pin (|u|<=0.74, |v|<1.04; need 0)" % (zb, z1, len(sl)))
    fa = first_axle_courses(R, mu, T, meta, nose=nose)
    for k, zc in fa.items():
        r1.append(("first %s %.2f" % (k, zc), rule1(R, mu, T, zc)))
    bad1 = [(k, r) for k, d in r1 for r in d["bad"]]
    nr = sum(len(d["runs"]) for k, d in r1)
    out["rule1"] = dict(ok=not bad1 and all(d["present"] for k, d in r1), det={k: dict(n=len(d["runs"]), bad=len(d["bad"])) for k, d in r1},
                        t="Rule 1 (F1 first-course set: %s): unbacked runs %d (caught, or both ends foot >=0.40 at >=0.030 bite, span <=12.60), failing %d%s" % (
                            ", ".join(k for k, d in r1), nr, len(bad1), (" e.g. " + "; ".join("[%s] " % k + _fmt_bad([r], 1) for k, r in bad1[:4])) if bad1 else ""))
    # A3.2 ledge: the course over the narrowed W crown band
    wc = meta.get("w_crown")
    if wc and not nose:
        zl = round(wc["z"][1] + 0.12, 4)
        reg = lambda p: (p[:, 0] >= wc["u"][0] - 0.2) & (p[:, 0] <= wc["u"][1] + 0.2) & (np.abs(p[:, 1]) >= wc["v"] - 0.25)
        lg = rule1(R, mu, T, zl, region=reg)
        out["ledge"] = dict(ok=lg["present"] and not lg["bad"], t="course %.2f over the narrowed band: unbacked runs %d, not anchored both ends (foot >=0.40) %d%s" % (
            zl, len(lg["runs"]), len(lg["bad"]), (" e.g. " + _fmt_bad(lg["bad"])) if lg["bad"] else ""))
    ok_s, ds = sag(R, mu, T, st=st)
    ok_i, di = sag(R, mu, T, st=st, prior_mode="immediate")
    out["sag_immediate_info"] = dict(ok=True, t="INFO stricter reading (immediately prior course of the unit only): islands %d, failing runs %d%s" % (
        len(di["islands"]), len(di["bad"]), (" e.g. " + "; ".join("z %.2f %s len %.2f bounds %s" % (i["z"], i["feat"], i["length"], i["bounds"]) for i in di["islands"][:4])) if di["islands"] else ""),
        det=di, strict_ok=ok_i)
    out["sag"] = dict(ok=ok_s, det=ds, t="unit-wide (stock interior excluded): islands %d%s; runs %d, failing %d%s; worst free tail reach %.3f / length %.3f (<=1.20 / <=2.00); runs reaching >0.80: %d%s" % (
        len(ds["islands"]), (" e.g. " + "; ".join("z %.2f %s len %.2f bounds %s" % (i["z"], i["feat"], i["length"], i["bounds"]) for i in ds["islands"][:3])) if ds["islands"] else "",
        ds["runs"], len(ds["bad"]), (" e.g. " + "; ".join("z %.2f %s reach %.3f len %.3f both %s at %s" % (r["z"], r["feat"], r["reach"], r["length"], r["both"], r["xy"]) for r in ds["bad"][:3])) if ds["bad"] else "",
        ds["worst_tail"], ds["worst_tail_len"], len(ds["report"]),
        (" [" + "; ".join("z %.2f reach %.3f len %.3f both %s at %s" % (r["z"], r["reach"], r["length"], r["both"], r["xy"]) for r in ds["report"][:8]) + "]") if ds["report"] else "")
        + "; A4.1 hole-caught dabs (z 0.32, INFO, not islands): %d%s" % (len(ds["dabs"]), (" [" + "; ".join(
            "z %.2f len %.3f hole %s mm2 backed frac %.3f near-backed %.3f bounds %s" % (d["z"], d["length"], d["hole_area"], d["backed_frac"], d["near"], d["bounds"]) for d in ds["dabs"][:6]) + "]") if ds["dabs"] else "")
        + ("; z 0.32 islands not dabs: " + "; ".join("%s %s" % (i["bounds"], i["dab_why"]) for i in ds["islands"] if i.get("dab_why"))[:600] if any(i.get("dab_why") for i in ds["islands"]) else ""))
    out["t"] = "%s: " % name + " | ".join("%s %s: %s" % (k.upper(), "PASS" if v["ok"] else "FAIL", v["t"]) for k, v in out.items() if isinstance(v, dict) and "t" in v)
    return out


def eye_xy_voids(R, mu, T, zlo=1.70, zhi=5.60, plant=None):
    """A3.1/A3.2 G-EYE per-course XY void reading (the lead's E2/E3 measure): enclosed voids of the merged deposited course in
    the eye zone (|u| <= 2.6, |v| <= 0.70), largest inscribed diameter <= 0.10. plant(zc, poly)->poly edits a course (controls)."""
    z, cs = courses(R, mu)
    worst, at = 0.0, None
    for zc in cs:
        if zc < zlo or zc > zhi: continue
        S = merged_course(R, mu, z, zc, T).intersection(box(-2.6, -0.70, 2.6, 0.70))
        if plant is not None: S = plant(float(zc), S)
        for q in polys(S):
            for r_ in q.interiors:
                p = Polygon(r_)
                if p.area < 1e-4: continue
                d = insc(p)
                if d > worst: worst, at = d, (float(zc), np.round(p.bounds, 3).tolist())
    return worst <= 0.10, worst, "XY course voids in the eye zone z %.2f-%.2f: max insc %.3f%s (<=0.10)" % (
        zlo, zhi, worst, (" at z %.2f bounds %s" % at) if at else "")
