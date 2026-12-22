"""C02 gate: no support inside the BR/BL/N body sockets of the shipped P1, and the socket roofs bridge with both ends
anchored on the layer below.

    n5_c02.py SLICED_3MF [PLATE_INDEX] [--control OLD_SLICED_3MF]

Socket hole H = CAD socket 1.80 x 2.40 (aircraft frame) about the socket axis, mapped to the bed with the Fuselage
world transform (Rz 45 + item/component translation). Layers with aircraft Z in [land - 0.5, roof + 0.6]:
  support: support-bead footprint inside H at Z >= land (the cavity; below the land is belly support, reported), as volume (area x layer height). Gate <= 0.005 mm3 per socket.
  roof: the first layer whose model footprint covers >= 50 % of H while layer n-1 covers < 50 % (the bridge layer).
        Open area O = H - model(n-1). Every model bead of the roof layer that crosses O by > 0.30 mm must have both ends
        anchored: >= 2 pieces of (bead - O) each overlapping model(n-1) by >= 0.03 mm2. Roof coverage >= 90 % of H.
Controls (must FAIL): the published-path fb14 slice (support in the sockets); the new roof layer with one crossing bead
cut at the middle of its open span (one end left in the air)."""
import sys, io, zipfile, math, json
from pathlib import Path
import numpy as np, shapely as sh, shapely.affinity as sa
from shapely.ops import substring
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from coupon_paths import parse_gcode
from c3_slice import groups

SOCKS = {"BR": ((147.90, 10.528), 8.256, 11.856), "BL": ((147.90, -10.528), 8.256, 11.856), "N": ((20.356, 0.), 15.90, 19.526)}
HX, HY = .90, 1.20
SUP_MAX, ANCHOR, CROSS = .005, .03, .30


def load(path, k):
    with zipfile.ZipFile(path) as z:
        layers = parse_gcode(io.TextIOWrapper(z.open(f"Metadata/plate_{k}.gcode")))[0]
        _, _, objs = groups(z)
    from c3_slice import tx           # Fuselage build item transform (as n5_g9: bed = Rz45 . aircraft + item translation)
    t = tx(objs["Fuselage"][2].get("transform"))
    assert np.allclose(t[:3, :3], np.eye(3))
    return layers, t[:3, 3]


def fp(bs):
    return sh.union_all(sh.buffer([b.path for b in bs], [b.radius for b in bs])) if bs else sh.Polygon()


def hole(c, move):
    r = sh.box(c[0]-HX, c[1]-HY, c[0]+HX, c[1]+HY)
    return sa.translate(sa.rotate(r, 45, origin=(0, 0)), move[0], move[1])


def roof_check(beads, prev_model, H, cut=False):
    """each roof bead crossing the open area by > 0.30: anchored if both 0.35-mm end windows overlap model(n-1) by
    >= 0.03 mm2, or if it runs along a wall (>= 80 % of 0.05-mm samples within its radius of model(n-1))"""
    O = H.difference(prev_model)
    cross, bad, rows, done = 0, 0, [], False
    def mid_of(b):
        seg = b.path.intersection(O)
        return max(sh.get_parts(seg), key=lambda g: g.length).interpolate(.5, normalized=True)
    span = [b for b in beads if not b.auxiliary and b.path.geom_type != "Point" and b.path.intersection(O).length > CROSS]
    victim = max(span, key=lambda b: prev_model.distance(mid_of(b))) if cut and span else None
    for b in beads:
        if b.auxiliary or b.path.geom_type == "Point":
            continue
        if b.path.intersection(O).length <= CROSS:
            continue
        path = b.path
        n = max(2, int(path.length/.05))
        pts = [path.interpolate(t, normalized=True) for t in np.linspace(0, 1, n)]
        lateral = np.mean([prev_model.distance(p) <= b.radius*.5 for p in pts]) >= .8
        if b is victim:     # control: the spanning bead whose open-span middle is farthest from the walls, cut there
            path = substring(path, 0, path.project(mid_of(b))); lateral = False
        cross += 1
        L = path.length
        ends = [substring(path, 0, min(.35, L)).buffer(b.radius).intersection(prev_model).area,
                substring(path, max(0., L-.35), L).buffer(b.radius).intersection(prev_model).area]
        a = lateral or min(ends) >= ANCHOR
        rows.append((round(path.intersection(O).length, 3), round(ends[0], 3), round(ends[1], 3), bool(lateral), b.feature))
        bad += not a
    return cross, bad, rows


