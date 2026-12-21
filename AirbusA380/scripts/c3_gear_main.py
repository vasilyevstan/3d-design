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
        if k in DOOR_RELIEF:
            rl = DOOR_RELIEF[k]
            panels[k] = relief_door_inner(panels[k], rl["box"], rl["depth"], (0., yh, zh), hinge[k]["axis"], rl["angle"])[0]
        cutters.append(md.Manifold.cylinder(xb+.8-xp+2*FIT, .40+FIT, .40+FIT, 48).rotate((0, 90, 0)).translate((xp-FIT, yh, zh)))
    return panels, hinge, union(cutters)


# N4-A1 1b-1: inner-face relief of the BR inboard door (BL is the mirror), box in the fold-witness frame (door hanging
# at its gear-down angle), depth along the inner-face normal there (+y); the outer skin is untouched.
DOOR_RELIEF = {}    # e.g. dict(inboard=dict(box=((109.3, 5.2), (111.2, 6.1)), depth=.10, angle=-95.))


def relief_door_inner(door, box_xz, depth, hinge_point, hinge_axis, angle, normal=(0., 1., 0.), wall=.45):
    """Remove a `depth` layer from the door's inner face inside the x-z box, evaluated with the door turned to `angle`
    about its hinge (the frame the witness was measured in); the result is returned in the door's own (closed) frame."""
    from c3_gear_pose import about
    (x0, z0), (x1, z1) = box_xz
    hang = about(door, hinge_point, hinge_axis, angle)
    n = np.asarray(normal, float)
    layer = hang - hang.translate(tuple(-depth*n))
    # wall: keep the relief only where >= `wall` of door material remains under its floor along -n
    pocket = layer ^ box((x0, -20., z0), (x1, 20., z1)) ^ hang.translate(tuple((depth+wall)*n))
    return clean(door - about(pocket, hinge_point, hinge_axis, -angle)), about(pocket, hinge_point, hinge_axis, -angle)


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


# ================================================================ N3: BR captive snap-on bogie beam
# Ruling N3 §1 with amendments A1 (two clicks, separate pitch axis, captivity, G3-G5) and A2
# (against-gravity click: capture window >= 1.0 deg). Pitch axis O = (100, 7.2377, 4.60) along +Y
# (A1-1, no shift); the published fold trunnion stays frozen. Profile frame (u, w) = (x-100, z-4.60);
# beam angle phi > 0 = front axle down (CCW in u-right/w-up). Both new parts print with y vertical,
# so every in-plane feature is a layer outline and the 2D gates read the deposited layers directly.
import shapely.affinity as sa

N3_O = np.array([100., 7.2377, 4.60])
N3_DIR = np.array([0., 1., 0.])
N3_E = (np.array([1., 0, 0]), np.array([0., 0, 1]), np.array([0., -1, 0]))   # u, w, -y
BR_V = dict(
    v1=dict(pin_r=.60, bore_r=.81, ring_r=1.36, mouth=1.00, head_r=1.55, seat=(-2.60, -.65), stop=(1.45, 2.60), to_deg=13.5,
            cam_r=4.75, cam=(3., 24.), tip_min=4.92, tip_r=.12, arm=(5.20, 5.70), arm_deg=(-15., 23.5), tooth_deg=20.,
            ridge=[(-1.0, .21), (0., .25), (1.0, .275), (1.3, .285), (1.5, .26), (1.8, .12), (2.05, 0.), (2.6, -.05)],
            y_ring=(6.19, 7.79), y_box=(6.19, 8.29), y_slot=(6.07, 7.91), y_leg=(5.57, 8.40), notch=1.45, cut_z=6.30))
# v2 (A3): ridges raised from the deposited play (c_dep 0.165: the tooth pushes the beam 0.94c along the seat at
# level, 0.99c along the rod at take-off), arm moved out to keep 0.15 over the raised ridges, nose of the box trimmed
# to the cam radius (try0b corner at r 4.89 left 0.100 to the tooth), head take-off flat relieved 0.40 and a
# leg-integral stop rod with its pad over the beam's aft end (lever 7.0-7.45) as the only take-off stop.
# Ridges are ramps (stop-side flank rising to a crest, then a short fall): with the bore play the beam slides
# round its journal, so a short crest is passed by translation; the ramp keeps the tracked window >= 2 deg.
# Sized in 2D with the quasi-static play model below (rest I_eff 0.10-0.11, zero by 2.7 deg from each stop).
# Level: a shallow valley 0.25 deg past the seat holds the beam at the seat (the seat alone lets the beam roll
# about it while the pin drops into the mouth). Take-off: the ramp keeps falling 2.6 deg past the stop, so the
# detent always presses the beam onto the rod (the rod is the angular datum).
# The v2 tooth is a printable finger (deposited try0b/v2a: the slicer drops the tooth where it is narrower than
# about 0.40, tip r 5.12/5.50 instead of 4.92; a three-shape slice test printed R0.22 to r 4.927, R0.19 not at
# all): tip R0.22 (0.44 wide), base 0.48; sharp-crested ridges (zero interference beyond 3 deg).
BR_V["v2"] = dict(BR_V["v1"], bore_r=.78, arm=(5.55, 6.05), tooth_hw=2.5, tip_r=.22, trim=True,
                  ridge=[(-1.0, .40), (.3, .40), (1.9, .48), (2.0, 0.), (2.5, -.05)],
                  ridge_T=[(-2.15, .30), (.75, .47), (1.45, .57), (1.60, .57), (1.90, 0.), (2.40, -.05)],
                  rod=dict(relief=.40, u0=1.9, u1=6.75, pad=(7.0, 7.70), under=-.25, top=.35, trim=-.2), y_rod=(7.0, 8.40))

# v3 (third BR variant, deposit-driven): the slicer prints the thin ridge fins as R~0.21 humps (outer-wall bead),
# so the fin inputs are placed from the deposits (14 probes, n3/step2-br/_dx): level fin +1.0 deg / -0.05,
# take-off fin +1.6 deg / +0.06; the deposited clicks are binding, the CAD clicks are reported for reference.
BR_V["v3"] = dict(BR_V["v2"], ridge=[(0., .35), (1.3, .35), (2.9, .43), (3.0, -.05), (3.5, -.10)],
                  ridge_T=[(-.55, .36), (2.35, .53), (3.05, .63), (3.2, .63), (3.5, .06), (4.0, .01)])
# v4 (N3-A4, one extra variant): bore R0.78 -> 0.76 (literal G3 envelope) and a local head-arc relief to R1.60 from
# 200 deg onward (ramped over 200 -> 195 deg, atan2 angle in the profile plane), so the seat-flat end stays at
# u0 -1.407 (R1.55 at 204.8 deg) and the level seat is unchanged (the full R1.60 trial in v3 moved it and broke the click).
BR_V["v4"] = dict(BR_V["v3"], bore_r=.76, head_relief=(200., 195., 1.60))
# v3b (kit-10 fold-sweep fix; v3 beam, clicks, pin, tines, rod and arm unchanged): the v3 head's upper-left corner and the
# forward bar entered the frozen Fuselage-1 strip between the WR well and the BR bay (x 97.10-98.23, bottom z 5.27;
# 1.75 mm3 in the DOWN pose, 0 gap over fold 0..-20 deg). body_relief = the strip swept over the whole fold
# (0..-90 deg about the frozen trunnion, in the leg frame, sectioned at y 5.45-8.55 in 0.1 steps) grown 0.185 and
# simplified (contains the sweep +0.18: fold gate 0.15 + its 0.02 sampling bound); it is cut from the head.
# link = the bar rerouted under the strip: the region u -5.30..-2.40 (plus the v3 bar's forward end that roots the
# arm) minus the relief, minus the beam (v3 CAD) grown 0.20 over the free arc 3..T-3 deg and 0.10 over 0..3 and
# T-3..T+1.5 deg (concentric, hanging, both deposited seats), minus every head/rod-feasible beam pose -1.5..T+3 deg
# with play <= 0.201 grown 0.05, and minus the arm grown 0.25 below w 1.15 (the arm root stays at the v3 bar).
# Narrowest neck 0.46 (opening test) at u -2.94.
BR_V["v3b"] = dict(BR_V["v3"], body_relief=[
    (-6.055, 2.446), (-6.033, 2.499), (-5.982, 2.552), (-5.914, 2.581), (-5.877, 2.585), (-1.77, 2.585), (-1.699, 2.571),
    (-1.639, 2.531), (-1.616, 2.503), (-1.599, 2.471), (-1.585, 2.4), (-1.585, .636), (-1.599, .565), (-1.639, .505),
    (-1.667, .482), (-1.734, .455), (-1.77, .451), (-2.901, .455), (-2.937, .459), (-3.235, .557), (-3.543, .673),
    (-3.69, .734), (-3.912, .832), (-4.162, .953), (-4.502, 1.135), (-4.858, 1.349), (-5.084, 1.499), (-5.265, 1.628),
    (-5.544, 1.842), (-5.681, 1.956), (-6.022, 2.259), (-6.043, 2.289), (-6.066, 2.357), (-6.068, 2.394)],
    link=[(-2.562, -.391), (-2.575, -.287), (-2.593, -.228), (-2.629, -.177), (-2.69, -.133), (-2.721, -.084), (-2.776, -.059),
          (-2.896, -.064), (-2.945, -.049), (-4.46, -.128), (-4.842, -.14), (-4.867, -.149), (-4.883, -.168), (-4.945, -.173),
          (-4.973, -.199), (-4.978, -.226), (-4.971, -.394), (-5.279, -.394), (-5.294, -.019), (-5.281, .369), (-5.24, .756),
          (-5.167, 1.156), (-6.094, 1.156), (-6.094, 1.644), (-5.295, 1.644), (-5.087, 1.494), (-4.861, 1.344), (-4.505, 1.129),
          (-4.165, .948), (-3.915, .827), (-3.545, .667), (-3.237, .551), (-2.938, .453), (-2.406, .447), (-2.406, -.394)])
# v3c (kit-10 fold fix, try 2; v3 beam, clicks, pin, tines, rod and arm unchanged, bar = the v3b link): v3b's y-union relief
# also thinned the v3 head-arc wall at 150-165 deg to 0.17-0.30 in every layer; the slicer printed it as one bead 0.06 inside
# the arc (deposited R1.45 vs v3 1.51), so the ring met it (head pair 0.094, G3 early stops, level seat moved). The frozen
# strip's bottom rises with y (w 0.636 at y 5.45 -> 1.851 at 8.55; per-y sections of the whole fold sweep), so v3c applies
# the relief per 0.1-y slab: the v3b relief shifted up by wb(y0)-0.636, which contains K(y0) and K(y0+0.1) grown 0.17
# (checked, 0 area outside). Where the remaining wall next to the arc is thinner than thin_min (opening, only within r 2.05,
# u <= -0.9, w >= 0.25) it is removed: a clean window instead of a protruding single bead. The full v3 arc stays in every
# layer whose wall is >= thin_min; elsewhere the head is the v3 head.
BR_V["v3c"] = dict(BR_V["v3b"], thin_min=.45, relief_wb=[
    (5.45, .636), (5.55, .663), (5.65, .691), (5.75, .719), (5.85, .749), (5.95, .779), (6.05, .809), (6.15, .84), (6.25, .872),
    (6.35, .905), (6.45, .938), (6.55, .973), (6.65, 1.007), (6.75, 1.043), (6.85, 1.08), (6.95, 1.117), (7.05, 1.156),
    (7.15, 1.195), (7.25, 1.235), (7.35, 1.276), (7.45, 1.318), (7.55, 1.361), (7.65, 1.405), (7.75, 1.449), (7.85, 1.496),
    (7.95, 1.543), (8.05, 1.591), (8.15, 1.641), (8.25, 1.691), (8.35, 1.743), (8.45, 1.797), (8.55, 1.851)])


def br_head_y(p, head):
    """v3c: the head per 0.1-y slab, cut by the body relief shifted to that slab's strip bottom; any wall next to the
    arc left thinner than thin_min is opened to a window. Returns [(y0, y1, head polygon)]."""
    rel, w0 = sh.Polygon(p["body_relief"]), p["relief_wb"][0][1]
    win = disc(2.05).intersection(sh.box(-9., .25, -.9, 9.))
    r = p["thin_min"]/2
    out = []
    for (y0, wb), (y1, _) in zip(p["relief_wb"][:-1], p["relief_wb"][1:]):
        h = head.difference(sa.translate(rel, 0., wb-w0)).buffer(0)
        thin = h.difference(h.buffer(-r, quad_segs=32).buffer(r, quad_segs=32)).intersection(win)
        h = h.difference(thin.buffer(.002)).buffer(0)
        h = union_poly([g for g in getattr(h, "geoms", [h]) if g.area > .01])
        out.append((y0, y1, h))
    return out


def n3_uv(m, y):
    """Section of a 3D part at aircraft y in the (u, w) frame."""
    s = xz(m, y)
    return sa.translate(s, -100., -4.60)


def pol(r, b):
    """Point at radius r, beam/leg angle b (deg, measured downward from -u)."""
    b = np.deg2rad(b)
    return (-r*np.cos(b), -r*np.sin(b))


def disc(r, c=(0., 0.)):
    return sh.Point(*c).buffer(r, 64)


def arc_band(r0, r1, b0, b1, n=120):
    b = np.linspace(b0, b1, n)
    return sh.Polygon([pol(r1, x) for x in b] + [pol(r0, x) for x in b[::-1]]).buffer(0)


def ridge(p, b_stop, sgn, key="ridge"):
    """Click ridge on the cam: radial height H(s) above cam_r, s = offset (deg) from the stop toward the other stop."""
    if p.get(key+"_post"):
        # v2: printable round-topped post (crest radius rho >= the outer-wall bead half-width), centre s_c deg
        # from the stop, crest at cam_r + h; flanks tangent to the crest down to the cam
        s_c, h, rho = p[key+"_post"]
        C = pol(p["cam_r"]+h-rho, b_stop+sgn*s_c)
        w = np.rad2deg(1.5*rho/p["cam_r"])
        return sh.MultiPolygon([disc(rho, C), sh.Polygon([pol(p["cam_r"]-.4, b_stop+sgn*(s_c-w)), pol(p["cam_r"]-.4, b_stop+sgn*(s_c+w)),
                                                            pol(p["cam_r"]-.4, b_stop+sgn*s_c)])]).convex_hull
    s, h = np.array(p.get(key, p["ridge"])).T
    f = np.linspace(s[0], s[-1], 200)
    H = np.interp(f, s, h)
    pts = [pol(p["cam_r"]+x, b_stop+sgn*a) for a, x in zip(f, H)]
    pts += [pol(p["cam_r"]-.4, b_stop+sgn*f[-1]), pol(p["cam_r"]-.4, b_stop+sgn*f[0])]
    return sh.Polygon(pts).buffer(0)


def br_beam2d(p, lips=2, ridges=("L", "T")):
    c = stations("B")[0]
    wj = 1.925-4.60
    box_ = sh.box(-4.60, -1.65, 7.45, -.65)
    if p.get("trim"):   # v2: nothing but the ridges beyond the cam radius at the nose
        box_ = box_.intersection(disc(p["cam_r"]).union(sh.box(-2.95, -9, 9, 9)))
    jr = [disc(1.35, (x-100., wj)).difference(disc(.75, (x-100., wj))).difference(sh.box(x-100.5, wj-2, x-99.5, wj)) for x, _, _ in c]
    cam = sh.Polygon([pol(p["cam_r"], b) for b in np.linspace(*p["cam"], 80)] + [pol(2.0, p["cam"][1]), pol(2.0, p["cam"][0])])
    cam = cam.intersection(sh.box(-9, -9, -2.95, 9))
    parts = [box_, disc(p["ring_r"]), cam] + jr
    rp = []
    if "T" in ridges:
        rp.append(ridge(p, p["tooth_deg"]-p["to_deg"], +1, "ridge_T"))
    if "L" in ridges:
        rp.append(ridge(p, p["tooth_deg"], -1))
    if rp and p.get("ridge_open"):
        # as printed: the outer-wall bead cannot follow a crest sharper than its half-width (v2 deposits), so
        # the ridges are modelled (and exported) as the morphological opening of cam + ridges by ridge_open
        q, rho = disc(p["cam_r"]), p["ridge_open"]
        rp = [union_poly([q, x]).buffer(-rho, quad_segs=32).buffer(rho, quad_segs=32).intersection(x.buffer(.02)) for x in rp]
    parts += rp
    m = union_poly(parts).difference(disc(p["bore_r"])).difference(sh.box(-p["mouth"]/2, 0., p["mouth"]/2, 3.))
    if lips < 2:     # control: one jaw tip (lip) removed down to the bore centre line
        m = m.difference(sh.box(0., 0., 3., 3.).intersection(disc(p["ring_r"]+.01)))
    return m.buffer(0)


def br_head2d(p):
    """Leg head in the beam plane: level seat flat (w -0.65), clearance arc, take-off stop flat
    (= the beam's aft box top turned to to_deg), forward bar, curved flexure arm and rounded tooth."""
    rot = lambda q, d: sa.rotate(sh.Point(q), d, origin=(0, 0)).coords[0]
    u0 = -np.sqrt(p["head_r"]**2-.65**2)
    wf = -.65+(p["rod"]["relief"] if p.get("rod") else 0.)   # v2: take-off flat relieved, the rod is the stop
    s0, s1 = rot((p["stop"][0], wf), p["to_deg"]), rot((p["stop"][1], wf), p["to_deg"])
    a0, a1 = np.arctan2(-.65, u0), np.arctan2(s0[1], s0[0])
    tt = np.linspace(a0, a1+2*np.pi*(a1 < a0)-2*np.pi, 80 if not p.get("head_relief") else 240)
    rr = np.full(len(tt), p["head_r"])
    if p.get("head_relief"):      # v4: inner arc radius ramps head_r -> r1 from d0 to d1 deg (decreasing angle), r1 beyond
        d0, d1, r1 = p["head_relief"]
        rr = p["head_r"]+(r1-p["head_r"])*np.clip((d0-np.degrees(tt) % 360.)/(d0-d1), 0., 1.)
    arc = [(r_*np.cos(t), r_*np.sin(t)) for t, r_ in zip(tt, rr)]
    head = sh.Polygon([(p["seat"][0], -.65)] + arc + [s0, s1, (s1[0], .45), (.95, 2.15), (-.95, 2.15), (p["seat"][0], 1.65)]).buffer(0)
    bar = sh.box(-p["arm"][1]-.05, 1.15, p["seat"][0]+.2, 1.65)
    head_y = None
    if p.get("body_relief"):      # v3b: head clear of the swept frozen body strip; bar rerouted under it
        bar = sh.Polygon(p["link"]).difference(sh.Polygon(p["body_relief"])).buffer(0)
        if p.get("relief_wb"):    # v3c: the relief follows the strip per 0.1-y slab (br_head_y); 2D head = union over band A
            head_y = br_head_y(p, head)
            head = union_poly([h for a, b, h in head_y if b > p["y_ring"][0] and a < p["y_ring"][1]])
        else:
            head = head.difference(sh.Polygon(p["body_relief"])).buffer(0)
    arm = arc_band(p["arm"][0], p["arm"][1], p["arm_deg"][0], p["arm_deg"][1])
    tc = pol(p["tip_min"]+p["tip_r"], p["tooth_deg"])
    hw = p.get("tooth_hw", 2.2)
    tooth = sh.MultiPolygon([disc(p["tip_r"], tc), arc_band(p["arm"][0]-.02, p["arm"][0]+.05, p["tooth_deg"]-hw, p["tooth_deg"]+hw)]).convex_hull
    H = dict(head=head, bar=bar, arm=arm, tooth=tooth, flats=sh.MultiLineString([[(p["seat"][0], -.65), (u0, -.65)], [s0, s1]]))
    if head_y:
        H["head_y"] = head_y
    if p.get("rod"):
        r = p["rod"]
        poly = sh.Polygon([(r["u0"], r["under"]), (r["u1"], r["under"]), (r["pad"][0], -.65), (r["pad"][1], -.65),
                           (r["pad"][1], r["top"]), (r["u0"], r["top"])])
        rt = p["to_deg"]+r.get("trim", 0.)      # trim: the rod set so the literal play envelope is centred on T
        H["rod"] = sa.rotate(poly, rt, origin=(0, 0))
        H["pad"] = sa.rotate(sh.LineString([(r["pad"][0], -.65), (7.45, -.65)]), rt, origin=(0, 0))
        H["flats"] = sh.MultiLineString([[(p["seat"][0], -.65), (u0, -.65)], list(H["pad"].coords)])
    return H


def n3_slab(poly, y0, y1):
    return slab(poly, -y1, -y0, (100., 0., 4.60), N3_E)


