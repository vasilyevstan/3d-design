"""P2 rear spoiler packet (Amendments 6-8, v2): rolled boot-lid trailing edge ending blunt
at the existing corner shut.

Deterministic and base-agnostic (coordinates, not indices). Reads a base .blend, edits only
the tail-lid region of object `body` inboard of the corner shut, writes a new .blend.

  Blender -b BASE.blend --python-exit-code 1 -P spoiler.py -- OUT.blend [--radius 1.4]
          [--dump OUT.npz]

Profile at every y (section in x-z, s = E(y) - x measured inboard from the smoothed
trailing-edge curve E):
  lid band  R <= s < R+1.15 : lid lowered by up to DROP with a G1 smoothstep;
  roll      s < R, z >= zc  : radial projection onto the quarter-round of radius R,
                              centre (E-R, zc), crest z = zc + R;
  face      29 <= z < zc    : face pulled onto E with a vertical tangent at zc.
The roll is full strength across the whole lid and ends blunt at the corner shut. The shut
groove (found from the Graphite faces) is carried with the rolled lid surface so it keeps its
depth; a 0.3 mm lip band of the quarter follows with the displacement capped at 0.3 mm, so
the panels stay flush and the shut stays one fair curve. The quarter beyond that band is
untouched. The shut keeps the base's line (A8: the roll alone lowers its top end on white-3).
"""
import sys
import numpy as np

R_DEF = 1.4
LID_FADE = 1.15          # G1 stitch band width (crest -> x 69.5 at y 0)
E_FACE0 = 72.05          # face top x at y 0 (binding)
CREST_Z0 = 31.1          # crest height at y 0 (binding, R 1.4)
FACE_Z0 = 29.0           # tail face untouched below this
G_WALL = 0.046           # quarter-side groove wall width (floor edge -> quarter lip), RQ119
G_LIP = 0.06             # lid-side groove wall width (lid lip -> floor edge), RQ119
Q_BAND = 0.30            # quarter lip band outboard of the groove (lead v2 (a): <= 0.3 mm there)
Q_SAT0, Q_CAP = 0.20, 0.30   # quarter-band displacement: identity to 0.20, saturating below 0.30
SHUT_BOX = dict(x0=68.5, y0=19.0, y1=20.6, z0=27.3, z1=31.3)
REGION = dict(x0=66.0, ymax=21.6, z0=26.8, z1=32.6)


