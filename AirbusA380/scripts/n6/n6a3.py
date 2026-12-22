"""N6 amendment A3 test plate: A1 architecture with the A3 journal variants (V1 1.75/t1.05, V2 1.80/t1.00), the G8
clearance fixes (floor 2.36, channel slab bottom 1.88, channel forward end -2.00, rod end at pad top + 0.10), the
bed-flush stop link and support blockers around the bearing. One plate at 0.12: WR and BR bogies, WR/BR x V1/V2 legs
and three control legs (A1 1.60/t1.15, mouth-cap 1.80/t1.15, local 0.50 opening band on V1).
Gates here: G3, G4 (play 72 rays incl. the 8 ruled directions, retained interference and peak opening per deposited
axial slab), G5, G6 (one pad correction), S0. G8 is n6g8.py.
usage: python n6a3.py OUT [pad_shift_json]"""
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import manifold3d as md
import shapely as sh
import shapely.affinity as sa

import n5a1 as A
import sys as _s, pathlib as _p; _h = _p.Path(__file__).resolve().parent; _s.path[:0] = [str(_h), str(_h.parent/"n5")]; _s.path.append(str(_h.parent))  # repo: scripts/n6, scripts/n5, scripts
import n5_gear as G0
import n5_screen as S
from c2_geometry import save_mesh, write
from c3_detail import arr, box, union

# ---------------- A3 numbers ----------------
ZP = A.ZP
FLOOR = 2.36-ZP               # A3 2a: 0.20 + 0.12*18
SLAB_BOT = 1.88-ZP            # A3 2a: channel slab bottom (channel span only)
CHAN_X = (-2.00, 3.55)        # A3 2b
ROD_DZ = .10                  # A3 2c: rod lower sphere centre at pad top + 0.10
FLUSH = (-.425, 1.34)         # A3 3: rod extruded y -0.425..+1.34 (bed face)
PAD_Y = (-.45, 1.34)
VARIANTS = {"V1": (1.75, 1.05), "V2": (1.80, 1.00)}
CONTROLS = {"C160": (1.60, 1.15, None), "C180": (1.80, 1.15, None), "C050": (1.75, 1.05, .94)}
NARROW_BAND = (.30, .54)      # C050: 0.24 axial band (blade y rel) with a 0.94 throat
SPEC = A.SPEC
OUT = None


def log(msg):
    print(msg, flush=True)
    with (OUT/"a3.log").open("a") as f:
        f.write(msg+"\n")


def bogie_parts(h, xp, cheek_r=A.CHEEK_R, floor=FLOOR, chan_x0=CHAN_X[0], slab_bot=SLAB_BOT):
    Sp = SPEC[h]
    xs = np.array(Sp["axles"])-xp
    BZ = A.BEAM_Z
    parts = []
    for xa, off in zip(xs, Sp["off"]):
        for s in (1, -1):
            parts.append(G0.tyre(xa, s*off, A.AXZ, s))
        parts.append(G0.cyl_y(xa, A.AXZ, Sp["axle_d"]/2, -max(Sp["off"]), max(Sp["off"])))
    aft = max(Sp["L"]+.65, xs.max()+.55)
    parts.append(box((xs.min()-.55, -.50, BZ[0]), (aft, .50, BZ[1])))
    parts.append(box((chan_x0, A.CH_IN[0], slab_bot), (CHAN_X[1], A.CH_OUT[1], floor)))
    body = union(parts)-box((chan_x0, A.CH_IN[1], floor), (CHAN_X[1], A.CH_OUT[0], 9.))
    prof = sh.union_all([G0.disc(cheek_r), sh.box(-cheek_r, slab_bot, cheek_r, 0)])
    y_out1 = max(A.CH_OUT[1], max(Sp["off"])-G0.TYRE_W/2+.06)
    cheeks = union([G0.prism_xz(prof, *A.CH_IN), G0.prism_xz(prof, A.CH_OUT[0], y_out1)])
    pin = G0.cyl_y(0, 0, A.PIN/2, A.CH_IN[1]-.01, A.CH_OUT[0]+.01)
    return dict(body=body, cheeks=cheeks, pin=pin, all=union([body, cheeks, pin]), y_out1=y_out1)