def br_parts(p, leg_src):
    """3D beam and leg (aircraft frame, beam level)."""
    beam2 = br_beam2d(p)
    beam = n3_slab(beam2, *p["y_box"]) - n3_slab(disc(p["notch"]), p["y_ring"][1], p["y_box"][1]+.1)
    H = br_head2d(p)
    yl, ys = p["y_leg"], p["y_slot"]
    neck = sh.box(-.65, 0., .65, 2.0)
    if "head_y" in H:   # v3c: head per 0.1-y slab (relief follows the rising body strip)
        hs = [n3_slab(union_poly([h, H["bar"]]), max(a, yl[0]), min(b, yl[1])) for a, b, h in H["head_y"] if min(b, yl[1]) > max(a, yl[0])+1e-6]
    else:
        hs = [n3_slab(union_poly([H["head"], H["bar"]]), *yl)]
    parts = hs + [
             n3_slab(union_poly([H["arm"], H["tooth"]]).union(H["bar"]), ys[0], yl[1]),
             n3_slab(union_poly([disc(1.30), neck]), ys[1], yl[1]),                                  # bed-side tine
             n3_slab(union_poly([disc(max(p["head_r"], p.get("head_relief", (0, 0, 0))[2])+.05).intersection(sh.box(-9, -.30, 9, 9)), neck]),
                     yl[0], ys[0]),   # top tine (v4: overlaps the relieved head arc by the same 0.05)
             n3_slab(disc(p["pin_r"]), *yl)]
    if "rod" in H:
        parts.append(n3_slab(H["rod"], *p["y_rod"]))
    old = array_mesh(leg_src)
    cut = old - box((92., 1., -2.), (110., 10., p["cut_z"]))
    leg = clean(union([cut] + parts))
    return dict(beam=clean(beam), leg=leg, beam2=beam2, head2=H)


def n3_rotors():
    from c3_gear_pose import rotors as prot
    w = prot(R)
    c = stations("B")[0]
    return {k: w[k].translate(xyz) for k, xyz in zip(("BR1", "BR2", "BR3"), c)}


def n3_mass(beam, rot):
    from c3_gear_pose import centroid
    vs = [centroid(m) for m in [beam] + list(rot.values())]
    v = sum(a for a, _ in vs)
    cg = sum(a*np.asarray(c) for a, c in vs)/v
    return dict(volume_mm3=float(v), mass_g=float(v*1.24e-3), weight_N=float(v*1.24e-6*9.81), cg=cg.tolist(),
                cg_uw=[float(cg[0]-100), float(cg[2]-4.60)])


def interference(beam2, tooth, phi, base=0.):
    """Radial outward shift (mm) of the tooth needed to clear the beam turned by phi (deg)."""
    b = sa.rotate(beam2, phi, origin=(0, 0))
    c = np.asarray(tooth.centroid.coords[0]); d = c/np.linalg.norm(c)
    loc = b.intersection(tooth.buffer(.6))
    if loc.intersection(tooth).area < 1e-9:
        return 0.
    lo, hi = 0., .6
    for _ in range(30):
        m = (lo+hi)/2
        if loc.intersection(sa.translate(tooth, *(m*d))).area < 1e-9:
            hi = m
        else:
            lo = m
    return hi


def click_curve(beam2, tooth, k, phis):
    I = np.array([interference(beam2, tooth, f) for f in phis])
    dI = np.gradient(I, np.deg2rad(phis))
    return I, -k*I*dI          # torque on the beam, N.mm, + = toward larger phi


def grav_moment(mass, g_air, phi):
    """Gravity moment on the beam about the pitch axis (N.mm, + = toward larger phi)."""
    u, w = mass["cg_uw"]
    t = np.deg2rad(phi)
    uu, ww = u*np.cos(t)-w*np.sin(t), u*np.sin(t)+w*np.cos(t)
    F = mass["weight_N"]*np.asarray(g_air)
    return uu*F[2]-ww*F[0]


def settle(phis, tdet, mass, g_air, start, stops, det=True, steps=20000):
    """Quasi-static overdamped walk: follow the net moment to rest or a hard stop."""
    f = float(start)
    for _ in range(steps):
        t = (np.interp(f, phis, tdet) if det else 0.)+grav_moment(mass, g_air, f)
        if abs(t) < 1e-7:
            break
        nf = min(max(f+np.sign(t)*.002, stops[0]), stops[1])
        if nf == f:
            break
        f = nf
    return f


N3_LEG_SRC = R/"sg01-main/run10/parts/leg-BR.npz"
N3_STAND = R/"roof-stand-05"


def g_stand():
    D = np.asarray(read(N3_STAND/"stand.json")["display"])[:3, :3]
    return D.T @ np.array([0., 0., -1.])


def arm_k(p, t=None, b=None):
    """Cantilever rate of the curved flexure arm at the tooth (E 3.5 GPa)."""
    rm = sum(p["arm"])/2
    t = t or (p["arm"][1]-p["arm"][0])
    b = b or (p["y_leg"][1]-p["y_slot"][0])
    root = -np.rad2deg(np.arcsin(1.15/rm))
    L = rm*np.deg2rad(p["tooth_deg"]-root)
    I = b*t**3/12
    return dict(k_N_per_mm=3*E_PLA*I/L**3, L=L, t=t, b=b, strain_at_0p10=1.5*t*.10/L**2)


def click_report(p, beam2, tooth, k, mass, tag, out, g=None):
    """Interference and moment curves, both stops: rest interference, crest, zero band, capture windows,
    retention ratio (A1-1 / A1-4) and the settle tests (A1-1 / A2)."""
    g = g_stand() if g is None else g
    T = p["to_deg"]
    phis = np.round(np.arange(-1.0, T+1.0001, .02), 4)
    I, tq = click_curve(beam2, tooth, k, phis)
    tg = np.array([grav_moment(mass, g, f) for f in phis])
    at = lambda f: float(np.interp(f, phis, I))
    # interference must be 0 for every angle > 3 deg from either stop (inside the travel)
    far = (phis > 3.0) & (phis < T-3.0)
    zero_far = float(I[far].max()) if far.any() else 0.
    res = dict(phis=[float(phis[0]), float(phis[-1]), .02], k=k)
    for name, stop, sgn in (("level", 0., -1), ("takeoff", T, +1)):
        side = (phis >= min(stop, stop-sgn*3.0)) & (phis <= max(stop, stop-sgn*3.0))
        Iside = I[side]; fs = phis[side]
        icrest = int(np.argmax(Iside))
        crest_off = float(abs(fs[icrest]-stop))
        # moment toward the stop: sgn*tq ; gravity toward the stop: sgn*tg
        net = sgn*(tq+tg)
        win = 0.
        for f in np.arange(0., 3.0, .02):
            if np.interp(stop-sgn*f, phis, net) > 0 or f == 0.:
                win = f
            else:
                break
        rel = float(np.max(np.abs(tq[side][:icrest+1] if sgn < 0 else tq[side][icrest:]))) if len(Iside) else 0.
        rel = float(np.max(np.abs(tq[(phis >= min(stop, fs[icrest])) & (phis <= max(stop, fs[icrest]))])))
        grav_with = bool(sgn*grav_moment(mass, g, stop-sgn*1.0) > 0)
        res[name] = dict(stop_deg=stop, rest_interference_mm=at(stop), crest_mm=float(Iside.max()), crest_offset_deg=crest_off,
                         capture_window_deg=round(win, 3), release_torque_Nmm=rel, gravity_at_stop_Nmm=float(tg[np.argmin(abs(phis-stop))]),
                         gravity_class="with" if grav_with else "against",
                         zero_beyond_deg=float(max([abs(f-stop) for f, i in zip(phis, I) if i > 1e-4 and abs(f-stop) <= 6.] or [0.])))
    res["max_interference_far_from_stops_mm"] = zero_far
    res["max_gravity_moment_Nmm"] = mass["weight_N"]*float(np.hypot(*mass["cg_uw"]))
    for name in ("level", "takeoff"):
        r = res[name]
        r["retention_ratio"] = r["release_torque_Nmm"]/res["max_gravity_moment_Nmm"]
    # settle tests
    st = {}
    for name, stop, sgn in (("level", 0., -1), ("takeoff", T, +1)):
        r = res[name]
        if r["gravity_class"] == "with":
            starts = dict(test=stop-sgn*3.5)
            ctl = dict(start=stop-sgn*3.5)
        else:
            starts = dict(test=stop-sgn*max(r["capture_window_deg"]-.1, 0.))
            ctl = dict(start=stop-sgn*(r["capture_window_deg"]+.5))
        e = settle(phis, tq, mass, g, starts["test"], (0., T))
        nd = settle(phis, tq, mass, g, starts["test"], (0., T), det=False)
        out_ = settle(phis, tq, mass, g, ctl["start"], (0., T))
        st[name] = dict(class_=r["gravity_class"], start=starts["test"], end=e, ok=abs(e-stop) <= .5,
                        NEG_detent_deleted_end=nd, neg_detent_fails=abs(nd-stop) > .5,
                        NEG_outside_start=ctl["start"], NEG_outside_end=out_, neg_outside_fails=abs(out_-stop) > .5 if r["gravity_class"] == "against" else None)
    res["settle"] = st
    write(out/f"clicks-{tag}.json", res)
    np.savez(out/f"clicks-{tag}.npz", phis=phis, I=I, tq=tq, tg=tg)
    return res


def clearance_report(p, beam2, H, phis=None, contact=None):
    """Beam vs leg head over the travel: overlap area, clearance of non-contact features."""
    phis = np.arange(0., p["to_deg"]+.001, .25) if phis is None else phis
    flats = H["flats"].buffer(.30)
    nonc = union_poly([H["head"].difference(flats), H["bar"], H["arm"]])
    worst = dict(overlap_mm2=0., nonc_gap=9., at=None)
    for f in phis:
        b = sa.rotate(beam2, f, origin=(0, 0))
        ov = b.intersection(union_poly([H["head"], H["bar"], H["arm"]])).area
        g = b.distance(nonc)
        worst["overlap_mm2"] = max(worst["overlap_mm2"], ov)
        if g < worst["nonc_gap"]:
            worst["nonc_gap"], worst["at"] = g, float(f)
    # tooth vs cam base between the clicks (no binding away from the clicks): > 3 deg from either stop
    mid = [f for f in phis if 3.0 < f < p["to_deg"]-3.0]
    worst["tooth_gap_between_clicks"] = min(sa.rotate(beam2, f, origin=(0, 0)).distance(H["tooth"]) for f in mid) if mid else None
    return worst


def stop_angles(beam2, head, pin_r, bore_r, play_steps=16):
    """Angle at which the turning beam first touches the head flats, the bore centre anywhere on the
    radial-play circle (G3 at worst play). Returns (min, max) of the level and take-off stop angles."""
    c = max(bore_r-pin_r, 0.)
    offs = [(0., 0.)]+[(c*np.cos(t), c*np.sin(t)) for t in np.linspace(0, 2*np.pi, play_steps, endpoint=False)]
    res = {}
    for name, f0, f1 in (("level", 3., -3.), ("takeoff", 10., 17.)):
        vals = []
        for o in offs:
            lo, hi = f0, f1
            hit = lambda f: sa.translate(sa.rotate(beam2, f, origin=(0, 0)), *o).intersection(head).area > 1e-6
            if hit(f0):
                vals.append(np.nan); continue
            if not hit(f1):
                vals.append(np.nan); continue
            for _ in range(30):
                m = (lo+hi)/2
                if hit(m):
                    hi = m
                else:
                    lo = m
            vals.append(lo)
        res[name] = dict(min=float(np.nanmin(vals)), max=float(np.nanmax(vals)), play_mm=c)
    return res


def n3_br_parts(out, v):
    p = BR_V[v]
    out.mkdir(parents=True, exist_ok=True)
    (out/"parts").mkdir(exist_ok=True)
    P = br_parts(p, N3_LEG_SRC)
    rows = dict(variant=v, params=p, pitch_axis=dict(point=N3_O.tolist(), direction=N3_DIR.tolist(), shift_mm=[0., 0.]),
                fold_axis=dict(point=[100., 7.2377, 13.0], direction=[0.1571, 0.9817, 0.1080], note="frozen (A1-1)"))
    for k in ("beam", "leg"):
        m = P[k]
        save_mesh(out/"parts"/f"{k}-BR.npz", m)
        _stl(out/"parts"/f"{k}-BR.stl", m)
        rows[k] = dict(volume_mm3=m.volume(), bodies=len(m.decompose()), genus=m.genus(), bounds=np.asarray(m.bounding_box()).round(3).tolist())
        reload_gate(out, out/"parts"/f"{k}-BR.npz", k)
    rows["published_leg_volume_mm3"] = array_mesh(N3_LEG_SRC).volume()
    rot = n3_rotors()
    rows["moving"] = n3_mass(P["beam"], rot)
    rows["k"] = arm_k(p)
    log(out, "N3 BR %s parts: beam %.2f mm3 %d body, leg %.2f mm3 %d body (published leg %.2f); moving %.2f mm3 %.4f g CG u %.3f w %.3f" % (
        v, rows["beam"]["volume_mm3"], rows["beam"]["bodies"], rows["leg"]["volume_mm3"], rows["leg"]["bodies"], rows["published_leg_volume_mm3"],
        rows["moving"]["volume_mm3"], rows["moving"]["mass_g"], *rows["moving"]["cg_uw"]))
    write(out/"parts.json", rows)
    return P, rows


def n3_br_cad(out, v):
    """Parts plus the CAD-level 2D gates (the binding ones rerun on the deposited layers)."""
    P, rows = n3_br_parts(out, v)
    p = BR_V[v]
    H = P["head2"]
    beam2 = P["beam2"]
    k = rows["k"]["k_N_per_mm"]
    cl = clearance_report(p, beam2, H)
    ck = click_report(p, beam2, H["tooth"], k, rows["moving"], "cad", out)
    sa_ = stop_angles(beam2, H["head"], p["pin_r"], p["bore_r"])
    rows.update(cad_clearance=cl, cad_stops=sa_)
    write(out/"cad-2d.json", dict(clearance=cl, stops=sa_, clicks={k_: v_ for k_, v_ in ck.items() if k_ != "phis"}))
    log(out, "CAD 2D: overlap %.2e mm2, non-contact gap %.3f @%s, tooth-cam gap between clicks %.3f; stops level %.3f..%.3f, TO %.3f..%.3f (play %.2f)" % (
        cl["overlap_mm2"], cl["nonc_gap"], cl["at"], cl["tooth_gap_between_clicks"], sa_["level"]["min"], sa_["level"]["max"],
        sa_["takeoff"]["min"], sa_["takeoff"]["max"], sa_["level"]["play_mm"]))
    for n in ("level", "takeoff"):
        r = ck[n]
        log(out, "CAD click %s: rest I %.3f, crest %.3f at %.2f deg, nonzero to %.2f deg, window %.2f deg, release %.3f Nmm, gravity %.2e Nmm (%s), ratio %.0f; settle %s" % (
            n, r["rest_interference_mm"], r["crest_mm"], r["crest_offset_deg"], r["zero_beyond_deg"], r["capture_window_deg"], r["release_torque_Nmm"],
            r["gravity_at_stop_Nmm"], r["gravity_class"], r["retention_ratio"], ck["settle"][n]))
    lay = [(sa.translate(H["head"].union(H["bar"]).union(H["arm"]).union(H["tooth"]), 100, 4.6), (220, 60, 60)),
           (sa.translate(beam2, 100, 4.6), (90, 120, 230)),
           (sa.translate(sa.rotate(beam2, p["to_deg"], origin=(0, 0)), 100, 4.6), (240, 170, 60)),
           (sa.translate(disc(p["pin_r"]), 100, 4.6), (60, 60, 60))]
    draw(out/"br-profile.png", lay, (93.5, -.5), (108.5, 7.5), px=80, title=f"BR {v}: leg head red, beam level blue / take-off orange")
    draw(out/"br-clicks.png", lay, (94.0, 1.5), (97.0, 5.5), px=300, title=f"BR {v} clicks")
    return P, rows


# ---------------------------------------------------------------- N3 BR v2: play-aware 2D gates (A3)
# The beam is free inside its journal play: the tooth pushes it until the bore meets the pin (or the seat / rod /
# tine stops it), so the click works on the effective interference I_eff(phi) = min over admissible shifts d.
DETENT_PAIR = dict(pair=["leg tooth (flexure arm tip)", "beam click ridges L (level) and T (take-off)"],
                   note="predeclared detent-contact pair (A3): exempt from the 0.15 no-binding gap; every other pair is gated",
                   stop_pairs=dict(level=["leg head seat flat (u -2.60..-1.41, w -0.65)", "beam box top"],
                                   takeoff=["leg stop-rod pad (lever 7.0-7.45)", "beam aft box top"],
                                   rule="angular datums: contact at their own stop; gated as a gap that opens monotonically "
                                        "from that stop and is >= 0.15 from 6.5 deg on (the seat sits at r 1.41-2.60, so "
                                        "r sin(3 deg) <= 0.136 < 0.15 is geometric); vs every other feature >= 0.15 from 3 deg"))


def n3_obstacles(p, H):
    """Leg features the beam may not enter (the tooth is the spring contact): zone A = ring y range,
    zone B = notch y range (adds the bed-side tine)."""
    A = union_poly([H["head"], H["bar"], H["arm"], disc(p["pin_r"])] + ([H["rod"]] if "rod" in H else []))
    return A, A.union(union_poly([disc(1.30), sh.box(-.65, 0., .65, 2.0)]))


def pose2(g, phi, d=(0., 0.)):
    return sa.translate(sa.rotate(g, phi, origin=(0, 0)), *d)


class Play2D:
    """Beam (zones A/B) vs the leg in the profile plane, with the journal play as a free 2D shift."""
    def __init__(self, p, beam2, H, rmax=.36, ray=10.):
        win = sh.box(-6.5, -2.4, 8.2, 3.)
        self.bA = beam2.intersection(win).simplify(.002)
        self.bB = beam2.difference(disc(p["notch"])).intersection(win).simplify(.002)
        self.oA, self.oB = n3_obstacles(p, H)
        # touching is allowed: test against obstacles eroded by 1.5 um (prepared for speed)
        self.eA, self.eB = self.oA.buffer(-.0015), self.oB.buffer(-.0015)
        sh.prepare(self.eA); sh.prepare(self.eB)
        self.tooth = H["tooth"]
        c = np.asarray(self.tooth.centroid.coords[0]); self.td = c/np.linalg.norm(c)
        self.rmax, self.th = rmax, np.deg2rad(np.arange(0., 360., ray))

    def ok(self, phi, d, tol=2e-6):
        return not (self.eA.intersects(pose2(self.bA, phi, d)) or self.eB.intersects(pose2(self.bB, phi, d)))

    def reach(self, phi, t, step=.02):
        """Largest admissible shift along direction t (contiguous from 0); None if d=0 itself is blocked."""
        u = np.array([np.cos(t), np.sin(t)])
        if not self.ok(phi, (0., 0.)):
            return None
        lo, hi = 0., self.rmax
        if self.ok(phi, hi*u):
            return hi
        for _ in range(9):
            m = (lo+hi)/2
            lo, hi = (m, hi) if self.ok(phi, m*u) else (lo, m)
        return lo

    def interference(self, phi, d):
        b = pose2(self.bA, phi, d)
        loc = b.intersection(self.tooth.buffer(.7))
        if loc.intersection(self.tooth).area < 1e-9:
            return 0.
        lo, hi = 0., .8
        for _ in range(24):
            m = (lo+hi)/2
            lo, hi = (lo, m) if loc.intersection(sa.translate(self.tooth, *(m*self.td))).area < 1e-9 else (m, hi)
        return hi

    def eff(self, phi):
        """(I_eff, d*) over the admissible play set; (nan, None) if no admissible pose at this angle."""
        best = (np.inf, None)
        if self.ok(phi, (0., 0.)):
            best = (self.interference(phi, (0., 0.)), (0., 0.))
            for t in self.th:
                r = self.reach(phi, t)
                d = (r*np.cos(t), r*np.sin(t))
                i = self.interference(phi, d)
                if i < best[0]:
                    best = (i, d)
            return best
        # beyond the concentric stop: some shift may still admit the angle
        for t in self.th:
            for r in np.arange(.02, self.rmax+1e-9, .02):
                d = (r*np.cos(t), r*np.sin(t))
                if self.ok(phi, d):
                    i = self.interference(phi, d)
                    if i < best[0]:
                        best = (i, d)
        return (np.nan, None) if best[1] is None else best

    def stop(self, d, lo, hi, n=26):
        """Angle where the beam shifted by d first meets the leg, turning from lo (free) toward hi (blocked)."""
        if not self.ok(lo, d) or self.ok(hi, d):
            return np.nan
        for _ in range(n):
            m = (lo+hi)/2
            lo, hi = (m, hi) if self.ok(m, d) else (lo, m)
        return lo

    def pin_reach(self, phi, t):
        """Bore-on-pin (or tine) shift along t at angle phi, ignoring the head, seat and rod."""
        u = np.array([np.cos(t), np.sin(t)])
        pin = disc(BR_V_cur["pin_r"]); tine = union_poly([disc(1.30), sh.box(-.65, 0., .65, 2.0)])
        okp = lambda r: pose2(self.bA, phi, r*u).intersection(pin).area < 2e-6 and pose2(self.bB, phi, r*u).intersection(tine).area < 2e-6
        lo, hi = 0., self.rmax
        if okp(hi):
            return hi
        for _ in range(12):
            m = (lo+hi)/2
            lo, hi = (m, hi) if okp(m) else (lo, m)
        return lo


BR_V_cur = {}


