"""P-1: exact face and tail details on iteration 37's own surface (binding ruling files/P1-lead.md).

No skin shape changes. Each detail is an independent object (lens, plate, divider) or a Boolean cutter added to
`body`'s Boolean list before its final MIRROR. Outlines come from design.json as (s, z) regions on their band and are
moved onto 37's evaluated skin by a ray along the band surface normal (ruling section 2).

    python3 details_p1.py export OUT                        # (s, z) regions -> OUT/regions.json (scipy, shapely)
    Blender -b COPY.blend -P details_p1.py -- build OUT ITEMS [--save X.blend]   # transfer, construct, gates
    python3 details_p1.py g2 OUT                            # photo rows (P1-G2) on the transferred outlines
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MIN_SEG = 0.02        # shortest ring segment kept
PITCH = 0.15          # boundary pitch in (s, z) (<= 0.20 on the skin)
GRID = 0.15           # interior grid
GAP = 0.05            # shadow gap (lens / plate outline inset)
DIV_W = 0.25          # tier / split divider width
LENS_T = 0.60         # lens / plate thickness
TAUBIN_IT = 20        # lens sheet smoothing passes
MERGE_TOL = 2e-4      # (s, z) merge tolerance of the lens pieces' shared vertices
SEAT_CLR = 0.02       # seat cutter wall clearance outside the lens walls (inside the 0.05 shadow gap)

NOSE, FB, TAIL = ('nose_plan_lo', 'nose_plan_hi'), ('fb_plan_lo', 'fb_plan_hi'), ('tail_plan_lo', 'tail_plan_hi')

# item -> curve, band, mirrored, construction. face: outer-face offset; cut: recess depth (None: no recess)
ITEMS = {
    'headlamp': dict(curve='headlamp', band=NOSE, mirror=True, face=-0.25, cut=0.25, mat='lens',
                     dividers=['indicator_split'], crease=True),
    'foglamp': dict(curve='foglamp', band=FB, mirror=True, face=-0.25, cut=0.25, mat='lens', dividers=[]),
    'plate_front': dict(curve='plate_front', band=FB, mirror=False, face=0.30, cut=None, mat='plate', dividers=[]),
    'tail_lamp': dict(curve='tail_lamp', band=TAIL, mirror=True, face=-0.25, cut=0.25, mat='tail_red', grid=0.10, taubin=35,
                      dividers=['tail_tier_1', 'tail_tier_2', 'tail_split', 'tail_reverse_split']),
    'plate_rear': dict(curve='plate_rear', band=TAIL, mirror=False, face=0.0, cut=0.30, mat='plate', dividers=[],
                       full=True),
    # T2: a trim_black skin panel (a decal 0.02 -> 0.05 proud of the skin, like 37's tail_band), from s 0 to the tail
    # lamp's inner side and from the band bottom to lid_rear_edge, with the plate pocket left open
    'tail_panel': dict(curve=None, band=TAIL, mirror=True, face=0.05, cut=None, mat='tail_panel_black', dividers=[],
                       panel=True, thick=0.03, lines=['lid_rear_edge'], taubin=0),   # raw: Taubin made 1068 body crossings
}
# R41 C-A (binding R41-ruling.md): the master black car governs the tail. 'master' = red / smoked / red by tier, split
# only by tail_tier_1 / tail_tier_2; 'silver' = P-1's amber / red / clear cells with tail_split / tail_reverse_split.
VARIANT = os.environ.get('P1_VARIANT', 'master')
if VARIANT == 'master':
    ITEMS['tail_lamp'] = dict(ITEMS['tail_lamp'], mat='lens_red', dividers=['tail_tier_1', 'tail_tier_2'])
TIER_Z = (21.71, 24.47)
INBOARD = ('tail_inboard_top', 'tail_inboard_bot')      # R41 A2 (d8W)      # tail_tier_2, tail_tier_1
# A5 lower-rim fallbacks, applied in the ruling's order (env P1_A5 = comma list of 1 / 2 / 3)
A5 = set(x for x in os.environ.get('P1_A5', '').split(',') if x)
A5_RIM = 0.30                # (s, z) band above the lamp's lowest outline z that counts as the lower rim
if os.environ.get('P1_FOG_SEAT') == '1':
    # K1 verdict 2: no P-1 cutter; the lens sits on the evaluated host after 37's kept cuts (Recess_fog stays), as 37
    # seats its own, with a dark 0.05 edge band
    ITEMS['foglamp'] = dict(curve='foglamp', band=FB, mirror=True, face=0.02, cut=None, mat='lens', dividers=[], edge=0.05)
if os.environ.get('P1_FOG_D4') == '1':
    # R41 C-D D4 (Addendum 1 fallback): lens = foglamp, recess = fog_unit (lens + 0.30, a painted border), 37's Recess_fog
    # replaced; the lens face sits P1_FOG_FACE below the skin, inside the 0.25 recess
    ITEMS['foglamp'] = dict(curve='foglamp', band=FB, mirror=True, face=float(os.environ.get('P1_FOG_FACE', '-0.10')), cut=0.25,
                            mat='lens', dividers=[], unit='fog_unit', gap=0.30,
                            pitch=0.06)     # the fog_unit bottom crosses the bumper shelf: band->skin stretch up to 2.5x


# section 2.4 one-time (s, z) re-tunes on 37's surface, each against its silver-rear-left row (searched on the
# transferred outline: outline + local transfer offset; P1/retune2.py). plate_rear has none that passes (best 0.80).
RETUNE = {'tail_lamp': (0.2, 0.2), 'tail_reverse_split': (0.5, 0.4)}

CREASE_NZ, CREASE_M, CREASE_ZMIN = 0.55, 0.30, 18.5   # the crease is searched above the lamp's lower half


# ====================================================================== python3 side
def _design():
    sys.path.insert(0, HERE)
    import design as dz
    D = dz.jload(os.environ.get('ANTARES_DESIGN', dz.DESIGN)); dz.CURVES.clear(); dz.CURVES.update(D['curves'])
    if os.environ.get('P1_NO_RETUNE') != '1':
        for n, (ds, dzz) in RETUNE.items():
            if n in dz.CURVES:
                c = dict(dz.CURVES[n]); c['cp'] = (np.asarray(c['cp'], float) + [ds, dzz]).tolist(); dz.CURVES[n] = c
    return dz


def _densify(ring, pitch=PITCH):
    """Deterministic segment subdivision so that a segment shared by two regions gets the same points."""
    a = np.asarray(ring, float)[:-1] if np.allclose(ring[0], ring[-1]) else np.asarray(ring, float)
    out = []
    for i in range(len(a)):
        p, q = a[i], a[(i + 1) % len(a)]; n = max(1, int(np.ceil(np.linalg.norm(q - p) / pitch - 1e-9)))
        out += [p + (q - p) * k / n for k in range(n)]
    out = np.array(out)
    while len(out) > 3:      # a near-duplicate pair (< MIN_SEG) loses its lexicographically larger point, in any ring order
        d = np.linalg.norm(out - np.roll(out, -1, 0), axis=1); i = int(np.argmin(d))
        if d[i] >= MIN_SEG: break
        j = (i + 1) % len(out); out = np.delete(out, j if tuple(out[j]) > tuple(out[i]) else i, 0)
    return out


def mesh_region(poly, pitch=PITCH, grid=GRID):
    """(s, z) points of a region: its densified boundary rings, then an interior grid. The triangulation is a constrained
    Delaunay on the rings, done in Blender (mathutils.geometry.delaunay_2d_cdt), so no boundary edge is lost."""
    import shapely
    rings = [_densify(np.asarray(poly.exterior.coords), pitch)] + [_densify(np.asarray(r.coords), pitch) for r in poly.interiors]
    B = np.vstack(rings)
    x0, z0, x1, z1 = poly.bounds
    gx, gz = np.meshgrid(np.arange(x0 + grid / 2, x1, grid), np.arange(z0 + grid / 2, z1, grid))
    G = np.c_[gx.ravel(), gz.ravel()]
    if len(G):
        ins = shapely.contains_xy(poly, G[:, 0], G[:, 1])
        d = shapely.distance(shapely.points(G), poly.exterior)
        for r in poly.interiors: d = np.minimum(d, shapely.distance(shapely.points(G), r))
        G = G[ins & (d > 0.6 * pitch)]
    V = np.vstack([B, G]) if len(G) else B
    return V, [len(r) for r in rings]


def band_frame(dz, band, cv, s, z, e=0.02):
    """S(s, z) and its outward unit normal (outward: away from the car's vertical centre axis, as body.band_normal)."""
    lo, hi = band; s = np.asarray(s, float); z = np.asarray(z, float)
    P = dz.band_xyz(lo, hi, s, z, cv)
    Ps = dz.band_xyz(lo, hi, s + e, z, cv) - dz.band_xyz(lo, hi, s - e, z, cv)
    Pz = dz.band_xyz(lo, hi, s, z + e, cv) - dz.band_xyz(lo, hi, s, z - e, cv)
    n = np.cross(Ps, Pz); n /= np.linalg.norm(n, axis=1)[:, None]
    n *= np.where((n[:, :2] * P[:, :2]).sum(1) < 0, -1.0, 1.0)[:, None]
    return P, n


def export(out):
    import shapely
    from shapely.geometry import Polygon, LineString
    from shapely.ops import unary_union
    dz = _design(); C = dz.CURVES; os.makedirs(out, exist_ok=True)
    res = dict(design=os.environ.get('ANTARES_DESIGN', dz.DESIGN), items={})
    for name, it in ITEMS.items():
        if it.get('panel'):
            band = it['band']; cv = dict(on=list(band))
            ql = dz.bspline(np.asarray(C['lid_rear_edge']['cp'], float), np.linspace(0, 1, 200))
            tl = np.asarray(C['tail_lamp']['cp'], float); s_in = float(tl[:, 0].min())
            zb = float(C[band[0]]['cp'][0][2])
            ql = ql[ql[:, 0] <= s_in]; top = np.r_[ql, [[s_in, np.interp(s_in, ql[:, 0], ql[:, 1])]]]
            sz = np.r_[[[0.0, zb], [s_in, zb]], top[::-1]]
            lampc = Polygon(dz.bspline(tl, np.linspace(0, 1, 2000))).buffer(0)
            pr = dz.bspline(np.asarray(C['plate_rear']['cp'], float), np.linspace(0, 1, 2000)); pr = np.r_[pr, pr[::-1] * [-1, 1]]
            if os.environ.get('P1_PLATE37', '1') == '1':     # plate_rear reverted to 37: leave 37's pocket open (cut_plate y +-9.7, z 21.6-26.8)
                pr = np.array([[-9.70, 21.60], [9.70, 21.60], [9.70, 26.80], [-9.70, 26.80]])
                # R41 Add.3 fallback: the panel overhangs the pocket's painted cut wall by POCKET_IN (band does not move)
                piy, piz = (float(q) for q in (os.environ.get('P1_POCKET_IN', '0') + ',' + os.environ.get('P1_POCKET_IN', '0')).split(',')[:2]) \
                    if ',' not in os.environ.get('P1_POCKET_IN', '0') else (float(q) for q in os.environ['P1_POCKET_IN'].split(','))
                pr = pr + np.array([[piy, piz], [-piy, piz], [-piy, -piz], [piy, -piz]])
            cut = Polygon(sz).buffer(0).difference(lampc).difference(Polygon(pr).buffer(0))
            cut = shapely.simplify(cut, 0.01); cp = np.r_[sz, sz[:1]]; clip = None
            print(f'{name}: panel s 0..{s_in:.3f}, z {zb}..lid_rear_edge, area {cut.area:.2f}')
        elif it['curve'] not in C: continue
        else:
            cv = dict(C[it['curve']]); band = it['band']; cv['on'] = list(band)
            cp = np.asarray(cv['cp'], float)
            sz = dz.bspline(cp, np.linspace(0, 1, 2000))
        if it.get('full'):            # half outline from the centreline -> the whole outline (s < 0 mirrored by on_plan)
            sz = np.r_[sz, sz[::-1] * [-1, 1]]
        if not it.get('panel'):
            cut = Polygon(sz).buffer(0)
            cut = shapely.simplify(cut, 0.01)
            clip = None
        pf = os.path.join(out, f'probe_{name}.json')
        if it.get('crease') and os.path.exists(pf):
            # the one (s, z) re-tune on 37's surface: keep the opening below 37's nose->bonnet crease (host normal
            # z-component > CREASE_NZ) by CREASE_M, so the lens and cut walls sit on one face of the skin
            Q = json.load(open(pf)); S_, Z_, NZ = (np.array(Q[k]) for k in ('s', 'z', 'nz'))
            cols = []
            for sv in np.unique(S_):
                m = (S_ == sv) & (NZ > CREASE_NZ) & (Z_ > CREASE_ZMIN)
                cols.append((sv, Z_[m].min() if m.any() else Z_.max()))
            cols = np.array(cols); zc = np.convolve(np.pad(cols[:, 1], 2, mode='edge'), np.ones(5) / 5, 'valid')
            line = np.c_[cols[:, 0], np.minimum(cols[:, 1], zc) - CREASE_M]
            clip = Polygon(np.r_[[[line[0, 0], -99]], line, [[line[-1, 0], -99]]])
            before = cut.area; cut = shapely.simplify(cut.intersection(clip), 0.005)
            print(f'{name}: clipped below 37 crease, area {before:.2f} -> {cut.area:.2f}')
        if it.get('crease'):
            x0, z0, x1, z1 = cut.bounds
            gs, gz = np.meshgrid(np.arange(x0 - 0.3, x1 + 0.3, 0.1), np.arange(z0 - 0.3, z1 + 1.0, 0.05))
            Pp, Np = band_frame(dz, band, cv, gs.ravel(), gz.ravel())
            probe = dict(s=gs.ravel().round(4).tolist(), z=gz.ravel().round(4).tolist(), P=Pp.round(6).tolist(), N=Np.round(6).tolist())
        if it.get('unit'):     # R41 C-D D4: the lens is the curve itself, the recess a separate design curve (fog_unit)
            lens = cut
            cut = shapely.simplify(Polygon(dz.bspline(np.asarray(C[it['unit']]['cp'], float), np.linspace(0, 1, 2000))).buffer(0), 0.01)
        else:
            lens = cut.buffer(-GAP, join_style='mitre') if it['cut'] is not None else cut
        lens = shapely.simplify(lens, 0.004)      # no sub-0.05 ring steps (they made CDT slivers)
        divs, dl = {}, []
        for dn in it['dividers']:
            if dn not in C: continue
            q = dz.bspline(np.asarray(C[dn]['cp'], float), np.linspace(0, 1, 400))
            d0 = q[1] - q[0]; d1 = q[-1] - q[-2]
            q = np.r_[q[:1] - 3 * d0 / np.linalg.norm(d0), q, q[-1:] + 3 * d1 / np.linalg.norm(d1)]   # run past the rim
            if dn == 'tail_reverse_split':   # from the lamp bottom up to tier 2 only (addendum)
                q = q[q[:, 1] <= 21.71 + 1e-9]
                q = np.r_[q, [[np.interp(21.71, q[:, 1], q[:, 0]), 21.71]]]
            band_poly = LineString(q).simplify(0.002).buffer(DIV_W / 2, cap_style='flat')
            if dn == 'tail_reverse_split':
                band_poly = band_poly.intersection(shapely.box(-99, -99, 99, 21.71 - DIV_W / 2 + 1e-6))
            dl.append(band_poly)
        D = unary_union(dl) if dl else None
        if it.get('edge'):
            ring = cut.difference(cut.buffer(-it['edge'], join_style='mitre'))
            D = ring if D is None else unary_union([D, ring])
        pieces = []
        rest = lens.difference(D) if D is not None else lens
        if it.get('panel') and VARIANT == 'master' and all(k in C for k in INBOARD):
            # R41 A2 (d8W): the red inboard bands are material regions of the panel sheet (one mesh, shared edges)
            bands = [Polygon(dz.bspline(np.asarray(C[k]['cp'], float), np.linspace(0, 1, 800))).buffer(0) for k in INBOARD]
            if os.environ.get('P1_BAND_SQ') == '1':     # Addendum 6.6: square ends (corner radius 0) on the design's extents
                bands = [shapely.box(*b.bounds) for b in bands]
            bands = unary_union(bands)
            red = rest.intersection(bands); rest = rest.difference(bands)
            for k, g in enumerate(sorted(list(red.geoms) if hasattr(red, 'geoms') else [red], key=lambda g: g.centroid.y)):
                if g.area < 0.05: continue
                pieces.append(dict(role='lens', name=f'{name}_p1_band{k}', poly=g, mat='lens_red'))
                print(f'{name}: A2 band {k} s {g.bounds[0]:.3f}..{g.bounds[2]:.3f} z {g.bounds[1]:.3f}..{g.bounds[3]:.3f} area {g.area:.2f}')
        geoms = list(rest.geoms) if hasattr(rest, 'geoms') else [rest]
        for k, g in enumerate(sorted(geoms, key=lambda g: (g.centroid.y, g.centroid.x))):
            if g.area < 0.05: continue
            pieces.append(dict(role='lens', name=f'{name}_p1_{k}', poly=g, mat=piece_mat(dz, name, g, it['mat'])))
        if D is not None:
            dd = lens.intersection(D); dgs = list(dd.geoms) if hasattr(dd, 'geoms') else [dd]
            for k, g in enumerate(dgs):
                if g.area < 1e-3: continue
                pieces.append(dict(role='divider', name=f'{name}_p1_div{k}', poly=g, mat='trim_black'))
        if it['cut'] is not None:
            if name == 'tail_lamp' and '1' in A5:      # R41 A5 fallback 1: lower rim of the cutter 0.15 below the lamp's
                zlo = cut.bounds[1]                   # lower edge (the lens keeps its own edge)
                low = cut.intersection(shapely.box(-99, -99, 99, zlo + A5_RIM))
                from shapely import affinity
                cut = unary_union([cut, affinity.translate(low, 0, -0.15)]).buffer(0)
                print(f'{name}: A5-1 cutter lower rim {zlo:.3f} -> {cut.bounds[1]:.3f}')
            pieces.append(dict(role='cut', name=f'cut_{name}_p1', poly=cut, mat='trim_black'))
            pieces.append(dict(role='seat', name=f'cut_{name}_p1_seat', poly=lens.buffer(0.005, join_style='mitre'),
                               mat='trim_black'))     # 0.005 clear of the lens walls: no coincident faces
        R = dict(band=list(band), mirror=it['mirror'], face=it['face'], cut=it['cut'], pieces=[], thick=it.get('thick', LENS_T),
                 panel=bool(it.get('panel')), taubin=it.get('taubin', TAUBIN_IT), gap=it.get('gap', GAP))
        for p in pieces:
            pt = it.get('pitch', PITCH) if p['role'] == 'cut' else PITCH
            poly = shapely.segmentize(p['poly'], pt) if p['role'] in ('cut', 'seat') else p['poly']
            V, rings = mesh_region(poly, pitch=pt, grid=it.get('grid', GRID))
            P, N = band_frame(dz, band, cv, V[:, 0], V[:, 1])
            if it.get('unit'):
                # C-D D4: fog_unit's bottom (z 8.57) lies at the band's lower edge, where the band normal turns near-vertical
                # and the ray lands 0.3 lower on the skin (0.35 ring chords); lens, unit and outline go along the plan normal
                N = N * [1, 1, 0]; N /= np.linalg.norm(N, axis=1)[:, None]
            R['pieces'].append(dict(role=p['role'], name=p['name'], mat=p['mat'], sz=V.round(6).tolist(), rings=rings,
                                    P=P.round(6).tolist(), N=N.round(6).tolist()))
        # the outline itself (dense, in curve parameter t) for P1-G1 / P1-G2, and the s-shifted G2 control
        for tag, ds in (('outline', 0.0), ('outline_s1', 1.0)):
            t = np.linspace(0, 1, 1500)
            if it.get('panel'):
                from shapely.geometry import LineString as _LS
                ring = _LS(np.asarray(cut.exterior.coords) if hasattr(cut, 'exterior') else np.asarray(max(cut.geoms, key=lambda g: g.area).exterior.coords))
                q = np.array([ring.interpolate(u, normalized=True).coords[0] for u in t])
            else: q = dz.bspline(cp, t)
            if clip is not None:      # the re-tuned outline: points above the crease line moved down onto it
                q[:, 1] = np.minimum(q[:, 1], np.interp(q[:, 0], line[:, 0], line[:, 1]))
            q[:, 0] += ds
            P, N = band_frame(dz, band, cv, q[:, 0], q[:, 1])
            if it.get('unit'): N = N * [1, 1, 0]; N /= np.linalg.norm(N, axis=1)[:, None]
            R[tag] = dict(sz=q.round(6).tolist(), P=P.round(6).tolist(), N=N.round(6).tolist())
        R['lines'] = {}
        for dn in it['dividers'] + it.get('lines', []):
            if dn not in C: continue
            t = np.linspace(0, 1, 600); q = dz.bspline(np.asarray(C[dn]['cp'], float), t)
            P, N = band_frame(dz, band, cv, q[:, 0], q[:, 1])
            P1, N1 = band_frame(dz, band, cv, q[:, 0] + 1.0, q[:, 1])
            R['lines'][dn] = dict(sz=q.round(6).tolist(), P=P.round(6).tolist(), N=N.round(6).tolist(),
                                  P1=P1.round(6).tolist(), N1=N1.round(6).tolist())
        if it.get('crease'): R['probe'] = probe
        R['clip'] = None if clip is None else np.asarray(clip.exterior.coords).round(5).tolist()
        res['items'][name] = R
        print(f'{name}: ' + ', '.join(f"{p['name']}({p['role']},{p['mat']}) v{len(p['sz'])}" for p in R['pieces']))
    json.dump(res, open(os.path.join(out, 'regions.json'), 'w'))


def piece_mat(dz, item, g, default):
    """Section 4 palette per lens piece, by its (s, z) centroid."""
    if item != 'tail_lamp': return default
    C = dz.CURVES; s, z = g.centroid.x, g.centroid.y
    if VARIANT == 'master':       # A1: red above tail_tier_1, smoked between the tiers, red below tail_tier_2
        return 'lens_smoked' if TIER_Z[0] < z < TIER_Z[1] else 'lens_red'

    def s_at(name, z):
        q = dz.bspline(np.asarray(C[name]['cp'], float), np.linspace(0, 1, 400)); o = np.argsort(q[:, 1])
        return float(np.interp(z, q[o, 1], q[o, 0]))
    if 'tail_split' not in C: return 'tail_amber' if z > 24.47 else 'tail_red'      # fallback 4
    if s < s_at('tail_split', z): return 'tail_red'
    if z < 21.71 and 'tail_reverse_split' in C and s < s_at('tail_reverse_split', z): return 'lens_clear'
    return 'tail_amber'


# ---------------------------------------------------------------------- P1-G2 (python3)
def g2(out):
    dz = _design(); ctx = dz.Ctx(); T = json.load(open(os.path.join(out, 'transferred.json')))
    LIM = {('headlamp', 'photo-side'): 0.50}
    rows = []
    for name, it in T['items'].items():
        base = ITEMS[name]; cv = dict(dz.CURVES[base['curve']]) if base['curve'] else dict(checks=[]); cv['on'] = list(base['band'])
        for tag in ('outline', 'outline_s1', 'outline_raw'):
            if tag not in it: continue
            P = np.asarray(it[tag], float); tt = np.linspace(0, 1, len(P))
            orig_eval = dz.evaluate

            def ev(c, m=200, t0=0.0, t1=1.0, P=P, tt=tt):
                t = dz.tspan(t0, t1, m); return np.c_[[np.interp(t, tt, P[:, k]) for k in range(3)]].T
            dz.evaluate = ev
            try:
                for ck in cv.get('checks', []):
                    if ck.get('info') or ck['cam'] not in ctx.C or ck['line'] not in ctx.L.get(ck['cam'], {}): continue
                    v, p1, p2 = ctx.check_line([cv], ck)
                    lim = LIM.get((name, ck['cam']), 0.40 if base['band'] != TAIL else 0.50)
                    rows.append(dict(item=name, curve=base['curve'], set=tag, cam=ck['cam'], line=ck['line'], m2=round(v, 3),
                                     lim=lim, ok=bool(v <= lim)))
            finally:
                dz.evaluate = orig_eval
        for dn, L in it.get('lines', {}).items():
            cvd = dict(dz.CURVES[dn]); cvd['on'] = list(base['band'])
            for tag in ('P', 'P_s1', 'P_z1'):      # P_z1: the line moved 1.0 up (the control for level lines)
                P = np.asarray(L['P'], float) + [0, 0, 1.0] if tag == 'P_z1' else np.asarray(L[tag], float); tt = np.linspace(0, 1, len(P)); orig_eval = dz.evaluate

                def ev(c, m=200, t0=0.0, t1=1.0, P=P, tt=tt):
                    t = dz.tspan(t0, t1, m); return np.c_[[np.interp(t, tt, P[:, k]) for k in range(3)]].T
                dz.evaluate = ev
                try:
                    for ck in cvd.get('checks', []):
                        if ck.get('info') or ck['cam'] not in ctx.C or ck['line'] not in ctx.L.get(ck['cam'], {}): continue
                        v, p1, p2 = ctx.check_line([cvd], ck)
                        lim = 0.40
                        rows.append(dict(item=name, curve=dn, set={'P': 'line', 'P_s1': 'line_s1', 'P_z1': 'line_z1'}[tag], cam=ck['cam'],
                                         line=ck['line'], m2=round(v, 3), lim=lim, ok=bool(v <= lim)))
                finally:
                    dz.evaluate = orig_eval
    json.dump(rows, open(os.path.join(out, 'g2.json'), 'w'), indent=1)
    for r in rows: print(f"G2 {r['item']:12s} {r['curve']:18s} {r['set']:11s} {r['cam']:18s} {r['line']:22s} {r['m2']:.3f} / {r['lim']:.2f} {'PASS' if r['ok'] else 'FAIL'}")


# ====================================================================== Blender side
REPLACED = {
    'headlamp': ['headlamp', 'lamp_frame_in', 'lamp_frame_low', 'lamp_frame_top', 'indicator', 'ind_frame_low', 'ind_frame_top'],
    'foglamp': ['foglamp'],
    'plate_front': ['plate_front'],
    'tail_lamp': ['tail_lamp_top', 'tail_lamp_mid', 'tail_lamp_low', 'tail_strip_top', 'tail_strip_mid', 'tail_strip_low'],
    'tail_panel': ['tail_band', 'tail_band_hi', 'tail_band_lo'],
    'plate_rear': ['plate_rear', 'plate_pocket'],
}
REPLACED_CUTTERS = {'plate_rear': 'Recess_plate'}       # only where the outline moves (section 1)
if os.environ.get('P1_FOG_D4') == '1': REPLACED_CUTTERS['foglamp'] = 'Recess_fog'      # C-D D4: replaced, not stacked
HOSTS = {NOSE: ['body'], FB: ['bumper_front_skin', 'body'], TAIL: ['body']}
SKINS = ('body', 'bumper_front_skin', 'bumper_rear_skin', 'spoiler_front')
# section 4 colours; amber / red / clear sampled from the photos (see the report)
def _lin(c): return tuple(round(((x + 0.055) / 1.055) ** 2.4, 4) for x in c)


# section 4: medians sampled on silver-rear-left (near lamp, upper and middle tiers either side of tail_split_near;
# the clear cell between tail_reverse_split_near and tail_split_near on the bottom tier), sRGB -> linear base colour.
# amber sRGB (0.353, 0.192, 0.083) hue 24 deg; red (0.136, 0.061, 0.074) hue -12 deg; clear (0.250) grey, no hue
SAMPLED = {'tail_amber': _lin((0.353, 0.192, 0.083)), 'tail_red': _lin((0.136, 0.061, 0.074)), 'lens_clear': _lin((0.250, 0.250, 0.250))}
# K3 verdict material fix (lead, binding): Principled linear RGB and roughness; hue within 15 deg of the sample (G7)
PALETTE = {'tail_amber': (0.85, 0.30, 0.02), 'tail_red': (0.45, 0.010, 0.020), 'lens_clear': (0.55, 0.55, 0.55),
           'tail_panel_black': (0.015, 0.015, 0.015),
           'lens_red': (0.45, 0.01, 0.02), 'lens_smoked': (0.035, 0.032, 0.035)}         # R41 A1 (master)
ROUGH = {'tail_amber': 0.15, 'tail_red': 0.15, 'lens_clear': 0.10, 'tail_panel_black': 0.35, 'lens_red': 0.25, 'lens_smoked': 0.25}
SPEC = {'tail_panel_black': 0.02, 'lens_smoked': 0.2}     # Specular IOR Level: P-1 G8 finish; R41 A1 smoked
if os.environ.get('P1_FINISH', 'vc') == 'vc':     # R41 Addendum 6.1 / 6.2: matte 'vc' lens finish, panel specular 0.01
    PALETTE['lens_smoked'] = (0.005, 0.005, 0.005); PALETTE['lens_red'] = (0.12, 0.002, 0.005)   # vc as rendered at K1
    ROUGH.update(lens_red=0.5, lens_smoked=0.6); SPEC.update(lens_red=0.05, lens_smoked=0.0, tail_panel_black=0.01)
    ROUGH['tail_panel_black'] = float(os.environ.get('P1_PANEL_ROUGH', ROUGH['tail_panel_black']))
SAT_FLOOR = {'tail_amber': 0.85, 'tail_red': 0.85}      # (max - min) / max, linear
HUE_SAMPLED = {'tail_amber': 24.0, 'tail_red': -12.0}   # degrees, from silver-rear-left


def _hue_sat(c):
    import colorsys
    h, _, v = colorsys.rgb_to_hsv(*c[:3]); h = h * 360.0; h = h - 360.0 if h > 180 else h
    return h, (max(c[:3]) - min(c[:3])) / max(max(c[:3]), 1e-9)


def _bl():
    import bpy, bmesh
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    return bpy, bmesh, Vector, BVHTree


def eval_mesh(ob, disable=()):
    """World-space (V, T, vertex normals) of an object's evaluated mesh, with the named modifier types/names off."""
    bpy = _bl()[0]; saved = []
    for m in ob.modifiers:
        if m.type in disable or m.name in disable: saved.append((m, m.show_viewport)); m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = ob.evaluated_get(dg); me = e.to_mesh()
    me.calc_loop_triangles(); W = np.array(e.matrix_world)
    V = np.array([v.co for v in me.vertices], float).reshape(-1, 3); V = V @ W[:3, :3].T + W[:3, 3]
    N = np.array([v.normal for v in me.vertices], float).reshape(-1, 3) @ W[:3, :3].T
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    T = np.array([t.vertices for t in me.loop_triangles], int).reshape(-1, 3)
    e.to_mesh_clear()
    for m, v in saved: m.show_viewport = v
    bpy.context.evaluated_depsgraph_get().update()
    return V, T, N


class Host:
    """One host skin: its evaluated triangles, BVH and smooth normals (section 2 step 1)."""
    def __init__(self, name, V, T, N, outer=None):
        BVHTree = _bl()[3]
        self.name, self.V, self.T, self.N = name, V, T, N
        self.outer = np.ones(len(T), bool) if outer is None else outer
        self.bvh = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(t) for t in T])
        fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); self.FN = fn / (np.linalg.norm(fn, axis=1)[:, None] + 1e-15)

    def smooth_n(self, p, ti):
        a, b, c = self.V[self.T[ti]]; v0, v1, v2 = b - a, c - a, p - a
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 + 1e-30
        v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; u = 1 - v - w
        n = u * self.N[self.T[ti, 0]] + v * self.N[self.T[ti, 1]] + w * self.N[self.T[ti, 2]]
        return n / np.linalg.norm(n)

    def phong(self, p, ti):
        """Phong-tessellated point for p on triangle ti: the smooth host surface the faceted skin approximates (the lens
        and plate sheets ride on it, so they do not inherit the subsurf facets' kinks)."""
        a, b, c = self.V[self.T[ti]]; v0, v1, v2 = b - a, c - a, p - a
        d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 + 1e-30
        v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; u = 1 - v - w
        q = 0.0
        for wt, vi in ((u, self.T[ti, 0]), (v, self.T[ti, 1]), (w, self.T[ti, 2])):
            n = self.N[vi]; q = q + wt * (p - ((p - self.V[vi]) @ n) * n)
        return q

    def outward_hits(self, p, d, tmax=3.5):
        """Every hit along the ray p + t d (0 < t <= tmax) on a face that faces along +/-n_out (sign returned)."""
        Vector = _bl()[2]; out = []; o = Vector(p); dv = Vector(d); t0 = 0.0
        for _ in range(8):
            loc, nor, ti, dist = self.bvh.ray_cast(o, dv, tmax - t0)
            if loc is None: break
            t0 += dist; out.append((t0, ti, np.array(loc))); o = loc + dv * 1e-5; t0 += 1e-5
        return out


