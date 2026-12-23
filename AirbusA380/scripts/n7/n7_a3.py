#!/usr/bin/env python3
"""N7 gate A3 MATCHED VIEW (ruling N7 R6): critic's P1 DLT camera.

usage: n7_a3.py UNITS_DIR OUT_DIR [--n6parts DIR] [--n6legs DIR] [--air DIR] [--photo airborne-c.jpg]

Camera: the critic's P1 (photo_c = airborne-c.jpg, A6-EDA, 1200x810) is the
linear, un-normalised 11-parameter DLT on the 14 photo_c fit landmarks of
data/gear_reference.json, scaled from the old 200-mm frame to 1:250 by
S = 4.000 / (200 / 72.73).  That reproduces the critic's numbers (RMS 1.33 px,
holdouts 1.79 / 1.89 px, centre (-87.5, -857.9, -111.4) mm); the script asserts
it.  The scaled landmarks coincide with the N7 airframe (RD1, VT), so the DLT
frame IS the N7 body frame (+X aft, +Y stbd, +Z up, z 0 = table ground).
The photo is in flight: model body-frame geometry is projected; the stand
pitch does not enter.

Photo values: port outboard hub centres in reference.json
(unloaded_trucks_photo_estimate, the critic's measured hubs) -> projected
bogie angles above image horizontal toward the aft axle.  Exposed piston:
critic 2.2 (lg-p10 WLG 2.87, lg-p11 BLG 2.80-4.50) along the axis; the model's
projected segment is converted to mm by DLT back-projection onto the strut's
constant-y plane (the critic's 1:250 DLT grid), tyre-scale cross-check.
"""
import argparse, json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
S = 4.0 / (200 / 72.73)
CRITIC = dict(rms=1.33, hold=(1.79, 1.89), centre=(-87.5, -857.9, -111.4))
TOL_ANG, TOL_PIST = 2.0, 0.30
PIST = dict(W=(2.87, 2.87), B=(2.80, 4.50))
RP = dict(W=0.475, B=0.60)          # piston radius (R3)
RG = dict(W=0.95, B=1.125)          # gland collar radius (R3)
STRUT_Y = dict(W=24.912, B=10.528)
TYRE_D, TYRE_W = 5.60, 2.12


def dlt(X, U):
    A = []
    for (x, y, z), (u, v) in zip(X, U):
        A.append([x, y, z, 1, 0, 0, 0, 0, -u * x, -u * y, -u * z, -u])
        A.append([0, 0, 0, 0, x, y, z, 1, -v * x, -v * y, -v * z, -v])
    P = np.linalg.svd(np.array(A))[2][-1].reshape(3, 4)
    return P / P[2, 3]


def proj(P, X):
    X = np.atleast_2d(np.asarray(X, float))
    h = np.c_[X, np.ones(len(X))] @ P.T
    if np.any(h[:, 2] <= 0):
        raise ValueError("point behind camera")
    return h[:, :2] / h[:, 2:]


def unproj_y(P, uv, y):
    """Ray through pixel uv intersected with the plane Y = y -> (x, y, z)."""
    out = []
    for u, v in np.atleast_2d(uv):
        # rows: u*P3 - P1 = 0, v*P3 - P2 = 0 with Y fixed
        M = np.array([u * P[2] - P[0], v * P[2] - P[1]])
        A = M[:, [0, 2]]
        b = -(M[:, 1] * y + M[:, 3])
        x, z = np.linalg.solve(A, b)
        out.append([x, y, z])
    return np.array(out)


def camera(ref):
    pc = ref["photo_c"]
    X = np.array([r[1] for r in pc["fit"]], float) * S
    U = np.array([r[2] for r in pc["fit"]], float)
    HX = np.array([r[1] for r in pc["holdout"]], float) * S
    HU = np.array([r[2] for r in pc["holdout"]], float)
    P = dlt(X, U)
    e = np.linalg.norm(proj(P, X) - U, axis=1)
    h = np.linalg.norm(proj(P, HX) - HU, axis=1)
    C = -np.linalg.inv(P[:, :3]) @ P[:, 3]
    rms = float(np.sqrt(np.mean(e ** 2)))
    ok = (abs(rms - CRITIC["rms"]) <= .01 and np.all(abs(h - CRITIC["hold"]) <= .01)
          and np.linalg.norm(C - CRITIC["centre"]) <= .2)
    return P, dict(rms_px=rms, holdout_px=h.tolist(), centre_mm=C.tolist(), n_fit=len(X),
                   per_point_px=dict(zip([r[0] for r in pc["fit"]], np.round(e, 3).tolist())),
                   reproduces_critic=bool(ok), landmarks_1250=dict(zip([r[0] for r in pc["fit"]], X.tolist())))