def jsafe(o):
    """JSON-safe copy: nan/inf -> None (the writer rejects them)."""
    if isinstance(o, dict):
        return {str(k): jsafe(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsafe(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return jsafe(o.tolist())
    return o


class Quasi:
    """Quasi-static beam: E(phi, d) = 1/2 k I(phi, d)^2 + gravity potential; the journal shift d is free inside
    the play and settles to the local minimum of E (contacts do no work), so the moment at an imposed angle is
    -dE/dphi along the tracked path. Settling is a joint (phi, d) descent from a start state."""
    def __init__(self, PL, k, mass, g, rlev=5.0):
        self.PL, self.k, self.m, self.rl = PL, k, mass, rlev
        self.gw = mass["weight_N"]*np.array([g[0], g[2]])
        self.cg = np.asarray(mass["cg_uw"], float)
        self.dirs2 = [np.array([np.cos(t), np.sin(t)]) for t in np.deg2rad(np.arange(0, 360, 45))]
        self.dirs3 = [np.array(v, float) for v in np.stack(np.meshgrid([-1, 0, 1], [-1, 0, 1], [-1, 0, 1]), -1).reshape(-1, 3) if any(v)]

    def U(self, phi, d):
        t = np.deg2rad(phi)
        u, w = self.cg
        pos = np.array([u*np.cos(t)-w*np.sin(t), u*np.sin(t)+w*np.cos(t)])+np.asarray(d)
        return -float(self.gw @ pos)

    def E(self, phi, d, k=None):
        k = self.k if k is None else k
        if not self.PL.ok(phi, d):
            return np.inf
        I = self.PL.interference(phi, d) if k > 0 else 0.
        return .5*k*I*I+self.U(phi, d)

    def project(self, phi, d, k=None):
        if self.PL.ok(phi, d):
            return np.asarray(d, float)
        best = (np.inf, None)
        for r in (.005, .01, .02, .04, .07, .10):
            for t in np.deg2rad(np.arange(0, 360, 22.5)):
                q = np.asarray(d)+r*np.array([np.cos(t), np.sin(t)])
                if np.hypot(*q) <= self.PL.rmax:
                    e = self.E(phi, q, k)
                    if e < best[0]:
                        best = (e, q)
            if best[1] is not None:
                return best[1]
        return None

    def descend_d(self, phi, d, k=None, steps=(.02, .01, .005, .0025)):
        d = self.project(phi, d, k)
        if d is None:
            return None, np.inf
        e = self.E(phi, d, k)
        for st in steps:
            for _ in range(60):
                cand = [(self.E(phi, d+st*v, k), d+st*v) for v in self.dirs2 if np.hypot(*(d+st*v)) <= self.PL.rmax]
                ce, cd = min(cand, key=lambda c: c[0])
                if ce < e-1e-12:
                    e, d = ce, cd
                else:
                    break
        return d, e

    def track(self, phis, d0, k=None):
        """Imposed angles in order; d follows its local minimum. Stops at the first inadmissible angle."""
        k = self.k if k is None else k
        d = np.asarray(d0, float)
        rows = []
        for f in phis:
            d, e = self.descend_d(f, d, k)
            if d is None:
                break
            I = self.PL.interference(f, d) if k > 0 else 0.
            rows.append((float(f), float(I), float(e), float(d[0]), float(d[1])))
        return np.array(rows)

    def settle(self, phi, d, k=None, steps=(.10, .05, .02, .01), it=1500):
        """Quasi-static settle: descend E over phi, the journal shift d relaxing to its local minimum at every
        candidate angle (translation is stiff and fast; rotation is the slow mode)."""
        k = self.k if k is None else k
        d, e = self.descend_d(phi, d, k)
        if d is None:
            return float(phi), None, 0
        f, n = float(phi), 0
        for st in steps:
            while n < it:
                n += 1
                cand = []
                for sg in (-1., 1.):
                    dd, ee = self.descend_d(f+sg*st, d, k)
                    if dd is not None:
                        cand.append((ee, f+sg*st, dd))
                if not cand:
                    break
                ce, cf, cd = min(cand, key=lambda c: c[0])
                if ce < e-1e-13:
                    e, f, d = ce, cf, cd
                else:
                    break
        return f, [float(d[0]), float(d[1])], n


def click_track(Q, stop, sgn, span=4.0, dphi=.05):
    """Outbound (release) and inbound (capture) tracks for the click at `stop`; sgn -1 = level (free side is
    phi > stop), +1 = take-off (free side is phi < stop). Moments are toward the stop (+) / away (-)."""
    out_ph = np.round(stop-sgn*np.arange(0., span+1e-9, dphi), 4)
    d0, _ = Q.descend_d(stop, (0., 0.))
    tr_out = Q.track(out_ph, d0)
    tr_in = Q.track(out_ph[::-1], Q.descend_d(out_ph[-1], (0., 0.))[0])
    res = {}
    for nm, tr in (("out", tr_out), ("in", tr_in)):
        f, I, E = tr[:, 0], tr[:, 1], tr[:, 2]
        M = -np.gradient(E, np.deg2rad(f))*sgn          # net moment toward the stop (detent + gravity)
        Es = .5*Q.k*I*I
        Md = -np.gradient(Es, np.deg2rad(f))*sgn          # detent only
        res[nm] = dict(phi=f, I=I, M=M, Md=Md, d=tr[:, 3:5])
    # the capture window is measured with the bogie in the click (outbound track, stop-side): the arc from the
    # stop over which the net (detent + gravity) moment points to the stop at every step
    o = res["out"]
    off = np.abs(o["phi"]-stop)
    ic = int(np.argmax(o["I"]))
    rel = float(np.max(o["Md"][:ic+1])) if ic > 0 else 0.
    # window at the ruling's 0.1 deg steps (A2-3): net moment from the energy difference over each 0.1 deg step
    E = tr_out[:, 2]
    k2 = max(int(round(.1/dphi)), 1)
    win = 0.
    for j in range(0, len(off)-k2, k2):
        if E[j+k2]-E[j] <= 0:      # net (detent + gravity) energy does not rise away from the stop: no restoring moment
            break
        win = float(off[j+k2])
    jw = int(np.argmin(np.abs(off-max(win-.1, 0.))))
    return dict(rest_I=float(o["I"][0]), rest_d=o["d"][0].tolist(), crest_I=float(o["I"][ic]), crest_off=float(off[ic]),
                release_Nmm=rel, window_deg=win, zero_from=float(max([a for a, i in zip(off, o["I"]) if i > 2e-3] or [0.])),
                tracks={nm: dict(phi=r["phi"].tolist(), I=r["I"].tolist(), M=r["M"].tolist(), d=r["d"].tolist()) for nm, r in res.items()},
                d_in_at_start=o["d"][jw].tolist())


def play_envelope(PL, T, dirs=np.arange(0., 360., 10.), fr=np.arange(0., 1.0001, .125)):
    """Literal G3 play envelope: for every play direction and every admissible shift along it (fractions of the
    bore-on-pin reach), the angle where the beam meets its take-off stop turning from T-3 (or the nearest free angle
    above T-6). Shifts not admissible at any angle in T-6..T are not reachable in the take-off band (bore jammed in
    the mouth) and are listed as such."""
    rows = []
    for td in dirs:
        t = np.deg2rad(td)
        r = PL.pin_reach(T, t)
        for f in fr:
            d = (f*r*np.cos(t), f*r*np.sin(t))
            lo = next((a for a in np.arange(T-3., T-6.01, -.25) if PL.ok(a, d)), np.nan)
            s = PL.stop(d, lo, T+5.) if lo == lo else np.nan
            rows.append(dict(dir_deg=float(td), frac=float(f), r=float(f*r), stop=float(s), admissible=bool(s == s)))
    st = np.array([x["stop"] for x in rows if x["admissible"]])
    return dict(rows=rows, env=[float(st.min()), float(st.max())], halfwidth=float(np.max(np.abs(st-T))),
                n_inadmissible=int(sum(not x["admissible"] for x in rows)))


def pair_gaps(p, beam2, H, phis, shifts):
    """No binding (A1-2/A3): every leg/beam pair except the declared detent pair, over the travel away from the
    clicks, at each listed journal shift. The detent pair (tooth vs ridges) is reported, not gated."""
    base = br_beam2d(p, ridges=())
    ridges = beam2.difference(base)
    zA, zB = beam2, beam2.difference(disc(p["notch"]))
    feats = dict(head=H["head"], bar=H["bar"], arm=H["arm"], tooth_vs_cam_base=H["tooth"])
    if "rod" in H:
        feats["rod"] = H["rod"]
    rows = {}
    for nm, F in feats.items():
        w = (9., None, None)
        for f in phis:
            for d in shifts:
                tgt = pose2(base if nm == "tooth_vs_cam_base" else zA, f, d)
                g_ = tgt.distance(F)
                if nm != "tooth_vs_cam_base" and nm != "arm":
                    g_ = min(g_, pose2(zB, f, d).distance(F))
                if g_ < w[0]:
                    w = (g_, float(f), [float(x) for x in d])
        rows[nm] = dict(gap=w[0], at_deg=w[1], shift=w[2])
    tine = union_poly([disc(1.30), sh.box(-.65, 0., .65, 2.0)])
    rows["tine"] = min((dict(gap=pose2(zB, f, d).distance(tine), at_deg=float(f), shift=[float(x) for x in d]) for f in phis for d in shifts), key=lambda r: r["gap"])
    det = [(pose2(ridges, f, d).distance(H["tooth"]), float(f)) for f in phis for d in shifts]
    rows["DECLARED_detent_pair_tooth_vs_ridges"] = dict(gap=min(det)[0], at_deg=min(det)[1], gated=False)
    return rows


def n3_br_gates2d(out, v, P, rows, tag="cad", c_note="CAD", mk=None, pairs_fn=None):
    """v2 2D gates: effective clicks, settle (A2/A3), G3 equilibrium and literal envelope with controls, pairs.
    mk(arm=True, rod=0.) builds the play model (CAD by default; the deposited layers in n3_br_dep)."""
    global BR_V_cur
    p = BR_V[v]; BR_V_cur = p
    H, beam2 = P["head2"], P["beam2"]
    k = rows["k"]["k_N_per_mm"]
    g = g_stand()
    if mk is None:
        def mk(arm=True, rod=0.):
            H_ = dict(H) if arm else dict(H, arm=sh.Polygon())
            if rod:
                H_["rod"] = sa.rotate(H["rod"], rod, origin=(0, 0))
            return Play2D(p, beam2, H_)
    if not (out/"detent-pair-declared.json").exists():
        write(out/"detent-pair-declared.json", dict(DETENT_PAIR, written_before_measuring=time.strftime("%H:%M:%S")))
    PL = mk()
    T = p["to_deg"]
    Q = Quasi(PL, k, rows["moving"], g)
    gmax = rows["moving"]["weight_N"]*float(np.hypot(*rows["moving"]["cg_uw"]))
    t0 = time.time()
    lvl_stop = PL.stop((0., 0.), 2.5, -5.)
    to_stop = PL.stop((0., 0.), T-3., T+3.)
    ck = dict(k=k, gravity_max_Nmm=gmax, concentric_stops=[lvl_stop, to_stop])
    for nm, stop, sgn in (("level", lvl_stop, -1), ("takeoff", to_stop, +1)):
        c = click_track(Q, stop, sgn, span=5.5)      # A4-2: zone measured to 5.5 deg so "zero beyond 4.0" is observable
        gcls = "with" if sgn*grav_moment(rows["moving"], g, stop-sgn*1.0) > 0 else "against"
        c.update(gravity_class=gcls, retention_ratio=c["release_Nmm"]/gmax)
        # A4-2 control: the leg tooth turned 1.2 deg toward the free side (same stop) must break "zero beyond 4.0"
        PLc = mk(); PLc.tooth = sa.rotate(PLc.tooth, -sgn*1.2, origin=(0, 0))
        cc_ = np.asarray(PLc.tooth.centroid.coords[0]); PLc.td = cc_/np.linalg.norm(cc_)
        c.update(zone_ok=bool(c["zero_from"] <= 4.0+1e-6),      # track steps are 0.05; 1e-6 absorbs the float offset only
                 NEG_tooth_turned_1p2_zero_from=click_track(Quasi(PLc, k, rows["moving"], g), stop, sgn, span=5.5)["zero_from"])
        c["neg_zone_fails"] = bool(c["NEG_tooth_turned_1p2_zero_from"] > 4.0)
        w = c["window_deg"]
        st = stop-sgn*max(w-.1, 0.)
        dst = c["d_in_at_start"]
        # the reference is the seated pose: the bogie pressed fully into the click (settled from the concentric
        # stop under detent + gravity with the journal free); under play it rolls about its stop contact
        seat, seat_d, _ = Q.settle(stop, (0., 0.))
        e, de, n = Q.settle(st, dst)
        e0, _, _ = Q.settle(st, dst, k=0.)
        co = stop-sgn*(w+.5)
        dco = Q.descend_d(co, dst)[0]
        eo, _, _ = Q.settle(co, dco)
        c["settle"] = dict(seated=seat, seated_d=seat_d, seated_minus_concentric=seat-stop,
                           start=st, end=e, end_d=de, iters=n, ok=bool(abs(e-seat) <= .5 and (w >= 1.0 or gcls == "with")),   # A4-1: window n/a with gravity
                           NEG_detent_deleted_end=e0, neg_detent_fails=bool(abs(e0-seat) > .5),
                           NEG_outside_start=co, NEG_outside_end=eo, neg_outside_fails=bool(abs(eo-seat) > .5))
        ck[nm] = c
    zl, zt = ck["level"]["zero_from"], ck["takeoff"]["zero_from"]
    ck["zones"] = dict(level=zl, takeoff=zt, stop_separation=to_stop-lvl_stop, overlap=bool(zl+zt >= to_stop-lvl_stop),
                       ok=bool(zl <= 4.0+1e-6 and zt <= 4.0+1e-6 and zl+zt < to_stop-lvl_stop))
    log(out, "%s GATE click zones (A4-2): interference zero beyond %.2f (level) / %.2f (take-off) deg (<=4.0), free arc %.2f of %.2f, zones overlap %s -> %s | NEGATIVE CONTROL tooth turned 1.2 deg: %.2f / %.2f %s" % (
        tag, zl, zt, to_stop-lvl_stop-zl-zt, to_stop-lvl_stop, ck["zones"]["overlap"], "PASS" if ck["zones"]["ok"] else "FAIL",
        ck["level"]["NEG_tooth_turned_1p2_zero_from"], ck["takeoff"]["NEG_tooth_turned_1p2_zero_from"],
        "OK" if ck["level"]["neg_zone_fails"] and ck["takeoff"]["neg_zone_fails"] else "FAILED"))
    log(out, "quasi-static click tracks + settles in %.0f s" % (time.time()-t0))
    # G3: rest pose at take-off under click + gravity (joint settle from the stop itself and from the window start)
    eqa, eqd = ck["takeoff"]["settle"]["seated"], ck["takeoff"]["settle"]["seated_d"]
    eq = min([eqa, ck["takeoff"]["settle"]["end"]], key=lambda x: -abs(x-T))
    PLs = mk(arm=False)     # envelope: stop features only (the flexure arm is not a stop)
    E = play_envelope(PLs, T)
    lvs = np.array([PLs.stop((x["r"]*np.cos(np.deg2rad(x["dir_deg"])), x["r"]*np.sin(np.deg2rad(x["dir_deg"]))), 2.5, -6.)
                    for x in E["rows"] if x["frac"] == 1.], float)
    g3 = dict(rest_from_stop=eqa, rest_from_stop_d=eqd, rest_from_window=ck["takeoff"]["settle"]["end"], eq_deg=eq, eq_ok=bool(abs(eq-T) <= 1.0),
              env=E["env"], env_halfwidth=E["halfwidth"], env_ok=bool(E["halfwidth"] <= 1.5), env_inadmissible=E["n_inadmissible"],
              level_env=[float(np.nanmin(lvs)), float(np.nanmax(lvs))], play_dirs=E["rows"], gravity_stand=list(map(float, g)),
              peg_play_note="peg play (+-0.174) translates the stand; the gravity direction in the body frame is unchanged")
    # controls: (1) the try0b head stop (v1 head, no rod) over the same play directions; (2) the rod turned +2.0
    PLc = Play2D(BR_V["v1"], beam2, br_head2d(BR_V["v1"]))
    # (the control is a geometry comparison: the v1 head on the CAD beam with the CAD bore-on-pin reach, so it is
    # the same object in the CAD and the deposited runs)
    c_env = np.array([PLc.stop((PLc.pin_reach(T, t)*np.cos(t), PLc.pin_reach(T, t)*np.sin(t)), 5., T+6.) for t in np.deg2rad(np.arange(0., 360., 10.))], float)
    PL2 = mk(rod=2.0)
    Q2 = Quasi(PL2, k, rows["moving"], g)
    eq2, _, _ = Q2.settle(PL2.stop((0., 0.), T-3., T+5.), (0., 0.))
    E2 = play_envelope(mk(arm=False, rod=2.0), T)
    g3.update(NEG_try0b_head_stop_env=[float(np.nanmin(c_env)), float(np.nanmax(c_env))],
              NEG_try0b_fails=bool(np.isnan(c_env).any() or np.nanmax(np.abs(c_env-T)) > 1.5),
              NEG_rod_plus2_eq=eq2, NEG_rod_plus2_env=E2["env"], NEG_rod_plus2_halfwidth=E2["halfwidth"],
              NEG_rod_plus2_fails=bool(abs(eq2-T) > 1.0 or E2["halfwidth"] > 1.5))
    if pairs_fn is not None:
        pg, pg_ok, hang = pairs_fn(PL, g)
        res = dict(clicks=ck, G3=g3, pairs=pg, pairs_ok=pg_ok, note=c_note, Q=Q)
        _log_clicks_g3(out, tag, ck, g3, eq2, E2)
        log(out, "%s GATE no-binding pairs (3.0..%.1f deg, concentric + hanging %.3f, max-material deposits): %s -> %s" % (
            tag, T-3., hang, {k_: round(v_["gap"], 3) for k_, v_ in pg.items() if isinstance(v_, dict) and "gap" in v_}, "PASS" if pg_ok else "FAIL"))
        write(out/f"gates2d-{tag}.json", jsafe({k_: v_ for k_, v_ in res.items() if k_ != "Q"}))
        return res
    # no-binding pairs, concentric and hanging under gravity (bore on the pin along g)
    gt = np.arctan2(g[2], g[0])
    hang = PL.pin_reach(8., gt)
    shifts = [(0., 0.), (hang*np.cos(gt), hang*np.sin(gt))]
    alld = [(PL.pin_reach(8., t)*np.cos(t), PL.pin_reach(8., t)*np.sin(t)) for t in np.deg2rad(np.arange(0., 360., 45.))]
    mid = np.round(np.arange(3.0, T-3.0+1e-9, .05), 3)
    pg = pair_gaps(p, beam2, H, mid, shifts)
    pg["INFO_all_play_directions"] = {k_: round(v_["gap"], 3) for k_, v_ in pair_gaps(p, beam2, H, mid[::5], alld).items()}
    pg["INFO_note"] = ("gated at the nominal (concentric) journal and hanging under gravity (the tooth is off the cam "
                       "between the clicks); the tine is a journal surface (G1 fit: notch-tine radial 0.15) and is not a pair")
    hc = [(float(f), pose2(beam2, f).distance(H["head"])) for f in np.arange(0., T+1e-9, .25)]
    seat = [g_ for f, g_ in hc if f <= 6.5]
    pg["STOP_level_seat_curve"] = hc
    pg["STOP_level_seat_ok"] = bool(all(b_ >= a_-1e-4 for a_, b_ in zip(seat, seat[1:])) and min(g_ for f, g_ in hc if f >= 6.5) >= .15)
    hd = pg.pop("head")
    pg["head_beyond_6.5"] = dict(pair_gaps(p, beam2, dict(H, arm=sh.Polygon(), bar=sh.Polygon(), rod=sh.box(90, 90, 91, 91)),
                                           np.round(np.arange(6.5, T-3.+1e-9, .05), 3), shifts)["head"], head_3_to_6p5=hd)
    gated = {k_: v_ for k_, v_ in pg.items() if not k_.startswith(("DECLARED", "INFO", "tine", "STOP"))}
    pg_ok = min(r["gap"] for r in gated.values()) >= .15 and pg["STOP_level_seat_ok"]
    res = dict(clicks=ck, G3=g3, pairs=pg, pairs_ok=pg_ok, note=c_note)
    write(out/f"gates2d-{tag}.json", jsafe(res))
    _log_clicks_g3(out, tag, ck, g3, eq2, E2)
    log(out, "%s GATE no-binding pairs (%.1f..%.1f deg, concentric + hanging %.3f): %s -> %s; declared detent pair tooth-ridges min %.3f at %.2f (not gated)" % (
        tag, 3.0, T-3., hang, {k_: round(v_["gap"], 3) for k_, v_ in gated.items()}, "PASS" if pg_ok else "FAIL",
        pg["DECLARED_detent_pair_tooth_vs_ridges"]["gap"], pg["DECLARED_detent_pair_tooth_vs_ridges"]["at_deg"]))
    res["Q"] = Q
    return res


def _log_clicks_g3(out, tag, ck, g3, eq2, E2):
    eq = g3["eq_deg"]
    for nm in ("level", "takeoff"):
        c = ck[nm]; S = c["settle"]
        wr_ = ">=1.0" if c["gravity_class"] == "against" else "A4: n/a with gravity, see G2/G5"
        log(out, "%s CLICK %s (%s gravity): stop %.2f, rest I %.3f (d %.3f,%.3f), crest %.3f at %.2f deg, zero from %.2f (<=4.0), window %.2f deg (%s), release %.3f Nmm = %.0fx gravity (>=3); "
            "seated %.2f; settle %.2f->%.2f (+-0.5 of seated) %s | NEGATIVE CONTROL detent deleted ->%.2f %s; start 0.5 outside %.2f->%.2f %s" % (
                tag, nm, c["gravity_class"], ck["concentric_stops"][0 if nm == "level" else 1], c["rest_I"], *c["rest_d"], c["crest_I"], c["crest_off"], c["zero_from"],
                c["window_deg"], wr_, c["release_Nmm"], c["retention_ratio"], S["seated"], S["start"], S["end"], "PASS" if S["ok"] and c["retention_ratio"] >= 3 and c["zone_ok"] else "FAIL",
                S["NEG_detent_deleted_end"], "OK" if S["neg_detent_fails"] else ("n/a (with gravity)" if c["gravity_class"] == "with" else "FAILED"),
                S["NEG_outside_start"], S["NEG_outside_end"], "OK" if S["neg_outside_fails"] else "FAILED"))
    log(out, "%s GATE G3 take-off rest %.2f deg (from stop %.2f, from window %.2f; 13.5 +-1.0) %s; literal play envelope %.2f..%.2f (half-width %.2f, +-1.5; %d shifts not admissible in the band) %s; level envelope %.2f..%.2f | "
        "NEGATIVE CONTROL try0b head stop %.2f..%.2f %s; rod +2.0 rest %.2f, envelope %.2f..%.2f (half-width %.2f) %s" % (
            tag, eq, g3["rest_from_stop"], g3["rest_from_window"], "PASS" if g3["eq_ok"] else "FAIL", *g3["env"], g3["env_halfwidth"], g3["env_inadmissible"], "PASS" if g3["env_ok"] else "FAIL",
            *g3["level_env"], *g3["NEG_try0b_head_stop_env"], "OK" if g3["NEG_try0b_fails"] else "FAILED", eq2, *E2["env"], E2["halfwidth"], "OK" if g3["NEG_rod_plus2_fails"] else "FAILED"))


N3_POSE = dict(beam=(90, 0, 0), leg=(-90, 0, 0))     # both print with aircraft y vertical (beam z = y, leg z = -y)


def n3_br_slice(out, tag="slice"):
    """One P2S slice of the N3 BR beam and leg (published leg settings, slice_body pattern); strict deposits."""
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_slice import BS
    from c3_cradle import conditioned
    dst = out/tag
    dst.mkdir(exist_ok=False)
    supports = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="0",
                    support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
                    support_object_xy_distance="0.22", support_interface_spacing="0.2")
    objects, spec, layout = [], {}, {}
    for i, (name, rot) in enumerate(N3_POSE.items()):
        m = conditioned(array_mesh(out/"parts"/f"{name}-BR.npz")).rotate(rot)
        b = np.array(m.bounding_box()).reshape(2, 3)
        centre = np.array([90.+30*i, 100.])
        off = np.r_[centre-b[:, :2].mean(0), -b[0, 2]]
        stl = encode(dst/(name+".stl"), *arr(m.translate(off)))
        layout[name] = dict(rotation=rot, offset=off.tolist(), centre=centre.tolist())
        objects.append(dict(path=stl[0], count=1, filaments=[1], assemble_index=[i+1]))
        spec[str(i+1)] = dict(name=name, extruder=1, settings=dict(wall_loops="3", brim_type="outer_only", brim_width="2",
                                                                   enable_support="1", **supports))
    write(dst/"plates.json", dict(plates=[dict(plate_name="A380 N3 BR", need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", **supports)
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode()})
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"registered.3mf"])
    cost, = plate_costs(dst/"sliced.3mf")[0]
    rows = deposit_gate(out, dst, "N3 BR")
    rows["cost"] = cost
    write(out/f"{tag}.json", rows)
    return rows


def n3_deposited(out, tag="slice", grow=True):
    """Deposited layer stock of the beam and leg in the (u, w) frame, keyed by aircraft y of the layer middle.
    grow=True: bead radius + error (max material, for clearances); False: radius - error (min material, sections)."""
    from coupon_paths import parse_gcode
    dst = out/tag
    lay = read(dst/"layout.json")
    with zipfile.ZipFile(dst/"sliced.3mf") as z, z.open("Metadata/plate_1.gcode") as stream:
        layers, _ = parse_gcode(io.TextIOWrapper(stream))
    res = {k: [] for k in lay}
    for L in layers:
        bs = [q for q in L.beads if not q.auxiliary and "support" not in q.feature.lower() and q.path.length > 0]
        if not bs:
            continue
        st = sh.union_all(sh.buffer([q.path for q in bs], [(q.radius+q.error)/np.cos(np.pi/64) if grow else q.radius-q.error for q in bs], quad_segs=16))
        for name, row in lay.items():
            c = np.asarray(row["centre"])
            part = sh.union_all([g for g in sh.get_parts(st) if np.linalg.norm(np.asarray(g.centroid.coords[0])-c) < 14.])
            if part.is_empty:
                continue
            o = row["offset"]
            zm = L.z-L.h/2-o[2]
            if name == "beam":          # print (X, Y, Z) = (x, -z, y) + off
                g = sa.affine_transform(part, [1, 0, 0, -1, -o[0]-100., o[1]-4.60])
                y = zm
            else:                       # print (X, Y, Z) = (x, z, -y) + off
                g = sa.affine_transform(part, [1, 0, 0, 1, -o[0]-100., -o[1]-4.60])
                y = -zm
            res[name].append(dict(y=float(y), h=float(L.h), F=g.buffer(0)))
    return res


TINE2 = union_poly([disc(1.30), sh.box(-.65, 0., .65, 2.0)])


def dep_bands(out, p, H, grow, D=None):
    """Deposited layers of the beam and leg grouped in the two journal bands (A: ring y, B: notch y). The leg
    in each band is split by CAD masks into tooth (spring contact), arm, rod and rest (head, bar, pin, tine)."""
    D = D or n3_deposited(out, grow=grow)
    yb0, yb1 = p["y_box"]
    yr1 = p["y_ring"][1]
    U = lambda rows, lo, hi: sh.union_all([r["F"] for r in rows if lo <= r["y"] <= hi] or [sh.Polygon()]).buffer(0).simplify(.002)
    tm = H["tooth"].buffer(.15)
    am = H["arm"].buffer(.15).difference(tm)
    rm = H["rod"].buffer(.15).difference(tm).difference(am)
    out_ = dict(D=D)
    for nm, lo, hi in (("A", yb0, yr1), ("B", yr1, yb1)):
        L = U(D["leg"], lo-.06, hi+.06)
        out_["b"+nm] = U(D["beam"], lo, hi)
        out_["L"+nm] = dict(tooth=L.intersection(tm), arm=L.intersection(am), rod=L.intersection(rm),
                            rest=L.difference(tm).difference(am).difference(rm))
    return out_


class Play2Ddep(Play2D):
    """Play2D on deposited bands (dep_bands): obstacles = rest + arm + rod; the tooth is the spring contact."""
    def __init__(self, p, B, arm=True, rod=0., rmax=.36, ray=10.):
        win = sh.box(-6.5, -2.4, 8.2, 3.)
        self.bA, self.bB = B["bA"].intersection(win).simplify(.002), B["bB"].intersection(win).simplify(.002)
        def obs(L):
            r_ = sa.rotate(L["rod"], rod, origin=(0, 0)) if rod else L["rod"]
            return union_poly([L["rest"], r_] + ([L["arm"]] if arm else []))
        self.oA, self.oB = obs(B["LA"]), obs(B["LB"])
        self.eA, self.eB = self.oA.buffer(-.0015), self.oB.buffer(-.0015)
        sh.prepare(self.eA); sh.prepare(self.eB)
        self.tooth = B["LA"]["tooth"]
        c = np.asarray(self.tooth.centroid.coords[0]); self.td = c/np.linalg.norm(c)
        self.rmax, self.th = rmax, np.deg2rad(np.arange(0., 360., ray))
        self.jA = B["LA"]["rest"].intersection(disc(p["pin_r"]+.15))
        self.jB = B["LB"]["rest"].intersection(TINE2.buffer(.15))

    def pin_reach(self, phi, t):
        u = np.array([np.cos(t), np.sin(t)])
        okp = lambda r: pose2(self.bA, phi, r*u).intersection(self.jA).area < 2e-6 and pose2(self.bB, phi, r*u).intersection(self.jB).area < 2e-6
        lo, hi = 0., self.rmax
        if okp(hi):
            return hi
        for _ in range(12):
            m = (lo+hi)/2
            lo, hi = (m, hi) if okp(m) else (lo, m)
        return lo


def pairs_dep(p, Bx, T):
    """No-binding pairs on the max-material deposits: head+bar (rest minus the journal), arm, rod, tooth vs the
    cam base (ridges masked), over 3..T-3 deg at concentric and hanging; level seat opening monotone to 6.5 deg
    and >= 0.15 beyond it (A1-2, A3)."""
    rm = br_beam2d(p).difference(br_beam2d(p, ridges=())).buffer(.12)
    jm = disc(p["pin_r"]+.15).union(TINE2.buffer(.15))
    feats = dict(head=Bx["LA"]["rest"].difference(jm), arm=Bx["LA"]["arm"], rod=Bx["LA"]["rod"], tooth_vs_cam_base=Bx["LA"]["tooth"])
    featsB = dict(head=Bx["LB"]["rest"].difference(jm), arm=Bx["LB"]["arm"], rod=Bx["LB"]["rod"])
    bA, bB = Bx["bA"], Bx["bB"]

    def run(PL, g):
        gt = np.arctan2(g[2], g[0])
        hang = PL.pin_reach(8., gt)
        shifts = [(0., 0.), (hang*np.cos(gt), hang*np.sin(gt))]
        phis = np.round(np.arange(3.0, T-3.0+1e-9, .1), 3)
        rows = {}
        for nm, F in feats.items():
            w = (9., None, None)
            for f_ in phis:
                if nm == "head" and f_ < 6.5:
                    continue
                for d in shifts:
                    g_ = pose2(bA.difference(rm) if nm == "tooth_vs_cam_base" else bA, f_, d).distance(F)
                    if nm in featsB:
                        g_ = min(g_, pose2(bB, f_, d).distance(featsB[nm]))
                    if g_ < w[0]:
                        w = (g_, float(f_), [float(x) for x in d])
            rows[nm if nm != "head" else "head_beyond_6.5"] = dict(gap=w[0], at_deg=w[1], shift=w[2])
        hc = [(float(f_), pose2(bA, f_).distance(feats["head"])) for f_ in np.arange(0., 6.5+1e-9, .25)]
        rows["STOP_level_seat_curve"] = hc
        rows["STOP_level_seat_ok"] = bool(all(b_ >= a_-2e-3 for (_, a_), (_, b_) in zip(hc, hc[1:])))
        ok = min(r["gap"] for k_, r in rows.items() if isinstance(r, dict) and "gap" in r) >= .15 and rows["STOP_level_seat_ok"]
        return rows, ok, hang
    return run


def feret_min(g):
    c = np.asarray(g.convex_hull.exterior.coords)
    return min(float(np.ptp(c @ np.array([np.cos(t), np.sin(t)]))) for t in np.deg2rad(np.arange(0, 180, 1.)))


def n3_g1_dep(out, p, Bn, D, T):
    """G1 captivity on min-material deposits (A1-2): two lips and the mouth vs the minimum deposited pin, axial
    shoulders (radial overlap less the play, axial play), rigid escape search (0.02 steps, interference < 0.05
    allowed) at every 1 deg of the arc, deposited sections >= 0.45; controls: one lip deleted, one shoulder deleted."""
    yb0, yr1 = p["y_box"][0], p["y_ring"][1]
    ys0, ys1 = p["y_slot"]
    lipbox = sh.box(-1.6, 0., 1.6, 1.7)
    lips, mouths, pins = [], [], []
    for r in D["beam"]:
        if yb0 <= r["y"] <= yr1:
            c = [g for g in sh.get_parts(r["F"].intersection(lipbox)) if g.area > .01]
            lips.append(len(c))
            if len(c) == 2:
                mouths.append(c[0].distance(c[1]))
    for r in D["leg"]:
        if yb0 <= r["y"] <= yr1:
            pc = [g for g in sh.get_parts(r["F"].intersection(disc(p["pin_r"]+.12))) if g.area > .05]
            if pc:
                pins.append(feret_min(max(pc, key=lambda g: g.area)))
    mouth, pin_min = max(mouths), min(pins)
    lips_ok = bool(min(lips) == 2 and max(lips) == 2 and mouth <= pin_min-.10)
    # axial shoulders: tine material over the ring annulus on each side of the ring layers
    ann = disc(p["ring_r"]).difference(disc(p["bore_r"]+.02))
    ring = [r for r in D["beam"] if yb0 <= r["y"] <= yr1 and r["F"].intersection(ann).area > .2]
    b_lo, b_hi = min(r["y"]-r["h"]/2 for r in ring), max(r["y"]+r["h"]/2 for r in ring)
    top = [r for r in D["leg"] if r["y"] < b_lo and r["F"].difference(disc(p["pin_r"]+.12)).intersection(ann).area > .05]
    bed = [r for r in D["leg"] if r["y"] > b_hi and r["F"].difference(disc(p["pin_r"]+.12)).intersection(ann).area > .05]
    # deposited bore and pin over the closed arc (lower half; the mouth faces +w): first ring hit along each ray
    rays = [sh.LineString([(0, 0), (3*np.cos(t), 3*np.sin(t))]) for t in np.deg2rad(np.arange(-175., -4., 5.))]
    U_ring = sh.union_all([r["F"] for r in ring])
    U_pin = sh.union_all([r["F"] for r in D["leg"] if yb0 <= r["y"] <= yr1]).intersection(disc(p["pin_r"]+.12))
    def first_hit(U_, ray):
        c = sh.get_coordinates(ray.intersection(U_))
        return float(np.hypot(*c.T).min()) if len(c) else np.nan
    def last_hit(U_, ray):
        c = sh.get_coordinates(ray.intersection(U_))
        return float(np.hypot(*c.T).max()) if len(c) else np.nan
    bore_max = float(np.nanmax([first_hit(U_ring, q) for q in rays]))
    pin_rmin = float(np.nanmin([last_hit(U_pin, q) for q in rays]))
    def tine_r(rows):     # smallest outer radius of the shoulder over the ring's closed arc (outside the mouth sector)
        if not rows:
            return 0.
        U_ = sh.union_all([r["F"] for r in rows]).difference(disc(p["pin_r"]+.12))
        rr = []
        for t in np.deg2rad(np.arange(-180., 0.1, 5.)):     # lower half: the ring is closed there (mouth faces +w)
            ray = sh.LineString([(0, 0), (3*np.cos(t), 3*np.sin(t))]).intersection(U_)
            rr.append(max((np.hypot(*q) for q in np.asarray(sh.get_coordinates(ray))), default=0.))
        return float(min(min(rr), p["ring_r"]))
    play = bore_max-pin_rmin      # deposited radial play on the closed arc (the ring may shift this far)
    def overlap_sector(rows):
        """Radial overlap of the shoulder with the deposited ring wall along every 5 deg ray (full circle): the
        shoulder blocks the ring axially where the overlap less the full radial play is >= 0.30 (the ring is rigid,
        so one such sector blocks the axial path for any shift <= play); returns the widest contiguous sector (deg)
        and the minimum overlap-play inside the best 30 deg sector (7 rays)."""
        if not rows:
            return 0., -9.
        U_ = sh.union_all([r["F"] for r in rows]).difference(disc(p["pin_r"]+.12)).intersection(U_ring)
        ov = []
        for t in np.deg2rad(np.arange(0., 360., 5.)):
            g_ = sh.LineString([(0, 0), (3*np.cos(t), 3*np.sin(t))]).intersection(U_)
            ov.append(g_.length-play)
        ov = np.array(ov)
        good = np.r_[ov >= .30, ov >= .30]
        run_, best = 0, 0
        for b_ in good:
            run_ = run_+1 if b_ else 0
            best = max(best, run_)
        m30 = max(np.r_[ov, ov][i:i+7].min() for i in range(len(ov)))
        return float(min(best, len(ov))*5.), float(m30)
    sec_top, sec_bed = overlap_sector(top), overlap_sector(bed)
    sh_top, sh_bed = sec_top[1], sec_bed[1]
    ax_top = b_lo-max((r["y"]+r["h"]/2 for r in top), default=-9.)
    ax_bed = min((r["y"]-r["h"]/2 for r in bed), default=99.)-b_hi
    ax_play = ax_top+ax_bed
    sh_ok = bool(sh_top >= .30 and sh_bed >= .30 and ax_play <= .30)    # each side: >= 0.30 over a 30 deg sector
    # rigid escape search
    pinA = Bn["LA"]["rest"].intersection(disc(p["pin_r"]+.15)).buffer(-.05)
    tineB = Bn["LB"]["rest"].intersection(TINE2.buffer(.15)).buffer(-.05)
    sh.prepare(pinA); sh.prepare(tineB)
    bA0 = Bn["bA"].intersection(disc(2.6)); bB0 = Bn["bB"].intersection(disc(2.6))
    def escape(bA_, phis):
        worst = None
        for f_ in phis:
            Rm = np.array([[np.cos(np.deg2rad(f_)), -np.sin(np.deg2rad(f_))], [np.sin(np.deg2rad(f_)), np.cos(np.deg2rad(f_))]])
            A_, B_ = sa.rotate(bA_, f_, origin=(0, 0)), sa.rotate(bB0, f_, origin=(0, 0))
            okd = lambda d: not pinA.intersects(sa.translate(A_, *d)) and not tineB.intersects(sa.translate(B_, *d))
            seen, stack, out_ = {(0, 0)}, [(0, 0)], False
            while stack:
                i, j = stack.pop()
                if j*.02 <= -2.2:
                    out_ = True
                    break
                for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    q = (i+di, j+dj)
                    if q in seen or abs(q[0]) > 30 or q[1] > 30:
                        continue
                    seen.add(q)
                    if okd(Rm @ np.array([q[0]*.02, q[1]*.02])):
                        stack.append(q)
            if out_:
                return dict(escape=True, at_deg=float(f_), states=len(seen))
            worst = dict(escape=False, states=len(seen))
        return worst
    arc = np.arange(-1., T+1.0+1e-9, 1.)
    esc = escape(bA0, arc)
    one_lip = bA0.difference(sh.box(0., 0., 3., 3.).intersection(disc(p["ring_r"]+.05)))
    esc_neg = escape(one_lip, arc[:3])
    # one shoulder (top tine) deleted: the ring slides along -y over the bare pin end with no interference
    top_dep = [r for r in D["leg"] if r["y"] < b_lo]
    ring_U = sh.union_all([r["F"] for r in ring]).intersection(disc(p["ring_r"]+.05))
    ax_block = any(r["F"].buffer(-.05).intersects(ring_U) for r in top_dep)
    ax_block_neg = any(r["F"].intersection(disc(p["pin_r"]+.12)).buffer(-.05).intersects(ring_U) for r in top_dep)
    # deposited sections >= 0.45 (ring wall, lips, flexure arm, stop rod): opening by 0.225 keeps every piece
    def sect(rows, mask, lo, hi):
        bad = []
        for r in rows:
            if lo <= r["y"] <= hi:
                X = r["F"].intersection(mask)
                n0 = len([g for g in sh.get_parts(X) if g.area > .02])
                n1 = len([g for g in sh.get_parts(X.buffer(-.225)) if g.area > 1e-4])
                if n0 and n1 < n0:
                    bad.append([round(r["y"], 3), n0, n1])
        return bad
    H = br_head2d(p)
    secs = dict(ring=sect(D["beam"], disc(p["ring_r"]+.05).difference(disc(p["bore_r"]-.05)), yb0, yr1),
                arm=sect(D["leg"], H["arm"].buffer(.12).difference(H["tooth"].buffer(.12)), ys0, ys1),
                rod=sect(D["leg"], H["rod"].buffer(.12).difference(br_head2d(dict(p, rod=None))["head"].buffer(.05)), *p["y_rod"]))
    sec_ok = not any(secs.values())
    res = dict(lips_per_layer=[min(lips), max(lips)], mouth_max=mouth, pin_min_dia=pin_min, lips_ok=lips_ok,
               shoulder_radial_overlap_less_play=[sh_top, sh_bed], axial_play=ax_play, axial_gaps=[ax_top, ax_bed], bore_max_r=bore_max,
               pin_min_r=pin_rmin, radial_play=play, tine_r=[tine_r(top), tine_r(bed)], shoulder_sector_deg=[sec_top[0], sec_bed[0]], shoulders_ok=sh_ok,
               escape=esc, NEG_one_lip_deleted=esc_neg, axial_blocked=ax_block, NEG_shoulder_deleted_axial_blocked=ax_block_neg,
               sections_lt_0p45=secs, sections_ok=sec_ok)
    res["ok"] = bool(lips_ok and sh_ok and not esc["escape"] and ax_block and sec_ok)
    res["neg_ok"] = bool(esc_neg["escape"] and not ax_block_neg)
    log(out, "dep GATE G1 captivity: lips %s/layer, mouth %.3f <= pin %.3f-0.10 %s; shoulders radial overlap-play (min over the best 30 deg) %.3f/%.3f (>=0.30; sectors %.0f/%.0f deg, bore %.3f, radial play %.3f), axial play %.3f (<=0.30) %s; "
        "rigid escape (0.02 steps, -1..%.0f deg, <0.05 interference) %s; axial path blocked %s; sections>=0.45 %s -> %s | NEGATIVE CONTROL one lip deleted: escape %s at %s deg %s; "
        "top shoulder deleted: axial path blocked %s %s" % (
            res["lips_per_layer"], mouth, pin_min, "ok" if lips_ok else "X", sh_top, sh_bed, *res["shoulder_sector_deg"], bore_max, play, ax_play, "ok" if sh_ok else "X", T+1,
            "none" if not esc["escape"] else "FOUND", ax_block, "ok" if sec_ok else secs, "PASS" if res["ok"] else "FAIL",
            esc_neg["escape"], esc_neg.get("at_deg"), "OK" if esc_neg["escape"] else "FAILED", ax_block_neg, "OK" if not ax_block_neg else "FAILED"))
    return res


def n3_g2_g5(out, p, Q, ck, rows, PLn):
    """G2 (analytic, deposited play): each BR axle's height change from the published level pose at the seated
    level click under the table load, all 11 within 0.05 of one plane (other 8 unchanged at the published stance);
    controls: parked at the crest rest (start 0.5 outside the window), seat offset +0.5 deg.
    G5 gravity retention: fold 0..-90 every 10 deg from +-0.5 seat error, resting within +-0.5, release >= 3x;
    control: level click deleted."""
    c = stations("B")[0]
    ax = np.array([[x-100., 1.925-4.60] for x, _, _ in c])
    n1 = .0039          # published stance N1 gap (pose-11 stance.json)
    def dz(phi, d):
        t = np.deg2rad(phi)
        Rm = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        return (ax @ Rm.T)[:, 1]+d[1]-ax[:, 1]
    def resid(z):
        z = np.r_[0., z]
        return float(z.max()-z.min())+n1
    seat, seat_d = ck["level"]["settle"]["seated"], ck["level"]["settle"]["seated_d"]
    gt = np.array([0., 0., -1.])
    park = ck["level"]["settle"]["NEG_outside_end"]
    # N3-A4 item 1: the level stop is with gravity; G2 is measured under the aircraft load through the table
    # plane (the body is pressed down onto the lowest axle: E = U_click+gravity - F*min_i w_i), from an
    # UNCLICKED start at the crest rest and from the seated click. Control: the same crest-parked beam
    # unloaded (F = 0) must fail. F = 0.15 N per bogie (as before; the airframe share is larger, so conservative).
    def table_Q(F):
        Qt = Quasi(PLn, Q.k, rows["moving"], gt)
        base_U = Qt.U
        def U(phi, d, F=F):
            t = np.deg2rad(phi)
            w = (ax @ np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]).T)[:, 1]+d[1]
            return base_U(phi, d)-F*float(w.min())
        Qt.U = U
        return Qt
    G2 = {}
    for F in (.15,):
        Qt = table_Q(F)
        e, de, _ = Qt.settle(seat, seat_d)
        e1, de1, _ = Qt.settle(park, Qt.descend_d(park, seat_d)[0])
        G2[f"table_{F:.2f}N"] = dict(from_seated=[e, list(map(float, de))], from_seated_dz=dz(e, de).tolist(), from_seated_residual=resid(dz(e, de)),
                                    from_crest=[e1, list(map(float, de1))], from_crest_dz=dz(e1, de1).tolist(), from_crest_residual=resid(dz(e1, de1)),
                                    NEG_offset_0p5_residual=resid(dz(e1+.5, de1)))
    Q0 = Quasi(PLn, Q.k, rows["moving"], gt)
    e2, de2, _ = Q0.settle(park, Q0.descend_d(park, seat_d)[0])
    G2["NEG_crest_parked_unloaded"] = dict(pose=[e2, list(map(float, de2))], residual=resid(dz(e2, de2)), start=park)
    tl = G2["table_0.15N"]
    r_ = max(tl["from_seated_residual"], tl["from_crest_residual"])
    n_ = G2["NEG_crest_parked_unloaded"]["residual"]
    o_ = tl["NEG_offset_0p5_residual"]
    G2.update(ok=bool(r_ <= .05), neg_parked_fails=bool(n_ > .05), neg_offset_fails=bool(o_ > .05))
    log(out, "dep GATE G2 table under aircraft load (A4: 0.15 N/bogie through the table plane, analytic, deposited play): from unclicked crest rest %.2f deg -> %.2f deg residual %.3f, from seated -> %.2f deg residual %.3f (<=0.05, incl. N1 %.4f) %s | NEGATIVE CONTROL crest-parked unloaded %.2f deg: %.3f %s; seat +0.5 deg: %.3f %s" % (
        park, tl["from_crest"][0], tl["from_crest_residual"], tl["from_seated"][0], tl["from_seated_residual"], n1, "PASS" if G2["ok"] else "FAIL",
        e2, n_, "OK" if G2["neg_parked_fails"] else "FAILED", o_, "OK" if G2["neg_offset_fails"] else "FAILED"))
    # G5 gravity retention along the fold (gravity turned into the leg frame about the frozen fold axis)
    A_ = np.array([.1571, .9817, .1080]); A_ /= np.linalg.norm(A_)
    G5 = []
    gmax = 0.
    for th in np.arange(0., -90.1, -10.):
        g_leg = Rotation.from_rotvec(np.deg2rad(th)*A_).inv().apply([0., 0., -1.])
        Qf = Quasi(PLn, Q.k, rows["moving"], g_leg)
        Q0 = Quasi(PLn, 0., rows["moving"], g_leg)
        gmax = max(gmax, rows["moving"]["weight_N"]*float(np.hypot(*rows["moving"]["cg_uw"])))
        for s0 in (-.5, .5):
            e, _, _ = Qf.settle(seat+s0, Qf.descend_d(seat+s0, seat_d)[0])
            e0, _, _ = Q0.settle(seat+s0, Q0.descend_d(seat+s0, seat_d)[0])
            G5.append(dict(fold_deg=float(th), start=seat+s0, end=e, NEG_no_click_end=e0))
    dev = max(abs(r["end"]-seat) for r in G5)
    ndev = max(abs(r["NEG_no_click_end"]-seat) for r in G5)
    ratio = ck["level"]["release_Nmm"]/gmax
    g5 = dict(rows=G5, max_dev=dev, ratio=ratio, ok=bool(dev <= .5 and ratio >= 3), NEG_no_click_max_dev=ndev, neg_fails=bool(ndev > .5))
    log(out, "dep GATE G5 gravity retention fold 0..-90 (10 deg, +-0.5 seat error): max |rest-seated| %.2f deg (<=0.5), release/gravity %.0fx (>=3) %s | NEGATIVE CONTROL level click deleted: max %.2f deg %s" % (
        dev, ratio, "PASS" if g5["ok"] else "FAIL", ndev, "OK" if g5["neg_fails"] else "FAILED"))
    return G2, g5