def transfer(hosts, P, N, front, PH=None):
    """Section 2: P + t n_S (|t| <= 3.5, outward-facing face, nearest); fallback a the +/-x ray; fallback b closest point."""
    H = np.zeros_like(P); HN = np.zeros_like(P); meth = np.zeros(len(P), int); which = []
    xo = np.array([-1.0 if front else 1.0, 0, 0])
    for i, (p, n) in enumerate(zip(P, N)):
        best = None
        for k, (dirs, ref) in enumerate((((n, -n), n), ((xo, -xo), xo))):
            for h in hosts:
                for d in dirs:
                    for t, ti, loc in h.outward_hits(p, d):
                        if h.outer[ti] and h.FN[ti] @ ref > 0.2 and (best is None or t < best[0]): best = (t, h, ti, loc)
            if best is not None: meth[i] = k; break
        if best is None:
            Vector = _bl()[2]; cand = []
            for h in hosts:
                loc, nor, ti, dist = h.bvh.find_nearest(Vector(p))
                if loc is not None: cand.append((dist, h, ti, np.array(loc)))
            best = min(cand, key=lambda c: c[0]); meth[i] = 2
        _, h, ti, loc = best; H[i] = loc; HN[i] = h.smooth_n(loc, ti); which.append(h.name)
    return H, HN, meth, which