def bogie(h, xp, **kw):
    return bogie_parts(h, xp, **kw)["all"]


def pivot_x(h):
    Sp = SPEC[h]
    xp = float(np.mean(Sp["axles"]))+Sp["d"]
    for _ in range(8):
        _, cg = G0.mass_props(bogie(h, xp))
        xn = xp+cg[0]+Sp["d"]
        if abs(xn-xp) < 1e-4:
            break
        xp = xn
    vol, cg = G0.mass_props(bogie(h, xp))
    return xp, vol, cg


def capsule_xz(a, b, r):
    return sh.LineString([a, b]).buffer(r, quad_segs=16)


def lower_leg(h, xp, jd, throat, pad_shift=0., rod_dz=ROD_DZ, flush=True, narrow=None):
    """bearing region of the right-hand leg (blade with ring/column/yoke, stop link, pad); aircraft frame."""
    Sp = SPEC[h]
    X, Y = Sp["strut"]
    c0 = (jd-A.PIN)/2
    J = np.array([xp, Y, ZP-c0])
    prof, Ro = A.blade_profile(xp, J[2], jd, h, throat=throat)
    parts = [G0.prism_xz(prof, Y+A.BLADE[0], Y+A.BLADE[1])]
    if narrow is not None:                       # C050 control: local narrower throat over a 0.24 axial band
        w0, w1 = narrow/2, throat/2
        fill = sh.union_all([sh.box(xp-Ro-.05, J[2]+w0, xp, J[2]+w1+.25), sh.box(xp-Ro-.05, J[2]-w1-.25, xp, J[2]-w0)])
        fill = fill.intersection(G0.disc(Ro, (xp, J[2]))).difference(G0.disc(jd/2, (xp, J[2])))
        parts.append(G0.prism_xz(fill, Y+NARROW_BAND[0], Y+NARROW_BAND[1]))
    stop, L = Sp["stop"], Sp["L"]
    B = A.seat_centre(J, c0)
    padb = box((L, PAD_Y[0] if flush else -.45, A.BEAM_Z[1]+pad_shift), (L+.50, PAD_Y[1] if flush else .45, A.BEAM_Z[1]+.70))
    pad = G0.pose(padb, stop, (B[0], Y, B[2]))
    top = G0.rot_y(stop)@np.array([L+.25, 0, A.BEAM_Z[1]+.70])+np.array([B[0], Y, B[2]])
    a, b = (xp+1.05, A.YOKE_Z+.45), (top[0], top[2]+rod_dz)
    if flush:
        rod = G0.prism_xz(capsule_xz(a, b, .425), Y+FLUSH[0], Y+FLUSH[1])
    else:
        rod = G0.rod((a[0], Y, a[1]), (b[0], Y, b[1]), .425)
    parts += [pad, rod]
    return union(parts), dict(J=J.tolist(), pin_c=J.tolist(), seat=B.tolist(), c0=c0, stop=stop, L=L, Ro=Ro, jd=jd, throat=throat,
                              pad_shift=pad_shift, rod_dz=rod_dz, flush=flush,
                              pad_box=[(B[0]+L-.6, Y-.6, B[2]-2.5), (B[0]+L+1.6, Y+1.4, B[2]+1.0)])


def leg(h, xp, jd, throat, pad_shift=0., rod_dz=ROD_DZ, flush=True, narrow=None):
    """test-plate leg: A3 bearing region + A1 upper (strut, yoke, cuff, door, tenon specimen)."""
    lo, li = lower_leg(h, xp, jd, throat, pad_shift, rod_dz, flush, narrow)
    Sp = SPEC[h]
    X, Y = Sp["strut"]
    rs = Sp["dstrut"]/2
    up = [G0.cyl_z(X, Y, rs, A.YOKE_Z+.2, Sp["shoulder"])]
    if h == "BR":
        up.append(G0.cyl_z(X, Y, 1.20, A.YOKE_Z, Sp["shoulder"]))
    return union([lo]+up), li


