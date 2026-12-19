"""SG01 simple main gear (WR wing truck, BR body truck; left by mirror).

Aircraft millimetres, right-hand frame (+Y outboard right). Per unit:
one host bracket, one leg with an integral level bogie, integral trunnion
pins and a flexure detent, the paired-04 rotors snapped into open journals,
and at most two door panels with integral hinge pins.
Hosts are the real fair-06 shell and the real finished wings, loaded as
c3_axles.clearance() loads them.  No other script is edited.
"""
import io
import json
import sys
import time
import zipfile
from pathlib import Path

import manifold3d as md
import numpy as np
import shapely as sh
from scipy.spatial.transform import Rotation

from c2_geometry import array_mesh, read, ref, save_mesh, solid, write
from c3_axles import envelopes, fold
from c3_interfaces import sweep
from c3_bays import stations
from c3_detail import arr, box, mm, union

R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
BODY = R/"fair-06"
PAIRED = R/"paired-04"


def log(out, msg):
    line = time.strftime("%F %T ") + msg
    print(line, flush=True)
    with open(out/"progress.txt", "a") as f:
        f.write(line + "\n")


def hosts(cache=None):
    """Shell region and right wing exactly as c3_axles.clearance() builds them."""
    if cache and (cache/"host-hull.npz").exists():
        return array_mesh(cache/"host-hull.npz"), array_mesh(cache/"host-wing.npz")
    rec = read(BODY/"one-piece.json")
    frozen = read(ref(*read(BODY.parent/"inputs.json")["frozen"])[0])
    layout = read(ref(*frozen["layout"])[0])["groups"]
    shell = [array_mesh(ref(*s["mesh"])[0]) for s in rec["slots"].values()]
    hull = union([p ^ box((80, -13, -1), (122, 13, 24)) for p in shell])
    name = "Wing-R"
    wing = solid(Path(ref(*frozen["bed"][name+"-3.stl"])[0]))
    wing = wing.translate(-np.asarray(layout[name]["offset"])).rotate(-np.asarray(layout[name]["rotation"]))
    wing = wing ^ box((80, -23, -1), (122, 23, 24))
    if cache:
        save_mesh(cache/"host-hull.npz", hull)
        save_mesh(cache/"host-wing.npz", wing)
    return hull, wing


def draw(path, layers, lo, hi, px=40, title=""):
    """layers: [(geometry, fill rgb)] in a 2D frame; +second axis up."""
    from PIL import Image, ImageDraw
    w, h = int((hi[0]-lo[0])*px), int((hi[1]-lo[1])*px)
    im = Image.new("RGB", (w, h+20), "white")
    d = ImageDraw.Draw(im)

    def P(c):
        c = np.asarray(c)
        return [(float((a-lo[0])*px), float(h-(b-lo[1])*px)+20) for a, b in c]
    for geom, fill in layers:
        for g in sh.get_parts(geom):
            if g.geom_type == "Polygon" and not g.is_empty:
                d.polygon(P(g.exterior.coords), fill=fill, outline=(0, 0, 0))
                for r in g.interiors:
                    d.polygon(P(r.coords), fill="white", outline=(0, 0, 0))
            elif g.geom_type in ("LineString", "LinearRing"):
                d.line(P(g.coords), fill=fill, width=2)
    for v in range(int(np.ceil(lo[0])), int(hi[0])+1):
        d.line(P([(v, lo[1]), (v, lo[1]+.3)]), fill=(120, 120, 120))
    for v in range(int(np.ceil(lo[1])), int(hi[1])+1):
        d.line(P([(lo[0], v), (lo[0]+.3, v)]), fill=(120, 120, 120))
    d.text((4, 2), title, fill=(0, 0, 0))
    im.save(path)


