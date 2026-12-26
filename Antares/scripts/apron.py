"""Tuck the body's rear lower apron behind the rear bumper skin (owner remark R48: one clean lower edge).

    Blender -b BASE.blend --python-exit-code 1 -P apron.py -- build OUT.blend [control]

The underside of the body behind the rear bumper hangs below the skin's lower edge (about 0.8 mm at the
centre and 1.4 mm at the sides), so the rear lower outline steps from skin to apron and undulates. On the
real car the skin's lower edge is the only lower outline. This moves the apron up, in z only, so that its
lowest points sit MARGIN above a smooth fit of the skin's lower edge; the outline is then the skin's own.

Every vertex gets a station s (arc length along the skin's smoothed plan footprint) and an inboard depth
from that footprint. Per 0.5 mm station bin, dz = max(0, target(s) - apron_low(s)) with the apron's low
point taken over the band within DEPTH mm inboard. The move fades with height above the apron's low edge
(BAND), with depth (DEPTH..DEPTH+DEPTH_FADE) and to zero past the skin's ends, so nothing above the
band, deeper under the car, or in front of the skin moves. The skin, strips, exhaust and plate are not
touched. Everything is chosen by coordinates; no vertex indices.

v2 (before the tuck): the skin's own lower edge is refaired into one smooth, monotone, mirror-symmetric
curve zt(d) = Zs + (Zc - Zs) * smoothstep(a, b, d), d = station distance from the nearer skin end, chosen on
a grid for the gentlest largest slope and a deep edge (DEEP_W), within -SKIN_CAP..+SKIN_UP of the old edge.
Only the bottom SKIN_BAND mm of the skin moves, in z; its face above, the strip, exhaust and plate stay.
The apron is then tucked to the refaired edge.

Controls (negative controls for the gates, never a deliverable):
  wavy  the candidate with its apron lower edge set 0.6 mm below the skin edge plus a 0.5 mm, 9 mm-wavelength wave
  skinwavy  the candidate with a 0.5 mm, 9 mm-wavelength wave on the skin's lower edge
  v1    no skin refairing (the v1 apron tuck only)
  sil   the candidate with a 0.5 mm wave on the boot deck (a side-silhouette change above z 11)
"""
import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('/', 1)[0])
import bumpers as B  # noqa: E402  (plan_curve, project, loess, smoothstep, mesh_arrays)

SKIN = 'bumper_rear_skin'
HOST = 'body'
CX = 45.0            # plan-curve centre x (rear)
BIN = 0.5            # mm station bins
MARGIN = 0.10        # mm the apron's low edge ends above the skin's lower edge
DEPTH = 6.0          # mm inboard of the skin footprint that must be tucked
DEPTH_FADE = 4.0     # mm over which the move fades further inboard
BAND = 4.0           # mm above the apron's low edge over which the move fades out (keeps faces ordered)
END_FADE = 3.0       # mm past each end of the skin over which the move fades out
CAP = 1.75           # mm, largest move (the side lip hangs up to 1.64 mm)
ZTOP = 15.0          # only body vertices below this are considered
SKIN_BAND = 2.0      # mm, bottom band of the skin that follows its lower edge (v2)
SKIN_CAP = 1.5       # mm, largest lowering of the skin edge
SKIN_UP = 0.3        # mm, largest raising of the skin edge
DEEP_W = 0.05        # weight of mean edge height against the largest slope (prefers a deep edge)
SKIN_D0 = 2.5        # mm from each skin end: the end rounding is carried, not refitted
END_TRIM = 1.5       # mm at each skin end where its lower edge rounds up (fit excluded, held flat)


def skin_edge(Vs, s, C, Nc):
    """smooth lower edge z of the skin per station bin, and the station span of the skin"""
    st, off = B.project(Vs[:, :2], s, C, Nc)
    lo, hi = st.min(), st.max()
    sb = np.arange(s[0] - 6.0, s[-1] + 6.0, BIN)
    k = np.clip(((st - sb[0]) / BIN).astype(int), 0, len(sb) - 1)
    zl = np.full(len(sb), np.inf); np.minimum.at(zl, k, Vs[:, 2])
    ok = np.isfinite(zl) & (sb > lo + END_TRIM) & (sb < hi - END_TRIM)
    fit, _ = B.loess(sb, np.where(ok, zl, 0.0), ok, 2.0, tuk=0.6)
    good = ~np.isnan(fit) & ok
    tgt = np.interp(sb, sb[good], fit[good])          # held flat past the trimmed ends
    return sb, tgt, (lo, hi), zl


