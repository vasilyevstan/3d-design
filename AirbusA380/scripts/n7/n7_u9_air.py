"""u9 helper: vertical ray casting on the frozen airframe (g9s air = published N6 P1 body Fuselage-1..4, bbox-identical to
stl/Fuselage-*.stl turned -45 deg; P2 wings; engines, spars) and on unit meshes, without booleans.
first_up(T, xy, z0): lowest surface z >= z0 hit by the vertical ray from (x, y, z0) upward (inf if none)."""
from pathlib import Path
import numpy as np

G9 = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n5/gear/g9s")
_AIR = None


def tris_of(npz_or_vf):
    if isinstance(npz_or_vf, (str, Path)):
        d = np.load(npz_or_vf); v, f = d["v"], d["f"]
    else:
        v, f = npz_or_vf
    return np.asarray(v, float)[np.asarray(f, int)]


def air_tris():
    global _AIR
    if _AIR is None:
        ts = [tris_of(f) for f in sorted((G9/"air").glob("*.npz")) if not f.stem.startswith(("Stabilizer", "Tail"))]
        _AIR = np.concatenate(ts)
    return _AIR


def ndoors_tris():
    return tris_of(G9/"parts"/"N-doors.npz")


def crop(T, lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    mn, mx = T.min(1), T.max(1)
    k = (mx >= lo).all(1) & (mn <= hi).all(1)
    return T[k]


def hits(T, xy, cell=.25):
    """all vertical-line crossings: list per point of (z, nz sign) sorted by z."""
    xy = np.asarray(xy, float).reshape(-1, 2)
    out = [[] for _ in range(len(xy))]
    if not len(T) or not len(xy):
        return out
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    n = np.cross(b-a, c-a)
    keep = np.abs(n[:, 2]) > 1e-14
    T, n = T[keep], n[keep]
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    x0 = xy[:, 0].min(); y0 = xy[:, 1].min()
    ij = np.floor((xy-[x0, y0])/cell).astype(int)
    from collections import defaultdict
    buck = defaultdict(list)
    for p, (i, j) in enumerate(ij):
        buck[(i, j)].append(p)
    mn, mx = T[:, :, :2].min(1), T[:, :, :2].max(1)
    i0 = np.floor((mn-[x0, y0])/cell).astype(int); i1 = np.floor((mx-[x0, y0])/cell).astype(int)
    for t in range(len(T)):
        ps = []
        for i in range(i0[t, 0], i1[t, 0]+1):
            for j in range(i0[t, 1], i1[t, 1]+1):
                ps += buck.get((i, j), [])
        if not ps:
            continue
        P = xy[ps]
        A, B, C = a[t, :2], b[t, :2], c[t, :2]
        d = (B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1])
        l1 = ((B[1]-C[1])*(P[:, 0]-C[0])+(C[0]-B[0])*(P[:, 1]-C[1]))/d
        l2 = ((C[1]-A[1])*(P[:, 0]-C[0])+(A[0]-C[0])*(P[:, 1]-C[1]))/d
        l3 = 1-l1-l2
        e = -1e-12
        ok = (l1 >= e) & (l2 >= e) & (l3 >= e)
        if not ok.any():
            continue
        z = l1*a[t, 2]+l2*b[t, 2]+l3*c[t, 2]
        s = np.sign(n[t, 2])
        for q, zz in zip(np.asarray(ps)[ok], z[ok]):
            out[q].append((float(zz), s))
    for q in out:
        q.sort()
    return out


def first_after(T, xy, z0s):
    """per-point: lowest crossing z >= z0s[i] (inf if none)."""
    H = hits(T, xy)
    return np.array([min([z for z, s in h if z >= z0], default=np.inf) for h, z0 in zip(H, z0s)])


def frame(k):
    """orthonormal columns (e1, e2, k)."""
    k = np.asarray(k, float); k = k/np.linalg.norm(k)
    a = np.array([1., 0, 0]) if abs(k[0]) < .9 else np.array([0., 1, 0])
    e1 = np.cross(k, a); e1 /= np.linalg.norm(e1)
    return np.c_[e1, np.cross(k, e1), k]


def cast(T, O, k):
    """first hit of rays from origins O along k: returns hit points (nan rows if none) and distances."""
    B = frame(k); O = np.atleast_2d(np.asarray(O, float))
    Tl, Ol = T@B, O@B
    z = first_after(Tl, Ol[:, :2], Ol[:, 2])
    P = np.full_like(O, np.nan)
    ok = np.isfinite(z)
    P[ok] = (np.c_[Ol[ok, :2], z[ok]])@B.T
    return P, z-Ol[:, 2]


def fit_plane(T, c, k, half=.4, n=5, back=1.0):
    """plane of the first surface hit along k near point c (rays from c - back k over a half x half patch):
    returns (S centroid, unit normal oriented along k, rms, hit points)."""
    B = frame(k); g = np.linspace(-half, half, n)
    O = np.array([np.asarray(c, float)-back*B[:, 2]+a*B[:, 0]+b*B[:, 1] for a in g for b in g])
    P, _ = cast(T, O, B[:, 2]); P = P[np.isfinite(P).all(1)]
    S = P.mean(0); u, sv, vt = np.linalg.svd(P-S); nrm = vt[2]
    if nrm@B[:, 2] < 0:
        nrm = -nrm
    return S, nrm, float(sv[2]/np.sqrt(len(P))), P


def first_up(T, xy, z0=-1e9):
    """lowest crossing z >= z0 per point (inf if none)."""
    H = hits(T, xy)
    return np.array([min([z for z, s in h if z >= z0], default=np.inf) for h in H])


def lowest_entry(T, xy, zlo, zhi):
    """unit solid: lowest z in [zlo, zhi] where the upward ray ENTERS the solid (down-facing face, nz < 0);
    if the point is already inside the solid at zlo, returns zlo (flagged by the second array)."""
    H = hits(T, xy)
    z_out, inside = np.full(len(H), np.inf), np.zeros(len(H), bool)
    for q, h in enumerate(H):
        depth = 0
        for z, s in h:
            if z < zlo:
                depth += (1 if s < 0 else -1)
                continue
            if depth > 0:
                z_out[q] = zlo; inside[q] = True; break
            if z <= zhi and s < 0:
                z_out[q] = z; break
            depth += (1 if s < 0 else -1)
    return z_out, inside