def ss(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def in_region(v):
    return ((v[:, 0] > REGION['x0']) & (np.abs(v[:, 1]) < REGION['ymax'])
            & (v[:, 2] > REGION['z0']) & (v[:, 2] < REGION['z1']))


# ---------------------------------------------------------------- fits on the base
def fit_edge(v):
    ys, nose = [], []
    sel = (v[:, 0] > 67) & (v[:, 2] > 30.3) & (v[:, 2] < 32) & (np.abs(v[:, 1]) < 21.3)
    V = v[sel]
    ay = np.abs(V[:, 1])
    for yb in np.arange(0.0, 21.01, 0.25):
        m = np.abs(ay - yb) < 0.03
        if m.sum():
            ys.append(yb)
            nose.append(V[m, 0].max())
    ys, nose = np.array(ys), np.array(nose)
    c = np.polyfit(ys ** 2, nose, 5)
    c[-1] += E_FACE0 - np.polyval(c, 0.0)   # E(0) = binding face top x
    res = np.abs(np.polyval(c, ys ** 2) - nose)
    return c, ys, nose, res


def E_of(cE, ay):
    return np.polyval(cE, ay ** 2)


def fit_lid(v, cE, R):
    """Local top-surface line z = a + b*s over s in [R, R+0.6], per |y|, smoothed in y."""
    sel = in_region(v) & (v[:, 2] > 29.5)
    V = v[sel]
    ay = np.abs(V[:, 1])
    s = E_of(cE, ay) - V[:, 0]
    s0, s1 = R, R + 0.6
    ys, A, Bs = [], [], []
    for yb in np.arange(0.0, 21.01, 0.25):
        m = (np.abs(ay - yb) < 0.3) & (s >= s0) & (s <= s1)
        if m.sum() < 10:
            continue
        m &= V[:, 2] > V[m, 2].max() - 0.8      # outer shell only
        sb = np.floor((s[m] - s0) / 0.05).astype(int)
        pts = [(s[m][sb == k].mean(), V[m, 2][sb == k].max()) for k in np.unique(sb)]
        pts = np.array(pts)
        b, a = np.polyfit(pts[:, 0], pts[:, 1], 1)
        ys.append(yb); A.append(a); Bs.append(b)
    ys = np.array(ys)
    ca = np.polyfit(ys ** 2, A, 4)
    cb = np.polyfit(ys ** 2, Bs, 4)
    return ca, cb


def lid_line(ca, cb, ay, s):
    return np.polyval(ca, ay ** 2) + np.polyval(cb, ay ** 2) * s


def fit_face(v):
    """Tail-face line x = c0 + c1*(z - 29) over z in [28.4, 29.0], per |y|, smoothed."""
    sel = in_region(v) & (v[:, 2] >= 28.4) & (v[:, 2] <= FACE_Z0) & (np.abs(v[:, 1]) < 21.3)
    V = v[sel]
    ay = np.abs(V[:, 1])
    ys, C0, C1 = [], [], []
    for yb in np.arange(0.0, 21.01, 0.25):
        m = np.abs(ay - yb) < 0.3
        if m.sum() < 6:
            continue
        zb = np.floor((V[m, 2] - 28.4) / 0.05).astype(int)
        pts = np.array([(V[m, 2][zb == k].mean(), V[m, 0][zb == k].max()) for k in np.unique(zb)])
        c1, c0 = np.polyfit(pts[:, 0] - FACE_Z0, pts[:, 1], 1)
        ys.append(yb); C0.append(c0); C1.append(c1)
    ys = np.array(ys)
    return np.polyfit(ys ** 2, C0, 6), np.polyfit(ys ** 2, C1, 6)


# ---------------------------------------------------------------- deformations
def roll(p, cE, ca, cb, R, drop, cf0, cf1):
    """Rolled position of points p (full strength, no fade)."""
    ay = np.abs(p[:, 1])
    E = E_of(cE, ay)
    s = E - p[:, 0]
    zcr = lid_line(ca, cb, ay, R) - drop
    zc = zcr - R
    L = lid_line(ca, cb, ay, s)
    new = p.copy()
    # lid band: shift by the fitted drop (keeps local detail), G1 at s = R + 1.15
    band = (s >= R) & (s < R + LID_FADE) & (p[:, 2] > L - 0.5)
    h = ss((R + LID_FADE - s) / LID_FADE)
    new[band, 2] = p[band, 2] - drop * h[band]
    # last 0.3 mm before the crest: blend onto the fitted line so the crest is clean
    k = band & (s < R + 0.3)
    b2 = ss((R + 0.3 - s) / 0.3)
    new[k, 2] = new[k, 2] + b2[k] * ((L[k] - drop * h[k]) - new[k, 2])
    # roll
    cx = E - R
    rl = (s < R) & (s > -0.6) & (p[:, 2] >= zc) & (np.hypot(p[:, 0] - cx, p[:, 2] - zc) > 0.6 * R)
    phi = np.clip(np.arctan2(p[:, 2] - zc, p[:, 0] - cx), 0.0, np.pi / 2)
    new[rl, 0] = cx[rl] + R * np.cos(phi[rl])
    new[rl, 2] = zc[rl] + R * np.sin(phi[rl])
    # face top: cubic Hermite x(z) from the base face line at z 29 (C1) to E at zc
    # (vertical tangent); the base residual fades out by zc
    fc = (p[:, 2] >= FACE_Z0) & (p[:, 2] < zc) & (s > -0.4) & (s < 0.5)
    xa = np.polyval(cf0, ay ** 2)
    ma = np.polyval(cf1, ay ** 2)
    hz = zc - FACE_Z0
    t = np.clip((p[:, 2] - FACE_Z0) / hz, 0, 1)
    h00, h10, h01 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2
    xh = h00 * xa + h10 * hz * ma + h01 * E
    resid = p[:, 0] - (xa + ma * (p[:, 2] - FACE_Z0))
    new[fc, 0] = xh[fc] + (1.0 - ss(t[fc])) * resid[fc]
    return new


def find_shut(v, tri, mi, graphite):
    """Per side: lid lip |y| and floor outer edge |y| of the corner shut groove."""
    out = {}
    c = v[tri].mean(1)
    b = SHUT_BOX
    for sg in (-1, 1):
        g = ((mi == graphite) & (c[:, 0] > b['x0']) & (sg * c[:, 1] > b['y0']) & (sg * c[:, 1] < b['y1'])
             & (c[:, 2] > b['z0']) & (c[:, 2] < b['z1']))
        ay = np.abs(v[np.unique(tri[g])][:, 1])
        out[sg] = (float(ay.min()) - G_LIP, float(ay.max()))
    return out


def saturate(d):
    """Shrink displacement vectors smoothly so no vector exceeds Q_CAP."""
    r = np.linalg.norm(d, axis=1)
    rs = np.where(r <= Q_SAT0, r, Q_SAT0 + (Q_CAP - Q_SAT0) * np.tanh((r - Q_SAT0) / (Q_CAP - Q_SAT0)))
    return d * (rs / np.maximum(r, 1e-12))[:, None]


def apply_roll(v, cE, ca, cb, R, drop, cf0, cf1, shut):
    """Lid inboard of the shut lip: own roll (full strength right to the shut, blunt end).
    Groove (lid lip -> floor edge): carried with the rolled lid surface (displacement of the
    nearest lid points in x-z, so the groove keeps its depth). Quarter-side wall and a
    Q_BAND lip band on the quarter: the same displacement, capped at Q_CAP and faded to 0 by
    Q_BAND outboard of the quarter lip, so the panels stay flush at the shut. Quarter beyond
    the band: untouched."""
    out = v.copy()
    reg = in_region(v)
    ay = np.abs(v[:, 1])
    for sg, (y_lip, y_floor) in shut.items():
        side = (v[:, 1] > 0) if sg > 0 else (v[:, 1] <= 0)
        lid = np.nonzero(reg & side & (ay < y_lip))[0]
        out[lid] = roll(v[lid], cE, ca, cb, R, drop, cf0, cf1)
        y_q = y_floor + G_WALL
        grv = np.nonzero(reg & side & (ay >= y_lip) & (ay < y_q + Q_BAND))[0]
        src = np.nonzero(reg & side & (ay >= y_lip - 0.08) & (ay < y_lip))[0]
        if not len(grv) or not len(src):
            continue
        D = out[src] - v[src]
        P = v[src][:, [0, 2]]
        dsp = np.zeros((len(grv), 3))
        for i in range(0, len(grv), 512):
            Q = v[grv[i:i + 512]][:, [0, 2]]
            d2 = ((Q[:, None, :] - P[None]) ** 2).sum(2)
            nn = np.argsort(d2, 1)[:, :4]
            w = 1.0 / (np.sqrt(np.take_along_axis(d2, nn, 1)) + 1e-4)
            dsp[i:i + 512] = (D[nn] * w[..., None]).sum(1) / w.sum(1, keepdims=True)
        q = ay[grv] >= y_floor
        dsp[q] = saturate(dsp[q]) * (1.0 - ss((ay[grv][q] - y_q) / Q_BAND))[:, None]
        out[grv] = v[grv] + dsp
    return out


def main():
    import bpy
    argv = sys.argv[sys.argv.index('--') + 1:]
    out_path = argv[0]
    R = float(argv[argv.index('--radius') + 1]) if '--radius' in argv else R_DEF
    dump = argv[argv.index('--dump') + 1] if '--dump' in argv else None
    ob = bpy.data.objects['body']
    me = ob.data
    n = len(me.vertices)
    v0 = np.empty(n * 3); me.vertices.foreach_get('co', v0); v0 = v0.reshape(-1, 3)
    tri = np.empty(len(me.polygons) * 3, np.int64); me.polygons.foreach_get('vertices', tri); tri = tri.reshape(-1, 3)
    mi = np.empty(len(me.polygons), np.int64); me.polygons.foreach_get('material_index', mi)
    graphite = [i for i, m in enumerate(me.materials) if m and m.name == 'Graphite'][0]
    cE, ys, nose, res = fit_edge(v0)
    print('SPOILER E fit max |E - base nose| = %.3f mm' % res.max())
    ca1, cb1 = fit_lid(v0, cE, R_DEF)
    drop = (float(lid_line(ca1, cb1, np.array([0.0]), np.array([R_DEF]))[0]) - CREST_Z0) if abs(R - R_DEF) < 1e-9 else 0.0
    ca, cb = fit_lid(v0, cE, R)
    cf0, cf1 = fit_face(v0)
    shut = find_shut(v0, tri, mi, graphite)
    print('SPOILER R %.2f drop %.3f shut lip/floor |y| %s' % (R, drop, {k: tuple(round(x, 3) for x in t) for k, t in shut.items()}))
    v = apply_roll(v0, cE, ca, cb, R, drop, cf0, cf1, shut)
    me.vertices.foreach_set('co', v.ravel())
    me.update()
    if dump:
        np.savez_compressed(dump, v=v.astype(np.float32), tri=tri.astype(np.int32), mi=mi.astype(np.int8))
    bpy.ops.wm.save_as_mainfile(filepath=out_path, compress=True)
    print('SPOILER wrote', out_path)


if __name__ == '__main__':
    main()
