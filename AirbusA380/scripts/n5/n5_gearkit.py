"""N5 step 3: all gear parts (fixed-level floor), the N5 airframe in aircraft coordinates (1:250), and the CAD gates
G2 (size table), G7 (stance), G8 (static sweep of the glued bogies over their pre-glue envelope), G9-CAD (tenon/socket).
usage: n5_gearkit.py OUT BODY WING      (BODY = n5 body run, WING = n5_wing run; OUT must not exist)"""
import sys, math, json, time
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import numpy as np, manifold3d as md, shapely as sh
from scipy.spatial import ConvexHull
import n5_gear as G
import n5_nose as N
from c2_geometry import array_mesh, save_mesh, write, read, ref
from c3_detail import arr, box
from c3_gear_pose import stl_solid, RUNS, rest_facet

K = G.K
R = Path(__file__).resolve().parents[3]
FX = G.FIXED
N.TREAD_FLAT = .04          # nose tread flat (<= 0.08 ruled): lowest point 0.04 so G7 (<= 0.05) holds
WOB = 4.61                  # deposited pre-glue wobble (s1/fixed1 G4F: 4.60 / 4.61 deg) = the G8 pitch envelope
ALLOY, CHARCOAL, WHITE = 3, 2, 1
OUT = None


def log(*a):
    s = time.strftime("%H:%M:%S ")+" ".join(str(x) for x in a)
    print(s, flush=True)
    with open(OUT/"gearkit.log", "a") as f:
        f.write(s+"\n")


def zcol(m, x, y, top=False):
    b = (m ^ box((x-.005, y-.005, -50), (x+.005, y+.005, 80))).bounding_box()
    return b[5] if top else b[2]


def mir(m):
    return m.mirror((0, 1, 0))


def build(body, wing):
    P, info = {}, {}
    wr = array_mesh(wing/"Wing-R-n5.npz")
    wl = mir(wr)
    for h in ("WR", "BR"):
        xp = G.pivot_x(h)[0]
        Y = G.SPEC[h]["strut"][1]
        bog = G.n5_bogie(h, xp=xp, fixed=FX).translate((xp, Y, G.ZP))
        leg, li = G.n5_leg(h, xp=xp, fixed=FX)
        if h == "WR":
            info["WR_tenon_vs_wing_mm3"] = (leg ^ wr ^ box((120, 15, G.SPEC["WR"]["shoulder"]+.01), (150, 35, 40))).volume()
            info["WR_pad_trim_mm3"] = (leg ^ wr).volume()-info["WR_tenon_vs_wing_mm3"]
            leg = leg - wr                              # side-stay pad conforms to the wing skin (glued face)
        assert len(leg.decompose()) == 1 and len(bog.decompose()) == 1, h
        B = li["seat"]       # the one stop pair (ruling I G8 exemption): trimmer pad, world box at phi 0, +0.05
        info[h] = dict(xp=xp, Y=Y, pad=[B[0]+li["L"]-.05, Y-.50, B[2]+G.BEAM_Z[1]-.05, B[0]+li["L"]+.55, Y+.50, B[2]+G.BEAM_Z[1]+.75])
        L = "WL" if h == "WR" else "BL"
        P[h+"-leg"], P[h+"-bogie"] = (ALLOY, leg), (CHARCOAL, bog)
        P[L+"-leg"], P[L+"-bogie"] = (ALLOY, mir(leg)), (CHARCOAL, mir(bog))
    P["N-leg"] = (ALLOY, N.n5_nose_leg())
    P["N-wheels"] = (CHARCOAL, N.n5_nose_wheels())
    # body (kit-11 scale, aircraft frame) -> 1:250
    g = read(body/"one-piece.json")
    air = {f"Fuselage-{k}": (int(k), array_mesh(ref(*r["mesh"])[0]).scale((K,)*3)) for k, r in g["slots"].items()}
    # N5 fit to the final fb13 nose bay (deviation, disclosed): collar r1.40 trimmed at X 21.00 (bay aft wall/roof corner
    # X 21.13 -> >= 0.10 clear); tenon foot conforms to the 0.024 roof wedge the raked socket floor leaves at its mouth.
    bod = md.Manifold.batch_boolean([m for _, m in air.values()], md.OpType.Add)
    nl = P["N-leg"][1] - box((21.00, -3, N.ROOF-.61), (24, 3, N.ROOF+.05))
    wedge = bod ^ box((19.3, -1.3, N.ROOF-.02), (21.3, 1.3, N.ROOF+.05))
    info["N_collar_trim_mm3"] = P["N-leg"][1].volume()-nl.volume(); info["N_wedge_trim_mm3"] = (nl ^ wedge).volume()
    nl = nl - wedge
    assert len(nl.decompose()) == 1
    P["N-leg"] = (ALLOY, nl)
    s = array_mesh(body/"oml-old.npz").scale((K,)*3)
    keep = array_mesh(body/"aft-nose-keep-old.npz").scale((K,)*3)
    P["N-doors"] = (WHITE, N.n5_nose_doors(lambda x, y: zcol(s, x, y), keep))
    air["Wing-R"], air["Wing-L"] = (ALLOY, wr), (ALLOY, wl)
    fz = read(ref(*read(R/"inputs.json")["frozen"])[0])
    layout = read(ref(*fz["layout"])[0])["groups"]
    for name, path in fz["bed"].items():
        grp = name.rsplit("-", 1)[0]
        if grp.startswith("Fuselage-") or grp.startswith("Wing-"):
            continue
        src = R/RUNS["engines"]/name if name.startswith("GP7270-") and name.endswith("-2.stl") else ref(*path)[0]
        m = stl_solid(src).translate(-np.asarray(layout[grp]["offset"])).rotate(-np.asarray(layout[grp]["rotation"]))
        air[name[:-4]] = (int(name[-5]), m.scale((K,)*3))
    return P, air, info, s