def load(p):
    d = np.load(p)
    return d["v"].astype(float), d["f"].astype(np.int64)


def wheel_centres(v, side, ycut=None):
    """Outboard tyre slab of a port (side=-1) or stbd (+1) bogie -> per-axle wheel centres.
    The x-z bbox of a solid of revolution about Y is centred on its axle for any pitch."""
    yo = v[:, 1].min() if side < 0 else v[:, 1].max()
    sl = v[np.abs(v[:, 1] - yo) <= TYRE_W - .05]
    order = np.argsort(sl[:, 0]); xs = sl[order, 0]
    cuts = np.where(np.diff(xs) > .30)[0]
    groups = np.split(sl[order], cuts + 1)
    cs = []
    for g in groups:
        if len(g) < 30:
            continue
        lo, hi = g.min(0), g.max(0)
        cs.append([(lo[0] + hi[0]) / 2, yo, (lo[2] + hi[2]) / 2, hi[0] - lo[0], hi[2] - lo[2]])
    return np.array(cs)


def proj_angle(uv):
    du, dv = uv[-1] - uv[0]
    return float(math.degrees(math.atan2(-dv, du)))


def faces_geom(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.cross(b - a, c - a)
    ln = np.linalg.norm(n, axis=1)
    ok = ln > 1e-12
    return (a + b + c)[ok] / 3, n[ok] / ln[ok, None]


def exposed_from_mesh(white, alloy, P, u, kind):
    """Gland bottom = lowest down-facing white cap within the collar radius;
    lower-lug top = highest up-facing alloy cap on the aft side below the gland."""
    u = np.asarray(u, float) / np.linalg.norm(u)
    aft = np.array([1., 0, 0]) - u[0] * u; aft /= np.linalg.norm(aft)
    cw, nw = faces_geom(*white)
    s = (cw - P) @ u; r = np.linalg.norm((cw - P) - np.outer(s, u), axis=1)
    m = (nw @ u < -.98) & (r <= RG[kind] + .05) & (s > .3)
    if not m.any():
        return None
    sg = float(s[m].min())
    ca, na = faces_geom(*alloy)
    s2 = (ca - P) @ u; rv = (ca - P) - np.outer(s2, u); r2 = np.linalg.norm(rv, axis=1)
    m2 = (na @ u > .98) & (s2 < sg - .30) & (s2 > .3) & (r2 <= RP[kind] + .60) & (rv @ aft > 0)
    if not m2.any():
        return None
    sl = float(s2[m2].max())
    return sg, sl


def piston_check(P, cam, Pv, u, sg, sl, kind, side, wheels):
    u = np.asarray(u, float) / np.linalg.norm(u)
    G, L = Pv + sg * u, Pv + sl * u
    uv = proj(cam, [G, L])
    lpx = float(np.linalg.norm(uv[1] - uv[0]))
    back = unproj_y(cam, uv, Pv[1])
    lmm = float(np.linalg.norm(back[1] - back[0]))
    # tyre-scale cross-check: front outboard tyre, vertical diameter at its hub face
    w = wheels[0]
    tv = proj(cam, [[w[0], w[1], w[2] + TYRE_D / 2], [w[0], w[1], w[2] - TYRE_D / 2]])
    pxmm = float(np.linalg.norm(tv[0] - tv[1])) / TYRE_D
    lo, hi = PIST[kind]
    dist = max(lo - lmm, lmm - hi, 0.)
    return dict(gland=G.tolist(), lug=L.tolist(), uv=uv.tolist(), len_px=lpx, len_mm_dlt=lmm,
                len_mm_tyre_scale=lpx / pxmm, tyre_px_per_mm=pxmm, target=[lo, hi],
                dist_mm=dist, passed=bool(dist <= TOL_PIST))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("units"); ap.add_argument("out")
    R = HERE.parents[2]
    ap.add_argument("--n6parts", default=str(R.parent / "n6/k16/fb4/parts"))
    ap.add_argument("--n6legs", default=str(R.parent / "n5/gear/g9s/parts"))
    ap.add_argument("--air", default=str(R.parent / "n5/gear/g9s/air"))
    a = ap.parse_args()
    units, out = Path(a.units), Path(a.out); out.mkdir(parents=True, exist_ok=True)
    ref = json.loads((DATA / "gear_reference.json").read_text())
    base = json.loads((DATA / "reference.json").read_text())
    cam, info = camera(ref)
    fails = []
    print("A3 camera: linear DLT, %d pts, RMS %.3f px, holdouts %s px, centre %s mm, reproduces critic: %s"
          % (info["n_fit"], info["rms_px"], np.round(info["holdout_px"], 3).tolist(),
             np.round(info["centre_mm"], 2).tolist(), info["reproduces_critic"]), flush=True)
    if not info["reproduces_critic"]:
        fails.append("camera does not reproduce the critic's DLT")
    # frame check: scaled landmarks vs the N7 airframe
    fz = load(Path(a.air) / "Fuselage-1.npz")[0]; f4 = load(Path(a.air) / "Fuselage-4.npz")[0]
    rd1 = fz[fz[:, 0].argmin()]; vt = f4[f4[:, 0].argmax()]
    lm = info["landmarks_1250"]
    frame = dict(RD1_model=rd1.tolist(), RD1_dlt=lm["RD1"], VT_model=vt.tolist(), VT_dlt=lm["VT"],
                 d_RD1=float(np.linalg.norm(rd1 - lm["RD1"])), d_VT_xz=float(np.hypot(vt[0] - lm["VT"][0], vt[2] - lm["VT"][2])))
    print("A3 frame: RD1 model-DLT %.3f mm, VT (x,z) %.3f mm" % (frame["d_RD1"], frame["d_VT_xz"]), flush=True)
    if frame["d_RD1"] > .05 or frame["d_VT_xz"] > .05:
        fails.append("DLT frame differs from the N7 body frame")
    obs = base["unloaded_trucks_photo_estimate"]
    photo = {}
    k = 4.0
    for kind, key, sp in (("W", "wing_two_axle_centres_px", 1.35), ("B", "body_three_axle_centres_px", 1.53)):
        hubs = np.array(obs[key], float)
        hub_y = -(STRUT_Y[kind] + k * (sp + .53) / 2)
        xz = unproj_y(cam, hubs[[0, -1]], hub_y)
        photo[kind] = dict(hubs_px=hubs.tolist(), angle_deg=proj_angle(hubs[[0, -1]]), hub_plane_y=hub_y,
                           body_trim_deg=float(math.degrees(math.atan2(xz[1, 2] - xz[0, 2], xz[1, 0] - xz[0, 0]))))
        print("A3 photo %sLG: projected %.2f deg (hubs %s); DLT body-frame trim %.2f deg"
              % (kind, photo[kind]["angle_deg"], hubs.tolist(), photo[kind]["body_trim_deg"]), flush=True)
    uj = json.loads((units / "units.json").read_text())

    def evaluate(tag, sets, legacy=False):
        res, ok = {}, True
        for name, kind, side in (("WL", "W", -1), ("BL", "B", -1), ("WR", "W", 1), ("BR", "B", 1)):
            if name not in sets:
                continue
            d = sets[name]
            wc = wheel_centres(d["tyres"], side)
            n_ax = 2 if kind == "W" else 3
            row = dict(wheel_centres=wc[:, :3].tolist(), wheel_bbox=wc[:, 3:].tolist())
            if len(wc) != n_ax:
                row.update(passed=False, error="found %d axles" % len(wc)); res[name] = row; ok = False if side < 0 else ok
                continue
            fa = wc[[0, -1], :3]
            uv = proj(cam, fa)
            ang = proj_angle(uv)
            trim = math.degrees(math.atan2(fa[1, 2] - fa[0, 2], fa[1, 0] - fa[0, 0]))
            row.update(axle_uv=uv.tolist(), angle_deg=ang, body_trim_deg=trim)
            if side < 0:
                row["photo_deg"] = photo[kind]["angle_deg"]; row["d_angle"] = ang - photo[kind]["angle_deg"]
                row["angle_pass"] = bool(abs(row["d_angle"]) <= TOL_ANG)
            if "axles_json" in d:
                aj = np.array(d["axles_json"], float)[[0, -1]]
                row["axle_xz_vs_json_mm"] = float(np.max(np.hypot(aj[:, 0] - fa[:, 0], aj[:, 2] - fa[:, 2])))
            if d.get("white") is not None:
                g = exposed_from_mesh(d["white"], d["alloy"], np.array(d["P"]), d["u"], kind)
                if g is None:
                    row["piston"] = dict(passed=False, len_mm_dlt=0.0, note="no gland/lug step found")
                else:
                    pc = piston_check(cam, cam, np.array(d["P"]), d["u"], g[0], g[1], kind, side, wc)
                    pc.update(s_gland=g[0], s_lug=g[1], exposed_axis=g[0] - g[1])
                    if "s_json" in d:
                        pc["vs_json"] = [g[0] - d["s_json"][0], g[1] - d["s_json"][1]]
                    row["piston"] = pc
            else:
                row["piston"] = d["piston"]
            res[name] = row
            if side < 0:
                ok &= row["angle_pass"] and row["piston"]["passed"]
                p = row["piston"]
                print("A3 %s %s: axles %s; projected %.2f deg vs photo %.2f (d %+.2f, tol %.1f) %s; "
                      "body trim %.2f; exposed piston %.3f mm (DLT plane; tyre scale %s) vs %s (dist %.3f, tol %.2f) %s"
                      % (tag, name, np.round(fa[:, [0, 2]], 3).tolist(), ang, row["photo_deg"], row["d_angle"], TOL_ANG,
                         "ok" if row["angle_pass"] else "OUT", trim, p.get("len_mm_dlt", 0.0),
                         ("%.3f" % p["len_mm_tyre_scale"]) if "len_mm_tyre_scale" in p else "-",
                         PIST[kind], p.get("dist_mm", PIST[kind][0]), TOL_PIST, "ok" if p["passed"] else "OUT"), flush=True)
            else:
                print("A3 %s %s (stbd, info): projected %.2f deg, body trim %.2f, exposed %.3f"
                      % (tag, name, ang, trim, row["piston"].get("len_mm_dlt", 0.0)), flush=True)
        return ok, res

    # N7 units (stand set = extended, in-flight state)
    sets = {}
    for name in ("WL", "BL", "WR", "BR"):
        kind = name[0]
        key = "%s-stand" % name
        j = uj[key]
        sets[name] = dict(tyres=load(units / "parts" / ("%s-charcoal.npz" % key))[0],
                          white=load(units / "parts" / ("%s-white.npz" % key)),
                          alloy=load(units / "parts" / ("%s-alloy.npz" % key)),
                          P=j["P"], u=j["u"], axles_json=j["axles"], s_json=[j["s_gland"], j["s_lug"]])
    okN7, resN7 = evaluate("N7", sets)
    for name in ("WL", "BL"):
        r = resN7[name]
        print("A3 cross-check %s: axle centres mesh vs units.json %.4f mm; gland/lug mesh-json %s mm"
              % (name, r.get("axle_xz_vs_json_mm", -1), np.round(r["piston"].get("vs_json", [np.nan, np.nan]), 4).tolist()), flush=True)
        if r.get("axle_xz_vs_json_mm", 9) > .05 or max(abs(x) for x in r["piston"].get("vs_json", [9])) > .05:
            fails.append("%s mesh-derived datums disagree with units.json" % name)
    print("GATE A3 MATCHED VIEW %s (WLG %+.2f deg, BLG %+.2f deg vs photo; exposed WLG %.3f / BLG %.3f mm)"
          % ("PASS" if okN7 and not fails else "FAIL", resN7["WL"]["d_angle"], resN7["BL"]["d_angle"],
             resN7["WL"]["piston"]["len_mm_dlt"], resN7["BL"]["piston"]["len_mm_dlt"]), flush=True)

    # Negative control: N6 pose (k16 fb4 tilted sets; legs = shipped plain posts)
    n6 = {}
    for name in ("WL", "BL", "WR", "BR"):
        kind = name[0]
        bv, bf = load(Path(a.n6parts) / ("%s-bogie-T-posed.npz" % name))
        lv, lf = load(Path(a.n6legs) / ("%s-leg.npz" % name))
        # N6 has one colour per part: no gland collar on a piston; measure the slender run
        # (section radius <= piston + 0.05) between leg bottom and bogie top on the leg axis.
        low = lv[lv[:, 2] <= lv[:, 2].min() + 1.0]
        axis_xy = low[:, :2].mean(0)
        pist = n6_piston(lv, lf, bv, bf, axis_xy, kind)
        n6[name] = dict(tyres=bv, white=None, piston=pist)
    okN6, resN6 = evaluate("N6", n6)
    margin = []
    for name in ("WL", "BL"):
        r = resN6[name]
        margin.append(("angle %+.2f" % r.get("d_angle", float("nan"))) + (" piston %.3f vs %s" % (r["piston"]["len_mm_dlt"], PIST[name[0]])))
    if okN6:
        fails.append("N6 pose passes A3")
        print("CONTROL A3 N6 pose PASSED (control failed): %s" % margin, flush=True)
    else:
        print("NEGATIVE CONTROL OK A3 N6 pose FAILS: %s" % "; ".join(margin), flush=True)
    # angle-only sub-controls (the angle part must also be able to fail)
    sub = {}
    for tag, rot in (("level", None), ("trim reversed", -1)):
        bad = {}
        for name in ("WL", "BL"):
            d = sets[name]; v = d["tyres"].copy(); Pv = np.array(d["P"])
            trim = 19.0 if name[0] == "W" else 14.0
            ang = math.radians(trim if rot is None else 2 * trim)
            c, s_ = math.cos(ang), math.sin(ang)
            # rotate about the pivot (Y axis): level = undo the trim; reversed = undo twice
            q = v - Pv
            sign = -1  # front-low trim is a rotation of -trim about +Y in this frame (aft goes up)
            Ry = np.array([[c, 0, -sign * s_], [0, 1, 0], [sign * s_, 0, c]])
            bad[name] = dict(tyres=q @ Ry.T + Pv, white=None, piston=dict(passed=True, len_mm_dlt=PIST[name[0]][0]))
        okb, rb = evaluate("ctl-" + tag.replace(" ", "-"), bad)
        sub[tag] = {n: rb[n].get("d_angle") for n in rb if n in ("WL", "BL")}
        if okb:
            fails.append("angle control %s passes" % tag)
        else:
            print("NEGATIVE CONTROL OK A3 angle-only %s fails: %s" % (tag, {n: round(x, 2) for n, x in sub[tag].items()}), flush=True)
    rep = dict(camera=info, frame=frame, photo=photo, n7=resN7, n6=resN6, angle_controls=sub,
               tolerances=dict(angle_deg=TOL_ANG, piston_mm=TOL_PIST, piston_targets=PIST),
               assumptions=["P1 is in flight: body-frame geometry projected, stand pitch excluded",
                            "camera = critic's linear 11-parameter DLT on the 14 photo_c landmarks x S, frame = N7 body frame",
                            "photo bogie angles from the critic's port outboard hub centres (reference.json)",
                            "exposed-piston targets = critic 2.2 (lg-p10/11); model segment converted by DLT back-projection on the strut plane"],
               fails=fails, gate_pass=bool(okN7 and not fails))
    (out / "a3.json").write_text(json.dumps(rep, indent=1, default=float))
    if fails or not okN7:
        print("A3 FAIL reasons: %s" % fails, flush=True)
        sys.exit(1)


def n6_piston(lv, lf, bv, bf, axis_xy, kind):
    """N6 legs are single-diameter posts: return the slender-run length (section radius <=
    piston + 0.05 on a vertical axis through the leg foot) above the bogie."""
    import trimesh
    leg = trimesh.Trimesh(lv, lf, process=False)
    zmin = lv[:, 2].min(); zmax = min(lv[:, 2].max(), zmin + 8.0)
    run, best, rads = 0.0, 0.0, []
    for z in np.arange(zmin + .02, zmax, .02):
        seg = trimesh.intersections.mesh_plane(leg, [0, 0, 1], [axis_xy[0], axis_xy[1], z])
        if len(seg) == 0:
            run = 0.0; continue
        pts = seg.reshape(-1, 3)
        r = np.hypot(pts[:, 0] - axis_xy[0], pts[:, 1] - axis_xy[1])
        near = r[r <= 1.5]
        rmax = near.max() if len(near) else 9
        rads.append(float(rmax))
        if rmax <= RP[kind] + .05:
            run += .02; best = max(best, run)
        else:
            run = 0.0
    lo, hi = PIST[kind]
    dist = max(lo - best, best - hi, 0.)
    return dict(len_mm_dlt=best, post_radius_min=float(min(rads)) if rads else None,
                post_radius_max=float(max(rads)) if rads else None, dist_mm=dist, passed=bool(dist <= TOL_PIST),
                note="N6 plain post: slender (piston) run length on the leg axis")


if __name__ == "__main__":
    main()