def n3_br_dep(out, v):
    """Deposited BR gates: clicks/settle/G3 on the min-material layers (largest play), pairs on max material,
    G1 captivity, G2 (analytic) and G5 gravity retention, each with its controls."""
    global BR_V_cur
    p = BR_V[v]; BR_V_cur = p
    P = dict(head2=br_head2d(p), beam2=br_beam2d(p))
    rows = read(out/"parts.json")
    H = P["head2"]
    Bn = dep_bands(out, p, H, grow=False)
    Bx = dep_bands(out, p, H, grow=True)
    T = p["to_deg"]
    mk = lambda arm=True, rod=0.: Play2Ddep(p, Bn, arm=arm, rod=rod)
    t0 = time.time()
    r2 = n3_br_gates2d(out, v, P, rows, tag="dep", c_note="deposited, min material (largest play); pairs max material",
                       mk=mk, pairs_fn=pairs_dep(p, Bx, T))
    log(out, "dep clicks/G3 in %.0f s" % (time.time()-t0))
    g1 = n3_g1_dep(out, p, Bn, Bn["D"], T)
    G2, G5 = n3_g2_g5(out, p, r2["Q"], r2["clicks"], rows, mk())
    write(out/"gates-dep.json", jsafe(dict(G1=g1, G2=G2, G5=G5)))
    return r2, g1, G2, G5