def yz(m, x):
    # Rotate so +X becomes +Z, then slice: point (x,y,z) -> (?), keep (y, z).
    T = np.array([[0., 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])  # new=(y,z,x)
    return sh.MultiPolygon([sh.Polygon(p) for p in m.transform(T).slice(x).to_polygons()]).buffer(0)


def xz(m, y):
    T = np.array([[1., 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]])  # new=(x,z,-y), proper rotation
    return sh.MultiPolygon([sh.Polygon(p) for p in m.transform(T).slice(-y).to_polygons()]).buffer(0)


def probe(out):
    out.mkdir(parents=True, exist_ok=True)
    hull, wing = hosts(out)
    log(out, "probe: hosts loaded")
    for label, f, lo, hi in (("W-yz-x92.33", lambda m: yz(m, 92.3278), (0, -1), (23, 16)),
                             ("B-yz-x100", lambda m: yz(m, 100.), (0, -1), (23, 24)),
                             ("B-xz-y7.24", lambda m: xz(m, 7.2377), (84, -1), (120, 24)),
                             ("W-xz-y16", lambda m: xz(m, 16.), (84, -1), (120, 16))):
        a, b = f(hull), f(wing)
        print(label, "hull", a.bounds, "wing", b.bounds, flush=True)
        draw(out/("probe-"+label+".png"), [(a, (200, 200, 200)), (b, (150, 180, 230))], lo, hi, title=label)


def turn(m, pivot, axis, deg):
    rot = Rotation.from_rotvec(np.deg2rad(deg)*np.asarray(axis)).as_matrix()
    return m.translate(-np.asarray(pivot)).transform(np.c_[rot, pivot])


def capsule(a, b, r, n=32):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return md.Manifold.hull(union([md.Manifold.sphere(r, n).translate(a), md.Manifold.sphere(r, n).translate(b)]))


def blockers(out):
    """Measure whether the prescribed pivots admit the SG01 concept."""
    out.mkdir(parents=True, exist_ok=True)
    hull, wing = hosts(out/"probe")
    rows = {}
    # W: where is the real wing skin relative to the prescribed pivot?
    _, P, A, _ = stations("W")
    T = np.array([[0., 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]])
    cut = sh.MultiPolygon([sh.Polygon(p) for p in wing.transform(T).slice(P[0]).to_polygons()]).buffer(0)
    line = sh.LineString([(P[1], -1), (P[1], 30)]).intersection(cut)
    rows["W_wing_at_pivot_y_z_span"] = list(sh.get_coordinates(line)[:, 1].round(4))
    full = hull + wing
    # The thinnest admissible strut: 0.45 mm radius capsule from the
    # trunnion to the bogie top, 1 mm wide in x (stations x of the truck).
    centres, _, _, _ = stations("W")
    foot = np.array([np.mean([c[0] for c in centres]), centres[0][1], centres[0][2]+.8])
    strut = capsule(P, foot, .45)
    down, stow = (strut ^ full).volume(), (turn(strut, P, A, -90.) ^ full).volume()
    swept = union([turn(strut, P, A, -d) for d in np.linspace(0, 90, 46)])
    hit = swept ^ full
    rows["W_min_strut"] = dict(radius_mm=.45, pivot=P.tolist(), foot=foot.tolist(),
                               down_overlap_mm3=down, stowed_overlap_mm3=stow,
                               swept_overlap_mm3=hit.volume(), hull_overlap_mm3=(swept ^ hull).volume(),
                               wing_overlap_mm3=(swept ^ wing).volume(),
                               overlap_bounds=np.asarray(hit.bounding_box()).round(3).tolist(),
                               fold=fold(strut, full, P, A, -90.))
    print("W", rows["W_wing_at_pivot_y_z_span"], rows["W_min_strut"], flush=True)
    # B: sign of the table-load moment about the fold axis.
    for kind in "WB":
        centres, P, A, _ = stations(kind)
        c = np.mean(centres, axis=0) - [0, 0, 1.925]
        m = np.cross(c - P, [0, 0, 1.])
        rows[kind+"_load_moment_per_N"] = dict(contact_centroid=c.tolist(), moment_about_axis_Nmm=float(m @ A),
                                              fold_sign=-1, presses_down_stop=bool(np.sign(m @ A) != -1))
        print(kind, rows[kind+"_load_moment_per_N"], flush=True)
    # Image: W section at the truck centre with the strut down and stowed.
    lay = [(yz(hull, P[0]) if False else yz(hull, 92.3278), (200, 200, 200)), (cut, (150, 180, 230)),
           (yz(strut, 92.3278), (220, 60, 60)), (yz(turn(strut, *stations("W")[1:3], -90.), 92.3278), (240, 140, 40))]
    draw(out/"blocker-W-section-x92.33.png", lay, (0, -1), (23, 16),
         title="WR x=92.33: hull grey, Wing-R blue, min strut r0.45 down red / stowed orange; pivot (16,11.4)")
    write(out/"blockers.json", rows)
    return rows


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "blockers":
        blockers(Path(sys.argv[2]))
    if mode == "probe":
        probe(Path(sys.argv[2]))


# ---------------------------------------------------------------- SG01 build
from shapely.geometry.polygon import orient

FIT = .15          # bearing clearance per side (deposited-fit evidence)
E_PLA = 3500.      # MPa


def frame(A):
    """e3 = fold axis, e2 = up projected normal to it, e1 = e2 x e3 (right-handed)."""
    e3 = np.asarray(A, float)/np.linalg.norm(A)
    e2 = np.array([0, 0, 1.]) - e3[2]*e3
    e2 /= np.linalg.norm(e2)
    return np.cross(e2, e3), e2, e3


def slab(poly, a0, a1, P, E):
    """Extrude a local (u, w) shapely profile along e3 over axial [a0, a1] from P."""
    polys = getattr(poly, "geoms", [poly])
    rings = []
    for p in polys:
        p = orient(p, 1.)
        rings.append(np.asarray(p.exterior.coords)[:-1])
        rings += [np.asarray(i.coords)[:-1] for i in p.interiors]
    m = md.CrossSection(rings).extrude(a1-a0)
    e1, e2, e3 = E
    return m.transform(np.c_[np.c_[e1, e2, e3], np.asarray(P)+a0*e3])


def sector(r0, r1, f0, f1, n=96):
    f = np.deg2rad(np.linspace(f0, f1, n))
    out = np.c_[r1*np.cos(f), r1*np.sin(f)]
    inn = np.c_[r0*np.cos(f[::-1]), r0*np.sin(f[::-1])] if r0 > 0 else np.zeros((1, 2))
    return sh.Polygon(np.vstack([out, inn])).buffer(0)


def polar(r, f):
    return (r*np.cos(np.deg2rad(f)), r*np.sin(np.deg2rad(f)))


def detent_parts(fn, flank=60., rc=1.30, rt=1.45, land=.20, gap_deg=1.5, arm=(.65, 1.10), free_deg=154., spoke_deg=40.):
    """Leg arm+tooth and fixed collar in the detent slab (local profiles).

    Folding decreases the local angle by 90 deg. Tooth at fn when down, fn-90 stowed.
    The collar inner arc (rc) is the ride surface; its two chamfered ends are the
    detent flanks matched to the tooth flanks."""
    t = 1/np.tan(np.deg2rad(flank))
    half = lambda r: (land/2 + (rt-r)*t)/r*180/np.pi        # tooth half angle at radius r
    tooth = sh.Polygon([polar(arm[1]-.05, fn-half(arm[1]-.05)), polar(rt, fn-half(rt)),
                        polar(rt, fn+half(rt)), polar(arm[1]-.05, fn+half(arm[1]-.05))])
    a = sector(arm[0], arm[1], fn-half(arm[1])+0, fn+free_deg+spoke_deg)
    spoke = sector(.30, arm[1], fn+free_deg, fn+free_deg+spoke_deg)
    leg = union_poly([a, spoke, tooth])
    lo, hi = fn-90+half(rc)+gap_deg, fn-half(rc)-gap_deg              # chamfer feet on rc
    dt = (rt-rc)*t/((rc+rt)/2)*180/np.pi
    ring = [polar(rc, f) for f in np.linspace(lo, hi, 64)]
    ring += [polar(rt, hi+dt)] + [polar(3.2, f) for f in np.linspace(hi+dt, lo-dt, 64)] + [polar(rt, lo-dt)]
    collar = sh.Polygon(ring).buffer(0)
    stop = sector(rc, 3.2, fn+half(rc)+gap_deg, fn+half(rc)+gap_deg+30)
    rm, tt = sum(arm)/2, arm[1]-arm[0]
    return leg, collar, stop, dict(tooth_deg=[fn, fn-90], collar_deg=[lo, hi], chamfer_deg=dt, flank_deg=flank,
                                   arm_r=list(arm), arm_t=tt, free_len=rm*np.deg2rad(free_deg), bump=rt-rc)


def clean(m):
    """Drop zero-volume slivers left by coincident slab faces; keep real bodies."""
    # compose, not union: a union re-creates zero-volume shells at coincident faces (the
    # run-2 leg reloaded as 19 pieces and failed c3_cradle.conditioned()).
    # The in-memory union keeps zero-volume sheets pinched onto the solid (decompose() = 1,
    # genus 21). They only separate when the exported mesh is reloaded without merge vectors,
    # exactly as the saved NPZ is read. Drop them there, so the saved part is the solid alone.
    a = m.to_mesh64()
    r = md.Manifold(md.Mesh64(a.vert_properties[:, :3].astype("d"), a.tri_verts.astype("u8")))
    return md.Manifold.compose([b for b in r.decompose() if b.volume() > 1e-4])


def union_poly(ps):
    return sh.unary_union(ps).buffer(0)


def detent_numbers(info, b, static_Nmm):
    L, t, d = info["free_len"], info["arm_t"], info["bump"]
    I = b*t**3/12
    k = 3*E_PLA*I/L**3
    F = k*d
    T = F*np.tan(np.deg2rad(info["flank_deg"]))*1.30        # mu = 0 (conservative)
    return dict(width_mm=b, length_mm=L, thick_mm=t, bump_mm=d, strain=1.5*t*d/L**2, k_N_per_mm=k,
                radial_N=F, release_Nmm_mu0=T, static_Nmm=static_Nmm, ratio=T/static_Nmm)


def journal(cx, y, jw, z=1.925, bore=.75, outer=1.35, mouth=1.0):
    ring = (md.Manifold.cylinder(jw, outer, outer, 96) - md.Manifold.cylinder(jw+.2, bore, bore, 96).translate((0, 0, -.1)))
    ring = ring.rotate((-90, 0, 0)).translate((cx, y-jw/2, z))
    return ring - box((cx-mouth/2, y-jw, z-2), (cx+mouth/2, y+jw, z))


def rotor_cache(out):
    d = out/"rotors"
    if not (d/"done").exists():
        d.mkdir(parents=True, exist_ok=True)
        solids, _ = envelopes(PAIRED)
        for k, m in solids.items():
            save_mesh(d/(k+".npz"), m)
        (d/"done").write_text(" ".join(solids))
    return {k: array_mesh(d/(k+".npz")) for k in (d/"done").read_text().split()}


def body_unit(out):
    """BR: bracket keyed to the forward-box roof and forward wall, leg with level
    3-axle bogie, inboard trunnion pin, detent slab; rotors BR1-3 in open journals."""
    c, P, A, _ = stations("B")
    E = frame(A)
    yb, jw = c[0][1], 2.1
    hub = dict(pin=(-4.0, -2.8), bridge=(-2.8, -2.6), det=(-2.6, -1.0), disc=(-.85, 1.0))
    circ = lambda r: sh.Point(0, 0).buffer(r, 64)
    fn = 135.
    # Run 3: spoke 40 -> 100 deg so the arm-to-core neck is >= 0.69 mm (0.31 at 40 deg did not
    # deposit; the arm printed as its own body). The free arc (154 deg) and r <= 1.10 are unchanged.
    dleg, collar, stop, info = detent_parts(fn, spoke_deg=100.)
    # ---- leg (down pose)
    rigid = [box((c[0][0]-1.35, yb-jw/2, 2.95), (c[-1][0]+1.35, yb+jw/2, 3.95)),
             box((P[0]-.65, yb-.35, 3.5), (P[0]+.65, yb+jw/2, P[2])),
             slab(circ(.9), *hub["disc"], P, E),
             slab(circ(.45), hub["det"][0]-.05, hub["disc"][0]+.05, P, E)]   # Run 3: 0.05 overlaps, no coplanar ends
    rigid += [journal(x, yb, jw) for x, _, _ in c]
    # Run 3: the pin ran 0.05 into the detent slab. Coplanar ends at a -2.6 left zero-volume
    # shells that reload as 9 extra pieces.
    pin = slab(circ(.5), hub["pin"][0], hub["det"][0]+.05, P, E)
    tooth_free = slab(dleg.difference(sh.Point(0, 0).buffer(1.15, 64)).buffer(0) if False else
                      union_poly([sector(.65, 1.10, fn-14, fn+254), sector(.30, 1.10, fn+154, fn+254)]), *hub["det"], P, E)
    detent_leg = slab(dleg, *hub["det"], P, E)
    leg = clean(union(rigid + [pin, detent_leg]))
    # ---- bracket (fixed)
    att = sh.box(-.6, 1.0, .6, 3.2)
    cheek = union_poly([circ(1.25).difference(circ(.5+FIT)).difference(sh.box(-.425, -2, .425, 0)), att, sector(1.0, 3.2, -30, 25), sector(1.30, 3.2, -30, 25)])
    band = sector(1.6, 3.2, fn-12, fn+15)
    # The bridge slab only meets the pin; it stays outside the arm (r 1.10+0.15) and the
    # tooth sweep (fn-90-10 .. fn+10 deg); a forward band joins it to the collar.
    bridge = sector(1.30, 3.2, -30, 25)
    fwd = sector(1.6, 3.2, 10, 55)
    raw = union([slab(cheek, *hub["pin"], P, E), slab(bridge, hub["pin"][1]-.05, hub["det"][0]+.05, P, E),
                 slab(union_poly([collar, stop, band, fwd]), *hub["det"], P, E)])
    # Run 3: top clipped flat at y 6.30 (print z = y): the tilted slab end above it printed
    # as an isolated 0.16 mm2 last layer.
    raw = (raw + box((98.23, 3.0, 14.25), (99.0, 6.3, 15.3))) ^ box((98.23, 2.87, 9.), (104.10, 6.30, 14.8+.5))
    hull, _ = hosts(out/"probe")
    bracket = clean(raw - hull)
    rot = rotor_cache(out)
    rotors = {k: rot[k].translate(xyz) for k, xyz in zip(("BR1", "BR2", "BR3"), c)}
    return dict(P=P, A=A, E=E, leg=leg, rigid=union(rigid), pin=pin, detent_leg=detent_leg, arm=tooth_free,
                bracket=bracket, rotors=rotors, info=info, hub=hub, hull=hull, rot=rot)


def run_body(out):
    out.mkdir(parents=True, exist_ok=True)
    U = body_unit(out)
    P, A = U["P"], U["A"]
    parts = out/"parts"
    parts.mkdir(exist_ok=True)
    rows = dict(unit="BR")
    for k in ("leg", "bracket"):
        m = U[k]
        save_mesh(parts/f"{k}-BR.npz", m)
        m.to_mesh() and _stl(parts/f"{k}-BR.stl", m)
        rows[k + "_conditioned"] = reload_gate(out, parts/f"{k}-BR.npz", k)
        rows[k] = dict(volume_mm3=m.volume(), bodies=len(m.decompose()), bounds=np.asarray(m.bounding_box()).round(3).tolist())
    rows["part_count"] = dict(BR=2+3, BL="mirror of BR", doors=0, rotors="paired-04 BR1-3 (existing prints)")
    log(out, f"BR parts saved: leg {rows['leg']['bodies']} body, bracket {rows['bracket']['bodies']} body")
    write(out/"parts.json", rows)
    return U, rows


def reload_gate(out, npz, name):
    """Saved part must reload as one body and pass c3_cradle.conditioned() unchanged."""
    from c3_cradle import conditioned
    m = array_mesh(npz)
    try:
        n = len(conditioned(m).decompose())
        ok = n == 1 and len(m.decompose()) == 1
        msg = "bodies %d -> %d" % (len(m.decompose()), n)
    except ValueError as e:
        ok, msg = False, str(e)[:80]
    log(out, "GATE reload+conditioned %s: %s -> %s" % (name, msg, "PASS" if ok else "FAIL"))
    if not ok:
        raise ValueError(("conditioned", name, msg))
    return dict(reload_bodies=len(m.decompose()), conditioned="PASS")


def _stl(path, m):
    v, f = arr(m)
    t = v[f]
    n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(f), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, t
    with open(path, "wb") as fh:
        fh.write(b"SG01".ljust(80, b" "))
        fh.write(np.uint32(len(f)).tobytes())
        fh.write(rec.tobytes())


def gates_body(out):
    U, rows = run_body(out)
    P, A = U["P"], U["A"]
    hull, bracket, rot = U["hull"], U["bracket"], U["rot"]
    cw, Pw, Aw, _ = stations("W")
    w_down = union([rot[k].translate(x) for k, x in zip(("WR1", "WR2"), cw)])
    w_stow = turn(w_down, Pw, Aw, -90.)
    moving = union([U["rigid"]] + list(U["rotors"].values()))
    G = {}
    G["fold_BR_first"] = fold(moving, union([hull, bracket, w_down]), P, A, -90.)
    G["fold_arm_vs_bracket"] = fold(U["arm"], bracket, P, A, -90.)
    G["fold_leg_vs_hull_only"] = fold(U["leg"], hull, P, A, -90.)
    G["pin_bore_gap_down"] = U["pin"].min_gap(bracket, .6)
    # The tooth is the intended contact: overlap with the collar along the fold.
    ov = [(turn(U["detent_leg"], P, A, -d) ^ bracket).volume() for d in np.linspace(0, 90, 91)]
    G["tooth_collar_overlap_mm3"] = dict(at_0=ov[0], max=max(ov), at_90=ov[-1], argmax_deg=int(np.argmax(ov)))
    ok = G["fold_BR_first"]["lower_mm"] >= .15 and G["fold_arm_vs_bracket"]["lower_mm"] >= .15
    log(out, "GATE fold BR-first lower_mm %.3f arm %.3f -> %s" % (G["fold_BR_first"]["lower_mm"], G["fold_arm_vs_bracket"]["lower_mm"], "PASS" if ok else "FAIL"))
    G["wrong_order_W_stowed_first_fact"] = fold(moving, union([hull, bracket, w_stow]), P, A, -90.)
    neg = fold(moving, union([hull, bracket, w_down]), P, A, +90.)
    G["NEG_fold_sense_reversed"] = neg
    nok = neg["lower_mm"] < .15 - .10
    log(out, "NEGATIVE CONTROL %s: fold sense reversed (+90) lower_mm %.3f; wrong order (WR stowed first) lower_mm %.3f (no B-W conflict)"
        % ("OK" if nok else "FAILED", neg["lower_mm"], G["wrong_order_W_stowed_first_fact"]["lower_mm"]))
    # Insertion from below.
    ins = {}
    ins["leg_into_bracket"] = sweep(U["leg"].translate((0, 0, -6)), bracket, (0, 0, 6))
    ins["leg_into_hull"] = sweep(U["leg"].translate((0, 0, -6)), hull, (0, 0, 6))
    ins["pin_only_into_bracket"] = sweep(U["pin"].translate((0, 0, -6)), bracket, (0, 0, 6))
    c = stations("B")[0]
    ins["BR2_into_journal"] = sweep(U["rotors"]["BR2"].translate((0, 0, -3)), U["leg"], (0, 0, 3))
    filled = U["leg"] + md.Manifold.cylinder(2.1, .75, .75, 96).rotate((-90, 0, 0)).translate((c[1][0], c[1][1]-1.05, 1.925)) \
        + box((c[1][0]-.5, c[1][1]-1.05, .6), (c[1][0]+.5, c[1][1]+1.05, 1.925))
    ins["NEG_BR2_into_filled_journal"] = sweep(U["rotors"]["BR2"].translate((0, 0, -3)), filled, (0, 0, 3))
    a, b = ins["BR2_into_journal"]["full_swept_intersection_mm3"], ins["NEG_BR2_into_filled_journal"]["full_swept_intersection_mm3"]
    log(out, "insertion BR2 snap %.4f mm3; NEGATIVE CONTROL %s: filled journal %.4f mm3" % (a, "OK" if b > 5*a + .05 else "FAILED", b))
    G["insertion"] = ins
    sn = dict(journal=dict(mouth=1.0, shaft_d=1.186, bump=.093, t=.6, L=1.05*np.deg2rad(77.4+61.6), strain=1.5*.6*.093/(1.05*np.deg2rad(139))**2),
              cheek=dict(mouth=.85, pin_d=1.0, bump=.075, t=.6, L=.95*np.deg2rad(50.8+63.4), strain=1.5*.6*.075/(.95*np.deg2rad(114.2))**2))
    G["snaps"] = sn
    G["detent"] = detent_numbers(U["info"], 1.6, .6*1.401)
    G["detent_W_ref"] = detent_numbers(U["info"], 1.6, .6*1.126)
    G["detent_geometry"] = U["info"]
    G["load_moment_BR_Nmm_per_N"] = -1.401
    write(out/"gates-BR.json", G)
    # Image: xz at y 7.2377, down (red) and stowed (orange) leg, hull grey, bracket blue, W truck green.
    y = 7.2377
    lay = [(xz(hull, y), (200, 200, 200)), (xz(bracket, y-2.9), (90, 120, 230)), (xz(w_down, 6.5), (80, 170, 80)),
           (xz(union([U["leg"]] + list(U["rotors"].values())), y), (220, 60, 60)),
           (xz(turn(union([U["leg"]] + list(U["rotors"].values())), P, A, -90.), y), (240, 150, 40))]
    draw(out/"BR-section-y7.24.png", lay, (86, -1), (118, 23),
         title="BR xz y7.24: hull grey, bracket(y4.3) blue, leg+rotors down red / stowed orange, WR down green")
    return G


DOOR_INSET = .25
DOOR_GAP = FIT     # closed edge gap (run 9: 0.20)
HINGE_FIX = {}     # run 9: fixed hinge (y, z) per door
OPEN_DEG = {}      # run 9: outboard 90 with an integral stop lug
AFT_CARVE = set()  # run 9: doors with the aft-wall -x carve
SLICE_DIR, SLICE_POSE = "slice", {"door_inboard": (-4, 0, 0)}   # run 9: -4 deg tilt (0 deg: pin underside isolated at layer 2)
DOORS_ONLY = set()  # R5b: rebuild only these doors
STEP_CARVE = False  # run 8 variant: step-corner carve grown in +x
HINGE_Y = {}       # per-door hinge y override (run 7 variant)
BORE_X0 = 101.05   # inboard bore start: stand socket ends x 99.66, wall >= 0.8 + r 0.55


def doors_body(out, U):
    """Two BR belly panels cut from the fair-06 uncut skin over the BR opening (aft well +
    forward box), 0.15 mm edge gap, split at y 5.75, integral hinge pins along x at the
    outer edges. Hinge bores in the host need the next body build: saved as a cutter."""
    skin = array_mesh(BODY/"uncut-detailed-support.npz")
    t, g = .8, DOOR_GAP
    foot = sh.unary_union([sh.box(104., .57, 115.30, 9.93), sh.box(98.23, 2.87, 104.10, 8.62)]).buffer(-g, join_style=2)
    ys = 5.75
    halves = dict(inboard=foot.intersection(sh.box(90, -1, 120, ys-g/2)), outboard=foot.intersection(sh.box(90, ys+g/2, 120, 20)))
    band = skin - skin.translate((0, 0, t))
    # Keep 0.15 mm from the tapered outboard well walls too (c3_bays.wells section, offset in).
    aft = sh.Polygon([(.57, 0), (9.93, 0), (9.93, 7.3), (9.05, 10), (8.45, 13.25), (8.24, 20.8), (7.69, 21.5), (.57, 21.5)]).buffer(-g, join_style=2)
    inner = slab(aft, 104.+g, 115.30-g, (0, 0, 0), (np.array([0., 1, 0]), np.array([0, 0, 1.]), np.array([1., 0, 0]))) \
        + box((98.23+g, 2.87+g, -1), (104.35, 8.62-g, 14.8-g))
    panels, hinge, cutters = {}, {}, []
    for k, poly in halves.items():
        if DOORS_ONLY and k not in DOORS_ONLY:
            continue
        prism = slab(poly, 0., 9., (0, 0, 0), (np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.])))
        pnl = clean(band ^ prism ^ inner)
        x0, y0, z0, x1, y1, z1 = np.asarray(pnl.bounding_box())
        # hinge line along x at the outer edge, 0.40 in from the edge, at the panel mid-skin
        yh = (poly.bounds[1]+.40) if k == "inboard" else (poly.bounds[3]-.40)
        if HINGE_Y.get(k) is not None:
            # Run 7 (conductor 14:04): hinge just inside the narrow forward opening so the aft strip
            # beyond the step swings up into the wide aft well instead of into the step corner.
            yh = HINGE_Y[k]
        edge = pnl ^ box((x0-1, yh-.4, -1), (x1+1, yh+.4, 20))
        zh = float(np.mean(np.asarray(edge.bounding_box())[[2, 5]]))
        if k == "outboard":
            # Run 3 (conductor): hinge axis 0.25 mm inside the skin along the local inward normal.
            xm = (x0+x1)/2
            zout = lambda y: np.asarray((band ^ box((xm-.05, y-.05, -1), (xm+.05, y+.05, 20))).bounding_box())[2]
            s = (zout(yh+.3)-zout(yh-.3))/.6
            nrm = np.array([-s, 1.])/np.hypot(s, 1.)
            yh, zh = yh+DOOR_INSET*nrm[0], zh+DOOR_INSET*nrm[1]
        if HINGE_FIX.get(k) is not None:
            yh, zh = HINGE_FIX[k]          # run 9: keep the run-5/8 hinge axes (same bores)
        xa, xb = poly.bounds[0]-(g-FIT), poly.bounds[2]+(g-FIT)   # pin/bore x extents as run 5
        # Run 5 (conductor integration): the bore must keep >= 0.8 mm to the stand socket
        # (c3_detail.standcut: x <= 99.66, |y| <= 1.58): start it at x 101.05, pin FIT aft of that.
        xp = xa-.8
        if abs(yh) < 1.58+.8+.55+.1:
            xp = max(xp, BORE_X0+FIT)
        pins = md.Manifold.cylinder(xb+.8-xp, .40, .40, 48).rotate((0, 90, 0)).translate((xp, yh, zh))
        hinge[k] = dict(axis=[1., 0, 0], point=[0., yh, zh], open_deg=OPEN_DEG.get(k, -95. if k == "inboard" else 100.))
        # Hinge-edge relief: remove the panel material the opening sweep would drive into
        # the shell (shell near the hinge, grown 0.20 mm by translation, rotated back).
        near = U["hull"] ^ box((xa-2, yh-5, zh-5), (xb+2, yh+5, zh+5))
        grown = union([near.translate((0, .22*np.cos(q), .22*np.sin(q))) for q in np.linspace(0, 2*np.pi, 9)[:-1]])
        sgn = -np.sign(hinge[k]["open_deg"])
        carve = union([turn(grown, (0, yh, zh), (1., 0, 0), sgn*a) for a in np.arange(0., 101., 1.)])
        pnl = clean(pnl - carve)
        if STEP_CARVE:
            # Run 8 (witness run6/7): the carve above grows only in y-z, so the panel at x >= 104.0
            # face-touches the forward-wall end (x = 104.0) of the step. Grow the step slab in +x too.
            step = U["hull"] ^ box((103.4, yh-5, zh-5), (104.0, yh+5, zh+5))
            gs = union([step.translate((dx, r*np.cos(q), r*np.sin(q))) for dx in (.05, .10, .15, .20)
                        for r, q in [(0., 0.)] + [(.22, q) for q in np.linspace(0, 2*np.pi, 9)[:-1]]])
            pnl = clean(pnl - union([turn(gs, (0, yh, zh), (1., 0, 0), sgn*a) for a in np.arange(0., 101., 1.)]))
        if k in AFT_CARVE:
            # Run 9 (witness run8 @90-100: hinge web vs tapered aft wall at the bore lip, x 113.6):
            # same y-z-only limit at the aft end, so grow the aft wall slab in -x as well.
            aft = U["hull"] ^ box((xb-.4, yh-5, zh-5), (xb+1.2, yh+5, zh+5))
            ga = union([aft.translate((-dx, r*np.cos(q), r*np.sin(q))) for dx in (.05, .10, .15, .20)
                        for r, q in [(0., 0.)] + [(.22, q) for q in np.linspace(0, 2*np.pi, 9)[:-1]]])
            pnl = clean(pnl - union([turn(ga, (0, yh, zh), (1., 0, 0), sgn*a) for a in np.arange(0., 101., 1.)]))
        panels[k] = clean(pnl + pins)
        cutters.append(md.Manifold.cylinder(xb+.8-xp+2*FIT, .40+FIT, .40+FIT, 48).rotate((0, 90, 0)).translate((xp-FIT, yh, zh)))
    return panels, hinge, union(cutters)


