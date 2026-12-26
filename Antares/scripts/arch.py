"""Balance the rear wheel opening around the tyre and finish the exposed liner ends (catalogue S13).

    Blender -b BASE.blend --python-exit-code 1 -P arch.py -- build OUT.blend [liner] [unchanged|wheel|noliner|slit]

Mode `liner` builds only the forward liner end truncation with its graded station (below): no lip, seat, body-return or
liner-wall move.  The arch-balance gates become readouts and a gate holds the lip, body, door shut and liner wall at 0.

Against the owner's side photograph the painted rear inner lip pinches the tyre at the upper-forward shoulder
(about 120 deg, 0 deg = rearward, 90 deg = up, around the rear wheel centre in the x-z plane) and stands off at the
upper-aft shoulder (about 50 deg). This applies one smooth radial displacement d(theta) in the x-z plane to the
rear lip (arch_lip_R), its body seat and the wheelhouse liner (liner_R), both sides alike:

  * d(theta) = fwd * bump(FWD_C, FWD_H) - AFT * bump(AFT_C, AFT_H), bump = cos^2 (C1, zero outside c +- h).  fwd
    is the largest 0.005 mm step that keeps SHUT_MARGIN of paint between the lip's outer edge and the door shut in
    every 1 deg bin (at most FWD_MAX).  The aft bump is zero over the lip's aft end corner (below 27 deg).
  * Every vertex of the lip takes the same d at its theta, so the fold section keeps its shape (no row clamps).
  * The body takes d up to the (smoothed) lip outer edge, then fades linearly to 0 over a width that is FADE or
    the room to the door shut, eroded and gaussian-smoothed in theta (SIGMA); the wheel-facing return (|y| below
    CHAMFER_Y) keeps the aft part only, blending to the full move at CHAMFER_Y[1].  The map is monotone in r.
  * Liner: the back face stays (no room to the tub outward).  The wheel face takes k * the forward part, k the
    largest in [0, 1] leaving the band >= LINER_MIN_T, so the visible band edge follows the lip's curve.
  * Forward liner end (z 7.5-9.2, the tongue below the host silhouette in the rear three-quarter views): a
    shape-neutral station is cut into the band at |y| = STATION_Y (26.2).  The outboard face (|y| 27.213) is
    shortened by DT and the new station by STATION_FRAC * DT, each vertex sliding back along its own face's base
    polyline (a truncation of the base band, never nearer the tyre); the inboard face keeps its full length.  The
    graded station closes the see-through slit that an outboard-only truncation leaves at the end in c09.  DT is
    the smallest 0.25 deg step with 0 skyline pixels.  The aft end is left alone.

Gates and negative controls are evaluated in the same run against the pre-edit state (rays use the registered
photo-side / rear three-quarter cameras in ../agents/ref/arch-cameras.json) and written to OUT.json.
Smoothness gates: (a) along the lip's inner and outer edges and the liner band edge in the side projection the
turning angle stays <= base max + 1 deg with the base's inflection count; (b) per fold row the normal deviation from
base stays <= the base's own station-to-station variation along the arc.
Controls (negative controls for the gates, never a deliverable):
  unchanged  no lip / seat move (liner end taper only)          -> must fail the shoulder gates
  wheel      the candidate with the whole rear wheel moved 0.6 mm  -> must fail the wheel locks
  noliner    the candidate with liner_R and liner_wall_R deleted   -> must fail backing coverage
  slit       the first P10 build: no extra liner station (one long end chamfer) -> must fail no_new_see_through
"""
import json
import math
import sys

import numpy as np

SCENE = __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', 'agents', 'ref', 'arch-cameras.json')
# Frozen photo-side reference trace of the inner-lip boundary (px from CU,CV), registered before any build:
# forward arc = outward half-max of the lip-edge highlight, aft arc = dark gap -> lip half-level crossing held 2 px.
REF_ARCS = {'fwd': {"118.0": 100.073, "118.5": 99.806, "119.0": 100.106, "119.5": 99.906, "120.0": 99.955, "120.5": 99.958, "121.0": 99.914, "121.5": 99.976, "122.0": 99.804, "122.5": 99.934, "123.0": 99.756},
            'aft': {"48.0": 94.616, "48.5": 94.367, "49.0": 94.418, "49.5": 94.257, "50.0": 94.253, "50.5": 94.019, "51.0": 93.655, "51.5": 93.643, "52.0": 93.324, "52.5": 93.147, "53.0": 93.091}}
FWD_MAX, AFT = 0.50, 0.46                   # mm, radial move at the shoulders (catalogue 0.45-0.55 / 0.37-0.46)
FWD_C, FWD_H = 120.0, 40.0                  # deg: forward bump centre / half-width (cos^2, C1, 0 outside 80-160)
AFT_C, AFT_H = 62.0, 35.0                   # deg: aft bump (0 outside 27-97: flat across the lip's aft end corner)
FADE = 1.0                                  # mm past the lip outer edge over which the seat move fades (no shut)
SIGMA = 4.0                                 # deg, smoothing of the binned radii that place the seat fade
SHUT_MARGIN = 0.05                          # mm of paint kept between the lip outer edge and the door shut
END_ZONE = (7.4, 9.2)                       # z band of the liner ends that may be tapered
STATION_Y = 26.2                            # |y| of the extra liner station cut before the edit (shape-neutral)
STATION_FRAC = 0.5                          # that station is shortened by this fraction of the outboard face's DT
END_KEEP = 176.0                            # deg: forward liner end's outboard face is re-spaced over [END_KEEP, end]
LINER_MIN_T = 0.12                          # mm, thinnest liner band left where its wheel face follows the lip out
CHAMFER_Y = (27.35, 27.6)                   # |y|: body return follows the liner below, the full lip move above
TUB_MARGIN = 0.03                           # mm, liner back face never closer than this to the tub cut-out
EDIT = ('arch_lip_R', 'body', 'liner_R', 'liner_wall_R')
WHEEL = ('tyre_R', 'rim_R', 'disc_R', 'wheel_back_R') + tuple(f'nut_R{i}' for i in range(5)) + tuple(f'nut_well_R{i}' for i in range(5))
LINER = ('liner_R', 'liner_wall_R')
PAINT = ('arch_lip_R', 'body')
NEAR_OK = set(EDIT) | set(WHEEL) | {'shut_arch', 'strip_side', 'bumper_rear_skin', 'handle_rear', 'exhaust'}
CU, CV = 1059.8, 572.1                      # photo-side rear wheel centre (catalogue)
WITNESS = {'119.8': 99.63, '50.2': 95.85}   # catalogue reference radii, px
ENDMASKS = {'photo-rear-right': (1072, 624, 1122, 674), 'photo-rear-left': (418, 541, 468, 591)}
OPENING_VIEWS = ('c01', 'c03', 'c09', 'c11', 'photo-side', 'photo-rear-right', 'photo-rear-left')
INFO_MASKS = {'c01': (331, 572, 381, 622), 'c11': (1158, 477, 1208, 527)}