# ---------------- G3 ----------------
def g3_numbers(jd, throat, pin=A.PIN, wall=A.WALL, mouth=180.):
    rj, w, rp = jd/2, throat/2, pin/2
    xc = np.sqrt(max(rj**2-w**2, 0))
    half = np.degrees(np.arctan2(w, -xc))
    e1, e2 = mouth-(180-half), mouth+(180-half)
    angd = lambda a, b: abs((a-b+180) % 360-180)
    margin = min(min(angd(e, 90.), angd(e, 285.)) for e in (e1, e2))
    for ld in (90., 285.):
        if angd(ld, mouth) <= angd(e1, mouth):
            margin = 0.
    exc = float(xc-np.sqrt(max(rp**2-w**2, 0))) if w < rp else float("inf")
    r = dict(journal=jd, throat=throat, pin=pin, wall=wall, mouth=mouth, load_margin=margin, radial_gap=(jd-pin)/2,
             capture=pin-throat, excursion=exc, axial=(.15, .15))
    r["ok"] = bool(wall >= .55-1e-9 and margin >= 40 and (jd-pin)/2 > 0 and pin-throat > 0 and min(r["axial"]) >= .15-1e-9)
    return r


# ---------------- plate ----------------
def plate_list():
    L = [("WR-bogie", "bogie", "WR", None), ("BR-bogie", "bogie", "BR", None)]
    for h in ("WR", "BR"):
        for v in VARIANTS:
            L.append((f"{h}-leg-{v}", "leg", h, v))
    for c in CONTROLS:
        L.append((f"WR-leg-{c}", "leg", "WR", c))
    return L


CENTRES = {"WR-bogie": (60, 50), "BR-bogie": (150, 50), "WR-leg-V1": (35, 130), "WR-leg-V2": (85, 130), "BR-leg-V1": (135, 130),
           "BR-leg-V2": (185, 130), "WR-leg-C160": (50, 200), "WR-leg-C180": (110, 200), "WR-leg-C050": (170, 200)}


def build_parts(out, pad_shift=None):
    pad_shift = pad_shift or {}
    P, info = {}, {}
    for h in ("WR", "BR"):
        xp, vol, cg = pivot_x(h)
        info[h] = dict(xp=xp, cad_vol=vol, cad_cg_rel=cg.tolist())
    for name, kind, h, v in plate_list():
        xp = info[h]["xp"]
        Y = SPEC[h]["strut"][1]
        if kind == "bogie":
            m = bogie(h, xp)
            pm = m.translate((0, 0, ZP))
            info[name] = dict(xp=xp, world=[xp, Y, ZP])
        else:
            jd, t, nar = (VARIANTS[v]+(None,)) if v in VARIANTS else CONTROLS[v]
            m, li = leg(h, xp, jd, t, pad_shift=pad_shift.get(name, 0.), narrow=nar)
            info[name] = dict(xp=xp, leg=li)
            pm = m.rotate((-90, 0, 0))
        assert len(m.decompose()) == 1, (name, "not one body", len(m.decompose()))
        bb = np.asarray(pm.bounding_box()).reshape(2, 3)
        c = np.array(CENTRES[name], float)
        off = np.r_[c-bb[:, :2].mean(0), -bb[0, 2]]
        info[name].update(offset=off.tolist(), centre=c.tolist(), kind=kind, hand=h, variant=v, bbox=(bb[1]-bb[0]).round(2).tolist())
        P[name] = (m, pm.translate(tuple(off)))
        save_mesh(out/"parts"/(name+".npz"), m)
    return P, info


def blocker(info, name):
    """support blocker (print frame, plate coords): disc R_o + 0.60 around J plus the mouth path +0.60."""
    li, o = info[name]["leg"], info[name]["offset"]
    J = li["J"]
    cx, cy = J[0]+o[0], J[2]+o[1]
    w = li["throat"]/2
    g = sh.union_all([G0.disc(li["Ro"]+.60, (cx, cy)), sh.box(cx-li["Ro"]-1.2, cy-w-.60, cx, cy+w+.60)])
    zt = info[name]["bbox"][2]+.2
    return _extrude(g, -.1, zt)


