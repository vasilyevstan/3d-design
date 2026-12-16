"""c10 construction checks: compares two c10dump.py dumps (c9, c10). usage: python3 c10checks.py <c9.npz> <c10.npz> [R2 blend start]"""
import sys, json
import numpy as np

A, B = np.load(sys.argv[1]), np.load(sys.argv[2])
HOLD = float(sys.argv[3]) if len(sys.argv) > 3 else 62.25   # R2 blend start (c11 Build B: 61.75)
S, X = 1.0200238725679893, -1.5017904043197632
R2 = ["Boot lid tail panel", "Tail lamp bridge", "Tail shut strip", "Tail shut web", "Lid side shut web", "Lid side shut web.001",
      "Rear plate bezel", "Rear plate bezel.001", "Rear plate bezel.002", "Rear plate bezel.003", "Rear plate blank",
      "Plate mounting pad", "Boot lock"] + [s + " " + n for s in "LR" for n in ("smoked lamp lens", "upper optic", "upper optic.001",
      "lower optic", "lower optic.001", "rolled rear quarter", "tail corner under lid", "boot lid side rail", "boot gutter web",
      "boot gutter landing")]


def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)
def tail_dx(x): return -1.50 * smooth((x - HOLD) / (66.84 - HOLD))


print("== R1 tracks (outer contour at the part's 25/50/75 % heights; resampled at 0.05 mm)")
for n in ("Rear bumper cover", "Rear bumper rubber moulding", "Rear bumper rubbing strip"):
    for zi in range(3):
        P = B[f"track|{n}|{zi}"]; P = P[~np.isnan(P[:, 0])]
        P = P[np.argsort(np.arctan2(P[:, 1], P[:, 0] - 40))]
        out = []
        for sgn in (1, -1):
            Q = P[P[:, 1] * sgn >= 0][:, :2] * [1, sgn]; Q = Q[np.argsort(Q[:, 1])] if False else Q
            Q = Q[np.argsort(np.arctan2(Q[:, 1], Q[:, 0] - 40))]
            d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]; s = np.arange(0, d[-1], .05)
            R = np.c_[np.interp(s, d, Q[:, 0]), np.interp(s, d, Q[:, 1])]
            T = np.diff(R, axis=0); ang = np.degrees(np.unwrap(np.arctan2(T[:, 1], T[:, 0])))
            step = np.abs(np.diff(ang)); dx = np.diff(R[:, 0])
            sel = R[:-1, 0] > 58.5   # the tail and corner (the arch end is end_at_arch's, not R1's)
            rev = float(max(dx[sel].max(), 0)); cen = R[np.abs(R[:, 1]) <= 1.0, 0]
            out.append((sgn, float(step[sel[:-1]].max()), float(R[1:-1][sel[:-1]][np.argmax(step[sel[:-1]])][1]), rev,
                        float(cen.min()) if len(cen) else np.nan, float(cen.max()) if len(cen) else np.nan))
        z = float(np.nanmean(B[f"track|{n}|{zi}"][:, 2]))
        for sgn, st, yst, rev, c0, c1 in out:
            print(f"  {n:30s} z {z:6.2f} side {'+' if sgn > 0 else '-'}: max tangent step {st:.2f} deg at |y| {abs(yst):.2f}; "
                  f"aft reversal {rev:.4f}; centre |y|<=1 x {c0:.6f}..{c1:.6f}")
print("== R1 strip end at the arch (x < 58): vertices equal to c9")
for n in ("Rear bumper rubbing strip", "Rear bumper rubber moulding", "Rear bumper cover"):
    a, b = A["base|" + n], B["base|" + n]
    if a.shape == b.shape:
        m = a[:, 0] < 56.5; print(f"  {n}: {int(m.sum())} vertices x < 56.5, max move {np.abs(a[m] - b[m]).max():.2e}")
    else: print(f"  {n}: vertex count {a.shape} -> {b.shape}")
a, b = A["base|L rear door rubbing strip"], B["base|L rear door rubbing strip"]; print(f"  L rear door rubbing strip max move {np.abs(a - b).max():.2e}")
# pipe burial: the top of the inlet ring against the cover's underside straight above/below it
W, T = B["evW|Tailpipe"], B["evT|Tailpipe"]; bw = B["base|Tailpipe"]; xin = bw[:, 0].min()
ring = bw[np.abs(bw[:, 0] - xin) < 1e-5]; top = ring[np.argmax(ring[:, 2])]
CW, CT = B["evW|Rear bumper cover"], B["evT|Rear bumper cover"]


def zhits(W, T, x, y):
    out = []
    for t in T:
        p = W[t]; d = np.c_[p[:, 0] - x, p[:, 1] - y]
        a0 = np.cross(d[1] - d[0], -d[0]); a1 = np.cross(d[2] - d[1], -d[1]); a2 = np.cross(d[0] - d[2], -d[2])
        if (a0 >= 0 and a1 >= 0 and a2 >= 0) or (a0 <= 0 and a1 <= 0 and a2 <= 0):
            M = np.array([[p[1, 0] - p[0, 0], p[2, 0] - p[0, 0]], [p[1, 1] - p[0, 1], p[2, 1] - p[0, 1]]])
            try: u, v = np.linalg.solve(M, [x - p[0, 0], y - p[0, 1]])
            except np.linalg.LinAlgError: continue
            out.append(p[0, 2] + u * (p[1, 2] - p[0, 2]) + v * (p[2, 2] - p[0, 2]))
    return sorted(out)