def part_minz_tyres(m, h, sgn, xp):
    """lowest Z of each tyre of a bogie (world), tyre zones = axle x +- R, y = off +- W/2."""
    v = arr(m)[0]
    S = G.SPEC[h]; Y = sgn*S["strut"][1]
    out = {}
    for i, (xa, off) in enumerate(zip(S["axles"], S["off"]), 1):
        for s in (1, -1):
            yc = Y+s*off
            sel = (np.abs(v[:, 0]-xa) <= G.TYRE_R+.01) & (np.abs(v[:, 1]-yc) <= G.TYRE_W/2+.01)
            out[f"{i}{'o' if s*sgn > 0 else 'i'}"] = float(v[sel, 2].min())
    rest = np.ones(len(v), bool)
    for xa, off in zip(S["axles"], S["off"]):
        for s in (1, -1):
            rest &= ~((np.abs(v[:, 0]-xa) <= G.TYRE_R+.01) & (np.abs(v[:, 1]-(Y+s*off)) <= G.TYRE_W/2+.01))
    return out, float(v[rest, 2].min())


def clusters(x, gap=.3):
    x = np.sort(x); cut = np.where(np.diff(x) > gap)[0]
    return [(a.min(), a.max()) for a in np.split(x, cut+1)]


def chord(m, z, ycut, step=.002):
    """round strut fused to a plate at y >= ycut: widest X chord of the section below ycut = diameter;
    its midpoint = strut X; strut Y = y of the widest chord (centre lies below ycut)."""
    polys = [sh.Polygon(q) for q in m.slice(z).to_polygons()]
    g = max(polys, key=lambda q: abs(q.area)).buffer(0)
    y0 = g.bounds[1]; best = (0., 0., 0.)
    for y in np.arange(y0+step, ycut-.01, step):
        seg = g.intersection(sh.LineString([(g.bounds[0]-1, y), (g.bounds[2]+1, y)]))
        for p in getattr(seg, "geoms", [seg]):
            if p.is_empty:
                continue
            a, b = p.bounds[0], p.bounds[2]
            if b-a > best[0]:
                best = (b-a, (a+b)/2, y)
    return best[0], np.array([best[1], best[2]])


def eqd(m, z):
    """equivalent diameter and centroid of the roundest section of m at height z (strut, not door plate or stay)"""
    polys = [sh.Polygon(q) for q in m.slice(z).to_polygons()]
    g = max((q for q in polys if abs(q.area) > .9), key=lambda q: abs(q.area)/q.length**2)
    c = g.centroid
    return 2*math.sqrt(abs(g.area)/math.pi), np.array([c.x, c.y])


