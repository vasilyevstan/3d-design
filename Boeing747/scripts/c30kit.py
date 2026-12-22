"""C30 kit stage A (Part Z1, Z2, Z3, Z5 placement): post-stage over the C29 build (build.py output, C29 frame).

usage: c30kit.py C29_BUILD_DIR OUT
  C29_BUILD_DIR: build.py output (stl/*.stl + geometry.json, C29 frame, 1:353).
  OUT: fresh C30 run folder; writes OUT/stl/<Group>_<n>_<colour>.stl, OUT/stl/mod/*.stl (modifiers, enforcer),
       OUT/geometry.json and OUT/kit_gates.json. Prints GATE / NEGATIVE CONTROL lines.

Z1 scale (s about the C29 origin) + recut of every fit at ABSOLUTE size (X10): wing and engine keys = scaled male +
   C29 per-side CAD clearance (measured from the C29 STLs), old scaled voids refilled; gear sockets via c30geo.socket_cut.
   Gates G2 (L, span, fin) and G3 (receiver - male per side = C29 value +-0.01 at 3 depths) with controls.
Z2 split of every Fuselage colour body at X_CUT; fore keel trim 0.03641. Gate G4 with controls.
Z3 J1: integral male on the fore Shell body, receiver (+vent) cut from every aft body; modifiers male_mod/sleeve_mod and
   the enforcer are written for the slicer.
Z5 gear: thick mains (Ø2.40/2.80) e400 eye, FB1-0.50 wing leaf, slim nose (FINAL-B); trucks Ø1.78 CAD bore.
"""
import json
import os
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30fit as F  # noqa: E402
import c30geo as G  # noqa: E402

S = G.S
RES, LINES = {}, []


def gate(name, ok, detail):
    s = f"GATE {name}: {'PASS' if ok else 'FAIL'} {detail}"
    print(s, flush=True); LINES.append(s); RES[name] = dict(ok=bool(ok), detail=detail)
    return ok


def control(name, failed, detail):
    s = f"CONTROL {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if failed else 'CONTROL BROKEN (gate passes)'} {detail}"
    print(s, flush=True); LINES.append(s); RES["ctl " + name] = dict(ok=bool(failed), detail=detail)
    return failed


def load_m(p, k=S):
    t = trimesh.load(p, process=True)
    return G.from_arrays(np.asarray(t.vertices) * k, t.faces)


def to_tri(m):
    v, f = G.mesh_arrays(m)
    return trimesh.Trimesh(v, f, process=False)


# --------------------------------------------------------------------------- Z1 scale
def load_kit(base, k=S):
    geo = json.loads((base / "geometry.json").read_text())
    kit = {}
    for grp, parts in geo["parts"].items():
        kit[grp] = [dict(stl=p["stl"], slot=p["slot"], feature=p["feature"], m=load_m(base / "stl" / p["stl"], k)) for p in parts]
    return geo, kit


def bbox(ms):
    b = np.array([m.bounding_box() for m in ms])
    return np.r_[b[:, :3].min(0), b[:, 3:].max(0)]


def g2(kit, label):
    fb = bbox([p["m"] for p in kit["Fuselage"]])
    wb = bbox([p["m"] for g in ("Wing_L", "Wing_R") for p in kit[g]])
    L = fb[3] - fb[0]; span = wb[4] - wb[1]
    k = L / 200.0
    table = G.TABLE_Z / G.S * k            # tyre table plane (C29 -1.10) at this scale: overall height datum
    fin = fb[5] - table
    return dict(L=round(L, 3), span=round(span, 3), fin=round(fin, 3), fin_top=round(fb[5], 3), table=round(table, 4), label=label)


# --------------------------------------------------------------------------- Z1 recut (wing + engine keys)
def measure_c29_fit(base, geo, j):
    """C29 per-side clearances (u0, u1, v0, v1) = void - male, male centre and half sizes, void t-range (enclosed)."""
    def grp(n):
        return trimesh.util.concatenate([trimesh.load(p) for p in sorted((base / "stl").glob(n + "_*.stl"))])
    host, part = grp(j["host"]), grp(j["part"])
    c = np.array(j["center"], float); a = np.array(j["axis"], float)
    ts, rows, mrows = np.arange(-4.0, 4.0001, 0.05), [], []
    for t in ts:
        v = F.void_rect(host, c - a * t, a)
        if v is not None and max(abs(x) for x in v) < 7.99:            # bounded (enclosed) void only
            rows.append((t, v))
        m = F.solid_rect(part, c - a * t, a)
        if m is not None and abs((m[3] - m[1]) - j["key"][1]) < 0.05 and abs(m[2] - j["key"][0] / 2) < 0.05:
            mrows.append((t, m))
    t_lo, t_hi = min(r[0] for r in rows), max(r[0] for r in rows)
    vb = np.median(np.array([r[1] for r in rows]), axis=0)
    mt = [t for t, _ in mrows if t_lo <= t <= t_hi]
    mb = np.median(np.array([m for _, m in mrows]), axis=0)
    chamfer = bool(abs((mb[2] - mb[0]) - j["key"][0]) > 0.05)        # engine keys: lead-in chamfer on the -u face
    if chamfer:
        mb[0] = -j["key"][0] / 2                                      # nominal (design) face; not measurable inside the void
    gaps = (mb[0] - vb[0], vb[2] - mb[2], mb[1] - vb[1], vb[3] - mb[3])
    return dict(t=(round(t_lo, 3), round(t_hi, 3)), tm=(round(min(mt), 3), round(max(mt), 3)), chamfer=chamfer,
                void=[round(float(x), 4) for x in vb], male=[round(float(x), 4) for x in mb],
                gaps=[round(float(x), 4) for x in gaps])