def run_doors(out, U):
    panels, hinge, cut = doors_body(out, U)
    P, A, hull = U["P"], U["A"], U["hull"]
    hullc = hull - cut
    save_mesh(out/"parts"/"door-bore-cutter-BR.npz", cut)
    G = {}
    gear = union([U["leg"]] + list(U["rotors"].values()))
    stow = turn(gear, P, A, -90.)
    for k, m in panels.items():
        save_mesh(out/"parts"/f"door-{k}-BR.npz", m)
        _stl(out/"parts"/f"door-{k}-BR.stl", m)
        h = hinge[k]
        pnl_only = m - md.Manifold.cylinder(30, .41, .41, 48).rotate((0, 90, 0)).translate((80, h["point"][1], h["point"][2]))
        G[k] = dict(bodies=len(m.decompose()), volume_mm3=m.volume(), bounds=np.asarray(m.bounding_box()).round(3).tolist(), hinge=h,
                    closed_vs_stowed_gear_mm=m.min_gap(stow, .6), closed_vs_bracket_mm=m.min_gap(U["bracket"], .6),
                    closed_vs_hull_minus_bores_mm=pnl_only.min_gap(hullc, .6),
                    open_sweep_vs_hull=fold(pnl_only, hullc, np.array(h["point"]), np.array(h["axis"]), h["open_deg"]),
                    open_vs_down_gear_mm=turn(m, h["point"], h["axis"], h["open_deg"]).min_gap(gear, .6))
        log(out, "door %s: closed-vs-stowed %.3f, open-sweep-vs-hull lower %.3f, open-vs-down-gear %.3f" %
            (k, G[k]["closed_vs_stowed_gear_mm"], G[k]["open_sweep_vs_hull"]["lower_mm"], G[k]["open_vs_down_gear_mm"]))
    # Negative control: a panel with no edge gap (the exact removed skin) must touch the hull.
    skin = array_mesh(BODY/"uncut-detailed-support.npz")
    full = slab(sh.box(104., .57, 115.30, 9.93), 0., 9., (0, 0, 0), (np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.])))
    neg = (skin - skin.translate((0, 0, .8))) ^ full
    G["NEG_no_edge_gap_vs_hull_mm"] = neg.min_gap(hullc, .6)
    log(out, "NEGATIVE CONTROL %s: zero-gap door vs hull %.3f mm" % ("OK" if G["NEG_no_edge_gap_vs_hull_mm"] < .05 else "FAILED", G["NEG_no_edge_gap_vs_hull_mm"]))
    write(out/"doors-BR.json", G)
    return G


