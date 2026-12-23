"""N7 G-STAND gear rows: every gear unit to the stand neck/base >= 0.50 static and through the insertion sweep
along the socket axis >= 0.15 (exact sweep minimum, zero swept volume), with negative controls; world bogie angles.

usage: n7_stand_gear.py UNITS_DIR [--stand R/n7/r1/stand/d5.json] [--glob '*-stand.npz'] [--units-json FILE] [--out FILE.json]
Units: npz meshes (v, f) in the new (x K) aircraft body frame, one file per unit (BR-stand.npz, BL-stand.npz,
WR-stand.npz, WL-stand.npz, N-stand.npz). A table-set unit (`*-table.npz`, same folder) is only posed on the stand to
report its world bogie angle for A1 (control (b): the table set on the stand must fail A1 in the A1 gate).
The display matrix is the json's "D" (A2: D5), falling back to "D8" (R1 files). Bogie angles come from the axle centres in
units.json (UNITS_DIR/../units.json by default) transformed by the display matrix; front-low = front (-X) axle lower, +.
A1-world (A2): WLG front-low +14.0 +- 0.5, BLG +5.0 +- 0.5 at D5; the D8 and D15 matrices, a common trim 14.5, the trim
sign reversed and the table set on the stand are controls that must fail it.
Exit 0 only if every gate passes and every control fails as it must.
"""
import sys, json, argparse, math
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).parent)]
import n7_stand as N
from n7_stand import md, arr, align, box, head_part, sweep_gap, sweep, gate, control, say, FAILS, S, K, pitch
from scipy.spatial import cKDTree
import shapely as sh

STATIC, SWEEP = N.STATIC, N.SWEEP
A1_EXPECT, A1_TOL = {"W": 14.0, "B": 5.0}, 0.5          # A2 section 3: world front-low at pitch 5.00
TRIM_RULED = {"W": 19.0, "B": 10.0}


def front_low(axles, M):
    """world front-low [deg] of a bogie from its body-frame axle centres: + when the front (-X) axle is lower"""
    a = np.asarray(axles, float).reshape(-1, 3)
    if len(a) < 2:
        return None
    f, b = a[a[:, 0].argmin()], a[a[:, 0].argmax()]
    w = (np.asarray(M)@np.c_[np.vstack([f, b]), np.ones(2)].T).T[:, :3]
    return float(np.degrees(np.arctan2(w[1, 2]-w[0, 2], w[1, 0]-w[0, 0])))


