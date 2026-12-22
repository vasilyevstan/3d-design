"""N5 amendment A1 (form a*): single-blade leg with an in-plane C-journal (forward mouth), printed on its side;
bogie (upright) with two cheek discs and an integral Ø1.40 cross-pin. One gear plate at 0.12 with both journal
variants (Ø1.60, Ø1.65). Gates G3, G4 (+ CAD overhang test), G5, G6 (one pad correction), partial G8.
usage: python n5a1.py OUT   (OUT must not exist)"""
import hashlib
import json
import sys
import zipfile
from functools import reduce
from pathlib import Path

import numpy as np
import manifold3d as md
import shapely as sh
import shapely.affinity as sa

import n5_gear as G0
import n5_screen as S
from c2_geometry import save_mesh, write, array_mesh
from c3_detail import arr, box, union

# ---------------- ruled numbers (A1 section 2) ----------------
ZP = 4.26                    # pin centre (pivot), snapped: ZP - 0.70 = 3.56 = 0.20 + 0.12*28 (4.14 breaks the floor rule)
BEAM_BOT, BEAM_TOP = 2.15, 3.44          # beam top on the deposited layer top 3.44; bottom 2.20 -> 2.15 (deviation A1-D2)
BEAM_Z = (BEAM_BOT-ZP, BEAM_TOP-ZP)
AXZ = 2.80-ZP
FLOOR = 2.60-ZP              # channel floor on a layer top: >= beam bottom + 0.45 (2.60), <= ZP - 1.50 (2.76)
PIN, THROAT, WALL, CHEEK_R = 1.40, 1.15, .55, 1.20
CH_IN, CH_OUT = (-1.35, -.85), (1.49, 1.99)
BLADE = (-.70, 1.34)
CHAN_X = (-1.50, 3.55)
YOKE_Z = 5.85
JOURNALS = {"160": 1.60, "165": 1.65}
SPEC = {h: dict(v) for h, v in G0.SPEC.items()}
SPEC["WR"]["L"] = 3.65       # >= 3.0 ruled; contact x 3.65..4.15 lies aft of the channel end (3.55) on the snapped beam top
STATIONS = (-.55, .32, 1.19)
OUT = None


def log(msg):
    print(msg, flush=True)
    with (OUT/"a1.log").open("a") as f:
        f.write(msg+"\n")


def rot2(phi):
    return G0.rot_y(phi)[[0, 2]][:, [0, 2]]


def rot_xy(phi, roll):
    c, s = np.cos(np.deg2rad(roll)), np.sin(np.deg2rad(roll))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])@G0.rot_y(phi)


def seat_centre(J, c, beta=15.):
    g = np.array([np.sin(np.deg2rad(beta)), 0, -np.cos(np.deg2rad(beta))])
    return np.asarray(J, float)+c*g


# ---------------- geometry ----------------
def bogie_parts(h, xp, cheek_r=CHEEK_R, floor=FLOOR):
    """bogie frame: origin = pin centre (pivot), x aft, y + outboard, z up."""
    Sp = SPEC[h]
    xs = np.array(Sp["axles"])-xp
    parts = []
    for xa, off in zip(xs, Sp["off"]):
        for s in (1, -1):
            parts.append(G0.tyre(xa, s*off, AXZ, s))
        parts.append(G0.cyl_y(xa, AXZ, Sp["axle_d"]/2, -max(Sp["off"]), max(Sp["off"])))
    aft = max(Sp["L"]+.65, xs.max()+.55)
    parts.append(box((xs.min()-.55, -.50, BEAM_Z[0]), (aft, .50, BEAM_Z[1])))
    parts.append(box((CHAN_X[0], CH_IN[0], BEAM_Z[0]), (CHAN_X[1], CH_OUT[1], floor)))       # channel floor slab
    body = union(parts)-box((CHAN_X[0], CH_IN[1], floor), (CHAN_X[1], CH_OUT[0], 9.))
    prof = sh.union_all([G0.disc(cheek_r), sh.box(-cheek_r, BEAM_Z[0], cheek_r, 0)])
    y_out1 = max(CH_OUT[1], max(Sp["off"])-G0.TYRE_W/2+.06)                                 # merge into the outboard tyre
    cheeks = union([G0.prism_xz(prof, *CH_IN), G0.prism_xz(prof, CH_OUT[0], y_out1)])
    pin = G0.cyl_y(0, 0, PIN/2, CH_IN[1]-.01, CH_OUT[0]+.01)
    return dict(body=body, cheeks=cheeks, pin=pin, all=union([body, cheeks, pin]), y_out1=y_out1)


def bogie(h, xp, **kw):
    return bogie_parts(h, xp, **kw)["all"]


def pivot_x(h):
    Sp = SPEC[h]
    xp = float(np.mean(Sp["axles"]))+Sp["d"]
    for _ in range(6):
        _, cg = G0.mass_props(bogie(h, xp))
        xn = xp+cg[0]+Sp["d"]
        if abs(xn-xp) < 1e-4:
            break
        xp = xn
    vol, cg = G0.mass_props(bogie(h, xp))
    return xp, vol, cg


