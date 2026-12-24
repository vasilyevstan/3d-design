"""B7 W-SKIN v3: deposited outer-wall paths, variant vs the no-modifier slice, whole fore part, outside the socket cavities (N, BR, BL;
body xy profile bounds +0.60, z mouth-0.3..roof+0.3).  (i) max deviation <= 0.060;  (iii) no cluster: no sample > 0.02 may have
another > 0.02 within 1.0 mm XY on >= 2 adjacent layers (a chain over >= 3 consecutive layers, links <= 1.0 XY layer to layer).
Sample count reported for information.
usage: wskin3.py VAR_DIR REF_DIR LABEL [--inject X0]   (--inject: c2, +0.08 outward normal offset on one outer-wall patch 3 layers x 2.0 at body X0)"""
import sys, json, numpy as np
from scipy.spatial import cKDTree
V, Rf, lab = sys.argv[1:4]; INJ = float(sys.argv[sys.argv.index("--inject")+1]) if "--inject" in sys.argv else None
src = open("work/wskin.py").read(); ns = {}; exec(src.split("a = read(V")[0].replace("V, Rf, lab = sys.argv[1:4]", ""), ns); read = ns["read"]
pl = json.load(open(f"{V}/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); off = np.array(pl["bed_offset"])
S = json.load(open("a2/b6/sockets_v2/sockets.json"))["sockets"]
def body(P, z): return (np.c_[P, np.full(len(P), z)]-off)@RB.T
def sockmask(P, z):
    b = body(P, z); m = np.zeros(len(P), bool)
    for k in ("N", "BR", "BL"):
        s = S[k]; x0, y0, x1, y1 = s["profile_bounds"]
        m |= (b[:, 0] > x0-.6) & (b[:, 0] < x1+.6) & (b[:, 1] > y0-.6) & (b[:, 1] < y1+.6) & (b[:, 2] > s["mouth_first_body_z"]-.3) & (b[:, 2] < s["roof_z"]+.3)
    if "--no-stand-mask" not in sys.argv and m.size:   # the stand socket is a socket cavity too (hole walls print as 'outer wall'): samples within 0.60 of socket-STAND.stl
        cand = ~m & (b[:, 0] > 164) & (b[:, 0] < 181) & (np.abs(b[:, 1]) < 4.5) & (b[:, 2] > 7) & (b[:, 2] < 23)
        if cand.any(): m[cand] = trimesh.proximity.signed_distance(STAND, b[cand]) > -0.60
    return m
import trimesh; STAND = trimesh.load("a2/b6/sockets_v2/socket-STAND.stl")
a = read(V, .05); b = read(Rf, .05); a1 = read(V, .01); b1 = read(Rf, .01)
Z = sorted(set(a) | set(b)); inj = None
if INJ is not None:   # c2: patch on the starboard skin (max body Y) at body X INJ, mid-height layers, path length 2.0 -> 3 layers
    cand = [z for z in Z if z in a and (lambda bb: ((np.abs(bb[:, 0]-INJ) < 1.0) & (bb[:, 1] > 5)).any())(body(a[z], z))]
    zs = cand[len(cand)//2: len(cand)//2+3]; inj = dict(layers=zs, x=INJ, offset=0.08, length=2.0)
    for z in zs:
        for D in (a, a1):
            P = D[z]; bb = body(P, z); sel0 = (bb[:, 1] > 5)
            i0 = np.argmin(np.where(sel0, np.abs(bb[:, 0]-INJ), 1e9)); c = P[i0]
            sel = np.linalg.norm(P-c, axis=1) <= 1.0                       # 2.0 mm patch of the wall around the point
            cen = P.mean(0); nrm = (c-cen)/np.linalg.norm(c-cen)            # outward (convex section) normal
            t = P[min(i0+1, len(P)-1)]-P[max(i0-1, 0)]; t /= (np.linalg.norm(t) or 1); n2 = np.array([-t[1], t[0]]); n2 *= np.sign(n2@nrm) or 1
            P = P.copy(); P[sel] += 0.08*n2; D[z] = P
n = 0; mx = 0.; one = 0; bad = []; li = {z: i for i, z in enumerate(Z)}
for z in Z:
    if z not in a or z not in b: one += 1; continue
    q1 = cKDTree(b1[z]).query(a[z])[0]; q2 = cKDTree(a1[z]).query(b[z])[0]
    P = np.r_[a[z], b[z]]; q = np.r_[q1, q2]; keep = np.ones(len(P), bool); hi = q > .02
    if hi.any(): keep[hi] = ~sockmask(P[hi], z)       # cavity mask only matters for samples > 0.02
    n += int(keep.sum()); mx = max(mx, float(q[keep].max()) if keep.any() else 0.)
    s = keep & (q > .02)
    for p, d in zip(P[s], q[s]): bad.append((li[z], p[0], p[1], d))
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
c_i = mx <= 0.060; c_iii = best[0] < 3
ok = c_i and c_iii and one == 0
line = ("W-SKIN-v3 %s: outside the socket cavities (N, BR, BL, STAND%s), (i) max %.4f (<= 0.060) %s; (iii) longest > 0.02 chain %d layers within 1.0 XY (< 3) %s at %s; "
        "info: %d of %d samples > 0.02; one-sided layers %d -> %s") % (lab, "" if "--no-stand-mask" not in sys.argv else " NOT masked", mx, "ok" if c_i else "FAIL", best[0], "ok" if c_iii else "FAIL", best[1], len(bad), n, one, "PASS" if ok else "FAIL")
print(line)
if lab.startswith("ctl"):
    need = (not c_i and not c_iii) if lab.startswith("ctl-c2") else not ok
    print(("NEGATIVE CONTROL OK W-SKIN-v3 %s" % lab) if need else "NEGATIVE CONTROL BROKEN W-SKIN-v3 %s" % lab)
json.dump(dict(line=line, inject=inj, max=mx, longest_chain=[int(best[0]), best[1]], n_bad=len(bad)), open(f"a2/wskin3-{lab}.json", "w"), indent=1, default=float)