if __name__ == "__main__" and sys.argv[1].startswith("n3-br"):
    _out = Path(sys.argv[2]); _v = sys.argv[3]
    if sys.argv[1] == "n3-br-cad":
        if BR_V[_v].get("rod"):
            _P, _rows = n3_br_parts(_out, _v)
            n3_br_gates2d(_out, _v, _P, _rows)
        else:
            n3_br_cad(_out, _v)
    if sys.argv[1] == "n3-br-slice":
        n3_br_slice(_out)
    if sys.argv[1] == "n3-br-dep":
        n3_br_dep(_out, _v)


# ---- N3-A6: local P1 relief pockets for the BR v3 leg (and the mirrored BL) in Fuselage-1 ----------------------------
A6_BOX = dict(x=(97.10, 98.23), y=(5.45, 8.55), z0=5.27, depth=.88)


def a6_moving(root, configs=True):
    """The BR fold moving set of c3_gear_pose.n3_fold: v3 leg minus the frozen hub (and fold detent tooth) and the
    beam + BR1-3 at the deposited level seat, +-0.5 deg index and the deposited radial play in 8 directions."""
    import c3_gear_pose as GP
    _, P, A, _ = stations("B")
    hub = (slab(sh.Point(0, 0).buffer(1.15, 64), -4.05, -.95, P, frame(A))
           + slab(sh.Point(0, 0).buffer(1.50, 64), -2.65, -.95, P, frame(A)))
    out = [array_mesh(root/GP.RUNS["main_n3"]/"parts/leg-BR.npz") - hub]
    if configs:
        S = GP.n3_state(root)
        wheels = GP.rotors(root)
        phi0, d0 = S["level"]
        play = float(read(root/GP.RUNS["main_n3"]/"gates-dep.json")["G1"]["radial_play"])
        cf = [(phi0+s, d0) for s in (0., -.5, .5)] + [(phi0+s, (play*np.cos(np.deg2rad(t)), play*np.sin(np.deg2rad(t))))
                                                     for t in np.arange(0., 360., 45.) for s in (-.5, .5)]
        for phi, d in cf:
            out.append(union(list(GP.n3_truck(root, wheels, phi, d).values())))
    return out, np.asarray(P, float), np.asarray(A, float)


def a6_sweep_dist(grid, moving, P, A, c, step=.25, s=.02):
    """min over fold angle 0..-90 (step deg) of the distance from body-frame grid points to the moving surfaces
    (dense samples, edge <= s); +inf beyond c+0.1."""
    import trimesh
    from scipy.spatial import cKDTree
    E = frame(A)
    def lf(X):
        Y = X-P
        return np.c_[Y@E[0], Y@E[1], Y@E[2]]
    G = lf(grid)
    ra, aa = np.hypot(G[:, 0], G[:, 1]), G[:, 2]
    lim = c+.1
    samples = []
    for m in moving:
        v, f = arr(m)
        L = lf(v)
        r, a = np.hypot(L[:, 0], L[:, 1]), L[:, 2]
        keep = ((r > ra.min()-lim-.3) & (r < ra.max()+lim+.3) & (a > aa.min()-lim-.3) & (a < aa.max()+lim+.3))
        ff = f[keep[f].any(1)]
        print("A6 part faces %d of %d" % (len(ff), len(f)), flush=True)
        if not len(ff):
            continue
        tm = trimesh.Trimesh(v, ff, process=False)
        vv, f2 = trimesh.remesh.subdivide_to_size(tm.vertices, tm.faces, max_edge=s, max_iter=40)
        samples.append(np.vstack([vv, vv[f2].mean(1)]))
    print("A6 samples %d" % sum(map(len, samples)), flush=True)
    if not samples:
        return np.full(len(grid), np.inf), 0
    S = lf(np.vstack(samples))
    rs, as_ = np.hypot(S[:, 0], S[:, 1]), S[:, 2]
    # Keep the samples whose fold arc (body angle phi_s + th, th in [-90, 0]) passes the grid's angular range.
    pg = np.arctan2(G[:, 1], G[:, 0]); pc = np.angle(np.exp(1j*pg).mean())
    wg = np.angle(np.exp(1j*(pg-pc)))
    dl = lim/max(ra.min(), 1.)
    ws = np.angle(np.exp(1j*(np.arctan2(S[:, 1], S[:, 0])-pc)))
    arc = (ws >= wg.min()-dl) & (ws-np.pi/2 <= wg.max()+dl)
    S = S[(rs > ra.min()-lim) & (rs < ra.max()+lim) & (as_ > aa.min()-lim) & (as_ < aa.max()+lim) & arc]
    if not len(S):
        return np.full(len(grid), np.inf), 0
    tree = cKDTree(S)
    d = np.full(len(grid), np.inf)
    n = int(round(90./step))
    for i in range(n+1):
        th = -np.deg2rad(i*step)
        # leg at angle th: x_leg' = R(th) x_leg; point q seen in the leg frame at angle th: R(-th) q (rotation about e3).
        c_, s_ = np.cos(-th), np.sin(-th)
        Q = np.c_[c_*G[:, 0]-s_*G[:, 1], s_*G[:, 0]+c_*G[:, 1], G[:, 2]]
        dd, _ = tree.query(Q, distance_upper_bound=lim, workers=-1)
        np.minimum(d, dd, out=d)
    return d, len(S)


BODY_A6 = R/"fair-08n"


def a6_pocket_solid(root, h=.02, c=.20, step=.25, zmax=None, configs=False, wall=.55):
    """Pocket = {q in A6 box : swept distance < c}, meshed by level set and clipped to the box (BR side, +y)."""
    b = A6_BOX
    zmax = zmax or b["z0"]+3.
    t0 = time.time()
    moving, P, A = a6_moving(root, configs=configs)
    print("A6 moving set %d parts [%.0f s]" % (len(moving), time.time()-t0), flush=True)
    xs = np.arange(b["x"][0]-2*h, b["x"][1]+2*h+1e-9, h)
    ys = np.arange(b["y"][0]-2*h, b["y"][1]+2*h+1e-9, h)
    zs = np.arange(b["z0"]-2*h, zmax+2*h+1e-9, h)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    grid = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    d, ns = a6_sweep_dist(grid, moving, P, A, c, step=step)
    print("A6 sweep distance: %d grid points, %d samples [%.0f s]" % (len(grid), ns, time.time()-t0), flush=True)
    D = (c-np.minimum(d, c+.1))   # >0 inside the pocket
    if wall:
        # Keep >= wall of CAD material under the uncut OML: D <= signed depth below U (positive inside) - wall.
        import trimesh
        from scipy.spatial import cKDTree
        U = np.load(BODY_A6/"uncut-detailed-support.npz")
        uv, uf = U["v"].astype("d"), U["f"].astype("i8")
        lo, hi = grid.min(0)-1.5, grid.max(0)+1.5
        lo[1], hi[1] = -hi[1], hi[1]
        cen = uv[uf].mean(1)
        sel = uf[((cen > lo) & (cen < hi)).all(1)]
        tm = trimesh.Trimesh(uv, sel, process=False)
        vv, ff = trimesh.remesh.subdivide_to_size(tm.vertices, tm.faces, max_edge=.03, max_iter=40)
        T = vv[ff]; n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-30)
        pts = T.mean(1)
        dd, ii = cKDTree(pts).query(grid, workers=-1)
        sd = -np.sign(np.einsum("ij,ij->i", n[ii], grid-pts[ii]))*dd
        D = np.minimum(D, sd-wall)
        print("A6 OML keep-out: %d U samples, %d grid points limited by the %.2f wall" % (len(pts), int(((sd-wall) < c-np.minimum(d, c+.1)).sum()), wall), flush=True)
    # Close the pocket inside the box (no clip-plane faces in the body): D <= depth inside the box - h/2.
    inb = np.minimum.reduce([grid[:, 0]-b["x"][0], b["x"][1]-grid[:, 0], grid[:, 1]-b["y"][0], b["y"][1]-grid[:, 1], grid[:, 2]-b["z0"]])
    D = np.minimum(D, inb-h/2)
    D = D.reshape(X.shape)
    from scipy.interpolate import RegularGridInterpolator
    f = RegularGridInterpolator((xs, ys, zs), D, bounds_error=False, fill_value=-1.)
    lo, hi = [xs[0], ys[0], zs[0]], [xs[-1], ys[-1], zs[-1]]
    m = md.Manifold.level_set(lambda x, y, z: float(f((x, y, z))), lo+hi, h)
    clip = box((b["x"][0], b["y"][0], b["z0"]), (b["x"][1], b["y"][1], zmax+1))
    return m ^ clip, dict(grid=len(grid), samples=ns, h=h, c=c, step=step, inside_grid=int((D > 0).sum()))


def a6_faces(v, f, keep):
    """Face set as sorted vertex-coordinate byte keys, for faces whose three vertices satisfy keep."""
    sel = f[keep[f].all(1)]
    T = v[sel]
    T = T[np.lexsort(T.reshape(len(T), -1).T[::-1])] if False else T
    k = np.sort(np.ascontiguousarray(T.reshape(len(T), 3, 3)).view(f"V{3*T.itemsize}").reshape(len(T), 3), axis=1)
    return set(map(bytes, np.ascontiguousarray(k).view(f"V{9*T.itemsize}").ravel()))


def a6_inbox(V, eps=1e-9):
    b = A6_BOX
    return (V[:, 0] >= b["x"][0]-eps) & (V[:, 0] <= b["x"][1]+eps) & (np.abs(V[:, 1]) >= b["y"][0]-eps) & \
        (np.abs(V[:, 1]) <= b["y"][1]+eps) & (V[:, 2] >= b["z0"]-eps)


def a6_surface_dist(pts, v, f, roi_lo, roi_hi):
    import trimesh
    c = v[f].mean(1)
    sel = f[((c >= roi_lo) & (c <= roi_hi)).all(1)]
    tm = trimesh.Trimesh(v, sel, process=False)
    return trimesh.proximity.closest_point(tm, pts)[1]


def a6_cut(v, f, pocket, grid=2.**-16):
    """Subtract the pocket; vertices off the old mesh are rounded to the export grid (float32 like c3_detail)."""
    m = md.Manifold(md.Mesh64(np.asarray(v, "d"), np.asarray(f, "u8"))) - pocket
    a = m.to_mesh64()
    nv, nf = a.vert_properties[:, :3].copy(), a.tri_verts.astype("i8")
    return m, nv, nf


def a6_unpinch(pk, r=.03):
    """Level-set pinches (two pocket lobes touching at one point -> coincident vertices that an STL weld merges into a
    non-manifold vertex): bridge each with a ball of radius r (adds <= r to depth, removes <= r of CAD wall)."""
    for it in range(4):
        z = pk.to_mesh64(); v = z.vert_properties[:, :3]
        u, cnt = np.unique(v, axis=0, return_counts=True)
        pts = u[cnt > 1]
        print("A6 unpinch pass %d: %d coincident positions" % (it, len(pts)), flush=True)
        if not len(pts):
            return pk
        for q in pts:
            pk = pk + md.Manifold.sphere(r, 16).translate(tuple(map(float, q)))
    raise ValueError("A6 pocket pinches persist")


def n3_pocket(src, dst, h=.025, c=.21, step=.5, zmax=6.95, control=None, wall=.55, cached=None):
    """N3-A6 named P1 mesh step after the published body chain: fair-08n Fuselage-1 minus the BR pocket and its BL
    mirror (swept v3 BR leg fold envelope + c, clipped to the A6 box). Writes dst (fair-08p) with links to every
    other fair-08n input."""
    import os
    import shutil
    from c3_audit import topo
    t0 = time.time()
    dst.mkdir()
    (dst/"parts").mkdir()
    if cached:   # the a6_pocket_solid output saved by an earlier run with the same arguments
        pk, info = array_mesh(cached), dict(cached=str(cached), h=h, c=c, step=step, wall=wall)
    else:
        pk, info = a6_pocket_solid(R, h=h, c=c, step=step, zmax=zmax, wall=wall)
    pk = a6_unpinch(pk)
    print("A6 pocket BR %.4f mm3 %s [%.0f s]" % (pk.volume(), info, time.time()-t0), flush=True)
    save_mesh(dst/"pocket-BR.npz", pk)
    res, ok, cut = a6_check(src, pk, info)
    if not ok:
        raise ValueError(("A6 CAD gates", res))
    return a6_write(src, dst, res, ok, cut)