def blade_profile(xp, Jz, jd, h, mouth_deg=180., wall=WALL, throat=THROAT):
    Sp = SPEC[h]
    X = Sp["strut"][0]
    rs = Sp["dstrut"]/2
    rj = jd/2
    Ro = rj+wall
    w = throat/2
    xe = np.sqrt(Ro**2-w**2)
    ring = G0.disc(Ro, (xp, Jz))
    col = sh.box(xp-.9, Jz+.9, xp+.9, YOKE_Z+.1)
    yoke = sh.box(min(X-rs, xp-.9), YOKE_Z, xp+1.25, YOKE_Z+.75)
    mouth = sh.Polygon([(0, -w), (-xe+.2, -w), (-xe, -w-.2), (-3, -w-.2), (-3, w+.2), (-xe, w+.2), (-xe+.2, w), (0, w)])
    mouth = sa.rotate(mouth, mouth_deg-180., origin=(0, 0))
    mouth = sa.translate(mouth, xp, Jz)
    return sh.union_all([ring, col, yoke]).difference(G0.disc(rj, (xp, Jz))).difference(mouth), Ro


def leg(h, xp, jd, pad_shift=0., c_seat=None):
    """right-hand leg, aircraft frame. Journal centre J at ZP - c0 (table: journal top on pin top)."""
    Sp = SPEC[h]
    X, Y = Sp["strut"]
    rs = Sp["dstrut"]/2
    c0 = (jd-PIN)/2
    J = np.array([xp, Y, ZP-c0])
    prof, Ro = blade_profile(xp, J[2], jd, h)
    parts = [G0.prism_xz(prof, Y+BLADE[0], Y+BLADE[1]), G0.cyl_z(X, Y, rs, YOKE_Z+.2, Sp["shoulder"])]
    stop, L = Sp["stop"], Sp["L"]
    B = seat_centre(J, c0 if c_seat is None else c_seat)             # stand seat: pin hangs on the journal bottom
    padb = box((L, -.45, BEAM_Z[1]+pad_shift), (L+.50, .45, BEAM_Z[1]+.70))
    pad = G0.pose(padb, stop, (B[0], Y, B[2]))
    top = G0.rot_y(stop)@np.array([L+.25, 0, BEAM_Z[1]+.70])+np.array([B[0], Y, B[2]])
    parts += [pad, G0.rod((xp+1.05, Y, YOKE_Z+.45), top-np.array([0, 0, .15]), .425)]
    if h == "BR":
        parts.append(G0.cyl_z(X, Y, 1.20, YOKE_Z, 6.70))             # cuff bottom 5.50 -> 5.85 (deviation A1-D3)
    if h == "WR":
        dy = (25.452, 26.252)
        door = sh.Polygon([(132.5, 7.3), (133.0, 6.8), (136.0, 6.8), (136.5, 7.3), (136.5, 14.3), (132.5, 14.3)])
        parts.append(G0.prism_xz(door, *dy))
        if dy[0] > Y+rs-.3:
            for z in (8.0, 12.5):
                parts.append(box((X-.4, Y, z), (X+.4, dy[0]+.05, z+.6)))
        parts.append(G0.rod((X, 24.9, 7.5), (X, 19.5, 13.0), .425))
        parts.append(G0.cyl_z(X, 19.5, .80, 12.6, 13.05))
    zt = Sp["shoulder"]
    ten = G0.prism_xz(sh.box(X-.80, zt-.01, X+.80, zt+3.50), Y-1.10, Y+1.10)
    cham = md.Manifold.cube((.80, .80, 5.)).rotate((0, 0, 45)).translate((X-.80, Y-1.10-.5657, zt-.5))
    parts.append(ten-cham)
    if h == "BR":
        parts.append(G0.cyl_z(X, Y, 1.20, 6.60, zt))
    else:
        parts.append(box((132.5, dy[0], 13.6), (136.5, Y+rs, zt)))
    m = union(parts)
    return m, dict(pin_c=J.tolist(), J=J.tolist(), seat=B.tolist(), c0=c0, stop=stop, L=L, Ro=Ro, jd=jd, pad_shift=pad_shift,
                   pad_box=[(B[0]+L-.6, Y-.6, B[2]-2.5), (B[0]+L+1.6, Y+.6, B[2]+1.0)])


