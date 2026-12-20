"""Seed for design.json (round 20, design round d0): cubic B-splines through the round-19 station polylines
(stations.json), typed, with their checks. Run once through `design.py seed`; later rounds edit design.json."""
import json, os
import numpy as np

ANT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ANT, 'agents', 'ref')


def seed():
    from design import fit_spline, cameras, project
    S = json.load(open(os.path.join(REF, 'stations.json'))); PL = {k: np.asarray(v['pts'], float) for k, v in S['polylines'].items()}
    side = cameras()['photo-side']

    def box(xs, zs, y=0.0):
        P = np.array([[x, y, z] for x in xs for z in zs]); uv = project(side, P)[0]
        return [round(float(v), 1) for v in (*uv.min(0), *uv.max(0))]

    def cut(P, x0, x1): return P[(P[:, 0] >= x0 - 1e-6) & (P[:, 0] <= x1 + 1e-6)]
    C = {}

    def add(name, sheet, typ, pts, n, src, checks=(), points=(), fixed=None, **kw):
        C[name] = dict(sheet=sheet, type=typ, src=src, cp=fit_spline(pts, n, fixed).tolist(), checks=list(checks),
                       points=[dict(name=p, side='L') if isinstance(p, str) else p for p in points], **({'fixed': fixed} if fixed else {}), **{('with' if k == 'with_' else k): v for k, v in kw.items()})
    cr = PL['crown_y0']
    # ---------------- S1 body curves
    add('crown_bonnet', 'S1', 'profile', cut(cr, -71.69, -32.55), 7, 'photo-side outline top at y 0 (owner car)', fixed={'y': 0.0}, lock=[0, 6],
        checks=[dict(cam='photo-side', line='outline', box=box([-70.5, -34.0], [21.6, 33.0]))])
    add('crown_glass', 'S1', 'profile', cut(cr, -32.55, 48.37), 9, 'photo-side roof and outline at y 0', fixed={'y': 0.0}, lock=[0, 8],
        checks=[dict(cam='photo-side', line='roof'), dict(cam='photo-side', line='outline', box=box([-31.0, 47.0], [31.5, 46.0]))])
    add('crown_deck', 'S1', 'profile', cut(cr, 48.37, 71.32), 5, 'photo-side outline top at y 0', fixed={'y': 0.0}, lock=[0, 4],
        checks=[dict(cam='photo-side', line='outline', box=box([49.5, 70.5], [29.0, 34.0]))])
    nz = PL['nose_face_y0']; tz = PL['tail_face_y0']
    nb = nz[(nz[:, 2] >= 7.5) & (nz[:, 2] <= 16.1)]; nu = np.r_[nz[(nz[:, 2] >= 16.5) & (nz[:, 2] <= 19.6)], [[-71.69, 0.0, 20.25]]]
    tb = tz[(tz[:, 2] <= 17.1)]; tu = np.r_[tz[(tz[:, 2] >= 18.5)], [[72.1, 0.0, 28.0], [71.32, 0.0, 30.45]]]
    add('nose_bumper_y0', 'S1', 'profile', nb, 7, 'photo-side outline: front bumper face at y 0 (chin to shelf edge)', fixed={'y': 0.0},
        checks=[dict(cam='photo-side', line='outline', box=box([-76.0, -72.4], [7.8, 16.0]))], fair={'sign': -1})
    add('nose_upper_y0', 'S1', 'profile', nu, 5, 'photo-side outline: grille face at y 0 (shelf to bonnet front edge)', fixed={'y': 0.0}, lock=[4],
        checks=[dict(cam='photo-side', line='outline', box=box([-73.0, -71.4], [16.7, 20.2]))], fair={'sign': -1})
    add('tail_bumper_y0', 'S1', 'profile', tb, 7, 'photo-side outline: rear bumper face at y 0 (bottom to shelf edge)', fixed={'y': 0.0},
        checks=[dict(cam='photo-side', line='outline', box=box([69.5, 76.0], [8.0, 17.0]))], fair={'sign': 1})
    add('tail_upper_y0', 'S1', 'profile', tu, 6, 'photo-side outline: tail panel and lid lip at y 0 (shelf to deck end)', fixed={'y': 0.0}, lock=[5],
        checks=[dict(cam='photo-side', line='outline', box=box([71.0, 73.3], [18.8, 30.0]))], fair={'sign': 1})
    add('belt', 'S1', 'crease', PL['belt'], 8, 'z photo-side belt_L; y photo-front belt_R and triangulated points',
        checks=[dict(cam='photo-side', line='belt_L'), dict(cam='photo-front', line='belt_R', side='R')],
        points=['dlo_rear'])
    # shut ends lie on the door-top crease 0.5 under the window seal, which ledges inboard to the glass: they judge the section there
    C['belt']['sec_points'] = [dict(name='shut_B_belt'), dict(name='shut_C_belt')]
    d = PL['dlo']; i0 = int(np.argmax(d[:, 0]))
    add('dlo_top', 'S1', 'edge', d[i0:], 10, 'photo-side dlo_L (closed with the belt); photo-front dlo_R', with_=['belt'], checks=[
        dict(cam='photo-side', line='dlo_L', union=True), dict(cam='photo-front', line='dlo_R', side='R')],
        points=['b_top', 'dlo_rear'])     # a_foot is the glass corner behind the mirror base, inboard of the frame: not on this line
    add('shoulder', 'S1', 'radius', PL['shoulder_crease'], 7, 'widest line of the side (soft shoulder, not a crease); y from the triangulated handles',
        points=['lamp_out_top', 'tl_out_top', dict(name='handle_F', side='L', w=1.0, axes='y'), dict(name='handle_R', side='L', w=1.0, axes='y')])
    sb = np.array([[st['x'], -st['hb'].get('max_body', {'v': 26.6})['v'] + 0.6, st['z']['sill_bottom']['v']] for st in S['stations']
                   if 'sill_bottom' in st['z'] and -38.5 <= st['x'] <= 28.5])
    add('sill', 'S1', 'edge', sb, 6, 'photo-side sill_L (lower body edge between the arches)', checks=[dict(cam='photo-side', line='sill_L')])
    add('bonnet_shut', 'S1', 'shut', PL['bonnet_edge'], 6, 'photo-front shut_bonnet_R', checks=[dict(cam='photo-front', line='shut_bonnet_R', side='R')],
        points=['bonnet_corner'])
    add('lid_shut', 'S1', 'shut', PL['boot_deck_edge'], 5, 'side ridge; triangulated lid corners', points=['lid_front_corner', 'lid_rear_corner'])
    bf = PL['bonnet_front_edge_3d']; bf = bf[bf[:, 1] <= 0][::-1]
    add('bonnet_front', 'S1', 'edge', bf, 6, 'photo-front bonnet_front_edge (both halves)', checks=[dict(cam='photo-front', line='bonnet_front_edge', side='LR')])
    for nm, pl, ln, pt in (('arch_front', 'arch_front', 'FL', 'arch_F_top'), ('arch_rear', 'arch_rear', 'RL', 'arch_R_top')):
        add(nm, 'S1', 'hole', PL[pl], 7, f'photo-side arch_{ln}; photo-front arch_{ln[0]}R', checks=[
            dict(cam='photo-side', line=f'arch_{ln}'), dict(cam='photo-front', line=f'arch_{ln[0]}R', side='R')], points=[pt])
        C[nm]['plane_y'] = True
    for x, sec in ([] if True else S['sections'].items()):      # sections are generated from the rails (design.section_at)
        s = np.asarray(sec, float); P = np.c_[np.full(len(s), float(x)), -s[:, 0], s[:, 1]]
        P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]]
        add(f'section_{x}', 'S1', 'section', P, min(8, max(4, len(P))), 'stations.json section (chords; to re-design)', fixed={'x': float(x)})
    # ---------------- S2 typed layout
    for nm, pl, ln in (('shut_A', 'shut_door_front', 'shut_door_FL'), ('shut_B', 'shut_door_rear', 'shut_door_RL'),
                       ('shut_C', 'shut_door_rear_rear', 'shut_door_RL_rear')):
        add(nm, 'S2', 'shut', PL[pl], 7 if nm == 'shut_C' else 4, f'photo-side {ln}', checks=[dict(cam='photo-side', line=ln)])
    for nm in ('shut_B', 'shut_C'):     # final ruling Q2: the triangulated shut ends judge the shut (x, z; the skin gives y)
        C[nm]['points'] = [dict(name=nm + '_belt', axes='xz', note='triangulated shut end at the belt (all views)')]
    C['shut_C']['fair'] = {'plane': 'xz', 'except': [[0.59, 1.0]], 'note': 'one inflexion: the seam turns down at the C-pillar foot, '
                           'corners, then follows the rear arch (opposite bend)'}
    C['shut_C']['src'] = ('photo-side shut_door_RL_rear (d6 retrace on the black seam: belt break, straight down, corner, along the arch; '
                          'a fresh seed starts from the old stations line, so seed with --keep)')
    add('rubbing_strip', 'S2', 'proud', PL['rubbing_strip'], 5, 'photo-side rubbing_strip_L', checks=[dict(cam='photo-side', line='rubbing_strip_L')])
    for nm, pl, ln in (('bumper_front_strip', 'bumper_front_strip', 'bumper_front_strip'), ('bumper_rear_strip', 'bumper_rear_strip', 'bumper_rear_strip'),
                       ('bumper_front_top', 'bumper_front_top', 'bumper_front_top'), ('bumper_rear_top', 'bumper_rear_top', 'bumper_rear_top')):
        add(nm, 'S2', 'proud' if 'strip' in nm else 'step', PL[pl], 4, f'photo-side {ln} (side part only)', checks=[dict(cam='photo-side', line=ln)])
    # ---------------- S3 face, S4 tail (closed outlines: first point repeated)
    lo = PL['lamp_opening']
    add('headlamp', 'S3', 'inset', lo, 9, 'photo-side lamp_opening_L; photo-front lamp_opening_L/R', closed=True, checks=[
        dict(cam='photo-side', line='lamp_opening_L'), dict(cam='photo-front', line='lamp_opening_L'), dict(cam='photo-front', line='lamp_opening_R', side='R')],
        points=['lamp_out_top', 'lamp_out_bot', 'lamp_in_top', 'lamp_in_bot', 'lamp_seam_top'])
    g = PL['grille_opening_3d']; g = np.r_[g, g[:1]]
    add('grille', 'S3', 'inset', g, 9, 'photo-front grille_opening', closed=True, checks=[dict(cam='photo-front', line='grille_opening', side='LR')],
        points=['grille_bot_out'])
    tl = PL['tail_lamp']
    add('tail_lamp', 'S4', 'inset', tl, 8, 'photo-side tail_lamp_L; photo-rear-left tail_lamp_L', closed=True, checks=[
        dict(cam='photo-side', line='tail_lamp_L'), dict(cam='photo-rear-left', line='tail_lamp_L')],
        points=['tl_out_top', 'tl_out_bot', 'tl_in_top', 'tl_in_bot'])
    lr = PL['boot_lid_rear_edge_3d']; lr = lr[lr[:, 1] <= 0.5][::-1]
    if len(lr) >= 2:
        add('lid_rear_edge', 'S4', 'edge', lr, 4, 'photo-rear-left boot_lid_rear_edge (low)', checks=[
            dict(cam='photo-rear-left', line='boot_lid_rear_edge', side='LR')], points=['lid_rear_corner'], lock=[0])
        C['lid_rear_edge']['cp'][0] = C['crown_deck']['cp'][-1]
    C['dlo_top']['fair'] = {'except': [[0.0, 0.06], [0.95, 1.0]], 'note': 'rear tip and A-foot corners'}
    D = dict(curves=C); seed_face_tail(D); add_traces(C); seed_d8(D)
    for cv in C.values():       # the round-19 rear-left camera misses its own hold-outs by 0.87 mm: shown, not judged
        for ck in cv.get('checks', []):
            if ck['cam'] == 'photo-rear-left': ck['info'] = True
    return dict(_doc='Round 20 design curves (final mm; x -75 nose .. +75 tail, y + car right, z up). Left side (y <= 0) '
                     'or centreline; mirror for the right. cp = clamped cubic B-spline control points; type = crease | shut | '
                     'step | inset | proud | edge | profile | hole | section; checks = traced photo lines (agents/ref/lines), '
                     'points = triangulated landmarks (points-solved.json). Seeded from stations.json (round d0); every '
                     'later change is a design round logged in REVIEW.md.',
                fixed=dict(L=150.0, W=55.64, H=45.18, WB=87.29, track_front=46.70, track_rear=47.42), curves=C, palette=D['palette'])


