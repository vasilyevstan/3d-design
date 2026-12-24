"""B14e G-LAND-SEAT (b-ring v2) + (b-sym), deposited, on the packed fore slice; with the B14e controls.
Land slab Z 19.875-19.995 (top layer zt), previous layer zp.
Loops: chains of consecutive beads (end meets next start < 0.01) that enclose the N mouth centroid, seam gap <= 0.50 as candidates;
closure (seam gap <= 0.10) is a gate item. L1 = the innermost mouth loop; L2 = L1's immediate enclosing neighbour (smallest loop whose
polygon contains L1's and whose centreline is within (w1+w2)/2 of L1's); L3 = L2's immediate neighbour the same way.
Backing of a loop = fraction of its centreline (samples 0.004) inside the previous layer's capsule stock + 0.05 (exact shapely union).
Anchor = the first of L2, L3 backed >= 0.90; none -> FAIL (monotone). Reach = in-layer distance from each unbacked L1 / L2 sample to the
nearest backed sample of the land layer <= 0.85. Bond per hop (inner Li, outer Lj), outside +-0.25 seam windows on Li: capsule contact 100 %,
min local overlap (wi/2 + wj/2 - centreline distance) >= 0.005, mean overlap = area(caps Li ^ caps Lj) / len(Li) >= 0.013.
b-sym: per side (+X -X +Y -Y about the mouth, normalised) max reach of the unbacked L1 samples; spread <= 0.05.
Controls (each its own line, each must FAIL): K-hop (lower stock under L3 deleted), K-bond (L2 moved out 0.05), K-seam (L1 seam 0.15),
B-SYM-del (deposited +X stock-below patch deleted; b-sym spread).
usage: ring_v2.py FORE_DIR LABEL [--ctl]"""
import sys, json, math, copy, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from scipy.spatial import cKDTree
sys.path.insert(0, "work"); from a0_parse import parse, wid
d, lab = sys.argv[1:3]; CTL = "--ctl" in sys.argv
LAND = 19.875
a, sha, tr, spec = parse(d, "fore", (20.0, 33.0)); W = wid(a)
aux = np.array([any(k in r.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush", "custom")) for r in a["role"]])
zs = np.unique(a["z"])
zt = min(z for z in zs if z - 0.12 >= LAND - 0.005); zp = max(z for z in zs if z < zt - 1e-6)
MOUTH = Polygon(json.load(open("a2/b8/sockets_v3/sockets.json"))["sockets"]["N"]["profile_xy"]).buffer(0.30)
MC = np.array(MOUTH.centroid.coords[0]); mb = MOUTH.bounds; HX, HY = (mb[2] - mb[0]) / 2, (mb[3] - mb[1]) / 2


def layer(z, bx):
    m = (np.abs(a["z"] - z) < 1e-4) & ~aux & (a["x0"] > bx[0]) & (a["x0"] < bx[1]) & (np.abs(a["y0"]) < bx[2])
    rows = a[m]
    return [dict(x0=float(r["x0"]), y0=float(r["y0"]), x1=float(r["x1"]), y1=float(r["y1"]), w=float(w), wd=float(r["w"]), role=str(r["role"])) for r, w in zip(rows, W[m])]


def caps(beads, extra=0.0, key="w"):
    return shapely.union_all([LineString([(b["x0"], b["y0"]), (b["x1"], b["y1"])]).buffer(b[key] / 2 + extra, quad_segs=16)
                              if (b["x0"], b["y0"]) != (b["x1"], b["y1"]) else Point(b["x0"], b["y0"]).buffer(b[key] / 2 + extra) for b in beads])


def samp(beads, step):
    P, Wd, S = [], [], []
    s0 = 0.0
    for b in beads:
        L = math.hypot(b["x1"] - b["x0"], b["y1"] - b["y0"]); n = max(2, int(L / step) + 1); t = np.linspace(0, 1, n)
        P.append(np.c_[b["x0"] + t * (b["x1"] - b["x0"]), b["y0"] + t * (b["y1"] - b["y0"])]); Wd.append(np.full(n, b["w"])); S.append(s0 + t * L); s0 += L
    return (np.concatenate(P), np.concatenate(Wd), np.concatenate(S), s0) if P else (np.zeros((0, 2)), np.zeros(0), np.zeros(0), 0.0)


def find_loops(cur):
    chains, ch = [], [0] if cur else []
    for i in range(1, len(cur)):
        if math.hypot(cur[i]["x0"] - cur[i - 1]["x1"], cur[i]["y0"] - cur[i - 1]["y1"]) < 0.01: ch.append(i)
        else: chains.append(ch); ch = [i]
    if ch: chains.append(ch)
    out = []
    for c in chains:
        if len(c) < 3: continue
        seam = math.hypot(cur[c[-1]]["x1"] - cur[c[0]]["x0"], cur[c[-1]]["y1"] - cur[c[0]]["y0"])
        if seam > 0.50: continue
        pg = Polygon([(cur[i]["x0"], cur[i]["y0"]) for i in c] + [(cur[c[-1]]["x1"], cur[c[-1]]["y1"])]).buffer(0)
        if pg.is_valid and pg.area > 0 and pg.contains(Point(MC)):
            out.append(dict(idx=c, beads=[cur[i] for i in c], poly=pg, area=pg.area, seam=seam))
    out.sort(key=lambda L: L["area"])
    return out


def evaluate(cur, below, tag):
    R = dict(tag=tag)
    loops = find_loops(cur)
    if not loops: R.update(fail="no mouth loop", pass_=False); return R
    stock = caps(below, 0.05)
    L1 = loops[0]
    def neighbour(Li):
        Pi, Wi, _, _ = samp(Li["beads"], 0.02)
        for Lj in loops:
            if Lj is Li or Lj["area"] <= Li["area"] or not Lj["poly"].buffer(1e-6).contains(Li["poly"]): continue
            Pj, Wj, _, _ = samp(Lj["beads"], 0.02)
            dd, jj = cKDTree(Pj).query(Pi)
            if dd.min() <= (Wi[np.argmin(dd)] + Wj[jj[np.argmin(dd)]]) / 2: return Lj
            return None   # the smallest enclosing loop is not adjacent: no immediate neighbour
        return None
    L2 = neighbour(L1); L3 = neighbour(L2) if L2 else None
    chain = [L for L in (L1, L2, L3) if L is not None]
    for k, L in enumerate(chain):
        P, Wd, S, Ltot = samp(L["beads"], 0.004)
        L.update(P=P, W=Wd, S=S, len=Ltot, backed=float(shapely.contains_xy(stock, P[:, 0], P[:, 1]).mean()))
    anchor = next((k for k, L in enumerate(chain[1:], start=1) if L["backed"] >= 0.90), None)
    # reach: unbacked L1 (and L2 if the anchor is L3) samples to the nearest backed land-layer sample
    PA, WA, _, _ = samp(cur, 0.004); bk = shapely.contains_xy(stock, PA[:, 0], PA[:, 1])
    anc = PA[bk]
    reach_pts = np.vstack([L["P"][~shapely.contains_xy(stock, L["P"][:, 0], L["P"][:, 1])] for L in chain[:max(1, anchor or 2)]] or [np.zeros((0, 2))])
    if len(anc) and len(reach_pts):
        rr, _ = cKDTree(anc).query(reach_pts); i = int(np.argmax(rr)); reach = float(rr[i]); reach_at = reach_pts[i].round(4).tolist()
    else:
        reach, reach_at = float("inf"), None
    # b-sym on L1's unbacked samples
    u1 = L1["P"][~shapely.contains_xy(stock, L1["P"][:, 0], L1["P"][:, 1])]
    side = {}
    if len(u1):
        r1, _ = cKDTree(anc).query(u1) if len(anc) else (np.full(len(u1), np.inf), None)
        V = u1 - MC; sid = np.argmax(np.c_[V[:, 0] / HX, -V[:, 0] / HX, V[:, 1] / HY, -V[:, 1] / HY], 1)
        for j, nm in enumerate(("+X", "-X", "+Y", "-Y")):
            k = sid == j; side[nm] = (round(float(r1[k].max()), 5), u1[k][np.argmax(r1[k])].round(4).tolist()) if k.any() else (0.0, None)
    spread = (max(v[0] for v in side.values()) - min(v[0] for v in side.values())) if side else 0.0
    # bonds
    bonds = []
    for Li, Lj in zip(chain[:-1], chain[1:]):
        if anchor is not None and chain.index(Li) >= anchor: break
        seam_pt = Li["P"][0]; s = Li["S"]; Lt = Li["len"]
        win = (s <= 0.25) | (s >= Lt - 0.25)       # +-0.25 along the loop about the seam (chain start/end)
        dd, jj = cKDTree(Lj["P"]).query(Li["P"])
        k = ~win
        wdi = np.array([b["wd"] for b in Li["beads"]]).mean(); wdj = np.array([b["wd"] for b in Lj["beads"]]).mean()
        ov = (Li["W"] + Lj["W"][jj]) / 2 - dd                     # flow-width model (INFO, B14f)
        area_d = caps(Li["beads"], key="wd").intersection(caps(Lj["beads"], key="wd")).area
        area_f = caps(Li["beads"]).intersection(caps(Lj["beads"])).area
        i_ = int(np.argmax(dd[k]))
        b_ = dict(hop="L%d-L%d" % (chain.index(Li) + 1, chain.index(Lj) + 1), contact=float((dd[k] < (wdi + wdj) / 2).mean()),
                  max_spacing=float(dd[k].max()), max_at=Li["P"][k][i_].round(4).tolist(), mean_overlap=area_d / Lt, area=area_d, len=Lt,
                  declared_w=[round(wdi, 4), round(wdj, 4)], info_flow=dict(min_overlap=float(ov[k].min()), mean_overlap=area_f / Lt))
        b_["pass"] = b_["contact"] >= 1.0 and b_["max_spacing"] <= 0.445 and b_["mean_overlap"] >= 0.013
        bonds.append(b_)
    seams = [round(L["seam"], 4) for L in chain]
    R.update(layer=[round(float(zp), 3), round(float(zt), 3)], n_loops=len(loops), chain=[dict(area=round(L["area"], 3), len=round(L["len"], 3), backed=round(L["backed"], 4),
             seam=round(L["seam"], 4)) for L in chain], anchor=("L%d" % (anchor + 1)) if anchor is not None else None, reach=reach, reach_at=reach_at,
             bonds=bonds, seams=seams, side=side, spread=spread)
    R["ring_pass"] = anchor is not None and reach <= 0.85 and all(b["pass"] for b in bonds) and all(s_ <= 0.10 for s_ in seams) and len(bonds) >= 1
    R["sym_pass"] = spread <= 0.05
    return R, chain


cur = layer(zt, (23.0, 32.0, 4.6)); below = layer(zp, (22.0, 33.0, 5.6))
R0, chain = evaluate(cur, below, "production")


def ring_line(R, name):
    if "fail" in R: return "%s: %s -> FAIL" % (name, R["fail"])
    bs = "; ".join("%s contact %.4f max centre spacing %.5f at %s mean %.5f (decl. w %s; INFO flow min %.5f mean %.5f)" % (b["hop"], b["contact"], b["max_spacing"], b["max_at"], b["mean_overlap"], b["declared_w"], b["info_flow"]["min_overlap"], b["info_flow"]["mean_overlap"]) for b in R["bonds"])
    ch = ", ".join("L%d backed %.4f len %.3f seam %.4f" % (k + 1, c["backed"], c["len"], c["seam"]) for k, c in enumerate(R["chain"]))
    return "%s: land %s, %d mouth loops; chain %s; anchor %s (>= 0.90 within 2 hops); reach %.5f at %s (<= 0.85); bonds [%s] (contact 1.0, spacing <= 0.445, mean >= 0.013 on declared w); seams %s (<= 0.10) -> %s" % (
        name, R["layer"], R["n_loops"], ch, R["anchor"], R["reach"], R["reach_at"], bs, R["seams"], "PASS" if R["ring_pass"] else "FAIL")


def sym_line(R, name):
    return "%s: L1 unbacked per-side max reach %s; spread %.5f (<= 0.05) -> %s" % (name, {k: v[0] for k, v in R["side"].items()}, R["spread"], "PASS" if R["sym_pass"] else "FAIL")


out = dict(label=lab, sha=sha[:12], production=R0)
print(ring_line(R0, "GATE G-LAND-SEAT (b-ring v2, B14e/B14f) %s (%s)" % (lab, sha[:12])))
print(sym_line(R0, "GATE G-LAND-SEAT (b-sym) %s" % lab))
if CTL:
    L1, L2, L3 = (chain + [None, None, None])[:3]
    def ctl(name, cur_, below_, key):
        R, _ = evaluate(cur_, below_, name); out[name] = R
        ok = not R.get(key, False)
        line = ring_line(R, "CONTROL " + name) if key == "ring_pass" else sym_line(R, "CONTROL " + name)
        print(line.replace("-> PASS", "-> PASS -> NEGATIVE CONTROL BROKEN").replace("-> FAIL", "-> FAIL (as required) NEGATIVE CONTROL OK") if True else line)
        return R
    # K-hop: the lower-layer stock under L3 deleted all round (every land path frozen)
    if L3 is not None:
        under3 = caps(L3["beads"], 0.05)
        b_k = [b for b in below if not LineString([(b["x0"], b["y0"]), (b["x1"], b["y1"])]).buffer(b["w"] / 2).intersects(under3)]
        ctl("K-hop (lower stock under L3 deleted: %d of %d beads)" % (len(below) - len(b_k), len(below)), cur, b_k, "ring_pass")
    # K-bond: L2 moved outward 0.05 (normal = away from the nearest point of L1's centreline ring), L1 and L3 frozen
    if L2 is not None:
        ring1 = LineString(list(L1["poly"].exterior.coords))
        def mv(x, y):
            q = ring1.interpolate(ring1.project(Point(x, y))); v = np.array([x - q.x, y - q.y]); n = np.linalg.norm(v)
            return (x + 0.05 * v[0] / n, y + 0.05 * v[1] / n) if n > 1e-9 else (x, y)
        def moved(dist):
            pol = L1["poly"].buffer(0)
            def mv2(x, y):
                q = ring1.interpolate(ring1.project(Point(x, y))); v = np.array([x - q.x, y - q.y]); n = np.linalg.norm(v)
                return (x + dist * v[0] / n, y + dist * v[1] / n) if n > 1e-9 else (x, y)
            c2 = copy.deepcopy(cur)
            for i in L2["idx"]:
                c2[i]["x0"], c2[i]["y0"] = mv2(cur[i]["x0"], cur[i]["y0"]); c2[i]["x1"], c2[i]["y1"] = mv2(cur[i]["x1"], cur[i]["y1"])
            for i, j in zip(L2["idx"][:-1], L2["idx"][1:]):
                c2[j]["x0"], c2[j]["y0"] = c2[i]["x1"], c2[i]["y1"]
            return c2
        ctl("K-bond (L2 moved out 0.05)", moved(0.05), below, "ring_pass")
        ctl("K-bond-min as ruled (L2 moved OUT 0.010, toward L3)", moved(0.010), below, "ring_pass")
        ctl("K-bond-min inward (L2 moved IN 0.010, away from L3: the B14f 0.4518 prediction)", moved(-0.010), below, "ring_pass")
    # K-seam: L1's seam opened to 0.15 (last bead shortened)
    cur3 = copy.deepcopy(cur); i = L1["idx"][-1]; b = cur3[i]; g = L1["seam"]
    dx, dy = b["x1"] - b["x0"], b["y1"] - b["y0"]; Lb = math.hypot(dx, dy); cut = 0.15 - g
    sx, sy = cur3[L1["idx"][0]]["x0"], cur3[L1["idx"][0]]["y0"]
    for _ in range(40):   # shorten until the end-to-start gap is 0.15
        e = (b["x1"] - dx / Lb * cut, b["y1"] - dy / Lb * cut)
        gap = math.hypot(e[0] - sx, e[1] - sy)
        if abs(gap - 0.15) < 1e-4: break
        cut += (0.15 - gap)
    b["x1"], b["y1"] = e
    ctl("K-seam (L1 seam %.4f -> %.4f)" % (g, math.hypot(e[0] - sx, e[1] - sy)), cur3, below, "ring_pass")
    # B-SYM-del: a +X patch of the stock below deleted (deposited), land paths frozen
    PB = (MC[0] + HX - 0.30, MC[0] + HX + 1.60, -1.20, 1.20)
    patch = box(PB[0], PB[2], PB[1], PB[3])
    b_s = [b for b in below if not LineString([(b["x0"], b["y0"]), (b["x1"], b["y1"])]).intersects(patch)]
    ctl("B-SYM-del (stock below deleted in X %.2f..%.2f |Y| <= 1.20: %d beads)" % (PB[0], PB[1], len(below) - len(b_s)), cur, b_s, "sym_pass")
json.dump(out, open("a2/b15/gates/ring2-%s.json" % lab, "w"), indent=1, default=lambda o: None)