def host_set(band):
    bpy = _bl()[0]; hs = []
    for nm in HOSTS[tuple(band)]:
        ob = bpy.data.objects[nm]
        dis = ('BOOLEAN', 'Symmetry', 'NODES') if nm == 'body' else ('NODES',)
        V, T, N = eval_mesh(ob, disable=dis)
        # the outer skin only: triangles of the solidified skin that lie on the same object evaluated without its shell
        V0, T0, _ = eval_mesh(ob, disable=dis + ('SOLIDIFY', 'SMOOTH', 'BEVEL'))
        bv = _bl()[3].FromPolygons([tuple(p) for p in V0], [tuple(t) for t in T0]); Vector = _bl()[2]
        C = V[T].mean(1); outer = np.array([bv.find_nearest(Vector(c))[3] < 0.05 for c in C])
        hs.append(Host(nm, V, T, N, outer))
        print(f'host {nm}: {len(T)} tris, outer {outer.sum()}')
    return hs


def new_mesh_obj(name, V, F, mat, coll):
    bpy = _bl()[0]
    if name in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    ob = bpy.data.objects.new(name, me); coll.objects.link(ob)
    if mat: ob.data.materials.append(get_mat(mat))
    return ob


def get_mat(name):
    bpy = _bl()[0]
    if name in bpy.data.materials and name not in PALETTE: return bpy.data.materials[name]
    if name in bpy.data.materials: m = bpy.data.materials[name]     # 37's tail_red: used only by the replaced tail objects
    elif name != 'tail_panel_black' and 'tail_red' in bpy.data.materials:
        m = bpy.data.materials['tail_red'].copy(); m.name = name       # the same lens shader as 37's tail lamps
    else:
        m = bpy.data.materials.new(name); m.use_nodes = True
    c = PALETTE[name]; b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*c, 1.0); b.inputs['Roughness'].default_value = ROUGH[name]
    if name in SPEC: b.inputs['Specular IOR Level'].default_value = SPEC[name]
    m.diffuse_color = (*c, 1.0); return m


def cdt(sz, rings):
    """Constrained Delaunay of the region (outer ring first, then holes), inside only; no new vertices allowed."""
    from mathutils import Vector
    from mathutils.geometry import delaunay_2d_cdt
    edges, faces, k = [], [], 0
    for n in rings:
        idx = list(range(k, k + n)); faces.append(idx); edges += [(idx[i], idx[(i + 1) % n]) for i in range(n)]; k += n
    vo, eo, fo, ov, oe, of = delaunay_2d_cdt([Vector(p) for p in sz], edges, [faces[0]], 2, 1e-7, True)
    assert len(vo) == len(sz), f'CDT added vertices {len(vo)} vs {len(sz)}'
    m = [o[0] for o in ov]
    F = np.array([[m[i] for i in f] for f in fo], int)
    if len(rings) > 1:          # drop triangles inside holes
        import mathutils
        keep = []
        for f in F:
            c = sz[f].mean(0); inside_hole = False; k = rings[0]
            for n in rings[1:]:
                ring = sz[k:k + n]; k += n
                if _pip(c, ring): inside_hole = True
            keep.append(not inside_hole)
        F = F[np.array(keep)]
    return F


def _pip(p, ring):
    x, y = p; inside = False; n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]; x2, y2 = ring[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): inside = not inside
    return inside


def orient(F, V, N):
    """Wind each triangle so its normal agrees with the host normal."""
    F = np.asarray(F, int); fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    flip = (fn * N[F].mean(1)).sum(1) < 0; F[flip] = F[flip][:, ::-1]; return F