def seed_d8(D):
    """Design round d8 (option-A lead ruling section 3): the face and tail lines the first book left out, each seeded by
    back-projecting its trace onto its band and judged against that trace. D1 indicator split, D3 tail-lamp tiers, the
    fog lamp (photo-front shows a separate lens), D4 the dark tail panel (a palette region bounded by judged lines)."""
    C = D['curves']; Lf = lambda cam: json.load(open(os.path.join(REF, 'lines', cam + '.json')))['lines']
    from design import resample2, quad_to_cp, CURVES
    CURVES.update(C)

    def line_on_band(name, sheet, cam, ln, lo, hi, side, s_span, src, n=3):
        uv = resample2(np.asarray(Lf(cam)[ln]['pts'], float), 2.0)
        sz, dist = backproject_onto(D, cam, uv, lo, hi, side); sz = sz[dist < 3.0]
        a, b = np.polyfit(sz[:, 0], sz[:, 1], 1) if np.ptp(sz[:, 0]) > np.ptp(sz[:, 1]) else (None, None)
        if a is not None:       # a lengthwise line across the lamp: z(s) carried over the lamp's whole width
            s = np.linspace(*s_span, n); cp = np.c_[s, a * s + b]
        else:                   # an upright line: s(z), between its traced ends
            a2, b2 = np.polyfit(sz[:, 1], sz[:, 0], 1); z = np.linspace(sz[:, 1].min(), sz[:, 1].max(), n); cp = np.c_[a2 * z + b2, z]
        C[name] = dict(sheet=sheet, type='edge', on=[lo, hi], src=src, cp=np.round(cp, 3).tolist(),
                       checks=[dict(cam=cam, line=ln, side=side)], points=[], fair={'skip': True})
    s_in, s_out = C['tail_lamp']['quad'][0], C['tail_lamp']['quad'][1]
    line_on_band('indicator_split', 'S3', 'photo-front', 'indicator_split_R', 'nose_plan_lo', 'nose_plan_hi', 'R', None,
                 'd8 D1: divider between the corner indicator and the headlamp glass (photo-front, near lamp)')
    for k in (1, 2):
        line_on_band(f'tail_tier_{k}', 'S4', 'silver-rear-left', f'tail_tier_{k}_near', 'tail_plan_lo', 'tail_plan_hi', 'L',
                     (s_in, s_out), f'd8 D3: tail-lamp tier divider {k} of 2 (three tiers; silver-rear-left near lamp), across the lamp')
    # d8V (P-1 ruling §4): the tail lamp's colour split, amber outboard | red inboard on every tier, an upright line
    line_on_band('tail_split', 'S4', 'silver-rear-left', 'tail_split_near', 'tail_plan_lo', 'tail_plan_hi', 'L', None,
                 'd8V: tail-lamp colour split (amber outboard, red inboard, every tier; silver-rear-left near lamp), top to bottom of the lamp')
    line_on_band('tail_reverse_split', 'S4', 'silver-rear-left', 'tail_reverse_split_near', 'tail_plan_lo', 'tail_plan_hi', 'L', None,
                 'd8V (lead P-1 addendum): bottom tier only, amber outboard | clear reversing lamp, from tail_tier_2 to the lamp bottom')
    # d8W (R41 ruling C-A): the owner's master car has red / smoked / red lamps and no amber. The amber split lines stay as
    # the silver car's variant, shown only. Its red inboard bands on the lid, level with the lamp's top and bottom tiers,
    # run from the lamp's inner edge (less the lid shut, 0.35) to s_in, traced on photo-rear-right (the grey car of the
    # master generation). That camera sees the whole tail about 1.5 mm higher than the design (lamp, tiers, plate and
    # panel top alike: ride height), so the traces are mapped in the lamp's own frame, where the tiers agree within 0.08.
    VAR = 'silver car (amber generation): shown, not built on the master car'
    for k in ('tail_split', 'tail_reverse_split'):
        C[k]['variant'] = 'silver'
        for ck in C[k]['checks']: ck.update(info=True, note=VAR)
    REL = 'photo-rear-right: the grey car sits about 1.5 mm higher at the tail (ride height); judged in the lamp frame (R41 C-A), the absolute row is info'
    for k in (1, 2):
        C[f'tail_tier_{k}']['checks'].append(dict(cam='photo-rear-right', line=f'tail_tier_{k}_R', side='R', info=True, note=REL))
    # quads from the accepted d8V design (lamp quad s_in 17.357, tiers 24.47 / 21.71, lamp bottom 19.084, lid_rear_edge
    # z 26.832 / 26.905 at s 10.4 / 17.007), not from this seed's raw refit
    for name, q, ln, what in (
            ('tail_inboard_top', [10.4, 17.007, 24.47, 24.47, 26.832, 26.905, 0.15], 'tail_inboard_top_R', 'top tier level, up to lid_rear_edge'),
            ('tail_inboard_bot', [10.4, 17.007, 19.084, 19.084, 21.71, 21.71, 0.3], 'tail_inboard_bot_R', 'bottom tier level, from the lamp bottom to tail_tier_2')):
        q = np.round(q, 3).tolist()
        C[name] = dict(sheet='S4', type='edge', on=['tail_plan_lo', 'tail_plan_hi'], closed=True, half=False, rect=True, quad=q,
                       cp=np.round(quad_to_cp(q, False), 3).tolist(), fair={'skip': True}, points=[],
                       src=f'd8W (R41 C-A): red inboard band on the lid, {what}; photo-rear-right {ln} mapped in the lamp frame (s_in 10.4)',
                       checks=[dict(cam='photo-rear-right', line=ln, side='R', info=True, note=REL)])
    # fog lamp: a rounded quad on the front bumper band from its four traced corners (near lamp, car right)
    uv = np.asarray(Lf('photo-front')['foglamp_R']['pts'], float)
    sz, _ = backproject_onto(D, 'photo-front', uv, 'fb_plan_lo', 'fb_plan_hi', 'R', zr=(4.0, 17.0))
    q = [float(sz[:, 0].min()), float(sz[:, 0].max()), float(np.min(sz[:, 1])), float(np.min(sz[:, 1])),
         float(np.max(sz[:, 1])), float(np.max(sz[:, 1])), 0.3]
    C['foglamp'] = dict(sheet='S3', type='inset', on=['fb_plan_lo', 'fb_plan_hi'], closed=True, half=False, rect=False,
                        quad=np.round(q, 3).tolist(), cp=np.round(quad_to_cp(q, False), 3).tolist(),
                        src='d8: fog lamp, a separate lens in the lower bumper (photo-front foglamp_R near, foglamp_L far); rounded quad',
                        checks=[dict(cam='photo-front', line='foglamp_R', side='R'), dict(cam='photo-front', line='foglamp_L', side='L')],
                        points=[dict(name='fog_out_bot', side='L', w=1.0)])
    # C1 G2 (lead, optA C1 fixes): two level grille slats across the grille half-quad, traced on photo-front (both halves)
    gq = C['grille']['quad']
    for k, z in ((1, 19.65), (2, 18.4)):
        C[f'grille_slat_{k}'] = dict(sheet='S3', type='edge', on=['nose_plan_lo', 'nose_plan_hi'], half=True, lock=[0, 1, 2],
                                     src=f'C1 G2: grille slat {k} of 2, a level line across the grille (photo-front grille_slat_{k}, both halves)',
                                     cp=[[0.0, z], [round(gq[1] / 2, 3), z], [gq[1], z]], checks=[dict(cam='photo-front', line=f'grille_slat_{k}', side='LR')],
                                     points=[], fair={'skip': True})
    # C1 G3: the front plate, off-centre on the owner's car (near edge 6.9 right of the centreline, far edge 9.9 left): a
    # quad that crosses the centreline (s < 0 = car right), standing 0.30 proud of S, blank
    pq = [-6.9, 9.9, 11.0, 11.0, 14.9, 14.9, 0.15]
    C['plate_front'] = dict(sheet='S3', type='proud', on=['fb_plan_lo', 'fb_plan_hi'], closed=True, half=False, rect=True, cross_centre=True,
                            quad=pq, cp=np.round(quad_to_cp(pq, False), 3).tolist(), fair={'skip': True},
                            src='C1 G3: front number plate (photo-front plate_front, 4 border corners), blank, 0.30 proud; off-centre to the car left',
                            checks=[dict(cam='photo-front', line='plate_front', side='L')], points=[])
    # C1 G1: the body-colour bumper face stands forward-facing (tilt <= 10 deg) down to the fog-lamp floor (z 8.7), creases
    # there and tucks under as the black chin lip to the old bottom point; the face stays concave under the d8S bulge (a
    # truly vertical hold under it is an inflection, a lump). The five lower control points are held in its tune
    C['nose_bumper_y0']['cp'] = [[-71.66, 0.0, 8.5], [-73.36, 0.0, 8.58], [-73.42, 0.0, 8.62], [-73.45, 0.0, 8.68], [-73.62, 0.0, 9.9],
                                 [-73.651, 0.0, 11.61], [-73.601, 0.0, 13.888], [-73.265, 0.0, 15.556], [-72.79, 0.0, 16.22]]
    C['nose_bumper_y0']['lock'] = [0, 1, 2, 3, 4]
    C['nose_bumper_y0']['src'] += '; C1 G1: forward-facing face to z 8.7, crease, chin-lip tuck below (trim_black)'
    # optA C2 Q1 (lead): the bumper top edge and the wing bottom edge both end at P_F, the front arch rim at z 17.02; the shelf
    # stays >= 0.60 deep to x -58 and tapers to 0 at P_F (one more cp on fb_plan_hi); taper cps and ends held
    PF = [-55.838, -26.556, 17.02]
    f, n = C['fb_plan_hi'], C['nose_plan_lo']
    f['cp'] = f['cp'][:5] + [[-62.235, -27.3, 17.02], [-58.6, -27.5, 17.02], PF]; f['lock'] = [5, 6, 7]
    f.pop('end_y', None); f.pop('end_along_side', None)
    n['cp'] = n['cp'][:6] + [PF]; n['lock'] = [6]; n.pop('side_cap', None)
    for c in (f, n): c['src'] += '; optA C2 Q1: ends at P_F, the front arch rim at z 17.02 (shelf >= 0.60 to x -58, then tapers to 0)'
    D['palette'] = dict(tail_panel=dict(
        colour='trim_black', band=['tail_plan_lo', 'tail_plan_hi'], half=True,
        bounds=dict(s=[0.0, 'tail_lamp inner side (quad s_in)'], z=['tail_plan_lo (band bottom)', 'lid_rear_edge']),
        src='d8 D4: silver-rear-left shows a black panel between the tail lamps, from the lid rear edge down to the bumper, with '
            'the plate on it. No new line: its edges are lid_rear_edge, tail_lamp and the band bottom, each judged on that photo'))


