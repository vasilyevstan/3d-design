"""B6: W-SKIN with the differing samples split into socket cavities (body xy within the socket profile bounds + 0.60, body z from the mouth
level - 0.3 to the roof + 0.3; N, BR, BL; socket walls are 'Outer wall' loops in Bambu) and skin (everything else).
usage: wskin_sock.py VAR_DIR REF_DIR LABEL   (the place spec of VAR_DIR maps bed -> body)"""
import sys, json, numpy as np, runpy
from scipy.spatial import cKDTree
V, Rf, lab = sys.argv[1:4]
W = runpy.run_path("work/wskin.py", run_name="lib") if False else None
src = open("work/wskin.py").read(); ns = {}; exec(src.split("a = read(V")[0].replace("V, Rf, lab = sys.argv[1:4]", ""), ns); read = ns["read"]
pl = json.load(open(f"{V}/a0-spec.json"))["place"]["fore"]; RB = np.array(pl["bed_rot_body_to_bed"]); off = np.array(pl["bed_offset"])
S = json.load(open("a2/b6/sockets_v2/sockets.json"))["sockets"]
def sockmask(P, z):
    body = (np.c_[P, np.full(len(P), z)]-off)@RB.T; m = np.zeros(len(P), bool)
    for k in ("N", "BR", "BL"):
        s = S[k]; x0, y0, x1, y1 = s["profile_bounds"]
        m |= (body[:, 0] > x0-.6) & (body[:, 0] < x1+.6) & (body[:, 1] > y0-.6) & (body[:, 1] < y1+.6) & (body[:, 2] > s["mouth_first_body_z"]-.3) & (body[:, 2] < s["roof_z"]+.3)
    return m
a = read(V, .05); b = read(Rf, .05); a1 = read(V, .01); b1 = read(Rf, .01)
sk = so = 0; mxk = mxo = 0.; one = 0; lay = []
for z in sorted(set(a) | set(b)):
    if z not in a or z not in b: one += 1; continue
    q1 = cKDTree(b1[z]).query(a[z])[0]; q2 = cKDTree(a1[z]).query(b[z])[0]
    P = np.r_[a[z], b[z]]; q = np.r_[q1, q2]; bad = q > .02; ms = sockmask(P, z)
    k1 = int((bad & ~ms).sum()); k2 = int((bad & ms).sum()); sk += k1; so += k2
    if k1: mxk = max(mxk, float(q[bad & ~ms].max())); lay.append((z, k1))
    if k2: mxo = max(mxo, float(q[bad & ms].max()))
line = "W-SKIN-SOCK %s: skin (outside the socket cavities) %d samples > 0.02, max %.4f, layers %d; socket-cavity walls %d samples > 0.02, max %.4f; one-sided layers %d -> skin %s" % (lab, sk, mxk, len(lay), so, mxo, one, "PASS" if sk == 0 and one == 0 else "FAIL")
print(line); json.dump(dict(line=line, skin_layers=lay), open(f"a2/wskin-sock-{lab}.json", "w"), indent=1)
