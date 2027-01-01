"""Rear-quarter shoulder shading normals (Step 172 B).

With the 17.5 deg paint (paint2) the upper rear quarter's shoulder (normal elevation ~15-40 deg) sits on the env's haze
band, so 2-4 mm undulations of its corner normals (vertex-normal variation of ~1-2 deg; position deviation from a fair
surface only 0.01-0.03 mm, below print resolution) show as a blotchy light band from the C-pillar foot to the lid corner.
Moving the vertices toward a fair surface (tried: 0.08 mm max) left most of it, so this step keeps every vertex and
sets the shading (custom corner) normals of the shoulder's outer skin to those of a fair C2 surface y(x, z) fitted per
side to the same vertices (uniform cubic tensor B-spline with a bending weight), blended by a C2 fade that is zero at the
rear door shut, the lid edge / C-pillar foot, the waist, the filler door and the tail. paint2 reads corner normals,
so run this after bootwarp and before bumperplan/paint2. Numbers in agents/ref/quarternormals.json.

    Blender -b IN.blend --python-exit-code 1 -P quarternormals.py -- OUT.blend
"""
import json, os, sys
import bpy
import numpy as np

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'agents', 'ref', 'quarternormals.json')))


def sstep(a, b, v):
    """C2 smootherstep, 0 at a and 1 at b (a > b allowed)."""
    t = np.clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * t * (t * (6 * t - 15) + 10)


def bsp(t, n):
    i = np.clip(np.floor(t).astype(int), 0, n - 4)
    u = t - i
    w = np.stack([(1 - u) ** 3 / 6, (3 * u ** 3 - 6 * u ** 2 + 4) / 6, (-3 * u ** 3 + 3 * u ** 2 + 3 * u + 1) / 6, u ** 3 / 6], 1)
    return i[:, None] + np.arange(4), w


class Spline:
    """Uniform cubic tensor B-spline y(x, z), least squares with a bending regulariser."""

    def __init__(s, box, hx, hz):
        s.x0, s.z0, s.hx, s.hz = box[0], box[2], hx, hz
        s.nx = int(np.ceil((box[1] - box[0]) / hx)) + 3
        s.nz = int(np.ceil((box[3] - box[2]) / hz)) + 3

    def basis(s, x, z):
        ix, wx = bsp((x - s.x0) / s.hx, s.nx)
        iz, wz = bsp((z - s.z0) / s.hz, s.nz)
        idx = (ix[:, :, None] * s.nz + iz[:, None, :]).reshape(len(x), 16)
        return idx, (wx[:, :, None] * wz[:, None, :]).reshape(-1, 16)

    def fit(s, x, z, y, lamx, lamz):
        n = s.nx * s.nz
        idx, w = s.basis(x, z)
        A = np.zeros(n * n); b = np.zeros(n)
        for k in range(16):
            np.add.at(b, idx[:, k], w[:, k] * y)
            for l in range(16):
                np.add.at(A, idx[:, k] * n + idx[:, l], w[:, k] * w[:, l])
        A = A.reshape(n, n)
        rows = []
        for a in range(s.nx):
            for c in range(s.nz):
                if a + 2 < s.nx:
                    rows.append([(a * s.nz + c, lamx), ((a + 1) * s.nz + c, -2 * lamx), ((a + 2) * s.nz + c, lamx)])
                if c + 2 < s.nz:
                    rows.append([(a * s.nz + c, lamz), (a * s.nz + c + 1, -2 * lamz), (a * s.nz + c + 2, lamz)])
        R = np.zeros((len(rows), n))
        for r, row in enumerate(rows):
            for j, v in row:
                R[r, j] = v
        s.c = np.linalg.solve(A + (len(x) / n) * (R.T @ R) + 1e-9 * np.eye(n), b)
        return s

    def ev(s, x, z):
        idx, w = s.basis(x, z)
        return (w * s.c[idx]).sum(1)


def outer_mask(x, y, z, th, hb):
    """True for the outermost skin (drops gutters/flanges behind the panel)."""
    key = np.floor((x - x.min()) / hb).astype(np.int64) * 100000 + np.floor((z - z.min()) / hb).astype(np.int64)
    o = np.lexsort((-y, key)); k = key[o]
    first = np.r_[True, k[1:] != k[:-1]]
    top = np.empty(len(x)); grp = np.cumsum(first) - 1
    top[o] = y[o][first][grp]
    dep = top - y
    return dep < hb + hb * np.abs(np.tan(np.radians(np.clip(th, -80, 80)))), dep


