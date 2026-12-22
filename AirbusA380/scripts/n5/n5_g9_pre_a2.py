"""N5 gate G9 leg key, deposited (ruling I): tenon from the sliced legs plate, socket from the sliced P1 body.
Per side clearance in X and Y = (deposited socket - deposited tenon)/2, gate 0.05..0.20; land Z from P1 vs design
(+-0.05); angle from clearance reported (free in socket: yaw = asin(2cX... ) and tilt = atan(2c/depth)).
Body sockets measured: BLG (both hands) and NLG. WLG sockets are in the wing plate (step 5).
Deposited tenon: X width = max footprint extent in bed X over the tenon layers (legs print on their outboard face, so
world X is bed X); Y (world) = deposited print height (top of last tenon layer - bottom of first).
Deposited socket: the hole of the P1 model footprint around the socket axis, rotated back into the aircraft frame
(P1 is placed Rz 45 deg + move), min extents over the socket layers 0.30 inside the mouth and the roof.
Controls: socket +0.15 per side; the tenon of the other hand (the chamfer key: the corner must collide >= 0.30);
the key rotated 180 deg (its chamfer corner on the socket's square corner).
usage: n5_g9.py P1_SLICED_DIR LEGS_PLATE_DIR GEARKIT_RUN BODY_RUN"""
import sys, io, json, zipfile, math
from pathlib import Path
import numpy as np, shapely as sh, shapely.affinity as sa, manifold3d as md
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from coupon_paths import parse_gcode
K = 1.45460
LO, HI = .05, .20


def layers_of(d):
    with zipfile.ZipFile(d/"sliced.3mf") as z:
        return parse_gcode(io.TextIOWrapper(z.open("Metadata/plate_1.gcode")))[0]


def fp(bs):
    return sh.union_all(sh.buffer([b.path for b in bs], [b.radius for b in bs])) if bs else sh.Polygon()


def load(p):
    d = np.load(p)
    return md.Manifold(md.Mesh(d["v"].astype(np.float32), d["f"].astype(np.uint32)))


def tenon(layers, leg, lay):
    """deposited tenon dims (world X, world Y) of a leg printed with Rx(rot) + offset"""
    top = leg.bounding_box()[5]
    t = leg ^ md.Manifold.cube((60, 60, 3.5-.6)).translate((leg.bounding_box()[0]-1, leg.bounding_box()[1]-1, top-3.5+.3))
    pm = t.rotate(tuple(lay["rot"])).translate(tuple(lay["offset"]))
    x0, y0, z0, x1, y1, z1 = pm.bounding_box()
    clip = sh.box(x0-.4, y0, x1+.4, y1)
    w, zs = [], []
    for L in layers:
        if L.z < z0-.3 or L.z-L.h > z1+.3:
            continue
        f = fp([b for b in L.beads if not b.auxiliary]).intersection(clip)
        if f.is_empty or f.area < .05:
            continue
        if f.bounds[2]-f.bounds[0] > (x1-x0)+.30:      # collar/shoulder layer (wider than the tenon): not tenon
            continue
        w.append(f.bounds[2]-f.bounds[0]); zs.append((L.z-L.h, L.z))
    return max(w), max(z[1] for z in zs)-min(z[0] for z in zs), dict(cad=[x1-x0, z1-z0], layers=len(w))


def socket(layers, ctr_new, z_band, move, zmin, grow=0.):
    """deposited socket hole extents in the aircraft frame at the P1 layers in z_band (new frame)"""
    c = np.array([[math.cos(math.pi/4), -math.sin(math.pi/4)], [math.sin(math.pi/4), math.cos(math.pi/4)]])
    p = c@np.asarray(ctr_new[:2])+move
    pt = sh.Point(*p)
    ex, ey = [], []
    for L in layers:
        zc = L.z-L.h/2+zmin
        if not (z_band[0] <= zc <= z_band[1]):
            continue
        f = fp([b for b in L.beads if not b.auxiliary]).intersection(pt.buffer(4.))
        hole = None
        for poly in sh.get_parts(f):
            for ring in poly.interiors:
                q = sh.Polygon(ring)
                if q.contains(pt):
                    hole = q
        if hole is None:
            hole = pt.buffer(4.).difference(f)
            hole = next((g for g in sh.get_parts(hole) if g.contains(pt)), None)
        if hole is None:
            ex.append(0.); ey.append(0.); continue
        q = sa.rotate(sa.translate(hole, -move[0], -move[1]), -45, origin=(0, 0))
        if grow:
            q = q.buffer(grow, join_style="mitre")
        b = q.bounds
        ex.append(b[2]-b[0]); ey.append(b[3]-b[1])
    return min(ex), min(ey), len(ex)


def collar_face(leg, land):
    """actual shoulder top face of the CAD leg (aircraft frame): leg section just below the land"""
    return sh.union_all([sh.Polygon(q) for q in leg.slice(land-.06).to_polygons()])