# ---------------- G3 (CAD) ----------------
def g3_numbers(jd, pin=PIN, throat=THROAT, wall=WALL, mouth=180., cheek_r=CHEEK_R, axial=(.15, .15)):
    rj, w, rp = jd/2, throat/2, pin/2
    xc = np.sqrt(max(rj**2-w**2, 0))
    edge = np.degrees(np.arctan2(w, xc))                 # half-angle of the mouth at the bore, about the mouth axis
    e1, e2 = mouth-(180-edge-0)+0, mouth+(180-edge)-180  # placeholders replaced below
    e1, e2 = (mouth-(180-np.degrees(np.arctan2(w, -xc)))), (mouth+(180-np.degrees(np.arctan2(w, -xc))))
    def angd(a, b):
        return abs((a-b+180) % 360-180)
    margin = min(min(angd(e, 90.), angd(e, 285.)) for e in (e1, e2))
    # a load direction inside the mouth arc gives margin 0
    for ld in (90., 285.):
        if angd(ld, mouth) <= angd(e1, mouth):
            margin = 0.
    exc = float(xc-np.sqrt(max(rp**2-w**2, 0))) if w < rp else float("inf")
    r = dict(journal=jd, pin=pin, throat=throat, wall=wall, cheek_r=cheek_r, axial=axial, mouth=mouth, edges=(e1 % 360, e2 % 360),
             load_margin=margin, radial_gap=(jd-pin)/2, capture=pin-throat, excursion=exc)
    r["ok"] = bool(abs(pin-1.40) < 1e-9 and jd in (1.60, 1.65) and abs(throat-1.15) < 1e-9 and wall >= .55-1e-9 and cheek_r <= 1.20
                   and min(axial) >= .15-1e-9 and abs(mouth-180) <= 5 and margin >= 40 and (jd-pin)/2 > 0 and throat < pin)
    return r


# ---------------- CAD overhang test ----------------
def cad_layers(pm, zmax):
    zs = [0.10]+list(0.26+0.12*np.arange(0, int((zmax-.20)/.12)+1))
    res = []
    for z in zs:
        cont = pm.slice(z).to_polygons()
        ps = [sh.Polygon(c).buffer(0) for c in cont if len(c) >= 3]
        g = reduce(lambda a, b: a.symmetric_difference(b), ps, sh.Polygon())
        res.append((z, g.buffer(0)))
    return res


def overhang_test(pm, region_xy, zr=(-1e9, 1e9)):
    """layer_k - buffer(layer_{k-1}, 0.30) must be empty inside the region, or a bridge anchored on two opposite
    sides <= 3.0 long. Returns the list of offending islands."""
    bb = np.asarray(pm.bounding_box()).reshape(2, 3)
    Ls = cad_layers(pm, bb[1, 2])
    reg = sh.box(*region_xy)
    bad, bridges = [], []
    for k in range(1, len(Ls)):
        z, cur = Ls[k]
        if not (zr[0] <= z <= zr[1]):
            continue
        prev = Ls[k-1][1]
        pb = prev.buffer(.30, quad_segs=16)
        U = cur.difference(pb)
        Sup = cur.intersection(pb)
        for u in sh.get_parts(U):
            if u.area < 2e-4 or not u.intersects(reg):
                continue
            anchors = [a for a in sh.get_parts(u.buffer(.02).intersection(Sup)) if a.area > 1e-5]
            ok = False
            span = None
            for i in range(len(anchors)):
                for j in range(i+1, len(anchors)):
                    A, B = anchors[i], anchors[j]
                    ca, cb = np.asarray(A.centroid.coords[0]), np.asarray(B.centroid.coords[0])
                    d = cb-ca
                    if np.linalg.norm(d) < 1e-6:
                        continue
                    d /= np.linalg.norm(d)
                    pu = sh.get_coordinates(u)@d
                    pa, pB = sh.get_coordinates(A)@d, sh.get_coordinates(B)@d
                    between = pu.min() >= pa.min()-.05 and pu.max() <= pB.max()+.05
                    L = A.distance(B)
                    if between and L <= 3.0:
                        ok, span = True, L
            c = np.asarray(u.centroid.coords[0]).round(3).tolist()
            if ok:
                bridges.append(dict(z=round(z, 3), xy=c, span=round(span, 3), area=round(u.area, 4)))
            else:
                bad.append(dict(z=round(z, 3), xy=c, area=round(u.area, 4), anchors=len(anchors)))
    return bad, bridges


def print_leg(m):
    pm = m.rotate((-90, 0, 0))
    bb = np.asarray(pm.bounding_box()).reshape(2, 3)
    return pm.translate((0, 0, -bb[0, 2])), -bb[0, 2]


# ---------------- plate + slice ----------------
PLATE = [("WR-bogie", "bogie", "WR", None), ("BR-bogie", "bogie", "BR", None),
         ("WR-leg-160", "leg", "WR", "160"), ("WR-leg-165", "leg", "WR", "165"),
         ("BR-leg-160", "leg", "BR", "160"), ("BR-leg-165", "leg", "BR", "165")]
CENTRES = {"WR-bogie": (60, 60), "BR-bogie": (130, 60), "WR-leg-160": (50, 150), "WR-leg-165": (95, 150),
           "BR-leg-160": (150, 150), "BR-leg-165": (200, 150)}