def a6_check(src, pk, info, bl=True):
    from c3_audit import topo
    t0 = time.time()
    pocket = pk + pk.transform(np.c_[np.diag([1., -1., 1.]), np.zeros(3)]) if bl else pk
    from c3_detail import n2_pack_repair, shared_float32
    old32 = np.load(src/"parts/Fuselage-1.npz"); old64 = np.load(src/"parts/Fuselage-1-fs64.npz")
    m64, v64, f64 = a6_cut(old64["v"], old64["f"], pocket)
    # Same export packing as c3_detail one-piece: local needle repair (inside the A6 boxes only) + shared 2**-16 grid.
    meshes = [(v64, f64)] + [(np.load(src/f"parts/Fuselage-{k}-fs64.npz")["v"], np.load(src/f"parts/Fuselage-{k}-fs64.npz")["f"].astype("i8")) for k in (2, 3, 4)]
    meshes, repair = n2_pack_repair(meshes, lambda V: a6_inbox(V, 1e-6))
    packed, rounding = shared_float32(meshes, grid=2.**-16)
    v64, f64 = meshes[0]; p32, f32 = packed[0].copy(), meshes[0][1]
    # Vertices kept from fair-08n keep their published float32 values exactly (the exterior is unchanged by construction).
    key64 = np.ascontiguousarray(old64["v"]).view("V24").ravel()
    srt = np.argsort(key64)
    kv = np.ascontiguousarray(v64).view("V24").ravel()
    pos = np.clip(np.searchsorted(key64[srt], kv), 0, len(srt)-1)
    hit = key64[srt][pos] == kv
    p32[hit] = old32["v"][srt[pos[hit]]]
    same = {k: bool(packed[k-1].shape == np.load(src/f"parts/Fuselage-{k}.npz")["v"].shape and (packed[k-1] == np.load(src/f"parts/Fuselage-{k}.npz")["v"]).all()) for k in (2, 3, 4)}
    if not all(same.values()):
        raise ValueError(("A6 packing changed slots 2-4", same))
    m32 = md.Manifold(md.Mesh64(p32.astype("d"), f32.astype("u8")))
    o64 = np.ascontiguousarray(old64["v"]).view("V24").ravel()
    new = ~np.isin(np.ascontiguousarray(v64).view("V24").ravel(), o64)
    v32 = v64
    st = topo(p32.astype("d"), f32)
    st["duplicate_positions"] = int(len(p32)-len(np.unique(p32, axis=0)))
    print("A6 packing: repair %s rounding %s slots 2-4 identical %s" % (repair, rounding, same), flush=True)
    print("A6 cut: %d new vertices (all in box: %s), topology %s [%.0f s]" % (new.sum(), bool(a6_inbox(v32[new]).all()), st, time.time()-t0), flush=True)
    # Gate 1 exterior: zero vertex/face delta outside the box, float32 and native64.
    g1 = {}
    for tag, (ov, of_, nv, nf) in (("f32", (old32["v"], old32["f"], p32, f32)), ("fs64", (old64["v"], old64["f"], v64, f64))):
        oo, no = ~a6_inbox(ov.astype("d"), 1e-6), ~a6_inbox(nv.astype("d"), 1e-6)
        A, B = a6_faces(ov, of_, oo), a6_faces(nv.astype(ov.dtype), nf, no)
        VA = set(map(bytes, np.ascontiguousarray(ov[oo]).view(f"V{3*ov.itemsize}").ravel()))
        VB = set(map(bytes, np.ascontiguousarray(nv.astype(ov.dtype)[no]).view(f"V{3*ov.itemsize}").ravel()))
        g1[tag] = dict(faces_out=len(A), face_delta=len(A ^ B), vertex_delta=len(VA ^ VB))
    # Depth below the old bay wall and CAD wall to the uncut OML for every new vertex.
    U = np.load(src/"uncut-detailed-support.npz")
    lo, hi = np.array([96.6, -9.1, 4.4]), np.array([98.8, 9.1, 9.0])
    nvv = v32[new]
    depth = a6_surface_dist(nvv, old32["v"].astype("d"), old32["f"], lo, hi)
    wall = a6_surface_dist(nvv, U["v"].astype("d"), U["f"], lo, hi)
    # OML unchanged: old faces in the box ROI lying on U (<= 0.005) all survive.
    V0 = old32["v"].astype("d")
    roi = ((V0 >= lo) & (V0 <= hi)).all(1)
    du = np.full(len(V0), np.inf)
    du[roi] = a6_surface_dist(V0[roi], U["v"].astype("d"), U["f"], lo-.5, hi+.5)
    oml = du <= .005
    OA, OB = a6_faces(old32["v"], old32["f"], oml), a6_faces(p32, f32, np.ones(len(p32), bool))
    oml_lost = len(OA-OB)
    others = {k: float((array_mesh(src/f"parts/Fuselage-{k}.npz") ^ pocket).volume()) for k in (2, 3, 4)}
    removed = float(md.Manifold(md.Mesh64(old32["v"].astype("d"), old32["f"].astype("u8"))).volume()-m32.volume())
    res = dict(info=info, pocket_BR_mm3=pk.volume(), removed_mm3=removed, new_vertices=int(new.sum()), topology=st,
               exterior=g1, oml_faces=len(OA), oml_faces_lost=oml_lost, depth_max=float(depth.max()), depth_at=nvv[np.argmax(depth)].tolist(),
               cad_wall_min=float(wall.min()), wall_at=nvv[np.argmin(wall)].tolist(), others_overlap=others, packing=dict(repair=repair, rounding=rounding),
               pocket_bbox=np.array(pocket.bounding_box()).tolist())
    ok = all(r["face_delta"] == 0 and r["vertex_delta"] == 0 for r in g1.values()) and oml_lost == 0 and res["depth_max"] <= A6_BOX["depth"] \
        and res["cad_wall_min"] >= .45 and max(others.values()) < 1e-9 and a6_inbox(v32[new]).all() \
        and st["duplicate_positions"] == 0 and not any(st[k] for k in ("open", "three", "four", "higher", "duplicates", "zero", "bowties", "crossings"))
    print("A6 CAD: removed %.4f mm3 (both pockets), depth max %.3f at %s (<= 0.88), CAD wall to uncut OML min %.3f at %s, OML faces %d lost %d, "
          "exterior delta %s, slots 2-4 overlap %s -> %s" % (removed, res["depth_max"], np.round(res["depth_at"], 2).tolist(), res["cad_wall_min"],
                                                          np.round(res["wall_at"], 2).tolist(), len(OA), oml_lost, g1, others, "PASS" if ok else "FAIL"), flush=True)
    return res, ok, (m32, p32, f32, v64, f64, st)


def a6_write(src, dst, res, ok, cut):
    import os
    m32, p32, f32, v64, f64, st = cut
    t0 = time.time()
    rec = read(src/"one-piece.json")
    def stored(p, v, f):
        with p.open("xb") as fh:
            np.savez(fh, v=v, f=f)
        return ref(p)
    slot = dict(rec["slots"]["1"])
    slot["native64"] = stored(dst/"parts/Fuselage-1-fs64.npz", v64, f64.astype("i4"))
    slot["mesh"] = stored(dst/"parts/Fuselage-1.npz", p32, f32.astype("i4"))
    slot.update(topology=st, triangles=len(f32), vol_mm3=m32.volume())
    from c3_audit import topo, weld
    slot["merged"] = topo(*weld(p32.astype("d"), f32))
    rec["slots"]["1"] = slot
    rec["a6_pocket"] = dict(res, ok=bool(ok), source=ref(src/"one-piece.json"), box=A6_BOX, method="swept v3 BR leg fold envelope (0..-90 about the frozen trunnion, hub excluded as n3_fold) + c, level set, clipped to the box; BL mirrored in y")
    for k in (2, 3, 4):
        for sfx in ("", "-fs64"):
            os.symlink(src/f"parts/Fuselage-{k}{sfx}.npz", dst/f"parts/Fuselage-{k}{sfx}.npz")
    for p in src.iterdir():
        if p.name not in ("parts", "body-plate", "one-piece.json"):
            os.symlink(p, dst/p.name)
    write(dst/"one-piece.json", jsafe(rec))
    write(dst/"a6-pocket.json", jsafe(dict(res, ok=bool(ok))))
    print("A6 wrote %s Fuselage-1 sha %s [%.0f s]" % (dst, slot["mesh"][1], time.time()-t0), flush=True)
    return res, ok


def a6_oml_control(src, dst):
    """A6 control: the pocket pushed through the OML (along the minimum-wall normal by wall + 0.30, clipped to the
    box) must fail the exterior diff."""
    pk = array_mesh(dst/"pocket-BR.npz")
    res = read(dst/"a6-pocket.json")
    U = np.load(src/"uncut-detailed-support.npz")
    import trimesh
    p = np.array(res["wall_at"])
    c = U["v"][U["f"]].mean(1)
    sel = U["f"][((c > p-3) & (c < p+3)).all(1)]
    q = trimesh.proximity.closest_point(trimesh.Trimesh(U["v"].astype("d"), sel, process=False), p[None])[0][0]
    n = (q-p)/np.linalg.norm(q-p)
    b = A6_BOX
    clip = box((b["x"][0], b["y"][0], b["z0"]), (b["x"][1], b["y"][1], 20.))
    pc = (pk + pk.translate(tuple(n*(res["cad_wall_min"]+.3)))) ^ clip
    r, ok, _ = a6_check(src, pc, dict(control="pushed through OML"))
    print("A6 NEGATIVE CONTROL pocket pushed %.3f mm along %s through the OML: OML faces lost %d, CAD wall min %.3f -> gate %s %s" % (
        res["cad_wall_min"]+.3, np.round(n, 3).tolist(), r["oml_faces_lost"], r["cad_wall_min"], "PASS" if ok else "FAIL",
        "NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL FAILED"), flush=True)
    write(dst/"a6-control-oml.json", jsafe(dict(r, ok=bool(ok), shift=(n*(res["cad_wall_min"]+.3)).tolist())))
    return ok


if __name__ == "__main__" and sys.argv[1] == "n3-pocket-oml":
    a6_oml_control(Path(sys.argv[2]), Path(sys.argv[3]))


if __name__ == "__main__" and sys.argv[1] == "n3-pocket":
    n3_pocket(Path(sys.argv[2]), Path(sys.argv[3]), cached=Path(sys.argv[4]) if len(sys.argv) > 4 else None)


def a6_dep_wall(body, base, shrink=None):
    """N3-A6 gate 2: deposited wall >= 0.45 at every layer through the pocket on the re-sliced P1. Per layer (mid
    height), the min-material model footprint (bead radius - error) near the A6 boxes; cavity-side boundary points
    within 0.10 of the CAD pocket section (and >= 0.20 from the uncut OML section) are measured to the deposited
    OML-side boundary (boundary points within 0.20 of the uncut OML section). base: the same measure on fair-08n.
    shrink: control, the pocket section grown by this into the footprint (a deeper pocket) must fail."""
    import c3_kit as K
    t0 = time.time()
    b = A6_BOX
    pk = array_mesh(body/"pocket-BR.npz")
    pk = pk + pk.transform(np.c_[np.diag([1., -1., 1.]), np.zeros(3)])
    zlo, zhi = np.array(pk.bounding_box())[[2, 5]]
    U = np.load(body/"uncut-detailed-support.npz")
    Um = md.Manifold(md.Mesh64(U["v"].astype("d"), U["f"].astype("u8")))
    roi = box((b["x"][0]-.6, -b["y"][1]-.6, zlo-.3), (b["x"][1]+.6, b["y"][1]+.6, zhi+.3))
    Um = Um ^ roi
    out = {}
    for tag, G in (("candidate", body), ("fair-08n", base)):
        rec = read(G/"body-plate/slices.json")
        off = np.array(rec["offset"])
        layers = K.deposit_layers(K.plate_gcode(ref(*rec["passes"][-1]["project"])[0], 1))
        zs = [z for z, _ in layers]
        rows = []
        for i, (z, beads) in enumerate(layers):
            lh = z-(zs[i-1] if i else 0.)
            zm = z-lh/2-off[2]
            if zm < zlo or zm > zhi:
                continue
            q = [x for x in beads if not x.auxiliary]
            win = sh.box(b["x"][0]-.6+off[0], -b["y"][1]-.6+off[1], b["x"][1]+.6+off[0], b["y"][1]+.6+off[1])
            q = [x for x in q if x.path.intersects(win)]
            if not q:
                continue
            Dp = sh.union_all(sh.buffer([x.path for x in q], [x.radius-x.error for x in q], quad_segs=12))
            from shapely.affinity import translate as _tr
            Dp = _tr(Dp, -off[0], -off[1])
            PK = sh.union_all([sh.Polygon(p) for p in pk.slice(zm).to_polygons() if len(p) > 2])
            if PK.is_empty:
                continue
            if shrink:
                Dp = Dp.difference(PK.buffer(shrink))
            Us = sh.union_all([sh.Polygon(p) for p in Um.slice(zm).to_polygons() if len(p) > 2]).boundary
            bd = Dp.boundary.segmentize(.01)
            P = sh.points(sh.get_coordinates(bd))
            dU = sh.distance(P, Us)
            inK = (sh.distance(P, PK) <= .10)
            cav = P[inK & (dU >= .20)]
            oml = P[dU < .20]
            if not len(cav) or not len(oml):
                continue
            omlg = sh.MultiPoint(sh.get_coordinates(oml))
            d = sh.distance(cav, omlg)
            j = int(np.argmin(d))
            c = sh.get_coordinates(cav[j])[0]
            rows.append(dict(layer=i+1, z=round(float(zm), 3), wall=float(d[j]), at=[float(c[0]), float(c[1])], cavity_points=int(len(cav))))
        w = min(rows, key=lambda r: r["wall"]) if rows else None
        out[tag] = dict(layers=len(rows), min=w, rows=rows)
        print("A6 deposited wall %s: %d layers through the pocket, min %.3f at layer %s z %.3f xy %s" % (
            tag, len(rows), w["wall"] if w else -1, w and w["layer"], w and w["z"], w and np.round(w["at"], 2).tolist()), flush=True)
    return out


if __name__ == "__main__" and sys.argv[1] == "n3-pocket-wall":
    _b, _o = Path(sys.argv[2]), Path(sys.argv[3])
    _r = a6_dep_wall(_b, _o)
    _c = a6_dep_wall(_b, _o, shrink=float(_r["candidate"]["min"]["wall"])-.30)
    ok = _r["candidate"]["min"]["wall"] >= .45
    nok = _c["candidate"]["min"]["wall"] < .45
    print("GATE N3-A6 deposited wall >= 0.45 at every layer through the pocket: %d layers, min %.3f (fair-08n same points %.3f) %s"
          " | NEGATIVE CONTROL pocket section grown %.3f into the deposit: min %.3f %s" % (
              _r["candidate"]["layers"], _r["candidate"]["min"]["wall"], _r["fair-08n"]["min"]["wall"] if _r["fair-08n"]["min"] else -1,
              "PASS" if ok else "FAIL", _r["candidate"]["min"]["wall"]-.30, _c["candidate"]["min"]["wall"], "NEGATIVE CONTROL OK" if nok else "NEGATIVE CONTROL FAILED"), flush=True)
    write(_b/"a6-dep-wall.json", jsafe(dict(gate=_r, control=_c, ok=bool(ok), neg_fails=bool(nok))))


def a6_body(root, name, base, pose):
    """N3-A6 gate 5 (G1a/G1d with the A6 boxes) and gate 3 (stowed closure unchanged): c3_audit nose_skin's G1a cheeks
    and its G1d vertex diff vs base, with the nose box and the two A6 boxes excluded; controls as nose_skin (base must
    fail G1a; a 0.01 shift at x 100 must fail G1d) plus the A6 control (the pockets counted: G1d without the A6 boxes
    must see them). Gate 3: the new pocket vertices' distance to every stowed BR/BL part and door in pose."""
    from c3_audit import outside_changes, skin_gaps
    from scipy.spatial import cKDTree
    chin = lambda V: (V[:, 0] < 5.) & (np.abs(V[:, 1]) <= 3.2) & (V[:, 2] < 10.6)
    cheeks = lambda V: ((((V[:, 0] <= 16) & (V[:, 2] >= 9.8) & (V[:, 2] < 14)) | (V[:, 0] < 2.85)) & ~chin(V)) | (V[:, 0] < 2.5)
    rec = {}
    for tag, G in (("candidate", root/name), ("control", root/base)):
        P, d = skin_gaps(G, cheeks)
        rec[tag] = dict(samples=len(P), max_mm=float(d.max()), over_010=int((d > .10).sum()))
    g1a = rec["candidate"]["over_010"] == 0 and rec["control"]["over_010"] > 0
    nose = (26.7, 7., 17.)
    def changes(A, B, a6=True):
        keep = lambda V: V[~(a6_inbox(V.astype("d"), 1e-6))] if a6 else V
        return outside_changes(keep(A), keep(B), nose)
    ch, ch_noa6 = {}, {}
    for k in (1, 2, 3, 4):
        A = np.load(root/name/"parts"/f"Fuselage-{k}.npz")["v"]; B = np.load(root/base/"parts"/f"Fuselage-{k}.npz")["v"]
        ch[k] = changes(A, B)
        if k == 1:
            ch_noa6[k] = changes(A, B, a6=False)
            S = B.copy(); S[(S[:, 0] > 100) & (S[:, 0] < 101), 2] += .01
            ctl = changes(S, B)
    g1d = not any(ch.values()) and ctl > 0 and ch_noa6[1] > 0
    print("A6 G1a cheeks %s %s | control %s %d > 0.10" % ("PASS" if g1a else "FAIL", rec["candidate"], base, rec["control"]["over_010"]), flush=True)
    print("A6 G1d outside nose box + A6 boxes vs %s: %s %s | NEGATIVE CONTROL 0.01 shift at x100: %d changed %s; A6 boxes not excluded: %d changed (pockets seen) %s" % (
        base, "PASS" if not any(ch.values()) else "FAIL", ch, ctl, "OK" if ctl > 0 else "FAILED", ch_noa6[1], "OK" if ch_noa6[1] > 0 else "FAILED"), flush=True)
    # Gate 3: pocket vertices vs the stowed BR/BL parts and doors.
    new = np.load(root/name/"parts/Fuselage-1.npz")["v"].astype("d")
    old = np.load(root/base/"parts/Fuselage-1.npz")["v"].astype("d")
    nv = new[cKDTree(old).query(new)[0] > 1e-9]
    dist = {}
    for nm in ("BR-leg", "BR-beam", "BR1", "BR2", "BR3", "BR-door-inboard", "BR-door-outboard", "BL-leg", "BL-beam", "BL1", "BL2", "BL3", "BL-door-inboard", "BL-door-outboard"):
        p = pose/"stowed"/f"{nm}.npz"
        if p.exists():
            m = array_mesh(p)
            v = arr(m)[0]
            sel = v[(v[:, 0] > 95) & (v[:, 0] < 100) & (np.abs(v[:, 1]) > 4.5) & (np.abs(v[:, 1]) < 9.5)]
            dist[nm] = float(cKDTree(sel).query(nv)[0].min()) if len(sel) else None
    print("A6 gate 3 stowed closure: %d new (pocket) vertices; nearest stowed part vertex %s mm; OML faces in the boxes all kept (exterior gate)" % (
        len(nv), {k: (round(v, 3) if v is not None else None) for k, v in dist.items()}), flush=True)
    write(root/name/"a6-body.json", jsafe(dict(G1a=rec, G1d=dict(changed=ch, control=ctl, a6_not_excluded=ch_noa6), pass_G1a=g1a, pass_G1d=g1d, gate3_stowed_vertex_dist=dist)))
    return g1a and g1d


if __name__ == "__main__" and sys.argv[1] == "n3-pocket-body":
    a6_body(Path(sys.argv[2]), sys.argv[3], sys.argv[4], Path(sys.argv[5]))


# =====================================================================================================================
# N4 (lead ruling N4 R): BR/BL free pitch pivot plus one leg-integral take-off stop; no clicks, no detent.
# The published run10 leg (trunnion, post, fold detent) is kept above cut_z; below it a bridge carries two cheeks and an
# integral pin at the pitch axis O (aircraft x, z; y along the axle line).  The beam (level box + the three published
# rotor journals, extended aft to x 108.25 for the stop pad) hangs on the pin by an upward-opening C-journal.  One rod,
# leg-integral, parallel to the beam top at the take-off angle, carries the pad that meets the beam's aft end.
# Profiles are (u, w) = (x - Ox, z - Oz); +phi = front axle down (CCW in (u, w)); parts are y-extrusions.
# =====================================================================================================================
N4_V = dict(a=dict(O=(102.40, 4.60), pin_r=.60, bore_r=.75, ring_r=1.36, mouth=1.00, to_deg=13.5,
                   y_ring=(6.19, 7.79), y_box=(6.19, 8.29), y_in=(5.59, 6.04), y_out=(7.94, 8.39), notch=.95,
                   cheek_r=1.05, cheek_floor=-.09, pin_floor_in=-.30, bridge_z=(6.30, 7.30), post_x0=99.35, cut_z=6.30,
                   box_x=(94.85, 108.25), box_z=(2.95, 3.95),
                   rod=dict(u0=1.70, root=.50, gap=.35, t=.60, pad=(5.50, 5.95)), y_rod=(7.84, 8.39)))
N4_V["b"] = dict(N4_V["a"], O=(102.30, 4.10))   # R-8 fallback 1 (single extra variant)
# variant a, run 2: deposited bore fit (sector relief), mouth 0.98 (deposited mouth <= 1.013), pin R0.605 (deposited >= 1.152)
N4_V["a2"] = dict(N4_V["a"], bore_rel=str(R/"n4/R/bore-rel-a.json"), mouth=.98, pin_r=.605, pin_grow=.005)
# R-8 fallback 1 on the a2 fit (pivot X102.30 Z4.10; no other change)
N4_V["b2"] = dict(N4_V["a2"], O=(102.30, 4.10))
# N4-A1 fallback 1b (one try): a2 + a leg-integral rear-down travel limit (plain contact face hanging from the bridge
# front over the beam top; the beam's front end rises onto it when the truck turns rear-down), gap set so the
# worst-direction deposited play meets it at -3.0 deg.
N4_V["a1"] = dict(N4_V["a2"], limit=dict(u=(-3.05, -2.45), y=(6.40, 7.60), gap=.3599))   # gap: _t/a1prep.py (worst dir = 3.00 deg)
# N4-A3 (one try): the rear-down limit moves to the take-off stop rod as a C around the beam's aft end; short pad deleted.
# The as-built beam ends at x 108.25 (aft-bottom corner lever u 5.85, radius 6.08 < the ruled 6.5), so the beam box is
# extended aft to x 109.00 (corner lever u 6.60) - deviation, the smallest change that meets lever >= 6.5.  C (leg, y = the
# rod's outboard band clipped to the beam edge 7.84-8.29): top bar from the rod over the tail, back behind the tail sweep
# (corner radius 6.80 + play + 0.15), lower finger under the corner; finger gap from _t/a3seat.py (shallowest seat 2.0 deg).
N4_V["a3"] = dict(N4_V["a2"], box_x=(94.85, 109.00),
                  cfin=dict(gap=.524, t=.55, u_front=6.10, back=(7.30, 7.85), top=(1.45, 2.00), u_top0=5.40, y=(7.84, 8.29)))