def land_z(layers, face, ctr, move, zmin, z_lo, z_hi, contact=.03, quad=.02):
    """deposited seat: the lowest P1 layer bottom in [z_lo, z_hi] with body material on the shoulder face (> contact mm2:
    first contact stops the leg). Stable seat: at that layer material in >= 3 of the 4 quadrants about the axis
    (>= quad mm2 each), so the shoulder cannot tip. Returns (seat Z, bearing fraction, quadrants with contact, rows)"""
    F = sa.translate(sa.rotate(face, 45, origin=(0, 0)), move[0], move[1])
    Q = [sa.translate(sa.rotate(face.intersection(sh.box(ctr[0]+(-3 if i & 1 else 0), ctr[1]+(-3 if i & 2 else 0),
                                                          ctr[0]+(0 if i & 1 else 3), ctr[1]+(0 if i & 2 else 3))),
                                45, origin=(0, 0)), move[0], move[1]) for i in range(4)]
    rows = []
    for L in layers:
        zb = L.z-L.h+zmin
        if zb < z_lo or zb > z_hi:
            continue
        f = fp([b for b in L.beads if not b.auxiliary])
        a = F.intersection(f).area
        rows.append((round(zb, 3), round(a/F.area, 3)))
        if a > contact:
            nq = sum(q.intersection(f).area >= quad for q in Q)
            return zb, a/F.area, nq, rows
    return float("nan"), 0., 0, rows


def make_valid_area(q, bs):
    return sh.make_valid(q).intersection(bs).area