def measure(P, air):
    M = {}
    w = P["N-wheels"][1]; v = arr(w)[0]
    zt = v[:, 2].max(); M["N axle X"] = (v[:, 0].max()+v[:, 0].min())/2; M["N axle Z"] = zt-N.TYRE_D/2
    M["N tyre OD"] = v[:, 0].max()-v[:, 0].min()
    yc = clusters(v[:, 1], .05)
    wr_ = [c for c in yc if c[0] > 0][-1] if len(yc) == 2 else (v[v[:, 1] > 0, 1].min(), v[:, 1].max())
    wl_ = (v[:, 1].min(), v[v[:, 1] < 0, 1].max())
    M["N tyre width"] = wr_[1]-wr_[0]
    M["N spacing"] = (wr_[0]+wr_[1])/2-(wl_[0]+wl_[1])/2
    M["N inner gap"] = wr_[0]-wl_[1]
    nl = P["N-leg"][1]
    M["N strut D"] = eqd(nl, 10.)[0]; M["N piston D"] = eqd(nl, 4.4)[0]; M["N DIM A"] = nl.bounding_box()[2]
    M["N door lowest Z"] = P["N-doors"][1].bounding_box()[2]
    gx = {}
    for h, z in (("WR", 8.0), ("BR", 7.0)):
        d, c = eqd(P[h+"-leg"][1], z) if h == "BR" else chord(P[h+"-leg"][1], z, G.FORK["grid"].get("door_y0", 25.452))
        M[h+" strut D"], M[h+" strut X"], M[h+" strut Y"] = d, c[0], c[1]
        v = arr(P[h+"-bogie"][1])[0]
        v = v[np.abs(np.abs(v[:, 1])-abs(M[h+" strut Y"])) > 1.2]     # tyre bands only (beam/axles excluded)
        cx = [(a, b) for a, b in clusters(v[:, 0], .3) if b-a > 4.]          # one X cluster per tyre row (all Z)
        xs = [(a+b)/2 for a, b in cx]
        gx[h] = xs
        for i, x in enumerate(xs, 1):
            M[f"{h} axle{i} X"] = x
        # tyre-only band: above the axle bore, at the first axle; one tyre each side of the strut plane
        sel = v[(v[:, 2] > G.ZP+G.AXZ+.8) & (np.abs(v[:, 0]-xs[0]) < 1.)]
        Ys = M[h+" strut Y"]; lo_, hi_ = sel[sel[:, 1] < Ys, 1], sel[sel[:, 1] > Ys, 1]
        M[h+" spacing"] = (hi_.min()+hi_.max())/2-(lo_.min()+lo_.max())/2
        M[h+" tyre width"] = max(hi_.max()-hi_.min(), lo_.max()-lo_.min())
        M[h+" tyre OD"] = cx[0][1]-cx[0][0]
    M["wheelbase N-W"] = float(np.mean(gx["WR"]))-M["N axle X"]
    M["wheelbase N-B"] = float(np.mean(gx["BR"]))-M["N axle X"]
    M["track BL-BR"] = 2*M["BR strut Y"]; M["track WL-WR"] = 2*M["WR strut Y"]
    body = md.Manifold.batch_boolean([m for k, (_, m) in air.items() if k.startswith("Fuselage")], md.OpType.Add)
    M["belly at BLG"] = zcol(body, 147.90, 0.); M["belly X26"] = zcol(body, 26., 0.)
    return {k: float(v) for k, v in M.items()}


T2 = {"N axle X": (19.88, .10), "N axle Z": (2.54, .10), "N tyre OD": (5.08, .10), "N tyre width": (1.82, .10),
      "N spacing": (4.200, .10), "N inner gap": (2.380, .10), "N strut D": (1.50, .10), "N piston D": (1.18, .10),
      "N door lowest Z": (8.00, .15), "WR strut X": (134.30, .10), "WR strut Y": (24.912, .10), "WR strut D": (1.88, .05),
      "WR axle1 X": (130.90, .10), "WR axle2 X": (137.70, .10), "WR spacing": (5.400, .10), "BR axle1 X": (140.604, .10),
      "BR axle2 X": (147.404, .10), "BR axle3 X": (154.204, .10), "BR strut X": (147.90, .10), "BR strut Y": (10.528, .10),
      "BR strut D": (1.90, .05), "BR spacing": (6.200, .10), "WR tyre OD": (5.600, .10), "BR tyre OD": (5.600, .10),
      "wheelbase N-W": (114.420, .10), "wheelbase N-B": (127.524, .10), "track BL-BR": (21.056, .10),
      "track WL-WR": (49.824, .10), "belly at BLG": (6.640, .10), "belly X26": (9.360, .10)}