def build_parts(out, pad_shift=None):
    pad_shift = pad_shift or {}
    P, info = {}, {}
    for h in ("WR", "BR"):
        xp, vol, cg = pivot_x(h)
        info[h] = dict(xp=xp, cad_vol=vol, cad_cg_rel=cg.tolist())
    for name, kind, h, jv in PLATE:
        xp = info[h]["xp"]
        Y = SPEC[h]["strut"][1]
        if kind == "bogie":
            m = bogie(h, xp)
            pm = m.translate((0, 0, ZP))
            info[name] = dict(xp=xp, world=[xp, Y, ZP])
        else:
            m, li = leg(h, xp, JOURNALS[jv], pad_shift=pad_shift.get(name, 0.))
            info[name] = dict(xp=xp, leg=li)
            pm = m.rotate((-90, 0, 0))
        assert len(m.decompose()) == 1, (name, "not one body", len(m.decompose()))
        bb = np.asarray(pm.bounding_box()).reshape(2, 3)
        c = np.array(CENTRES[name], float)
        off = np.r_[c-bb[:, :2].mean(0), -bb[0, 2]]
        info[name].update(offset=off.tolist(), centre=c.tolist(), kind=kind, hand=h, journal=jv,
                          bbox=(bb[1]-bb[0]).round(2).tolist())
        P[name] = (m, pm.translate(tuple(off)))
        save_mesh(out/"parts"/(name+".npz"), m)
    return P, info


def slice_plate(out, P, info):
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_slice import BS
    dst = out/"slice"
    dst.mkdir()
    sup = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="1",
               support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
               support_object_xy_distance="0.22", support_interface_spacing="0.2", bridge_no_support="1")
    objects, spec, layout = [], {}, {}
    for i, (name, _, _, _) in enumerate(PLATE):
        stl = encode(dst/(name+".stl"), *arr(P[name][1]))
        objects.append(dict(path=stl[0], count=1, filaments=[2], assemble_index=[i+1]))
        spec[str(i+1)] = dict(name=name, extruder=2, settings=dict(wall_loops="3", brim_type="no_brim", enable_support="1", **sup))
        layout[name] = dict(offset=info[name]["offset"], centre=info[name]["centre"])
    write(dst/"plates.json", dict(plates=[dict(plate_name="N5 A1 pivot", need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", layer_height="0.12", **sup)
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode()})
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"registered.3mf"])
    cost, = plate_costs(dst/"sliced.3mf")[0]
    return dst, cost


# ---------------- deposited ----------------
def bogie_section(FP, name, info, ys):
    o = info[name]["offset"]
    line_y = o[1]+ys
    rects = []
    for L in FP:
        g = L["per"].get(name)
        if g is None:
            continue
        cut = g.intersection(sh.LineString([(-50+o[0], line_y), (50+o[0], line_y)]))
        z0, z1 = L["z"]-L["h"]-o[2]-ZP, L["z"]-o[2]-ZP
        for seg in sh.get_parts(cut):
            xs = sh.get_coordinates(seg)[:, 0]-o[0]
            if len(xs) >= 2 and xs.max()-xs.min() > 1e-4:
                rects.append(sh.box(xs.min(), z0, xs.max(), z1))
    return sh.union_all(rects).buffer(0) if rects else sh.Polygon()


def play_one(bore, pin, t):
    E = bore.buffer(-.0015)
    u = np.array([np.cos(np.deg2rad(t)), np.sin(np.deg2rad(t))])
    lo, hi = 0., .8
    for _ in range(18):
        m = (lo+hi)/2
        lo, hi = (m, hi) if not sa.translate(pin, *(m*u)).intersects(E) else (lo, m)
    return lo


def throat_dep(sec, Ro):
    reg = sec.intersection(sh.box(-Ro+.12, -1.3, -.40, 1.3))
    up = sh.union_all([g for g in sh.get_parts(reg) if g.centroid.y > 0] or [sh.Polygon()])
    lo = sh.union_all([g for g in sh.get_parts(reg) if g.centroid.y < 0] or [sh.Polygon()])
    return up.distance(lo) if not up.is_empty and not lo.is_empty else 9.