def slice_body(out):
    """One P2S slice of the BR parts (pattern of c3_cradle.slice_split): isolated starts
    and per-part deposited connectivity with the strict parser."""
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_paths import parse_gcode
    from coupon_slice import BS
    from c3_cradle import components, conditioned
    dst = out/SLICE_DIR
    dst.mkdir(exist_ok=False)
    poses = dict(leg=(-90, 0, 0), bracket=(90, 0, 0), door_inboard=(0, 0, 0), door_outboard=(0, 0, 0))
    poses.update(SLICE_POSE)   # run 9b: inboard door tilted so the hinge-pin underside meets the plate
    files = dict(leg="leg-BR", bracket="bracket-BR", door_inboard="door-inboard-BR", door_outboard="door-outboard-BR")
    supports = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="0",
                    support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
                    support_object_xy_distance="0.22", support_interface_spacing="0.2")
    objects, spec, layout = [], {}, {}
    for i, (name, rot) in enumerate(poses.items()):
        m = conditioned(array_mesh(out/"parts"/(files[name]+".npz"))).rotate(rot)
        b = np.array(m.bounding_box()).reshape(2, 3)
        centre = np.array([80+40*(i % 2), 90+30*(i // 2)])
        off = np.r_[centre-b[:, :2].mean(0), -b[0, 2]]
        stl = encode(dst/(name+".stl"), *arr(m.translate(off)))
        layout[name] = dict(rotation=rot, offset=off.tolist(), centre=centre.tolist())
        objects.append(dict(path=stl[0], count=1, filaments=[1], assemble_index=[i+1]))
        spec[str(i+1)] = dict(name=name, extruder=1, settings=dict(wall_loops="3", brim_type="outer_only", brim_width="2",
                                                                   enable_support="1", **supports))
    write(dst/"plates.json", dict(plates=[dict(plate_name="A380 SG01 BR", need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", **supports)
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode()})
    target = dst/"sliced.3mf"
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", target, dst/"registered.3mf"])
    cost, = plate_costs(target)[0]
    rows = deposit_gate(out, dst, "BR")
    rows["cost"] = cost
    write(out/f"{SLICE_DIR}-BR.json", rows)
    return rows


def deposit_gate(out, dst, label):
    """Strict-parser deposits: every printed part is one deposited body (c3_cradle.components)
    and no layer piece starts on air (neither on the previous layer nor on support)."""
    from coupon_paths import parse_gcode
    from c3_cradle import components
    layout = read(dst/"layout.json")
    with zipfile.ZipFile(dst/"sliced.3mf") as z, z.open("Metadata/plate_1.gcode") as stream:
        layers, _ = parse_gcode(io.TextIOWrapper(stream))
    fp = lambda beads: sh.union_all(sh.buffer([q.path for q in beads], [q.radius-q.error for q in beads], quad_segs=16))
    pieces = {k: [] for k in layout}
    last, sup, errors, nsup = sh.Polygon(), [], [], 0
    for i, layer in enumerate(layers, 1):
        obj = fp([q for q in layer.beads if not q.auxiliary])
        sb = [q for q in layer.beads if "support" in q.feature.lower()]
        nsup += len(sb)
        s = fp(sb)
        for p in sh.get_parts(obj):
            c = np.asarray(p.centroid.coords[0])
            name = min(layout, key=lambda n: np.linalg.norm(np.asarray(layout[n]["centre"])-c))
            pieces[name].append((i, p))
            if i > 1 and not p.intersection(last).area and not any(p.intersection(t).area for t in sup[-3:]):
                errors.append([name, i, p.area])
        last = obj
        sup.append(s)
    comps = {k: int(components(v)) for k, v in pieces.items()}
    ok = not errors and all(v == 1 for v in comps.values())
    log(out, "GATE deposits %s: components %s isolated %d support beads %d -> %s" % (label, comps, len(errors), nsup, "PASS" if ok else "FAIL"))
    return dict(components=comps, isolated_starts=len(errors), isolated=errors[:20], support_beads=nsup, ok=ok)


def relief_doors(out, src, whole=False, keep=.30):
    """Run 4: well-corner relief cutters in the hull (for fair-07) so both BR door open sweeps
    keep >= 0.15. Relief = hull within 0.20 of the swept panel, only where the opening panel
    comes closer than it is closed (hot 1 mm bins), minus the outer 0.30 mm of the uncut skin."""
    from c3_detail import socket, standcut
    out.mkdir(exist_ok=False)
    hull, _ = hosts(src/"probe")
    bores = array_mesh(src/"parts"/"door-bore-cutter-BR.npz")
    hullc = hull - bores
    skin = array_mesh(BODY/"uncut-detailed-support.npz")
    protect = skin - skin.translate((0, 0, keep)) if keep > 0 else md.Manifold()
    H = read(src/"doors-BR.json")
    X = np.array([1., 0, 0])
    dirs = [np.array(d, float) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    dirs += [np.array((a, b, c))/np.sqrt(3) for a in (1, -1) for b in (1, -1) for c in (1, -1)]
    pnls, rel, R = {}, [], {}
    for k in ("inboard", "outboard"):
        h = H[k]["hinge"]; pt = np.array(h["point"]); od = h["open_deg"]
        m = array_mesh(src/"parts"/f"door-{k}-BR.npz")
        pnl = m - md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, pt[1], pt[2]))
        pnls[k] = (pnl, pt, od)
        angs = np.sign(od)*np.arange(0., abs(od)+.1, 2.)
        b = np.asarray(pnl.bounding_box())
        hot = []
        for x in np.arange(np.floor(b[0]), b[3], 1.):
            for y in np.arange(np.floor(b[1]), b[4], 1.):
                piece = pnl ^ box((x, y, -1), (x+1, y+1, 20))
                if piece.volume() <= 0:
                    continue
                g0 = piece.min_gap(hullc, .3)
                gm = min(turn(piece, pt, X, a).min_gap(hullc, .3) for a in angs[1:])
                if gm < min(.19, g0-.002):
                    hot.append((float(x), float(y), round(g0, 4), round(gm, 4)))
        crop = union([box((x-.5, y-.5, -1), (x+1.5, y+1.5, 20)) for x, y, _, _ in hot]) if hot else None
        if whole:
            crop = box((-1e3, -1e3, -1e3), (1e3, 1e3, 1e3))
        R[k] = dict(hot_bins=hot)
        if crop is None:
            continue
        piece = pnl ^ crop
        # Union of translates is not a Minkowski sum for thin slabs: step every 0.04 so no wedge is missed.
        grow = union([piece.translate(s*d) for d in dirs for s in (.04, .08, .12, .16, .20)] + [piece])
        sweep = union([turn(grow, pt, X, a) for a in np.sign(od)*np.arange(0., abs(od)+.1, 1.)])
        r = clean((hullc ^ sweep) - protect)
        rel.append(r)
        R[k]["relief_mm3"] = r.volume()
        R[k]["relief_bounds"] = np.asarray(r.bounding_box()).round(3).tolist()
    relief = union(rel)
    save_mesh(out/"door-relief-cutter-BR.npz", relief)
    fixed = hull - bores - relief
    f = read(ref(*read(BODY.parent/"inputs.json")["frozen"])[0])
    stand, _ = standcut(f)
    spars = union([socket(*r) for r in [(68, 10.38, 2.25, .78, 15.8, .52), (78, 10.38, 1.9, .68, 15.8, .38), (172.75, 21.66, 1.35, .39, 7.8, .23)]])
    R["walls_mm"] = dict(stand=relief.min_gap(stand, 3.), spars=relief.min_gap(spars, 3.))
    R["outer_skin_overlap_mm3"] = (relief ^ protect).volume()
    R["outer_skin_overlap_030_mm3"] = (relief ^ (skin - skin.translate((0, 0, .30)))).volume()
    ok = R["walls_mm"]["stand"] >= .8 and R["walls_mm"]["spars"] >= .8 and R["outer_skin_overlap_030_mm3"] == 0
    for k, (pnl, pt, od) in pnls.items():
        R[k]["open_sweep_relieved"] = fold(pnl, fixed, pt, X, od)
        R[k]["open_sweep_no_relief_control"] = fold(pnl, hull - bores, pt, X, od)
        R[k]["closed_vs_relieved_hull_mm"] = pnl.min_gap(fixed, .6)
        ok &= R[k]["open_sweep_relieved"]["lower_mm"] >= .15
        log(out, "door %s open sweep vs fair-06 - bores - relief lower %.3f (witness %.1f deg); control no relief %.3f" % (
            k, R[k]["open_sweep_relieved"]["lower_mm"], R[k]["open_sweep_relieved"]["witness_deg"], R[k]["open_sweep_no_relief_control"]["lower_mm"]))
    ctl = all(R[k]["open_sweep_no_relief_control"]["lower_mm"] < .15 for k in pnls)
    log(out, "GATE door relief: inboard %.3f outboard %.3f stand wall %.2f spar wall %.2f outer-skin overlap %.4f relief %.4f mm3 -> %s" % (
        R["inboard"]["open_sweep_relieved"]["lower_mm"], R["outboard"]["open_sweep_relieved"]["lower_mm"], R["walls_mm"]["stand"],
        R["walls_mm"]["spars"], R["outer_skin_overlap_mm3"], relief.volume(), "PASS" if ok else "FAIL"))
    log(out, ("NEGATIVE CONTROL OK" if ctl else "NEGATIVE CONTROL FAILED") + ": no relief inboard %.3f outboard %.3f" % (
        R["inboard"]["open_sweep_no_relief_control"]["lower_mm"], R["outboard"]["open_sweep_no_relief_control"]["lower_mm"]))
    write(out/"relief-BR.json", R)
    return R


def U_from(src):
    """U for run_doors from an accepted run (leg/bracket/rotors/hull unchanged)."""
    c, P, A, _ = stations("B")
    rot = rotor_cache(src)
    return dict(P=P, A=A, leg=array_mesh(src/"parts"/"leg-BR.npz"), bracket=array_mesh(src/"parts"/"bracket-BR.npz"),
                rotors={k: rot[k].translate(xyz) for k, xyz in zip(("BR1", "BR2", "BR3"), c)}, hull=hosts(src/"probe")[0])


def stand_wall_gate(out, cut, old):
    """Every BR cutter >= 0.8 mm from the stand socket (c3_detail --gear-cuts rule); control: run-3 bore cutter."""
    from c3_detail import standcut
    f = read(ref(*read(BODY.parent/"inputs.json")["frozen"])[0])
    stand, _ = standcut(f)
    w, w0 = cut.min_gap(stand, 3.), old.min_gap(stand, 3.)
    ov, ov0 = (cut ^ stand).volume(), (old ^ stand).volume()
    log(out, "GATE bore cutter vs stand socket: wall %.3f mm, overlap %.4f mm3 -> %s" % (w, ov, "PASS" if w >= .8 and ov == 0 else "FAIL"))
    log(out, ("NEGATIVE CONTROL OK" if w0 < .8 else "NEGATIVE CONTROL FAILED") + ": run-3 bore cutter wall %.3f, overlap %.4f mm3" % (w0, ov0))
    return dict(wall_mm=w, overlap_mm3=ov, control_wall_mm=w0, control_overlap_mm3=ov0, ok=w >= .8 and ov == 0, control_ok=w0 < .8)


def _tm(m):
    import trimesh
    v, f = arr(m)
    return trimesh.Trimesh(v, f, process=False)


def closest_pair(a, b, pad=.6, edge=.02):
    """True closest point pair a<->b. Bisect a (halving the longest side, manifold min_gap) down to
    a 0.25 mm cell that holds the minimum, then densify both surfaces there to <= edge and
    project exactly (trimesh.proximity). Also the overlap volume and its bounds."""
    import trimesh
    from scipy.spatial import cKDTree
    g = a.min_gap(b, pad)
    if g >= pad:
        return None
    ba = np.asarray(a.bounding_box())
    lo, hi = ba[:3]-1e-3, ba[3:]+1e-3
    while (hi-lo).max() > .25:
        ax = int(np.argmax(hi-lo)); mid = (lo[ax]+hi[ax])/2
        for lo2, hi2 in ((lo, np.where(np.arange(3) == ax, mid, hi)), (np.where(np.arange(3) == ax, mid, lo), hi)):
            pc = a ^ box(lo2, hi2)
            if pc.volume() > 0 and pc.min_gap(b, pad) <= g+1e-5:
                lo, hi = lo2, hi2
                break
        else:
            break
    A = a ^ box(lo-.02, hi+.02)
    B = b ^ box(lo-g-.15, hi+g+.15)
    best = None
    for side, (P, Q) in enumerate(((A, B), (B, A))):
        if P.volume() <= 0 or Q.volume() <= 0:
            continue
        tp, tq = _tm(P), _tm(Q)
        vp, _ = trimesh.remesh.subdivide_to_size(tp.vertices, tp.faces, edge)
        vq, _ = trimesh.remesh.subdivide_to_size(tq.vertices, tq.faces, edge)
        d0, _ = cKDTree(vq).query(vp)
        cand = vp[d0 <= d0.min()+.03]
        cp, d, _ = trimesh.proximity.closest_point(tq, cand)
        i = int(np.argmin(d))
        pa, pb = (cand[i], cp[i]) if side == 0 else (cp[i], cand[i])
        if best is None or d[i] < best[0]:
            best = (float(d[i]), pa, pb)
    ov = a ^ b
    return dict(min_gap_mm=round(g, 4), pair_mm=round(best[0], 4) if best else None,
                door_xyz=np.round(best[1], 3).tolist() if best else None, obstacle_xyz=np.round(best[2], 3).tolist() if best else None,
                cell=[np.round(lo, 3).tolist(), np.round(hi, 3).tolist()], overlap_mm3=round(ov.volume(), 5),
                overlap_bounds=np.asarray(ov.bounding_box()).round(3).tolist() if ov.volume() > 0 else None)


def witness_doors(out, src, angles=dict(inboard=(-16.8,), outboard=(3., 18.))):
    """Run 6: exact witness of the BR door open-sweep failure, per obstacle, at the failing angles."""
    out.mkdir(exist_ok=False)
    U = U_from(src)
    hull = U["hull"]
    bores = array_mesh(src/"parts"/"door-bore-cutter-BR.npz")
    hullc = hull - bores
    H = read(src/"doors-BR.json")
    X = np.array([1., 0, 0])
    doors = {k: array_mesh(src/"parts"/f"door-{k}-BR.npz") for k in ("inboard", "outboard")}
    gear = union([U["leg"]] + list(U["rotors"].values()))
    stow = turn(gear, U["P"], U["A"], -90.)
    W = {}
    for k, door in doors.items():
        h = H[k]["hinge"]; pt = np.array(h["point"]); od = h["open_deg"]
        cyl = md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, pt[1], pt[2]))
        pnl, pins = door - cyl, door ^ cyl
        other = doors["outboard" if k == "inboard" else "inboard"]
        f = fold(pnl, hullc, pt, X, od)
        W[k] = dict(hinge=h, fold_lower_mm=f["lower_mm"], fold_witness_deg=f["witness_deg"], poses={})
        for a in sorted(set(angles[k]) | {round(f["witness_deg"], 2)}):
            P_, Q_ = turn(pnl, pt, X, a), turn(pins, pt, X, a)
            obs = dict(hull_minus_bores=(P_, hullc), own_pins_vs_hull_minus_bores=(Q_, hullc), hull_uncut=(P_, hull),
                       other_door_closed=(P_, other), leg_down=(P_, U["leg"]), rotors_down=(P_, union(list(U["rotors"].values()))),
                       gear_stowed=(P_, stow), bracket=(P_, U["bracket"]))
            row = {n: closest_pair(m, o) for n, (m, o) in obs.items()}
            W[k]["poses"][str(a)] = row
            near = min(((r["min_gap_mm"], n) for n, r in row.items() if r), default=None)
            log(out, "witness %s at %.1f deg: nearest %s gap %.4f door %s obstacle %s" % (
                k, a, near[1], near[0], row[near[1]]["door_xyz"], row[near[1]]["obstacle_xyz"]) if near else "witness %s at %.1f: none" % (k, a))
    write(out/"witness.json", W)
    return W


def stop_lug(hull, skin, pt, open_deg, xs=(109.0, 110.5), R=.85, clear_deg=60.):
    """Run 9: integral open stop on the door. Annulus r 0.39..R around the hinge over xs, kept
    >= 0.20 from the hull swept 0..clear_deg, outside the hull swept clear_deg..open_deg (so its
    face lands on the host at open_deg), inside the uncut fuselage envelope (invisible closed)."""
    X = np.array([1., 0, 0]); s = np.sign(open_deg)
    cand = md.Manifold.cylinder(xs[1]-xs[0], R, R, 64).rotate((0, 90, 0)).translate((xs[0], pt[1], pt[2])) \
        - md.Manifold.cylinder(xs[1]-xs[0]+2, .39, .39, 48).rotate((0, 90, 0)).translate((xs[0]-1, pt[1], pt[2]))
    near = hull ^ box((xs[0]-1, pt[1]-2.5, pt[2]-2.5), (xs[1]+1, pt[1]+2.5, pt[2]+2.5))
    grown = union([near.translate((dx, r*np.cos(q), r*np.sin(q))) for dx in (-.2, 0., .2)
                   for r, q in [(0., 0.)] + [(.2, q) for q in np.linspace(0, 2*np.pi, 9)[:-1]]])
    k1 = union([turn(grown, pt, X, -s*a) for a in np.arange(0., clear_deg+.1, 1.)])
    k2 = union([turn(near, pt, X, -s*a) for a in np.arange(clear_deg, abs(open_deg)+.01, .5)])
    return clean(((cand - k1) - k2) ^ skin)


def run_doors9(out, src):
    """Run 9 (conductor 14:22): edge gap 0.20, run-5 hinge axes and bores, run-8 step carve,
    outboard open 90 deg with an integral stop lug; gates incl. closed pose, stop and gear."""
    global DOOR_GAP, STEP_CARVE
    H8 = read(src/"doors-BR.json")
    DOOR_GAP, STEP_CARVE = .20, True
    HINGE_FIX.update({k: tuple(H8[k]["hinge"]["point"][1:]) for k in ("inboard", "outboard")})
    OPEN_DEG.update(outboard=90.); AFT_CARVE.add("outboard")
    U = U_from(src)
    panels, hinge, cut = doors_body(out, U)
    hull = U["hull"]; hullc = hull - cut
    skin = array_mesh(BODY/"uncut-detailed-support.npz")
    save_mesh(out/"parts"/"door-bore-cutter-BR.npz", cut)
    X = np.array([1., 0, 0])
    gear = union([U["leg"]] + list(U["rotors"].values()))
    stow = turn(gear, U["P"], U["A"], -90.)
    G = dict(edge_gap=DOOR_GAP)
    for k, m in panels.items():
        h = hinge[k]; pt = np.array(h["point"]); od = h["open_deg"]
        cyl = md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, pt[1], pt[2]))
        R = dict(hinge=h)
        if k == "outboard":
            lug = stop_lug(hull, skin, pt, od)
            door = clean(m + lug)
            R["lug_mm3"] = lug.volume(); R["lug_bounds"] = np.asarray(lug.bounding_box()).round(3).tolist()
            R["lug_sweep_0_76"] = fold(lug - cyl, hullc, pt, X, 60.)   # key kept; clear range 0-60 (v2)
            R["lug_approach_gap_mm"] = {a: turn(lug, pt, X, float(a)).min_gap(hullc, .6) for a in (60, 70, 80, 85, 88, 89)}
            R["lug_gap_at_90_mm"] = turn(lug, pt, X, 90.).min_gap(hullc, .6)
            R["lug_overlap_at_92_mm3"] = (turn(lug, pt, X, 92.) ^ hullc).volume()
            R["NEG_no_lug_overlap_at_92_mm3"] = (turn(m - cyl, pt, X, 92.) ^ hullc).volume()
            R["stop_ok"] = R["lug_gap_at_90_mm"] <= .02 and R["lug_overlap_at_92_mm3"] > 0 and R["lug_sweep_0_76"]["lower_mm"] >= .15
            log(out, "GATE outboard stop lug: %.3f mm3, sweep 0-60 lower %.3f, gap at 90 %.3f, overlap at 92 %.4f mm3 -> %s" % (
                R["lug_mm3"], R["lug_sweep_0_76"]["lower_mm"], R["lug_gap_at_90_mm"], R["lug_overlap_at_92_mm3"], "PASS" if R["stop_ok"] else "FAIL"))
            log(out, ("NEGATIVE CONTROL OK" if R["NEG_no_lug_overlap_at_92_mm3"] == 0 else "NEGATIVE CONTROL FAILED") +
                ": door without lug at 92 deg overlap %.4f mm3 (no stop)" % R["NEG_no_lug_overlap_at_92_mm3"])
        else:
            door = m
        save_mesh(out/"parts"/f"door-{k}-BR.npz", door)
        _stl(out/"parts"/f"door-{k}-BR.stl", door)
        R["bodies"] = len(door.decompose()); R["volume_mm3"] = door.volume()
        R["closed_vs_hull_minus_bores_mm"] = (m - cyl).min_gap(hullc, .6)   # panel edge gap (lug: sweep gate)
        R["open_sweep_vs_hull"] = fold(m - cyl, hullc, pt, X, od)
        R["closed_vs_stowed_gear_mm"] = door.min_gap(stow, .6)
        R["open_vs_down_gear_mm"] = turn(door, pt, X, od).min_gap(gear, .6)
        R["closed_vs_bracket_mm"] = door.min_gap(U["bracket"], .6)
        ok = R["open_sweep_vs_hull"]["lower_mm"] >= .15 and R["open_vs_down_gear_mm"] >= .15 and R["closed_vs_hull_minus_bores_mm"] >= .2-1e-3 and R["bodies"] == 1
        log(out, "GATE door %s (edge gap %.2f, open %.0f): closed %.3f, sweep incl. closed lower %.3f (sample %.3f @%.1f), open vs down gear %.3f, stowed %.3f, bodies %d -> %s" % (
            k, DOOR_GAP, od, R["closed_vs_hull_minus_bores_mm"], R["open_sweep_vs_hull"]["lower_mm"], R["open_sweep_vs_hull"]["sample_mm"],
            R["open_sweep_vs_hull"]["witness_deg"], R["open_vs_down_gear_mm"], R["closed_vs_stowed_gear_mm"], R["bodies"], "PASS" if ok else "FAIL"))
        G[k] = R
    # Negative control (gap gate): the run-8 0.15-gap door fails the same sweep gate.
    for k in ("inboard", "outboard"):
        h = H8[k]["hinge"]; pt = np.array(h["point"])
        cyl = md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, pt[1], pt[2]))
        f = fold(array_mesh(src/"parts"/f"door-{k}-BR.npz") - cyl, hullc, pt, X, hinge[k]["open_deg"])
        G[k]["NEG_run8_gap015_sweep_lower"] = f["lower_mm"]
        log(out, ("NEGATIVE CONTROL OK" if f["lower_mm"] < .15 else "NEGATIVE CONTROL FAILED") + ": run-8 0.15-gap %s door sweep lower %.3f" % (k, f["lower_mm"]))
    write(out/"doors-BR.json", G)
    return G