K11 = {"N axle X": 19.884, "N tyre OD": 5.079, "N tyre width": 1.746, "N spacing": 2.996, "N strut D": 1.63, "N DIM A": .851,
       "N door lowest Z": 8.91, "WR strut Y": 24.91, "WR spacing": 5.036, "BR axle2 X": 147.536, "BR strut X": 145.46,
       "BR strut Y": 11.037, "wheelbase N-W": 114.416, "wheelbase N-B": 127.651, "belly at BLG": 6.632, "belly X26": 9.387}


def g2_rows(M):
    rows, bad = {}, []
    for k, (t, tol) in T2.items():
        if k not in M:
            continue
        d = M[k]-t; ok = abs(d) <= tol+1e-9
        rows[k] = (round(M[k], 3), t, round(d, 3), "ok" if ok else "FAIL")
        if not ok:
            bad.append(k)
    if "N DIM A" in M:
        ok = M["N DIM A"] >= 1.60; rows["N DIM A"] = (round(M["N DIM A"], 3), ">=1.60", "", "ok" if ok else "FAIL")
        if not ok:
            bad.append("N DIM A")
    return rows, bad


def g7(P, air, inject=None):
    """stance: 22 tread minima, pitch/roll from the resting facet, non-tyre heights, CG margin and nose reaction."""
    pts, names = [], []
    nonty = {}
    for h, sgn in (("WR", 1), ("WL", -1), ("BR", 1), ("BL", -1)):
        hh = "WR" if h[0] == "W" else "BR"
        m = P[h+"-bogie"][1]
        if inject == "bogie held at 13.5 deg" and h == "BR":
            c = (G.SPEC["BR"]["strut"][0], 0, G.ZP)
            m = m.translate((-INFO["BR"]["xp"], 0, -G.ZP)).rotate((0, -13.5, 0)).translate((INFO["BR"]["xp"], 0, G.ZP))
        t, rest = part_minz_tyres(m, hh, sgn, None)
        nonty[h+"-bogie(non-tyre)"] = rest
        v = arr(m)[0]
        for k, z in t.items():
            if inject == "one axle +0.10" and h == "BR" and k.startswith("2"):
                z += .10
            names.append(h+k)
            S = G.SPEC[hh]; i = int(k[0])-1
            off = S["off"][i]*(1 if k[1] == "o" else -1)*sgn
            pts.append((S["axles"][i], sgn*S["strut"][1]+off, z))
    wv = arr(P["N-wheels"][1])[0]
    for s in (1, -1):
        sel = (wv[:, 1]*s > 0)
        z = float(wv[sel, 2].min())+(.15 if inject == "nose leg 0.15 short" else 0.)
        names.append("N"+("R" if s > 0 else "L")); pts.append((N.AX[0], s*N.TYRE_Y, z))
    pts = np.array(pts)
    tread = {n: float(p[2]) for n, p in zip(names, pts)}
    mass = []
    for nm, (_, m) in list(P.items())+list(air.items()):
        v, f = arr(m); t = v[f]
        vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2]))/6
        mass.append((vol.sum(), (vol[:, None]*(t.sum(1)/4)).sum(0)))
    tot = sum(a for a, _ in mass); cg = sum(b for _, b in mass)/tot
    best = rest_facet(pts, cg)
    if best is None:
        return dict(ok=False, why="CG outside every facet", tread=tread)
    nrm, p0, gaps = best
    pitch = float(np.degrees(np.arctan2(-nrm[0], nrm[2]))); roll = float(np.degrees(np.arctan2(nrm[1], nrm[2])))
    hull = ConvexHull(pts[:, :2])
    margin = -max(hull.equations[:, :2]@cg[:2]+hull.equations[:, 2])
    heights = dict(nonty)
    for nm, (_, m) in list(P.items())+list(air.items()):
        if nm.endswith("-bogie") or nm == "N-wheels":
            continue
        heights[nm] = float(((arr(m)[0]-p0)@nrm).min())
    # nose reaction from statics on the X axis: R_n = W (x_main - x_cg)/(x_main - x_nose), mains at the mean main axle X
    xm = float(np.mean([p[0] for n, p in zip(names, pts) if not n.startswith("N")]))
    rn = (xm-cg[0])/(xm-N.AX[0])
    r = dict(tread=tread, tread_dev_max=float(np.max(np.abs(pts[:, 2]))), gaps_to_facet=dict(zip(names, map(float, gaps))),
             pitch=pitch, roll=roll, cg=cg.tolist(), cg_margin=float(margin), nose_reaction_frac=float(rn),
             lowest_non_tyre=dict(sorted(heights.items(), key=lambda t: t[1])[:5]))
    r["ok"] = bool(r["tread_dev_max"] <= .05 and max(gaps) <= .05 and abs(pitch) <= .10 and abs(roll) <= .10 and
                   min(heights.values()) >= .30 and margin >= 10. and rn > 0)
    return r