def rect_box(c, a, e1, e2, u0, u1, v0, v1, t0, t1):
    """Aircraft-frame box spanned by e1 in [u0,u1], e2 in [v0,v1], and points c - a*t for t in [t0,t1]."""
    R = np.column_stack([e1, e2, -a])            # local (u, v, t) -> aircraft
    b = G.box(u0, u1, v0, v1, t0, t1)
    return b.transform(tuple(tuple(float(x) for x in R[i]) + (float(c[i]),) for i in range(3)))


OUT_MALE_HW = None if os.environ.get("C30_FF2_MALE", "1") == "0" else 0.87     # FINAL-F FF2 a (None = control: male x S 3.074)


def recut_key(kit, j, fit, mode="ruled"):
    """mode: ruled | scaled_entire (control) | no_refill (control) | backstop_filled (control)."""
    a, e1, e2 = F.frame(j["axis"])
    c = np.array(j["center"], float) * S
    t0, t1 = fit["t"][0] * S, fit["t"][1] * S
    vu0, vv0, vu1, vv1 = [x * S for x in fit["void"]]
    mu0, mv0, mu1, mv1 = [x * S for x in fit["male"]]
    gu0, gu1, gv0, gv1 = fit["gaps"]
    if mode == "scaled_entire":
        return dict(void=(vu0, vu1, vv0, vv1))
    male_cut = None
    if j["part"].startswith("Engine") and j["part"].endswith("_Out") and OUT_MALE_HW is not None:
        # C30 FINAL-F FF2 a: outboard engine male transverse width 1.74 ABSOLUTE (v +-0.87 about the scaled male centre); length x S.
        # The male flanks beyond |v - vc| > 0.87 are cut from the engine above t0 - 0.02 (the refill floor: the land level; the
        # 0.08-C29 pad-to-land gap keeps any remnant below the wing). The mortise follows the new male + 0.22/side (2.18 x 6.80).
        vc = (mv0 + mv1) / 2
        mv0, mv1 = vc - OUT_MALE_HW, vc + OUT_MALE_HW
        male_cut = G.union([rect_box(c, a, e1, e2, mu0 - 0.5, mu1 + 0.5, mv1, mv1 + 4.0, t0 - 0.02, t1 + 3.0),
                            rect_box(c, a, e1, e2, mu0 - 0.5, mu1 + 0.5, mv0 - 4.0, mv0, t0 - 0.02, t1 + 3.0)])
    refill = rect_box(c, a, e1, e2, vu0 - 0.01, vu1 + 0.01, vv0 - 0.01, vv1 + 0.01, t0 - 0.02, t1 + 0.02)
    # new void: scaled male + C29 ABSOLUTE per-side clearance; same depth (floor) as the scaled void, open outward
    floor_t = t1 if mode != "backstop_filled" else t1 - (t1 - t0) * 0.999
    newv = rect_box(c, a, e1, e2, mu0 - gu0, mu1 + gu1, mv0 - gv0, mv1 + gv1, t0 - 6.0, floor_t)
    hosts = kit[j["host"]]
    shell = rect_box(c, a, e1, e2, vu0 - 0.6, vu1 + 0.6, vv0 - 0.6, vv1 + 0.6, t0 + 0.3, t1 + 0.6) - refill
    if mode != "no_refill":
        best = max(hosts, key=lambda p: (p["m"] ^ shell).volume())
        best["m"] = best["m"] + refill
    for p in hosts:
        p["m"] = p["m"] - newv
    if male_cut is not None:
        for p in kit[j["part"]]:
            p["m"] = p["m"] - male_cut
    return dict(void=(mu0 - gu0, mu1 + gu1, mv0 - gv0, mv1 + gv1), male=(mu0, mu1, mv0, mv1))


def g3_measure(kit, j, fit):
    """Receiver - male per side on the final meshes at 3 depths (STL slabs)."""
    a, e1, e2 = F.frame(j["axis"])
    c = np.array(j["center"], float) * S
    host = to_tri(G.union([p["m"] for p in kit[j["host"]]]))
    part = to_tri(G.union([p["m"] for p in kit[j["part"]]]))
    t0, t1 = fit["tm"][0] * S, fit["tm"][1] * S
    out = []
    for f in (0.1, 0.5, 0.9):
        t = t0 + f * (t1 - t0)
        v = F.void_rect(host, c - a * t, a, r=12.0)
        v = v if v is not None and max(abs(x) for x in v) < 11.99 else None
        m = F.solid_rect(part, c - a * t, a)
        if v is None or m is None:
            out.append(None); continue
        out.append([None if fit["chamfer"] else round(m[0] - v[0], 4), round(v[2] - m[2], 4), round(m[1] - v[1], 4), round(v[3] - m[3], 4)])
    return out


def g3_ok(meas, gaps):
    return all(m is not None and all(x is None or abs(x - g) <= 0.01 for x, g in zip(m, gaps)) for m in meas)