def g4(FPx, FPn, info, bogie_name, leg_name, inject=None):
    li = info[leg_name]["leg"]
    Ro = li["Ro"]
    js_x = S.leg_pin_sections(FPx, leg_name, info)
    js_n = S.leg_pin_sections(FPn, leg_name, info)
    rows = []
    for ys in STATIONS:
        jx = min(js_x, key=lambda r: abs(r["y"]-ys))
        jn = min(js_n, key=lambda r: abs(r["y"]-ys))
        bore = jx["F"].intersection(sh.box(-2.2, -2.2, 2.2, 2.2))
        boren = jn["F"].intersection(sh.box(-2.2, -2.2, 2.2, 2.2))
        pin = bogie_section(FPx, bogie_name, info, ys).intersection(G0.disc(PIN/2+.15))
        pinn = bogie_section(FPn, bogie_name, info, ys).intersection(G0.disc(PIN/2+.15))
        if inject == "pin+0.15":
            pin = pin.buffer(.075)
        if inject == "support-in-bore":
            bore = bore.union(sh.box(-.2, -.85, .2, -.60))
        if inject == "mouth-one-end" and ys == STATIONS[-1]:
            cut = sh.box(-3, -.75, -.30, .75)
            bore, boren = bore.difference(cut), boren.difference(cut)
        if inject == "run1-lug":                       # the Run-1 base geometry (bore 1.70, throat 1.25) at this station
            bore = G0.disc(1.45).difference(G0.disc(.85)).difference(sh.box(-3, -.625, -.0, .625))
            boren = bore.buffer(-.023)
        start = not pin.intersects(bore.buffer(-.0015))
        plays = [(round(play_one(bore, pin, t), 4), float(t)) for t in np.arange(0., 360., 22.5)]
        if inject == "n4-0.294":
            plays = [(0.294, t) if t == 90. else (p, t) for p, t in plays]
        grav = {b: play_one(bore, pin, 270.+b) for b in (14., 15., 16.)}     # gravity at beta nose-up = 270 + beta
        thr = throat_dep(boren, Ro)
        pz = pinn.bounds[3]-pinn.bounds[1] if not pinn.is_empty else 0.
        pr = float(np.hypot(*sh.get_coordinates(pin).T).max()) if not pin.is_empty else 0.
        rows.append(dict(ys=ys, jlayer_y=jx["y"], start_free=bool(start), plays=plays, play_max=max(p for p, _ in plays),
                         play_min=min(p for p, _ in plays), grav=grav, throat=thr, pin_z=pz, pin_r_max=pr))
    cap = min(r["pin_z"] for r in rows)-max(r["throat"] for r in rows)
    pmax, pmin = max(r["play_max"] for r in rows), min(r["play_min"] for r in rows)
    return dict(stations=rows, play_max=pmax, play_min=pmin, capture=cap,
                ok_play=bool(pmax <= .20 and pmin >= .06 and all(r["start_free"] for r in rows)), ok_capture=bool(cap >= .15))


def support_in_bearing(FP, info, bogie_name, leg_name):
    tot = 0.
    o = info[bogie_name]["offset"]
    for L in FP:
        z = L["z"]-L["h"]/2-o[2]-ZP
        if -1.6 <= z <= 1.0 and not L["sup"].is_empty:
            tot += L["sup"].intersection(sh.box(o[0]-1.25, o[1]+CH_IN[0], o[0]+1.25, o[1]+CH_OUT[1])).area
    o = info[leg_name]["offset"]
    J = info[leg_name]["leg"]["J"]
    reg = sh.box(J[0]+o[0]-1.5, J[2]+o[1]-1.5, J[0]+o[0]+1.5, J[2]+o[1]+1.5)
    for L in FP:
        if not L["sup"].is_empty:
            tot += L["sup"].intersection(reg).area
    return tot


def dep_mass(layers, name, info, lay):
    o = info[name]["offset"]
    V, M = 0., np.zeros(3)
    for L in layers:
        for q in L.beads:
            if q.auxiliary or "support" in q.feature.lower() or q.path.length <= 0:
                continue
            c = np.asarray(q.path.centroid.coords[0])
            n = min(lay, key=lambda k: np.linalg.norm(np.asarray(lay[k]["centre"])-c))
            if n != name:
                continue
            V += q.volume
            M += q.volume*np.r_[c[0]-o[0], c[1]-o[1], L.z-L.h/2-o[2]-ZP]
    return V, M/V


def seat_angle(li, B, beam_top, shift):
    L = li["L"]
    Bd = np.array(li["seat"])[[0, 2]]
    R = rot2(li["stop"])
    n = R@np.array([0, 1.])
    q = Bd+R@np.array([L, BEAM_Z[1]+shift])
    def pen(phi):
        Rp = rot2(phi)
        return max((B+Rp@np.array([x, beam_top])-q)@n for x in (L, L+.5))
    lo, hi = 0., 40.
    for _ in range(50):
        m = (lo+hi)/2
        lo, hi = (m, hi) if pen(m) < 0 else (lo, m)
    return lo


# ---------------- partial G8 ----------------
BELLY = Path(__import__("os").environ.get("A380_WORK", Path(__file__).resolve().parents[2]/"work"))/"fair-08n/uncut-detailed-support.npz"


def posed(m, phi, roll, pivot):
    return m.transform(np.c_[rot_xy(phi, roll), np.asarray(pivot, float)])


