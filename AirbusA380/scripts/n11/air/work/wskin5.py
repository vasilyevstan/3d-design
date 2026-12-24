"""B10 W-SKIN v5 = v4 with (i) split by event type (amendment B10 A1): (i-a) multi-layer samples (> 0.02 with another > 0.02 within 1.0 XY on an adjacent layer) max <= 0.060, no seam exclusion; (i-b) isolated single-layer events (samples > 0.02 single-linked within 1.0 XY on one layer, no > 0.02 within 1.0 XY on either adjacent layer) max <= 0.080, extent <= 1.0, at most 3 events above 0.060 (the events that use the (i-b) allowance), each reported; (iii) as v4.
--inject X0 [--inj-off D --inj-n N --inj-len L]: c2 (0.08, 3, 2.0) / c4 (0.09, 1, 0.8) / c5 (0.07, 2, 0.8).
B8 W-SKIN v4 (= v3 + seam-aware (iii)): (i) max <= 0.060 over ALL samples (seam included, no exclusion); (iii) no 3+-layer cluster,
except samples within 0.80 XY of either slice's outer-wall seam start (loop start) on that layer; the excluded seam samples are reported.
Masks: socket cavities N (v3 position), BR, BL, STAND, and the extended nose-bay opening X 26.6-29.20 (|Y| <= 6.6, Z <= 20.2), +0.60.
--inject-seam BX BY BZ: c3, +0.08 over 3 layers x 2.0 centred on the variant's seam start nearest that body point.
Former v3 doc: B7 W-SKIN v3: deposited outer-wall paths, variant vs the no-modifier slice, whole fore part, outside the socket cavities (N, BR, BL;
body xy profile bounds +0.60, z mouth-0.3..roof+0.3).  (i) max deviation <= 0.060;  (iii) no cluster: no sample > 0.02 may have
another > 0.02 within 1.0 mm XY on >= 2 adjacent layers (a chain over >= 3 consecutive layers, links <= 1.0 XY layer to layer).
Sample count reported for information.
usage: wskin3.py VAR_DIR REF_DIR LABEL [--inject X0]   (--inject: c2, +0.08 outward normal offset on one outer-wall patch 3 layers x 2.0 at body X0)"""
import sys, json, numpy as np
from scipy.spatial import cKDTree
V, Rf, lab = sys.argv[1:4]; INJ = float(sys.argv[sys.argv.index("--inject")+1]) if "--inject" in sys.argv else None
src = open("work/wskin.py").read(); ns = {}; exec(src.split("a = read(V")[0].replace("V, Rf, lab = sys.argv[1:4]", ""), ns); read = ns["read"]
pl = json.load(open(f"{V}/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); off = np.array(pl["bed_offset"])
import os; S = json.load(open(os.environ.get("SOCK_JSON", "a2/b8/sockets_v3/sockets.json")))["sockets"]; BAY = "--no-bay-mask" not in sys.argv
def body(P, z): return (np.c_[P, np.full(len(P), z)]-off)@RB.T
def sockmask(P, z):
    b = body(P, z); m = np.zeros(len(P), bool)
    for k in ("N", "BR", "BL"):
        s = S[k]; x0, y0, x1, y1 = s["profile_bounds"]
        m |= (b[:, 0] > x0-.6) & (b[:, 0] < x1+.6) & (b[:, 1] > y0-.6) & (b[:, 1] < y1+.6) & (b[:, 2] > s["mouth_first_body_z"]-.3) & (b[:, 2] < s["roof_z"]+.3)
    if BAY: m |= (b[:, 0] > 26.6-.6) & (b[:, 0] < 29.20+.6) & (np.abs(b[:, 1]) < 6.6) & (b[:, 2] < 20.2)
    if "--no-stand-mask" not in sys.argv and m.size:   # the stand socket is a socket cavity too (hole walls print as 'outer wall'): samples within 0.60 of socket-STAND.stl
        cand = ~m & (b[:, 0] > 164) & (b[:, 0] < 181) & (np.abs(b[:, 1]) < 4.5) & (b[:, 2] > 7) & (b[:, 2] < 23)
        if cand.any(): m[cand] = trimesh.proximity.signed_distance(STAND, b[cand]) > -0.60
    return m
import trimesh; STAND = trimesh.load("a2/b6/sockets_v2/socket-STAND.stl")
def seams(d):
    import zipfile, re, collections
    raw = zipfile.ZipFile(f"{d}/fore.gcode.3mf").read("Metadata/plate_1.gcode").decode(errors="ignore")
    out = collections.defaultdict(list); xy = np.zeros(2); z = 0.; role = ""; inloop = False
    for l in raw.splitlines():
        if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); inloop = False; continue
        if l.startswith("; FEATURE:"): role = l.split(":", 1)[1].strip().lower(); inloop = False; continue
        if not l.startswith(("G1 ", "G0 ", "G2", "G3")): continue
        v = dict(re.findall(r"([XYE])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
        ext = "E" in v and float(v["E"]) > 0 and np.linalg.norm(n-xy) > 1e-9
        if role == "outer wall" and ext:
            if not inloop: out[z].append(xy.copy()); inloop = True
        elif np.linalg.norm(n-xy) > 1e-9: inloop = False
        xy = n
    return {k: np.array(v) for k, v in out.items()}
SA, SB = seams(V), seams(Rf)
a = read(V, .05); b = read(Rf, .05); a1 = read(V, .01); b1 = read(Rf, .01)
INJS = [float(x) for x in sys.argv[sys.argv.index("--inject-seam")+1:sys.argv.index("--inject-seam")+4]] if "--inject-seam" in sys.argv else None
if INJS is not None:   # c3: +0.08 over 3 layers x 2.0 centred on the variant's seam start nearest body point INJS
    tgt = np.array(INJS); best_z = None
    for z in sorted(SA):
        bb = body(SA[z], z); d = np.linalg.norm(bb-tgt, axis=1)
        if best_z is None or d.min() < best_z[1]: best_z = (z, d.min(), SA[z][np.argmin(d)])
    zl = sorted(SA); i0 = zl.index(best_z[0]); zs = zl[max(i0-1, 0): i0+2]; c0 = best_z[2]; pts = []
    for z in zs:
        cs = SA[z][np.argmin(np.linalg.norm(SA[z]-c0, axis=1))]; pts.append(cs.tolist())
        for D in (a, a1):
            P = D[z]; i0_ = np.argmin(np.linalg.norm(P-cs, axis=1)); cen = P.mean(0); nrm = (cs-cen)/np.linalg.norm(cs-cen)
            sel = np.linalg.norm(P-cs, axis=1) <= 1.0; P = P.copy(); P[sel] += 0.08*nrm; D[z] = P
    inj = dict(kind="c3 seam", layers=zs, seam_points_bed=pts, target_body=INJS, nearest_seam_dist=float(best_z[1]), offset=0.08, length=2.0)
Z = sorted(set(a) | set(b)); inj = inj if INJS is not None else None
if INJ is not None:   # c2: patch on the starboard skin (max body Y) at body X INJ, mid-height layers, path length 2.0 -> 3 layers
    cand = [z for z in Z if z in a and (lambda bb: ((np.abs(bb[:, 0]-INJ) < 1.0) & (bb[:, 1] > 5)).any())(body(a[z], z))]
    IO = float(sys.argv[sys.argv.index("--inj-off")+1]) if "--inj-off" in sys.argv else 0.08; IN = int(sys.argv[sys.argv.index("--inj-n")+1]) if "--inj-n" in sys.argv else 3; IL = float(sys.argv[sys.argv.index("--inj-len")+1]) if "--inj-len" in sys.argv else 2.0
    zs = cand[len(cand)//2: len(cand)//2+IN]; inj = dict(layers=zs, x=INJ, offset=IO, length=IL)
    for z in zs:
        for D in (a, a1):
            P = D[z]; bb = body(P, z); sel0 = (bb[:, 1] > 5)
            i0 = np.argmin(np.where(sel0, np.abs(bb[:, 0]-INJ), 1e9)); c = P[i0]
            sel = np.linalg.norm(P-c, axis=1) <= IL/2                      # IL mm patch of the wall around the point
            cen = P.mean(0); nrm = (c-cen)/np.linalg.norm(c-cen)            # outward (convex section) normal
            t = P[min(i0+1, len(P)-1)]-P[max(i0-1, 0)]; t /= (np.linalg.norm(t) or 1); n2 = np.array([-t[1], t[0]]); n2 *= np.sign(n2@nrm) or 1
            P = P.copy(); P[sel] += IO*n2; D[z] = P
n = 0; mx = 0.; one = 0; allx = []; bad = []; seamx = []; top = []; li = {z: i for i, z in enumerate(Z)}
for z in Z:
    if z not in a or z not in b: one += 1; continue
    q1 = cKDTree(b1[z]).query(a[z])[0]; q2 = cKDTree(a1[z]).query(b[z])[0]
    P = np.r_[a[z], b[z]]; q = np.r_[q1, q2]; keep = np.ones(len(P), bool); hi = q > .02
    if hi.any(): keep[hi] = ~sockmask(P[hi], z)       # cavity mask only matters for samples > 0.02
    n += int(keep.sum())
    if keep.any():
        for j in np.argsort(-np.where(keep, q, 0))[:3]:
            if q[j] > .055: top.append((float(q[j]), z, body(P[j:j+1], z)[0].round(2).tolist(), "var" if j < len(q1) else "ref"))
    mx = max(mx, float(q[keep].max()) if keep.any() else 0.)
    s = keep & (q > .02)
    if s.any():
        sp = np.r_[SA.get(z, np.zeros((0, 2))), SB.get(z, np.zeros((0, 2)))]
        nearseam = (cKDTree(sp).query(P[s])[0] <= 0.80) if len(sp) else np.zeros(s.sum(), bool)
        for p, d, ns in zip(P[s], q[s], nearseam):
            (seamx if ns else bad).append((li[z], p[0], p[1], d)); allx.append((li[z], p[0], p[1], d, body(p[None], z)[0]))
def chains(bad):
    run = {}; best = (0, None)
    for i in sorted(set(bad[:, 0].astype(int))) if len(bad) else []:
        cur = bad[bad[:, 0] == i]; prev = bad[bad[:, 0] == i-1]
        if len(prev):
            tr = cKDTree(prev[:, 1:3]); pr = np.array([run.get((i-1, j), 1) for j in range(len(prev))])
            for j, p in enumerate(cur):
                nb = tr.query_ball_point(p[1:3], 1.0); run[(i, j)] = 1+(max(pr[nb]) if nb else 0)
        else:
            for j in range(len(cur)): run[(i, j)] = 1
        for j in range(len(cur)):
            if run[(i, j)] > best[0]: best = (run[(i, j)], [round(float(Z[i]), 3), round(float(cur[j, 1]), 2), round(float(cur[j, 2]), 2)])
    return best
seamx = np.array(seamx) if seamx else np.zeros((0, 4)); sbest = chains(seamx)
bad = np.array(bad) if bad else np.zeros((0, 4))
# (iii) chains: link bad samples on layer i to layer i+1 within 1.0 XY; longest run of consecutive layers
run = {}; best = (0, None)
for i in sorted(set(bad[:, 0].astype(int))) if len(bad) else []:
    cur = bad[bad[:, 0] == i]; prev = bad[bad[:, 0] == i-1]
    if len(prev):
        tr = cKDTree(prev[:, 1:3]); pr = np.array([run.get((i-1, j), 1) for j in range(len(prev))])
        for j, p in enumerate(cur):
            nb = tr.query_ball_point(p[1:3], 1.0); run[(i, j)] = 1+(max(pr[nb]) if nb else 0)
    else:
        for j in range(len(cur)): run[(i, j)] = 1
    for j in range(len(cur)):
        if run[(i, j)] > best[0]: best = (run[(i, j)], [round(float(Z[i]), 3), round(float(cur[j, 1]), 2), round(float(cur[j, 2]), 2)])
# (i-a)/(i-b) over ALL samples > 0.02 (seam included)
L = np.array([r[0] for r in allx]) if allx else np.zeros(0, int); XY = np.array([[r[1], r[2]] for r in allx]) if allx else np.zeros((0, 2)); DV = np.array([r[3] for r in allx]) if allx else np.zeros(0)
BD = np.array([r[4] for r in allx]) if allx else np.zeros((0, 3)); multi = np.zeros(len(L), bool)
for i in sorted(set(L.tolist())):
    m = np.where(L == i)[0]
    for j in (i-1, i+1):
        o = np.where(L == j)[0]
        if len(o): multi[m] |= cKDTree(XY[o]).query(XY[m])[0] <= 1.0
mxa = float(DV[multi].max()) if multi.any() else 0.
events = []
for i in sorted(set(L[~multi].tolist())):
    m = np.where((L == i) & ~multi)[0]; T = cKDTree(XY[m]); lab_ = -np.ones(len(m), int); k = 0
    for s0 in range(len(m)):
        if lab_[s0] >= 0: continue
        st = [s0]; lab_[s0] = k
        while st:
            u = st.pop()
            for v in T.query_ball_point(XY[m][u], 1.0):
                if lab_[v] < 0: lab_[v] = k; st.append(v)
        k += 1
    for e in range(k):
        g = m[lab_ == e]; P_ = XY[g]; ext = float(max(np.linalg.norm(P_[:, None]-P_[None], axis=2).max(), 0.))
        jm = g[np.argmax(DV[g])]; events.append(dict(z=round(float(Z[i]), 3), max=round(float(DV[g].max()), 4), extent=round(ext, 3), n=int(len(g)), body=BD[jm].round(2).tolist()))
big = [e for e in events if e["max"] > 0.060]
c_ia = mxa <= 0.060; c_ib = all(e["max"] <= 0.080 and e["extent"] <= 1.0 for e in events) and len(big) <= 3; c_iii = best[0] < 3
ok = c_ia and c_ib and c_iii and one == 0
line = ("W-SKIN-v5 %s: outside the socket cavities (N, BR, BL, STAND, nose bay X 26.6-29.20%s); (i-a) multi-layer max %.4f (<= 0.060, seam incl.) %s; (i-b) isolated single-layer events %d, max %.4f (<= 0.080), max extent %.3f (<= 1.0), events > 0.060: %d (<= 3) %s %s; "
        "(iii) longest > 0.02 chain off-seam %d layers (< 3) %s at %s; seam-excluded %d (max %.4f); all-sample max %.4f; one-sided layers %d -> %s") % (lab, "" if BAY else ", bay NOT masked", mxa, "ok" if c_ia else "FAIL",
        len(events), max([e["max"] for e in events] or [0.]), max([e["extent"] for e in events] or [0.]), len(big), [(e["z"], e["max"], e["extent"], e["body"]) for e in big], "ok" if c_ib else "FAIL",
        best[0], "ok" if c_iii else "FAIL", best[1], len(seamx), float(seamx[:, 3].max()) if len(seamx) else 0., mx, one, "PASS" if ok else "FAIL")
print(line)
for t in sorted(top, reverse=True)[:6]: print("   top >0.055: d %.4f layer z %.2f body %s (%s)" % t)
if lab.startswith("ctl"):
    need = {"ctl-c2": not c_ia and not c_iii, "ctl-c3": not c_ia, "ctl-c4": not c_ib, "ctl-c5": not c_ia}.get(lab[:6], not ok)
    print(("NEGATIVE CONTROL OK W-SKIN-v5 %s" % lab) if need else "NEGATIVE CONTROL BROKEN W-SKIN-v5 %s" % lab)
json.dump(dict(line=line, inject=inj, max=mx, ia_max=mxa, events_big=big, n_events=len(events), longest_chain=[int(best[0]), best[1]], n_bad=len(bad), seam_excluded=len(seamx), seam_max=float(seamx[:, 3].max()) if len(seamx) else 0., seam_chain=[int(sbest[0]), sbest[1]]), open(f"a2/b10/wskin5-{lab}.json", "w"), indent=1, default=float)
