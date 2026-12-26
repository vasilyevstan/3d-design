#!/usr/bin/env python3
"""N13 R11 step 1: B receiver envelope (P1F) and wall margins to the N12 P1F body (both hands).
Envelope = gland tube outer (from n13_b_slider layout) offset by the pocket clearance 0.10/side, ending in a 45 deg
self-closing gable roof (ridge along body X). Walls = distance from the envelope surface to every N12 P1F face other than
the old B socket cavity (which the new pocket replaces), on the crops p1f_BR_crop.stl / p1f_BL_crop.stl."""
import json, math, sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import griddata
from shapely.geometry import Point, box

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import n13_b_slider as B  # noqa: E402

OUT = B.OUT
LINES = []


def emit(s):
    LINES.append(s)
    print(s, flush=True)


def section(z, lay, flare0, cl=B.POCKET_CL):
    """pocket section at height z (relative to axis), as a shapely polygon (R hand, local x = body X, y = body Y)"""
    r_t = B.OD_T / 2 + cl
    W, D = B.OD_CH_W + 2 * cl, B.OD_CH_D + 2 * cl
    if z <= flare0:
        return Point(0, 0).buffer(r_t, quad_segs=48)
    k = min(1.0, (z - flare0) / (W / 2 - r_t))
    w = 2 * r_t + k * (W - 2 * r_t)
    return Point(0, 0).buffer(w / 2, quad_segs=48).intersection(box(-w, -D / 2, w, D / 2))


def envelope_points(lay, axis_xy, mirror, z_lo=8.3, dz=0.05):
    flare0 = lay["zf"] - 0.80 - B.POCKET_CL * (math.sqrt(2) - 1)   # tube flare from zf - 0.80 (chamber corner wall 0.52), pocket offset 0.10 normal
    eaves = lay["roof"]
    W, D = B.OD_CH_W + 2 * B.POCKET_CL, B.OD_CH_D + 2 * B.POCKET_CL
    pts, tags = [], []
    for z in np.arange(z_lo, eaves + 1e-9, dz):
        poly = section(z, lay, flare0)
        ring = np.asarray(poly.exterior.coords)[:-1]
        for x, y in ring:
            pts.append((axis_xy[0] + x, axis_xy[1] + mirror * y, z))
            tags.append("side")
    ridge = eaves + D / 2
    for x in np.linspace(-W / 2, W / 2, 41):
        half = math.sqrt(max((W / 2) ** 2 - x * x, 0.0))
        ymax = min(D / 2, half)
        for y in np.linspace(-ymax, ymax, 21):
            zz = eaves + (D / 2 - abs(y))       # 45 deg gable, ridge along X
            pts.append((axis_xy[0] + x, axis_xy[1] + mirror * y, zz))
            tags.append("roof")
    return np.array(pts), np.array(tags), dict(flare0=flare0, eaves=eaves, ridge=ridge, W=W, D=D)


def measure(hand, lay):
    ys = B.N12["Ys"] * (1 if hand == "BR" else -1)
    mirror = 1 if hand == "BR" else -1
    m = trimesh.load(OUT / ("p1f_%s_crop.stl" % hand))
    tri = m.triangles
    c = tri.mean(1)
    old = ((c[:, 0] > 183.75 - 0.03) & (c[:, 0] < 186.00 + 0.03) & (np.abs(c[:, 1] - ys) < 1.50 + 0.03) & (c[:, 2] > 9.6))
    keep = m.submesh([np.where(~old)[0]], append=True)
    # belly skin height field from vertical rays (first hit) outside the old socket footprint, interpolated inside it
    gx, gy = np.meshgrid(np.arange(180.0, 190.01, 0.25), np.arange(ys - 5, ys + 5.01, 0.25))
    org = np.c_[gx.ravel(), gy.ravel(), np.zeros(gx.size)]
    loc, ri, _ = keep.ray.intersects_location(org, np.tile([0, 0, 1.0], (len(org), 1)), multiple_hits=False)
    zfirst = np.full(len(org), np.nan); zfirst[ri] = loc[:, 2]
    inside_old = (np.abs(org[:, 0] - B.N12["Xs"]) < 1.30) & (np.abs(org[:, 1] - ys) < 1.65)
    good = ~np.isnan(zfirst) & ~inside_old
    pts, tags, env = envelope_points(lay, (B.N12["Xs"], ys), mirror)
    skin = griddata(org[good, :2], zfirst[good], pts[:, :2], method="linear")
    cp, dist, tid = trimesh.proximity.closest_point(keep, pts)
    above = pts[:, 2] - skin
    # enclosure Z: lowest section height from which every perimeter point is >= 0.45 inside the body (distance and above skin)
    side = tags == "side"
    zs = np.unique(np.round(pts[side, 2], 4))
    z_enc = None
    for z in zs:
        sel = side & (np.abs(pts[:, 2] - z) < 1e-6)
        if np.all((above[sel] > 0) & (dist[sel] >= 0.45)):
            hi = side & (pts[:, 2] >= z - 1e-6)
            if np.all((above[hi] > 0) & (dist[hi] >= 0.45)):
                z_enc = float(z); break
    inbody = above > 0
    res = {}
    for name, sel in (("side_enclosed", side & (pts[:, 2] >= (z_enc if z_enc else 99))),
                      ("side_all_inbody", side & inbody), ("roof", (tags == "roof"))):
        if not np.any(sel):
            res[name] = None; continue
        i = np.argmin(np.where(sel, dist, np.inf))
        res[name] = dict(min_wall=round(float(dist[i]), 3), at=np.round(pts[i], 3).tolist(),
                         nearest=np.round(cp[i], 3).tolist(), face_normal=np.round(keep.face_normals[tid[i]], 2).tolist())
    # neighbours other than the belly skin: faces whose normal points up/inward into the body cavity, within 3 mm
    near = dist < 3.0
    fn = keep.face_normals[tid]
    cav = near & (fn[:, 2] > 0.3)                  # downward-facing body surfaces have normal z < 0 (skin); cavity floors/
    nb = None                                      # walls facing up are other sockets/bays
    if np.any(cav):
        i = np.argmin(np.where(cav, dist, np.inf))
        nb = dict(min_wall=round(float(dist[i]), 3), at=np.round(pts[i], 3).tolist(), nearest=np.round(cp[i], 3).tolist())
    return dict(hand=hand, axis=[B.N12["Xs"], ys], env=env, z_enclosed=z_enc, walls=res, other_cavity=nb,
                skin_at_axis=float(griddata(org[good, :2], zfirst[good], [(B.N12["Xs"], ys)], method="linear")[0]),
                n_faces=len(keep.faces), n_old=int(old.sum()))