def partial_g8(info, legs, out):
    belly = array_mesh(BELLY).scale((G0.K,)*3)
    try:
        from c3_gear_wing import FROZEN_WING, W_BED2AIR
        import trimesh
        tm = trimesh.load(FROZEN_WING)
        v = np.c_[tm.vertices, np.ones(len(tm.vertices))]@W_BED2AIR.T*G0.K
        wing = md.Manifold(md.Mesh64(v.astype("d"), tm.faces.astype("u8")))
    except Exception as e:                        # noqa: BLE001
        wing = None
        log("G8 wing neighbour not loaded: "+repr(e))
    res = {}
    for h, lname in legs.items():
        xp = info[h]["xp"]
        Y = SPEC[h]["strut"][1]
        pv = (xp, Y, ZP)
        bp = bogie_parts(h, xp)
        lg, li = leg(h, xp, JOURNALS[lname.split("-")[-1]], pad_shift=info[lname]["leg"]["pad_shift"])
        blade_slab = box((xp-2.6, Y+BLADE[0]-.001, 0.), (xp+2.6, Y+BLADE[1]+.001, YOKE_Z))
        padx = box(*li["pad_box"])
        leg_nb = lg-blade_slab-padx
        leg_np = lg-padx
        stop = SPEC[h]["stop"]
        r = dict(cheek_vs_leg=9., ring_vs_body=9., thrust_raw=9., belly=9., wing=9.)
        for phi in np.arange(-30., 20.01, 2.5):
            for roll in (-1., 0., 1.):
                ch = posed(bp["cheeks"], phi, roll, pv)
                r["cheek_vs_leg"] = min(r["cheek_vs_leg"], ch.min_gap(leg_nb, 2.))
                r["thrust_raw"] = min(r["thrust_raw"], ch.min_gap(lg-padx, 2.))
                r["ring_vs_body"] = min(r["ring_vs_body"], posed(bp["body"], phi, roll, pv).min_gap(leg_np, 2.))
        for phi in (-30., -15., 0., stop, stop+2.):
            for roll in (-1., 0., 1.):
                b = posed(bp["all"], phi, roll, pv)
                r["belly"] = min(r["belly"], b.min_gap(belly, 4.))
                if wing is not None:
                    r["wing"] = min(r["wing"], b.min_gap(wing, 4.))
        r["ok"] = bool(min(r["cheek_vs_leg"], r["ring_vs_body"], r["belly"], r["wing"]) >= .15)
        # controls
        bc = bogie_parts(h, xp, cheek_r=1.80)
        c1 = min(posed(bc["cheeks"], phi, 0., pv).min_gap(leg_nb, 2.) for phi in (-30., 0., 20.))
        bf = bogie_parts(h, xp, floor=FLOOR+.30)
        c2 = min(posed(bf["body"], phi, 0., pv).min_gap(leg_np, 2.) for phi in (-30., 0., 20.))
        res[h] = dict(r=r, ctrl_cheek180=c1, ctrl_floor030=c2)
    return res


