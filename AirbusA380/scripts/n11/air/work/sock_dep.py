"""Deposited socket openings on the fore slice (BR, BL, N): per layer, the four wall positions (bead edge = centreline - flow width/2)."""
import sys, json, numpy as np
sys.path.insert(0, "work"); from a0_parse import parse, wid
S = json.load(open(__import__("os").environ.get("SOCK_JSON", "sockets/sockets.json")))["sockets"]
d = sys.argv[1] if len(sys.argv) > 1 else "b2/r20b"
a, sha, tr, spec = parse(d, "fore", (20, 190))
a = a[np.isin(a["role"], [r for r in set(a["role"]) if not any(k in r.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush"))])]
W = wid(a); out = {"slice_sha256": sha, "dir": d}
for k in ("BR", "BL", "N"):
    s = S[k]; x0, y0, x1, y1 = s["profile_bounds"]; cx, cy = (x0+x1)/2, (y0+y1)/2; hx, hy = (x1-x0)/2, (y1-y0)/2
    zlo, zhi = s.get("enclosed_z", [None, None]) if "enclosed_z" in s else (None, None)
    rows = []
    for L in np.unique(a["L"]):
        m = a["L"] == L; b = a[m]; ww = W[m]
        n = np.maximum(2, (np.hypot(b["x1"]-b["x0"], b["y1"]-b["y0"])/0.04).astype(int))
        P = []; E = []
        for r, wi, nn in zip(b, ww, n):
            t = np.linspace(0, 1, nn); P.append(np.c_[r["x0"]+t*(r["x1"]-r["x0"]), r["y0"]+t*(r["y1"]-r["y0"])]); E.append(np.full(nn, wi/2))
        P = np.concatenate(P)-[cx, cy]; E = np.concatenate(E)
        box = (np.abs(P[:, 0]) < hx+1.2) & (np.abs(P[:, 1]) < hy+1.2)
        if not box.any(): continue
        P, E = P[box], E[box]
        if __import__('os').environ.get('PROFILE_INSIDE'):   # v2: 'inside' = inside the (chamfered) profile eroded 0.05, not its bounding rectangle
            import shapely; PP = shapely.Polygon(np.array(s["profile_xy"])-[cx, cy]).buffer(-0.05)
            inside = shapely.contains_xy(PP, P[:, 0], P[:, 1])
        else: inside = (np.abs(P[:, 0])+0 < hx-0.05) & (np.abs(P[:, 1]) < hy-0.05)
        bx = np.abs(P[:, 1]) < hy-0.5; byy = np.abs(P[:, 0]) < hx-0.5
        if __import__('os').environ.get('PROFILE_INSIDE'): bx = np.abs(P[:, 1]) < hy-1.0; byy = np.abs(P[:, 0]) < hx-1.0   # v2: full-profile walls only, clear of the 0.88 chamfer
        if __import__('os').environ.get('CHAMF_EXCL'):   # v4: walls read over hx/hy-0.5 windows, excluding the keyed-corner chamfer zone (half-side windows away from the corner)
            kc = s["key_chamfer"]; c0 = np.array(kc["corner_xy_at_enclosed_z"])-[cx, cy]; ex, ey = np.array(kc["wall_dirs"][0]), np.array(kc["wall_dirs"][1])
            sx, sy = np.sign(c0[0]), np.sign(c0[1])   # walls read on the half away from the keyed corner (the chamfer spans 1.20 of each side)
            bx = (np.abs(P[:, 1]) < hy-0.3) & (P[:, 1]*sy < -0.1); byy = (np.abs(P[:, 0]) < hx-0.3) & (P[:, 0]*sx < -0.1)
        def wall(sel, v): return float((v[sel]).min()) if sel.any() else None
        xp = wall(bx & (P[:, 0] > 0), P[:, 0]-E); xn = wall(bx & (P[:, 0] < 0), -P[:, 0]-E)
        yp = wall(byy & (P[:, 1] > 0), P[:, 1]-E); yn = wall(byy & (P[:, 1] < 0), -P[:, 1]-E)
        rows.append(dict(z=L/1000, xp=xp, xn=xn, yp=yp, yn=yn, n_inside=int(inside.sum())))
    walled = [r for r in rows if None not in (r["xp"], r["xn"], r["yp"], r["yn"]) and r["n_inside"] <= 12 and r["xp"]+r["xn"] < 2*hx+0.6 and r["z"] <= s["roof_z"]]
    ox = [r["xp"]+r["xn"] for r in walled]; oy = [r["yp"]+r["yn"] for r in walled]
    out[k] = dict(cad=[2*hx, 2*hy], centre=[cx, cy], walled_layers=len(walled), z_walled=[walled[0]["z"], walled[-1]["z"]] if walled else None,
                  open_x=[min(ox), float(np.median(ox)), max(ox)] if ox else None, open_y=[min(oy), float(np.median(oy)), max(oy)] if oy else None,
                  layers=rows)
    print(k, "CAD %.3f x %.3f" % (2*hx, 2*hy), "walled layers", len(walled), out[k]["z_walled"], "deposited X min/med/max", np.round(out[k]["open_x"], 3) if ox else None, "Y", np.round(out[k]["open_y"], 3) if oy else None)
json.dump(out, open(__import__("os").environ.get("DEP_OUT", "sockets")+"/deposited-fore.json", "w"), indent=0)
