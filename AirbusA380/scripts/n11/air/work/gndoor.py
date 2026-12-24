"""G-NDOOR v2 (B11), CAD bottom view assembled: fore body + P3 door piece. Usage: gndoor.py NAME doors.npz|OLD"""
import numpy as np, trimesh, json, sys, math
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n10"
name, src = sys.argv[1], sys.argv[2]
T8 = math.tan(math.radians(8.5)); C8 = math.cos(math.radians(8.5)); RS = 1.075; ax = lambda z: 27.196 - T8 * (19.875 - z)
info = json.load(open("a2/b11/ndoor.json"))
import os; FD = os.environ.get("GN_FORE", "a2/b11/c120"); f = trimesh.util.concatenate([trimesh.load(FD + "/fore-body-%d.stl" % i) for i in (1, 2, 3)])
D = np.load(R + "/air-prep/work/n9x125.npz", allow_pickle=True)["N-doors"] if src == "OLD" else np.load(src)["tri"]
d = trimesh.Trimesh(D.reshape(-1, 3), np.arange(len(D)*3).reshape(-1, 3))
A = trimesh.util.concatenate([f, d])
h = 0.02; xs = np.arange(26.6+h/2, 29.18, h); ys = np.arange(-4.9+h/2, 4.9, h)
X, Y = np.meshgrid(xs, ys, indexing="ij"); O = np.c_[X.ravel(), Y.ravel(), np.full(X.size, -5.)]
def first(m):
    loc, ri, _ = m.ray.intersects_location(O, np.tile([0, 0, 1.], (len(O), 1)), multiple_hits=True)
    z = np.full(len(O), 99.); np.minimum.at(z, ri, loc[:, 2]); return z.reshape(X.shape)
zA = first(A)
B = np.load("a2/b11/belly-open.npz"); bx, by, BZ = B["xs"], B["ys"], B["Z"]; fit = (bx >= 29.25) & (bx <= 30.6)
co = np.array([np.polyfit(bx[fit], BZ[fit, j], 2) for j in range(len(by))])
J = np.array([np.argmin(abs(by - y)) for y in ys]); skin = np.array([[np.polyval(co[j], x) for j in J] for x in xs])
unc = zA > skin + 0.85                         # sees past a flush 0.80 panel into the bay
zt = skin + 0.80
slot = np.zeros_like(unc)
XF, XN, YN = info["XF"], info["XN"], info["YN"]
xf = np.where(abs(Y) <= YN, XN, XF); slot = X < xf      # strut + leg-door slot (envelope + 0.30)
gapband = (X > 29.08) | (abs(Y) > 4.34)                # ruled perimeter gap 0.10 (aft 29.08-29.18, sides 4.417-4.517)
a = h*h
res = dict(name=name, uncovered_aft_of_slot=float((unc & ~slot & ~gapband).sum()*a),
           uncovered_aft_of_slot_incl_gaps=float((unc & ~slot).sum()*a),
           gap_band_area=float((unc & ~slot & gapband).sum()*a), slot_open_area=float((unc & slot).sum()*a))