def fair_skin_edge(bpy, R, Vs, s, C, Nc, control=None):
    """v2: one smooth, monotone lower edge for the skin. The fitted edge z(s) is replaced by
    zt(d) = Zs + (Zc - Zs) * smoothstep(a, b, d), d = station distance from the nearer skin end (mirror
    symmetric). Zs, Zc, a and b are chosen on a grid for the gentlest largest slope and a deep edge (the photos show the
    bumper about as deep at the centre as at the sides)
    within -SKIN_CAP..+SKIN_UP of the current edge. Only the bottom SKIN_BAND mm of the skin moves, in z;
    the face above, the strip, the exhaust and the plate stay."""
    o = bpy.data.objects[SKIN]
    sb, zfit, (lo, hi), _ = skin_edge(Vs, s, C, Nc)
    mid = 0.5 * (lo + hi)
    d = (mid - lo) - np.abs(sb - mid)
    use = (d >= SKIN_D0) & (d <= mid - lo)
    dd, zz = d[use], zfit[use]
    best = None
    Zs = np.arange(9.4, 10.61, 0.05)[:, None, None]
    Zc = np.arange(10.8, 12.91, 0.05)[None, :, None]
    for a in np.arange(0.0, 24.1, 1.0):
        for b in np.arange(a + 8.0, mid - lo + 0.1, 1.0):
            t = B.smoothstep(a, b, dd)[None, None, :]
            zt = Zs + (Zc - Zs) * t
            mv = zt - zz[None, None, :]
            okc = ((mv >= -SKIN_CAP) & (mv <= SKIN_UP)).all(2)
            if not okc.any():
                continue
            slope = (Zc - Zs)[..., 0] * 1.5 / (b - a)
            score = np.where(okc, np.abs(slope) + DEEP_W * zt.mean(2), np.inf)
            i = np.unravel_index(np.argmin(score), score.shape)
            if best is None or score[i] < best[0]:
                best = (float(score[i]), float(Zs[i[0], 0, 0]), float(Zc[0, i[1], 0]), float(a), float(b))
    _, zs_, zc_, a_, b_ = best
    tgt = zs_ + (zc_ - zs_) * B.smoothstep(a_, b_, np.maximum(d, SKIN_D0))
    dz_bin = tgt - zfit
    V, _, _ = B.mesh_arrays(o)
    st, off = B.project(V[:, :2], s, C, Nc)
    dz = np.interp(st, sb + BIN / 2, dz_bin)
    zf = np.interp(st, sb + BIN / 2, zfit)
    move = dz * (1 - B.smoothstep(0.0, SKIN_BAND, V[:, 2] - zf))
    if control == 'skinwavy':
        move += 0.5 * np.sin(2 * np.pi * st / 9.0) * (1 - B.smoothstep(0.0, 1.0, V[:, 2] - zf - dz)) \
            * B.smoothstep(lo + 2, lo + 4, st) * (1 - B.smoothstep(hi - 4, hi - 2, st))
    Vn = V.copy(); Vn[:, 2] += move
    o.data.vertices.foreach_set('co', Vn.ravel()); o.data.update()
    span = d >= SKIN_D0
    R['skin'] = dict(Zs=round(zs_, 3), Zc=round(zc_, 3), a=a_, b=b_, max_slope=round(abs(zc_ - zs_) * 1.5 / (b_ - a_), 4),
                     slope_before=round(float(np.abs(np.diff(zfit[span]) / BIN).max()), 4),
                     moved=int((np.abs(move) > 1e-3).sum()), max_lower=round(float(-move.min()), 3), max_raise=round(float(move.max()), 3),
                     moved_zmax=round(float(V[np.abs(move) > 1e-3, 2].max()), 2))
    print('SKIN', json.dumps(R['skin']))
    return Vn