def n4_slab(poly, y0, y1, O):
    return slab(poly, -y1, -y0, (O[0], 0., O[1]), N3_E)


def n4_beam2d(p, mouth=None, lip_cut=False, bore=None):
    Ox, Oz = p["O"]
    box_ = sh.box(p["box_x"][0]-Ox, p["box_z"][0]-Oz, p["box_x"][1]-Ox, p["box_z"][1]-Oz)
    wj = 1.925-Oz
    jr = [disc(1.35, (x-Ox, wj)).difference(disc(.75, (x-Ox, wj))).difference(sh.box(x-Ox-.5, wj-2, x-Ox+.5, wj)) for x, _, _ in stations("B")[0]]
    m = union_poly([box_, disc(p["ring_r"])] + jr)
    m = m.difference(disc(p["bore_r"] if bore is None else bore))
    if p.get("bore_rel") and bore is None:
        # R-1 bore fit: sector-only relief from the deposited transects (5-deg radii; the rest of the bore unchanged)
        rel = read(Path(p["bore_rel"]))
        th = np.deg2rad(np.arange(0., 360., 1.))
        ex = np.interp(np.arange(0., 360., 1.), rel["theta_deg"]+[360.], rel["extra_mm"]+rel["extra_mm"][:1])
        r_ = p["bore_r"]+ex+p.get("pin_grow", 0.)*(ex > 0)
        m = m.difference(sh.Polygon(np.c_[r_*np.cos(th), r_*np.sin(th)]).buffer(0))
    mo = p["mouth"] if mouth is None else mouth
    m = m.difference(sh.box(-mo/2, 0., mo/2, 3.))
    if lip_cut:   # control: one jaw lip cut away down to the bore centre line
        m = m.difference(sh.box(0., 0., 3., 3.).intersection(disc(p["ring_r"]+.01)))
    return m.buffer(0)


def n4_leg2d(p):
    """Leg-side profiles: cheek (outboard), cheek (inboard, floored), bridge, pin, rod, rod root."""
    Ox, Oz = p["O"]
    zb0, zb1 = p["bridge_z"]
    cr = p["cheek_r"]
    col = sh.box(-cr, 0., cr, zb1-Oz)
    cheek = union_poly([disc(cr), col]).intersection(sh.box(-9, p["cheek_floor"], 9, 9))
    bridge = sh.box(p["post_x0"]-Ox, zb0-Oz, cr, zb1-Oz)
    r = p["rod"]
    wt = p["box_z"][1]-Oz
    g = wt+r["gap"]
    rod = sh.Polygon([(r["u0"], g), (r["pad"][0], g), (r["pad"][0], wt), (r["pad"][1], wt), (r["pad"][1], g+r["t"]), (r["u0"], g+r["t"])])
    root = sh.box(r["root"], g, r["u0"]+.10, g+r["t"])
    rot = lambda q: sa.rotate(q, p["to_deg"], origin=(0, 0))
    rod, root = rot(rod), rot(root)
    pad = rot(sh.LineString([(r["pad"][0], wt), (p["box_x"][1]-Ox, wt)]))
    if p.get("cfin"):   # N4-A3 C: top bar + back + lower finger (level beam frame; leg-fixed)
        c, wb = p["cfin"], p["box_z"][0]-Oz
        wf = wb-c["gap"]
        cfin = union_poly([sh.box(c["u_top0"], c["top"][0], c["back"][1], c["top"][1]),
                           sh.box(c["back"][0], wf-c["t"], c["back"][1], c["top"][1]),
                           sh.box(c["u_front"], wf-c["t"], c["back"][1], wf)])
        return dict(cheek=cheek, cheek_in=cheek, bridge=bridge, pin=disc(p["pin_r"]),
                    pin_in=disc(p["pin_r"]).intersection(sh.box(-9, p["pin_floor_in"], 9, 9)), rod=rod, root=root, pad=pad, cfin=cfin)
    return dict(cheek=cheek, cheek_in=cheek, bridge=bridge, pin=disc(p["pin_r"]),
                pin_in=disc(p["pin_r"]).intersection(sh.box(-9, p["pin_floor_in"], 9, 9)), rod=rod, root=root, pad=pad)


def n4_br_parts(p, leg_src=None, controls=()):
    """3D beam and leg, aircraft frame, beam level (phi 0)."""
    O = p["O"]
    beam2 = n4_beam2d(p, lip_cut="lip" in controls, bore=.30 if "neck" in controls else None)
    beam = n4_slab(beam2, *p["y_box"], O)
    ys = p["y_ring"][1], p["y_box"][1]+.10
    wt = p["box_z"][1]-O[1]
    notch = union_poly([disc(p["notch"]), disc(p["ring_r"]+.09).intersection(sh.box(-9, wt, 9, 9))])
    beam = beam - n4_slab(notch, ys[0], ys[1], O)       # outboard of the ring: pin clearance + no ring under the cheek
    L = n4_leg2d(p)
    yi, yo = p["y_in"], p["y_out"]
    parts = [n4_slab(L["bridge"], yi[0], yo[1], O),
             n4_slab(union_poly([L["cheek"], L["root"]]), *yo, O),
             n4_slab(L["pin"], yi[1], yo[1], O),
             n4_slab(L["rod"], *p["y_rod"], O)]
    if "shoulder" not in controls:     # control: inboard shoulder (cheek) cut away
        parts += [n4_slab(L["cheek_in"], *yi, O), n4_slab(L["pin_in"], *yi, O)]
    if p.get("cfin") and "nofinger" not in controls:
        cf = L["cfin"]
        if "fingerlevel" in controls:   # control: finger raised to the level beam (gap 0 -> seat at level)
            c, wb = p["cfin"], p["box_z"][0]-O[1]
            cf = cf.difference(sh.box(c["u_front"]-.01, wb-c["gap"]-c["t"]-.01, c["back"][0], wb)).union(sh.box(c["u_front"], wb-c["t"], c["back"][1], wb))
        if "copenclosed" in controls:   # control: C opening closed (front wall at the finger front, finger to top bar)
            c = p["cfin"]
            cf = cf.union(sh.box(c["u_front"], p["box_z"][0]-O[1]-c["gap"]-c["t"], c["u_front"]+.55, c["top"][1]))
        parts.append(n4_slab(cf, *p["cfin"]["y"], O))
    if "shortpad" in controls:          # control: A1 short pad restored
        lm = N4_V["a1"]["limit"]
        parts.append(n4_slab(sh.box(lm["u"][0], wt+lm["gap"], lm["u"][1], p["bridge_z"][0]-O[1]+.10), *lm["y"], O))
    if p.get("limit") and "nolimit" not in controls:
        # N4-A1 1b-2: rear-down limit pad, from the bridge underside down to beam top + gap (plain contact face)
        lm = p["limit"]
        u0, u1 = lm["u"]
        top = p["bridge_z"][0]-O[1]+.10
        parts.append(n4_slab(sh.box(u0, wt+lm["gap"], u1, top), *lm["y"], O))
    old = array_mesh(leg_src or N3_LEG_SRC)
    cut = old - box((92., 1., -2.), (110., 10., p["cut_z"]))
    leg = clean(union([cut] + parts))
    return dict(beam=clean(beam), leg=leg, beam2=beam2, leg2=L)


def n4_rotors():
    return n3_rotors()


def n4_pitch(m, p, phi, d=(0., 0.)):
    from c3_gear_pose import about
    O = np.array([p["O"][0], 7.2377, p["O"][1]])
    return about(m, O, (0., -1., 0.), phi).translate((d[0], 0., d[1]))


def fold_step(moving, fixed, pivot, axis, angle, step=.02, search=.6):
    """c3_axles.fold with a chosen chord step: no point moves more than `step` between samples; the lower bound
    subtracts half the chord (Lipschitz: the gap changes no faster than the point travel)."""
    radius = np.linalg.norm(np.cross(arr(moving)[0]-pivot, axis), axis=1).max()
    steps = int(np.ceil(radius*abs(np.deg2rad(angle))/step))
    delta = np.deg2rad(angle)/steps
    turns = Rotation.from_rotvec(np.arange(steps+1)[:, None]*delta*axis).as_matrix()
    base = moving.translate(-pivot)
    gaps = np.array([base.transform(np.c_[t, pivot]).min_gap(fixed, search) for t in turns])
    i = int(np.argmin(gaps))
    return dict(sample_mm=float(gaps[i]), lower_mm=float(gaps[i]-2*radius*np.sin(abs(delta)/4)), witness_deg=float(i*angle/steps),
                samples=steps+1, radius=float(radius), chord_mm=float(radius*abs(delta)))


_N4_CACHE = {}


def n4_stock(side, pose_dir, doors="down"):
    """R-G1 fixed set: frozen P1 hull (Fuselage-1..4 in the gear ROI), the side's bracket and wing rotors down, its body
    doors (pose `doors`) and the stand (zero peg offset; peg play is added as a Lipschitz term).  BL side is y-mirrored
    onto the BR side so the BR moving set sweeps against it."""
    key = (side, str(pose_dir), doors)
    if key in _N4_CACHE:
        return _N4_CACHE[key]
    from c3_gear_pose import RUNS, mirror, stand_at
    roi = box((80, -13, -1), (122, 13, 24))
    hull = union([array_mesh(pose_dir/"air"/f"Fuselage-{k}.npz") ^ roi for k in (1, 2, 3, 4)])
    h = "R" if side == "BR" else "L"
    body = union([hull, array_mesh(pose_dir/f"down/B{h}-bracket.npz"), array_mesh(pose_dir/f"down/W{h}1.npz"), array_mesh(pose_dir/f"down/W{h}2.npz")])
    di = array_mesh(pose_dir/doors/f"B{h}-door-inboard.npz")
    do = array_mesh(pose_dir/doors/f"B{h}-door-outboard.npz")
    st = stand_at(R, RUNS["stand"]) ^ box((80, -13, -10), (122, 13, 24))
    if side == "BL":
        body, di, do, st = mirror(body), mirror(di), mirror(do), mirror(st)
    # "gate": everything except the open outboard door, which the unchanged (published) BR2/BR3 rotor stations reach
    # in the published fold as well (pre-existing, reported separately with its calibration)
    _N4_CACHE[key] = dict(body=body, door_in=di, door_out=do, doors=union([di, do]), stand=st, all=union([body, di, do, st]),
                          gate=union([body, di, st]))
    return _N4_CACHE[key]


def _n4_hub():
    _, P, A, _ = stations("B")
    return (slab(sh.Point(0, 0).buffer(1.15, 64), -4.05, -.95, P, frame(A))
            + slab(sh.Point(0, 0).buffer(1.50, 64), -2.65, -.95, P, frame(A)))


def _n4_fold_job(job):
    """One fold sweep (worker): job = dict(side, pose_dir, parts_dir, variant, what ('leg' | 'truck'), phi, d, sense, leg_npz)."""
    _, P, A, _ = stations("B")
    stock = n4_stock(job["side"], Path(job["pose_dir"]), job.get("doors", "down"))
    p = N4_V[job["variant"]]
    if job["what"] == "leg":
        mov = array_mesh(job["leg_npz"]) - _n4_hub()
    else:
        rot = n4_rotors()
        beam = array_mesh(Path(job["parts_dir"])/"beam-BR.npz")
        sel = {"truck": [beam] + list(rot.values()), "beam": [beam], "rotors": list(rot.values())}[job["what"]]
        if job.get("published_rotors"):
            from c3_gear_pose import rotors as _rt
            w_ = _rt(R)
            sel = [w_[f"BR{i}"].translate(x) for i, x in zip((1, 2, 3), stations("B")[0])]
        mov = union([n4_pitch(m, p, job["phi"], job["d"]) for m in sel]) if not job.get("published_rotors") else union(sel)
    ag = job.get("against", "all")
    f = fold_step(mov, stock[ag], P, A, job.get("sense", -90.), step=job.get("step", .02), search=job.get("search", .6))
    # witness attribution: gaps of the moving set at the witness angle to each obstacle group
    t = Rotation.from_rotvec(np.deg2rad(f["witness_deg"])*A).as_matrix()
    mw = mov.translate(-P).transform(np.c_[t, P])
    f["by_group"] = {k: float(mw.min_gap(stock[k], 3.)) for k in ("body", "door_in", "door_out", "stand")}
    f["against"] = ag
    return dict(job, **f)


def n4_pool(jobs, workers=9):
    import concurrent.futures as cf
    import multiprocessing as mp
    with cf.ProcessPoolExecutor(workers, mp_context=mp.get_context("spawn")) as ex:
        return list(ex.map(_n4_fold_job, jobs))


def n4_parts_out(out, v, controls=()):
    p = N4_V[v]
    out.mkdir(parents=True, exist_ok=True)
    (out/"parts").mkdir(exist_ok=True)
    P = n4_br_parts(p, controls=controls)
    O = [p["O"][0], 7.2377, p["O"][1]]
    rows = dict(variant=v, params=p, pitch_axis=dict(point=O, direction=[0., 1., 0.]),
                fold_axis=dict(point=[100., 7.2377, 13.0], direction=[0.1571, 0.9817, 0.1080], note="frozen"))
    for k in ("beam", "leg"):
        m = P[k]
        save_mesh(out/"parts"/f"{k}-BR.npz", m)
        _stl(out/"parts"/f"{k}-BR.stl", m)
        rows[k] = dict(volume_mm3=m.volume(), bodies=len(m.decompose()), genus=m.genus(), bounds=np.asarray(m.bounding_box()).round(3).tolist())
        if not controls:
            rows[k]["reload"] = reload_gate(out, out/"parts"/f"{k}-BR.npz", k)
    rows["published_leg_volume_mm3"] = array_mesh(N3_LEG_SRC).volume()
    rot = n4_rotors()
    mv = n3_mass(P["beam"], rot)
    rows["moving_cad"] = mv
    log(out, "N4 BR %s parts: beam %.2f mm3 %d body, leg %.2f mm3 %d body (published leg %.2f); moving CAD %s" % (
        v, rows["beam"]["volume_mm3"], rows["beam"]["bodies"], rows["leg"]["volume_mm3"], rows["leg"]["bodies"], rows["published_leg_volume_mm3"],
        {k: (np.round(x, 4).tolist() if isinstance(x, (list, tuple, np.ndarray)) else x) for k, x in mv.items()}))
    write(out/"parts.json", jsafe(rows))
    return P, rows


def n4_rg1(out, v, pose_dir, pitch=np.arange(-2., 2.0001, .5), play=.15, peg=.246):
    """R-G1 fold gate, every sweep 0 -> -90 at <= 0.020 chord per step + Lipschitz (half chord):
    - leg (published trunnion hub excluded as in fold_BR_first) vs frozen P1 + bracket + WR rotors + both body doors (down) + stand;
    - truck (beam + BR1-3) at every pitch of the 0.5-deg grid over [-2, +2] vs P1 + bracket + WR + inboard door + stand;
      bounds: pitch half-step 0.25 deg x truck radius about O; play |d| <= 0.15 as a rigid shift (else 16 directions +
      the residual 2 play sin 5.625 deg);
    - beam alone (the only N4 truck change) at pitch -2/0/+2 vs the open outboard door (pitch half-step 1 deg x beam radius);
    - stand with peg play: leg and truck (-2/0/+2) vs the stand alone >= 0.15 + 0.246 (0.174 per axis);
    - the unchanged rotors vs the open outboard door: reported with the published-rotor calibration (pre-existing).
    BR and BL (mirrored stock).  Controls: N3 v3 leg (head enters Fuselage-1), beam held at the stop."""
    t0 = time.time()
    p = N4_V[v]
    pd = out/"parts"
    rot = n4_rotors()
    beam = array_mesh(pd/"beam-BR.npz")
    O = np.array([p["O"][0], 7.2377, p["O"][1]])
    truck = union([beam] + list(rot.values()))
    rt = float(np.linalg.norm((arr(truck)[0]-O)[:, [0, 2]], axis=1).max())
    rb = float(np.linalg.norm((arr(beam)[0]-O)[:, [0, 2]], axis=1).max())
    lip_pitch, lip_beam = rt*np.deg2rad(.25), rb*np.deg2rad(1.)
    base = dict(pose_dir=str(pose_dir), parts_dir=str(pd), variant=v)
    jobs = []
    for side in ("BR", "BL"):
        jobs.append(dict(base, side=side, what="leg", leg_npz=str(pd/"leg-BR.npz"), tag="leg"))
        for ph in pitch:
            jobs.append(dict(base, side=side, what="truck", phi=float(ph), d=(0., 0.), against="gate", tag="truck %.1f" % ph))
        for ph in (-2., 0., 2.):
            jobs.append(dict(base, side=side, what="beam", phi=ph, d=(0., 0.), against="door_out", tag="beam-door_out %.1f" % ph))
            jobs.append(dict(base, side=side, what="truck", phi=ph, d=(0., 0.), against="stand", search=1., tag="truck-stand %.1f" % ph))
        jobs.append(dict(base, side=side, what="leg", leg_npz=str(pd/"leg-BR.npz"), against="stand", search=1., tag="leg-stand"))
    jobs.append(dict(base, side="BR", what="rotors", phi=0., d=(0., 0.), against="door_out", tag="PRE n4 rotors-door_out"))
    jobs.append(dict(base, side="BR", what="rotors", phi=0., d=(0., 0.), against="door_out", published_rotors=True, tag="PRE published rotors-door_out"))
    jobs.append(dict(base, side="BR", what="leg", leg_npz=str(R/"n3/step2-br/v3/parts/leg-BR.npz"), tag="CONTROL N3 v3 leg"))
    jobs.append(dict(base, side="BR", what="truck", phi=float(p["to_deg"]), d=(0., 0.), against="gate", tag="CONTROL beam held at the stop"))
    res = n4_pool(jobs)
    log(out, "R-G1 pass 1: %d sweeps in %.0f s" % (len(jobs), time.time()-t0))
    for r in res:
        log(out, "  %s %s vs %s: lower %.3f sample %.3f at %.1f deg (chord %.4f) groups %s" % (
            r["side"], r["tag"], r["against"], r["lower_mm"], r["sample_mm"], r["witness_deg"], r["chord_mm"], {k: round(x, 3) for k, x in r["by_group"].items()}))
    G = lambda side, tag: [r for r in res if r["side"] == side and r["tag"].startswith(tag)]
    pdir = play if isinstance(play, dict) else {float(a): play for a in np.arange(0., 360., 22.5)}
    play = max(pdir.values())       # N4-A1 datum: per-direction deposited play (sector max); scalar = its max
    need = [r for r in res if r["tag"].startswith("truck ") and r["lower_mm"]-lip_pitch-play < .15]
    jobs2 = []
    for r in need:
        for a in np.arange(0., 360., 22.5):
            pa = pdir[min(pdir, key=lambda k: abs((k-a+180.) % 360.-180.))]
            d = (pa*np.cos(np.deg2rad(a)), pa*np.sin(np.deg2rad(a)))
            jobs2.append(dict(base, side=r["side"], what="truck", phi=r["phi"], d=d, against="gate", tag="truck %.1f play %.1f" % (r["phi"], a)))
    res2 = n4_pool(jobs2) if jobs2 else []
    lip_dir = 2*play*np.sin(np.deg2rad(22.5/4))
    rows = {}
    for side in ("BR", "BL"):
        leg = G(side, "leg")[0]
        b = []
        for r in G(side, "truck "):
            dd = [x for x in res2 if x["side"] == side and x["phi"] == r["phi"]]
            if dd:
                w = min(dd, key=lambda x: x["lower_mm"])
                b.append((w["lower_mm"]-lip_pitch-lip_dir, w))
            else:
                b.append((r["lower_mm"]-lip_pitch-play, r))
        tb = min(b, key=lambda t: t[0])
        bo = min(G(side, "beam-door_out"), key=lambda r: r["lower_mm"])
        stn = min(G(side, "truck-stand")+G(side, "leg-stand"), key=lambda r: r["lower_mm"])
        rows[side] = dict(leg=leg, truck_bound=tb[0], truck_witness=tb[1], beam_door_out_bound=bo["lower_mm"]-lip_beam-play, beam_door_out=bo,
                          stand_bound=stn["lower_mm"]-peg-lip_pitch-play, stand=stn)
    pre_n4, pre_pub = G("BR", "PRE n4")[0], G("BR", "PRE published")[0]
    c1, c2 = G("BR", "CONTROL N3 v3 leg")[0], G("BR", "CONTROL beam held")[0]
    gate = min(min(rows[s]["leg"]["lower_mm"], rows[s]["truck_bound"], rows[s]["beam_door_out_bound"]) for s in rows)
    stand_gate = min(rows[s]["stand_bound"] for s in rows)
    ok = gate >= .15 and stand_gate >= .15
    c1f, c2f = c1["lower_mm"] < .15, c2["lower_mm"] < .15
    line = ("GATE R-G1 fold 0..-90 (chord <= 0.020 + Lipschitz; pitch -2..+2 grid 0.5 (+%.3f); play %.2f): BR leg %.3f at %.1f, truck %.3f, beam vs open outboard door %.3f;"
            " BL leg %.3f at %.1f, truck %.3f, beam vs outboard door %.3f; stand with peg play %.3f -> min %.3f (>= 0.15) %s"
            " | NEGATIVE CONTROL N3 v3 leg: lower %.3f %s | NEGATIVE CONTROL beam held at the stop %.1f deg: lower %.3f %s"
            " | PRE-EXISTING unchanged BR2/BR3 rotors vs the open outboard door: N4 %.3f at %.1f, published %.3f at %.1f [%.0f s]" % (
                lip_pitch, play, rows["BR"]["leg"]["lower_mm"], rows["BR"]["leg"]["witness_deg"], rows["BR"]["truck_bound"], rows["BR"]["beam_door_out_bound"],
                rows["BL"]["leg"]["lower_mm"], rows["BL"]["leg"]["witness_deg"], rows["BL"]["truck_bound"], rows["BL"]["beam_door_out_bound"], stand_gate,
                min(gate, stand_gate), "PASS" if ok else "FAIL", c1["lower_mm"], "OK" if c1f else "FAILED", p["to_deg"], c2["lower_mm"], "OK" if c2f else "FAILED",
                pre_n4["lower_mm"], pre_n4["witness_deg"], pre_pub["lower_mm"], pre_pub["witness_deg"], time.time()-t0))
    log(out, line)
    write(out/"R-G1.json", jsafe(dict(rows=rows, pass1=res, play_sweeps=res2, lip_pitch=lip_pitch, lip_beam=lip_beam, lip_dir=lip_dir, peg=peg, gate_mm=gate,
                                      stand_gate_mm=stand_gate, pass_=bool(ok), pre_existing=dict(n4_rotors=pre_n4, published_rotors=pre_pub),
                                      controls=dict(v3_leg=c1, held_at_stop=c2, fail=[bool(c1f), bool(c2f)]), line=line)))
    return ok and c1f and c2f, rows