def trim_aft_web(out, src, x0=113.35, r=(.41, .60)):
    """Run 9b: witness run9 @90 = outboard panel web at r 0.507 from the hinge axis (113.65, 9.718,
    7.575) vs the bore lip on the tapered aft wall (113.641, 9.791, 7.727), gap 0.169. Trim the web
    annulus r 0.41-0.60 around the axis for x >= x0 (pin r 0.40 kept, skin face 0.65 off the axis)."""
    import shutil
    (out/"parts").mkdir(parents=True, exist_ok=False)
    for f in (src/"parts").iterdir():
        if "outboard" not in f.name:
            shutil.copy(f, out/"parts"/f.name)
    for n in ("probe", "rotors"):
        (out/n).symlink_to((src/n).resolve())
    G = read(src/"doors-BR.json"); h = G["outboard"]["hinge"]; pt = np.array(h["point"]); od = h["open_deg"]
    X = np.array([1., 0, 0])
    ann = md.Manifold.cylinder(5, r[1], r[1], 64).rotate((0, 90, 0)).translate((x0, pt[1], pt[2])) \
        - md.Manifold.cylinder(7, r[0], r[0], 48).rotate((0, 90, 0)).translate((x0-1, pt[1], pt[2]))
    door = clean(array_mesh(src/"parts"/"door-outboard-BR.npz") - ann)
    save_mesh(out/"parts"/"door-outboard-BR.npz", door); _stl(out/"parts"/"door-outboard-BR.stl", door)
    U = U_from(src); cut = array_mesh(src/"parts"/"door-bore-cutter-BR.npz"); hullc = U["hull"] - cut
    gear = union([U["leg"]] + list(U["rotors"].values())); stow = turn(gear, U["P"], U["A"], -90.)
    cyl = md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, pt[1], pt[2]))
    lugbox = box((108.95, -20, -20), (110.55, 20, 20))
    pnl = door - cyl - lugbox
    R = G["outboard"]; R["aft_web_trim"] = dict(x0=x0, r=list(r), removed_mm3=G["outboard"]["volume_mm3"]-door.volume())
    R["bodies"] = len(door.decompose()); R["volume_mm3"] = door.volume()
    R["closed_vs_hull_minus_bores_mm"] = pnl.min_gap(hullc, .6)
    R["open_sweep_vs_hull"] = fold(pnl, hullc, pt, X, od)
    R["open_vs_down_gear_mm"] = turn(door, pt, X, od).min_gap(gear, .6)
    R["closed_vs_stowed_gear_mm"] = door.min_gap(stow, .6)
    R["lug_gap_at_90_mm"] = turn(door - cyl, pt, X, 90.).min_gap(hullc, .6)
    R["lug_overlap_at_92_mm3"] = (turn(door - cyl, pt, X, 92.) ^ hullc).volume()
    neg = fold(array_mesh(src/"parts"/"door-outboard-BR.npz") - cyl - lugbox, hullc, pt, X, od)
    ok = R["open_sweep_vs_hull"]["lower_mm"] >= .15 and R["open_vs_down_gear_mm"] >= .15 and R["closed_vs_hull_minus_bores_mm"] >= .2-1e-3 and R["bodies"] == 1
    log(out, "GATE door outboard (edge gap 0.20, open 90, aft web trim): closed %.3f, sweep incl. closed lower %.3f (sample %.3f @%.1f), open vs down gear %.3f, stowed %.3f, bodies %d -> %s" % (
        R["closed_vs_hull_minus_bores_mm"], R["open_sweep_vs_hull"]["lower_mm"], R["open_sweep_vs_hull"]["sample_mm"], R["open_sweep_vs_hull"]["witness_deg"],
        R["open_vs_down_gear_mm"], R["closed_vs_stowed_gear_mm"], R["bodies"], "PASS" if ok else "FAIL"))
    log(out, "GATE outboard stop (door with lug): gap at 90 %.3f, overlap at 92 %.4f mm3 -> %s" % (
        R["lug_gap_at_90_mm"], R["lug_overlap_at_92_mm3"], "PASS" if R["lug_gap_at_90_mm"] <= .02 and R["lug_overlap_at_92_mm3"] > 0 else "FAIL"))
    log(out, ("NEGATIVE CONTROL OK" if neg["lower_mm"] < .15 else "NEGATIVE CONTROL FAILED") + ": untrimmed run9 outboard panel sweep lower %.3f" % neg["lower_mm"])
    R["NEG_untrimmed_sweep_lower"] = neg["lower_mm"]
    write(out/"doors-BR.json", G)
    return G