def build(out, control=None):
    import bpy
    R = dict(margin=MARGIN, depth=DEPTH, band=BAND, cap=CAP, control=control)
    o = bpy.data.objects[HOST]
    V, _, _ = B.mesh_arrays(o)
    Vs, _, _ = B.mesh_arrays(bpy.data.objects[SKIN])
    s, C, Nc = B.plan_curve(Vs[:, :2], CX, +1)
    if control != 'v1':
        Vs = fair_skin_edge(bpy, R, Vs, s, C, Nc, control)
    sb, tgt, (s_lo, s_hi), zl_skin = skin_edge(Vs, s, C, Nc)

    cand = np.flatnonzero((V[:, 0] > CX - 3.0) & (V[:, 2] < ZTOP))
    P = V[cand]
    st, off = B.project(P[:, :2], s, C, Nc)
    depth = -off
    keep = (depth > -0.5) & (st > s_lo - END_FADE - 2) & (st < s_hi + END_FADE + 2) & (depth < DEPTH + DEPTH_FADE + 1)
    cand, P, st, depth = cand[keep], P[keep], st[keep], depth[keep]
    n = len(sb); k = np.clip(((st - sb[0]) / BIN).astype(int), 0, n - 1)
    core = depth <= DEPTH
    za = np.full(n, np.inf); np.minimum.at(za, k[core], P[core, 2])
    ok = np.isfinite(za)
    za = np.interp(sb, sb[ok], za[ok])
    dz_bin = np.clip(tgt + MARGIN - za, 0.0, CAP)
    # station position inside the bin: interpolate both the low edge and the move so the moved low
    # edge follows the smooth target, not the bin-to-bin jitter of the old edge
    zav = np.interp(st, sb + BIN / 2, za)
    dz = np.interp(st, sb + BIN / 2, dz_bin)
    f = (1 - B.smoothstep(0.0, BAND, P[:, 2] - zav))
    f *= 1 - B.smoothstep(DEPTH, DEPTH + DEPTH_FADE, depth)
    f *= B.smoothstep(s_lo - END_FADE, s_lo, st) * (1 - B.smoothstep(s_hi, s_hi + END_FADE, st))
    move = dz * f
    if control == 'wavy':
        lip = 1 - B.smoothstep(0.0, 1.0, P[:, 2] + move - (np.interp(st, sb + BIN / 2, tgt) + MARGIN))
        move += (-0.7 - 0.5 * np.sin(2 * np.pi * st / 9.0)) * lip * (depth < DEPTH + 1) \
            * B.smoothstep(s_lo, s_lo + 2, st) * (1 - B.smoothstep(s_hi - 2, s_hi, st))
    Vn = V.copy(); Vn[cand, 2] += move
    if control == 'sil':
        d = (V[:, 0] > 55) & (V[:, 0] < 70) & (V[:, 2] > 20)
        Vn[d, 2] += 0.5 * (0.5 + 0.5 * np.sin(2 * np.pi * V[d, 0] / 9.0))
    o.data.vertices.foreach_set('co', Vn.ravel())
    o.data.update()

    span = (sb > s_lo + END_TRIM) & (sb < s_hi - END_TRIM)
    hang = (tgt - za)[span]
    R.update(skin_span=[round(float(s_lo), 2), round(float(s_hi), 2)],
             hang_before=dict(max=round(float(hang.max()), 3), mean=round(float(hang[hang > 0].mean()), 3) if (hang > 0).any() else 0.0),
             region_verts=int(len(cand)), moved=int((np.abs(move) > 1e-3).sum()),
             max_move=round(float(np.abs(move).max()), 4),
             moved_bbox=[np.round(P[np.abs(move) > 1e-3].min(0), 2).tolist(), np.round(P[np.abs(move) > 1e-3].max(0), 2).tolist()])
    Za = np.full(n, np.inf); np.minimum.at(Za, k[core], (P[:, 2] + move)[core])
    m = span & np.isfinite(Za)
    R['hang_after_max'] = round(float((tgt - Za)[m].max()), 4)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(R, open(out + '.json', 'w'), indent=1)
    print('APRON', json.dumps(R))


def main(argv):
    if argv and argv[0] == 'build' and len(argv) >= 2:
        build(argv[1], argv[2] if len(argv) > 2 else None)
    else:
        raise SystemExit('usage: build OUT.blend [wavy|skinwavy|sil|v1]')


if __name__ == '__main__' and '--' in sys.argv:
    main(sys.argv[sys.argv.index('--') + 1:])