def arr(seq, attr, n, k=3, dt=np.float64):
    a = np.empty(n * k, dt); seq.foreach_get(attr, a); return a.reshape(n, k) if k > 1 else a


def unit(a):
    return a / (np.linalg.norm(a, axis=1, keepdims=True) + 1e-12)


def main():
    out = sys.argv[sys.argv.index('--') + 1]; p = CFG
    o = bpy.data.objects['body']; me = o.data; M = np.array(o.matrix_world)
    assert not o.modifiers and not me.has_custom_normals, 'body has modifiers or custom normals already'
    nv, nl = len(me.vertices), len(me.loops); R = np.linalg.inv(M[:3, :3]).T
    co = arr(me.vertices, 'co', nv) @ M[:3, :3].T + M[:3, 3]
    vn = unit(arr(me.vertex_normals, 'vector', nv) @ R.T)
    cn = unit(arr(me.corner_normals, 'vector', nl) @ R.T)
    lv = arr(me.loops, 'vertex_index', nl, 1, np.int64)
    W = np.zeros(nv); NF = np.zeros((nv, 3)); info = {}
    for side in (1, -1):
        y = co[:, 1] * side; ny = vn[:, 1] * side; x, z = co[:, 0], co[:, 2]
        ii = np.nonzero((y > 0) & (ny > 0.1) & (x > 34) & (x < p['x1'] + 1) & (z > p['z0'] - 0.5) & (z < 33))[0]
        xs, ys, zs = x[ii], y[ii], z[ii]
        th = np.degrees(np.arcsin(np.clip(vn[ii, 2], -1, 1)))
        outer, dep = outer_mask(xs, ys, zs, th, p['outer_bin'])
        zt = np.interp(xs, p['lid_edge_x'], p['lid_edge_z']); sx = np.interp(zs, p['shut_z'], p['shut_xz'])
        rf = np.hypot(xs - p['filler'][0], zs - p['filler'][1])
        ok = outer & (dep < p['outer_bin']) & (ny[ii] > p['nymin']) & (np.abs(vn[ii, 0]) < p['nxmax']) & (th < p['thmax']) \
            & (zs < zt - p['top']) & (zs > p['z0'] - 0.3) & (xs > sx + 0.6) & (xs < p['x1'] + 0.5) & (rf > p['filler'][2])
        S = Spline((34.5, p['x1'] + 1.0, p['z0'] - 0.6, 33), p['hx'], p['hz']).fit(xs[ok], zs[ok], ys[ok], p['lam'], p['lam'])
        h = 0.01; fx = (S.ev(xs + h, zs) - S.ev(xs - h, zs)) / (2 * h); fz = (S.ev(xs, zs + h) - S.ev(xs, zs - h)) / (2 * h)
        n = np.c_[-fx, np.ones(len(xs)), -fz]; n[:, 1] *= side; n = unit(n)
        w = sstep(sx + 0.6, sx + 0.6 + p['sf'], xs) * sstep(p['x1'], p['x1'] - p['xf'], xs) * sstep(p['z0'], p['z0'] + p['zf'], zs) \
            * sstep(zt - p['top'], zt - p['top'] - p['tf'], zs) * sstep(p['filler'][2], p['filler'][3], rf) * ok
        W[ii] = w; NF[ii] = n
        ang = np.degrees(np.arccos(np.clip((n * vn[ii]).sum(1), -1, 1)))
        info['L' if side > 0 else 'R'] = dict(verts=int((w > 0).sum()), fit_rms_mm=round(float(np.sqrt(np.mean((S.ev(xs, zs) - ys)[ok] ** 2))), 4),
                                               dn_p99_deg=round(float(np.percentile(ang[w > 0.99], 99)), 2), x_min=round(float((xs - sx)[w > 0].min()), 3))
    smooth = np.degrees(np.arccos(np.clip((cn * vn[lv]).sum(1), -1, 1))) < p['smooth_deg']
    wl = W[lv] * smooth; k = wl > 0
    new = cn.copy(); new[k] = unit((1 - wl[k, None]) * cn[k] + wl[k, None] * NF[lv[k]])
    lo = unit(new @ np.linalg.inv(R).T); lo[~k] = 0.0          # zero = keep the automatic normal
    me.normals_split_custom_set([tuple(v) for v in lo]); me.update()
    info['loops'] = int(k.sum())
    print('QUARTERNORMALS', json.dumps(info), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)


if __name__ == '__main__':
    main()