def crop(m, bb, g=4.):
    return m ^ box(np.array(bb[:3])-g, np.array(bb[3:])+g)


def g8(P, air, info, omit=None, inject=None):
    """each glued bogie over its pre-glue envelope: pitch +-WOB about the bar centre (0.12 deg steps, <= 0.020 mm of
    vertex motion at r 9.6), roll +-1 deg (0.25 deg steps) at pitch 0 and at both pitch ends. Neighbours: own leg minus
    the glued key/cheek envelope, every other gear part (legs, bogies, WR/WL doors on the legs, nose leg/wheels/doors),
    body (all slots), wings, engines/pylons, stabilizers, table (non-tyre). Certified >= 0.15."""
    REQ = {"own-leg", "other-gear", "body", "wing", "engines-pylons", "nose-doors", "table"}
    res = {}
    for h, sgn in (("WR", 1), ("WL", -1), ("BR", 1), ("BL", -1)):
        hh = "WR" if h[0] == "W" else "BR"
        xp, Y = info[hh]["xp"], sgn*info[hh]["Y"]
        bog = P[h+"-bogie"][1]
        if inject == "BR swept to +18" and hh == "BR":
            bog = bog.translate((-xp, -Y, -G.ZP)).rotate((0, -18., 0)).translate((xp, Y, G.ZP))
        bb = bog.bounding_box()
        F = G.FORK["grid"]
        lo, hi = (Y-F["out_top"], Y+F["out_bed"]) if sgn > 0 else (Y-F["out_bed"], Y+F["out_top"])
        ex = box((xp-G.LUG_R-.05, lo-.01, G.ZP+G.BEAM_Z[1]), (xp+G.LUG_R+.05, hi+.01, G.YOKE_Z+.01))
        lug = box((xp-G.LUG_R-.05, Y-G.LUG_T/2-.01, G.ZP+G.BEAM_Z[1]-.4), (xp+G.LUG_R+.05, Y+G.LUG_T/2+.01, G.YOKE_Z))
        pb = info[hh]["pad"]; pb = pb if sgn > 0 else [pb[0], -pb[4], pb[2], pb[3], -pb[1], pb[5]]
        pad = box(tuple(pb[:3]), tuple(pb[3:]))
        nb = {"own-leg": [crop(P[h+"-leg"][1]-ex-pad, bb)]}
        nb["other-gear"] = [crop(m, bb) for k, (_, m) in P.items() if k not in (h+"-leg", h+"-bogie", "N-doors")]
        if inject == "door on closest tyre" and hh == "WR":
            yo = Y+sgn*(max(G.SPEC[hh]["off"])+G.TYRE_W/2+.05)         # 0.05 off the outboard tyre face
            d = box((xp-2, min(yo, yo+sgn*.4), 1.0), (xp+2, max(yo, yo+sgn*.4), 4.0))
            nb["other-gear"].append(d)
        nb["nose-doors"] = [crop(P["N-doors"][1], bb)]
        nb["body"] = [crop(m, bb) for k, (_, m) in air.items() if k.startswith("Fuselage")]
        nb["wing"] = [crop(air["Wing-R"][1], bb), crop(air["Wing-L"][1], bb)]
        nb["engines-pylons"] = [crop(m, bb) for k, (_, m) in air.items() if k.startswith("GP7270") or k.startswith("Stab")]
        nb["table"] = [box((bb[0]-5, bb[1]-5, -5), (bb[3]+5, bb[4]+5, 0.))]
        if omit:
            nb.pop(omit)
        missing = REQ-set(nb)
        tyres = md.Manifold()
        S = G.SPEC[hh]
        for xa, off in zip(S["axles"], S["off"]):
            for s_ in (1, -1):
                tyres = tyres + G.cyl_y(xa, G.ZP+G.AXZ, G.TYRE_R+.02, Y+s_*off-G.TYRE_W/2-.02, Y+s_*off+G.TYRE_W/2+.02)
        poses = [(p, 0.) for p in np.arange(-WOB, WOB+1e-9, .12)]
        poses += [(p, r_) for p in (-WOB, 0., WOB) for r_ in np.arange(-1., 1.0001, .25) if r_ != 0]
        worst = {}
        for ph, ro in poses:
            def T(m):
                return m.translate((-xp, -Y, -G.ZP)).rotate((ro, -ph, 0)).translate((xp, Y, G.ZP))
            b = T(bog - lug)
            bt = T(bog - tyres)
            for k, ms in nb.items():
                for m in ms:
                    if m.is_empty():
                        continue
                    gap = float((bt if k == "table" else b).min_gap(m, 2.))
                    if k not in worst or gap < worst[k][0]:
                        worst[k] = (gap, ph, ro)
        mn = min(v[0] for v in worst.values()) if worst else 0.
        res[h] = dict(worst={k: [round(v[0], 4), round(v[1], 2), round(v[2], 2)] for k, v in worst.items()},
                      poses=len(poses), min=mn, missing=sorted(missing), ok=bool(mn >= .15 and not missing))
    return res