def backproject_onto(D, cam, uv, lo, hi, side, s_max=40.0, zr=(4.0, 32.0)):
    """Trace pixels -> (s, z) on the surface blended between plan curves lo and hi (nearest projected grid point)."""
    from design import plan_at, project, cameras, CURVES
    from scipy.spatial import cKDTree
    CURVES.update(D['curves']); c = cameras()[cam]
    S, Z = np.meshgrid(np.linspace(0, s_max, 801), np.linspace(zr[0], zr[1], 561)); S, Z = S.ravel(), Z.ravel()
    zl, zh = D['curves'][lo]['cp'][0][2], D['curves'][hi]['cp'][0][2]; w = ((Z - zl) / (zh - zl))[:, None]
    P = plan_at(lo, S) * (1 - w) + plan_at(hi, S) * w; P[:, 2] = Z
    if side == 'R': P = P * [1, -1, 1]
    q, d = project(c, P); keep = d > 0
    # keep only the grid points facing the camera (nearest along each pixel): drop points hidden behind nearer ones
    t = cKDTree(q[keep]); dist, i = t.query(np.asarray(uv, float))
    sz = np.c_[S[keep][i], Z[keep][i]]; return sz, dist


def fit2(sz, n, closed=False):
    from design import fit_spline
    P = np.c_[sz, np.zeros(len(sz))]
    if closed: P = np.r_[P, P[:1]]
    return fit_spline(P, n)[:, :2]