def boundary_edges(F):
    from collections import Counter
    c = Counter(); d = {}
    for f in F:
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
            k = (min(a, b), max(a, b)); c[k] += 1; d[k] = (a, b)
    return [d[k] for k, v in c.items() if v == 1]


def taubin(V, F, NV, iters=TAUBIN_IT, lam=0.5, mu=-0.53):
    """Taubin smoothing of the lens sheet (no shrinkage): removes the host facets' kinks at their 0.3-0.5 scale and keeps
    the skin's curvature. Only the normal component moves (no tangential sliding), so the outline stays where it was transferred."""
    from collections import defaultdict
    nb = defaultdict(set); ec = defaultdict(int)
    for f in F:
        for k in range(3):
            a, b = int(f[k]), int(f[(k + 1) % 3]); nb[a].add(b); nb[b].add(a); ec[(min(a, b), max(a, b))] += 1
    bnb = defaultdict(set)
    for (a, b), c in ec.items():
        if c == 1: bnb[a].add(b); bnb[b].add(a)
    L = [sorted(nb[i]) for i in range(len(V))]
    X = V.copy()
    for _ in range(iters):
        for f_ in (lam, mu):
            D = np.array([X[l].mean(0) - X[i] for i, l in enumerate(L)]); D = (D * NV).sum(1)[:, None] * NV
            X = X + f_ * D
    return X


def solid_from_sheet(H, HN, F, top, bot):
    """Closed solid: the sheet swept along the host normal from offset `top` down to `bot` (walls square to the floor)."""
    n = len(H); A = H + top * HN; B = H + bot * HN; V = np.r_[A, B]
    Fs = [list(f) for f in F] + [[f[0] + n, f[2] + n, f[1] + n] for f in F]
    for a, b in boundary_edges(F): Fs.append([b, a, a + n, b + n])
    return V, Fs


def probe(out, name):
    R = json.load(open(os.path.join(out, 'regions.json'))); it = R['items'][name]; Q = it['probe']
    hosts = host_set(tuple(it['band']))
    H, HN, meth, _ = transfer(hosts, np.array(Q['P']), np.array(Q['N']), tuple(it['band']) != TAIL)
    json.dump(dict(s=Q['s'], z=Q['z'], nz=HN[:, 2].round(4).tolist(), meth=meth.tolist()), open(os.path.join(out, f'probe_{name}.json'), 'w'))
    print('probe', name, len(H), 'methods', np.bincount(meth, minlength=3))


def _mkey(key, p, tol=MERGE_TOL):
    """Grid key of an (s, z) point, snapped to an existing key within tol (shared piece boundaries merge exactly)."""
    q = (int(round(p[0] / tol)), int(round(p[1] / tol)))
    for dx in (0, -1, 1):
        for dy in (0, -1, 1):
            k = (q[0] + dx, q[1] + dy)
            if k in key: return k
    return q


def build(out, items, save=None):
    bpy, bmesh, Vector, BVHTree = _bl()
    R = json.load(open(os.path.join(out, 'regions.json')))
    coll = bpy.data.collections.get('P1') or bpy.data.collections.new('P1')
    if coll.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(coll)
    body = bpy.data.objects['body']
    log = dict(items={}, transfer={})
    T = dict(items={})
    hosts_cache = {}
    for name in items:
        if name not in R['items']: continue
        it = R['items'][name]; band = tuple(it['band']); front = band != TAIL
        if band not in hosts_cache: hosts_cache[band] = host_set(band)
        hosts = hosts_cache[band]
        rec = dict(pieces=[], methods={}); parts = []
        for p in it['pieces']:
            P, N = np.array(p['P']), np.array(p['N'])
            F = cdt(np.array(p['sz']), p['rings'])
            H, HN, meth, which = transfer(hosts, P, N, front)
            F = orient(F, H, HN)
            rec['methods'][p['name']] = [int((meth == k).sum()) for k in range(3)]
            if p['role'] in ('lens', 'divider'):
                parts.append((p, np.array(p['sz']), H, HN, F))
                rec['pieces'].append(dict(name=p['name'], role=p['role'], mat=p['mat'], H=H.round(6).tolist(), HN=HN.round(6).tolist(),

                                          F=F.tolist(), raw=P.tolist()))
                continue
            else:
                if p['role'] == 'cut': top, bot = 0.30, -it['cut']
                else: top, bot = -it['cut'] + 0.05, it['face'] - LENS_T - 0.02
                if name == 'tail_lamp' and p['role'] == 'seat' and '3' in A5: bot -= 0.10     # R41 A5 fallback 3
                V, Fs = solid_from_sheet(H, HN, F, top, bot)
                ob = new_mesh_obj(p['name'], V, Fs, None, coll)
                bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
                ob.display_type = 'WIRE'; ob.hide_render = True
                if it['mirror']:
                    mm = ob.modifiers.new('Mirror', 'MIRROR'); mm.use_axis = (False, True, False); mm.use_mirror_merge = False
                bm_ = body.modifiers.new(f"P1_{p['name']}", 'BOOLEAN'); bm_.object = ob; bm_.operation = 'DIFFERENCE'; bm_.solver = 'EXACT'
                if name == 'tail_lamp' and p['role'] == 'cut' and '2' in A5: bm_.use_self = True    # R41 A5 fallback 2
                # a replaced cutter's slot keeps the later Exact Booleans' input unchanged (C-D D4: cutting after the tail
                # lamp's Booleans moved its rim vertices up to 0.016)
                at = REPLACED_CUTTERS.get(name) if os.environ.get('P1_FOG_D4') == '1' else None
                k = list(body.modifiers).index(body.modifiers[at or 'Symmetry']); body.modifiers.move(len(body.modifiers) - 1, k)
            ob['p1_item'] = name; ob['p1_role'] = p['role']; ob['p1_face'] = it['face']; ob['p1_cut'] = it['cut'] or 0.0
            rec['pieces'].append(dict(name=p['name'], role=p['role'], mat=p['mat'], H=H.round(6).tolist(), HN=HN.round(6).tolist(),
                                      F=F.tolist(), raw=P.tolist()))
        if parts:
            # one lens object per item: the pieces share their boundary vertices (no internal walls); material per face
            key = {}; V = []; Fs = []; mi = []; pid = []; mats = []
            for k, (p, sz, H, HN, F) in enumerate(parts):
                if p['mat'] not in mats: mats.append(p['mat'])
                loc = []
                for j in range(len(H)):
                    kk = _mkey(key, sz[j])
                    if kk not in key: key[kk] = len(V); V.append(H[j] + it['face'] * HN[j])
                    loc.append(key[kk])
                for f in F: Fs.append([loc[f[0]], loc[f[1]], loc[f[2]]]); mi.append(mats.index(p['mat'])); pid.append(k)
            # a closed solid swept along the host normal (walls square to the skin, like the seat cutter): face -> face-0.6
            NV = np.array([parts[0][3][0]] * len(V)); src = {}
            for k, (p, sz, H, HN, F) in enumerate(parts):
                for j in range(len(H)): NV[key[_mkey(key, sz[j])]] = HN[j]
            V0 = taubin(np.array(V), np.array(Fs), NV, iters=int(os.environ.get('P1_TAUBIN_' + name.upper(), it.get('taubin', TAUBIN_IT)))); nF = len(Fs)
            for k, (p, sz, H, HN, F) in enumerate(parts):      # the smoothed sheet, per piece, for P1-G3
                loc = [key[_mkey(key, sz[j])] for j in range(len(H))]
                rp = next(r for r in rec['pieces'] if r['name'] == p['name']); rp['S'] = V0[loc].round(6).tolist()
                rp['smooth_dev'] = float(np.linalg.norm(V0[loc] - (H + it['face'] * HN), axis=1).max())
            Vs_, Fs_ = solid_from_sheet(V0, NV, np.array(Fs), 0.0, -it.get('thick', LENS_T))
            ob = new_mesh_obj(f'{name}_p1_lens', Vs_, Fs_, mats[0], coll)
            bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(ob.data); bm.free()
            mi = mi + mi + [mats.index('trim_black') if 'trim_black' in mats else 0] * (len(Fs_) - 2 * nF)
            pid = pid + pid + [-1] * (len(Fs_) - 2 * nF)
            for mname in mats[1:]: ob.data.materials.append(get_mat(mname))
            ob.data.polygons.foreach_set('material_index', mi)
            at = ob.data.attributes.new('p1_piece', 'INT', 'FACE'); at.data.foreach_set('value', pid)
            if it['mirror']:
                mm = ob.modifiers.new('Mirror', 'MIRROR'); mm.use_axis = (False, True, False); mm.use_mirror_merge = False
            sm = [True] * nF + [False] * (len(Fs_) - nF); ob.data.polygons.foreach_set('use_smooth', sm)
            ob['p1_item'] = name; ob['p1_role'] = 'lens'; ob['p1_face'] = it['face']; ob['p1_cut'] = it['cut'] or 0.0
            ob['p1_pieces'] = json.dumps([p['name'] for p, *_ in parts])
            so = bpy.data.objects.get(f'cut_{name}_p1_seat')
            if so is not None:
                # the seat from the lens sheet itself: the same sweep direction as the lens walls, rim pushed 0.02 out
                X = V0.copy(); bF = boundary_edges(np.array(Fs)); bn = {}
                for a_, b_ in bF: bn.setdefault(a_, []).append(b_); bn.setdefault(b_, []).append(a_)
                cen = V0.mean(0)
                for i, l in bn.items():
                    t = V0[l[-1]] - V0[l[0]]; o_ = np.cross(t, NV[i]); o_ /= np.linalg.norm(o_) + 1e-15
                    inn = [j for f in Fs if i in f for j in f if j not in bn]
                    ref = V0[i] - (V0[inn].mean(0) if inn else cen)
                    X[i] = V0[i] + SEAT_CLR * (o_ if o_ @ ref >= 0 else -o_)
                Vq, Fq = solid_from_sheet(X, NV, np.array(Fs), -it['face'] - it['cut'] + 0.05, -LENS_T - 0.02)
                me_ = bpy.data.meshes.new(so.name); me_.from_pydata([tuple(v) for v in Vq], [], [tuple(f) for f in Fq]); me_.update()
                bm = bmesh.new(); bm.from_mesh(me_); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me_); bm.free()
                so.data = me_
        # the outline and divider lines, transferred (P1-G1 / P1-G2)
        Tit = dict(lines={})
        for tag in ('outline', 'outline_s1'):
            P, N = np.array(it[tag]['P']), np.array(it[tag]['N'])
            H, HN, meth, _ = transfer(hosts, P, N, front); Tit[tag] = H.round(6).tolist()
            if tag == 'outline':
                Tit['outline_raw'] = P.tolist(); rec['methods']['outline'] = [int((meth == k).sum()) for k in range(3)]
        for dn, L in it['lines'].items():
            P, N = np.array(L['P']), np.array(L['N']); H, HN, meth, _ = transfer(hosts, P, N, front)
            H1 = transfer(hosts, np.array(L['P1']), np.array(L['N1']), front)[0]
            Tit['lines'][dn] = dict(P=H.round(6).tolist(), P_s1=H1.round(6).tolist(), raw=P.tolist())
            rec['methods'][dn] = [int((meth == k).sum()) for k in range(3)]
        T['items'][name] = Tit
        for o in REPLACED.get(name, []):
            if o in bpy.data.objects: bpy.data.objects[o].hide_render = True; bpy.data.objects[o].hide_viewport = True
        if name in REPLACED_CUTTERS: body.modifiers[REPLACED_CUTTERS[name]].show_viewport = False; body.modifiers[REPLACED_CUTTERS[name]].show_render = False
        log['items'][name] = rec
        print(f'built {name}: methods {rec["methods"]}')
    if any(i in items for i in ('headlamp', 'foglamp', 'plate_front')) and os.environ.get('P1_FOG_D4') != '1': material_changes()   # C-D: done in 37
    json.dump(T, open(os.path.join(out, 'transferred.json'), 'w'))
    json.dump(log, open(os.path.join(out, 'build.json'), 'w'))
    if save: bpy.ops.wm.save_as_mainfile(filepath=save)