# --------------------------------------------------------------------------- Z1/Z5 gear sockets + gear
# C31 D07 (defender W1 validation; conductor 10:35): the airframe host carries the C31 sockets (c31geo.socket_cut: main socket and
# shoulder 0.45 forward with the pivot, Z0 = table + h_p; the recessed nose collar/chamfer/shoulder/key), not the C30 ones. The C29
# key socket above the seat is refilled at the ORIGINAL station (as C30); the C30 void is no longer cut, so its stock stays solid.
# C31_SOCKETS=0 reproduces the run4a host (old-host control). Kit gear units become the C31 shipped units (final stop sets).
C31_SOCKETS = os.environ.get("C31_SOCKETS", "1" if abs(G.K - 1.0) > 1e-9 else "0") == "1"


def socket_cut_any(g):
    if C31_SOCKETS:
        import c31geo as C
        return C.socket_cut(g)
    return G.socket_cut(g)


def recut_gear(kit, g, mode="ruled"):
    void, old, refill = socket_cut_any(g)
    hosts = kit["Fuselage"]
    if mode != "no_refill":
        sh = G.box(*np.r_[np.array(refill.bounding_box()[:3]) - 0.6, np.array(refill.bounding_box()[3:]) + 0.6][[0, 3, 1, 4, 2, 5]]) - refill
        best = max(hosts, key=lambda p: (p["m"] ^ sh).volume())
        best["m"] = best["m"] + refill
    for p in hosts:
        p["m"] = p["m"] - void
    return void


def gear_units31():
    """C31 shipped gear in the aircraft frame at the table datum: truck31 + leg31 with the final stop sets (= c31p5 design legs),
    truck at pitch 0 with the pin at DW_FINAL (c31ghidb table pose), nose31 recessed."""
    import c31geo as C
    import c31gstop as GS
    units = {}
    for g in ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing"):
        fam = "wing" if "Wing" in g else "body"
        ss = C.final_stopset(fam)
        body, tyre, ti = C.truck31(fam, keep_parts=True, stopset=ss)
        leg, li = C.leg31(g, truck=C.truck31(fam, stopset=ss)[0], stopset=ss)
        st = (0.0, 0.0, GS.DW_FINAL[fam])
        pose = lambda m: m.translate(tuple(-x for x in st))            # th 0: p_L = p_T - st
        units[g] = dict(leg=C.place_unit(leg, g), truck=C.place_unit(pose(body - tyre), g), tyres=C.place_unit(pose(tyre), g),
                        info=dict(leg={k: v for k, v in li.items() if not hasattr(v, "volume")},
                                  truck={k: v for k, v in ti.items() if k != "stop_parts"}, fam=fam, c31=True, st=list(st)))
    n, tyre, ni = C.nose31()
    units["Gear_Nose"] = dict(leg=C.place_unit(n - tyre, "Gear_Nose"), tyres=C.place_unit(tyre, "Gear_Nose"),
                              info=dict(nose=ni, c31=True))
    return units


def gear_units():
    if C31_SOCKETS:
        return gear_units31()
    units = {}
    for g in ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing"):
        fam = "wing" if "Wing" in g else "body"
        t, tyre, ti = G.truck30(fam, bore=1.78, keep_parts=True)
        leg, li = G.leg30(g, eye="e400", oleo="thick", leaf="FB1-0.50" if fam == "wing" else "none")
        units[g] = dict(leg=G.place_unit(leg, g), truck=G.place_unit(t - tyre, g), tyres=G.place_unit(tyre, g),
                        info=dict(leg=li, truck=ti, fam=fam, oleo="thick", eye="e400"))
    n, tyre, ni = G.nose30(oleo="slim")
    units["Gear_Nose"] = dict(leg=G.place_unit(n - tyre, "Gear_Nose"), tyres=G.place_unit(tyre, "Gear_Nose"),
                              info=dict(nose=ni, oleo="slim"))
    return units


# --------------------------------------------------------------------------- Z2 split
def split(kit, x_cut=G.X_CUT):
    fore, aft = [], []
    for p in kit["Fuselage"]:
        bb = p["m"].bounding_box()
        f = p["m"] ^ G.box(min(bb[0], x_cut) - 1, x_cut, bb[1] - 1, bb[4] + 1, bb[2] - 1, bb[5] + 1)
        a = p["m"] ^ G.box(x_cut, max(bb[3], x_cut) + 1, bb[1] - 1, bb[4] + 1, bb[2] - 1, bb[5] + 1)
        if f.volume() > 1e-6:
            fore.append(dict(p, m=f))
        if a.volume() > 1e-6:
            aft.append(dict(p, m=a))
    return fore, aft


def fore_trim(fore):
    zmin = min(p["m"].bounding_box()[2] for p in fore)
    for p in fore:
        bb = p["m"].bounding_box()
        p["m"] = p["m"] - G.box(bb[0] - 1, bb[3] + 1, bb[1] - 1, bb[4] + 1, zmin - 1, zmin + G.FORE_TRIM)
    return zmin, min(p["m"].bounding_box()[2] for p in fore)


def face_section(parts, x, side):
    """Union outline of all parts on the plane x (just inside the given side)."""
    from shapely.ops import unary_union
    from shapely.geometry import Polygon
    polys = []
    xs = x - 1e-3 if side == "fore" else x + 1e-3
    for p in parts:
        s = to_tri(p["m"]).section(plane_origin=(xs, 0, 0), plane_normal=(1, 0, 0))
        if s is None:
            continue
        for ent in s.entities:
            q = s.vertices[ent.points][:, 1:]
            if len(q) >= 4:
                polys.append(Polygon(q).buffer(0))
    return unary_union(polys)