def coplanar_hits(cut, tol=.05, deg=10.):
    """Conductor fair-07t2: no cutter face may lie within tol of a c3_bays.wells() wall/opening plane
    with a near-parallel normal (coplanar or tangent, or a crossing shallower than tol). Cutter
    surface densified to 0.1 mm; returns the hit count, nearest distance and hit bounds."""
    import trimesh
    from trimesh.remesh import subdivide_to_size
    from c3_bays import wells
    W = _tm(wells())
    res = {}
    for side, c in (("R", cut), ("L", cut.mirror((0, 1, 0)))):
        v, f = subdivide_to_size(*(lambda t: (t.vertices, t.faces))(_tm(c)), max_edge=.1)
        C = trimesh.Trimesh(v, f, process=False)
        p, nc = C.triangles_center, C.face_normals
        q, d, tri = trimesh.proximity.closest_point(W, p)
        par = np.abs(np.einsum("ij,ij->i", nc, W.face_normals[tri])) > np.cos(np.radians(deg))
        hit = (d < tol) & par
        res[side] = dict(hits=int(hit.sum()), faces=len(f), min_parallel_mm=float(d[par].min()) if par.any() else None,
                         bounds=np.r_[p[hit].min(0), p[hit].max(0)].round(3).tolist() if hit.any() else None)
    return res


def fix_cutter(out, src):
    """fair-07t2: run-9b bore cutter is tangent to the inboard well wall |Y| = 0.57 (axis y 1.12,
    r 0.55) and crosses the outboard tapered wall (9.93,7.3)-(9.05,10) only 0.035 deep. Union each
    bore with a copy shifted toward that wall so the cut crosses it >= 0.08 (slot 0.08 / 0.045)."""
    import shutil
    (out/"parts").mkdir(parents=True, exist_ok=False)
    for f in (src/"parts").iterdir():
        if "cutter" not in f.name:
            shutil.copy(f, out/"parts"/f.name)
    for n in ("probe", "rotors"):
        (out/n).symlink_to((src/n).resolve())
    shutil.copy(src/"doors-BR.json", out/"doors-BR.json.run9b")
    old = array_mesh(src/"parts"/"door-bore-cutter-BR.npz")
    G = read(src/"doors-BR.json")
    pieces = []
    for c in old.decompose():
        b = np.asarray(c.bounding_box()); yc = (b[1]+b[4])/2
        k = "inboard" if yc < 5 else "outboard"
        pt = np.array(G[k]["hinge"]["point"])
        if k == "inboard":
            n, depth = np.array([0., -1, 0]), (pt[1]-.55) - .57          # tangent: 0.000
        else:
            e = np.array([9.05-9.93, 10-7.3]); nrm = np.array([e[1], -e[0]])/np.hypot(*e)
            depth = -(np.array([9.93, 7.3])-pt[1:]) @ nrm + .55            # crossing depth (0.035)
            depth = -depth
            n = np.r_[0., nrm]
        shift = .08 + depth if k == "inboard" else .08 + depth
        pieces.append(c + c.translate(tuple(n*shift)))
        G[k]["bore_slot"] = dict(direction=n.round(4).tolist(), shift_mm=float(shift), crossing_before_mm=float(-depth if k == "outboard" else depth))
    cut = union(pieces)
    save_mesh(out/"parts"/"door-bore-cutter-BR.npz", cut)
    _stl(out/"parts"/"door-bore-cutter-BR.stl", cut)
    new, neg = coplanar_hits(cut), coplanar_hits(old)
    okn = all(v["hits"] == 0 for v in new.values())
    log(out, "GATE BR cutter vs c3_bays.wells() coplanar/tangent (<0.05 mm, <10 deg): R %d, L %d hits, nearest parallel %.3f mm -> %s" % (
        new["R"]["hits"], new["L"]["hits"], min(v["min_parallel_mm"] for v in new.values()), "PASS" if okn else "FAIL"))
    log(out, ("NEGATIVE CONTROL OK" if neg["R"]["hits"] > 0 else "NEGATIVE CONTROL FAILED") +
        ": run-9b cutter R %d hits at %s, nearest parallel %.3f mm" % (neg["R"]["hits"], neg["R"]["bounds"], neg["R"]["min_parallel_mm"]))
    G["coplanar"] = dict(new=new, neg_run9b=neg)
    return G, cut, old