# ---------------------------------------------------------------------- material-only changes (section 4)
def material_changes():
    """strip_front: top 0.40 of its height brightwork, the rest trim_black, by a material boundary only (a per-vertex
    distance-below-the-top attribute drives the shader; no geometry change). The grille frame (grille_top) body paint."""
    bpy = _bl()[0]; ob = bpy.data.objects['strip_front']; me = ob.data
    V = np.array([v.co for v in me.vertices], float)
    d = np.array([V[np.linalg.norm(V[:, :2] - v[:2], axis=1) < 0.6, 2].max() - v[2] for v in V])
    a = me.attributes.get('p1_top_d') or me.attributes.new('p1_top_d', 'FLOAT', 'POINT')
    for i, x in enumerate(d): a.data[i].value = float(x)
    m = bpy.data.materials.get('strip_front_p1')
    if m is None:
        m = bpy.data.materials.new('strip_front_p1'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader')
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'p1_top_d'
        cmp_ = nt.nodes.new('ShaderNodeMath'); cmp_.operation = 'GREATER_THAN'; cmp_.inputs[1].default_value = 0.40
        g1 = nt.nodes.new('ShaderNodeGroup'); g2 = nt.nodes.new('ShaderNodeGroup')
        # reuse the two materials' own surface shaders by copying their node trees into groups would be heavy; use BSDFs
        b1 = nt.nodes.new('ShaderNodeBsdfPrincipled'); b2 = nt.nodes.new('ShaderNodeBsdfPrincipled')
        nt.nodes.remove(g1); nt.nodes.remove(g2)
        for b, src in ((b1, 'brightwork'), (b2, 'trim_black')):
            sb = bpy.data.materials[src].node_tree.nodes.get('Principled BSDF')
            for k in ('Base Color', 'Metallic', 'Roughness'):
                if sb is not None: b.inputs[k].default_value = sb.inputs[k].default_value
        nt.links.new(at.outputs['Fac'], cmp_.inputs[0]); nt.links.new(cmp_.outputs[0], mix.inputs[0])
        nt.links.new(b1.outputs[0], mix.inputs[1]); nt.links.new(b2.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0])
        m.diffuse_color = bpy.data.materials['brightwork'].diffuse_color
    ob.data.materials[0] = m
    bpy.data.objects['grille_top'].data.materials[0] = bpy.data.materials['paint']


# ---------------------------------------------------------------------- gates (Blender)
def _bvh(V, T):
    return _bl()[3].FromPolygons([tuple(p) for p in V], [tuple(t) for t in T])


def eval_world(ob):
    bpy = _bl()[0]; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = ob.evaluated_get(dg); me = e.to_mesh()
    me.calc_loop_triangles(); W = np.array(e.matrix_world)
    V = np.array([v.co for v in me.vertices], float).reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
    T = np.array([t.vertices for t in me.loop_triangles], int).reshape(-1, 3)
    P = [list(p.vertices) for p in me.polygons]
    e.to_mesh_clear(); return V, T, P


def kept_objects(items):
    bpy = _bl()[0]; rep = set(o for i in items for o in REPLACED.get(i, []))
    return sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and o.name not in rep and 'p1_item' not in o
                  and o.name != 'body' and not o.hide_render)


def mesh_hash(V):
    import hashlib
    return hashlib.sha1(np.round(V, 6).tobytes()).hexdigest()[:16]


def baseline(out):
    """37's evaluated meshes (before any P-1 change): hashes of every object and body's vertices."""
    bpy = _bl()[0]; H = {}
    for o in bpy.data.objects:
        if o.type == 'MESH': H[o.name] = mesh_hash(eval_world(o)[0])
    V = eval_world(bpy.data.objects['body'])[0]
    np.save(os.path.join(out, 'body37.npy'), V); json.dump(H, open(os.path.join(out, 'hash37.json'), 'w'))
    print('baseline', len(H), 'objects; body', len(V))


def _tri_cross(A, B, eps=1e-4):
    """Proper crossing between triangles A and B (3x3 each): an edge of one pierces the other's interior (touching and
    coplanar contact excluded)."""
    def pierce(T, S):
        n = np.cross(T[1] - T[0], T[2] - T[0]); ln = np.linalg.norm(n)
        if ln < 1e-12: return False
        n /= ln; d = (S - T[0]) @ n
        for i in range(3):
            a, b = S[i], S[(i + 1) % 3]; da, db = d[i], d[(i + 1) % 3]
            if (da > eps and db < -eps) or (da < -eps and db > eps):
                p = a + (b - a) * da / (da - db)
                v0, v1, v2 = T[1] - T[0], T[2] - T[0], p - T[0]
                d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
                v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
                if v > 1e-3 and w > 1e-3 and v + w < 1 - 1e-3: return True
        return False
    return pierce(A, B) or pierce(B, A)


def crossings(Va, Ta, Vb, Tb, limit=100000):
    ba, bb = _bvh(Va, Ta), _bvh(Vb, Tb); pairs = ba.overlap(bb); n = 0; locs = []
    for i, j in pairs[:limit]:
        if _tri_cross(Va[Ta[i]], Vb[Tb[j]]): n += 1; locs.append(Va[Ta[i]].mean(0))
    return n, len(pairs), np.array(locs).reshape(-1, 3)


_G6_PAIRS = []      # (angle, edge midpoint) of every interior pair from the last interior_angle call


def _seg_dist(X, A, B):
    AB = B - A; t = np.clip(((X[:, None, :] - A[None]) * AB[None]).sum(2) / ((AB * AB).sum(1)[None] + 1e-15), 0, 1)
    return np.linalg.norm(X[:, None, :] - (A[None] + t[..., None] * AB[None]), axis=2).min(1)


def interior_angle(V, P, ref_bvh, ref_fn, rim_d=0.3, outer=0.5):
    """P1-G6: max angle between adjacent outer faces >= rim_d from the outer-face set's rim."""
    from collections import defaultdict
    Vector = _bl()[2]
    cen = np.array([V[p].mean(0) for p in P]); fn = []
    for p in P:
        q = V[p]; n = np.zeros(3)
        for k in range(1, len(p) - 1): n += np.cross(q[k] - q[0], q[k + 1] - q[0])
        fn.append(n / (np.linalg.norm(n) + 1e-15))
    fn = np.array(fn)
    hn = np.array([ref_fn[ref_bvh.find_nearest(Vector(c))[2]] for c in cen])
    out = (fn * hn).sum(1) > outer
    em = defaultdict(list)
    for fi, p in enumerate(P):
        for k in range(len(p)): em[tuple(sorted((p[k], p[(k + 1) % len(p)])))].append(fi)
    rim = []
    for e, fs in em.items():
        o = [out[f] for f in fs]
        if any(o) and not all(o) or (len(fs) == 1 and o[0]): rim.append(V[list(e)].mean(0))
    rim = np.array(rim).reshape(-1, 3)
    from mathutils.kdtree import KDTree
    kd = KDTree(max(1, len(rim)))
    for i, r in enumerate(rim): kd.insert(Vector(r), i)
    kd.balance()
    inner = np.array([out[i] and (len(rim) == 0 or kd.find(Vector(c))[2] >= rim_d) for i, c in enumerate(cen)])
    mx = 0.0; where = None; _G6_PAIRS.clear()
    for e, fs in em.items():
        if len(fs) == 2 and inner[fs[0]] and inner[fs[1]]:
            a = np.degrees(np.arccos(np.clip(fn[fs[0]] @ fn[fs[1]], -1, 1)))
            _G6_PAIRS.append((a, V[list(e)].mean(0)))
            if a > mx: mx, where = a, cen[fs[0]]
            if a > 7.0 and os.environ.get('P1_G6_LIST'): print('G6>7', round(a, 2), np.round(cen[fs[0]], 2), np.round(fn[fs[0]], 2), np.round(fn[fs[1]], 2))
    return float(mx), int(inner.sum()), where