def main():
    L = json.loads((OUT / "design-values.json").read_text())["values"]["L"]
    lay = B.layout(L)
    emit("# N13 s1 receiver envelope + P1F walls (N12 P1F fore-body-1 crops; old B socket faces excluded)")
    out = dict(frame="body 1:200 mm, X aft, Y starboard, Z up; table pose", hands={})
    for hand in ("BR", "BL"):
        r = measure(hand, lay)
        env = r["env"]
        box_ok_xy = env["W"] / 2 <= 2.5 and env["D"] / 2 <= 2.5
        box_ok_z = env["eaves"] <= 16.0
        box_ok_ridge = env["ridge"] <= 16.0
        wall = r["walls"]["side_enclosed"]["min_wall"] if r["walls"]["side_enclosed"] else None
        roofw = r["walls"]["roof"]["min_wall"]
        emit("RECEIVER %s axis (%.3f, %.3f) dir (0,0,1); pocket Ø%.2f (tube OD 2.80 + 0.10/side) to Z %.3f, 45 deg flare to "
             "double-D %.2f (X) x %.2f (Y) from Z %.3f; flat-equivalent roof (eaves) Z %.3f, 45 deg gable ridge Z %.3f; "
             "skin at the axis Z %.3f; fully enclosed (>= 0.45 all round) from Z %s" % (
                 hand, r["axis"][0], r["axis"][1], B.OD_T + 0.2, env["flare0"], env["W"], env["D"],
                 env["flare0"] + (env["W"] / 2 - 1.5), env["eaves"], env["ridge"], r["skin_at_axis"],
                 "%.3f" % r["z_enclosed"] if r["z_enclosed"] else "never"))
        emit("WALL %s %s enclosed side min %s at %s -> %s; roof min %.3f; in-body side min (incl. mouth lip) %.3f at %s; "
             "other cavity (up-facing faces within 3 mm) %s (>= 0.45 deposited, CAD read)" % (
                 hand, "PASS" if wall is not None and wall >= 0.45 and roofw >= 0.45 else "FAIL", wall,
                 r["walls"]["side_enclosed"]["at"] if wall is not None else None,
                 r["walls"]["side_enclosed"]["nearest"] if wall is not None else None, roofw,
                 r["walls"]["side_all_inbody"]["min_wall"], r["walls"]["side_all_inbody"]["at"], r["other_cavity"]))
        emit("LOCALITY %s X/Y half-extent %.2f/%.2f (<= 2.5) %s; Z eaves %.3f %s, ridge %.3f %s (box Z 7.0-16.0)" % (
            hand, env["W"] / 2, env["D"] / 2, "PASS" if box_ok_xy else "FAIL", env["eaves"],
            "PASS" if box_ok_z else "FAIL", env["ridge"], "PASS" if box_ok_ridge else "FAIL"))
        out["hands"][hand] = r
    # F3 numbers: roof eaves = ZG + s + L + 0.90 + spigot + shoulder + tip  <= 16.0 (and ridge + D/2)
    cap = B.CAP["land"] + B.CAP["groove"] + B.CAP["glue"] + B.CAP["shoulder"] + B.TIP
    D_ = B.OD_CH_D + 2 * B.POCKET_CL
    f3 = {}
    for name, Lx in (("L 3.40 (F3 floor)", 3.40), ("L 3.95 (ruled; G-EXTEND min)", 3.95),
                     ("L %.2f (G-TILT at 0.18)" % L, L)):
        s_eaves = 16.0 - B.ZG - 0.90 - cap - Lx
        s_ridge = s_eaves - D_ / 2
        f3[name] = dict(s_max_eaves=round(s_eaves, 3), s_max_ridge=round(s_ridge, 3))
        emit("F3 %s: largest s with the flat-equivalent roof <= 16.0: %.3f; with the 45 deg gable ridge <= 16.0: %.3f" % (
            name, s_eaves, s_ridge))
    out["f3"] = f3
    out["layout"] = {k: round(v, 4) for k, v in lay.items()}
    out["cap_stack"] = dict(spigot=B.CAP["land"] + B.CAP["groove"] + B.CAP["glue"], shoulder=B.CAP["shoulder"], tip=B.TIP)
    (OUT / "receiver-envelope.json").write_text(json.dumps(out, indent=1, default=float))
    (OUT / "gate-lines-receiver.txt").write_text("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
