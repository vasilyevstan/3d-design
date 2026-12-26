"""air2 G-INSTALL-W / theta_install for the W pockets, read per layer on the P2 slice (amend3 W1.2 + item 6, budget <= 0.60 deg).

In P2 the W long flats are body-Y faces, i.e. LAYER PLANES (bed z = body Y - 21.819 on WR, -body Y - 21.819 on WL). The inboard datum
flat (WR -Y face at 29.56, WL +Y face at -29.56) is the pocket FLOOR in print (bed z 7.74), printed as the top of the material below.
Per-layer flatness read: at every station of the 3.00 straight (body x = axis +- 1.50, 0.05 step) and across the flat (body Z 18.0..21.3,
0.30 step), find the pocket air column (lowest layer from which the station is uncovered by every extrusion capsule
up to bed z 8.6) and take the top of the deposited layer below it = the deposited floor. Convert to body Y, fit Y = a + b x (least squares), and
theta_install = atan(|b|). Datum position check: |floor - CAD 29.56| <= one layer + 0.05 (0.17) at every station, else FAIL (no flat).
Controls (must FAIL): --n12 (the N12 P2 slice, the old W socket: no datum flat there) and --bump (one extra layer planted on the
datum at the outboard-X end, x > axis + 1.0: the deposited analogue of amend3's 0.05 bump, which the 0.12 layer grid quantises to 0 or
one layer).
usage: theta_w.py PKL LABEL [--n12] [--bump]"""
import sys, json, pickle, math, numpy as np
A = sys.argv; R, C = pickle.load(open(A[1], "rb")); LAB = A[2]
S = R if "--n12" in A else C
FR = json.load(open("p2/run1/pocket-info.json"))["frames"]
TRN = {"WR": np.array([87.013256, 86.359835, 0]), "WL": np.array([87.013256, 145.723194, 0])}
def b2bed(h, b): return np.asarray(b) @ np.array(FR[h]["R"]).T + np.array(FR[h]["t"]) + TRN[h]
def bed2b(h, p): return (np.asarray(p) - TRN[h] - np.array(FR[h]["t"])) @ np.array(FR[h]["R"])
AX = {"WR": (167.875, 31.14), "WL": (167.875, -31.14)}; YF = {"WR": 29.56, "WL": -29.56}; BUD = 0.60
zs = sorted(S)
def covered(segs, P):
    if not segs: return np.zeros(len(P), bool)
    a = np.array([s[4:6] for s in segs]); b = np.array([s[6:8] for s in segs]); w = np.array([s[2] for s in segs])
    d = b - a; L2 = np.maximum((d ** 2).sum(1), 1e-12)
    t = np.clip(((P[:, None, :] - a[None]) * d[None]).sum(2) / L2[None], 0, 1)
    q = a[None] + t[..., None] * d[None]
    return (np.sqrt(((P[:, None, :] - q) ** 2).sum(2)) <= w[None] / 2).any(1)
res = {}; ok = True
for h in ("WR", "WL"):
    xs = np.round(np.arange(AX[h][0] - 1.5, AX[h][0] + 1.5001, 0.05), 4); zb = np.round(np.arange(18.0, 21.3001, 0.30), 4)
    X, Z = np.meshgrid(xs, zb); B = np.c_[X.ravel(), np.full(X.size, YF[h]), Z.ravel()]
    P = b2bed(h, B)[:, :2]
    lo = P.min(0) - 1; hi = P.max(0) + 1
    LZ, CV = [], []
    for z in zs:
        if z < 6.5 or z > 8.6: continue
        segs = [s for s in S[z] if s[0] not in ("Support", "Support interface") and min(s[4], s[6]) < hi[0] and max(s[4], s[6]) > lo[0]
                and min(s[5], s[7]) < hi[1] and max(s[5], s[7]) > lo[1]]
        LZ.append(z); CV.append(covered(segs, P))
    LZ = np.array(LZ); CV = np.array(CV)            # layers x stations
    # the pocket air column: lowest layer L with the station uncovered on every layer from L up to bed z 8.6 (well inside the pocket);
    # the deposited floor is the top of the layer below L (sparse infill below the top shells is not the floor)
    floor = np.full(len(P), np.nan)
    for j in range(len(P)):
        k = len(LZ)
        while k > 0 and not CV[k - 1, j]: k -= 1
        if k == len(LZ) or k == 0: continue          # covered at the top (no pocket) or never covered
        floor[j] = LZ[k - 1]
    if "--bump" in A:
        fm = np.nanmedian(floor); end = (B[:, 0] > AX[h][0] + 1.0) & np.isfinite(floor)
        floor[end] = fm + 0.12                    # planted: one extra layer on the datum at the outboard-X end
    open_ = np.isfinite(floor)
    yb = np.array([bed2b(h, [[0, 0, f]])[0][1] if np.isfinite(f) else np.nan for f in floor])
    good = np.isfinite(yb) & open_
    pos = np.abs(yb - YF[h]); posok = good.all() and np.nanmax(pos) <= 0.17
    if good.sum() >= 2 and np.ptp(B[good, 0]) > 0:
        bcoef = np.polyfit(B[good, 0], yb[good], 1)[0]; th = math.degrees(math.atan(abs(bcoef)))
    else: th = float("nan")
    spread = float(np.nanmax(yb) - np.nanmin(yb)) if good.any() else float("nan")
    hok = posok and np.isfinite(th) and th <= BUD; ok &= hok
    lowk = good & (np.abs(yb - np.nanmedian(yb)) > 0.06)
    if lowk.any(): print("  %s %d/%d stations one layer off the median floor (dips if below): body x %.2f..%.2f, Z %.2f..%.2f, below=%s" % (h, lowk.sum(), good.sum(), B[lowk, 0].min(), B[lowk, 0].max(), B[lowk, 2].min(), B[lowk, 2].max(), bool(np.all(np.abs(yb[lowk]) < np.abs(np.nanmedian(yb))))))
    res[h] = (th, spread, float(np.nanmax(pos)) if good.any() else float("nan"), int(good.sum()), len(P), sorted(set(np.round(floor[good], 3))))
    print("%s %s datum flat (%s face, body Y %.2f): stations %d/%d, deposited floor layers (bed z) %s, body-Y spread %.3f, max |floor - CAD| %.3f, theta_install %.3f deg -> %s" % (
        LAB, h, "-Y" if h == "WR" else "+Y", YF[h], res[h][3], res[h][4], res[h][5], spread, res[h][2], th, "PASS" if hok else "FAIL"))
tag = " (N12 P2 slice)" if "--n12" in A else (" (one-layer bump planted)" if "--bump" in A else "")
print("GATE G-INSTALL-W theta_install P2 %s%s: %s (per-layer deposited flatness of the inboard datum flat over the 3.00 straight, <= %.2f deg): WR %.3f, WL %.3f" % (
    LAB, tag, "PASS" if ok else "FAIL", BUD, res["WR"][0], res["WL"][0]))
if tag: print("CONTROL G-INSTALL-W%s -> %s %s" % (tag, "FAIL" if not ok else "PASS", "NEGATIVE CONTROL OK" if not ok else "NEGATIVE CONTROL BROKEN"))