def arr(me, attr, n, w=3, dt=np.float64):
    a = np.empty(n * w, dt); getattr(me, attr).foreach_get('co' if attr == 'vertices' else attr, a); return a.reshape(n, w)


def verts(o):
    me = o.data; a = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def set_verts(o, V):
    o.data.vertices.foreach_set('co', V.ravel()); o.data.update()


def smooth_step(t):
    t = np.clip(t, 0.0, 1.0); return t * t * (3 - 2 * t)


def bump(th, c, h):
    """cos^2 window: 1 at c, 0 beyond c +- h, value and slope continuous everywhere (C1)"""
    x = np.clip((np.asarray(th, float) - c) / h, -1.0, 1.0); return np.cos(np.pi / 2 * x) ** 2


def ang_profile(th, fwd):
    """signed radial move d(theta) in mm (+ outward)"""
    return fwd * bump(th, FWD_C, FWD_H) - AFT * bump(th, AFT_C, AFT_H)


def gsmooth(a, sigma):
    """gaussian smoothing (1 deg samples, edge-reflected)"""
    k = np.arange(-int(3 * sigma), int(3 * sigma) + 1); w = np.exp(-0.5 * (k / sigma) ** 2); w /= w.sum()
    p = np.pad(a, len(k) // 2, mode='reflect'); return np.convolve(p, w, mode='valid')


class Cam:
    def __init__(self, view):
        from mathutils import Matrix
        j = json.load(open(SCENE))['cameras'][view]
        self.w, self.h = j['wh']; self.P = Matrix(j['projection']); self.M = Matrix(j['matrix'])
        self.Pi = self.P.inverted(); self.Mi = self.M.inverted()

    def ray(self, u, v):
        from mathutils import Vector
        x, y = 2 * u / self.w - 1, 1 - 2 * v / self.h
        a = self.Pi @ Vector((x, y, -1, 1)); b = self.Pi @ Vector((x, y, 1, 1))
        p = self.M @ Vector([c / a.w for c in a[:3]]); q = self.M @ Vector([c / b.w for c in b[:3]])
        return p, (q - p).normalized()

    def project(self, P):
        from mathutils import Vector
        c = self.P @ (self.Mi @ Vector((*P, 1.0))); return ((c.x / c.w + 1) / 2 * self.w, (1 - c.y / c.w) / 2 * self.h)


class Tracer:
    def __init__(self):
        import bpy
        self.S = bpy.context.scene; bpy.context.view_layer.update(); self.DG = bpy.context.evaluated_depsgraph_get()

    def hit(self, p, d):
        ok, loc, n, i, o, m = self.S.ray_cast(self.DG, p, d)
        return (o.name, tuple(loc)) if ok else (None, None)

    def hits_through(self, p, d, skip):
        """first hit not owned by `skip`, continuing through skipped objects"""
        first = None
        for _ in range(40):
            ok, loc, n, i, o, m = self.S.ray_cast(self.DG, p, d)
            if not ok: return first, None
            if first is None: first = o.name
            if o.name not in skip: return first, o.name
            p = loc + d * 1e-4
        return first, '?'


def radial_boundary(T, cam, th):
    """photo-side: radius (px) from (CU,CV) along spoke th where the hit first turns to paint, scanning outward"""
    t = math.radians(th); c, s = math.cos(t), math.sin(t)
    def paint(r):
        nm, loc = T.hit(*cam.ray(CU + r * c, CV - r * s)); return nm in PAINT, loc
    rs = np.arange(80.0, 112.0, 0.25); prev = None
    for r in rs:
        p, _ = paint(r)
        if p and prev is False:
            lo, hi = r - 0.25, r
            for _ in range(10):
                mid = (lo + hi) / 2
                if paint(mid)[0]: hi = mid
                else: lo = mid
            loc = paint(hi)[1]
            q = (loc[0] + c, loc[1], loc[2] + s); u0, v0 = cam.project(loc); u1, v1 = cam.project(q)
            return dict(r_px=round(hi, 3), px_per_mm=round(math.hypot(u1 - u0, v1 - v0), 3), hit=[round(x, 3) for x in loc])
        prev = p
    return None


def region_pixels(cam, pts3):
    uv = np.array([cam.project(p) for p in pts3])
    u0, v0 = np.floor(uv.min(0)).astype(int); u1, v1 = np.ceil(uv.max(0)).astype(int)
    return max(u0, 0), max(v0, 0), min(u1, cam.w - 1), min(v1, cam.h - 1)


def classify_box(T, cam, box, near_sign):
    """per pixel: owner of first hit, and whether it is 'backed' (first hit on a near-side car part)"""
    u0, v0, u1, v1 = box; out = {}
    for v in range(v0, v1 + 1):
        for u in range(u0, u1 + 1):
            p, d = cam.ray(u + 0.5, v + 0.5); nm, loc = T.hit(p, d)
            backed = nm in NEAR_OK and loc is not None and loc[1] * near_sign > 15.4
            sil = nm in LINER and T.hits_through(p, d, skip=set(LINER))[1] is None   # liner seen against background
            out[(u, v)] = (nm, backed, sil, host_hit(T, p, d, near_sign), None if loc is None else round(float(loc[2]), 4))
    return out


def measure(wc):
    """all ray read-outs used by the gates"""
    T = Tracer(); cs = Cam('photo-side'); R = {}
    ref = REF_ARCS
    R['spokes'] = {}
    angles = sorted(set([float(k) for k in ref['fwd']] + [float(k) for k in ref['aft']] + [119.8, 50.2, 90.0, 25.0, 155.0]))
    for th in angles: R['spokes'][f'{th:.1f}'] = radial_boundary(T, cs, th)
    # wheelhouse ring boxes (photo-side, c03, c01): backing / shut / tyre ownership
    R['rings'] = {}
    for view in ('photo-side', 'c03', 'c01'):
        cam = Cam(view); sgn = 1 if cam.M.translation.y > 0 else -1
        y = 27.9 * sgn
        pts = [(wc[0] + r * math.cos(math.radians(a)), y, wc[1] + r * math.sin(math.radians(a))) for r in (0, 14.0) for a in range(-20, 201, 5)]
        box = region_pixels(cam, pts); R['rings'][view] = dict(box=box, px={f'{u},{v}': c for (u, v), c in classify_box(T, cam, box, sgn).items()})
    # liner-owned skyline pixels in the endpoint masks
    R['skyline'] = skyline(T, list(ENDMASKS.items()) + list(INFO_MASKS.items()))
    return R



def host_hit(T, p, d, near_sign):
    """z of the first near-side host part (body, paint, trim) the ray meets when liner and wheel are ignored, else None"""
    for _ in range(40):
        ok, loc, n, i, o, m = T.S.ray_cast(T.DG, p, d)
        if not ok: return None
        if o.name in LINER or o.name in WHEEL: p = loc + d * 1e-4; continue
        return round(float(loc[2]), 4) if loc[1] * near_sign > 15.4 else None
    return None


def skyline(T, masks):
    """liner-owned silhouette pixels (first hit liner, nothing at all behind it) outside the protected paint-and-tyre
    continuation: a pixel is protected when near-side host continues below it in its column, or when its row has
    host on one side and tyre on the other (the gap between the arch edge and the tread)."""
    R = {}
    for view, box in masks:
        cam = Cam(view); sgn = 1 if cam.M.translation.y > 0 else -1; C = {}
        for v in range(box[1], box[3] + 1):
            for u in range(box[0], box[2] + 1):
                p, d = cam.ray(u + 0.5, v + 0.5); first, nxt = T.hits_through(p, d, skip=set(LINER))
                C[(u, v)] = (first, first in LINER and nxt is None, host_hit(T, p, d, sgn) is not None)
        px, prot = [], []
        for (u, v), (first, sil, host) in C.items():
            if not sil: continue
            col = any(C[(u, w)][2] for w in range(v + 1, box[3] + 1))
            row = [C[(w, v)] for w in range(box[0], box[2] + 1)]
            left = [c for w, c in zip(range(box[0], u), row) if c[2] or c[0] == 'tyre_R']
            right = [c for w, c in zip(range(u + 1, box[2] + 1), row[u - box[0] + 1:]) if c[2] or c[0] == 'tyre_R']
            hl = any(c[2] for c in left); tl = any(c[0] == 'tyre_R' for c in left)
            hr = any(c[2] for c in right); tr = any(c[0] == 'tyre_R' for c in right)
            (prot if col or (hl and tr) or (tl and hr) else px).append((u, v))
        R[view] = dict(n=len(px), px=px, protected=len(prot), all_sil=len(px) + len(prot))
    return R


def lip_polar(V, wc):
    th = np.degrees(np.arctan2(V[:, 2] - wc[1], V[:, 0] - wc[0])); r = np.hypot(V[:, 0] - wc[0], V[:, 2] - wc[1]); return th, r


def binned(th, r, fn, lo=-20, hi=200):
    """per 1 deg bin min/max radius, linearly filled over empty bins"""
    bins = np.arange(lo, hi + 1); out = np.full(len(bins), np.nan)
    k = np.round(th).astype(int) - lo; ok = (k >= 0) & (k < len(bins))
    for kk in np.unique(k[ok]):
        out[kk] = fn(r[ok][k[ok] == kk])
    good = ~np.isnan(out)
    return bins, (np.interp(bins, bins[good], out[good]) if good.any() else out), good


def snapshot(bpy):
    return {o.name: verts(o).copy() for o in bpy.context.scene.objects if o.type == 'MESH'}


def wheel_centre(bpy):
    V = verts(bpy.data.objects['disc_R']); return ((V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 2].min() + V[:, 2].max()) / 2)