def run9c(out, src):
    """fair-07t2 cutter fix + all BR door gates re-run against fair-06 minus the new cutter."""
    G, cut, old = fix_cutter(out, src)
    U = U_from(src); hullc = U["hull"] - cut
    gear = union([U["leg"]] + list(U["rotors"].values())); stow = turn(gear, U["P"], U["A"], -90.)
    X = np.array([1., 0, 0]); lugbox = box((108.95, -20, -20), (110.55, 20, 20))
    for k in ("inboard", "outboard"):
        R = G[k]; pt = np.array(R["hinge"]["point"]); od = R["hinge"]["open_deg"]
        door = array_mesh(out/"parts"/f"door-{k}-BR.npz")
        cyl = md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, pt[1], pt[2]))
        pnl = door - cyl - (lugbox if k == "outboard" else md.Manifold())
        R["closed_vs_hull_minus_bores_mm"] = pnl.min_gap(hullc, .6)
        R["open_sweep_vs_hull"] = fold(pnl, hullc, pt, X, od)
        R["open_vs_down_gear_mm"] = turn(door, pt, X, od).min_gap(gear, .6)
        R["closed_vs_stowed_gear_mm"] = door.min_gap(stow, .6)
        R["bodies"] = len(door.decompose())
        ok = R["open_sweep_vs_hull"]["lower_mm"] >= .15 and R["open_vs_down_gear_mm"] >= .15 and R["closed_vs_hull_minus_bores_mm"] >= .2-1e-3 and R["bodies"] == 1
        log(out, "GATE door %s (gap 0.20, open %.0f, fair-07t2 cutter): closed %.3f, sweep incl. closed lower %.3f (sample %.3f @%.1f), open vs down gear %.3f, stowed %.3f, bodies %d -> %s" % (
            k, od, R["closed_vs_hull_minus_bores_mm"], R["open_sweep_vs_hull"]["lower_mm"], R["open_sweep_vs_hull"]["sample_mm"],
            R["open_sweep_vs_hull"]["witness_deg"], R["open_vs_down_gear_mm"], R["closed_vs_stowed_gear_mm"], R["bodies"], "PASS" if ok else "FAIL"))
        if k == "outboard":
            lug = door ^ lugbox
            R["lug_sweep_0_60"] = fold(lug - cyl, hullc, pt, X, 60.)
            R["lug_gap_at_90_mm"] = turn(door - cyl, pt, X, 90.).min_gap(hullc, .6)
            R["lug_overlap_at_92_mm3"] = (turn(door - cyl, pt, X, 92.) ^ hullc).volume()
            neg = (turn(pnl, pt, X, 92.) ^ hullc).volume()
            sok = R["lug_gap_at_90_mm"] <= .02 and R["lug_overlap_at_92_mm3"] > 0 and R["lug_sweep_0_60"]["lower_mm"] >= .15
            log(out, "GATE outboard stop lug: sweep 0-60 lower %.3f, gap at 90 %.3f, overlap at 92 %.4f mm3 -> %s" % (
                R["lug_sweep_0_60"]["lower_mm"], R["lug_gap_at_90_mm"], R["lug_overlap_at_92_mm3"], "PASS" if sok else "FAIL"))
            log(out, ("NEGATIVE CONTROL OK" if neg == 0 else "NEGATIVE CONTROL FAILED") + ": door without lug at 92 deg overlap %.4f mm3" % neg)
    stand_wall_gate(out, cut, array_mesh(src.parent/"run3"/"parts"/"door-bore-cutter-BR.npz"))
    write(out/"doors-BR.json", G)
    return G



def oml_rays(m, skin, poly, step=.05):
    """Vertical rays from below over the door footprint (shapely poly, x-y): first hit on the part vs
    first hit on the uncut skin (OML). proud = OML z - part z (> 0 = part below the OML)."""
    import trimesh
    M, S = _tm(m), _tm(skin)
    x0, y0, x1, y1 = poly.bounds
    xs, ys = np.meshgrid(np.arange(x0, x1, step), np.arange(y0, y1, step))
    pts = np.c_[xs.ravel(), ys.ravel()]
    pts = pts[sh.contains_xy(poly, pts[:, 0], pts[:, 1])]
    o = np.c_[pts, np.full(len(pts), -5.)]; d = np.tile([0., 0, 1], (len(pts), 1))
    def first(T):
        loc, ri, _ = T.ray.intersects_location(o, d, multiple_hits=True)
        z = np.full(len(pts), np.nan)
        for r, zz in zip(ri, loc[:, 2]):
            if np.isnan(z[r]) or zz < z[r]:
                z[r] = zz
        return z
    zp, zs = first(M), first(S)
    return pts, zp, zs


def run10(out, src):
    """R5(b) (lead review-final R5/R3): BR inboard door hinge axis +0.30 (z 5.333 -> 5.633) so the
    stowed rod sits inside the keel OML; outboard door, leg, bracket unchanged from run9c."""
    global DOOR_GAP, STEP_CARVE
    import shutil
    (out/"parts").mkdir(parents=True, exist_ok=False)
    for n in ("leg-BR", "bracket-BR", "door-outboard-BR"):
        for e in (".npz", ".stl"):
            shutil.copy(src/"parts"/(n+e), out/"parts"/(n+e))
    for n in ("probe", "rotors"):
        (out/n).symlink_to((src/n).resolve())
    G = read(src/"doors-BR.json")
    pin9 = np.array(G["inboard"]["hinge"]["point"])
    DOOR_GAP, STEP_CARVE = .20, True
    DOORS_ONLY.clear(); DOORS_ONLY.add("inboard")
    HINGE_FIX.update(inboard=(float(pin9[1]), float(pin9[2]+.30)))
    U = U_from(src)
    panels, hinge, cut_in = doors_body(out, U)
    door = panels["inboard"]; h = hinge["inboard"]; pt = np.array(h["point"])
    save_mesh(out/"parts"/"door-inboard-BR.npz", door); _stl(out/"parts"/"door-inboard-BR.stl", door)
    # cutter: new inboard bore + 0.08 slot to -Y (fair-07t2 coplanar rule) + run9c outboard bore (unchanged)
    old = array_mesh(src/"parts"/"door-bore-cutter-BR.npz")
    outb = [c for c in old.decompose() if np.asarray(c.bounding_box())[1] > 5][0]
    cut = union([cut_in, cut_in.translate((0, -.08, 0)), outb])
    save_mesh(out/"parts"/"door-bore-cutter-BR.npz", cut); _stl(out/"parts"/"door-bore-cutter-BR.stl", cut)
    hullc = U["hull"] - cut
    gear = union([U["leg"]] + list(U["rotors"].values())); stow = turn(gear, U["P"], U["A"], -90.)
    X = np.array([1., 0, 0]); lugbox = box((108.95, -20, -20), (110.55, 20, 20))
    R = dict(hinge=h, hinge_raise_mm=.30, hinge_run9c=pin9.tolist())
    cyl = md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, pt[1], pt[2]))
    R["bodies"] = len(door.decompose()); R["volume_mm3"] = door.volume()
    R["closed_vs_hull_minus_bores_mm"] = (door - cyl).min_gap(hullc, .6)
    R["open_sweep_vs_hull"] = fold(door - cyl, hullc, pt, X, -95.)
    R["hang_m90_vs_down_gear_mm"] = turn(door, pt, X, -90.).min_gap(gear, .6)
    R["open_m95_vs_down_gear_mm"] = turn(door, pt, X, -95.).min_gap(gear, .6)
    R["closed_vs_stowed_gear_mm"] = door.min_gap(stow, .6)
    R["closed_vs_bracket_mm"] = door.min_gap(U["bracket"], .6)
    ok = R["open_sweep_vs_hull"]["lower_mm"] >= .15 and min(R["hang_m90_vs_down_gear_mm"], R["open_m95_vs_down_gear_mm"]) >= .15 \
        and R["closed_vs_hull_minus_bores_mm"] >= .2-1e-3 and R["bodies"] == 1
    log(out, "GATE door inboard R5b (axis z %.3f, gap 0.20, open -95, hangs -90): closed %.3f, sweep incl. closed lower %.3f (sample %.3f @%.1f), -90/-95 vs down gear %.3f/%.3f, stowed %.3f, bodies %d -> %s" % (
        pt[2], R["closed_vs_hull_minus_bores_mm"], R["open_sweep_vs_hull"]["lower_mm"], R["open_sweep_vs_hull"]["sample_mm"], R["open_sweep_vs_hull"]["witness_deg"],
        R["hang_m90_vs_down_gear_mm"], R["open_m95_vs_down_gear_mm"], R["closed_vs_stowed_gear_mm"], R["bodies"], "PASS" if ok else "FAIL"))
    # stowed closure vs the OML (uncut skin): rays from below over the door's own footprint + rod
    skin = array_mesh(BODY/"uncut-detailed-support.npz")
    foot = sh.unary_union([sh.box(98.0, .5, 116.4, 5.75)])
    def oml(m, tag):
        pts, zp, zs = oml_rays(m, skin, foot)
        hit = ~np.isnan(zp)
        pr = zs[hit] - zp[hit]
        outv = (m - skin).volume()
        i = np.argmax(pr)
        face = hit.copy(); face[hit] = np.abs(pr) <= .30   # outer-face points (within 0.30 of the OML)
        dev = np.abs(zs[face]-zp[face])
        return dict(rays=int(hit.sum()), max_proud_mm=float(pr.max()), at=[*pts[hit][i].round(3).tolist(), float(zp[hit][i])],
                    outside_oml_mm3=float(outv), outer_face_dev_max_mm=float(dev.max()),
                    outer_face_dev_gt005_frac=float((dev > .05).mean()), outer_face_rays=int(face.sum()))
    R["stowed_oml"] = oml(door, "run10")
    R["NEG_run9c_stowed_oml"] = neg = oml(array_mesh(src/"parts"/"door-inboard-BR.npz"), "run9c")
    so = R["stowed_oml"]
    log(out, "GATE stowed inboard door vs OML (rays up, %d): max proud %.3f mm at %s, outside-OML volume %.5f mm3, outer face |dev| max %.3f (>0.05 on %.1f%% of %d) -> %s" % (
        so["rays"], so["max_proud_mm"], so["at"], so["outside_oml_mm3"], so["outer_face_dev_max_mm"], 100*so["outer_face_dev_gt005_frac"], so["outer_face_rays"],
        "PASS" if so["max_proud_mm"] <= 0 and so["outer_face_dev_max_mm"] <= .05 else "FAIL"))
    log(out, ("NEGATIVE CONTROL OK" if neg["max_proud_mm"] > .15 else "NEGATIVE CONTROL FAILED") +
        ": run9c inboard door max proud %.3f mm at %s, outside-OML %.4f mm3" % (neg["max_proud_mm"], neg["at"], neg["outside_oml_mm3"]))
    # bore break-out through the OML aft of the well (rod seen from below)
    bo = cut - skin
    R["bore_breakout_mm3"] = bo.volume(); R["bore_breakout_bounds"] = np.asarray(bo.bounding_box()).round(3).tolist() if not bo.is_empty() else None
    G["inboard"] = R
    # outboard door unchanged: re-gate against the new cutter
    k = "outboard"; Ro = G[k]; po = np.array(Ro["hinge"]["point"]); d = array_mesh(out/"parts"/"door-outboard-BR.npz")
    cyo = md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, po[1], po[2]))
    pn = d - cyo - lugbox
    Ro["closed_vs_hull_minus_bores_mm"] = pn.min_gap(hullc, .6); Ro["open_sweep_vs_hull"] = fold(pn, hullc, po, X, 90.)
    Ro["open_vs_down_gear_mm"] = turn(d, po, X, 90.).min_gap(gear, .6)
    Ro["lug_gap_at_90_mm"] = turn(d - cyo, po, X, 90.).min_gap(hullc, .6); Ro["lug_overlap_at_92_mm3"] = (turn(d - cyo, po, X, 92.) ^ hullc).volume()
    Ro["closed_vs_inboard_door_mm"] = d.min_gap(door, .6)
    log(out, "GATE door outboard (unchanged, new cutter): closed %.3f, sweep lower %.3f, open 90 vs down gear %.3f, stop gap@90 %.3f overlap@92 %.4f, vs inboard door %.3f -> %s" % (
        Ro["closed_vs_hull_minus_bores_mm"], Ro["open_sweep_vs_hull"]["lower_mm"], Ro["open_vs_down_gear_mm"], Ro["lug_gap_at_90_mm"], Ro["lug_overlap_at_92_mm3"], Ro["closed_vs_inboard_door_mm"],
        "PASS" if Ro["open_sweep_vs_hull"]["lower_mm"] >= .15 and Ro["open_vs_down_gear_mm"] >= .15 and Ro["lug_gap_at_90_mm"] <= .02 and Ro["lug_overlap_at_92_mm3"] > 0 else "FAIL"))
    new, negc = coplanar_hits(cut), coplanar_hits(old.decompose()[0] if False else cut_in)
    log(out, "GATE BR cutter vs c3_bays.wells() coplanar/tangent: R %d, L %d hits, nearest parallel %.3f mm -> %s" % (
        new["R"]["hits"], new["L"]["hits"], min(v["min_parallel_mm"] for v in new.values()), "PASS" if all(v["hits"] == 0 for v in new.values()) else "FAIL"))
    log(out, ("NEGATIVE CONTROL OK" if negc["R"]["hits"] > 0 else "NEGATIVE CONTROL FAILED") + ": unslotted inboard bore R %d hits, nearest parallel %.3f" % (negc["R"]["hits"], negc["R"]["min_parallel_mm"]))
    G["coplanar"] = dict(new=new, neg_unslotted=negc)
    stand_wall_gate(out, cut, array_mesh(src.parent/"run3"/"parts"/"door-bore-cutter-BR.npz"))
    for n in ("door-inboard", "door-outboard", "leg", "bracket"):
        reload_gate(out, out/"parts"/f"{n}-BR.npz", n)
    write(out/"doors-BR.json", G)
    return G