def n4_fold_pose(m, deg=-90.):
    _, P, A, _ = stations("B")
    t = Rotation.from_rotvec(np.deg2rad(deg)*np.asarray(A, float)).as_matrix()
    return m.translate(-np.asarray(P, float)).transform(np.c_[t, np.asarray(P, float)])


def n4_stow_stock(pose_dir):
    """R-G2 fixed set at full stow: P1 hull (ROI) + BR bracket + WR1/WR2 stowed (bay walls: contact allowed) and the
    BR doors closed (stowed pose; contact not allowed)."""
    key = ("stow", str(pose_dir))
    if key in _N4_CACHE:
        return _N4_CACHE[key]
    roi = box((80, -13, -1), (122, 13, 24))
    hull = union([array_mesh(pose_dir/"air"/f"Fuselage-{k}.npz") ^ roi for k in (1, 2, 3, 4)])
    p1 = union([hull, array_mesh(pose_dir/"stowed/BR-bracket.npz"), array_mesh(pose_dir/"stowed/WR1.npz"), array_mesh(pose_dir/"stowed/WR2.npz")])
    dr = union([array_mesh(pose_dir/"stowed"/f"BR-door-{k}.npz") for k in ("inboard", "outboard")])
    _N4_CACHE[key] = dict(p1=p1, doors=dr)
    return _N4_CACHE[key]


def n4_torque_axis(p, phi, folded=True):
    """Unit pitch axis (+phi = front axle down) and its point, in the aircraft frame, at full stow or down."""
    O = np.array([p["O"][0], 7.2377, p["O"][1]])
    ax = np.array([0., -1., 0.])
    if folded:
        _, P, A, _ = stations("B")
        t = Rotation.from_rotvec(np.deg2rad(-90.)*np.asarray(A, float)).as_matrix()
        O, ax = t@(O-np.asarray(P, float))+np.asarray(P, float), t@ax
    return O, ax


def n4_rg2(out, v, pose_dir, beam=None, step=.1, lim=40., play=.15, tag=""):
    """R-G2 released stow.  At full stow (leg folded -90 about the frozen trunnion) the beam (+ BR1-3) is released about
    its pin: scan the pitch from the finger-held level (0) in both senses in `step` increments (chord <= rt*step) until
    the first contact that cannot be excluded (gap - half chord <= 0) with P1 bay walls / bracket / WR rotors or the
    own leg (stop rod, column) -> contact angles; a closed-door gap below 0.15 + play before that is a door contact (FAIL).
    Gravity (aircraft level) selects the released angle: follow the torque from 0 to a contact or an equilibrium.
    Then the unfold path (+90 back to down) at the released angle: P1 overlap-free after leaving the resting contact,
    >= 0.15 to the inboard door (down) and stand; the beam alone >= 0.15 to the open outboard door."""
    t0 = time.time()
    p = N4_V[v]
    pd = out/"parts"
    rot = n4_rotors()
    beam = array_mesh(pd/"beam-BR.npz") if beam is None else beam
    leg = array_mesh(pd/"leg-BR.npz")
    S = n4_stow_stock(pose_dir)
    legF = n4_fold_pose(leg)
    O = np.array([p["O"][0], 7.2377, p["O"][1]])
    truck = union([beam] + list(rot.values()))
    rt = float(np.linalg.norm((arr(truck)[0]-O)[:, [0, 2]], axis=1).max())
    half = rt*np.deg2rad(step)/2
    mv = n3_mass(beam, rot)
    cg = np.array(mv["cg"])
    leg_doors = float(legF.min_gap(S["doors"], 1.))
    scans = {}
    for sg in (1., -1.):
        rows = []
        phi = 0.
        while abs(phi) <= lim+1e-9:
            m = n4_fold_pose(n4_pitch(truck, p, phi))
            g = dict(p1=float(m.min_gap(S["p1"], 1.)), leg=float(m.min_gap(legF, 1.)), doors=float(m.min_gap(S["doors"], 1.)))
            rows.append(dict(phi=phi, **g))
            if min(g["p1"], g["leg"], g["doors"]) - half <= 0:
                break
            phi += sg*step
        last = rows[-1]
        by = min(("p1", "leg", "doors"), key=lambda k: last[k])
        scans["+" if sg > 0 else "-"] = dict(contact_deg=last["phi"], contact_with=by, rows=rows,
                                             door_min=min(r["doors"] for r in rows)-half, p1_min_before=min([r["p1"] for r in rows[:-1]] or [np.nan])-half)
    lo, hi = scans["-"]["contact_deg"], scans["+"]["contact_deg"]
    door_min = min(scans["+"]["door_min"], scans["-"]["door_min"])
    door_ok = door_min - play >= .15 and scans["+"]["contact_with"] != "doors" and scans["-"]["contact_with"] != "doors"
    # gravity at full stow: torque about the folded pitch axis, sign along +phi
    def torque(phi):
        Os, ax = n4_torque_axis(p, phi)
        R_ = Rotation.from_rotvec(np.deg2rad(phi)*np.array([0., -1., 0.])).as_matrix()
        c0 = R_@(cg-O)+O
        _, P, A, _ = stations("B")
        tf = Rotation.from_rotvec(np.deg2rad(-90.)*np.asarray(A, float)).as_matrix()
        c1 = tf@(c0-np.asarray(P, float))+np.asarray(P, float)
        return float(np.dot(np.cross(c1-Os, [0., 0., -mv["weight_N"]]), ax))
    tq0 = torque(0.)
    sgn = "+" if tq0 > 0 else "-"
    path = [r["phi"] for r in scans[sgn]["rows"]]
    eq = next((a for a in path if np.sign(torque(a)) != np.sign(tq0)), None)
    rel = eq if eq is not None else scans[sgn]["contact_deg"]
    # unfold path at the released angle: fold angle -90 -> 0 (same chord rule as R-G1)
    _, P, A, _ = stations("B")
    st = n4_stock("BR", pose_dir)
    mov = n4_pitch(truck, p, rel)
    f_gate = fold_step(mov, union([st["door_in"], st["stand"]]), P, A, -90., step=.02)
    f_out = fold_step(n4_pitch(beam, p, rel), st["door_out"], P, A, -90., step=.02)
    # P1 profile along the unfold (from stow, -90 -> 0): resting contact must be left monotonically, then >= 0.15
    radius = np.linalg.norm(np.cross(arr(mov)[0]-P, A), axis=1).max()
    n = int(np.ceil(radius*np.pi/2/.02))
    prof = []
    for k in range(n+1):
        a = -90.+90.*k/n
        t = Rotation.from_rotvec(np.deg2rad(a)*np.asarray(A, float)).as_matrix()
        prof.append((a, float(mov.translate(-np.asarray(P, float)).transform(np.c_[t, np.asarray(P, float)]).min_gap(st["body"], .6))))
    ch = radius*np.deg2rad(90./n)/2
    k0 = 0
    while k0 < len(prof)-1 and prof[k0][1] < .15+ch and prof[k0+1][1] >= prof[k0][1]-1e-6:
        k0 += 1
    after = min(g for _, g in prof[k0:])-ch
    mono = all(prof[i+1][1] >= prof[i][1]-1e-6 for i in range(k0))
    unfold_ok = mono and after >= .15 and f_gate["lower_mm"] >= .15 and f_out["lower_mm"] >= .15
    ok = door_ok and leg_doors >= .15 and unfold_ok
    line = ("GATE R-G2%s released stow: first contact %+.1f deg (%s) / %+.1f deg (%s), 0 P1 overlap between (chord %.3f); closed doors min %.3f - play %.2f"
            " = %.3f, folded leg vs doors %.3f (>= 0.15); gravity torque at 0 %+.2e N.mm -> released at %+.1f deg (%s); unfold path at it: resting P1 contact left"
            " monotonically by %.1f deg %s, then P1 >= %.3f, inboard door + stand %.3f, beam vs open outboard door %.3f (>= 0.15) -> %s [%.0f s]" % (
                tag, hi, scans["+"]["contact_with"], lo, scans["-"]["contact_with"], half, door_min, play, door_min-play, leg_doors, tq0, rel,
                "equilibrium" if eq is not None else "contact", prof[k0][0], "yes" if mono else "NO", after, f_gate["lower_mm"], f_out["lower_mm"],
                "PASS" if ok else "FAIL", time.time()-t0))
    log(out, line)
    return dict(ok=bool(ok), line=line, scans=scans, released_deg=rel, equilibrium=eq, torque0=tq0, door_min=door_min, leg_doors=leg_doors,
                unfold=dict(gate=f_gate, beam_door_out=f_out, profile=prof, leave_deg=prof[k0][0], after_mm=after, monotone=mono))


def n4_rg3(out, v, pose_dir, beam=None, hi=None, step=.25, play=.15, tag="", tilt=None):
    """R-G3 down pose: beam + BR1-3 at every pitch 0 .. stop+1 deg (step `step`, chord bound rt*step/2), +-0.15 radial play
    (rigid shift), against P1 (hull + bracket + WR down) >= 0.15, the body doors (inboard door at its hanging angles
    -85/-90/-95, outboard at its stop) >= 0.15 and the stand neck at the 9 peg-play offsets (+-0.174) >= 0.15; the leg
    alone (down) the same (trunnion hub excluded).  `tilt` = (axis, deg[, shift]) places a tilted (and shifted) truck (control)."""
    from c3_gear_pose import RUNS, stand_at, PLAY, inboard_doors
    t0 = time.time()
    p = N4_V[v]
    pd = out/"parts"
    rot = n4_rotors()
    beam = array_mesh(pd/"beam-BR.npz") if beam is None else beam
    leg = array_mesh(pd/"leg-BR.npz")
    st = n4_stock("BR", pose_dir)
    O = np.array([p["O"][0], 7.2377, p["O"][1]])
    truck = union([beam] + list(rot.values()))
    rt = float(np.linalg.norm((arr(truck)[0]-O)[:, [0, 2]], axis=1).max())
    half = rt*np.deg2rad(step)/2
    hi = p["to_deg"]+1. if hi is None else hi
    doors = [inboard_doors(R, a)["BR-door-inboard"] for a in (-85., -90., -95.)] + [st["door_out"]]
    dset = union(doors)
    offs = [(dx, dy) for dx in (-PLAY, 0., PLAY) for dy in (-PLAY, 0., PLAY)]
    stands = {o: stand_at(R, RUNS["stand"], *o) ^ box((80, -13, -10), (122, 13, 24)) for o in offs}
    from c3_gear_pose import about
    rows = []
    for phi in np.arange(0., hi+1e-9, step):
        m = n4_pitch(truck, p, float(phi))
        if tilt is not None:
            m = about(m, O, tilt[0], tilt[1])
            if len(tilt) > 2:
                m = m.translate(np.asarray(tilt[2], float))
        g = dict(p1=float(m.min_gap(st["body"], 1.)), doors=float(m.min_gap(dset, 1.)),
                 stand=min(float(s.min_gap(m, 1.)) for s in stands.values()))
        rows.append(dict(phi=float(phi), **g))
    legh = leg - _n4_hub()   # trunnion hub inside the frozen bracket bore excluded (published hub-exclusion definition)
    legg = dict(p1=float(legh.min_gap(st["body"], 1.)), doors=float(leg.min_gap(dset, 1.)), stand=min(float(s.min_gap(leg, 1.)) for s in stands.values()))
    w = {k: min(rows, key=lambda r: r[k]) for k in ("p1", "doors", "stand")}
    b = {k: w[k][k]-half-play for k in w}
    ok = min(b.values()) >= .15 and min(legg.values()) >= .15
    line = ("GATE R-G3%s down pose, pitch 0..%.1f deg step %.2f (chord %.3f), play %.2f: truck P1 %.3f at %.2f, doors (inboard hang -85/-90/-95 + outboard stop) %.3f at %.2f,"
            " stand neck (9 peg offsets +-%.3f) %.3f at %.2f; leg P1 %.3f doors %.3f stand %.3f (>= 0.15) -> %s [%.0f s]" % (
                tag, hi, step, half, play, b["p1"], w["p1"]["phi"], b["doors"], w["doors"]["phi"], PLAY, b["stand"], w["stand"]["phi"],
                legg["p1"], legg["doors"], legg["stand"], "PASS" if ok else "FAIL", time.time()-t0))
    log(out, line)
    return dict(ok=bool(ok), line=line, rows=rows, bounds=b, leg=legg, half=half)


def n4_layers(out, tag="slice"):
    from coupon_paths import parse_gcode
    dst = out/tag
    with zipfile.ZipFile(dst/"sliced.3mf") as z, z.open("Metadata/plate_1.gcode") as stream:
        layers, _ = parse_gcode(io.TextIOWrapper(stream))
    return read(dst/"layout.json"), layers


def n4_unmap(name, o, X, Y, Z):
    """Print coordinates -> aircraft (x, y, z): beam print = (x, -z, y) + off, leg print = (x, z, -y) + off."""
    if name == "beam":
        return X-o[0], Z-o[2], -(Y-o[1])
    return X-o[0], -(Z-o[2]), Y-o[1]


def n4_dep_mass(out, tag="slice", rho=1.26e-3, rotor_g=(0.02741, 0.02807, 0.02755)):
    """Deposited moving mass (challenger C01 method): extrusion volume of every non-auxiliary bead of the beam,
    weighted at its path centroid and layer middle, mapped back to the aircraft frame; rotors at their measured
    packed masses and CAD centroids (pose-12c / level)."""
    from c3_gear_pose import centroid
    lay, layers = n4_layers(out, tag)
    acc = {k: [0., np.zeros(3)] for k in lay}
    for L in layers:
        for q in L.beads:
            if q.auxiliary or q.volume <= 0:
                continue
            c = np.asarray(q.path.centroid.coords[0]) if q.path.length > 0 else np.asarray(q.path.coords[0])
            name = min(lay, key=lambda n: np.linalg.norm(np.asarray(lay[n]["centre"])-c[:2]))
            x, y, z = n4_unmap(name, lay[name]["offset"], c[0], c[1], L.z-L.h/2)
            acc[name][0] += q.volume
            acc[name][1] += q.volume*np.array([x, y, z])
    rows = {k: dict(volume_mm3=float(v), mass_g=float(v*rho), cg=(m/v).tolist()) for k, (v, m) in acc.items() if v > 0}
    rot = n4_rotors()
    parts = [(rows["beam"]["mass_g"], np.array(rows["beam"]["cg"]))]
    for (k, m), g in zip(sorted(rot.items()), rotor_g):
        parts.append((g, np.asarray(centroid(m)[1])))
    M = sum(a for a, _ in parts)
    cg = sum(a*c for a, c in parts)/M
    rows["moving"] = dict(mass_g=float(M), weight_N=float(M*9.81e-3), cg=cg.tolist(), rotor_g=list(rotor_g), rho_g_mm3=rho)
    return rows


def n4_dep_sections(out, p, tag="slice", grow=True):
    """Deposited layer sections in the pitch frame (u, w) = (x - Ox, z - Oz), keyed by aircraft y (layer middle)."""
    lay, layers = n4_layers(out, tag)
    O = p["O"]
    res = {k: [] for k in lay}
    for L in layers:
        bs = [q for q in L.beads if not q.auxiliary and q.path.length > 0]
        if not bs:
            continue
        st = sh.union_all(sh.buffer([q.path for q in bs], [(q.radius+q.error)/np.cos(np.pi/64) if grow else q.radius-q.error for q in bs], quad_segs=16))
        for name, row in lay.items():
            c = np.asarray(row["centre"])
            part = sh.union_all([g for g in sh.get_parts(st) if np.linalg.norm(np.asarray(g.centroid.coords[0])-c) < 14.])
            if part.is_empty:
                continue
            o = row["offset"]
            zm = L.z-L.h/2-o[2]
            if name == "beam":      # X = x + o0, Y = -z + o1  -> u = X - o0 - Ox, w = -(Y - o1) - Oz
                g = sa.affine_transform(part, [1, 0, 0, -1, -o[0]-O[0], o[1]-O[1]])
                y = zm
            else:                   # X = x + o0, Y = z + o1
                g = sa.affine_transform(part, [1, 0, 0, 1, -o[0]-O[0], -o[1]-O[1]])
                y = -zm
            res[name].append(dict(y=float(y), h=float(L.h), F=g.buffer(0)))
    return res


def n4_bore(p, Dx, Dn):
    """Deposited bore fit over the ring band: per 5-deg transect, the running clearance between the max-material bore
    (beam, grow) and the max-material pin (leg) with the pin centred; the worst-direction play (rigid pin shift until
    contact, 16 directions, all ring layers at once); the min-material mouth and pin diameter (snap)."""
    y0, y1 = p["y_ring"]
    ring = [r["F"] for r in Dx["beam"] if y0-.01 <= r["y"] <= y1+.01]
    pinx = [r["F"].intersection(disc(p["pin_r"]+.14)) for r in Dx["leg"] if y0-.01 <= r["y"] <= y1+.01]
    Ub = sh.union_all(ring).intersection(disc(p["ring_r"]+.3))
    Up = sh.union_all(pinx)
    tr = []
    for t in np.arange(0., 360., 5.):
        ray = sh.LineString([(0, 0), (3*np.cos(np.deg2rad(t)), 3*np.sin(np.deg2rad(t)))])
        cb = sh.get_coordinates(ray.intersection(Ub))
        cp = sh.get_coordinates(ray.intersection(Up))
        if len(cb) and len(cp):
            tr.append((float(np.hypot(*cb.T).min()-np.hypot(*cp.T).max()), float(t)))
    run_min = min(tr)
    # rigid shift of the pin (union of its ring-band layers) vs every ring-band beam layer
    E = Ub.buffer(-.0015)
    def ok(d):
        return not Up.intersects(E) if d is None else not sa.translate(Up, *d).intersects(E)
    plays = []
    for t in np.arange(0., 360., 22.5):
        u = np.array([np.cos(np.deg2rad(t)), np.sin(np.deg2rad(t))])
        lo, hi = 0., .6
        for _ in range(14):
            m = (lo+hi)/2
            lo, hi = (m, hi) if ok(m*u) else (lo, m)
        plays.append((lo, float(t)))
    # min-material snap: mouth (upper half, w > 0.3) chord between the two lip faces, pin min diameter
    mouths, pins = [], []
    for r in Dn["beam"]:
        if y0 <= r["y"] <= y1:
            c = [g for g in sh.get_parts(r["F"].intersection(sh.box(-1.6, .30, 1.6, 1.7))) if g.area > .01]
            if len(c) >= 2:
                c = sorted(c, key=lambda g: g.centroid.x)
                mouths.append(c[0].distance(c[-1]))
    for r in Dn["leg"]:
        if y0 <= r["y"] <= y1:
            pc = [g for g in sh.get_parts(r["F"].intersection(disc(p["pin_r"]+.12))) if g.area > .05]
            if pc:
                pins.append(feret_min(max(pc, key=lambda g: g.area)))
    return dict(running_min=run_min, transects=tr, play_worst=max(plays), plays=plays, start_ok=ok(None),
                mouth_max=max(mouths) if mouths else None, pin_min=min(pins) if pins else None, n_ring=len(ring), n_pin=len(pinx))


def n4_ratio(p, cg, phi, beta, play, mu=.20, r=.572):
    d = p["O"][0]-cg[0]
    h = p["O"][1]-cg[2]
    a = np.deg2rad(phi-beta)
    return ((d-play)*np.cos(a)-h*np.sin(a))/(mu*r)


if __name__ == "__main__" and sys.argv[1] == "n4-r":
    _out, _v = Path(sys.argv[2]), sys.argv[3]
    _P, _rows = n4_parts_out(_out, _v)
    if "parts" not in sys.argv[4:]:
        n4_rg1(_out, _v, R/"pose-12c")