TRACE_MAP = {'tail_lamp_near': ('tail_lamp', 'near'), 'tail_lamp_far': ('tail_lamp', 'far'), 'plate_rear': ('plate_rear', 'LR'),
             'boot_lid_rear_edge': ('lid_rear_edge', 'LR'), 'lid_shut_near': ('lid_shut', 'near'), 'bumper_rear_top': ('bumper_rear_top', 'near'),
             'belt_near': ('belt', 'near'), 'lamp_opening_near': ('headlamp', 'near'), 'lamp_opening_far': ('headlamp', 'far'),
             'grille_opening': ('grille', 'LR'), 'bonnet_front_edge': ('bonnet_front', 'LR'), 'shut_bonnet_near': ('bonnet_shut', 'near'),
             'bumper_front_top': ('bumper_front_top', 'near')}


OTHER_CAR = {      # (car, line): why that car's trace is shown but not judged (the owner's photographs rule)
    ('white', 'bumper_front_top'): 'other car: bumper bar ~1.1 lower than the owner car (white-4 side return dz -1.0, grille bottom dz -1.15; lamps agree within 0.3)',
    ('white', 'grille_opening'): 'other car: grille bottom = bumper bar top, ~1.15 lower than the owner car (white-4)'}


TRACE_UPTO = {     # (photo, line): (u px where the clear edge ends, why), from the tracers' notes
    ('silver-front-left', 'shut_bonnet_near'): (1720.0, 'front half only (thin dark gap to u 1720); the rear half is a shade step on the shoulder')}