def g4(kit_fus, fore, aft, x_cut, geo, bulge=False):
    from shapely.geometry import Polygon
    Sf, Sa = face_section(fore, x_cut, "fore"), face_section(aft, x_cut, "aft")
    if bulge:                                             # control: 0.25 bulge over a 1 mm seam arc on the aft face
        b = Sa.exterior.coords[0] if hasattr(Sa, "exterior") else max(Sa.geoms, key=lambda g: g.area).exterior.coords[0]
        Sa = Sa.union(Polygon([(b[0] - 0.5, b[1]), (b[0] + 0.5, b[1]), (b[0], b[1] + 0.25 * (1 if b[1] >= 0 else -1))]).buffer(0.25))
    hd = Sf.boundary.hausdorff_distance(Sa.boundary)
    wt = all(to_tri(p["m"]).is_watertight for p in fore + aft)
    v0 = sum(p["m"].volume() for p in kit_fus)
    v1 = sum(p["m"].volume() for p in fore + aft)
    inv = abs(v1 - v0) / v0
    # overlap: fore and aft must not intersect
    ov = (G.union([p["m"] for p in fore]) ^ G.union([p["m"] for p in aft])).volume()
    gd = []
    for gr in geo["grooves"]:
        if not gr["group"].startswith("Fus"):
            continue
        P = np.array(gr["points"])[:, :3] * S
        gd.append((round(float(np.min(np.abs(P[:, 0] - x_cut))), 3), gr["feature"]))
    gmin = min(gd)
    return dict(hausdorff=round(hd, 4), watertight=wt, vol_err=round(inv, 6), overlap=round(ov, 5), groove_min=gmin,
                ok=hd <= 0.02 and wt and inv < 1e-4 and ov < 1e-3 and gmin[0] >= 3.0)


# --------------------------------------------------------------------------- FD1 fin trim (FINAL-D)
FIN_TRIM_DZ = 1.000
# C31 Z2 / FINAL F5: fin z-restore +0.75 at the tip (linear from 0 at z_root): the C30 squash scales with the model (1.00 x K)
# and C31_FIN_STRETCH (default 0.75 at K != 1, 0 = C30 bytes) is given back -> 0.50 at 1:160. Control: stretch 0 (K 120.08).
C31_FIN_STRETCH = float(os.environ.get("C31_FIN_STRETCH", "0.75" if abs(G.K - 1.0) > 1e-9 else "0"))
if abs(G.K - 1.0) > 1e-9 or C31_FIN_STRETCH:
    FIN_TRIM_DZ = 1.000 * G.K - C31_FIN_STRETCH


def fin_zroot(parts, table):
    """z_root = installed crown at the fin-root LE = median upper silhouette over x 44-52 m (as c30g2h: crown 9.1509 m -> 43.81)."""
    tm = trimesh.util.concatenate([to_tri(p["m"]) for p in parts])
    tri = tm.vertices[tm.faces]
    lo, hi, zt = tri[:, :, 0].min(1), tri[:, :, 0].max(1), tri[:, :, 2].max(1)
    ups = []
    for xm in np.arange(44.0, 52.01, 0.5):
        x = xm / (0.2 / G.K)    # C31: metres -> model mm at 1:(200/K)
        s = (lo <= x + 0.4) & (hi >= x - 0.4)
        ups.append(float(zt[s].max()))
    return float(np.median(ups)), tm


def zmap(v, zr, k):
    v = v.copy()
    up = v[:, 2] > zr
    v[up, 2] = zr + k * (v[up, 2] - zr)
    return v


def trim_parts(parts, zr, k, chop=None):
    out = []
    for p in parts:
        q = dict(p)
        if chop is not None:
            q["m"] = p["m"] - G.M.cube([2000, 2000, 200]).translate([-1000, -1000, chop])
        else:
            v, f = G.mesh_arrays(p["m"])
            q["m"] = G.from_arrays(zmap(v, zr, k), f)
        out.append(q)
    return out


def fin_geom(parts):
    tm = trimesh.util.concatenate([to_tri(p["m"]) for p in parts])
    top = float(tm.bounds[1][2])
    def chord(z):
        sec = tm.section([0, 0, 1], [0, 0, z])
        pts = sec.vertices[np.abs(sec.vertices[:, 1]) < 3.0]
        return float(pts[:, 0].min()), float(pts[:, 0].max())
    a, b = chord(top - 0.05)
    return tm, top, b - a, chord


def le_sweep(chord, z0, z1):
    (a0, _), (a1, _) = chord(z0), chord(z1)
    return math.degrees(math.atan2(a1 - a0, z1 - z0))


def hausdorff_below(t0, t1, zr):
    v0 = t0.vertices[t0.vertices[:, 2] <= zr + 1e-6]
    v1 = t1.vertices[t1.vertices[:, 2] <= zr + 1e-6]
    from scipy.spatial import cKDTree
    d1 = cKDTree(v1).query(v0)[0].max() if len(v0) else 0.0
    d2 = cKDTree(v0).query(v1)[0].max() if len(v1) else 0.0
    return float(max(d1, d2)), len(v0), len(v1)