def shut_gaps(L, Sh, wc):
    """per 1 deg bin (101-175, where shut_arch runs beside the lip): shut inner radius - lip outer radius"""
    lt, lr = lip_polar(L, wc); st, sr = lip_polar(Sh, wc); g = {}
    for a in range(101, 176):
        s, m = np.abs(st - a) < 0.5, np.abs(lt - a) < 0.5
        if s.any() and m.any(): g[a] = float(sr[s].min() - lr[m].max())
    return g


def liner_mid(V, wc):
    """mid radius of the liner band per 1 deg bin: smoothed mean radius (1 deg bins can hold one face only)"""
    t, r = lip_polar(V, wc); bins, m, _ = binned(t, r, np.mean); return bins, gsmooth(m, 3.0)


def liner_split(V, wc, bins, mid):
    """inner (wheel) face vs back face of the liner band, by the smoothed mid radius"""
    t, r = lip_polar(V, wc); return t, r, r < np.interp(t, bins, mid)


def edit_arch(bpy, wc, log):
    """one smooth radial field d(theta), the same on every radial row of the fold (the section keeps its shape)"""
    lip = bpy.data.objects['arch_lip_R']; L = verts(lip); th, r = lip_polar(L, wc)
    bins, r_out, _ = binned(th, r, np.max)
    Sh = verts(bpy.data.objects['shut_arch']); Sh = Sh[np.abs(Sh[:, 1]) > 27.0]
    # forward amplitude: the largest (0.005 mm steps, <= FWD_MAX) that leaves SHUT_MARGIN in every bin
    g = shut_gaps(L, Sh, wc)
    fwd = min([FWD_MAX] + [(v - SHUT_MARGIN - 0.002) / bump(a, FWD_C, FWD_H) for a, v in g.items() if bump(a, FWD_C, FWD_H) > 1e-6])
    fwd = math.floor(max(fwd, 0.0) / 0.005) * 0.005
    d_b = ang_profile(bins, fwd); dA_b = -AFT * bump(bins, AFT_C, AFT_H); dF_b = d_b - dA_b
    # seat fade: from the (smoothed) lip outer edge out to the shut (or FADE), eroded then smoothed so it never
    # reaches past the shut; the fade is linear in r (monotone because d < fade width)
    sth, sr = lip_polar(Sh, wc); _, r_sh, gs = binned(sth, sr, np.min); r_sh = np.where(gs, r_sh, np.inf)
    ro_s = gsmooth(r_out, SIGMA)
    fw = np.minimum(FADE, r_sh - ro_s)
    n = int(3 * SIGMA); fw = np.min([np.roll(np.pad(fw, n, mode='edge'), k)[n:-n] for k in range(-n, n + 1)], axis=0)
    fw = np.minimum(gsmooth(fw, SIGMA), fw + 0.0)
    # liner: the back face stays (no room to the tub outward; following the aft move inward bends the liner's coarse
    # 5 deg stations past the edge-smoothness gate).  The wheel face takes k * the forward part (k keeps the band
    # >= LINER_MIN_T), so the visible band edge follows the lip's curve where the lip moves out.
    Lr = verts(bpy.data.objects['liner_R']); _, mid = liner_mid(Lr, wc)
    lt, lr, lin = liner_split(Lr, wc, bins, mid); res = lr - np.interp(lt, bins, mid)
    sel = (bins >= FWD_C - FWD_H) & (bins <= FWD_C + FWD_H); zs = (lt >= FWD_C - FWD_H) & (lt <= FWD_C + FWD_H) & (Lr[:, 2] > wc[1])
    bs = float(np.median(res[zs & ~lin]) - np.median(res[zs & lin]))   # band thickness (constant-section prism)
    k_fwd = 0.0 if fwd <= 0 else float(np.clip((bs - LINER_MIN_T) / fwd, 0.0, 1.0))
    info = dict(fwd=round(fwd, 3), aft=AFT, k_liner_fwd=round(k_fwd, 3), band=round(bs, 3), fade_width_min=round(float(fw[sel].min()), 3))

    def radial(V, disp):
        t, rr = lip_polar(V, wc); ux, uz = (V[:, 0] - wc[0]) / np.maximum(rr, 1e-9), (V[:, 2] - wc[1]) / np.maximum(rr, 1e-9)
        W = V.copy(); W[:, 0] += disp * ux; W[:, 2] += disp * uz; return W

    def record(n, V, disp):
        moved = np.abs(disp) > 1e-6
        info[n] = dict(moved=int(moved.sum()), max_out=round(float(disp.max()), 4), max_in=round(float(disp.min()), 4),
                       bbox=[np.round(V[moved].min(0), 2).tolist(), np.round(V[moved].max(0), 2).tolist()] if moved.any() else None)
    # lip: every vertex the same d(theta)
    disp = np.interp(th, bins, d_b) * (L[:, 2] > wc[1]); set_verts(lip, radial(L, disp)); record('arch_lip_R', L, disp)
    # body seat: d up to the lip outer edge, linear fade over fw; wheel-facing return blends to the liner back face
    o = bpy.data.objects['body']; V = verts(o); t, rr = lip_polar(V, wc)
    gate = ((V[:, 0] > 24) & (V[:, 0] < 54) & (np.abs(V[:, 1]) > 24.0) & (V[:, 2] > wc[1]) & (V[:, 2] < 25)).astype(float)
    ro, f = np.interp(t, bins, ro_s), np.interp(t, bins, fw)
    fade = np.clip(1.0 - (rr - ro) / np.maximum(f, 1e-6), 0.0, 1.0)
    w = smooth_step((np.abs(V[:, 1]) - CHAMFER_Y[0]) / (CHAMFER_Y[1] - CHAMFER_Y[0]))
    dd = w * np.interp(t, bins, d_b) + (1 - w) * np.interp(t, bins, dA_b)
    disp = dd * fade * gate; set_verts(o, radial(V, disp)); record('body', V, disp)
    # liner band and its wall
    for n in LINER:
        o = bpy.data.objects[n]; V = verts(o); t, rr, inner = liner_split(V, wc, bins, mid)
        disp = np.where(inner, k_fwd * np.interp(t, bins, dF_b), 0.0) * (V[:, 2] > wc[1])
        set_verts(o, radial(V, disp)); record(n, V, disp)
    kk = lambda a: int(round(a)) - bins[0]
    info['d_profile'] = {a: round(float(d_b[kk(a)]), 3) for a in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160)}
    log('arch move', info); return info