def _extrude(poly, z0, z1):
    cs = G0.cs(poly)
    return md.Manifold.extrude(cs, z1-z0).translate((0, 0, z0))


def slice_plate(out, P, info):
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_slice import BS
    from xml.etree import ElementTree as ET
    dst = out/"slice"
    dst.mkdir()
    sup = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="1",
               support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
               support_object_xy_distance="0.22", support_interface_spacing="0.2", bridge_no_support="1")
    objects, spec, layout = [], {}, {}
    for i, (name, kind, _, _) in enumerate(plate_list()):
        stl = encode(dst/(name+".stl"), *arr(P[name][1]))
        objects.append(dict(path=stl[0], count=1, filaments=[2], assemble_index=[i+1]))
        if kind == "leg":
            b = encode(dst/(f"Blocker-{name}.stl"), *arr(blocker(info, name)))
            objects.append(dict(path=b[0], count=1, filaments=[2], assemble_index=[i+1]))
        spec[str(i+1)] = dict(name=name, extruder=2, settings=dict(wall_loops="3", brim_type="no_brim", enable_support="1", **sup))
        layout[name] = dict(offset=info[name]["offset"], centre=info[name]["centre"])
    write(dst/"plates.json", dict(plates=[dict(plate_name="N6 A3 pivot", need_arrange=False, objects=objects)]))
    write(dst/"objects.json", spec)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    found = set()
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", layer_height="0.12", **sup)
        root = ET.fromstring(z.read("Metadata/model_settings.config"))
        for part in root.findall(".//part"):
            s_ = part.find("metadata[@key='source_file']")
            if s_ is not None and s_.get("value", "").startswith("Blocker-"):
                part.set("subtype", "support_blocker")
                found.add(s_.get("value"))
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode(),
                                         "Metadata/model_settings.config": ET.tostring(root, encoding="utf-8", xml_declaration=True)})
    assert len(found) == 7, found
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"registered.3mf"])
    cost, = plate_costs(dst/"sliced.3mf")[0]
    return dst, cost