def main():
    global BODYU
    P1, LEGS, GK, BODY = map(Path, sys.argv[1:5])
    sc = json.loads((P1/"sitecheck.json").read_text())
    move, zmin = np.array(sc["move_xy"]), sc["zmin"]
    lay = json.loads((LEGS/"layout.json").read_text())
    Lp = layers_of(P1); Ll = layers_of(LEGS)
    BODYU = md.Manifold.batch_boolean([load(p) for p in sorted((BODY/"parts").glob("Fuselage-[1-4].npz"))], md.OpType.Add).scale((K,)*3)
    socks = {"BR": dict(ctr=(147.90, 10.528), band=(8.256, 11.856), land=8.256, leg="BR-leg"),
             "BL": dict(ctr=(147.90, -10.528), band=(8.256, 11.856), land=8.256, leg="BL-leg"),
             "N": dict(ctr=(20.356, 0.), band=(15.90, 19.526), land=15.90, leg="N-leg")}
    res, ok = {}, True
    for k, s in socks.items():
        leg = load(GK/"parts"/(s["leg"]+".npz"))
        tx, ty, ti = tenon(Ll, leg, lay[s["leg"]])
        sx, sy, n = socket(Lp, s["ctr"], (s["band"][0]+.3, s["band"][1]-.3), move, zmin)
        cx, cy = (sx-tx)/2, (sy-ty)/2
        depth = 3.5
        yaw = math.degrees(math.asin(min(1., 2*min(cx, cy)/2.2))) if min(cx, cy) > 0 else 0.
        tilt = math.degrees(math.atan(2*max(cx, cy)/depth)) if max(cx, cy) > 0 else 0.
        face = collar_face(leg, s["land"]).difference(sh.union_all([sh.Polygon(q) for q in leg.slice(s["land"]+.15).to_polygons()]))
        lz, bearing, nq, rows = land_z(Lp, face, s["ctr"], move, zmin, s["land"]-.6, s["land"]+.4)
        # CAD seat: quadrants of the shoulder face the body touches just above the land (the deposited seat must have
        # contact in every one of them; BLG collars sit on a curved belly, so the CAD seat is not a full ring)
        bs = sh.union_all([sh.Polygon(q) for q in BODYU.slice(s["land"]+.06).to_polygons()]) if True else None
        cq = [face.intersection(sh.box(s["ctr"][0]+(-3 if i & 1 else 0), s["ctr"][1]+(-3 if i & 2 else 0),
                                       s["ctr"][0]+(0 if i & 1 else 3), s["ctr"][1]+(0 if i & 2 else 3))) for i in range(4)]
        ncad = sum(make_valid_area(q, bs) >= .02 for q in cq)
        g_cl = LO <= cx <= HI and LO <= cy <= HI; g_z = abs(lz-s["land"]) <= .05 and nq >= ncad and ncad >= 2; g_ang = yaw <= .5
        g = g_cl and g_z and g_ang
        print("G9 %-2s shoulder face %.2f mm2: first body contact at Z %.3f (design %.3f +-0.05), bearing %.0f%%, contact in %d/4 quadrants (CAD body touches %d, need all and >= 2); "
              "contact profile %s" % (k, face.area, lz, s["land"], 100*bearing, nq, ncad, rows[-4:]))
        print("G9 %-2s clearance %s | shoulder Z %s | angle (free yaw with shoulder seated) %.2f deg <= 0.5 %s"
              % (k, "PASS" if g_cl else "FAIL", "PASS" if g_z else "FAIL", yaw, "PASS" if g_ang else "FAIL (dispute)"))
        res[k] = dict(tenon=[tx, ty], tenon_cad=ti, socket=[sx, sy], socket_layers=n, clear=[cx, cy], land=lz, bearing=bearing, quadrants=nq, quadrants_cad=ncad,
                      land_design=s["land"], yaw_free_deg=yaw, tilt_free_deg=tilt, ok=g)
        ok &= g
        print("G9 %-2s deposited tenon %.3f x %.3f, socket %.3f x %.3f (%d layers) -> clearance/side X %.3f Y %.3f (0.05..0.20); "
              "land Z %.3f vs %.3f (+-0.05); free yaw %.2f deg, free tilt %.2f deg -> %s"
              % (k, tx, ty, sx, sy, n, cx, cy, lz, s["land"], yaw, tilt, "PASS" if g else "FAIL"), flush=True)
    # controls on BR: socket +0.15 per side; other-hand tenon / key rotated 180 deg (chamfer corner vs square corner)
    k, s = "BR", socks["BR"]
    sx, sy, _ = socket(Lp, s["ctr"], (s["band"][0]+.3, s["band"][1]-.3), move, zmin, grow=.15)
    tx, ty = res[k]["tenon"]
    c1 = not (LO <= (sx-tx)/2 <= HI and LO <= (sy-ty)/2 <= HI)
    print("CONTROL G9 socket +0.15 per side: clearance X %.3f Y %.3f -> %s" % ((sx-tx)/2, (sy-ty)/2,
          "NEGATIVE CONTROL OK" if c1 else "CONTROL PASSED (BAD)"))
    c3 = not (abs(res[k]["land"]-(s["land"]+.2)) <= .05)
    print("CONTROL G9 shoulder land moved +0.20 (design Z %.3f, deposited %.3f) -> %s"
          % (s["land"]+.2, res[k]["land"], "NEGATIVE CONTROL OK" if c3 else "CONTROL PASSED (BAD)"))
    legBR = load(GK/"parts"/"BR-leg.npz")
    f14 = sh.Point(*s["ctr"]).buffer(1.40, 128).difference(sh.union_all([sh.Polygon(q) for q in legBR.slice(s["land"]+.15).to_polygons()]))
    z14, _, q14, _ = land_z(Lp, f14, s["ctr"], move, zmin, s["land"]-.6, s["land"]+.4)
    c4 = not (abs(z14-s["land"]) <= .05 and q14 >= res["BR"]["quadrants_cad"])
    print("CONTROL G9 kit collar r1.40 (counterbore clearance 0.10): first contact Z %.3f, %d/4 quadrants -> %s"
          % (z14, q14, "NEGATIVE CONTROL OK" if c4 else "CONTROL PASSED (BAD)"))
    # key, CAD sections at mid-tenon depth: BR tenon rotated 180 deg about the strut axis, and the other-hand (BL)
    # tenon placed in the BR socket; penetration = deepest point of (tenon - socket) from the socket wall
    sk = load(BODY/"sockets-old.npz").scale((K,)*3)
    zm = s["band"][0]+1.75
    S = sh.union_all([sh.Polygon(q) for q in sk.slice(zm).to_polygons()])
    S = next(g for g in sh.get_parts(S) if g.contains(sh.Point(*s["ctr"])))
    T = sh.union_all([sh.Polygon(q) for q in load(GK/"parts"/"BR-leg.npz").slice(zm).to_polygons()])
    pen = {}
    for nm, T2 in (("rotated 180", sa.rotate(T, 180, origin=s["ctr"])), ("other hand", sa.scale(T, 1, -1, origin=s["ctr"]))):
        d = T2.difference(S)
        pts = [pt for g in sh.get_parts(d) for pt in g.exterior.coords]
        pen[nm] = max((S.exterior.distance(sh.Point(pt)) for pt in pts), default=0.)
    base = T.difference(S).area
    c2 = base < 1e-6 and all(v >= .30 for v in pen.values())
    ov = min(pen.values())
    print("CONTROL G9 key (CAD, z %.2f): own tenon outside socket %.2e mm2; penetration %s (>= 0.30) -> %s"
          % (zm, base, {k: round(v, 3) for k, v in pen.items()}, "NEGATIVE CONTROL OK" if c2 else "CONTROL PASSED (BAD)"))
    print("NEGATIVE CONTROL", "OK" if c1 and c2 and c3 and c4 else "FAILED")
    print("GATE G9 deposited (BLG, NLG)", "PASS" if ok else "FAIL")
    (P1.parent/"g9.json").write_text(json.dumps(res, indent=1, default=float))
    sys.exit(0 if ok and c1 and c2 and c3 and c4 else 1)


if __name__ == "__main__":
    main()