def insert_liner_station(bpy, ys):
    """cut liner_R by the planes |y| = ys (bmesh bisect): new vertices lie on the existing faces, so the shape is
    unchanged; it gives the forward end a second face to shorten so the end steps back in plan instead of one long
    chamfer from the outboard to the inboard face."""
    import bmesh
    o = bpy.data.objects['liner_R']; me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    from mathutils.bvhtree import BVHTree
    ref = BVHTree.FromBMesh(bm); n0 = len(bm.verts)
    for sg in (-1, 1):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, sg * ys, 0), plane_no=(0, 1, 0))
    dev = max((ref.find_nearest(v.co)[3] for v in bm.verts), default=0.0)
    n1 = len(bm.verts); bm.to_mesh(me); bm.free(); me.update()
    return dict(station_y=ys, verts_added=n1 - n0, max_dist_to_original_surface=float(dev))


def taper_liner_ends(bpy, wc, log, skyline_fn, stations=((27.213, 1.0),)):
    """Forward liner end (z 7.5-9.2, the tongue below the host silhouette in the rear three-quarter views).  The band is
    a prism along y; each vertex of the end (theta > END_KEEP) on station |y| = ys is shortened by frac * DT: it keeps
    its surface (inner or outer face of the band) and slides back along that face's base polyline, re-spaced over
    [END_KEEP, end - frac * DT].  So every station is a truncation of the base band (never nearer the tyre); stations
    not listed (the inboard face, |y| 15.5) keep their full length.  DT is the smallest 0.25 deg step with 0 skyline
    pixels in both endpoint masks."""
    o = bpy.data.objects['liner_R']; V0 = verts(o).copy(); t, r = lip_polar(V0, wc); t = np.where(t < 0, t + 360, t)
    m = (t > END_KEEP) & (t < 200) & (np.abs(V0[:, 1]) > 27.0)
    tmax = float(t[m].max())
    # base polylines of the two faces from the untouched inboard station (one side; the prism is the same on all)
    k = np.where((t > 160) & (t < 200) & (np.abs(V0[:, 1] + 15.5) < 1e-3))[0]; k = k[np.argsort(t[k])]
    pairs = [k[i:i + 2] for i in range(0, len(k), 2)]
    faces = [np.array([p[np.argmin(r[p])] for p in pairs]), np.array([p[np.argmax(r[p])] for p in pairs])]
    poly = [(t[f], V0[f, 0], V0[f, 2]) for f in faces]
    def on_face(i):                              # which face polyline the vertex lies on (xz distance)
        d = []
        for tt, xx, zz in poly:
            P = np.c_[xx, zz]; q = np.array([V0[i, 0], V0[i, 2]]); best = 1e9
            for a_, b_ in zip(P[:-1], P[1:]):
                ab = b_ - a_; u = np.clip((q - a_) @ ab / (ab @ ab), 0, 1); best = min(best, np.linalg.norm(a_ + u * ab - q))
            d.append(best)
        return int(np.argmin(d)), min(d)
    moving = []
    for ys, frac in stations:
        for i in np.where((t > END_KEEP) & (t < 200) & (np.abs(np.abs(V0[:, 1]) - ys) < 1e-3))[0]:
            f, dist = on_face(i); moving.append((i, f, frac, dist))
    tried = []
    for dt in np.arange(0.0, tmax - END_KEEP - 0.5, 0.25):
        V = V0.copy()
        for i, f, frac, _ in moving:
            tt, xx, zz = poly[f]
            tn = END_KEEP + (t[i] - END_KEEP) * (tmax - dt * frac - END_KEEP) / (tmax - END_KEEP)
            V[i, 0] = np.interp(tn, tt, xx); V[i, 2] = np.interp(tn, tt, zz)
        set_verts(o, V); bpy.context.view_layer.update(); n = skyline_fn(); tried.append((round(float(dt), 2), n))
        if all(v == 0 for v in n.values()): break
    zo = float(verts(o)[m][:, 2].min())
    info = dict(theta_keep=END_KEEP, theta_end_base=round(tmax, 2), dtheta=tried[-1][0], stations=stations,
                verts_moved=len(moving), max_vertex_off_face_mm=round(max(x[3] for x in moving), 5),
                outboard_end_z_min=round(zo, 3), base_end_z_min=round(float(V0[m][:, 2].min()), 3), tried=tried)
    log('liner end taper', info); return info