def retrim(axles, P, dtrim):
    """axle centres rotated about the pivot P (about +Y) so that the body front-low trim grows by dtrim degrees"""
    a = np.asarray(axles, float).reshape(-1, 3); t = math.radians(-dtrim)
    Ry = np.array([[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    return (a-np.asarray(P))@Ry.T+np.asarray(P)


def a1_world(info, M, override=None):
    """per main unit: (front-low world, expected, ok)"""
    out = {}
    for k, u in info.items():
        if k[0] not in A1_EXPECT or "axles" not in u:
            continue
        ax = override(k, u) if override else u["axles"]
        fl = front_low(ax, M)
        if fl is None:
            continue
        out[k] = (fl, A1_EXPECT[k[0]], abs(fl-A1_EXPECT[k[0]]) <= A1_TOL)
    return out


def bogie_angle(m, z=None):
    """world bogie pitch [deg, + = forward (-X) end up]: from npz 'axles' (axle centres) if present, else tyre bottoms
    (lowest vertex fore and aft of the unit's mid x)."""
    if z is not None and "axles" in z.files:
        a = np.asarray(z["axles"], float).reshape(-1, 3)
        c = a if a.shape[0] >= 2 else None
        if c is not None:
            return float(np.degrees(np.arctan2(c[c[:, 0].argmin(), 2]-c[c[:, 0].argmax(), 2], np.ptp(c[:, 0])))), "axles"
    v, _ = arr(m); xm = (v[:, 0].min()+v[:, 0].max())/2
    fw, aft = v[v[:, 0] < xm], v[v[:, 0] >= xm]
    pf, pa = fw[fw[:, 2].argmin()], aft[aft[:, 2].argmin()]
    return float(np.degrees(np.arctan2(pf[2]-pa[2], pa[0]-pf[0]))), "tyre bottoms"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("units"); ap.add_argument("--stand", default=str(N.R/"n7/r1/stand/d5.json"))
    ap.add_argument("--glob", default="*-stand.npz"); ap.add_argument("--out", default=None)
    ap.add_argument("--units-json", default=None)
    a = ap.parse_args()
    d8 = json.loads(Path(a.stand).read_text())
    D8 = np.asarray(d8["D"] if "D" in d8 else d8["D8"]); lab = d8.get("label", "D8")
    Q, shoulder = np.asarray(d8["Q"]), float(d8["shoulder_z_head"])
    D15 = np.asarray(d8["D15"]); Dc8 = np.asarray(d8["D8_control"]) if "D8_control" in d8 else None
    uj = Path(a.units_json) if a.units_json else Path(a.units).parent/"units.json"
    info = json.loads(uj.read_text()) if uj.exists() else {}
    say("INPUT stand %s (%s, pitch %.4f deg), units %s glob %s, units.json %s (%d entries)"
        % (a.stand, lab, pitch(D8), a.units, a.glob, uj if info else "absent", len(info)))
    stz = np.load(d8["stand_npz"]); st = md.Manifold(md.Mesh64(np.ascontiguousarray(stz["v"], float), np.ascontiguousarray(stz["f"], "u8")))
    axis = Q[:3, :3]@np.r_[0, 0, 1.]; d = -18*K*axis
    neck = head_part(st, Q, shoulder)
    units = sorted(Path(a.units).glob(a.glob))
    if not units:
        say("GATE G-STAND gear: no units matching %s in %s -> FAIL" % (a.glob, a.units)); sys.exit(2)
    rows, meshes = {}, {}
    for p in units:
        z = np.load(p); m = align(S.load(p), D8); meshes[p.stem] = m
        gs = neck.min_gap(m, 10.)
        tr = sweep(st, m, d); sw = max(tr[k] for k in ("full_swept_intersection_mm3", "max_seated_mm3", "end_mm3"))
        mg = sweep_gap(st, m, d)[0]
        u = info.get(p.stem, {})
        fl = front_low(u["axles"], D8) if "axles" in u else None
        if fl is None:
            ang, how = bogie_angle(m, z); fl = -ang
            how = how if len(u.get("axles", [])) != 1 else "single axle: n/a"
        else:
            how = "units.json axle centres"
        rows[p.stem] = dict(static=gs, sweep_min=mg, swept_mm3=sw, world_front_low_deg=fl, angle_from=how,
                            body_trim=front_low(u["axles"], np.eye(4)) if "axles" in u else None)
        gate("G-STAND gear %s" % p.stem, gs >= STATIC and mg >= SWEEP and sw <= 1e-7,
             "to neck/base static %s (>= %.2f), insertion sweep along %s min %s (>= %.2f), swept %.2e mm3"
             % ("%.3f" % gs if gs < 10 else ">= 10 (cap)", STATIC, np.round(axis, 5).tolist(), "%.3f" % mg if mg < .6 else ">= 0.60 (cap)", SWEEP, sw))
    # control (a): the neck grown 0.10 into the nearest BLG unit must fail the static gate
    blg = [k for k in rows if k.upper().startswith("B")] or list(rows)
    wn = min(blg, key=lambda k: rows[k]["static"]); wm = meshes[wn]; wg = neck.min_gap(wm, 10.)
    # vertex-to-vertex direction is only approximate at a 4 mm gap: re-aim from the moved neck until it is 0.10 inside the unit
    vv, _ = arr(wm); tree = cKDTree(vv); pushed, tot, g_, pv, steps = neck, np.zeros(3), wg, 0., 0
    while wg < 10. and steps < 12 and pv <= 1e-6:
        nv, _ = arr(pushed); dd, ii = tree.query(nv, k=1); j = int(dd.argmin())
        dirv = vv[ii[j]]-nv[j]; dirv /= np.linalg.norm(dirv); step = dirv*(g_+.10)
        pushed = pushed.translate(tuple(step)); tot += step; steps += 1
        pv = (pushed ^ wm).volume(); g_ = pushed.min_gap(wm, 1.)
    pg = g_
    control("G-STAND gear (neck grown 0.10 into the nearest BLG unit %s)" % wn, pv > 1e-6 or pg < STATIC,
            "gap %.3f -> neck moved %.3f in %d re-aimed step(s), last step = remaining gap + 0.10: overlap %.4f mm3, gap %.3f"
            % (wg, np.linalg.norm(tot), steps, pv, pg))
    # control (c): a 0.03 obstruction in the insertion path, carried by the nearest BLG unit, must fail the sweep gate
    Qi = np.linalg.inv(Q); sth = align(st, Qi); ztop = shoulder-2.0
    xenv = min(sh.Polygon(sth.slice(zz).to_polygons()[0]).intersection(sh.box(-1e3, -.25, 1e3, .25)).bounds[0]
               for zz in np.arange(ztop+.05, shoulder+5, .05) if len(sth.slice(zz).to_polygons()))
    ob = align(box((xenv-.47, -.25, ztop-.5), (xenv+.03, .25, ztop)), Q); host = wm+ob
    tr = sweep(st, host, d); sw = max(tr[k] for k in ("full_swept_intersection_mm3", "max_seated_mm3", "end_mm3"))
    mg = sweep_gap(st, host, d)[0]
    control("G-STAND gear sweep (0.03 obstruction in the insertion path on %s)" % wn, sw > 1e-7 or mg < SWEEP,
            "box 0.50 x 0.50 x 0.50, 0.03 inside the swept envelope (x_env %.3f head frame), static gap %.3f: swept %.2e mm3, min %.3f"
            % (xenv, st.min_gap(ob, 3.), sw, mg))
    # world bogie angles (A1 input) at the display matrix and the controls
    for k, r in rows.items():
        say("WORLD %s %s front-low %s (%s), body trim %s" % (lab, k, "%+.2f deg" % r["world_front_low_deg"] if "axle" in r["angle_from"] and "n/a" not in r["angle_from"] else "n/a",
            r["angle_from"], "%.2f" % r["body_trim"] if r["body_trim"] is not None else "n/a"))
    stand_info = {k: v for k, v in info.items() if k.endswith("-stand")}
    res = a1_world(stand_info, D8)
    ok = len(res) == 4 and all(v[2] for v in res.values())
    gate("G-STAND A1-world (%s, stand mains, from transformed axle centres)" % lab, ok,
         "; ".join("%s %+.2f (exp %+.1f +- %.1f)" % (k, v[0], v[1], A1_TOL) for k, v in sorted(res.items())) or "no axles")
    ctl = {}

    def a1_control(name, M, override=None, which=stand_info):
        r = a1_world(which, M, override)
        failed = (not r) or not all(v[2] for v in r.values())
        control("G-STAND A1-world (%s)" % name, failed, "; ".join("%s %+.2f" % (k, v[0]) for k, v in sorted(r.items())))
        ctl[name] = {k: v[0] for k, v in r.items()}
    if Dc8 is not None:
        a1_control("e: D8 matrix", Dc8)
    a1_control("e: D15 matrix", D15)
    a1_control("b: common trim 14.5 on both mains", D8, lambda k, u: retrim(u["axles"], u["P"], 14.5-TRIM_RULED[k[0]]))
    a1_control("c: trim sign reversed", D8, lambda k, u: retrim(u["axles"], u["P"], -2*TRIM_RULED[k[0]]))
    tab_info = {k: v for k, v in info.items() if k.endswith("-table")}
    if tab_info:
        a1_control("A1(b) / G-STAND (b): table set on the %s stand" % lab, D8, which=tab_info)
    tab = {}
    for p in sorted(Path(a.units).glob("*-table.npz")):
        u = info.get(p.stem, {})
        if "axles" in u and len(u["axles"]) >= 2:
            tab[p.stem] = dict(world_front_low_deg=front_low(u["axles"], D8), angle_from="units.json axle centres")
        else:
            z = np.load(p); m = align(S.load(p), D8); ang, how = bogie_angle(m, z); tab[p.stem] = dict(world_front_low_deg=-ang, angle_from=how)
        say("A1-INPUT table set %s posed on the %s stand: world front-low %+.2f deg (%s) - A1 must FAIL this" % (p.stem, lab, tab[p.stem]["world_front_low_deg"], tab[p.stem]["angle_from"]))
    if a.out:
        Path(a.out).write_text(json.dumps(dict(stand=a.stand, label=lab, units_json=str(uj), units=rows, a1_world={k: v[0] for k, v in res.items()},
                                               a1_controls=ctl, table_on_stand=tab, fails=FAILS, log=N.log), indent=1, default=float))
    say("GATE G-STAND gear rows %s%s" % ("PASS" if not FAILS else "FAIL", "" if not FAILS else " " + str(FAILS)))
    sys.exit(0 if not FAILS else 1)


if __name__ == "__main__":
    main()