# ---------------- deposited G4 ----------------
def g4(FPx, FPn, info, bn, ln, inject=None):
    li = info[ln]["leg"]
    Ro = li["Ro"]
    js_x = S.leg_pin_sections(FPx, ln, info)
    js_n = S.leg_pin_sections(FPn, ln, info)
    # axial slabs where the bogie pin passes through the blade (blade y -0.70..1.34 rel strut; pin spans the channel)
    ys_all = sorted(r["y"] for r in js_x if A.BLADE[0]+.03 < r["y"] < A.BLADE[1]-.03)
    rows = []
    for ys in ys_all:
        jx = min(js_x, key=lambda r: abs(r["y"]-ys))
        jn = min(js_n, key=lambda r: abs(r["y"]-ys))
        bore = jx["F"].intersection(sh.box(-2.4, -2.4, 2.4, 2.4))
        boren = jn["F"].intersection(sh.box(-2.4, -2.4, 2.4, 2.4))
        pin = A.bogie_section(FPx, bn, info, ys).intersection(G0.disc(A.PIN/2+.15))
        pinn = A.bogie_section(FPn, bn, info, ys).intersection(G0.disc(A.PIN/2+.15))
        if pin.is_empty:
            continue
        if inject == "local-0.50-synthetic" and abs(ys-ys_all[len(ys_all)//2]) < .13:
            cut = sh.union_all([sh.box(-3, .47, 0, 1.5), sh.box(-3, -1.5, 0, -.47)]).intersection(G0.disc(Ro)).difference(G0.disc(li["jd"]/2))
        start = not pin.intersects(bore.buffer(-.0015))
        plays = [(round(A.play_one(bore, pin, t), 4), float(t)) for t in np.arange(0., 360., 5.)]
        grav = {b: A.play_one(bore, pin, 270.+b) for b in (14., 15., 16.)}
        if inject == "local-0.50-synthetic" and abs(ys-ys_all[len(ys_all)//2]) < .13:
            bore = bore.union(cut)
        thr_n = A.throat_dep(boren, Ro)                 # min material: widest throat (retention)
        thr_x = A.throat_dep(bore, Ro)                  # max material: narrowest throat (insertion)
        pz_n = pinn.bounds[3]-pinn.bounds[1] if not pinn.is_empty else 0.
        pz_x = pin.bounds[3]-pin.bounds[1]
        pr = float(np.hypot(*sh.get_coordinates(pin).T).max())
        rows.append(dict(ys=ys, start_free=bool(start), plays=plays, play8=[p for p, t in plays if t % 45 == 0],
                         play_max=max(p for p, _ in plays), play_min=min(p for p, _ in plays), grav=grav, throat=thr_n, throat_x=thr_x,
                         pin_z=pz_n, pin_z_x=pz_x, pin_r_max=pr, retained=pz_n-thr_n, opening=pz_x-thr_x))
    pmax, pmin = max(r["play_max"] for r in rows), min(r["play_min"] for r in rows)
    retained = min(r["retained"] for r in rows)
    peak = max(r["opening"] for r in rows)
    return dict(stations=rows, n_slabs=len(rows), play_max=pmax, play_min=pmin, retained=retained, peak=peak,
                ok_play=bool(pmax <= .20 and pmin >= .06 and all(r["start_free"] for r in rows)),
                ok_capture=bool(retained >= .15 and peak <= .45))


def s0(FPx, info, ln):
    """support (print layers) within 0.60 of the ring outer edge or of the mouth path; plus support elsewhere on the leg."""
    li, o = info[ln]["leg"], info[ln]["offset"]
    J = li["J"]
    cx, cy = J[0]+o[0], J[2]+o[1]
    w = li["throat"]/2
    near = sh.union_all([G0.disc(li["Ro"]+.60, (cx, cy)), sh.box(cx-li["Ro"]-1.2, cy-w-.60, cx, cy+w+.60)])
    bb = info[ln]["bbox"]
    c = info[ln]["centre"]
    whole = sh.box(c[0]-bb[0]/2-1.5, c[1]-bb[1]/2-1.5, c[0]+bb[0]/2+1.5, c[1]+bb[1]/2+1.5)
    a_near = a_else = 0.
    for L in FPx:
        if L["sup"].is_empty:
            continue
        a_near += L["sup"].intersection(near).area
        a_else += L["sup"].intersection(whole).difference(near).area
    return a_near, a_else


def main(out, pad_shift=None):
    global OUT
    OUT = out
    out.mkdir(parents=True)
    (out/"parts").mkdir()
    res = {}
    P, info = build_parts(out, pad_shift)
    for h in ("WR", "BR"):
        log("pivot %s: X %.3f (d %.2f), ZP %.2f, bogie CAD vol %.2f mm3, CG rel %s" % (h, info[h]["xp"], SPEC[h]["d"], ZP, info[h]["cad_vol"],
            np.round(info[h]["cad_cg_rel"], 3).tolist()))
    res["G3"] = {}
    for v, (jd, t) in VARIANTS.items():
        r = g3_numbers(jd, t)
        res["G3"][v] = r
        log("G3 %s journal %.2f throat %.2f: wall %.2f load margin %.1f deg (>=40) radial gap %.3f CAD capture %.2f excursion e %.3f axial %.2f/%.2f -> %s"
            % (v, jd, t, r["wall"], r["load_margin"], r["radial_gap"], r["capture"], r["excursion"], *r["axial"], "PASS" if r["ok"] else "FAIL"))
    for lab, kw in (("wall 0.30", dict(jd=1.75, throat=1.05, wall=.30)), ("throat 1.45 (escape)", dict(jd=1.75, throat=1.45)),
                    ("journal 1.40 (fused)", dict(jd=1.40, throat=1.05))):
        r = g3_numbers(**kw)
        log("CONTROL G3 %s: wall %.2f margin %.1f radial %.3f capture %.2f -> %s" % (lab, r["wall"], r["load_margin"], r["radial_gap"], r["capture"],
            "NEGATIVE CONTROL OK" if not r["ok"] else "CONTROL PASSED (BAD)"))
    dst, cost = slice_plate(out, P, info)
    res["cost"] = cost
    log("A3 plate sliced: %s" % json.dumps({k: cost[k] for k in cost if k in ("time", "grams", "transitions")}))
    layers = S.layers_of(dst)
    layout = {k: dict(centre=v["centre"], offset=v["offset"]) for k, v in info.items() if isinstance(v, dict) and "centre" in v}
    FPx = S.footprints(layers, layout, True)
    FPn = S.footprints(layers, layout, False)
    iso = S.isolated(FPn, layout)
    by = {}
    for e in iso:
        by.setdefault(e["obj"], []).append(e)
    log("isolated starts (non-support): %d %s" % (len(iso), {k: [(e["z"], e["xy_local"]) for e in v[:4]] for k, v in by.items()}))
    res["G4"], res["S0"] = {}, {}
    names = [n for n, k, _, _ in plate_list() if k == "leg"]
    for ln in names:
        h = ln[:2]
        bn = h+"-bogie"
        r = g4(FPx, FPn, info, bn, ln)
        r["isolated"] = len(by.get(bn, []))+len(by.get(ln, []))
        r["ok"] = bool(r["ok_play"] and r["ok_capture"])
        res["G4"][ln] = r
        an, ae = s0(FPx, info, ln)
        res["S0"][ln] = dict(near=an, elsewhere=ae, ok=bool(an == 0.))
        tag = ("CONTROL " if "C" in ln.split("-")[-1] else "")
        log("%sG4 %s: %d slabs, play %.3f..%.3f (0.06..0.20; 72 rays), 8-dir min %s; retained interference %.3f (>=0.15) peak opening %.3f (<=0.45); "
            "start free %s; isolated %d -> %s" % (tag, ln, r["n_slabs"], r["play_min"], r["play_max"],
            [round(min(s["play8"][i] for s in r["stations"]), 3) for i in range(8)], r["retained"], r["peak"],
            all(s["start_free"] for s in r["stations"]), r["isolated"], "PASS" if r["ok"] else "FAIL"))
        log("%sS0 %s: support within 0.60 of ring/mouth %.4f mm2 (=0), elsewhere on leg %.4f mm2 -> %s" % (tag, ln, an, ae, "PASS" if an == 0 else "FAIL"))
    # controls
    c = res["G4"]
    log("CONTROL G4 A1 leg 1.60/t1.15: play min %.3f -> %s" % (c["WR-leg-C160"]["play_min"], "NEGATIVE CONTROL OK" if c["WR-leg-C160"]["play_min"] < .06 else "CONTROL PASSED (BAD)"))
    log("CONTROL G4 mouth-cap 1.80/t1.15: play max %.3f (mouth 180: %.3f) -> %s" % (c["WR-leg-C180"]["play_max"],
        max(max(p for p, t in s["plays"] if t == 180.) for s in c["WR-leg-C180"]["stations"]),
        "NEGATIVE CONTROL OK" if c["WR-leg-C180"]["play_max"] > .20 else "CONTROL PASSED (BAD)"))
    log("CONTROL G4 local 0.50 opening (printed C050 band 0.94): peak opening %.3f retained %.3f -> %s" % (c["WR-leg-C050"]["peak"], c["WR-leg-C050"]["retained"],
        "NEGATIVE CONTROL OK" if c["WR-leg-C050"]["peak"] > .45 else "CONTROL PASSED (BAD)"))
    rs = g4(FPx, FPn, info, "WR-bogie", "WR-leg-V1", inject="local-0.50-synthetic")
    log("CONTROL G4 synthetic local throat 0.94 band on WR-V1 deposits: peak opening %.3f -> %s" % (rs["peak"], "NEGATIVE CONTROL OK" if rs["peak"] > .45 else "CONTROL PASSED (BAD)"))
    # G5 / G6
    res["G5"], res["G6"] = {}, {}
    for h in ("WR", "BR"):
        bn = h+"-bogie"
        V, cg = A.dep_mass(layers, bn, info, layout)
        d, hh = -cg[0], -cg[2]
        for v in VARIANTS:
            ln = f"{h}-leg-{v}"
            g4r = res["G4"][ln]
            p_adv = max(max(p for p, t in s["plays"] if abs(t-180) < 1) for s in g4r["stations"])
            r_pin = max(s["pin_r_max"] for s in g4r["stations"])
            rr = S.g5(d, hh, p_adv, r_pin, SPEC[h]["stop"])
            r0 = S.g5(d, hh, p_adv, r_pin, 0.)
            ok5 = rr[.30] >= 3.0 and r0[.30] >= 3.0          # stop seat (ruled) and release from level (added, stricter)
            res["G5"][ln] = dict(W=V*1.24e-3, d=d, h=hh, p=p_adv, r=r_pin, R_stop=rr, R_table=r0, ok=bool(ok5))
            log("G5 %s: deposited W %.4f g d %.3f h %.3f p %.3f r %.3f -> R(mu0.30) stand seat %.2f, table seat %.2f (>=3) -> %s"
                % (ln, V*1.24e-3, d, hh, p_adv, r_pin, rr[.30], r0[.30], "PASS" if ok5 else "FAIL"))
            if v == "V1":
                rc = S.g5(0., hh, p_adv, r_pin, SPEC[h]["stop"])
                log("CONTROL G5 %s pivot at d = 0: R %.2f -> %s" % (h, rc[.30], "NEGATIVE CONTROL OK" if rc[.30] < 3 else "CONTROL PASSED (BAD)"))
            li = info[ln]["leg"]
            sec = A.bogie_section(FPx, bn, info, 0.)
            bt = sec.intersection(sh.box(li["L"], -2.5, li["L"]+.5, 0))
            beam_top = float(np.asarray(bt.bounds)[3]) if not bt.is_empty else A.BEAM_Z[1]
            J = np.array(li["J"])
            seats = {}
            for beta in (14., 15., 16.):
                cg_ = max(s["grav"][beta] for s in g4r["stations"])
                B = A.seat_centre(J, cg_, beta)[[0, 2]]
                seats[beta] = A.seat_angle(li, B, beam_top, li["pad_shift"])
            env = float(np.degrees(np.arcsin(min(g4r["play_max"], 1)/li["L"])))
            res["G6"][ln] = dict(seat=seats, beam_top=beam_top, env=env)
    for v in VARIANTS:
        w, b = res["G6"]["WR-leg-"+v], res["G6"]["BR-leg-"+v]
        for h, a, tgt in (("WR", w, 18.), ("BR", b, 13.5)):
            a["ok"] = bool(all(abs(x-tgt) <= 1. for x in a["seat"].values()) and a["env"] <= 4.)
            log("G6 %s-leg-%s: seated %s (target %.1f +-1), deposited beam top %.3f, pad shift %+.3f, envelope +-%.2f -> %s"
                % (h, v, {k: round(x, 2) for k, x in a["seat"].items()}, tgt, a["beam_top"], info[f"{h}-leg-{v}"]["leg"]["pad_shift"], a["env"],
                   "PASS" if a["ok"] else "FAIL"))
        diff = w["seat"][15.]-b["seat"][15.]
        res["G6"]["diff-"+v] = diff
        log("G6 differential %s WR-BR %.2f (3.5..5.5) -> %s" % (v, diff, "PASS" if 3.5 <= diff <= 5.5 else "FAIL"))
        dW, dB = w["seat"][15.], b["seat"][15.]
        L = SPEC["WR"]["L"]
        dpad = np.degrees(np.arctan(.30/L))
        for lab, dW2, dB2 in (("pad +0.30 (%.2f deg)" % dpad, dW+dpad, dB), ("WR pad on the BR stop 13.5", dB, dB)):
            bad = not (abs(dW2-18) <= 1 and abs(dB2-13.5) <= 1 and 3.5 <= dW2-dB2 <= 5.5)
            log("CONTROL G6 %s %s: WR %.2f BR %.2f -> %s" % (v, lab, dW2, dB2, "NEGATIVE CONTROL OK" if bad else "CONTROL PASSED (BAD)"))
    res["info"] = info
    write(out/"a3.json", res)
    return res


if __name__ == "__main__":
    A.OUT = Path(sys.argv[1]).resolve()
    main(Path(sys.argv[1]).resolve(), json.loads(sys.argv[2]) if len(sys.argv) > 2 else None)