def rod_section(door, pt, x0, x1, n=60, r=.40):
    """Rod (pin r 0.40 about pt) left after flattening: min height and min bearing arc along x."""
    rod = door ^ md.Manifold.cylinder(x1-x0, r+.001, r+.001, 96).rotate((0, 90, 0)).translate((x0, pt[1], pt[2]))
    rows = []
    for x in np.linspace(x0+.05, x1-.05, n):
        s = rod ^ box((x-.01, pt[1]-.02, pt[2]-1), (x+.01, pt[1]+.02, pt[2]+1))
        if s.is_empty():
            continue
        zb = float(np.asarray(s.bounding_box())[2]); d = pt[2]-zb
        arc = 360. if d >= r else 360.-2*np.degrees(np.arccos(d/r))
        rows.append((float(x), (pt[2]+r)-zb, arc))
    a = np.array(rows)
    i = int(np.argmin(a[:, 1]))
    return dict(min_height_mm=float(a[:, 1].min()), min_arc_deg=float(a[:, 2].min()), at_x=float(a[i, 0]), samples=len(a))


def run10_flat(out, src, sink=.01):
    """R5(b) fallback: keep the run9c hinge axis; flatten the inboard rod underside flush with the
    keel OML (cut at OML + 0.01 over the rod zone only). Section >= 0.45, bearing arc >= 200 deg."""
    import shutil
    (out/"parts").mkdir(parents=True, exist_ok=False)
    for f in (src/"parts").iterdir():
        if "door-inboard" not in f.name:
            shutil.copy(f, out/"parts"/f.name)
    for n in ("probe", "rotors"):
        (out/n).symlink_to((src/n).resolve())
    G = read(src/"doors-BR.json"); h = G["inboard"]["hinge"]; pt = np.array(h["point"])
    skin = array_mesh(BODY/"uncut-detailed-support.npz")
    old = array_mesh(src/"parts"/"door-inboard-BR.npz")
    zone = box((100.9, pt[1]-.52, 4.4), (116.4, pt[1]+.52, pt[2]+.12))
    flat = zone - skin.translate((0, 0, sink))
    door = clean(old - flat)
    save_mesh(out/"parts"/"door-inboard-BR.npz", door); _stl(out/"parts"/"door-inboard-BR.stl", door)
    cut = array_mesh(out/"parts"/"door-bore-cutter-BR.npz")
    U = U_from(src); hullc = U["hull"] - cut
    gear = union([U["leg"]] + list(U["rotors"].values())); stow = turn(gear, U["P"], U["A"], -90.)
    X = np.array([1., 0, 0])
    Rr = G["inboard"]; Rr["fallback"] = "rod underside flattened flush (OML + %.2f), hinge axis unchanged (run9c)" % sink
    Rr["flatten_removed_mm3"] = old.volume()-door.volume()
    cyl = md.Manifold.cylinder(40, .41, .41, 48).rotate((0, 90, 0)).translate((80, pt[1], pt[2]))
    Rr["bodies"] = len(door.decompose()); Rr["volume_mm3"] = door.volume()
    Rr["closed_vs_hull_minus_bores_mm"] = (door - cyl).min_gap(hullc, .6)
    Rr["open_sweep_vs_hull"] = fold(door - cyl, hullc, pt, X, -95.)
    Rr["hang_m90_vs_down_gear_mm"] = turn(door, pt, X, -90.).min_gap(gear, .6)
    Rr["open_m95_vs_down_gear_mm"] = turn(door, pt, X, -95.).min_gap(gear, .6)
    Rr["closed_vs_stowed_gear_mm"] = door.min_gap(stow, .6)
    ok = Rr["open_sweep_vs_hull"]["lower_mm"] >= .15 and min(Rr["hang_m90_vs_down_gear_mm"], Rr["open_m95_vs_down_gear_mm"]) >= .15 \
        and Rr["closed_vs_hull_minus_bores_mm"] >= .2-1e-3 and Rr["bodies"] == 1
    log(out, "GATE door inboard R5b fallback (axis z %.3f, gap 0.20, open -95, hangs -90): closed %.3f, sweep incl. closed lower %.3f (sample %.3f @%.1f), -90/-95 vs down gear %.3f/%.3f, stowed %.3f, bodies %d -> %s" % (
        pt[2], Rr["closed_vs_hull_minus_bores_mm"], Rr["open_sweep_vs_hull"]["lower_mm"], Rr["open_sweep_vs_hull"]["sample_mm"], Rr["open_sweep_vs_hull"]["witness_deg"],
        Rr["hang_m90_vs_down_gear_mm"], Rr["open_m95_vs_down_gear_mm"], Rr["closed_vs_stowed_gear_mm"], Rr["bodies"], "PASS" if ok else "FAIL"))
    xr = (BORE_X0+FIT, 115.95)
    sec = Rr["rod_section"] = rod_section(door, pt, *xr)
    negs = Rr["NEG_rod_section_cut_0p15_deeper"] = rod_section(clean(old - (zone - skin.translate((0, 0, sink+.15)))), pt, *xr)
    log(out, "GATE flattened rod: min section height %.3f mm (>= 0.45), min bearing arc %.1f deg (>= 200) at x %.2f -> %s" % (
        sec["min_height_mm"], sec["min_arc_deg"], sec["at_x"], "PASS" if sec["min_height_mm"] >= .45 and sec["min_arc_deg"] >= 200 else "FAIL"))
    log(out, ("NEGATIVE CONTROL OK" if negs["min_height_mm"] < .45 or negs["min_arc_deg"] < 200 else "NEGATIVE CONTROL FAILED") +
        ": flatten 0.15 deeper -> height %.3f, arc %.1f" % (negs["min_height_mm"], negs["min_arc_deg"]))
    foot = sh.box(98.0, .5, 116.4, 5.75)
    def oml(m):
        pts, zp, zs = oml_rays(m, skin, foot)
        hit = ~np.isnan(zp); pr = zs[hit]-zp[hit]; i = int(np.argmax(pr))
        rec = pr < -.05
        return dict(rays=int(hit.sum()), max_proud_mm=float(pr.max()), at=[*pts[hit][i].round(3).tolist(), float(zp[hit][i])],
                    outside_oml_mm3=float((m - skin).volume()), proud_gt005_rays=int((pr > .05).sum()),
                    recessed_gt005_rays=int(rec.sum()), recess_max_mm=float(-pr.min()),
                    recess_band_y=[float(pts[hit][rec][:, 1].min()), float(pts[hit][rec][:, 1].max())] if rec.any() else None)
    so = Rr["stowed_oml"] = oml(door); neg = Rr["NEG_run9c_stowed_oml"] = oml(old)
    log(out, "GATE stowed inboard door vs OML (rays up %d): max proud %.3f mm, outside-OML %.5f mm3, proud>0.05 rays %d -> %s" % (
        so["rays"], so["max_proud_mm"], so["outside_oml_mm3"], so["proud_gt005_rays"], "PASS" if so["max_proud_mm"] <= 1e-9 and so["outside_oml_mm3"] == 0 else "FAIL"))   # 1e-9: float noise on the coincident OML face (5e-15)
    log(out, ("NEGATIVE CONTROL OK" if neg["max_proud_mm"] > .15 else "NEGATIVE CONTROL FAILED") +
        ": run9c inboard door max proud %.3f mm at %s, outside-OML %.4f mm3" % (neg["max_proud_mm"], neg["at"], neg["outside_oml_mm3"]))
    log(out, "INFO hinge-strip recess (pre-existing carve, unchanged): run10 %d rays >0.05 recessed, max %.3f, y %s; run9c %d rays, max %.3f" % (
        so["recessed_gt005_rays"], so["recess_max_mm"], so["recess_band_y"], neg["recessed_gt005_rays"], neg["recess_max_mm"]))
    Ro = G["outboard"]; po = np.array(Ro["hinge"]["point"]); d = array_mesh(out/"parts"/"door-outboard-BR.npz")
    Ro["closed_vs_inboard_door_mm"] = d.min_gap(door, .6)
    new = coplanar_hits(cut)
    log(out, "GATE BR cutter (run9c, unchanged) vs c3_bays.wells() coplanar/tangent: R %d, L %d hits, nearest parallel %.3f mm -> %s" % (
        new["R"]["hits"], new["L"]["hits"], min(v["min_parallel_mm"] for v in new.values()), "PASS" if all(v["hits"] == 0 for v in new.values()) else "FAIL"))
    stand_wall_gate(out, cut, array_mesh(src.parent/"run3"/"parts"/"door-bore-cutter-BR.npz"))
    reload_gate(out, out/"parts"/"door-inboard-BR.npz", "door-inboard")
    write(out/"doors-BR.json", G)
    return G
