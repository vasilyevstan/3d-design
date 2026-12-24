"""C05-WSKIN-7 G-WALL 2c input: deposited centre-line samples of outer wall / inner wall / gap infill (any extrusion of these roles, E > 0),
0.05 along the path (G2/G3 expanded at 0.05), mapped bed -> body with the per-side affine fitted on the wskin7 dump pairs (ECbed <-> BC),
side by nearest dump sample.  usage: anyrole.py GCODE3MF:PLATE DUMP.npz WHICH(C|R) OUT.npz"""
import sys, re, math, zipfile, numpy as np
from scipy.spatial import cKDTree
g, DUMP, WH, OUT = sys.argv[1:5]; D = np.load(DUMP)
B, E = (D["BC"], D["ECbed"]) if WH == "C" else (D["BR"], D["ERbed"])
fz, kp = g.rsplit(":", 1); raw = zipfile.ZipFile(fz).read("Metadata/plate_%s.gcode" % kp).decode(errors="ignore")
ROLES = {"outer wall": 0, "inner wall": 1, "gap infill": 2}; rows = []; xy = np.zeros(2); z = 0.; role = None; w = 0.42
for l in raw.splitlines():
    if l.startswith("; Z_HEIGHT:"): z = round(float(l.split(":")[1]), 3); continue
    if l.startswith("; LINE_WIDTH:"): w = float(l.split(":")[1]); continue
    if l.startswith("; FEATURE:"): role = ROLES.get(l.split(":", 1)[1].strip().lower()); continue
    if not l.startswith(("G1 ", "G0 ", "G2 ", "G3 ")): continue
    v = dict(re.findall(r"([XYEIJ])([-\d.]+)", l.split(";")[0])); n = np.array([float(v.get("X", xy[0])), float(v.get("Y", xy[1]))])
    if role is not None and "E" in v and float(v["E"]) > 0 and np.linalg.norm(n - xy) > 1e-9:
        if l.startswith(("G2", "G3")):
            c = xy + np.array([float(v.get("I", 0)), float(v.get("J", 0))]); r = np.linalg.norm(xy - c); cw = l.startswith("G2")
            a0 = math.atan2(*(xy - c)[::-1]); a1 = math.atan2(*(n - c)[::-1]); da = (a1 - a0) % (2 * math.pi); da = da - 2 * math.pi if cw else da
            k = max(2, int(abs(da) * r / 0.05) + 1); ang = a0 + da * np.linspace(0, 1, k); P = c + r * np.c_[np.cos(ang), np.sin(ang)]
        else: P = np.r_[[xy], [n]]
        for p0, p1 in zip(P[:-1], P[1:]):
            L = np.linalg.norm(p1 - p0); k = max(2, int(L / 0.05) + 2); s = np.linspace(0, 1, k)
            Q = p0 + (p1 - p0) * s[:, None]; rows.append(np.c_[Q, np.full(len(Q), z), np.full(len(Q), role), np.full(len(Q), w)])
    xy = n
S = np.concatenate(rows); bed = S[:, :3]
side = np.sign(B[:, 1]); sides = [0] if abs(np.ptp(B[:, 1])) < 1 or np.all(E[:, 2] == B[:, 2]) else [-1, 1]
body = np.full((len(S), 3), np.nan); near = cKDTree(E[:, :3]).query(bed, distance_upper_bound=5.0)
ok = np.isfinite(near[0]); lab = np.zeros(len(S)); lab[ok] = side[near[1][ok]]
for sd in sides:
    m = np.ones(len(B), bool) if sd == 0 else side == sd
    M, *_ = np.linalg.lstsq(np.c_[E[m, :3], np.ones(m.sum())], B[m], rcond=None)
    r = np.abs(np.c_[E[m, :3], np.ones(m.sum())] @ M - B[m]).max(); print("FIT bed->body side %d residual %.2e" % (sd, r))
    t = ok if sd == 0 else ok & (lab == sd); body[t] = np.c_[bed[t], np.ones(t.sum())] @ M
k = np.isfinite(body[:, 0]); print("anyrole %s %s: %d samples (%d near the dump), roles %s" % (g, WH, len(S), k.sum(), np.bincount(S[k, 3].astype(int)).tolist()))
np.savez_compressed(OUT, B=body[k], Z=np.round(bed[k, 2], 3), role=S[k, 3], w=S[k, 4])