def fin_trim(aft, table):
    zr, t0 = fin_zroot(aft, table)
    _, top0, tip0, ch0 = fin_geom(aft)
    h = top0 - zr
    k = (h - FIN_TRIM_DZ) / h
    new = trim_parts(aft, zr, k)
    t1, top1, tip1, ch1 = fin_geom(new)
    zlo = zr + 10.0
    sw0 = le_sweep(ch0, zlo, top0 - 2.0)
    sw1 = le_sweep(ch1, zr + k * (zlo - zr), top1 - 2.0 * k)
    hd, n0, n1 = hausdorff_below(t0, t1, zr)
    seam_mv = float(np.abs(t1.vertices[:, 2] - t0.vertices[:, 2]).max()) if len(t0.vertices) == len(t1.vertices) else None
    info = dict(z_root=round(zr, 4), fin_top_before=round(top0, 4), fin_top_after=round(top1, 4), h=round(h, 4), k=round(k, 6),
                tip_chord_before=round(tip0, 4), tip_chord_after=round(tip1, 4), le_sweep_before=round(sw0, 4),
                le_sweep_after=round(sw1, 4), le_sweep_change=round(sw1 - sw0, 4), hausdorff_below=hd, n_below=[n0, n1])
    gate("G-fin (ii) tip chord unchanged +-0.02", abs(tip1 - tip0) <= 0.02, f"{tip0:.4f} -> {tip1:.4f}")
    gate("G-fin (iii) LE sweep change <= 0.8 deg", abs(sw1 - sw0) <= 0.8, f"{sw0:.4f} -> {sw1:.4f} deg ({sw1 - sw0:+.4f})")
    gate("G-fin (iv) vertices at z <= z_root identical (Hausdorff <= 0.001)", hd <= 0.001, f"{hd:.6f} ({n0}/{n1} vertices, z_root {zr:.4f})")
    # controls
    chop = trim_parts(aft, zr, 1.0, chop=top0 - FIN_TRIM_DZ)
    _, topc, tipc, _ = fin_geom(chop)
    control("G-fin (ii) flat chop at the fin top -1.00", not abs(tipc - tip0) <= 0.02, f"tip chord {tip0:.4f} -> {tipc:.4f} (top {topc:.3f})")
    zr5 = zr - 5.0
    k5 = (top0 - zr5 - FIN_TRIM_DZ) / (top0 - zr5)
    t5 = trimesh.util.concatenate([to_tri(p["m"]) for p in trim_parts(aft, zr5, k5)])
    hd5, _, _ = hausdorff_below(t0, t5, zr)
    control("G-fin (iv) scale about z_root - 5", not hd5 <= 0.001, f"Hausdorff below z_root {hd5:.5f}")
    RES["fin_trim"] = info
    print("FD1 fin_trim", json.dumps(info), flush=True)
    return new, info


# --------------------------------------------------------------------------- C31 R11 / Z8 upper-fin chordwise ramp (C28)
# LE and TE move aft 0 -> +C31_FIN_RAMP at the fin top, linear in z above Z_S (installed 1:160 mm, AFTER the FD1 trim);
# Z_S = 90.81 = fin LE at ref2 row 175 (C30 ref2 camera, model x0.8; measured 175.17 @ 90.75, 174.44 @ 91.00 on run4a).
# Pure x-shear x' = x + A clip((z - Z_S)/(top - Z_S), 0, 1): heights, chord and the fin motif rows are unchanged (det J = 1,
# volume preserved); the same vertex map on every Fuselage_Aft colour body keeps the shared faces coincident.
# FINAL-J4 J4-1: the ramp is -0.80 (supersedes the C28/R11 +1.00): with build.py C31_FIN_DX 0.64 (+0.80 installed) the tip LE / TE
# return exactly to C30 x (fin-tip TE 441.644 = ACAP 231'10"; fin below Z_S +0.80 aft of C30). A negative A is admitted as is.
# Control: C31_FIN_RAMP 0 = the no-ramp kit (Z8 FF4d/ref2 controls).
C31_FIN_RAMP = float(os.environ.get("C31_FIN_RAMP", "-0.80" if abs(G.K - 1.0) > 1e-9 else "0"))
C31_FIN_RAMP_ZS = float(os.environ.get("C31_FIN_RAMP_ZS", "90.81"))


def xramp(v, zs, top, a):
    v = v.copy()
    t = np.clip((v[:, 2] - zs) / (top - zs), 0.0, 1.0)
    v[:, 0] += a * t
    return v