def gates(out, items, controls=True):
    bpy, bmesh, Vector, BVHTree = _bl()
    R = json.load(open(os.path.join(out, 'regions.json'))); B = json.load(open(os.path.join(out, 'build.json')))
    T = json.load(open(os.path.join(out, 'transferred.json')))
    G = {}; rows = []

    def row(gate, item, what, val, lim, ok, note=''):
        rows.append(dict(gate=gate, item=item, what=what, val=val, lim=lim, ok=bool(ok), note=note))
        print(f"{gate} {item:12s} {what:44s} {val} / {lim} {'PASS' if ok else 'FAIL'} {note}")
    hosts = {}
    for name in items:
        band = tuple(R['items'][name]['band'])
        if band not in hosts: hosts[band] = host_set(band)
    # ---- P1-G1 on-surface
    for name in items:
        hs = hosts[tuple(R['items'][name]['band'])]; it = B['items'][name]

        def dist(X):
            return np.array([min(h.bvh.find_nearest(Vector(x))[3] for h in hs) for x in X])
        dv = []; fb = 0; tot = 0
        for p in it['pieces']: dv.append(dist(np.array(p['H'])))
        for k, m in it['methods'].items(): fb = max(fb, m[2] / max(1, sum(m))); tot += sum(m)
        Ho = np.array(T['items'][name]['outline']); do = dist(Ho)
        # chord midpoints of the transferred outline (pitch <= 0.20, the chord lies on the skin)
        ch = np.linalg.norm(np.diff(Ho, axis=0), axis=1); mid = dist(0.5 * (Ho[1:] + Ho[:-1]))
        cutp = [p for p in it['pieces'] if p['role'] in ('cut', 'lens')]
        bnd_ch = 0.0
        for p in cutp:
            H = np.array(p['H'])
            for a, b in boundary_edges(np.array(p['F'])): bnd_ch = max(bnd_ch, float(np.linalg.norm(H[a] - H[b])))
        mx = float(max(np.max(np.r_[d]) for d in dv + [do]))
        row('P1-G1', name, 'vertex -> host skin max', round(mx, 4), 0.01, mx <= 0.01)
        row('P1-G1', name, 'fallback-b share (worst outline)', round(fb, 3), 0.10, fb <= 0.10, f'methods {it["methods"]}')
        row('P1-G1', name, 'boundary chord max / chord-mid off skin', f'{bnd_ch:.3f} / {mid.max():.4f}', '0.20 / -',
            bnd_ch <= 0.20 + 1e-6, 'info: mid sag')
        if controls:
            raw = np.array(T['items'][name]['outline_raw']); dr = dist(raw)
            row('P1-G1c', name, 'CONTROL untransferred S outline max', round(float(dr.max()), 3), 0.01, dr.max() <= 0.01,
                'must FAIL')
    # ---- final body mesh
    body = bpy.data.objects['body']; Vb, Tb, Pb = eval_world(body); bvb = _bvh(Vb, Tb)
    bmc = bmesh.new(); me = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); bmc.from_mesh(me)
    nonman = sum(1 for e in bmc.edges if not e.is_manifold); bmc.free()
    row('P1-G4', 'body', 'evaluated body non-manifold edges', nonman, 0, nonman == 0)
    # ---- P1-G3 seating
    for name in items:
        it = B['items'][name]; r = R['items'][name]; hs = hosts[tuple(r['band'])]
        face, cutd = r['face'], r['cut']
        g3 = 'P1-G3i' if r.get('panel') else 'P1-G3'     # the panel is a decal, not a lens: its rows are info
        lens = [p for p in it['pieces'] if p['role'] in ('lens', 'divider')]
        # union outline of the lens pieces
        from collections import Counter
        ek = Counter(); E = []
        rp = {p['name']: q for q in r['pieces'] for p in [q]}
        for p in lens:
            sz = np.array(rp[p['name']]['sz']); H = np.array(p['H']); HN = np.array(p['HN'])
            for a, b in boundary_edges(np.array(p['F'])):
                k = tuple(sorted([tuple(np.round(sz[a], 4)), tuple(np.round(sz[b], 4))])); ek[k] += 1; E.append((k, H[a], HN[a], H[b]))
        LB = np.array([h for k, h, n, _ in E if ek[k] == 1]); LN = np.array([n for k, h, n, _ in E if ek[k] == 1])
        # lens face offset and parallelism
        offs, offl, angs = [], [], []

        def off_at(x, n):
            best = None
            for h in hs:
                for sg in (1, -1):
                    for t, ti, loc in h.outward_hits(x, sg * n, 1.0):
                        if h.outer[ti] and (best is None or t < abs(best)): best = sg * t
            return np.nan if best is None else -best
        for p in lens:
            H, HN, F = np.array(p['H']), np.array(p['HN']), np.array(p['F']); S = np.array(p['S']) if 'S' in p else H + face * HN
            for x, n in zip(S[::7], HN[::7]):
                offs.append(off_at(x, n)); offl.append(off_at(x + 0.30 * n, n))
            fn = np.cross(S[F[:, 1]] - S[F[:, 0]], S[F[:, 2]] - S[F[:, 0]]); fn /= np.linalg.norm(fn, axis=1)[:, None]
            angs.append(np.degrees(np.arccos(np.clip((fn * HN[F].mean(1)).sum(1) / np.linalg.norm(HN[F].mean(1), axis=1), -1, 1))))
        offs = np.array(offs); angs = np.concatenate(angs)
        e_off = float(np.nanmax(np.abs(offs - face))); row(g3, name, f'outer face offset {face:+.2f} (max err)', round(e_off, 3), 0.03,
                                                             e_off <= 0.03 and not np.isnan(offs).any())
        offl = np.array(offl); e_l = float(np.nanmax(np.abs(offl - face)))
        row(g3 + 'c', name, 'CONTROL lens lifted 0.30: offset max err', round(e_l, 3), 0.03, e_l <= 0.03, 'must FAIL')
        row(g3, name, 'face parallel to skin (max deg)', round(float(angs.max()), 2), 5.0, angs.max() <= 5.0)
        print(f'   parallel p50/p99 {np.percentile(angs,50):.2f}/{np.percentile(angs,99):.2f}; faces >5 deg {int((angs>5).sum())} of {len(angs)}')
        allS = np.vstack([np.array(p['H']) for p in lens]); print('   worst-parallel near', np.round(np.concatenate([np.array(p['H'])[np.array(p['F'])].mean(1) for p in lens])[int(np.argmax(angs))], 2))
        if cutd is not None:
            cp = [p for p in it['pieces'] if p['role'] == 'cut'][0]; Hc = np.array(cp['H']); Fc = np.array(cp['F'])
            CB = np.array([Hc[a] for a, b in boundary_edges(Fc)])
            from mathutils.kdtree import KDTree
            kd = KDTree(len(CB))
            for i, c in enumerate(CB): kd.insert(Vector(c), i)
            kd.balance()
            gap_v = np.array([kd.find(Vector(x))[2] for x in LB])
            # the gap to the cut wall as a polyline (point-to-segment over the segments at the 4 nearest ring vertices),
            # not to its nearest vertex (that reads up to ~0.09 at a 0.15 pitch for a true 0.05 gap)
            CBe = [(Hc[a_], Hc[b_]) for a_, b_ in boundary_edges(Fc)]; segs = {}
            for k_, (a_, b_) in enumerate(CBe):
                segs.setdefault(tuple(np.round(a_, 6)), []).append(k_); segs.setdefault(tuple(np.round(b_, 6)), []).append(k_)

            def dseg(x):
                best = 9.9
                for co, i_, d_ in kd.find_n(Vector(x), 4):
                    for k_ in segs.get(tuple(np.round(CB[i_], 6)), []):
                        a_, b_ = CBe[k_]; ab = b_ - a_; t_ = np.clip((x - a_) @ ab / (ab @ ab + 1e-15), 0, 1)
                        best = min(best, float(np.linalg.norm(x - a_ - t_ * ab)))
                return best
            gap = np.array([dseg(x) for x in LB]); print('   gap max at', np.round(LB[int(np.argmax(gap))], 2))
            print(f'   gap to nearest ring vertex (old measure) mean/max {gap_v.mean():.3f}/{gap_v.max():.3f}')
            gx = r.get('gap', GAP)     # the designed lens-to-wall gap (0.05 shadow gap; C-D fog: the 0.30 painted border)
            row(g3, name, 'shadow gap mean / max', f'{gap.mean():.3f} / {gap.max():.3f}', f'{gx:.2f} / {gx + 0.05:.2f}',
                abs(gap.mean() - gx) <= 0.015 and gap.max() <= gx + 0.05)
            # cut depth in the gap ring: from the skin point midway between the lens edge and the cut wall
            dep = []; dloc = []
            for x, n in zip(LB[::3], LN[::3]):
                c = Vector(CB[kd.find(Vector(x))[1]]); m = 0.5 * (np.array(c) + x)
                loc, nor, ti, dd = hs[0].bvh.find_nearest(Vector(m)) if len(hs) == 1 else min((h.bvh.find_nearest(Vector(m)) for h in hs), key=lambda q: q[3])
                o = np.array(loc) + 0.5 * n
                hit = bvb.ray_cast(Vector(o), Vector(-n), 3.0)
                dep.append(np.nan if hit[0] is None else hit[3] - 0.5); dloc.append(m)
            dep = np.array(dep); ok = ~np.isnan(dep)
            if ok.any():
                w = int(np.nanargmax(np.abs(dep - cutd))); print(f'   worst depth {dep[w]:.3f} at {np.round(dloc[w], 2)}; >0.03 off at',
                                                              [tuple(np.round(dloc[i], 1)) for i in np.where(np.abs(dep - cutd) > 0.03)[0]][:12])
            e_d = float(np.abs(dep[ok] - cutd).max()) if ok.any() else 9.9
            row(g3, name, f'cut depth {cutd:.2f}: p05/p50/p95, max err', f'{np.percentile(dep[ok],5):.3f}/{np.median(dep[ok]):.3f}/{np.percentile(dep[ok],95):.3f}, {e_d:.3f}',
                0.03, e_d <= 0.03 and ok.mean() > 0.95, f'{ok.sum()}/{len(dep)} rays')
    # ---- P1-G4 intersections
    new = [o for o in bpy.data.objects if o.get('p1_item') in items and o.get('p1_role') in ('lens', 'divider')]
    ev = {o.name: eval_world(o) for o in new}
    n_nn = 0
    for i, a in enumerate(new):
        for b in new[i + 1:]:
            n, _, _ = crossings(ev[a.name][0], ev[a.name][1], ev[b.name][0], ev[b.name][1]); n_nn += n
    row('P1-G4', 'all', 'new x new crossings', n_nn, 0, n_nn == 0)
    if new:
        import mathutils
        o = max(new, key=lambda o: len(ev[o.name][0])); V, T_, _ = ev[o.name]; c = V.mean(0)
        Rm = np.array(mathutils.Matrix.Rotation(np.radians(10), 3, Vector(np.cross(V[T_[0][1]] - V[T_[0][0]], [0, 0, 1]) + 1e-9).normalized()))
        n, _, _ = crossings(V, T_, (V - c) @ Rm.T + c, T_)
        row('P1-G4c', o['p1_item'], f'CONTROL tilted (10 deg) duplicate of {o.name}', n, 0, n == 0, 'must FAIL')
    for sk in SKINS:
        Vs, Ts, _ = (Vb, Tb, None) if sk == 'body' else eval_world(bpy.data.objects[sk]); tot = 0; designed = 0
        for o in new:
            n, _, L = crossings(ev[o.name][0], ev[o.name][1], Vs, Ts)
            if o['p1_item'] == 'plate_front' and sk in ('bumper_front_skin', 'body'): designed += n
            else:
                tot += n
                if n: print(f'   {o.name} x {sk}: {n} at', np.unique(np.round(L, 0), axis=0)[:10].tolist())
        row('P1-G4', 'all', f'new x {sk} crossings (designed seat)', f'{tot} ({designed})', 0, tot == 0,
            'plate_front 0.30 seated in its skin is the designed contact' if designed else '')
    return rows


def gate_controls(out, items):
    """Controls that need a changed scene: G3 lens lifted 0.30, G4 tilted duplicate lens, G5 one body vertex moved,
    G6 37's headlamp, G7 a piece left in the wrong material."""
    bpy, bmesh, Vector, BVHTree = _bl(); rows = []
    def row(gate, item, what, val, lim, ok, note=''):
        rows.append(dict(gate=gate, item=item, what=what, val=val, lim=lim, ok=bool(ok), note=note))
        print(f"{gate} {item:12s} {what:44s} {val} / {lim} {'PASS' if ok else 'FAIL'} {note}")
    return rows, row