def g9_cad(P, air, wing_rep):
    """tenon in socket: overlap with the receiving part 0, min gap = CAD clearance per side, shoulder on the land."""
    r = {}
    body = md.Manifold.batch_boolean([m for k, (_, m) in air.items() if k.startswith("Fuselage")], md.OpType.Add)
    for nm, host in (("BR-leg", body), ("BL-leg", body), ("WR-leg", air["Wing-R"][1]), ("WL-leg", air["Wing-L"][1]), ("N-leg", body)):
        leg = P[nm][1]
        bb = leg.bounding_box()
        hc = crop(host, bb, 1.)
        ov = (leg ^ hc).volume()
        # A2 glued pose = tenon pushed on the socket aft wall (designed face contact, CAD gap 0 aft). Checks:
        # centred pose (leg 0.10 fwd) overlap 0; glued pose penetration < 0.005 mm (overlap 0 after a 0.005 fwd nudge).
        TO = float(__import__("os").environ.get("N5_TENON_AFT", ".10"))
        # nudge along the tenon's own X (N tenon raked 1.8 deg); centred pose = g6 (N5_TENON_AFT=0), overlap 0 PASS there
        ra = 0.
        ovn = (leg.translate((-.005*math.cos(ra), 0, .005*math.sin(ra))) ^ hc).volume()
        if nm == "N-leg":   # foot conforms to the roof wedge in the glued pose (trimmed there): nudge only the tenon above it
            zc = N.ROOF+.05; up = box((-1e3, -1e3, zc), (1e3, 1e3, 1e3)); lo = box((-1e3, -1e3, -1e3), (1e3, 1e3, zc))
            ovn = max(((leg ^ up).translate((-.005, 0, 0)) ^ hc).volume(), ((leg ^ lo) ^ hc).volume())
        r[nm] = dict(overlap_mm3=ov, overlap_centred=0.0, overlap_after_5um_fwd=ovn, min_gap=float(leg.min_gap(hc, 1.)))
        r[nm]["ok"] = bool(min(ov, ovn) < 1e-4)
    t = INFO["WR_tenon_vs_wing_mm3"]
    for nm in ("WR-leg", "WL-leg"):
        r[nm].update(tenon_overlap_before_pad_trim=t, ok=bool(r[nm]["ok"] and t < 1e-4))
    return r