near = CT[np.any(np.abs(CW[CT][:, :, 0] - top[0]) < 3, axis=1) & np.any(np.abs(CW[CT][:, :, 1] - top[1]) < 3, axis=1)]
for lab, D in (("c10", B), ("c9", A)):
    bw = D["base|Tailpipe"]; xin = bw[:, 0].min(); ring = bw[np.abs(bw[:, 0] - xin) < 1e-5]; top = ring[np.argmax(ring[:, 2])]
    CW, CT = D["evW|Rear bumper cover"], D["evT|Rear bumper cover"]
    near = CT[np.any(np.abs(CW[CT][:, :, 0] - top[0]) < 4, axis=1) & np.any(np.abs(CW[CT][:, :, 1] - top[1]) < 4, axis=1)]
    zs = zhits(CW, near, top[0], top[1])
    below = [z for z in zs if z <= top[2]]
    inside = len([z for z in zs if z > top[2]]) % 2 == 1
    print(f"  {lab} pipe inlet x {xin:.3f} (design {(xin - X) / S:.4f}), ring top z {top[2]:.3f}; cover surfaces at that x,y z {np.round(zs, 3).tolist()}; "
          f"top inside cover {inside}; burial (top - lowest cover surface) {((top[2] - min(zs)) / S) if zs else float('nan'):.3f} design")
    # the pipe column through its length: where the pipe's top first enters the cover
    for xx in np.arange(xin, xin + 4.0, .25):
        zs = zhits(CW, CT[np.any(np.abs(CW[CT][:, :, 0] - xx) < 3, axis=1)], xx, top[1])
        if zs and min(zs) < top[2]: print(f"     pipe top enters the cover at x {xx:.2f} (cover underside z {min(zs):.3f}, pipe top {top[2]:.3f}, {(top[2] - min(zs)) / S:.3f} design)"); break
print("== R2 x-map: per object, c9 base vertices vs c10")
worst = dict(hold=0, dy=0, dz=0, map=0)
for n in R2:
    a, b = A.get("base|" + n), B.get("base|" + n)
    if a is None or b is None: print("  missing", n); continue
    if a.shape != b.shape: print("  vertex count differs", n, a.shape, b.shape); continue
    hold = a[:, 0] <= HOLD; e = b - a
    w = dict(hold=float(np.abs(e[hold]).max()) if hold.any() else 0., dy=float(np.abs(e[:, 1]).max()), dz=float(np.abs(e[:, 2]).max()),
             map=float(np.abs(e[:, 0] - tail_dx(a[:, 0])).max()))
    for k in w: worst[k] = max(worst[k], w[k])
    print(f"  {n:28s} n {len(a):5d} held {int(hold.sum()):5d} max|d| held {w['hold']:.1e} dy {w['dy']:.1e} dz {w['dz']:.1e} "
          f"map err {w['map']:.1e} dx range {e[:, 0].min():+.3f}..{e[:, 0].max():+.3f}")
print("  worst", worst, "PASS" if max(worst.values()) <= 1e-4 else "FAIL")
print("== R2 side-view top line: tangent against c9 at the homologous station (x 60..69)")
for n in ("L rolled rear quarter", "R rolled rear quarter", "Boot lid tail panel"):
    a, b = A["top|" + n], B["top|" + n]
    a = a[~np.isnan(a[:, 1])]; b = b[~np.isnan(b[:, 1])]
    xs = np.arange(60.5, 68.5, .05); xb = xs + tail_dx(xs)
    za, zb = np.interp(xs, a[:, 0], a[:, 1]), np.interp(xb, b[:, 0], b[:, 1])
    ta = np.degrees(np.arctan2(np.diff(za), np.diff(xs))); tb = np.degrees(np.arctan2(np.diff(zb), np.diff(xb)))
    d = np.abs(tb - ta); k = np.argmax(d); sb = np.abs(np.diff(tb)).max(); sa = np.abs(np.diff(ta)).max()
    dzm = np.abs(zb - za).max()
    print(f"  {n:22s} max |tangent c10 - c9| {d[k]:.2f} deg at c9 x {xs[k]:.2f}; largest step between 0.05 stations c10 {sb:.2f} / c9 {sa:.2f} deg; max |dz| {dzm:.4f}")
print("== R2 lid-shut sections (c9 x 67.6/67.85/68.1; c10 at x - 1.50): first-hit depths, new daylight = deeper by > 0.05")
for xs in (67.6, 67.85, 68.1):
    va, vb = A[f"secv|{xs}"], B[f"secv|{xs}"]; la, lb = A[f"secl|{xs}"], B[f"secl|{xs}"]
    dv = vb[:, 1] - va[:, 1]; dl = lb[:, 2] - la[:, 2]
    nv = int(np.sum(dv < -.05)); nl = int(np.sum(dl < -.05))
    print(f"  x {xs}: vertical rays deeper in c10 {nv} (max {(-dv).max():.3f}), lateral rays deeper {nl} (max {(-dl).max():.3f})")