def run_gates(out, items, save_json=True):
    bpy, bmesh, Vector, BVHTree = _bl()
    rows = gates(out, items, controls=True)
    R = json.load(open(os.path.join(out, 'regions.json')))
    _, row = gate_controls(out, items)
    # ---- P1-G5 protected
    H37 = json.load(open(os.path.join(out, 'hash37.json'))); kept = kept_objects(items); bad = []
    for n in kept:
        h = mesh_hash(eval_world(bpy.data.objects[n])[0])
        if H37.get(n) != h: bad.append(n)
    rows.append(dict(gate='P1-G5', item='all', what='kept objects with changed evaluated mesh', val=len(bad), lim=0, ok=not bad, note=str(bad[:8])))
    print('P1-G5 kept objects changed', len(bad), 'of', len(kept), bad[:8])
    V37 = np.load(os.path.join(out, 'body37.npy'))
    cut = [o for o in bpy.data.objects if o.get('p1_role') in ('cut', 'seat') and o.get('p1_item') in items]
    cbv = []
    for o in cut:
        V, T, _ = eval_world(o); cbv.append(_bvh(V, T))
    for rc in [REPLACED_CUTTERS[i] for i in items if i in REPLACED_CUTTERS]:
        V, T, _ = eval_world(bpy.data.objects['body'].modifiers[rc].object); cbv.append(_bvh(V, T))
    far = np.array([all(b.find_nearest(Vector(v), 1.0)[0] is None for b in cbv) for v in V37])

    def g5(Vn):
        from mathutils.kdtree import KDTree
        kd = KDTree(len(Vn))
        for i, v in enumerate(Vn): kd.insert(Vector(v), i)
        kd.balance(); return max(kd.find(Vector(v))[2] for v in V37[far])
    Vn = eval_world(bpy.data.objects['body'])[0]; m5 = g5(Vn)
    rows.append(dict(gate='P1-G5', item='body', what='body vertices > 1.0 from new cutters: max move', val=f'{m5:.2e}', lim='1e-6', ok=m5 <= 1e-6, note=f'{far.sum()} of {len(V37)} vertices'))
    print(f'P1-G5 body far vertices {far.sum()} max move {m5:.2e}')
    ob = bpy.data.objects['body']; me = ob.data; i = int(np.argmax([v.co.y for v in me.vertices]))
    me.vertices[i].co.y += 0.01; me.update(); m5c = g5(eval_world(ob)[0]); me.vertices[i].co.y -= 0.01; me.update()
    rows.append(dict(gate='P1-G5c', item='body', what='CONTROL one side vertex moved 0.01', val=f'{m5c:.2e}', lim='1e-6', ok=m5c <= 1e-6, note='must FAIL'))
    print(f'P1-G5c control {m5c:.2e}')
    # ---- P1-G6 no crumple
    def outer_ref(hs):
        V = np.vstack([h.V for h in hs]); off = np.cumsum([0] + [len(h.V) for h in hs])
        T = np.vstack([h.T[h.outer] + off[k] for k, h in enumerate(hs)]); FN = np.vstack([h.FN[h.outer] for h in hs])
        return _bvh(V, T), FN
    hb2 = {}
    for n in items + (['headlamp'] if 'headlamp' not in items else []):
        b = tuple(R['items'][n]['band'])
        if b not in hb2: hb2[b] = outer_ref(host_set(b))
    hb = hb2[NOSE]
    for o in [o for o in bpy.data.objects if o.get('p1_item') in items and o.get('p1_role') == 'lens']:
        rb, rfn = hb2[tuple(R['items'][o['p1_item']]['band'])]
        V, T, P = eval_world(o); a, n, w = interior_angle(V, P, rb, rfn)
        pnl = R['items'][o['p1_item']].get('panel', False)     # the tail panel is a skin decal, not a lens or plate (section 5)
        rows.append(dict(gate='P1-G6i' if pnl else 'P1-G6', item=o['p1_item'], what=f'{o.name} interior max adjacent-normal angle', val=round(a, 2), lim=8.0,
                         ok=None if pnl else a <= 8.0, note=f'{n} interior faces' + ('; info: decal on 37 skin' if pnl else '')))
        print(f'P1-G6 {o.name} {a:.2f} deg over {n} faces at {None if w is None else np.round(w,2)}')
        wf = os.environ.get('P1_G6_WRAP')
        if wf and o['p1_item'] == 'tail_lamp' and _G6_PAIRS:
            # lead K3 path (b)2: every pair over 8 deg lies within 1.0 of 37's rear-corner wrap (body edges whose plan normal
            # turns >= 10 deg, P1/ship/wrap37.py, both sides), and every pair >= 1.0 from it is <= 8 deg
            Wg = np.load(wf); Wg = np.r_[Wg, Wg * [1, -1, 1, 1, -1, 1, 1]]
            A_ = np.array([p_[0] for p_ in _G6_PAIRS]); X_ = np.array([p_[1] for p_ in _G6_PAIRS])
            dd = _seg_dist(X_, Wg[:, :3], Wg[:, 3:6]); ov = A_ > 8.0; far_ = dd >= 1.0
            for k in np.where(ov)[0]: print(f'P1-G6w over-8 pair {A_[k]:.2f} deg at {np.round(X_[k], 2)} dist-to-wrap {dd[k]:.3f}')
            mfar = float(A_[far_].max()) if far_.any() else 0.0; dmax = float(dd[ov].max()) if ov.any() else 0.0
            rows.append(dict(gate='P1-G6w', item='tail_lamp', what='pairs > 8 deg: count / max distance to 37 wrap', val=f'{int(ov.sum())} / {dmax:.3f}', lim='< 1.0',
                             ok=dmax < 1.0, note='kept-skin conflict, lead K3 path (b)2'))
            rows.append(dict(gate='P1-G6w', item='tail_lamp', what='max angle of pairs >= 1.0 from the wrap', val=round(mfar, 2), lim=8.0, ok=mfar <= 8.0, note=f'{int(far_.sum())} pairs'))
            print(f'P1-G6w tail_lamp over-8 pairs {int(ov.sum())}, max dist to wrap {dmax:.3f} (< 1.0); max angle >= 1.0 from wrap {mfar:.2f} over {int(far_.sum())} pairs')
            Wc = Wg.copy(); Wc[:, [1, 4]] += np.sign(Wc[:, [1, 4]]) * -3.0     # control: the wrap moved 3 mm inboard
            dc = _seg_dist(X_, Wc[:, :3], Wc[:, 3:6]); mc = float(A_[dc >= 1.0].max())
            rows.append(dict(gate='P1-G6wc', item='tail_lamp', what='CONTROL wrap moved 3 inboard: max angle >= 1.0 from it', val=round(mc, 2), lim=8.0, ok=mc <= 8.0, note='must FAIL'))
            print(f'P1-G6wc CONTROL wrap moved 3 inboard: max angle >= 1.0 from it {mc:.2f}')
    if 'tail_lamp' in items:
        for n37 in ('tail_lamp_top', 'tail_lamp_mid', 'tail_lamp_low'):
            o37 = bpy.data.objects[n37]; hr = o37.hide_viewport; o37.hide_viewport = False
            V, T, P = eval_world(o37); a, n, w = interior_angle(V, P, *hb2[TAIL]); o37.hide_viewport = hr
            rows.append(dict(gate='P1-G6c', item='tail_lamp', what=f"CONTROL 37's {n37} interior max angle", val=round(a, 2), lim=8.0, ok=a <= 8.0, note='must FAIL'))
            print(f'P1-G6c 37 {n37} {a:.2f} deg over {n} faces at {None if w is None else np.round(w,2)}')
    if 'headlamp' in items:
        o37 = bpy.data.objects['headlamp']; hr = o37.hide_viewport; o37.hide_viewport = False
        V, T, P = eval_world(o37); a, n, w = interior_angle(V, P, hb[0], hb[1]); o37.hide_viewport = hr
        rows.append(dict(gate='P1-G6c', item='headlamp', what="CONTROL 37's headlamp interior max angle", val=round(a, 2), lim=8.0, ok=a <= 8.0, note='must FAIL'))
        print(f'P1-G6c 37 headlamp {a:.2f} deg over {n} faces at {None if w is None else np.round(w,2)}')
    # ---- P1-G7 materials
    def wrong_pieces(name):
        o = bpy.data.objects[f'{name}_p1_lens']; names = json.loads(o['p1_pieces'])
        want = {q['name']: q['mat'] for q in R['items'][name]['pieces']}
        pid = np.zeros(len(o.data.polygons), int); o.data.attributes['p1_piece'].data.foreach_get('value', pid)
        mi = np.zeros(len(o.data.polygons), int); o.data.polygons.foreach_get('material_index', mi)
        return [nm for k, nm in enumerate(names) if any(o.data.materials[j].name != want[nm] for j in set(mi[pid == k]))]
    bad = []
    for name in items:
        bad += wrong_pieces(name)
        for o in REPLACED.get(name, []):
            if o in bpy.data.objects and not bpy.data.objects[o].hide_render: bad.append(o + ' visible')
    if any(i in items for i in ('headlamp', 'foglamp', 'plate_front')):
        if bpy.data.objects['strip_front'].data.materials[0].name != 'strip_front_p1': bad.append('strip_front')
        if bpy.data.objects['grille_top'].data.materials[0].name != 'paint': bad.append('grille_top')
    def colour_bad(cols):
        out_ = []
        for mn, c in cols.items():
            h, sat = _hue_sat(c); dh = abs((h - HUE_SAMPLED[mn] + 180) % 360 - 180)
            print(f'P1-G7 colour {mn} {tuple(round(x, 3) for x in c)} hue {h:.1f} (sample {HUE_SAMPLED[mn]:.0f}, d {dh:.1f}) sat {sat:.3f} (floor {SAT_FLOOR[mn]})')
            if dh > 15.0 or sat < SAT_FLOOR[mn]: out_.append(mn)
        return out_
    if 'tail_lamp' in items:
        cols = {mn: tuple(bpy.data.materials[mn].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value)[:3] for mn in SAT_FLOOR}
        cb = colour_bad(cols); bad += [f'{mn} hue/sat' for mn in cb]
        cbc = colour_bad(dict(cols, tail_amber=(0.353, 0.192, 0.083)))
        rows.append(dict(gate='P1-G7c', item='tail_lamp', what='CONTROL K2 brown amber (0.353, 0.192, 0.083): hue/sat', val=len(cbc), lim=0, ok=not cbc, note='must FAIL'))
        print('P1-G7c tail_lamp K2 brown amber', cbc)
    rows.append(dict(gate='P1-G7', item='all', what='parts not in their section-4 material', val=len(bad), lim=0, ok=not bad, note=str(bad)))
    print('P1-G7 wrong', bad)
    ctl = [('headlamp', 'smoked')] if 'headlamp' in items else []
    if 'tail_lamp' in items: ctl = [('tail_lamp', 'smoked'), ('tail_lamp', 'clear->tail_red')]
    for name, how in ctl:
        o = bpy.data.objects[f'{name}_p1_lens']; names = json.loads(o['p1_pieces'])
        pid = np.zeros(len(o.data.polygons), int); o.data.attributes['p1_piece'].data.foreach_get('value', pid)
        mi0 = np.zeros(len(o.data.polygons), int); o.data.polygons.foreach_get('material_index', mi0)
        want = {q['name']: q['mat'] for q in R['items'][name]['pieces']}
        k = next(k for k, nm in enumerate(names) if want[nm] == ('lens_clear' if how.startswith('clear') else want[names[0]]))
        tgt = 'tail_red' if how.startswith('clear') else 'smoked'
        if tgt not in [m.name for m in o.data.materials]: o.data.materials.append(bpy.data.materials.get(tgt) or get_mat(tgt))
        j = [m.name for m in o.data.materials].index(tgt); mi = mi0.copy(); mi[pid == k] = j
        o.data.polygons.foreach_set('material_index', mi); badc = wrong_pieces(name)
        o.data.polygons.foreach_set('material_index', mi0)
        rows.append(dict(gate='P1-G7c', item=name, what=f'CONTROL {names[k]} left {tgt}', val=len(badc), lim=0, ok=not badc, note='must FAIL'))
        print('P1-G7c', name, how, badc)
    if save_json: json.dump(rows, open(os.path.join(out, 'gates.json'), 'w'), indent=1)
    return rows


# ====================================================================== R41 C-A (master tail) - Blender side
CA_BOX = (64.0, 73.5, 27.5, 18.5, 27.6)          # x0, x1, |y| max, z0, z1
CA_WRITE = ('tail_lamp_p1_lens', 'tail_panel_p1_lens', 'tail_bar', 'cut_tail_lamp_p1', 'cut_tail_lamp_p1_seat')
CA_WRITE_EXACT = ('shut_boot',)     # Addendum 6.5: exactly this object (not shut_boot_end)
SHUT_END_Z = 27.2           # Addendum 6.5: shut_boot ends at the lamp top


def ca_rebuild(out, items, save):
    """C-A on a copy of 2a7b9df: remove the items' P-1 objects and body Booleans, delete tail_bar (A3), rebuild the
    items with the master variant, and set plate_pocket's rim trim_black (A4) if it is not."""
    bpy = _bl()[0]; body = bpy.data.objects['body']
    for o in list(bpy.data.objects):
        if o.get('p1_item') in items:
            for m in list(body.modifiers):
                if m.type == 'BOOLEAN' and m.object == o: body.modifiers.remove(m)
            bpy.data.objects.remove(o, do_unlink=True)
    if 'tail_bar' in bpy.data.objects: bpy.data.objects.remove(bpy.data.objects['tail_bar'], do_unlink=True)
    pp = bpy.data.objects.get('plate_pocket')
    if pp is not None: print('A4 plate_pocket slots', [m.name if m else None for m in pp.data.materials])
    build(out, items, None)
    if pp is not None and any(m is not None and m.name != 'trim_black' for m in pp.data.materials):
        for k in range(len(pp.data.materials)): pp.data.materials[k] = bpy.data.materials['trim_black']
        print('A4 plate_pocket -> trim_black')
    if os.environ.get('CA_SHUT', '1') == '1': trim_shut_boot()
    bpy.ops.wm.save_as_mainfile(filepath=save)


def trim_shut_boot(zend=SHUT_END_Z):
    """Addendum 6.5: shorten shut_boot's last (downward) segment so its end ring's lowest point is at the lamp top.
    The end ring slides along the segment axis (no other vertex moves)."""
    bpy = _bl()[0]; o = bpy.data.objects['shut_boot']; me = o.data; mw = np.array(o.matrix_world); mi = np.linalg.inv(mw)
    V = np.array([mw[:3, :3] @ np.array(v.co) + mw[:3, 3] for v in me.vertices])
    reg = (np.abs(V[:, 1]) > 21.5) & (np.abs(V[:, 1]) < 22.8) & (V[:, 2] < 28.0)
    zs = np.unique(np.round(V[reg, 2], 3)); end = reg & (V[:, 2] < zs.min() + 0.5); prev = reg & ~end
    if not end.any() or not prev.any() or V[end, 2].min() >= zend: print('SHUT nothing to trim'); return
    ax = V[prev].mean(0) - V[end].mean(0); t = (zend - V[end, 2].min()) / ax[2]
    for k in np.nonzero(end)[0]:
        w = V[k] + t * ax; me.vertices[k].co = (mi[:3, :3] @ w + mi[:3, 3]).tolist()
    me.update(); print(f'SHUT end ring {int(end.sum())} verts: z {V[end, 2].min():.3f} -> {zend:.3f} (t {t:.3f})')


def _set_levels(level):
    bpy = _bl()[0]; saved = []
    for o in bpy.data.objects:
        for m in o.modifiers:
            if m.type == 'SUBSURF':
                saved.append((m, m.levels))
                if level == 'render': m.levels = m.render_levels
    bpy.context.evaluated_depsgraph_get().update(); return saved


def _in_box(P, box=CA_BOX, pad=0.0):
    x0, x1, ym, z0, z1 = box
    return (P[:, 0] >= x0 - pad) & (P[:, 0] <= x1 + pad) & (np.abs(P[:, 1]) <= ym + pad) & (P[:, 2] >= z0 - pad) & (P[:, 2] <= z1 + pad)


def _pierce_vec(T, S, eps=1e-4):
    """The challenger's test (R41): an edge of S strictly straddles T's plane (1e-4) and pierces T's interior (1e-3)."""
    dot = lambda a, b: np.einsum('...i,...i->...', a, b)
    v0 = T[:, 1] - T[:, 0]; v1 = T[:, 2] - T[:, 0]; n = np.cross(v0, v1)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-15)[:, None]
    d = dot(S - T[:, 0, None, :], n[:, None, :]); dd = np.roll(d, -1, axis=1)
    sg = (d > eps) & (dd < -eps) | (d < -eps) & (dd > eps); ii, jj = np.nonzero(sg)
    p = S[ii, jj] + (S[ii, (jj + 1) % 3] - S[ii, jj]) * (d[ii, jj] / (d[ii, jj] - dd[ii, jj]))[:, None]
    a, b, c = v0[ii], v1[ii], p - T[ii, 0]
    A, B, C, U, W = dot(a, a), dot(a, b), dot(b, b), dot(c, a), dot(c, b); D = np.maximum(A * C - B * B, 1e-28)
    u, w = (C * U - B * W) / D, (A * W - B * U) / D
    m = np.zeros(len(T), bool); m[ii[(u > 1e-3) & (w > 1e-3) & (u + w < 1 - 1e-3)]] = True
    return m


def _cross_pairs(Va, Ta, Vb, Tb, same):
    """Proper crossings (no cap) between triangle sets; same: self test without shared-vertex pairs."""
    if not len(Ta) or not len(Tb): return np.zeros((0, 3))
    ba = _bvh(Va, Ta); pairs = np.asarray(ba.overlap(ba if same else _bvh(Vb, Tb)), int).reshape(-1, 2)
    if same:
        pairs = pairs[pairs[:, 0] < pairs[:, 1]]
        q, r = Ta[pairs[:, 0]], Tb[pairs[:, 1]]; pairs = pairs[~(q[:, :, None] == r[:, None, :]).any((1, 2))]
    if not len(pairs): return np.zeros((0, 3))
    A = Va[Ta[pairs[:, 0]]]; B = Vb[Tb[pairs[:, 1]]]; m = _pierce_vec(A, B) | _pierce_vec(B, A)
    return .5 * (A[m].mean(1) + B[m].mean(1))