def mesh_stats(bpy, n):
    import bmesh
    o = bpy.data.objects.get(n)
    if o is None: return None
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = dict(v=len(bm.verts), f=len(bm.faces), boundary=sum(e.is_boundary for e in bm.edges),
             nonmanifold=sum(not e.is_manifold for e in bm.edges),
             degenerate=sum(f.calc_area() < 1e-8 for f in bm.faces))
    bm.free(); return r


def zone_bvh(bpy, n, box):
    from mathutils.bvhtree import BVHTree
    o = bpy.data.objects.get(n)
    if o is None: return None
    me = o.data; V = verts(o)
    ls = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_start', ls)
    lt = np.empty(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt)
    vi = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', vi)
    lo, hi = np.array(box[0]), np.array(box[1]); inb = np.all((V >= lo) & (V <= hi), axis=1)
    sel = [p for p in range(len(ls)) if inb[vi[ls[p]]]] if len(ls) < 50000 else np.flatnonzero(inb[vi[ls]])
    polys = [vi[ls[p]:ls[p] + lt[p]].tolist() for p in sel]
    used = np.unique(np.concatenate(polys)) if polys else np.array([], int); remap = {v: k for k, v in enumerate(used)}
    P = [V[p] for p in polys]
    return BVHTree.FromPolygons(V[used].tolist(), [[remap[v] for v in p] for p in polys]), P


def strictly_crossing(A, B, eps=1e-5):
    """faces A and B (vertex arrays) pierce each other: each straddles the other's plane strictly.  Faces that only
    touch (shared edge, coplanar cap, vertex on a face) do not count."""
    def side(F, G):
        n = np.cross(G[1] - G[0], G[2] - G[0]); n = n / max(np.linalg.norm(n), 1e-12); d = (F - G[0]) @ n
        return d.max() > eps and d.min() < -eps
    return side(A, B) and side(B, A)


def crossings(bpy):
    box = ((24, -29, 5), (54, 29, 25)); T = {}
    for n in ('arch_lip_R', 'body', 'liner_R', 'liner_wall_R', 'shut_arch', 'tyre_R', 'tub'):
        z = zone_bvh(bpy, n, box)
        if z: T[n] = z
    pairs = [('arch_lip_R', 'body'), ('arch_lip_R', 'liner_R'), ('arch_lip_R', 'shut_arch'), ('arch_lip_R', 'tyre_R'),
             ('liner_R', 'body'), ('liner_R', 'liner_wall_R'), ('liner_R', 'tyre_R'), ('liner_wall_R', 'body'),
             ('liner_R', 'tub'), ('liner_wall_R', 'tub'), ('arch_lip_R', 'arch_lip_R'), ('liner_R', 'liner_R')]
    out = {}
    for a, b in pairs:
        if a not in T or b not in T: out[f'{a}|{b}'] = None; continue
        ov = T[a][0].overlap(T[b][0])
        out[f'{a}|{b}'] = sum(1 for i, j in ov if strictly_crossing(T[a][1][i], T[b][1][j]))
        out[f'{a}|{b} (bvh touch+cross)'] = len(ov)
    return out


def seat(bpy, contact=None):
    """lip vertices within 0.05 mm of the body (the designed abutment), and their gap"""
    z = zone_bvh(bpy, 'body', ((24, -29, 9), (54, 29, 25)))[0]; L = verts(bpy.data.objects['arch_lip_R'])
    g = np.array([z.find_nearest(p)[3] for p in L])
    if contact is None: contact = np.flatnonzero(g <= 0.05)
    return contact, g[contact]


