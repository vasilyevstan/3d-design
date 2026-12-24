"""Deposited WLG sockets in the upright wings (P2): bed layers are body-Y planes, so the socket (axis body Z) lies horizontal.
Per layer inside the socket's Y span: deposited X opening at body Z mid-depth (bead edge = centre -/+ flow width/2); Y opening from the first/last open layer."""
import sys, re, json, math, zipfile, numpy as np
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/scripts/n9")
from l2_probe import arc, NUM, PREFIX
pl = json.load(open("a1/P2/wing-place.json")); S = json.load(open(__import__("os").environ.get("SOCK_JSON", "sockets/sockets.json")))["sockets"]
raw = zipfile.ZipFile(__import__("os").environ.get("P2G", "a1/P2/P2.gcode.3mf")).read("Metadata/plate_1.gcode").decode()
import hashlib; sha = hashlib.sha256(raw.encode()).hexdigest()
segs = []; h = .12; w = .42; xy = np.zeros(2); E = 0; zt = 0; role = ""; rel = True
for line in raw.splitlines():
    line = line.strip()
    if line.startswith(";"):
        if line.startswith("; Z_HEIGHT:"): zt = float(line.split(":")[1])
        elif line.startswith("; LAYER_HEIGHT:"): h = float(line.split(":")[1])
        elif line.startswith("; LINE_WIDTH:"): w = float(line.split(":")[1])
        elif line.startswith("; FEATURE:"): role = line.split(":", 1)[1].strip()
        continue
    m = PREFIX.match(line)
    if not m: continue
    cmd = m[1]
    if cmd in ("M82", "M83"): rel = cmd == "M83"; continue
    s = line.split(";", 1)[0]; v = {a: float(b) for a, b in NUM.findall(s)}
    if cmd == "G92": E = v.get("E", E); continue
    nxt = np.array([v.get(a, xy[j]) for j, a in enumerate("XY")])
    e = v.get("E", 0.) if rel else v.get("E", E)-E
    if "E" in v and not rel: E = v["E"]
    if e > 0 and (np.any(nxt != xy) or cmd[-1] in "23") and not any(k in role.lower() for k in ("support", "brim", "skirt", "tower", "purge", "flush")):
        path = arc(xy, nxt, v, 1 if cmd[-1] == "3" else -1) if cmd[-1] in "23" else np.stack((xy, nxt))
        ln = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
        if ln > 1e-6:
            ew = float(np.clip(e*(math.pi*1.75**2/4)/ln/h+(1-math.pi/4)*h, .6*w, 1.35*w))
            for a0, a1 in zip(path[:-1], path[1:]): segs.append((zt-h/2, a0[0], a0[1], a1[0], a1[1], ew, zt))
    xy = nxt
G = np.array(segs); out = {"slice_sha256": sha}
for k, wn in (("WR", "Wing-R"), ("WL", "Wing-L")):
    s = S[k]; R = np.array(pl[wn]["R_body_to_bed"]); t = np.array(pl[wn]["t"])
    x0, y0, x1, y1 = s["profile_bounds"]; zlo, zhi = s["fully_enclosed_from_z"], s["roof_z"]
    zm = (zlo+zhi)/2
    def b2b(P): return (P-t)@R           # bed -> body (R orthonormal)
    # bed z of layer = body y through R; pick layers whose mid-plane body y in [y0-1, y1+1]
    rows = []
    for zt in np.unique(G[:, 6]):
        g = G[G[:, 6] == zt]
        A = b2b(np.c_[g[:, 1:3], g[:, 0]]); Bp = b2b(np.c_[g[:, 3:5], g[:, 0]])
        by = A[:, 1].mean()
        if not (y0-1.0 <= by <= y1+1.0): continue
        if __import__('os').environ.get('YSPAN') and not (y0 <= by <= y1): continue   # v2: only layers inside the CAD socket span (the +-1.0 band picks up infill gaps beside the socket)
        # sample beads, keep points near body z in [zm-1, zm+1] and x near profile
        n = np.maximum(2, (np.linalg.norm(Bp-A, axis=1)/0.03).astype(int)); P = []; Ew = []
        for a, b, nn, ew in zip(A, Bp, n, g[:, 5]):
            tt = np.linspace(0, 1, nn)[:, None]; P.append(a+tt*(b-a)); Ew.append(np.full(nn, ew/2))
        P = np.concatenate(P); Ew = np.concatenate(Ew)
        band = (np.abs(P[:, 2]-zm) < 1.0) & (P[:, 0] > x0-1.5) & (P[:, 0] < x1+1.5)
        P, Ew = P[band], Ew[band]
        cx = (x0+x1)/2
        xp = (P[P[:, 0] > cx, 0]-Ew[P[:, 0] > cx]).min() if (P[:, 0] > cx).any() else None
        xn = (P[P[:, 0] < cx, 0]+Ew[P[:, 0] < cx]).max() if (P[:, 0] < cx).any() else None
        roof = P[(np.abs(P[:, 0]-cx) < 0.6) & (P[:, 2] > zm)]
        rows.append(dict(body_y=round(float(by), 4), xn=xn, xp=xp, open_x=(xp-xn) if None not in (xp, xn) else None))
    op = [r for r in rows if r["open_x"] is not None and r["open_x"] > 1.5]
    ys = [r["body_y"] for r in op]
    ox = [r["open_x"] for r in op]
    out[k] = dict(cad=[x1-x0, y1-y0], cad_y=[y0, y1], open_layers=len(op), open_y_span_layer_mid=[min(ys), max(ys)] if ys else None,
                  open_x=[min(ox), float(np.median(ox)), max(ox)] if ox else None, layers=rows)
    print(k, "CAD %.3f x %.3f, Y %.3f..%.3f" % (x1-x0, y1-y0, y0, y1), "open layers", len(op), "layer-mid y span", out[k]["open_y_span_layer_mid"], "deposited X min/med/max", np.round(ox, 3)[[0]] if ox else None, np.round([min(ox), np.median(ox), max(ox)], 3) if ox else None)
json.dump(out, open(__import__("os").environ.get("DEP_OUT", "sockets")+"/deposited-wings.json", "w"), indent=0, default=float)