def _boxed(name, box=CA_BOX):
    """World triangles of an evaluated object, with centroids in the box (padded 1 mm so crossing partners are kept)."""
    bpy = _bl()[0]; o = bpy.data.objects.get(name)
    if o is None or o.type != 'MESH': return None
    V, T, _ = eval_world(o); k = _in_box(V[T].mean(1), box, pad=1.0); return V, T[k]


def gc4_counts(new=('tail_lamp_p1_lens', 'tail_panel_p1_lens'), levels=('viewport', 'render'), box=CA_BOX):
    """GC4: proper self-crossings of body, new-vs-body and new-vs-new, in the tail box, at both evaluation levels."""
    bpy = _bl()[0]; res = {}
    for lv in levels:
        saved = _set_levels(lv); M = {n: _boxed(n, box) for n in ('body',) + tuple(new)}; M = {k: v for k, v in M.items() if v}
        names = list(M); cnt = {}; locs = []
        for i, a in enumerate(names):
            for b in names[i:]:
                if a != 'body' and b != 'body' and a != b and False: pass
                L = _cross_pairs(*M[a], *M[b], a == b); L = L[_in_box(L, box)] if len(L) else L
                cnt[f'{a}x{b}'] = int(len(L)); locs += [np.round(x, 3).tolist() for x in L]
        bv = eval_world(bpy.data.objects['body'])[0]; nout = int((~_in_box(bv, box)).sum())   # GC4a: whole body seen
        for m, v in saved: m.levels = v
        bpy.context.evaluated_depsgraph_get().update()
        res[lv] = dict(total=int(sum(cnt.values())), pairs=cnt, locs=locs, body_out=nout)
        print('GC4', lv, res[lv]['total'], cnt, 'body verts outside box', nout)
    return res


GC4_CAP = {'viewport': 5, 'render': 2}     # R41 Addendum 4: per level, ratcheted from c3


def gc4_judge(res, ref, hash_ok):
    """GC4 with guard GC4a: INVALID unless body verts outside the box are within 1% of 2a7b9df's at each level and GC6
    passes; else PASS iff each level <= its cap."""
    out = {}
    for lv, cap in GC4_CAP.items():
        r0 = ref[lv]['body_out']; r = res[lv]['body_out']; ok_a = abs(r - r0) <= 0.01 * r0 and hash_ok
        v = 'INVALID' if not ok_a else ('PASS' if res[lv]['total'] <= cap else 'FAIL')
        out[lv] = v; print(f'GC4a {lv} body_out {r} vs 2a7b9df {r0} (+-1%) GC6 {"PASS" if hash_ok else "FAIL"} -> '
                           f'GC4 {lv} {res[lv]["total"]} (cap {cap}) {v}')
    allv = 'INVALID' if 'INVALID' in out.values() else ('PASS' if set(out.values()) == {'PASS'} else 'FAIL')
    print('GC4', allv); return allv


def eff_visible(ob, scene=None, render=True):
    """C-D step 0 (C09): effective render (or viewport) visibility = the object's own flag, scene membership, and at least
    one view-layer collection path from the scene root to the object with no collection hidden (hide_render /
    hide_viewport) and no layer collection excluded or hidden."""
    bpy = _bl()[0]; scene = scene or bpy.context.scene; vl = bpy.context.view_layer if scene == bpy.context.scene else scene.view_layers[0]
    if (ob.hide_render if render else (ob.hide_viewport or ob.hide_get())) or ob.name not in scene.objects: return False
    def walk(lc):
        c = lc.collection
        if lc.exclude or (c.hide_render if render else (c.hide_viewport or lc.hide_viewport)): return False
        if ob.name in c.objects: return True
        return any(walk(ch) for ch in lc.children)
    return walk(vl.layer_collection)


def ca_raymap(out, cams):
    """optA raymap.py's per-pixel ray cast (1000 px wide, render levels, render-visible meshes) plus a material label
    per pixel (mat index into mats), so GC1/GC3 judge lens cells by what is first hit. Never saved afterwards."""
    bpy, _, Vector, BVHTree = _bl(); from mathutils import Quaternion
    REF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'agents', 'ref'); os.makedirs(out, exist_ok=True)
    _set_levels('render'); dg = bpy.context.evaluated_depsgraph_get()
    V, F, OI, MI, names, mats = [], [], [], [], [], []; n0 = 0
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or not eff_visible(ob) or ob.get('render_only_cutter'): continue
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles(); mw = np.array(ob.matrix_world)
        v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
        t = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3)
        mi = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('material_index', mi)
        slot = [(sl.material.name if sl.material else '') for sl in ev.material_slots] or ['']
        for nm in slot:
            if nm not in mats: mats.append(nm)
        lut = np.array([mats.index(nm) for nm in slot]); ev.to_mesh_clear()
        if not len(t): continue
        V.append(v); F.append(t + n0); OI.append(np.full(len(t), len(names), np.int16)); MI.append(lut[np.clip(mi, 0, len(lut) - 1)])
        names.append(ob.name); n0 += len(v)
    V = np.concatenate(V); F = np.concatenate(F); OI = np.concatenate(OI); MI = np.concatenate(MI).astype(np.int16)
    bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
    for cam in cams:
        C = json.load(open(f'{REF}/cameras/{cam}.json')); W, H = C['width'], C['height']; sc = 1000 / W; w, h = 1000, round(H * sc)
        Fp = W * C['lens_mm'] / C['sensor_width_mm'] * sc; ppx, ppy = (W / 2 - W * C['shift_x']) * sc, (H / 2 + W * C['shift_y']) * sc
        R = np.array(Quaternion(C['rotation_quat_wxyz']).to_matrix()); eye = Vector(C['location'])
        obj = np.full((h, w), -1, np.int16); mat = np.full((h, w), -1, np.int16); xyz = np.full((h, w, 3), np.nan, np.float32)
        for j in range(h):
            for i in range(w):
                loc, nrm, k, dist = bvh.ray_cast(eye, Vector(R @ np.array(((i + 0.5 - ppx) / Fp, -(j + 0.5 - ppy) / Fp, -1.0))))
                if loc is not None: obj[j, i] = OI[k]; mat[j, i] = MI[k]; xyz[j, i] = loc
        np.savez_compressed(f'{out}/ray-{cam}.npz', obj=obj, xyz=xyz, names=np.array(names), F=Fp, pp=(ppx, ppy),
                            eye=np.array(C['location']), mat=mat, mats=np.array(mats))
        print('RAY', cam, w, h, 'hit', int((obj >= 0).sum()))


def ca_hash(out, ctrl=None):
    """GC6 receipt: per object outside the C-A write set, hashes of evaluated positions and faces (viewport and render
    level), visibility and material slots; body as the sorted vertex set outside the tail box (padded 0.5)."""
    import hashlib
    bpy = _bl()[0]
    if ctrl == 'exhaust_hide': bpy.data.objects['exhaust'].hide_render = True
    if ctrl == 'delete': bpy.data.objects.remove(bpy.data.objects['exhaust'], do_unlink=True)
    H = {}
    for lv in ('viewport', 'render'):
        saved = _set_levels(lv); dg = bpy.context.evaluated_depsgraph_get()
        for o in bpy.data.objects:
            if o.name.startswith(CA_WRITE) or o.name in CA_WRITE_EXACT or o.type == 'CAMERA': continue
            r = H.setdefault(o.name, dict(type=o.type, hide_render=o.hide_render, hide_viewport=o.hide_viewport, hide=o.hide_get(),
                                          mats=[(m.name if m else None) for m in getattr(o.data, 'materials', [])] if o.data else [],
                                          parent=o.parent.name if o.parent else None, mw=np.round(np.array(o.matrix_world), 6).tolist()))
            if o.type != 'MESH': continue
            V, T, P = eval_world(o)
            if o.name == 'body':
                k = ~_in_box(V, CA_BOX, pad=0.5); W = np.round(V[k], 4); W = W[np.lexsort(W.T[::-1])]
                r[lv] = dict(n_out=int(k.sum()), pos=hashlib.sha1(W.tobytes()).hexdigest()[:16])
            else:
                r[lv] = dict(pos=mesh_hash(V), faces=hashlib.sha1(np.asarray(T, np.int64).tobytes()).hexdigest()[:16], nv=len(V))
        for m, v in saved: m.levels = v
    json.dump(H, open(out, 'w'), indent=0); print('HASH', len(H), 'objects ->', out)


BRIGHT = ('brightwork', 'wheel_silver', 'strip_front_p1', 'grille_slat', 'chrome')


def ca_bright(out):
    """GC2 faces: render-visible faces with a bright material (name containing a BRIGHT key) whose centroid is in
    x > 64, z 18.5-27.6, |y| <= 27.5, excluding strip_rear_chrome."""
    bpy = _bl()[0]; _set_levels('render'); dg = bpy.context.evaluated_depsgraph_get(); R = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or o.name == 'strip_rear_chrome': continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); mw = np.array(o.matrix_world)
        slot = [(sl.material.name if sl.material else '') for sl in ev.material_slots]
        br = [k for k, nm in enumerate(slot) if any(b in nm for b in BRIGHT)]
        if br and len(me.polygons):
            c = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('center', c); c = c.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]
            mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', mi)
            n = int((np.isin(mi, br) & (c[:, 0] > 64) & (np.abs(c[:, 1]) <= 27.5) & (c[:, 2] >= 18.5) & (c[:, 2] <= 27.6)).sum())
            if n: R[o.name] = n
        ev.to_mesh_clear()
    json.dump(R, open(out, 'w')); print('BRIGHT', sum(R.values()), R)


def ca_ctrl(src, kind, save):
    """GC1 / GC3 control blends: the middle tier set to lens_red, or the middle tier's faces deleted."""
    bpy, bmesh = _bl()[:2]; o = bpy.data.objects['tail_lamp_p1_lens']; names = [m.name for m in o.data.materials]
    k = names.index('lens_smoked')
    if kind == 'midred':
        mi = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get('material_index', mi)
        mi[mi == k] = names.index('lens_red'); o.data.polygons.foreach_set('material_index', mi)
    else:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == k], context='FACES'); bm.to_mesh(o.data); bm.free()
    bpy.ops.wm.save_as_mainfile(filepath=save); print('CTRL', kind, save)


def ca_diag(out):
    """A5 diagnosis on 2a7b9df: GC4 with the tail cut / seat Booleans toggled."""
    bpy = _bl()[0]; body = bpy.data.objects['body']; R = {}
    for off in ((), ('P1_cut_tail_lamp_p1',), ('P1_cut_tail_lamp_p1_seat',), ('P1_cut_tail_lamp_p1', 'P1_cut_tail_lamp_p1_seat')):
        for m in body.modifiers:
            if m.type == 'BOOLEAN' and m.name.startswith('P1_cut_tail'): m.show_viewport = m.show_render = m.name not in off
        print('DIAG off', off); R['|'.join(off) or 'none'] = gc4_counts(levels=('render',))
    json.dump(R, open(os.path.join(out, 'diag.json'), 'w'), indent=1)


if __name__ == '__main__':
    if '--' in sys.argv:
        a = sys.argv[sys.argv.index('--') + 1:]
        if a[0] == 'build':
            save = a[a.index('--save') + 1] if '--save' in a else None
            build(a[1], a[2].split(','), save)
        elif a[0] == 'baseline': baseline(a[1])
        elif a[0] == 'probe': probe(a[1], a[2])
        elif a[0] == 'gates': run_gates(a[1], a[2].split(','))
        elif a[0] == 'ca_rebuild': ca_rebuild(a[1], a[2].split(','), a[3])
        elif a[0] == 'ca_diag': ca_diag(a[1])
        elif a[0] == 'ca_hash': ca_hash(a[1], a[2] if len(a) > 2 else None)
        elif a[0] == 'ca_bright': ca_bright(a[1])
        elif a[0] == 'ca_ctrl': ca_ctrl(a[1], a[2], a[3])
        elif a[0] == 'ca_raymap': ca_raymap(a[1], a[2].split(','))
        elif a[0] == 'gc4': json.dump(gc4_counts(), open(a[1], 'w'), indent=1)
        elif a[0] == 'gc4j':      # gc4j CAND.json REF.json GC6(PASS|FAIL): judge only, system python is fine
            v = gc4_judge(json.load(open(a[1])), json.load(open(a[2])), a[3] == 'PASS'); sys.exit(0 if v == 'PASS' else 1)
    else:
        cmd, out = sys.argv[1], sys.argv[2]
        if cmd == 'export': export(out)
        elif cmd == 'g2': g2(out)