def build(out, control=None, mode=None):
    import bpy
    log = lambda *a: print('S13', *a, flush=True)
    wc = wheel_centre(bpy); log('wheel centre x,z', wc)
    st_pre = mesh_stats(bpy, 'liner_R'); OB = opening_boxes(); O0 = opening_owners(OB)
    station = None if control == 'slit' else insert_liner_station(bpy, STATION_Y)
    bpy.context.view_layer.update(); O0b = opening_owners(OB)
    N0 = vnormals(bpy.data.objects['arch_lip_R']).copy()
    snap = snapshot(bpy); mats0 = {n: [m.name if m else None for m in bpy.data.objects[n].data.materials] for n in EDIT}
    pidx0 = {}
    for n in EDIT:
        me = bpy.data.objects[n].data; a = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', a); pidx0[n] = a
    stats0 = {n: mesh_stats(bpy, n) for n in EDIT}; cross0 = crossings(bpy); contact, gap0 = seat(bpy)
    M0 = measure(wc); log('base measured')
    R = dict(mode=mode, control=control, wheel_centre=[round(c, 4) for c in wc],
             params=dict(FWD_MAX=FWD_MAX, AFT=AFT, FWD_C=FWD_C, FWD_H=FWD_H, AFT_C=AFT_C, AFT_H=AFT_H, SIGMA=SIGMA,
                         FADE=FADE, SHUT_MARGIN=SHUT_MARGIN, END_ZONE=END_ZONE, END_KEEP=END_KEEP, CHAMFER_Y=CHAMFER_Y, LINER_MIN_T=LINER_MIN_T, TUB_MARGIN=TUB_MARGIN))
    if control != 'unchanged' and mode != 'liner': R['arch'] = edit_arch(bpy, wc, log)
    R['liner_station'] = station
    R['liner_taper'] = taper_liner_ends(bpy, wc, log, lambda: {k: v['n'] for k, v in skyline(Tracer(), ENDMASKS.items()).items()},
                                        ((27.213, 1.0),) if station is None else ((27.213, 1.0), (STATION_Y, STATION_FRAC)))
    if control == 'wheel':
        for n in WHEEL:
            o = bpy.data.objects[n]; V = verts(o); V[:, 0] += 0.6; set_verts(o, V)
    if control == 'noliner':
        for n in LINER: bpy.data.objects.remove(bpy.data.objects[n], do_unlink=True)
    bpy.context.view_layer.update()
    M1 = measure(wc); log('candidate measured')
    R['gates'], R['readouts'] = gates(bpy, wc, snap, mats0, pidx0, stats0, cross0, contact, gap0, M0, M1)
    st_post = mesh_stats(bpy, 'liner_R') if 'liner_R' in bpy.data.objects else None
    G = R['gates']
    if station is not None:
        same = {k: (st_pre[k], st_post[k]) for k in ('boundary', 'nonmanifold', 'degenerate')} if st_post else None
        moved_px = sum(1 for vw in O0 for k in O0[vw] if O0[vw][k] != O0b[vw][k])
        G['liner_station_cut_shape_neutral'] = dict(pass_=station['max_dist_to_original_surface'] < 1e-5 and moved_px == 0 and
                                                    (same is None or all(a == b for a, b in same.values())),
                                                    value=dict(station, opening_px_changed_by_cut=moved_px, edges=same,
                                                               v=(st_pre['v'], st_post and st_post['v'])))
    G['no_new_see_through_in_opening'] = see_through_gate(O0, opening_owners(OB))
    lipV1 = verts(bpy.data.objects['arch_lip_R'])
    linV1 = verts(bpy.data.objects['liner_R']) if 'liner_R' in bpy.data.objects else snap['liner_R']
    G['smooth_edges_turning_and_inflections'] = smooth_edges_gate(snap['arch_lip_R'], lipV1, snap['liner_R'], linV1, wc)
    G['fold_normals_within_base_variation'] = fold_normals_gate(snap['arch_lip_R'], N0, vnormals(bpy.data.objects['arch_lip_R']), wc)
    if mode == 'liner':
        # liner-end-only packet: the arch-balance targets are not built, so their gates become readouts; the lip,
        # body, door shut and liner wall must not move at all
        for k in [k for k in G if k.startswith(('shoulder_', 'witness_', 'crown_', 'fold_normals_'))]:
            R['readouts'].setdefault('arch_balance_not_built', {})[k] = G.pop(k)
        mv = {n: round(float(np.linalg.norm(verts(bpy.data.objects[n]) - snap[n], axis=1).max()), 4) if n in snap else None
              for n in ('arch_lip_R', 'body', 'shut_arch', 'liner_wall_R') if n in bpy.data.objects}
        G['lip_body_shut_wall_untouched'] = dict(pass_=len(mv) == 4 and all(v is not None and v <= 1e-6 for v in mv.values()), value=mv)
    for g in G.values():
        if 'pass_' in g: g['pass'] = bool(g.pop('pass_'))
    for k, v in R['gates'].items(): print('GATE', 'PASS' if v['pass'] else 'FAIL', k, json.dumps(v['value']), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    json.dump(R, open(out.rsplit('.', 1)[0] + '.json', 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    log('saved', out, 'all gates pass' if all(v['pass'] for v in R['gates'].values()) else 'SOME GATES FAIL')


def vnormals(o):
    me = o.data; me.update(); a = np.empty(len(me.vertices) * 3)
    (me.vertex_normals.foreach_get('vector', a) if hasattr(me, 'vertex_normals') else me.vertices.foreach_get('normal', a))
    return a.reshape(-1, 3)


def lip_sections(V0, wc, lo=12.0, hi=168.0):
    """the lip is a swept section: per side, cluster vertices into stations by theta (gaps > 0.8 deg) and order each
    station's ring around its centroid in the (r, y) plane.  Returns {side: [index arrays, theta-ordered]}."""
    th, r = lip_polar(V0, wc); out = {}
    for side in (1, -1):
        idx = np.where((np.sign(V0[:, 1]) == side) & (th > lo) & (th < hi) & (V0[:, 2] > wc[1]))[0]
        idx = idx[np.argsort(th[idx])]; cut = np.where(np.diff(th[idx]) > 0.8)[0] + 1
        st = []
        for g in np.split(idx, cut):
            c_r, c_y = r[g].mean(), np.abs(V0[g, 1]).mean()
            st.append(g[np.argsort(np.arctan2(np.abs(V0[g, 1]) - c_y, r[g] - c_r))])
        out[side] = st
    return out


def turning(P):
    seg = np.diff(P, axis=0); a = np.arctan2(seg[:, 1], seg[:, 0])
    return np.degrees(np.angle(np.exp(1j * np.diff(a))))


def edge_stats(P):
    t = turning(P); sg = np.sign(t[t != 0])
    return dict(max_turn=round(float(np.abs(t).max()), 3), inflections=int((np.diff(sg) != 0).sum()))


def smooth_edges_gate(V0, V1, L0, L1, wc):
    """(a) side projection (x-z): along the lip's inner and outer edges, and the liner band's wheel-face edge at the
    outboard station, the turning angle between successive segments stays <= the base maximum + 1 deg and the number
    of inflections equals the base's"""
    val, ok = {}, True
    for side, st in lip_sections(V0, wc).items():
        r0 = [lip_polar(V0[g], wc)[1] for g in st]
        for name, pick in (('lip_inner', np.argmin), ('lip_outer', np.argmax)):
            ii = np.array([g[pick(rr)] for g, rr in zip(st, r0)])
            b, c = edge_stats(V0[ii][:, [0, 2]]), edge_stats(V1[ii][:, [0, 2]])
            good = c['max_turn'] <= b['max_turn'] + 1.0 and c['inflections'] == b['inflections']
            val[f'{name}_{"R" if side > 0 else "L"}'] = dict(base=b, cand=c, n=len(ii), ok=good); ok &= good
    t, r = lip_polar(L0, wc)
    for side in (1, -1):
        bins, mid = liner_mid(L0, wc); inner = r < np.interp(t, bins, mid)
        ii = np.where((np.abs(L0[:, 1] - side * 27.213) < 0.01) & (L0[:, 2] > wc[1]) & (t > 0) & (t < END_KEEP) & inner)[0]
        ii = ii[np.argsort(t[ii])]
        b, c = edge_stats(L0[ii][:, [0, 2]]), edge_stats(L1[ii][:, [0, 2]])
        good = c['max_turn'] <= b['max_turn'] + 1.0 and c['inflections'] == b['inflections']
        val[f'liner_edge_{"R" if side > 0 else "L"}'] = dict(base=b, cand=c, n=len(ii), ok=good); ok &= good
    return dict(pass_=ok, value=val)


def fold_normals_gate(V0, N0, N1, wc):
    """(b) per radial row of the fold section and per side: the largest normal deviation from base is <= the base's
    own largest station-to-station normal change along the arc in that row"""
    ang = lambda A, B: np.degrees(np.arccos(np.clip((A * B).sum(1) / (np.linalg.norm(A, axis=1) * np.linalg.norm(B, axis=1)), -1, 1)))
    val, ok = {}, True
    for side, st in lip_sections(V0, wc).items():
        n = int(np.median([len(g) for g in st])); st = [g for g in st if len(g) == n]
        M = np.array(st)                                   # stations x rows
        dev = np.array([ang(N0[M[:, j]], N1[M[:, j]]) for j in range(n)])
        var = np.array([ang(N0[M[:-1, j]], N0[M[1:, j]]) for j in range(n)])
        rows = [dict(row=j, dev_max=round(float(dev[j].max()), 2), base_var_max=round(float(var[j].max()), 2)) for j in range(n)]
        good = all(r['dev_max'] <= r['base_var_max'] for r in rows); ok &= good
        val['R' if side > 0 else 'L'] = dict(stations=len(st), rows=rows, worst=max(rows, key=lambda r: r['dev_max'] - r['base_var_max']))
    return dict(pass_=ok, value=val)


def opening_boxes():
    """wheel-opening region per view: the near rear wheel opening, r <= 14 mm about the wheel centre, both faces of
    the wheelhouse (|y| 15.5-28.3)"""
    import bpy
    wc = wheel_centre(bpy); B = {}
    for view in OPENING_VIEWS:
        cam = Cam(view); sg = 1 if cam.M.translation.y > 0 else -1
        pts = [(wc[0] + r * math.cos(math.radians(a)), y * sg, wc[1] + r * math.sin(math.radians(a)))
               for r in (0, 14.0) for a in range(-180, 181, 10) for y in (15.5, 28.3)]
        B[view] = (cam, region_pixels(cam, pts))
    return B


def opening_owners(boxes):
    T = Tracer(); O = {}
    for view, (cam, (u0, v0, u1, v1)) in boxes.items():
        O[view] = {(u, v): T.hit(*cam.ray(u + 0.5, v + 0.5))[0] for v in range(v0, v1 + 1) for u in range(u0, u1 + 1)}
    return O


def see_through_gate(O0, O1):
    """new background pixels (base hit something, candidate hits nothing) in the wheel-opening region.  The only
    exemption is the removed tongue: a base liner pixel with nothing but background below it in its column of the
    candidate (the end hung below the silhouette and is now open underneath).  A new background pixel with any car
    part below it is a see-through slit and fails."""
    val, ok = {}, True
    for view in O0:
        a, b = O0[view], O1[view]; vmax = max(v for _, v in a)
        new = [k for k in a if a[k] is not None and b[k] is None]
        tongue = [k for k in new if a[k] in LINER and all(b.get((k[0], w)) is None for w in range(k[1] + 1, vmax + 1))]
        slit = [k for k in new if k not in set(tongue)]
        val[view] = dict(slit=len(slit), new_bg=len(new), tongue_removed=len(tongue))
        if slit: val[view]['slit_bbox'] = [min(k[0] for k in slit), min(k[1] for k in slit), max(k[0] for k in slit), max(k[1] for k in slit)]
        ok &= not slit
    return dict(pass_=ok, value=val)


def gates(bpy, wc, snap, mats0, pidx0, stats0, cross0, contact, gap0, M0, M1):
    G, X = {}, {}
    ref = REF_ARCS; S0, S1 = M0['spokes'], M1['spokes']
    def err_mm(sp, refpx):
        return None if sp is None else (sp['r_px'] - refpx) / sp['px_per_mm']
    for name, arc, key in (('shoulder_fwd_118_123', (118, 123), 'fwd'), ('shoulder_aft_48_53', (48, 53), 'aft')):
        e = [err_mm(S1.get(k), v) for k, v in ref[key].items() if arc[0] <= float(k) <= arc[1]]
        e0 = [err_mm(S0.get(k), v) for k, v in ref[key].items() if arc[0] <= float(k) <= arc[1]]
        ok = all(x is not None for x in e)
        p90 = float(np.percentile(np.abs(e), 90)) if ok else None
        G[f'{name}_p90_le_0.30mm'] = dict(pass_=ok and p90 <= 0.30, value=dict(p90=None if p90 is None else round(p90, 3),
                                          base_p90=round(float(np.percentile(np.abs([x for x in e0 if x is not None]), 90)), 3),
                                          mean_signed=round(float(np.mean(e)), 3) if ok else None, n=len(e)))
    for k, refpx in WITNESS.items():
        e, e0 = err_mm(S1.get(k), refpx), err_mm(S0.get(k), refpx)
        G[f'witness_{k}deg_le_0.35mm'] = dict(pass_=e is not None and abs(e) <= 0.35,
                                             value=dict(err=None if e is None else round(e, 3), base_err=None if e0 is None else round(e0, 3),
                                                        r_px=S1[k] and S1[k]['r_px'], base_r_px=S0[k] and S0[k]['r_px'], ref_px=refpx))
    mv = {}
    for k in ('90.0', '25.0', '155.0'):
        a, b = S0.get(k), S1.get(k)
        mv[k] = None if (a is None or b is None) else round((b['r_px'] - a['r_px']) / b['px_per_mm'], 3)
    G['crown_tangent_move_le_0.20mm'] = dict(pass_=all(v is not None and abs(v) <= 0.20 for v in mv.values()), value=mv)
    # seat
    try:
        _, g1 = seat(bpy, contact); G['fold_seated_gap_le_0.05mm'] = dict(pass_=bool(len(g1)) and float(g1.max()) <= 0.05,
            value=dict(contact_verts=int(len(contact)), base_max=round(float(gap0.max()), 4), max=round(float(g1.max()), 4)))
    except KeyError:
        G['fold_seated_gap_le_0.05mm'] = dict(pass_=False, value='missing')
    # skyline
    sky = {v: M1['skyline'][v]['n'] for v in ENDMASKS}
    G['liner_skyline_px_eq_0'] = dict(pass_=all(n == 0 for n in sky.values()), value=dict(cand=sky, base={v: M0['skyline'][v]['n'] for v in ENDMASKS}))
    X['skyline_info'] = {v: dict(base=M0['skyline'][v]['n'], cand=M1['skyline'][v]['n']) for v in INFO_MASKS}
    # backing / shut / tyre in rings
    added, shut, tyre = {}, {}, {}
    for view in M0['rings']:
        p0, p1 = M0['rings'][view]['px'], M1['rings'][view]['px']
        # wheelhouse backing = base pixels backed by a near-side part
        # excluded: the tongue = base liner pixels in the z 7.5-9.2 end zone that lie below the host silhouette of their
        # image column, i.e. below the lowest pixel showing near-side host below z 12 (the sill / lower arch end)
        hb = {}
        for k, c in p0.items():
            u, v = map(int, k.split(','))
            if c[3] is not None and c[3] < 12.0: hb[u] = max(hb.get(u, -1), v)
        def tongue(k, c):
            u, v = map(int, k.split(','))
            return c[0] in LINER and c[4] is not None and END_ZONE[0] <= c[4] <= END_ZONE[1] and v > hb.get(u, 10 ** 6)
        added[view] = sum(1 for k in p0 if p0[k][1] and not tongue(k, p0[k]) and not p1[k][1])
        X.setdefault('backing_added_owners', {})[view] = {k: [p0[k][0], p1[k][0]] for k in p0 if p0[k][1] and not tongue(k, p0[k]) and not p1[k][1]}
        X.setdefault('backing_tongue_excluded', {})[view] = sum(1 for k in p0 if p0[k][1] and tongue(k, p0[k]))
        shut[view] = (sum(1 for k in p0 if p0[k][0] == 'shut_arch'), sum(1 for k in p1 if p1[k][0] == 'shut_arch'))
        lost = [p1[k][0] for k in p0 if p0[k][0] == 'tyre_R' and p1[k][0] != 'tyre_R']
        tyre[view] = dict(lost_to_paint=sum(1 for o in lost if o in PAINT), lost_to_other=sum(1 for o in lost if o not in PAINT),
                          gained=sum(1 for k in p0 if p0[k][0] != 'tyre_R' and p1[k][0] == 'tyre_R'))
        X[f'owners_{view}'] = {o: (sum(1 for k in p0 if p0[k][0] == o), sum(1 for k in p1 if p1[k][0] == o))
                               for o in ('arch_lip_R', 'body', 'liner_R', 'liner_wall_R', 'shut_arch', 'tyre_R', 'tub', None)}
    G['backing_added_background_eq_0'] = dict(pass_=all(v == 0 for v in added.values()), value=added)
    G['door_shut_pixels_not_covered'] = dict(pass_=all(b >= a for a, b in shut.values()), value=shut)
    # the tyre itself is held by wheel_locks; on screen, tread may only be hidden by the moved painted lip
    # (the aft shoulder moving in is the build target), never by liner or anything else
    G['tyre_tread_hidden_only_by_lip'] = dict(pass_=all(v['lost_to_other'] == 0 for v in tyre.values()), value=tyre)
    # door shut clearance (3D)
    if 'arch_lip_R' in bpy.data.objects:
        L = verts(bpy.data.objects['arch_lip_R']); Sh = verts(bpy.data.objects['shut_arch']); Sh = Sh[np.abs(Sh[:, 1]) > 27]
        lt, lr = lip_polar(L, wc); st, sr = lip_polar(Sh, wc); L0 = snap['arch_lip_R']; lt0, lr0 = lip_polar(L0, wc)
        gaps, gaps0 = [], []
        for a in range(101, 176):
            s = np.abs(st - a) < 0.5
            if not s.any(): continue
            m, m0 = np.abs(lt - a) < 0.5, np.abs(lt0 - a) < 0.5
            if m.any(): gaps.append(sr[s].min() - lr[m].max())
            if m0.any(): gaps0.append(sr[s].min() - lr0[m0].max())
        G['door_shut_clearance_ge_0.05mm'] = dict(pass_=min(gaps) >= SHUT_MARGIN - 1e-3, value=dict(min=round(float(min(gaps)), 3), base_min=round(float(min(gaps0)), 3)))
    # locks: wheel, everything outside the zone, materials
    D = {}
    for n, V0 in snap.items():
        o = bpy.data.objects.get(n)
        if o is None: D[n] = 'deleted'; continue
        V1 = verts(o); d = np.linalg.norm(V1 - V0, axis=1); D[n] = (d, V0)
    wmax = max(float(D[n][0].max()) for n in WHEEL)
    tz = float(verts(bpy.data.objects['tyre_R'])[:, 2].min())
    VF = verts(bpy.data.objects['disc_F']); ax = wheel_centre(bpy)[0] - (VF[:, 0].min() + VF[:, 0].max()) / 2
    G['wheel_locks'] = dict(pass_=wmax <= 1e-6 and abs(tz) <= 1e-4 and abs(ax - 87.30) <= 0.01,
                            value=dict(max_vertex_move=round(wmax, 4), tyre_base_z=round(tz, 4), axle_sep=round(ax, 3)))
    outside = {}
    for n, v in D.items():
        if v == 'deleted' or n in WHEEL: continue
        d, V0 = v
        if n in EDIT:
            if n == 'body':
                zone = (V0[:, 0] > 24) & (V0[:, 0] < 54) & (np.abs(V0[:, 1]) > 24.0) & (V0[:, 2] > wc[1]) & (V0[:, 2] < 25)
            else:
                zone = np.ones(len(V0), bool)
            d = d[~zone]
        if len(d) and d.max() > 1e-6: outside[n] = round(float(d.max()), 4)
    G['locked_outside_zone'] = dict(pass_=not outside, value=outside or 'all 0.000')
    bm = {}
    for n in EDIT:
        o = bpy.data.objects.get(n)
        if o is None: continue
        me = o.data; a = np.empty(len(me.polygons), int); me.polygons.foreach_get('material_index', a)
        if [m.name if m else None for m in me.materials] != mats0[n] or not np.array_equal(a, pidx0[n]): bm[n] = 'changed'
    G['materials_unchanged'] = dict(pass_=not bm, value=bm or 'all identical')
    st1 = {n: mesh_stats(bpy, n) for n in EDIT}
    G['topology_open_edges_unchanged'] = dict(pass_=all(st1[n] == stats0[n] for n in EDIT), value=dict(base=stats0, cand=st1))
    cr1 = crossings(bpy)
    newc = {k: (cross0[k], cr1[k]) for k in cr1 if 'bvh' not in k and cr1[k] is not None and cross0[k] is not None and cr1[k] > cross0[k]}
    G['no_new_crossings'] = dict(pass_=not newc, value=dict(new=newc or 'none', base=cross0, cand=cr1))
    X['move_bbox'] = {n: [np.round(D[n][1][D[n][0] > 1e-6].min(0), 2).tolist(), np.round(D[n][1][D[n][0] > 1e-6].max(0), 2).tolist()]
                      for n in EDIT if D.get(n) not in (None, 'deleted') and (D[n][0] > 1e-6).any()}
    X['spokes'] = {k: dict(base=S0[k] and S0[k]['r_px'], cand=S1[k] and S1[k]['r_px'], px_per_mm=S1[k] and S1[k]['px_per_mm']) for k in S0}
    return G, X


def main(argv):
    opts = argv[2:]
    if argv and argv[0] == 'build' and len(argv) >= 2 and all(o in ('liner', 'unchanged', 'wheel', 'noliner', 'slit') for o in opts):
        ctl = [o for o in opts if o != 'liner']
        build(argv[1], ctl[0] if ctl else None, 'liner' if 'liner' in opts else None)
    else:
        raise SystemExit('usage: build OUT.blend [liner] [unchanged|wheel|noliner|slit]')


if __name__ == '__main__' and '--' in sys.argv:
    main(sys.argv[sys.argv.index('--') + 1:])