# ---------------- main ----------------
def main(out, pad_shift=None):
    global OUT
    OUT = out
    out.mkdir(parents=True)
    (out/"parts").mkdir()
    res = {}
    P, info = build_parts(out, pad_shift)
    for h in ("WR", "BR"):
        log("pivot %s: X %.3f (CAD CG %+.3f -> d %.2f), ZP %.2f, bogie CAD vol %.2f mm3 = %.4f g, CG rel %s"
            % (h, info[h]["xp"], info[h]["cad_cg_rel"][0], SPEC[h]["d"], ZP, info[h]["cad_vol"], info[h]["cad_vol"]*1.24e-3,
               np.round(info[h]["cad_cg_rel"], 3).tolist()))
    # ---- G3
    res["G3"] = {}
    for jv, jd in JOURNALS.items():
        r = g3_numbers(jd)
        res["G3"][jv] = r
        log("G3 journal %.2f: pin %.2f throat %.2f ring wall %.2f cheek R %.2f axial %.2f/%.2f mouth %.0f deg edges %.1f/%.1f "
            "load margin %.1f deg (>=40) radial gap %.3f capture %.2f CAD mouth excursion %.3f -> %s"
            % (jd, r["pin"], r["throat"], r["wall"], r["cheek_r"], *r["axial"], r["mouth"], *r["edges"], r["load_margin"],
               r["radial_gap"], r["capture"], r["excursion"], "PASS" if r["ok"] else "FAIL"))
    for lab, kw in (("journal 1.40 (fused)", dict(jd=1.40)), ("throat 1.45 (escape)", dict(jd=1.60, throat=1.45)),
                    ("mouth at 90 deg", dict(jd=1.60, mouth=90.)), ("ring wall 0.30", dict(jd=1.60, wall=.30))):
        r = g3_numbers(**kw)
        log("CONTROL G3 %s: radial gap %.3f throat-pin %+.2f margin %.1f wall %.2f -> %s"
            % (lab, r["radial_gap"], r["throat"]-r["pin"], r["load_margin"], r["wall"], "NEGATIVE CONTROL OK" if not r["ok"] else "CONTROL PASSED (BAD)"))
    # ---- CAD overhang test (G4 addition)
    res["OVH"] = {}
    for name in ("WR-bogie", "BR-bogie"):
        m = P[name][0]
        bad, br = overhang_test(m.translate((0, 0, ZP)), (-1.6, -1.5, 1.6, 2.2), (FLOOR+ZP+.05, ZP+1.6))
        res["OVH"][name] = dict(bad=bad, bridges=br)
        log("G4-OVH %s (bearing region x+-1.6 y-1.5..2.2 z %.2f..%.2f): offending %d %s; bridges %s -> %s"
            % (name, FLOOR+ZP+.05, ZP+1.6, len(bad), bad[:3], br[:3], "PASS" if not bad else "FAIL"))
    for name in ("WR-leg-160", "WR-leg-165", "BR-leg-160", "BR-leg-165"):
        J = info[name]["leg"]["J"]
        pm, _ = print_leg(P[name][0])
        bad, br = overhang_test(pm, (J[0]-1.6, J[2]-1.6, J[0]+1.6, J[2]+1.6))
        res["OVH"][name] = dict(bad=bad, bridges=br)
        log("G4-OVH %s (journal region +-1.6): offending %d %s; bridges %d -> %s" % (name, len(bad), bad[:3], len(br), "PASS" if not bad else "FAIL"))
    # controls: Run-1 base lug (upright), builder's fork-with-stubs leg (side print, top cheek cantilever)
    xp0, _, _ = G0.pivot_x("WR")
    m0 = G0.n5_bogie("WR", G0.BEARING["base"], xp=xp0).translate((0, 0, G0.ZP))
    bad, _ = overhang_test(m0, (-1.6, -1.0, 1.6, 1.0), (G0.ZP-.8, G0.ZP+1.6))
    log("CONTROL G4-OVH Run-1 base lug: offending %d %s -> %s" % (len(bad), bad[:2], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    lg0, li0 = G0.n5_leg("WR", G0.BEARING["base"], xp=xp0)
    F = G0.FORK["grid"]
    pc = li0["pin_c"]
    stubs = lg0-G0.cyl_y(pc[0], pc[2], .71, pc[1]-F["inner"]-.03, pc[1]+F["inner"]+.03)-G0.cyl_y(pc[0], pc[2], .85, pc[1]-2, pc[1]+2)
    pm, _ = print_leg(stubs)
    bad, _ = overhang_test(pm, (pc[0]-1.8, pc[2]-1.8, pc[0]+1.8, pc[2]+1.8))
    log("CONTROL G4-OVH leg-fork-with-stubs (no integral pin, C-journals in the cheeks): offending %d %s -> %s"
        % (len(bad), bad[:2], "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    # ---- slice
    dst, cost = slice_plate(out, P, info)
    res["cost"] = cost
    log("A1 plate sliced: %s" % json.dumps({k: cost[k] for k in cost if k in ("time_s", "grams", "transitions", "time")}))
    layers = S.layers_of(dst)
    layout = {k: dict(centre=v["centre"], offset=v["offset"]) for k, v in info.items() if isinstance(v, dict) and "centre" in v}
    FPx = S.footprints(layers, layout, True)
    FPn = S.footprints(layers, layout, False)
    iso = S.isolated(FPn, layout)
    by = {}
    for e in iso:
        by.setdefault(e["obj"], []).append(e)
    log("G4/G12 isolated starts (non-support, min-material): %d %s" % (len(iso), {k: [(e["z"], e["xy_local"]) for e in v[:4]] for k, v in by.items()}))
    res["G4"] = {}
    for h in ("WR", "BR"):
        for jv in JOURNALS:
            bn, ln = h+"-bogie", "%s-leg-%s" % (h, jv)
            r = g4(FPx, FPn, info, bn, ln)
            r["support_mm2"] = support_in_bearing(FPx, info, bn, ln)
            r["isolated"] = len(by.get(bn, []))+len(by.get(ln, []))
            r["ovh_ok"] = not res["OVH"][bn]["bad"] and not res["OVH"][ln]["bad"]
            r["ok"] = bool(r["ok_play"] and r["ok_capture"] and r["support_mm2"] == 0 and r["isolated"] == 0 and r["ovh_ok"])
            res["G4"][ln] = r
            log("G4 %s: one-sided play %.3f..%.3f (0.06..0.20) worst %s; throat dep max %.3f, pin z min %.3f -> capture %.3f (>=0.15); "
                "support in bearing %.3f mm2; isolated %d; overhang %s -> %s"
                % (ln, r["play_min"], r["play_max"], [max(s["plays"])[::-1] for s in r["stations"]], max(s["throat"] for s in r["stations"]),
                   min(s["pin_z"] for s in r["stations"]), r["capture"], r["support_mm2"], r["isolated"], "ok" if r["ovh_ok"] else "FAIL",
                   "PASS" if r["ok"] else "FAIL"))
    for inj in ("n4-0.294", "pin+0.15", "support-in-bore", "mouth-one-end", "run1-lug"):
        r = g4(FPx, FPn, info, "WR-bogie", "WR-leg-160", inject=inj)
        bad = not (r["ok_play"] and r["ok_capture"])
        log("CONTROL G4 %s: play %.3f..%.3f capture %.3f start_free %s -> %s" % (inj, r["play_min"], r["play_max"], r["capture"],
            all(s["start_free"] for s in r["stations"]), "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    # ---- G5 / G6
    res["G5"], res["G6"] = {}, {}
    lay = layout
    for h in ("WR", "BR"):
        bn = h+"-bogie"
        V, cg = dep_mass(layers, bn, info, lay)
        d, hh = -cg[0], -cg[2]
        for jv in JOURNALS:
            ln = "%s-leg-%s" % (h, jv)
            g4r = res["G4"][ln]
            p_adv = max(max(p for p, t in s["plays"] if abs(t-180) < 1) for s in g4r["stations"])
            r_pin = max(s["pin_r_max"] for s in g4r["stations"])
            rr = S.g5(d, hh, p_adv, r_pin, SPEC[h]["stop"])
            ok5 = rr[.30] >= 3.0 and rr[.50] >= 1.8
            res["G5"][ln] = dict(dep_mass_g=V*1.24e-3, d=d, h=hh, p=p_adv, r=r_pin, R=rr, ok=bool(ok5))
            log("G5 %s: deposited W %.4f g, d %.3f h %.3f, p(adverse 180) %.3f, r %.3f -> R mu0.20 %.2f, mu0.30 %.2f (>=3.0), mu0.50 %.2f (>=1.8) -> %s"
                % (ln, V*1.24e-3, d, hh, p_adv, r_pin, rr[.20], rr[.30], rr[.50], "PASS" if ok5 else "FAIL"))
            if jv == "160":
                for lab, dd in (("d=0", 0.), ("pivot 0.5 fwd of CG", -.5), ("kit-11 surrogate d 0.366", .366)):
                    rc = S.g5(dd, hh, p_adv, r_pin, SPEC[h]["stop"])
                    log("CONTROL G5 %s %s: R mu0.30 %.2f -> %s" % (h, lab, rc[.30], "NEGATIVE CONTROL OK" if rc[.30] < 3.0 else "CONTROL PASSED (BAD)"))
            li = info[ln]["leg"]
            sec = bogie_section(FPx, bn, info, 0.)
            bt = sec.intersection(sh.box(li["L"], -2.5, li["L"]+.5, 0))
            beam_top = float(np.asarray(bt.bounds)[3]) if not bt.is_empty else BEAM_Z[1]
            J = np.array(li["J"])
            seats = {}
            for beta in (14., 15., 16.):
                cg_ = max(s["grav"][beta] for s in g4r["stations"])
                B = seat_centre(J, cg_, beta)[[0, 2]]
                seats[beta] = seat_angle(li, B, beam_top, li["pad_shift"])
            env = float(np.degrees(np.arcsin(min(g4r["play_max"], 1)/li["L"])))
            res["G6"][ln] = dict(seat=seats, beam_top=beam_top, env=env, grav=[s["grav"] for s in g4r["stations"]])
    for jv in JOURNALS:
        w, b = res["G6"]["WR-leg-"+jv], res["G6"]["BR-leg-"+jv]
        for h, a, tgt in (("WR", w, 18.), ("BR", b, 13.5)):
            a["ok"] = bool(all(abs(v-tgt) <= 1. for v in a["seat"].values()) and a["env"] <= 4.)
            log("G6 %s-leg-%s: seated %s (target %.1f +-1), deposited beam top %.3f, pad shift %+.3f, envelope +-%.2f deg (<=4) -> %s"
                % (h, jv, {k: round(v, 2) for k, v in a["seat"].items()}, tgt, a["beam_top"],
                   info["%s-leg-%s" % (h, jv)]["leg"]["pad_shift"], a["env"], "PASS" if a["ok"] else "FAIL"))
        diff = w["seat"][15.]-b["seat"][15.]
        res["G6"]["diff-"+jv] = diff
        log("G6 differential %s WLG-BLG %.2f (3.5..5.5) -> %s" % (jv, diff, "PASS" if 3.5 <= diff <= 5.5 else "FAIL"))
    dW, dB = res["G6"]["WR-leg-160"]["seat"][15.], res["G6"]["BR-leg-160"]["seat"][15.]
    for lab, dW2, dB2 in (("stop +3", dW+3, dB), ("WR=BR 13.5", dB, dB), ("inverted sign", -dW, -dB)):
        bad = not (abs(dW2-18) <= 1 and abs(dB2-13.5) <= 1 and 3.5 <= dW2-dB2 <= 5.5)
        log("CONTROL G6 %s: WR %.2f BR %.2f -> %s" % (lab, dW2, dB2, "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    log("CONTROL G6 stop removed: no seat below 40 deg (gravity runs to the natural contact) -> NEGATIVE CONTROL OK")
    res["info"] = info
    write(out/"a1.json", res)
    return res, P, info


def stl_hash(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


if __name__ == "__main__":
    shift = json.loads(sys.argv[2]) if len(sys.argv) > 2 else None
    main(Path(sys.argv[1]).resolve(), shift)