def split_at_z(v, f, z0, eps=1e-5):
    """insert a vertex on every edge that crosses the plane z = z0 (one shared vertex per edge, so the mesh stays manifold)
    and re-triangulate the crossing triangles, so a piecewise-linear vertex map with a kink at z0 is exact on the surface
    (a triangle spanning z0 would otherwise interpolate the map across the kink: run56kit mid-LE +0.614 instead of +0.500)."""
    v = np.asarray(v, float); f = np.asarray(f, np.int64)
    s = np.sign(np.where(np.abs(v[:, 2] - z0) < eps, 0.0, v[:, 2] - z0))
    new_v, key = [], {}

    def mid(i, j):
        k = (min(i, j), max(i, j))
        if k not in key:
            t = (z0 - v[i, 2]) / (v[j, 2] - v[i, 2])
            new_v.append(v[i] + t * (v[j] - v[i])); key[k] = len(v) + len(new_v) - 1
        return key[k]

    sf = s[f]
    cross = ((sf[:, 0] * sf[:, 1] < 0) | (sf[:, 1] * sf[:, 2] < 0) | (sf[:, 2] * sf[:, 0] < 0))
    out = [f[~cross]]
    add = []
    for tri in f[cross]:
        a, b, c = (int(x) for x in tri)
        for _ in range(3):                                  # rotate so that the lone vertex (or the on-plane vertex) is first
            sa, sb, sc = s[a], s[b], s[c]
            if sa == 0 and sb * sc < 0:                     # one vertex on the plane: 2 triangles
                m = mid(b, c); add += [(a, b, m), (a, m, c)]; break
            if sa != 0 and sb * sa < 0 and sc * sa < 0:     # lone vertex a: 3 triangles
                mab, mca = mid(a, b), mid(c, a); add += [(a, mab, mca), (mab, b, c), (mab, c, mca)]; break
            a, b, c = b, c, a
        else:
            raise RuntimeError("split_at_z: unclassified triangle")
    if add:
        out.append(np.array(add, np.int64))
    vv = np.vstack([v, np.array(new_v)]) if new_v else v
    return vv, np.vstack(out)


def surf_hausdorff_below(t0, t1, zs):
    """two-sided vertex-to-SURFACE Hausdorff over the vertices at z <= zs (the z_s split inserts new vertices on old edges, so a
    vertex-set Hausdorff would read the inserted vertices as moved)."""
    from trimesh.proximity import ProximityQuery
    v0 = t0.vertices[t0.vertices[:, 2] <= zs + 1e-6]
    v1 = t1.vertices[t1.vertices[:, 2] <= zs + 1e-6]
    d1 = float(np.abs(ProximityQuery(t0).on_surface(v1)[1]).max()) if len(v1) else 0.0
    d2 = float(np.abs(ProximityQuery(t1).on_surface(v0)[1]).max()) if len(v0) else 0.0
    return max(d1, d2), len(v0), len(v1)


def ramp_parts(parts, zs, top, a, split=True):
    out = []
    for p in parts:
        q = dict(p)
        v, f = G.mesh_arrays(p["m"])
        if split:
            v, f = split_at_z(v, f, zs)
        q["m"] = G.from_arrays(xramp(v, zs, top, a), f)
        out.append(q)
    return out


def fin_ramp(aft, a=None, zs=None):
    a = C31_FIN_RAMP if a is None else a
    zs = C31_FIN_RAMP_ZS if zs is None else zs
    if not a:
        RES["fin_ramp"] = dict(ramp=0.0)
        print("C31 fin_ramp none (C31_FIN_RAMP 0)", flush=True)
        return aft, RES["fin_ramp"]
    t0, top0, tip0, ch0 = fin_geom(aft)
    new = ramp_parts(aft, zs, top0, a)
    t1, top1, tip1, ch1 = fin_geom(new)
    (le0, te0), (le1, te1) = ch0(top0 - 0.05), ch1(top1 - 0.05)
    zm = 0.5 * (zs + top0)
    (lm0, tm0), (lm1, tm1) = ch0(zm), ch1(zm)
    hd, n0, n1 = surf_hausdorff_below(t0, t1, zs)
    v0 = sum(p["m"].volume() for p in aft); v1 = sum(p["m"].volume() for p in new)
    wt = all(to_tri(p["m"]).is_watertight for p in new)
    info = dict(ramp=a, z_s=zs, top=round(top1, 4), tip_le_shift=round(le1 - le0, 4), tip_te_shift=round(te1 - te0, 4),
                mid_le_shift=round(lm1 - lm0, 4), mid_te_shift=round(tm1 - tm0, 4), tip_chord=[round(tip0, 4), round(tip1, 4)],
                hausdorff_below=hd, vol=[round(v0, 4), round(v1, 4)], watertight=wt)
    sh = (top0 - 0.05 - zs) / (top0 - zs) * a
    gate(f"G-ramp (i) tip LE and TE shift = {a:+.2f} x (h-0.05)/h = {sh:.4f} +-0.02",
         abs(le1 - le0 - sh) <= 0.02 and abs(te1 - te0 - sh) <= 0.02, f"LE {le1 - le0:+.4f} TE {te1 - te0:+.4f}")
    gate("G-ramp (ii) mid-height (z_s + top)/2 shift = ramp/2 +-0.02 (linear ramp)",
         abs(lm1 - lm0 - a / 2) <= 0.02 and abs(tm1 - tm0 - a / 2) <= 0.02, f"LE {lm1 - lm0:+.4f} TE {tm1 - tm0:+.4f}")
    gate("G-ramp (iii) tip chord and fin top unchanged +-0.02 / +-0.001", abs(tip1 - tip0) <= 0.02 and abs(top1 - top0) <= 0.001,
         f"chord {tip0:.4f} -> {tip1:.4f}, top {top0:.4f} -> {top1:.4f}")
    gate("G-ramp (iv) surface at z <= z_s unchanged (vertex-to-surface Hausdorff <= 0.001)", hd <= 0.001, f"{hd:.6f} ({n0}/{n1} vertices, z_s {zs})")
    gate("G-ramp (v) volume preserved (x-shear, det J = 1) <= 0.05 mm3 and every Fuselage_Aft body watertight", abs(v1 - v0) <= 0.05 and wt,
         f"{v0:.4f} -> {v1:.4f}, watertight {wt}")
    # controls: ramp started 5 mm low must break (iv); a pure translation of the fin (no ramp) must break (ii)
    t5 = trimesh.util.concatenate([to_tri(p["m"]) for p in ramp_parts(aft, zs - 5.0, top0, a)])
    hd5, _, _ = surf_hausdorff_below(t0, t5, zs)
    control("G-ramp (iv) ramp started at z_s - 5", not hd5 <= 0.001, f"Hausdorff below z_s {hd5:.5f}")
    _, _, _, chn = fin_geom(ramp_parts(aft, zs, top0, a, split=False))
    (ln_, _) = chn(zm)
    control("G-ramp (ii) unsplit vertex map (triangles spanning z_s interpolate the kink)", not abs(ln_ - lm0 - a / 2) <= 0.02,
            f"mid LE shift {ln_ - lm0:+.4f}")
    def _step(p):
        v, f = G.mesh_arrays(p["m"]); v = v.copy(); v[v[:, 2] > zs, 0] += a
        return dict(p, m=G.from_arrays(v, f))
    tr = [_step(p) for p in aft]
    _, _, _, cht = fin_geom(tr)
    (lt, tt) = cht(zm)
    control("G-ramp (ii) step translation of the fin above z_s (not a ramp)", not abs(lt - lm0 - a / 2) <= 0.02,
            f"mid LE shift {lt - lm0:+.4f}")
    RES["fin_ramp"] = info
    print("C31 fin_ramp", json.dumps(info), flush=True)
    return new, info