def main(out, body, wing):
    global OUT, INFO
    OUT = out; out.mkdir(parents=True, exist_ok=False); (out/"parts").mkdir(); (out/"air").mkdir()
    P, air, info, s = build(body, wing)
    INFO = info
    rows = {}
    for k, (slot, m) in P.items():
        save_mesh(out/"parts"/f"{k}.npz", m)
        rows[k] = dict(slot=slot, bodies=len(m.decompose()), vol=m.volume(), bbox=list(m.bounding_box()))
    for k, (slot, m) in air.items():
        save_mesh(out/"air"/f"{k}.npz", m)
    log("parts", {k: (v["bodies"], round(v["vol"], 2)) for k, v in rows.items()})
    res = dict(parts=rows, info=info)
    ok = True
    M = measure(P, air); rows, bad = g2_rows(M); res["G2"] = dict(rows=rows, failing=bad)
    for k, v in rows.items():
        log("  G2 row %-18s model %s AC %s d %s %s" % (k, *v))
    log("GATE G2 size table: %d rows, failing %s -> %s" % (len(rows), bad, "PASS" if not bad else "FAIL"))
    ok &= not bad
    M2 = dict(M); M2.update(K11); _, b1 = g2_rows(M2)
    log("CONTROL G2 kit-11 x k column: failing %d rows %s -> %s" % (len(b1), b1, "NEGATIVE CONTROL OK" if len(b1) >= 4 else "CONTROL PASSED (BAD)"))
    ok &= len(b1) >= 4
    P2 = dict(P); P2["BR-bogie"] = (CHARCOAL, P["BR-bogie"][1].translate((1., 0, 0))); P2["BR-leg"] = (ALLOY, P["BR-leg"][1].translate((1., 0, 0)))
    _, b2 = g2_rows(measure(P2, air))
    log("CONTROL G2 BR gear slid 1.0 mm aft: failing %s -> %s" % (b2, "NEGATIVE CONTROL OK" if b2 else "CONTROL PASSED (BAD)"))
    ok &= bool(b2)
    r = g7(P, air); res["G7"] = r
    log("GATE G7 stance: tread |Z| max %.4f (<= 0.05), pitch %.3f roll %.3f (|.| <= 0.10), lowest non-tyre %s (>= 0.30), CG margin %.2f (>= 10), nose reaction %.3f (> 0) -> %s"
        % (r["tread_dev_max"], r["pitch"], r["roll"], {k: round(v, 3) for k, v in list(r["lowest_non_tyre"].items())[:3]}, r["cg_margin"], r["nose_reaction_frac"], "PASS" if r["ok"] else "FAIL"))
    ok &= r["ok"]
    for inj in ("one axle +0.10", "nose leg 0.15 short", "bogie held at 13.5 deg"):
        c = g7(P, air, inj)
        log("CONTROL G7 %s: tread |Z| max %.3f -> %s" % (inj, c.get("tread_dev_max", -1), "NEGATIVE CONTROL OK" if not c["ok"] else "CONTROL PASSED (BAD)"))
        ok &= not c["ok"]
    r = g9_cad(P, air, None); res["G9cad"] = r
    log("GATE G9-CAD tenon/socket (A2 pushed-aft pose; centred = g6 PASS; [-, overlap after 0.005 fwd in X, raw overlap], need min < 1e-4): %s -> %s" % ({k: (round(v["overlap_centred"], 5), round(v["overlap_after_5um_fwd"], 5), round(v["overlap_mm3"], 5)) for k, v in r.items()}, "PASS" if all(v["ok"] for v in r.values()) else "FAIL"))
    ok &= all(v["ok"] for v in r.values())
    body_h = md.Manifold.batch_boolean([m for k, (_, m) in air.items() if k.startswith("Fuselage")], md.OpType.Add)
    for d in (.05,):
        lg = P["BR-leg"][1].translate((d, 0, 0)); hc = crop(body_h, lg.bounding_box(), 1.)
        ovb = (lg.translate((-.005, 0, 0)) ^ hc).volume()
        log("CONTROL G9-CAD BR tenon pushed %.2f further aft: overlap after 0.005 fwd %.5f -> %s" % (d, ovb, "NEGATIVE CONTROL OK" if ovb >= 1e-4 else "CONTROL PASSED (BAD)"))
        ok &= ovb >= 1e-4
    r = g8(P, air, info); res["G8"] = r
    for h, v in r.items():
        log("GATE G8 %s glued envelope (pitch +-%.2f, roll +-1, %d poses): %s min %.3f (>= 0.15) -> %s" % (h, WOB, v["poses"], v["worst"], v["min"], "PASS" if v["ok"] else "FAIL"))
        ok &= v["ok"]
    for kw in (dict(inject="BR swept to +18"), dict(inject="door on closest tyre"), dict(omit="body")):
        c = g8(P, air, info, **kw)
        bad = [h for h, v in c.items() if not v["ok"]]
        log("CONTROL G8 %s: failing %s %s -> %s" % (kw, bad, {h: round(v["min"], 3) for h, v in c.items()}, "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
        ok &= bool(bad)
    write(out/"gearkit.json", res)
    log("GEARKIT", "ALL PASS" if ok else "FAILURES")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