RUNS_ON = {        # (photo, line): the trace runs on past the model curve's end, so only model->trace is judged (shown rows only)
    ('white-5', 'lid_shut_near'): 'trace runs on down the tail face to the lamp top: model->trace only'}
TRACE_SPAN = {     # (photo, line): ([f0, f1], why): the homologous part of a trace that runs on past the model curve, cut at the
    # trace's own corners (fixed photo endpoints, not the candidate); judged two-sided with no distance cut-off (final ruling C02)
    ('white-1', 'lid_shut_near'): ([0.0, 0.791], 'declared span: lid shut up to the trace corner (65 deg) where it turns down the tail face'),
    ('silver-front-left', 'bonnet_front_edge'): ([0.216, 0.531], 'declared span: over the grille, between the two lamp inner corners '
                                                 '(80 / 77 deg turns); the trace runs on along both lamp tops')}
MIN_VIEW_POINTS = 6   # a photo registered on fewer accepted points is shown, not judged (white-5: 3 -> plate 0.95 where 4 views fit 0.16-0.37)


def trace_upto(stem, ln, u1):
    """[0, f]: arc-length fraction of the trace from its start to where it passes u1 px."""
    tr = np.asarray(json.load(open(os.path.join(REF, 'lines', stem + '.json')))['lines'][ln]['pts'], float)
    f = np.r_[0, np.cumsum(np.linalg.norm(np.diff(tr, axis=0), axis=1))]; f /= f[-1]
    i = int(np.argmax((tr[:, 0] - u1) * np.sign(tr[-1, 0] - tr[0, 0]) >= 0))
    return [0.0, round(float(f[i]), 3)]


def near_side_part(C, stem, ln, cv):
    """[f0, f1] arc-length fraction of a bumper-top trace from its near-side end to the near corner, found by projecting
    the band's near corner (y -24.5 on the band top) and side end into the photo."""
    import design as dz
    dz.CURVES.update(C); cam = dz.cameras()[stem]
    tr = np.asarray(json.load(open(os.path.join(REF, 'lines', stem + '.json')))['lines'][ln]['pts'], float)
    f = np.r_[0, np.cumsum(np.linalg.norm(np.diff(tr, axis=0), axis=1))]; f /= f[-1]
    hi = C[cv]['on'][1]; P = dz.bspline(C[hi]['cp'], np.linspace(0, 1, 400))
    corner = P[np.argmin(np.abs(P[:, 1] + 24.5))]; end = P[-1]
    uc, ue = dz.project(cam, np.array([corner, end]))[0]
    fc = f[np.argmin(np.linalg.norm(tr - uc, axis=1))]
    side_first = np.linalg.norm(tr[0] - ue) < np.linalg.norm(tr[-1] - ue)
    return [0.0, round(float(min(1.0, fc + 0.03)), 3)] if side_first else [round(float(max(0.0, fc - 0.03)), 3), 1.0]


def add_traces(C):
    """Checks from the lines traced on the newly registered photos (lines/<stem>.json, near/far named): near is the side
    facing the camera (its y sign)."""
    import glob
    weak = {}           # accepted points seen per camera
    for p in json.load(open(os.path.join(REF, 'points-solved.json')))['points'].values():
        for cam in {o['cam'] for o in p.get('views', [])}: weak[cam] = weak.get(cam, 0) + bool(p['accepted'])
    for fn in sorted(glob.glob(os.path.join(REF, 'lines', '*.json'))):
        stem = os.path.splitext(os.path.basename(fn))[0]; cf = os.path.join(REF, 'cameras', stem + '.json')
        if stem.startswith('photo-') or not os.path.exists(cf): continue
        near = 'L' if json.load(open(cf))['location'][1] < 0 else 'R'; far = 'R' if near == 'L' else 'L'
        L_ = json.load(open(fn))['lines']
        for ln in L_:
            if ln not in TRACE_MAP or TRACE_MAP[ln][0] not in C: continue
            cv, sd = TRACE_MAP[ln]; side = {'near': near, 'far': far}.get(sd, sd)
            ck = dict(cam=stem, line=ln, side=side)
            if cv == 'lid_rear_edge' or cv == 'plate_rear' or cv == 'grille' or cv == 'bonnet_front': ck['side'] = 'LR'
            if L_.get(ln, {}).get('confidence') == 'low': ck['info'] = True     # the tracer's own low-confidence lines: shown, not judged
            if ln in ('bumper_rear_top', 'bumper_front_top'):   # across the end the traced gap is the shelf's inner edge (panel
                ck.update(trace=near_side_part(C, stem, ln, cv), t=[0.5, 1.0])   # foot), not the bumper's edge: side + corner only
            if ln == 'belt_near':      # the other cars' black belt seal is not the photo car's chrome waist strip (~0.3 lower)
                ck.update(info=True, note='other trim: black seal band, not the chrome waist strip')
            if OTHER_CAR.get((stem.split('-')[0], ln)):     # measured differences between that car and the owner's car
                ck.update(info=True, note=OTHER_CAR[(stem.split('-')[0], ln)])
            if (stem, ln) in TRACE_SPAN and not ck.get('info'):
                ck.update(trace=TRACE_SPAN[(stem, ln)][0], declared=True, note=TRACE_SPAN[(stem, ln)][1])
            if ln == 'lamp_opening_far' and not ck.get('info'):   # the far lamp's outer side is the car's silhouette (occlusion)
                ck.update(one_sided='mt', note='outer side is the body silhouette: model->trace only')
            if ln == 'bonnet_front_edge' and not ck.get('info') and not ck.get('declared'):   # the trace runs on along both lamp tops, the curve is the part
                ck.update(one_sided='mt', note='trace runs on along the lamp tops: model->trace only')   # over the grille
            if (stem, ln) in TRACE_UPTO:       # the tracer's own split: only the part read on a clear edge is judged
                u1, why = TRACE_UPTO[(stem, ln)]; ck.update(trace=trace_upto(stem, ln, u1), note=why, declared=True)
            if (stem, ln) in RUNS_ON and not ck.get('info'):   # the trace runs on past the model curve's end
                ck.update(one_sided='mt', note=RUNS_ON[(stem, ln)])
            if C[cv].get('sheet') == 'S3' and not ck.get('info'):   # ruling 2: the face is judged on the owner's photos; the other
                ck.update(info=True, note='layout only: S3 is judged on the owner photos (ruling 2)')   # cars' front views give layout
            if weak.get(stem, 0) < MIN_VIEW_POINTS:     # too few accepted points to trust the camera away from them
                ck.update(info=True, note=f'weak registration: {weak.get(stem, 0)} accepted points (< {MIN_VIEW_POINTS})')
            if not any(c['cam'] == stem and c['line'] == ln for c in C[cv].get('checks', [])): C[cv].setdefault('checks', []).append(ck)