# --------------------------------------------------------------------------- main
def main():
    base, out = Path(sys.argv[1]), Path(sys.argv[2])
    (out / "stl" / "mod").mkdir(parents=True, exist_ok=True)
    geo, kit = load_kit(base)

    # ---- G2
    r = g2(kit, "C30"); RES["G2_meas"] = r
    _K = G.K   # C31: targets x K (1:160 = 441.625 / 372.75 / 120.81); tolerances absolute; C31 binding scale gate is c31case G-SC
    gate(f"G2 scale (INPUT kit, before the FD1 fin trim; post-trim fin height is gated by c30g2h) L {353.30*_K:.3f}+-0.15, span {298.20*_K:.3f}+-0.15, fin (table plane -> fin top) {96.65*_K:.3f}+-0.30",
         abs(r["L"] - 353.30 * _K) <= 0.15 and abs(r["span"] - 298.20 * _K) <= 0.15 and abs(r["fin"] - 96.65 * _K) <= 0.30,
         f"L {r['L']} span {r['span']} fin {r['fin']} (fin top z {r['fin_top']}, table z {r['table']})")
    _, k250 = load_kit(base, k=282.64 / 200.0)
    rc = g2(k250, "1:250")
    control("G2 1:250 kit", not (abs(rc["L"] - 353.30 * _K) <= 0.15), f"L {rc['L']} span {rc['span']}")
    del k250

    # ---- Z1 recut: wing + engine keys (C29 per-side absolute clearance)
    fits = {}
    for j in geo["joints"]:
        if j["part"].startswith(("Wing", "Engine")):
            fits[j["part"]] = measure_c29_fit(base, geo, j)
    RES["c29_fits"] = fits
    import copy
    ctl_src = {}
    for j in geo["joints"]:
        if j["part"].startswith(("Wing", "Engine")):
            if j["part"] == "Wing_L":
                ctl_src = {k: [dict(p) for p in kit[k]] for k in (j["host"], j["part"])}
            recut_key(kit, j, fits[j["part"]])
    for g in G.UNITS:
        recut_gear(kit, g)

    # ---- G3 on the recut kit, three controls on Wing_L
    jw = next(j for j in geo["joints"] if j["part"] == "Wing_L")
    allok, det = True, []
    for j in geo["joints"]:
        if j["part"].startswith(("Wing", "Engine")):
            m = g3_measure(kit, j, fits[j["part"]])
            ok = g3_ok(m, fits[j["part"]]["gaps"]); allok &= ok
            det.append(f"{j['part']} {fits[j['part']]['gaps']} -> {m}")
    gate("G3 receiver - male per side = C29 absolute CAD +-0.01 at 3 depths (wing + engine keys)", allok, "; ".join(det))
    for mode in ("scaled_entire", "no_refill", "backstop_filled"):
        kc = {k: [dict(p) for p in v] for k, v in ctl_src.items()}
        if mode == "scaled_entire":
            pass                                   # C29 x s, no recut
        else:
            recut_key(kc, jw, fits["Wing_L"], mode=mode)
        m = g3_measure(kc, jw, fits["Wing_L"])
        control(f"G3 {mode} (Wing_L)", not g3_ok(m, fits["Wing_L"]["gaps"]), f"{m}")
    # gear sockets: absolute key + 0.22/side from socket_cut (checked by assembly G7 fits); record
    RES["gear_socket_fit"] = G.KEY_FIT

    # ---- Z2 split + trim
    fus = kit.pop("Fuselage")
    fore, aft = split(dict(Fuselage=fus))
    z0, z1 = fore_trim(fore)
    RES["fore_trim"] = dict(z_before=round(z0, 5), z_after=round(z1, 5))
    r4 = g4(fus, fore, aft, G.X_CUT, geo)
    gate("G4 split: faces planar, section Hausdorff <= 0.02, watertight, inventory, no overlap, groove >= 3.0", r4["ok"],
         json.dumps(r4))
    f2, a2 = split(dict(Fuselage=fus), x_cut=124.0 * S)
    c1 = g4(fus, f2, a2, 124.0 * S, geo)
    control("G4 cut at X124 (cargo notch)", not c1["ok"], f"groove_min {c1['groove_min']}")
    c2 = g4(fus, fore, aft[:-1], G.X_CUT, geo)
    control("G4 one colour body removed", not c2["ok"], f"vol_err {c2['vol_err']}")
    c3 = g4(fus, fore, aft, G.X_CUT, geo, bulge=True)
    control("G4 0.25 bulge over a 1 mm seam arc", not c3["ok"], f"hausdorff {c3['hausdorff']}")

    # ---- Z3 J1
    J2 = os.environ.get("C30_JOINT", "J1") == "J2"
    keel_f = min(p["m"].bounding_box()[2] for p in fore)
    keel_a = min(p["m"].bounding_box()[2] for p in aft)
    if J2:
        # Part Z fallback J2 (J1 failed kit G5 on two builder trials, v3 + v4): two house pockets, separate L9 joiner (P4)
        pf, pa = G.j2_pocket(side=-1), G.j2_pocket(side=1)
        for p in fore:
            p["m"] = p["m"] - pf
        for p in aft:
            p["m"] = p["m"] - pa
    else:
        shell = max(fore, key=lambda p: p["m"].volume())
        # the key root runs 0.05 inside the seam face: add it only outside the other fore bodies (no overlapping volumes; run1 bug)
        shell["m"] = shell["m"] + (G.key_male() - G.union([p["m"] for p in fore if p is not shell]))
        rv = G.receiver_void(vent_to_z=keel_a)
        for p in aft:
            p["m"] = p["m"] - rv
    # ---- FD1 fin trim (FINAL-D): every Fuselage_Aft_* colour solid, before the modifiers / P2 export
    aft, _ = fin_trim(aft, G.TABLE_Z)
    aft, _ = fin_ramp(aft)                 # C31 R11 / Z8 chordwise ramp, after the height trim (C28)
    fore_u = G.union([p["m"] for p in fore]); aft_u = G.union([p["m"] for p in aft])
    if J2:
        mods = dict(male_mod=G.j2_sleeve(keel_z=keel_f + 0.8, side=-1) ^ fore_u, sleeve_mod=G.j2_sleeve(keel_z=keel_a + 0.8, side=1) ^ aft_u)
        stock = (mods["male_mod"].volume() + mods["sleeve_mod"].volume()) * 1.24e-3
        RES["J2"] = dict(keel_fore=keel_f, keel_aft=keel_a, joiner_vol=round(G.j2_joiner().volume(), 2), pocket=[14.0, 15.04, G.J2_DEPTH],
                         joiner=[G.J2_W, G.J2_H, G.J2_LEN], mod_mass_g_upper=round(stock, 2))
        kit["Joiner"] = [dict(stl=None, slot=1, feature="Joiner", m=G.j2_joiner())]
    else:
        mods = dict(male_mod=G.male_mod(keel_z=keel_f + 0.8) ^ fore_u, sleeve_mod=G.sleeve_mod(keel_z=keel_a + 0.8) ^ aft_u,
                    enforcer=G.key_enforcer(bed_z=keel_f - 1.0))
        stock = (mods["male_mod"].volume() + mods["sleeve_mod"].volume()) * 1.24e-3
        RES["J1"] = dict(keel_fore=keel_f, keel_aft=keel_a, male_vol=round(G.key_male().volume(), 2), mod_mass_g_upper=round(stock, 2))
    kit["Fuselage_Fore"], kit["Fuselage_Aft"] = fore, aft

    # ---- Z5 gear
    for g in list(kit):
        if g.startswith("Gear_"):
            kit.pop(g)
    units = gear_units()
    for g, u in units.items():
        kit[g] = [dict(stl=None, slot=1, feature="Leg", m=u["leg"])]
        if "truck" in u:
            kit[g].append(dict(stl=None, slot=1, feature="Truck", m=u["truck"]))
        kit[g].append(dict(stl=None, slot=4, feature="Tyres", m=u["tyres"]))
    RES["gear"] = {g: u["info"] for g, u in units.items()}

    # ---- export
    names = {1: "Porcelain", 2: "Evergreen", 3: "Alloy", 4: "Blue black"}
    parts = {}
    for grp, ps in kit.items():
        parts[grp] = []
        for i, p in enumerate(ps, 1):
            fn = f"{grp}_{i}_{names[p['slot']]}.stl"
            v, f = G.mesh_arrays(p["m"])
            trimesh.Trimesh(v, f, process=False).export(out / "stl" / fn)
            parts[grp].append(dict(stl=fn, slot=p["slot"], feature=p["feature"], volume_mm3=round(p["m"].volume(), 4)))
    for k, m in mods.items():
        v, f = G.mesh_arrays(m)
        trimesh.Trimesh(v, f, process=False).export(out / "stl" / "mod" / f"{k}.stl")
    g2_ = dict(geo)
    g2_.update(parts=parts, scale=S, x_cut=G.X_CUT, c30=dict(RES))
    (out / "geometry.json").write_text(json.dumps(g2_, indent=1, default=str))
    (out / "kit_gates.json").write_text(json.dumps(dict(results=RES, lines=LINES), indent=1, default=str))
    print("KIT A done", {g: len(p) for g, p in parts.items()})


if __name__ == "__main__":
    main()