# opening edges (fore body alone) and flush step
zf = first(f); op = zf > skin + 0.85
res["opening_aft_edge_x"] = float(xs[op.any(1)].max() + h/2)
yo = ys[op[(xs > 27.8) & (xs < 29.0)].any(0)]; res["opening_halfwidth"] = [float(-yo.min()+h/2), float(yo.max()+h/2)]
if src != "OLD":
    pan = (~slot) & (~gapband) & (zA < skin + 0.85)
    res["flush_step_max"] = float(np.abs(zA[pan] - skin[pan]).max())
    # step across the gaps: panel bottom at its edge vs the fore skin just outside the opening
    ia = np.argmin(abs(xs - 29.07)); ib = np.argmin(abs(xs - 29.19)) if xs.max() > 29.19 else None
    edges = []
    for y0 in (-4.33, 4.33):
        j = np.argmin(abs(ys - y0)); jo = np.argmin(abs(ys - (4.46 if y0 > 0 else -4.46)))
        for i in np.where((xs > 27.8) & (xs < 29.0))[0]: edges.append(abs(zA[i, j] - zf[i, jo]))
    res["side_step_max"] = float(max(edges))
    pz = zA[ia][(abs(ys) < 4.25) & ((abs(ys) > YN) | (xs[ia] > XN))]
    res["aft_edge_panel_bottom_vs_skin_29.20"] = float(np.abs(pz - np.array([np.polyval(co[j], 29.21) for j in J[(abs(ys) < 4.25) & ((abs(ys) > YN) | (xs[ia] > XN))]])).max())
    res["gap_aft"] = res["opening_aft_edge_x"] - 29.08; res["gap_side"] = [res["opening_halfwidth"][0]-4.34, res["opening_halfwidth"][1]-4.34]
    # clearance to strut (cylinder) and leg doors (r6 geometry), CAD, sampled door-piece vertices near the slot
    dm = trimesh.Trimesh(D.reshape(-1, 3), np.arange(len(D)*3).reshape(-1, 3)); dm.merge_vertices()
    pts = trimesh.sample.sample_surface_even(dm, 200000)[0]; pts = np.r_[pts, dm.vertices]
    pts = pts[(pts[:, 0] > 26.6)]
    u = np.array([T8, 0, 1.0]); u /= np.linalg.norm(u); A0 = np.array([27.196, 0, 19.875])
    rel = pts - A0; s = rel @ u; perp = rel - np.outer(s, u); dist = np.linalg.norm(perp, axis=1) - RS
    res["clear_strut_min"] = float(dist.min())
    aa = perp @ np.array([u[2], 0, -u[0]])        # perpendicular aft coordinate
    yy = np.abs(pts[:, 1])
    # leg door box: a 0..2.2, |y| 0.975..1.625; distance from points to that box (in a,y; s within range)
    da = np.maximum(np.maximum(0 - aa, aa - 2.2), 0); dy = np.maximum(np.maximum(0.975 - yy, yy - 1.625), 0)
    res["clear_legdoor_min"] = float(np.hypot(da, dy).min())
ok = res["uncovered_aft_of_slot"] <= 0.10
if src != "OLD":
    ok = ok and res["flush_step_max"] <= 0.08 and res["side_step_max"] <= 0.08 and res["aft_edge_panel_bottom_vs_skin_29.20"] <= 0.08 \
         and 0.05 <= res["gap_aft"] <= 0.15 and all(0.05 <= g <= 0.15 for g in res["gap_side"]) and res["clear_strut_min"] >= 0.30 and res["clear_legdoor_min"] >= 0.30
res["result"] = "PASS" if ok else "FAIL"
json.dump(res, open("a2/b11/gndoor-%s.json" % name, "w"), indent=1)
print("G-NDOOR-v2 %s: %s -> %s" % (name, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in res.items() if k not in ("name", "result")}), res["result"]))
if os.environ.get("GN_FORE") and src == "OLD":
    sk = (~slot) & (X < 29.18) & (abs(Y) < 4.44); res["closure_flush_step_max"] = float(np.abs(zA[sk] - skin[sk]).max()); res["closure_uncovered"] = float((unc & ~slot).sum()*a)
    res["result"] = "PASS" if res["closure_uncovered"] <= 0.10 and res["closure_flush_step_max"] <= 0.08 else "FAIL"; print("G-NDOOR-v2-FB %s: uncovered aft of slot %.3f (<= 0.10), flush step %.3f (<= 0.08) -> %s" % (name, res["closure_uncovered"], res["closure_flush_step_max"], res["result"])); json.dump(res, open("a2/b11/gndoor-%s.json" % name, "w"), indent=1); sys.exit()
if src == "OLD" and not ok: print("NEGATIVE CONTROL OK G-NDOOR-v2 %s" % name)