def seed_face_tail(D):
    """Plan curves from the landmark guesses; elevation outlines back-projected from the round-19 traces."""
    F = json.load(open(os.path.join(REF, 'points.json')))['features']; C = D['curves']
    def plan(name, sheet, pts, z, src, points):
        P = np.c_[np.asarray(pts, float), np.full(len(pts), z)]
        C[name] = dict(sheet=sheet, type='plan', src=src, cp=np.round(P, 3).tolist(), fixed={'z': z}, lock=[0],
                       points=[dict(name=p, side='L', xy=True) for p in points], fair={'plane': 'xy'})
    plan('nose_plan_hi', 'S3', [[-72.3, 0.0], [-72.2, -6.0], [-71.7, -13.0], [-70.2, -19.5], [-67.6, -23.8], [-64.0, -26.0], [-59.0, -27.0]],
         21.8, 'face band top (above the lamp tops): triangulated lamp corners', ['lamp_in_top', 'lamp_seam_top', 'lamp_out_top', 'bonnet_corner'])
    plan('nose_plan_lo', 'S3', [[-72.45, 0.0], [-72.35, -7.0], [-71.7, -15.0], [-70.3, -21.5], [-67.8, -25.0], [-64.3, -26.6], [-59.0, -27.3]],
         17.02, 'face band bottom at the bumper shelf (d7: level with the bumper top, grille bottom = bumper top 17.02): triangulated lamp bottoms, grille', ['lamp_in_bot', 'lamp_out_bot', 'grille_bot_out'])
    plan('tail_plan_hi', 'S4', [[72.6, 0.0], [72.6, -8.0], [72.4, -16.0], [71.8, -22.5], [70.2, -26.0], [67.0, -27.4], [63.0, -27.7]],
         28.2, 'tail band top (above the lamp tops): triangulated tail-lamp corners', ['tl_in_top', 'tl_out_top', 'plate_R_top_out'])
    plan('tail_plan_lo', 'S4', [[74.0, 0.0], [74.0, -8.0], [73.8, -16.0], [73.2, -22.5], [71.6, -26.2], [68.0, -27.6], [63.0, -27.8]],
         18.6, 'tail band bottom (below the lamp bottoms): triangulated lamp bottoms, plate', ['tl_in_bot', 'tl_out_bot', 'plate_R_bot_out', 'rb_top_corner'])
    plan('fb_plan_hi', 'S3', [[-74.7, 0.0], [-74.5, -8.0], [-73.6, -16.0], [-72.0, -22.0], [-69.6, -25.6], [-66.0, -27.3], [-58.5, -27.6]],
         17.02, 'front bumper top edge in plan (d7: level shelf with the face band bottom, never above it): nose profile at y 0, side traces, triangulated bumper corner', ['fb_top_corner'])
    plan('fb_plan_lo', 'S3', [[-73.9, 0.0], [-73.7, -8.0], [-72.9, -16.0], [-71.3, -22.0], [-68.8, -25.5], [-65.3, -27.1], [-58.5, -27.4]],
         8.0, 'front bumper lower face in plan', ['fog_out_bot'])
    plan('rb_plan_hi', 'S4', [[75.2, 0.0], [75.1, -8.0], [74.6, -16.0], [73.4, -22.0], [71.0, -25.8], [67.0, -27.4], [49.5, -27.7]],
         18.3, 'rear bumper top edge in plan (the gap under the lamp strip): tail profile at y 0, side traces, triangulated bumper corner', ['rb_top_corner', 'rb_side_end_top'])
    plan('rb_plan_lo', 'S4', [[74.3, 0.0], [74.2, -8.0], [73.7, -16.0], [72.5, -22.0], [70.2, -25.6], [66.3, -27.2], [49.5, -27.5]],
         12.5, 'rear bumper face at its widest bulge in plan (the tuck-under below is the profile alone)', [])
    for n in ('nose_plan_hi', 'nose_plan_lo', 'tail_plan_hi', 'tail_plan_lo'):
        C[n]['side_cap'] = 'shoulder'           # the face and tail bands wrap into the side inside its widest line
    for n in ('fb_plan_hi', 'fb_plan_lo', 'rb_plan_hi', 'rb_plan_lo'):
        C[n]['end_along_side'] = True           # the bumpers end running along the side (their lines continue along the end)
        C[n]['end_y'] = -27.7 if n.endswith('hi') else -27.2   # flush with the side: strip skin at the top, lower face tucked
    for n in ('nose_plan_hi', 'nose_plan_lo', 'fb_plan_hi', 'fb_plan_lo', 'tail_plan_hi', 'tail_plan_lo', 'rb_plan_hi', 'rb_plan_lo'):
        C[n]['fair']['sign'] = 1 if n.startswith(('nose', 'fb')) else -1    # convex in plan: the centre leads, no W
    L = {c: json.load(open(os.path.join(REF, 'lines', c + '.json')))['lines'] for c in ('photo-front', 'photo-side', 'photo-rear-left')}
    out = {}
    for name, cam, line, lo, hi, side, n, closed in (
            ('headlamp', 'photo-front', 'lamp_opening_R', 'nose_plan_lo', 'nose_plan_hi', 'R', 12, True),
            ('grille', 'photo-front', 'grille_opening', 'nose_plan_lo', 'nose_plan_hi', 'R', 8, False),
            ('tail_lamp', 'photo-rear-left', 'tail_lamp_L', 'tail_plan_lo', 'tail_plan_hi', 'L', 12, True),
            ('plate_rear', 'photo-rear-left', 'plate_rear', 'tail_plan_lo', 'tail_plan_hi', 'L', 8, True)):
        uv = np.asarray(L[cam][line]['pts'], float)
        from design import resample2
        uv = resample2(uv, 2.0, closed)
        sz, dist = backproject_onto(D, cam, uv, lo, hi, side)
        if name in ('grille', 'plate_rear'):     # one half: top centre -> outer corners -> bottom centre (open)
            sz = sz[(dist < 3.0) & (sz[:, 0] > 0.05)]; zm = sz[:, 1].mean()
            sz = sz[np.argsort(-np.arctan2(sz[:, 1] - zm, sz[:, 0] - 0.0))]
            sz = np.r_[[[0.0, sz[0, 1]]], sz, [[0.0, sz[-1, 1]]]]; closed = False
        out[name] = (sz, dist)
        prev = C.get(name, {})
        C[name] = dict(sheet=prev.get('sheet', 'S3' if lo.startswith('nose') else 'S4'), type='inset', on=[lo, hi], closed=closed,
                       src=f'{cam} {line} back-projected onto the {lo[:4]} plan surface', cp=np.round(fit2(sz, n, closed), 3).tolist(),
                       checks=prev.get('checks', []), points=prev.get('points', []))
    # bumper lines wrapped on the bumper surfaces: side part from photo-side, front part from photo-front (strip only)
    from design import resample2
    for name, parts, lo, hi, n in (
            ('bumper_front_strip', [('photo-side', 'bumper_front_strip', 'L'), ('photo-front', 'bumper_front_strip', 'R')], 'fb_plan_lo', 'fb_plan_hi', 8),
            ('bumper_front_top', [('photo-side', 'bumper_front_top', 'L')], 'fb_plan_lo', 'fb_plan_hi', 7),
            ('bumper_rear_strip', [('photo-side', 'bumper_rear_strip', 'L')], 'rb_plan_lo', 'rb_plan_hi', 7),
            ('bumper_rear_top', [('photo-side', 'bumper_rear_top', 'L')], 'rb_plan_lo', 'rb_plan_hi', 6)):
        pts = []
        for cam, line, side in parts:
            uv = resample2(np.asarray(L[cam][line]['pts'], float), 2.0)
            sz, dist = backproject_onto(D, cam, uv, lo, hi, side, s_max=60.0); pts.append(sz[dist < 3.0])
        sz = np.vstack(pts); sz = sz[np.argsort(sz[:, 0])]
        if name.endswith('_top'):       # carry the shelf edge across the face to the centreline at its front height
            sz = np.r_[[[0.0, sz[0, 1]]], sz]
        prev = C[name]; ck = list(prev.get('checks', []))
        if name == 'bumper_front_strip': ck = [dict(cam='photo-side', line='bumper_front_strip'), dict(cam='photo-front', line='bumper_front_strip', side='R')]
        C[name] = dict(sheet='S3' if lo.startswith('fb') else 'S4', type=prev['type'], on=[lo, hi], src=f'{prev["src"]}; wrapped on {lo[:2]} bumper surface',
                       cp=np.round(fit2(sz, n), 3).tolist(), checks=ck, points=prev.get('points', []))
    for name, hi in (('bumper_rear_strip', 'rb_plan_hi'), ('bumper_rear_top', 'rb_plan_hi')):   # side-running lines: s from the side end
        from design import bspline as _bs
        Lh = float(np.linalg.norm(np.diff(_bs(C[hi]['cp'], np.linspace(0, 1, 800)), axis=0), axis=1).sum())
        cp = np.asarray(C[name]['cp'], float); cp[:, 0] = Lh - cp[:, 0]; C[name].update(cp=np.round(cp, 3).tolist(), from_end=True)
    C['plate_rear']['checks'] = [dict(cam='photo-rear-left', line='plate_rear', side='LR')]
    SURF = {('nose_plan_lo', 'nose_plan_hi'): ['lamp_out_bot', 'lamp_in_bot', 'lamp_seam_top'],
            ('tail_plan_lo', 'tail_plan_hi'): ['tl_out_top'],
            ('fb_plan_lo', 'fb_plan_hi'): ['fog_out_bot']}       # plates stand on per-car holders (rear: in a pocket): not body surface
    for k in ('tail_plan_lo', 'tail_plan_hi'):      # the side-view tail profile is the band's rearmost line (the lamps), not the centre panel
        C[k].update(lock=[], sil=dict(w=10.0, profile='tail_upper_y0', z=[19.0, 28.0], side='max'))
    for k in ('nose_plan_lo', 'nose_plan_hi'):      # likewise the nose profile is the face band's foremost line
        C[k].update(lock=[], sil=dict(w=10.0, profile='nose_upper_y0', z=[16.9, 20.1], side='min'))
    for k in ('fb_plan_lo', 'fb_plan_hi'):
        C[k].update(lock=[], sil=dict(w=10.0, profile='nose_bumper_y0', z=[8.5, 15.5], side='min'))
    for k in ('rb_plan_lo', 'rb_plan_hi'):
        C[k].update(lock=[], band=['rb_plan_lo', 'rb_plan_hi'], sil=dict(w=10.0, profile='tail_bumper_y0', z=[13.0, 17.2], side='max'))
    C['tail_bumper_y0']['zmono'] = 1
    for nm, (z0, z1) in (('tail_upper_y0', (18.4, 30.45)), ('nose_upper_y0', (16.6, 20.25))):   # x(z) on a fixed height grid
        cp = np.asarray(C[nm]['cp'], float); zz = np.linspace(z0, z1, len(cp)); o = np.argsort(cp[:, 2])
        C[nm].update(cp=np.round(np.c_[np.interp(zz, cp[o, 2], cp[o, 0]), np.zeros(len(cp)), zz], 3).tolist(), zgrid=True)
    for prof, band in (('nose_upper_y0', ['nose_plan_lo', 'nose_plan_hi', 'min']), ('tail_upper_y0', ['tail_plan_lo', 'tail_plan_hi', 'max']),
                       ('nose_bumper_y0', ['fb_plan_lo', 'fb_plan_hi', 'min']), ('tail_bumper_y0', ['rb_plan_lo', 'rb_plan_hi', 'max'])):
        for ck in C[prof]['checks']:        # the outline of a rounded end is drawn off the centreline (perspective)
            if ck['line'] == 'outline': ck['sil_band'] = band
    for band, names in SURF.items():        # landmarks on a band surface judge both of its plan curves
        for k in band: C[k].update(band=list(band), surf_points=[dict(name=n, w=2.0 if 'plate' not in n else 1.0) for n in names])
    from design import cameras as _cams, project as _proj
    CM = _cams()

    def wbox(cam, xs, ys, zs):
        P = np.array([[x, y, z] for x in xs for y in ys for z in zs]); uv = _proj(CM[cam], P)[0]
        return [round(float(v), 1) for v in (*uv.min(0), *uv.max(0))]
    C['headlamp']['checks'] = [dict(cam='photo-side', line='lamp_opening_L', box=wbox('photo-side', [-68.3, -60.0], [-27.5, -20.0], [14.5, 23.5]),
                                    note='side part only (the front is the nose silhouette)'),
                               dict(cam='photo-front', line='lamp_opening_L', box=wbox('photo-front', [-76.0, -67.0], [-21.0, -8.0], [14.5, 23.5]),
                                    note='far lamp: its picks miss 12-29 px even with the camera refined (grazing view); shown, not judged', info=True),
                               dict(cam='photo-front', line='lamp_opening_R', side='R'),
                               dict(cam='photo-front', line='lamp_top_far', t=[0.819, 0.181],
                                    note='far lamp top edge (in_top -> out_top across the loop start): visible, judged (final ruling C04)')]
    C['tail_lamp']['checks'] = [dict(cam='photo-side', line='tail_lamp_L', box=wbox('photo-side', [64.5, 70.2], [-28.0, -23.0], [17.5, 28.5]),
                                     note='side part only (the rear is the tail-corner silhouette)'),
                                dict(cam='photo-rear-left', line='tail_lamp_L')]
    C['grille']['checks'] = [dict(cam='photo-front', line='grille_opening', side='LR', box=wbox('photo-front', [-74.5, -70.0], [0.0, 12.5], [15.5, 22.0]),
                                  note='near half and the piece across the centreline in the same crop (both halves scored, ruling C04)')]
    for ck in C['dlo_top']['checks']:       # the mirror hides the A-pillar foot in the front view: judge the rest only
        if ck['cam'] == 'photo-front':
            ck['box'] = wbox('photo-front', [-22.0, 46.0], [27.5, 15.0], [27.0, 46.0]); ck['note'] = 'A-pillar foot hidden by the mirror'
    for k in ('grille', 'plate_rear'): C[k]['lock'] = [0, len(C[k]['cp']) - 1]; C[k]['fixed_s0'] = True
    # lamps, grille and plate are rounded quads in (s, z): 7 numbers each, corners at the triangulated landmarks
    from design import quad_to_cp, bspline
    for k, half in (('headlamp', False), ('tail_lamp', False), ('grille', True), ('plate_rear', True)):
        sz = bspline(C[k]['cp'], np.linspace(0, 1, 400)); s_, z_ = sz[:, 0], sz[:, 1]
        q = [0.0 if half else float(np.percentile(s_, 3)), float(np.percentile(s_, 97)),
             float(np.percentile(z_, 3)), float(np.percentile(z_, 3)), float(np.percentile(z_, 97)), float(np.percentile(z_, 97)), 1.0]
        C[k].update(quad=np.round(q, 3).tolist(), half=half, rect=half, cp=np.round(quad_to_cp(q, half), 3).tolist(), closed=not half,
                    src=C[k]['src'] + '; rounded quad'); C[k].pop('lock', None); C[k].pop('fixed_s0', None)
    # tail parts reseeded from the triangulated corners (the rear-left camera that shaped them is unreliable)
    for k, q in (('plate_rear', [0.0, 8.3, 20.9, 20.9, 24.8, 24.8, 0.4]), ('tail_lamp', [17.5, 28.2, 19.3, 19.3, 27.0, 26.8, 0.6])):
        C[k].update(quad=q, cp=np.round(quad_to_cp(q, C[k]['half']), 3).tolist(), src=C[k]['src'].split(' back-projected')[0] + ': seeded from the triangulated corners; rounded quad')
    C['plate_rear']['points'] = [dict(name=n, side='L', w=1.0, axes='yz') for n in ('plate_R_top_out@white', 'plate_R_bot_out@white')]   # holder stands proud: layout only
    # bumper tops are drawn across the ends: they start on the centreline and cross it level; the front one meets the grille
    # bottom there (the owner's front photo: the grille's bottom edge is the top of the body-colour bumper bar)
    for k in ('bumper_front_top', 'bumper_rear_top', 'bumper_rear_strip'): C[k]['centre_start'] = True    # final ruling L6: the rear strip too
    for ck in C['bumper_rear_strip']['checks']:
        if ck['cam'] == 'photo-side': ck.update(t=[0.51, 1.0], note='side return only: the end part is edge-on in the side photo')
    C['bumper_front_top']['meets'] = dict(curve='grille', quad_i=2, w=5.0, note='grille bottom = bumper bar top (photo-front)')
    for k in ('bumper_front_top', 'bumper_rear_top'):     # the side photo sees the end part edge-on (6-7 deg): its height there
        for ck in C[k]['checks']:                         # is not seen, so the side return trace judges the corner and side only
            if ck['cam'] == 'photo-side': ck.update(t=[0.5, 1.0], note='side return only: the end part is edge-on in the side photo')
    # the headlamp unit is a six-corner rounded polygon: raked inner end, headlamp + corner indicator with the step on the
    # bottom at their seam (one rounded quad cannot follow it: 5 views missed by 0.4-0.8 mm in round d4)
    from design import quad_to_poly, poly_to_cp, POLY_N
    seam = json.load(open(os.path.join(REF, 'points-solved.json')))['points'].get('lamp_seam_top')
    Q = bspline(C['nose_plan_hi']['cp'], np.linspace(0, 1, 800)); Ls = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    s_seam = float(Ls[np.argmin(np.linalg.norm(Q[:, :2] - np.asarray(seam['xyz_L'][:2]), axis=1))]) if seam else None
    hl = C['headlamp']; hl['poly'] = quad_to_poly(hl.pop('quad'), s_seam); hl['s_seam'] = round(s_seam, 3) if s_seam else None
    hl['cp'] = np.round(poly_to_cp(hl['poly'], POLY_N), 3).tolist(); hl['src'] = hl['src'].replace('rounded quad', 'six-corner rounded polygon')
    for pk in hl.get('points', []):      # lead ruling book1 L2: the bottom corners are the owner's car (photo-front R in both);
        if pk['name'] in ('lamp_out_bot', 'lamp_in_bot', 'lamp_seam_top'): pk['w'] = 20.0     # an exact penalty pins the corner arc middle
    for k in ('nose_plan_hi', 'nose_plan_lo'):      # final ruling L2: the seam top is pinned on the band and on the upper plan curve too
        for pk in C[k].get('points', []) + C[k].get('surf_points', []):
            if pk['name'] == 'lamp_seam_top': pk['w'] = 20.0
    for pk in C['nose_plan_hi'].get('points', []):  # final ruling Q1: the bonnet corner is the bonnet edge, behind the lamp-top seam by the shut
        if pk['name'] == 'bonnet_corner': pk.update(info=True, note='bonnet edge, 0.45 behind and 0.29 above the lamp-top seam across the '
                                                                  'shut; judged on bonnet_shut')
    lre = C['lid_rear_edge']
    C['lid_rear_edge'] = dict(sheet='S4', type='shut', on=['tail_plan_lo', 'tail_plan_hi'], half=True,
                              src='boot-lid lower edge (gap) across the tail above the lamps, on the tail band; traced on the new photos',
                              cp=[[0.0, 28.0], [8.0, 28.0], [16.0, 27.95], [24.0, 27.85], [31.0, 27.6]], checks=lre.get('checks', []), points=[])
    return out