def gate(path, k, cut=False, verbose=True):
    layers, move = load(path, k)
    zmin = -move[2]
    ok, out = True, {}
    for name, (c, land, roof) in SOCKS.items():
        H = hole(c, move)
        sup, below, roof_rec = 0., 0., None
        prev_model, prev_cov = None, None
        for L in layers:
            za = L.z-L.h/2+zmin
            if not (land-.5 <= za <= roof+.6):
                continue
            box = H.buffer(1.5)
            loc = [b for b in L.beads if sh.intersects(sh.box(*b.bbox), box)]
            s = fp([b for b in loc if "upport" in b.feature]).intersection(H).area
            if za >= land:          # the cavity starts at the shoulder land (mouth); below it is belly support under the skin
                sup += s*L.h
            else:
                below += s*L.h
            model = fp([b for b in loc if not b.auxiliary])
            cov = model.intersection(H).area/H.area
            if roof_rec is None and prev_cov is not None and prev_cov < .5 <= cov and za > land+.5:
                cr, bad, rows = roof_check([b for b in loc if not b.auxiliary], prev_model, H, cut)
                roof_rec = dict(z_aircraft=round(za, 3), coverage=round(cov, 3), crossing=cr, unanchored=bad, beads=rows[:8])
            prev_model, prev_cov = model, cov
        g_sup = sup <= SUP_MAX
        g_roof = roof_rec is not None and roof_rec["coverage"] >= .90 and roof_rec["crossing"] > 0 and roof_rec["unanchored"] == 0
        out[name] = dict(support_mm3=round(sup, 4), support_below_land_mm3=round(below, 4), roof=roof_rec, ok=g_sup and g_roof)
        ok &= g_sup and g_roof
        if verbose:
            print("C02 %-2s support inside socket (Z >= land %.3f) %.4f mm3 (<= %.3f; below the land, under the belly skin: %.4f reported) %s | roof %s -> %s" % (
                name, land, sup, SUP_MAX, below, "PASS" if g_sup else "FAIL", roof_rec, "PASS" if g_sup and g_roof else "FAIL"), flush=True)
    return ok, out


def main():
    a = sys.argv[1:]
    ctl = None
    if "--control" in a:
        i = a.index("--control"); ctl = Path(a[i+1]); a = a[:i]+a[i+2:]
    path, k = Path(a[0]), int(a[1]) if len(a) > 1 else 1
    ok, out = gate(path, k)
    c_ok = True
    if ctl is not None:
        c1, r1 = gate(ctl, 1, verbose=False)
        print("CONTROL C02 old fb14 slice (support in sockets): support mm3 %s -> %s" % (
            {n: v["support_mm3"] for n, v in r1.items()}, "NEGATIVE CONTROL OK" if not c1 else "CONTROL PASSED (BAD)"))
        c_ok &= not c1
    c2, r2 = gate(path, k, cut=True, verbose=False)
    print("CONTROL C02 roof bead cut at its middle: unanchored %s -> %s" % (
        {n: (v["roof"] or {}).get("unanchored") for n, v in r2.items()}, "NEGATIVE CONTROL OK" if not c2 else "CONTROL PASSED (BAD)"))
    c_ok &= not c2
    print("GATE C02", "PASS" if ok and c_ok else "FAIL", flush=True)
    (path.parent/f"c02-{k}.json").write_text(json.dumps(dict(result=out, pass_=ok, controls_ok=c_ok), indent=1))
    sys.exit(0 if ok and c_ok else 1)


if __name__ == "__main__":
    main()
