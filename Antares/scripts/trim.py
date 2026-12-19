"""Round 19 S3 trim: lamps, grille, wheels, strips, mirrors, wipers and the other separate parts of the sedan,
laid on the clay shell built by shell.py (patches projected onto the surface, sweeps along measured paths).
Every position comes from a photo trace back-projected through its registered camera (see the docstrings)."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector
from shell import *                 # frame, station series, P and the mesh helpers

BT = 0.9                            # bumper skin thickness (ledge height)


def patch(name, bvh, path_xy, z0, z1, nu, nv, off, thick, mat, coll, mirror=True, hub=None):
    """A grid laid on the shell: path in plan (x, y) x heights z0..z1 and offset (scalars or one per path point), projected
    onto the surface along horizontal rays (from a plan hub point, or along the path normal when hub is None),
    then solidified. A ray that slips past an edge (hit much deeper than the row below) keeps the row-below depth."""
    path = np.array(path_xy, float); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    z0, z1, off = (np.broadcast_to(np.asarray(v, float), len(path)) for v in (z0, z1, off))
    tg = np.gradient(path, axis=0); nrm2 = np.c_[tg[:, 1], -tg[:, 0]]       # path normals, interpolated along it
    nrm2 *= np.where((nrm2*path).sum(1) < 0, -1.0, 1.0)[:, None]
    bm = bmesh.new(); G = []; depth = {}
    for a in range(nv + 1):
        row = []
        for b in range(nu + 1):
            t = seg[-1]*b/nu; x, y = np.interp(t, seg, path[:, 0]), np.interp(t, seg, path[:, 1])
            zb, zt = np.interp(t, seg, z0), np.interp(t, seg, z1); z = zb + (zt - zb)*a/nv; ob_ = np.interp(t, seg, off)
            if hub is None:
                d = Vector((np.interp(t, seg, nrm2[:, 0]), np.interp(t, seg, nrm2[:, 1]), 0.0)).normalized()
            else:
                d = Vector((x - hub[0], y - hub[1], 0.0)).normalized()
            o = Vector((x, y, z)) + d*40.0; loc, nrm, _, dist = bvh.ray_cast(o, -d)
            if loc is None or (b in depth and dist > depth[b] + 1.2):
                dist = depth.get(b, 40.0); loc = o - d*dist; nrm = d
            depth[b] = dist
            row.append(bm.verts.new(loc + nrm*ob_))
        G.append(row)
    for a in range(nv):
        for b in range(nu):
            bm.faces.new((G[a][b], G[a][b + 1], G[a + 1][b + 1], G[a + 1][b]))
    bm.normal_update()
    if sum(f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) for f in bm.faces) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); smooth(me)
    ob = add_obj(name, me, mat, coll)
    if mirror:
        mirror_mod(ob, merge=False)
    s = ob.modifiers.new('Solidify', 'SOLIDIFY'); s.thickness = thick; s.offset = 1.0
    return ob


DISH = 0.6      # ruling P5: hub 0.6 behind the rim plane (was 1.2); every dish depth scales with it


def tyre_mesh(name, width=6.4, r_in=7.1):
    """Ruling P5: tread shoulder R 0.8 and one sidewall relief ring 0.45 wide (r 8.0-8.45, 0.08 deep)."""
    side = [(TYRE_R - 0.8 + 0.8*math.cos(f), width/2 - 1.0 + 0.8*math.sin(f)) for f in np.radians([0, 30, 60, 90])]
    side += [(8.7, width/2 + 0.15), (8.45, width/2 + 0.14), (8.42, width/2 + 0.06), (8.03, width/2 + 0.06),
             (8.0, width/2 + 0.13), (r_in, width/2)]
    prof = [(r, -w) for r, w in side[::-1]] + side + [(r_in - 0.3, 0.0)]
    n = 64; bm = bmesh.new(); rings = []
    for k in range(n):
        a = 2*math.pi*k/n
        rings.append([bm.verts.new((r*math.cos(a), w, r*math.sin(a))) for r, w in prof])
    m = len(prof)
    for k in range(n):
        A, B = rings[k], rings[(k + 1) % n]
        for i in range(m):
            bm.faces.new((A[i], A[(i + 1) % m], B[(i + 1) % m], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me


def disc_mesh(name, r=7.1, rot=0.0):
    """Dished five-spoke alloy (photo-side crop, 40.8 px/mm, radial and circular samples): windows from r 3.9 to
    5.8, about 30 deg wide inside and 39 outside, a plain silver ring from 5.8 to the rim; flat hub to r 2.4 with a
    small centre cap (r 1.0). The face is dished inward (+y here, the disc sits on the left wheel): hub 1.2 mm
    behind the rim plane, spokes rising to it at r 6.35. Polar unwrap of photo-side (iter 21): windows 34-36 deg
    wide at r 4.2-5.2, and (half-angle +1.8 deg); the parked wheels sit turned by rot degrees (front -19.8, rear -15.8)."""
    radii = [1.0, 1.1, 2.3, 2.4, 3.9, 4.8, 5.8, 6.35, r]
    dish = dict(zip(radii, [d*DISH/1.2 for d in (0.85, 1.25, 1.2, 1.15, 0.6, 0.35, 0.1, 0.0, 0.0)]))
    m = 10; bm = bmesh.new()
    half = lambda rr: 16.8 + 4.5*float(np.clip((rr - 3.9)/1.9, 0, 1))
    ctr = bm.verts.new((0, 0.85*DISH/1.2, 0)); R = []
    for rr in radii:
        ring = []
        for k in range(5):
            for a in np.linspace(90 + rot + 72*k + half(rr), 90 + rot + 72*(k + 1) - half(rr), m):
                ring.append(bm.verts.new((rr*math.cos(math.radians(a)), dish[rr], rr*math.sin(math.radians(a)))))
        R.append(ring)
    n = 5*m
    for k in range(n):
        bm.faces.new((ctr, R[0][k], R[0][(k + 1) % n]))
    for i in range(len(R) - 1):
        win = 3.9 <= radii[i] and radii[i + 1] <= 5.8
        for k in range(n):
            if win and k % m == m - 1:
                continue
            bm.faces.new((R[i][k], R[i + 1][k], R[i + 1][(k + 1) % n], R[i][(k + 1) % n]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return me


def smooth(me, deg=35.0):
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(deg))


def sweep(name, secs, mat, coll, mirror=True, cap=True):
    """A tube through closed cross-sections (lists of equal-length point lists), ends capped."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in sec] for sec in secs]; m = len(secs[0])
    for A, B in zip(R[:-1], R[1:]):
        for k in range(m):
            bm.faces.new((A[k], A[(k + 1) % m], B[(k + 1) % m], B[k]))
    if cap:
        bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); smooth(me)
    ob = add_obj(name, me, mat, coll)
    if mirror:
        mirror_mod(ob, merge=False)
    return ob


def side_y(bvh, x, z, y0=-45.0):
    """Body side surface half-breadth at (x, z) (ray along +y), None when the ray misses."""
    loc = bvh.ray_cast(Vector((x, y0, z)), Vector((0, 1, 0)))[0]
    return None if loc is None else loc.y


def arches(bvh, coll, mats):
    """Dark wheelhouse liners (no daylight through the arch) and a 0.7 mm body-colour lip round each opening."""
    for tag, (xc, zc, r) in (('F', P['arch_f']), ('R', P['arch_r'])):
        yo = -HBM(xc) + 0.6; yi = -15.5; R = r + 0.25
        a0 = math.degrees(math.asin(max(-1.0, (7.6 - zc)/R)))     # liner runs down to z 7.6 (no daylight at its ends)
        n = 40; angs = [math.radians(a0 + (180 - 2*a0)*k/n) for k in range(n + 1)]
        yof = [yo]*len(angs)
        if tag == 'R':      # ruling A4: liner ends trimmed to the arch edge, its outer face behind the body skin
            angs = [math.radians(a0 + (180 - 2*a0)*k/160) for k in range(161)]; keep = []
            for a in angs:
                sy = [side_y(bvh, xc + q*math.cos(a), zc + q*math.sin(a)) for q in (R, R + 0.3)]
                if all(v is not None and v < yo + 2.0 for v in sy):
                    keep.append((a, max(yo, max(sy) + 0.15)))
            angs, yof = [a for a, _ in keep], [v for _, v in keep]
        sweep('liner_' + tag, [[(xc + rr*math.cos(a), yy, zc + rr*math.sin(a)) for rr, yy in
                                ((R, yf), (R + 0.3, yf), (R + 0.3, yi), (R, yi))] for a, yf in zip(angs, yof)], mats['tub'], coll)
        wall = [(xc + R*math.cos(a), yi, zc + R*math.sin(a)) for a in angs]
        bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in wall])
        me = bpy.data.meshes.new('liner_wall_' + tag); bm.to_mesh(me); bm.free()
        mirror_mod(add_obj('liner_wall_' + tag, me, mats['tub'], coll), merge=False)
        angs = [math.radians(4 + 172*k/n) for k in range(n + 1)]; Y = {}
        for dr in (0.0, 0.7):       # side half-breadth along the lip, median-filtered (grazing rays jump: saw-tooth)
            prev = -HBM(xc); col = []
            for a in angs:
                y = side_y(bvh, xc + (r + dr)*math.cos(a), zc + (r + dr)*math.sin(a))
                prev = y if y is not None and abs(y + HBM(xc)) < 2.5 else prev; col.append(prev)
            col = np.array(col); Y[dr] = [float(np.median(col[max(0, k - 3):k + 4])) for k in range(len(col))]
            if tag == 'R':  # ruling A4: constant-radius attachment (mid-lip ray, flank ray behind it as the fallback)
                Y[dr] = []
                for a in angs:
                    y = side_y(bvh, xc + (r + 0.35)*math.cos(a), zc + (r + 0.35)*math.sin(a))
                    if y is None or abs(y + HBM(xc)) >= 2.5:
                        y = side_y(bvh, xc + (r + 1.2)*math.cos(a), zc + (r + 1.2)*math.sin(a))
                    Y[dr].append(-HBM(xc) if y is None else y)
        secs = []
        for k, a in enumerate(angs):
            secs.append([(xc + (r + dr)*math.cos(a), Y[dr][k] - 0.4 if dy < 0 else Y[dr][k] + dy, zc + (r + dr)*math.sin(a))
                         for dr, dy in ((0.0, -0.05), (0.7, -0.05), (0.7, 0.45), (0.0, 0.45))])
        sweep('arch_lip_' + tag, secs, mats['body'], coll)


def wheels(coll, mats):
    for tag, x, tr in (('F', AXF, TRACK_F), ('R', AXR, TRACK_R)):
        yc = -tr/2
        me = tyre_mesh('tyre_' + tag)
        for v in me.vertices:
            v.co.x += x; v.co.y += yc; v.co.z = max(v.co.z + WZ, 0.0)
        ob = add_obj('tyre_' + tag, me, mats['tyre'], coll); mirror_mod(ob, merge=False)
        rot = P['wheel_rot'][0 if tag == 'F' else 1]; me = disc_mesh('disc_' + tag, rot=rot)
        for v in me.vertices:
            v.co.x += x; v.co.y += yc - P['disc_y']; v.co.z += WZ
        ob = add_obj('disc_' + tag, me, mats['disc'], coll); mirror_mod(ob, merge=False)
        s = ob.modifiers.new('Solidify', 'SOLIDIFY'); s.thickness = 0.5; s.offset = 1.0
        bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = 0.15; bv.segments = 2; bv.limit_method = 'ANGLE'
        smooth(me)
        # five wheel nuts in dark recesses on the spokes at r 1.75 (photo-side unwrap: rings r 0.45, nut r 0.25)
        for k in range(5):
            a = math.radians(126 + rot + 72*k); cx, cz = x + 1.75*math.cos(a), WZ + 1.75*math.sin(a)
            yh = yc - P['disc_y'] + DISH - 0.5          # hub face (dish, solidified 0.5 outward)
            for nm, rr, y0, y1, mm in (('nut_well', 0.45, yh - 0.06, yh + 0.3, 'tub'), ('nut', 0.25, yh - 0.3, yh, 'disc')):
                secs = [[(cx + rr*math.cos(2*math.pi*j/12), yy, cz + rr*math.sin(2*math.pi*j/12)) for j in range(12)]
                        for yy in (y0, y1)]
                sweep(f'{nm}_{tag}{k}', secs, mats[mm], coll)
        n = 48; ca = [(math.cos(2*math.pi*k/n), math.sin(2*math.pi*k/n)) for k in range(n + 1)]
        sweep('rim_' + tag, [[(x + rr*c, yc + yy, WZ + rr*sn) for rr, yy in
                              ((6.45, -3.05), (7.1, -3.2), (7.1, -P['disc_y'] + 0.2), (6.45, -P['disc_y'] + 0.2))]
                             for c, sn in ca], mats['disc'], coll)        # silver rim lip, disc recessed behind it
        bm = bmesh.new()
        for yy in (yc - 0.2, yc + 0.1):
            ring = [bm.verts.new((x + 6.9*math.cos(2*math.pi*k/n), yy, WZ + 6.9*math.sin(2*math.pi*k/n)))
                    for k in range(n)]
            bm.faces.new(ring)
        me = bpy.data.meshes.new('wheel_back_' + tag); bm.to_mesh(me); bm.free()
        mirror_mod(add_obj('wheel_back_' + tag, me, mats['tub'], coll), merge=False)


def box(name, lo, hi, mat, coll, bevel=0.0, mirror=True):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([(a + b)/2 + c*(b - a) for a, b, c in zip(lo, hi, v.co)])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); ob = add_obj(name, me, mat, coll)
    if bevel:
        bv = ob.modifiers.new('Bevel', 'BEVEL'); bv.width = bevel; bv.segments = 3
    if mirror:
        mirror_mod(ob, merge=False)
    return ob


def tail(bvh, coll, mats):
    """Tail band (photo-rear-right, back-projected onto the shell): dark full-width band z 19.2..27.1 (owner's photo-side lamp return z 19.1..27.1), outer lamps
    divided red / smoked / red wrapping the corner, red strips running inward to a recessed plate pocket."""
    dark, red, smoke = mats['grille'], mats['tail'], mats['smoke']
    wrap = [(73.0, -18.0), (72.2, -21.0), (71.0, -23.6), (69.0, -25.4), (66.4, -26.2)]
    zp0, zp1, yp = 21.6, 26.8, 9.7
    patch('tail_band', bvh, [(73.0, -yp)] + wrap, 19.2, 27.1, 50, 6, 0.04, 0.3, dark, coll)
    patch('tail_band_lo', bvh, [(73.0, 0.0), (73.0, -yp)], 19.2, zp0, 8, 2, 0.04, 0.3, dark, coll)
    patch('tail_band_hi', bvh, [(73.0, 0.0), (73.0, -yp)], zp1, 27.1, 8, 1, 0.04, 0.3, dark, coll)
    # dark 0.3 gaps between tiers and a 0.7 split between the corner lamp and the inner strips (iter 29)
    # tiers 32/37/31 % of the lamp height (photo-rear-right outer lamp, iter 28; was 24/38/38)
    for nm, z0, z1, m in (('top', 24.5, 26.9, red), ('mid', 21.8, 24.5, smoke), ('low', 19.5, 21.8, red)):
        patch('tail_lamp_' + nm, bvh, wrap, z0 + 0.15, z1 - 0.15, 48, 2, 0.14, 0.3, m, coll)
    for nm, z0, z1 in (('top', 24.6, 26.8), ('low', 19.9, 21.4)):
        patch('tail_strip_' + nm, bvh, [(73.0, -10.5), (73.0, -17.3)], z0 + 0.07, z1 - 0.07, 8, 1, 0.12, 0.3, red, coll)
    patch('tail_strip_mid', bvh, [(73.0, -10.5), (73.0, -17.3)], 21.75, 24.35, 8, 1, 0.1, 0.3, smoke, coll)
    # owner's photo-rear-left: a bright horizontal bar across the whole lamp unit between the red top band and the
    # smoked middle, running inward to the plate pocket
    patch('tail_bar', bvh, wrap[::-1][:-1] + [(73.0, -18.0), (73.0, -10.5)], 24.38, 24.62, 48, 1, 0.3, 0.1,
          mats['chrome'], coll)
    # pocket floor (dark, on the flat Boolean floor at x 71.9) and a blank 16 x 3.6 plate standing 0.1 off it
    box('plate_pocket', (71.91, -yp + 0.02, zp0 + 0.02), (71.95, yp - 0.02, zp1 - 0.02), dark, coll, mirror=False)
    box('plate_rear', (71.97, -8.0, 22.4), (72.12, 8.0, 26.0), mats['plate'], coll, mirror=False)
    return box('cut_plate', (71.9, -yp, zp0), (78.0, yp, zp1), mats['grille'], coll, mirror=False)


def cutter(ob, cuts):
    for c in ob.users_collection:
        c.objects.unlink(ob)
    cuts.objects.link(ob); ob.display_type = 'WIRE'; ob.hide_render = True
    return ob


def soften(path, lo, hi, n=48, passes=6):
    """Resample an outline (plan path + bottom/top z) at n arc-length steps and relax it with a 3-tap average
    (ends fixed): the measured polylines have 7-14 points and their kinks rendered as faceted lamp corners under the
    30 deg sharp-shading rule (iter 30 review: octagonal lamp ends)."""
    P = np.array(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, s[-1], n); A = np.c_[[np.interp(t, s, c) for c in (P[:, 0], P[:, 1], lo, hi)]].T
    for _ in range(passes):
        A[1:-1] = 0.25*A[:-2] + 0.5*A[1:-1] + 0.25*A[2:]
    return [tuple(p) for p in A[:, :2]], A[:, 2], A[:, 3]


def lamp_outline(path, zlo, zhi, r_up=2.2, r_lo=0.8, step=0.25):
    """Resample a lamp path at step mm from its inner end; round the inner-upper corner with r_up and the
    inner-lower corner with r_lo (photo-front lamp trace: large upper-inner sweep, nearly square lower corner)."""
    P = np.array(path, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.unique(np.r_[np.arange(0, r_up, step), np.linspace(r_up, s[-1], 12), s[-1] - 0.5])
    pts = np.c_[np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])]
    lo, hi = np.interp(t, s, zlo), np.interp(t, s, zhi)
    for r, sg, z in ((r_lo, 1.0, lo), (r_up, -1.0, hi)):
        zr = np.interp(r, t, z); d = np.clip(r - t, 0, None); k = t < r
        z[k] = zr + sg*(r - np.sqrt(np.clip(r**2 - d[k]**2, 0, None)))
    return [tuple(p) for p in pts], np.minimum(lo, hi - 0.3), hi, t


def face(bvh, coll, cuts, mats):
    """Front from photo-front traces back-projected onto the shell: headlamps (opaque glossy lens, rounded rim,
    large upper-inner sweep) and wraparound indicators in the same lens, recessed grille with two slats, plate, fog lamps and intake recessed in the bumper,
    chrome bumper strip and a dark lower lip."""
    lamp, dark, tub = mats['lamp'], mats['grille'], mats['tub']
    # P1 (three-model look, iter 26): headlamp outline with a large inner-upper sweep R 2.2 and a near-square
    # inner-lower corner R 0.8; an opaque glossy lens 0.1 proud (iter 29: the clear lens over
    # a silver bowl read milky beige; blind reviewers preferred iter 24's white lens); a dark hairline ring 0.3 wide
    # round the whole unit (P0c: a ring, never a full frame under the lens); indicator in the same lens ending
    # in the photo-side "D"
    pth, lo, hi, _ = lamp_outline(HL, ZLO[:len(HL)], ZHI[:len(HL)])
    # indicator: traced points to x -66.6, then the photo-side "D" rear end as an elliptical arc (top corner
    # (-65.2, 21.5), widest x -63.63 at z 19.4, bottom 17.56) instead of three straight segments (iter 30: octagon)
    th = np.radians(np.linspace(90, 8, 10)); ex = -65.2 + 1.57*np.cos(th)
    iy = [float(np.interp(x, [p[0] for p in IND], [p[1] for p in IND])) for x in ex]
    ip, ilo, ihi = soften([(-70.62, -21.15)] + IND[:3] + list(zip(ex, iy)),
                          ZLO[6:10] + list(19.4 - 1.84*np.sin(th)), ZHI[6:10] + list(19.4 + 2.1*np.sin(th)), passes=2)
    g, w = 0.08, 0.3
    for nm, P_, L_, H_ in (('lamp', pth, lo, hi), ('ind', ip, ilo, ihi)):
        patch(nm + '_frame_top', bvh, P_, [z + g for z in H_], [z + w for z in H_], 30, 1, 0.03, 0.05, dark, coll)
        patch(nm + '_frame_low', bvh, P_, [z - w for z in L_], [z - g for z in L_], 30, 1, 0.03, 0.05, dark, coll)
    patch('lamp_frame_in', bvh, [(-72.33, -9.39 - 0.1), (-72.3, -9.8 + g)], lo[0] - w, hi[0] + w, 1, 4, 0.03, 0.05,
          dark, coll)
    patch('headlamp', bvh, pth, lo, hi, 40, 6, 0.1, 0.2, mats['lamp'], coll)
    patch('indicator', bvh, ip, ilo, ihi, 24, 8, 0.1, 0.2, mats['ind'], coll)
    cutter(patch('cut_grille', bvh, [(-72.4, 9.3), (-72.4, -9.3)], 17.15, 19.3, 8, 3, -0.6, 1.4, tub, coll,
                 mirror=False), cuts)
    # stations grille_opening_3d top z 20.06-20.12: the opening's upper 0.65 mm is a dark inlay, not cut (an exact
    # Boolean edge on the curling nose band leaves sliver crossings above z 19.3)
    patch('grille_top', bvh, [(-72.4, 9.3), (-72.4, -9.3)], 19.2, 19.95, 8, 1, 0.03, 0.15, tub, coll, mirror=False)
    patch('grille_floor', bvh, [(-72.4, 9.4), (-72.4, -9.4)], 17.0, 20.2, 8, 3, -0.55, 0.1, tub, coll, mirror=False)
    for z0 in (17.9, 18.9):
        # iter 35: slats stand 0.5 proud of the floor (iter 33 had them level with it, so the grille vanished)
        patch('grille_slat', bvh, [(-72.4, 9.3), (-72.4, -9.3)], z0, z0 + 0.4, 8, 1, -0.3, 0.3, mats['slat'], coll,
              mirror=False)
    for yb in (-4.2, 4.2):          # photo-front: two vertical grille bars either side of the centre
        patch('grille_bar', bvh, [(-72.4, yb + 0.25), (-72.4, yb - 0.25)], 17.2, 19.9, 1, 3, -0.3, 0.3, mats['slat'],
              coll, mirror=False)
    # fog lamps: photo-front corners ray-cast onto the shell (near y 16.1-21.9, z 8.6-11.0; far, grazing, y 13.5-18.8,
    # z 10.8-12.2) -> 1 mm further out and 0.5 mm lower than before
    cutter(patch('cut_fog', bvh, [(-74.1, -14.5), (-73.4, -20.5)], 9.7, 11.5, 6, 2, -0.6, 3.0, tub, coll), cuts)
    patch('foglamp', bvh, [(-74.1, -14.6), (-73.4, -20.4)], 9.8, 11.4, 6, 2, -0.5, 0.15, lamp, coll)
    cutter(patch('cut_intake', bvh, [(-74.8, 12.0), (-74.8, -12.0)], 9.1, 10.6, 10, 2, -0.6, 3.0, tub, coll,
                 mirror=False), cuts)
    patch('intake_floor', bvh, [(-74.8, 12.1), (-74.8, -12.1)], 9.0, 10.7, 10, 2, -1.3, 0.85, tub, coll, mirror=False)
    patch('plate_front', bvh, [(-74.8, 8.6), (-74.8, -8.6)], 11.7, 15.1, 8, 2, 0.12, 0.2, mats['plate'], coll,
          mirror=False)
    wrapf = [(-74.6, 0.0), (-74.4, -16.0), (-73.4, -21.0), (-71.2, -24.6), (-68.0, -26.6), (-62.5, -27.3)]
    # black lower spoiler (separate part): photo-side outline steps back under the bumper face to x -71.3 (y 0) /
    # -68.4 (y -25) and runs back to the arch with its bottom at z 5.5 to 6
    lip = [(-71.3, 0.0, 6.0), (-71.0, -8.0, 5.95), (-70.4, -14.0, 5.9), (-69.5, -19.0, 5.8), (-68.6, -22.4, 5.7),
           (-67.2, -24.6, 5.6), (-64.5, -25.6, 5.55), (-61.0, -25.9, 5.6)]   # corners 1 mm inside the bumper return
    L = resample(np.array(lip), 0.6); secs = []
    for k, (x, y, zb) in enumerate(L):
        t = L[min(k + 1, len(L) - 1), :2] - L[max(k - 1, 0), :2]; t /= np.linalg.norm(t); nx, ny = t[1], -t[0]
        if nx > 0 and abs(ny) < abs(nx):
            nx, ny = -nx, -ny
        if nx*x + ny*y < 0:
            nx, ny = -nx, -ny
        secs.append([(x + nx*a, y + ny*a, z) for a, z in ((0.0, zb), (0.0, 8.6), (-1.6, 8.6), (-1.6, zb))])
    secs = secs[::-1] + [[(x, -y, z) for x, y, z in sec] for sec in secs[1:]]
    sweep('spoiler_front', secs, dark, coll, mirror=False)
    # chrome strip only outboard of the plate (photo-front), top at plate-top height rising to the corners
    # bumper as a separate-looking band (conductor review, packet C): a body-colour skin BT proud of the shell from
    # above the fog lamps to the strip top, ending at the arch, so its top edge reads as a ledge with a shadow line
    fz = [16.5, 16.8, 16.9, 17.0, 16.9, 16.4, 16.0]
    full = [(-59.3, -27.6)] + wrapf[::-1] + [(x, -y) for x, y in wrapf[1:]] + [(-59.3, 27.6)]
    lf = [0.0, 0.0, 0.3, 0.8, BT, BT, BT]        # ledge along wrapf + arch end: the nose face stays at the length limit
    patch('bumper_front_skin', bvh, full, 11.8, fz[::-1] + fz[1:], 80, 4, [0.02 + v - BT for v in lf[::-1] + lf[1:]], BT,
          mats['body'], coll, mirror=False)
    patch('strip_front', bvh, [(-74.6, -9.4)] + wrapf[1:-1] + [(-59.3, -27.6)], [15.0, 15.3, 15.4, 15.5, 15.4, 14.9],
          [15.75, 16.05, 16.15, 16.25, 16.15, 15.65], 26, 2, [0.05 + v for v in [0.0] + lf[1:-2] + [BT]], 0.4, mats['chrome'], coll)


def resample(pts, step):
    pts = np.array(pts, float); seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    t = np.linspace(0, seg[-1], max(2, int(seg[-1]/step) + 1))
    return np.c_[[np.interp(t, seg, pts[:, k]) for k in range(pts.shape[1])]].T


def side_rib(name, bvh, xz, w, d_out, d_in, mat, coll, yfun=None, push=0.0, centre=None, smooth_y=0):
    """Tube along a side path (x, z), w wide in the side plane, from d_out outside to d_in inside the body side
    (horizontal ray), or around the plane yfun(x, z) where the side is open (windows). push moves the path away
    from a centre point (x, z) in the side plane (to sit on the frame round an opening)."""
    Q = resample(xz, 0.5); rows = []
    for k, (x, z) in enumerate(Q):
        t = Q[min(k + 1, len(Q) - 1)] - Q[max(k - 1, 0)]; t /= np.linalg.norm(t); nx, nz = -t[1], t[0]
        if centre is not None:
            if (x - centre[0])*nx + (z - centre[1])*nz < 0:
                nx, nz = -nx, -nz
            x, z = x + push*nx, z + push*nz
        rows.append([x, z, nx, nz, yfun(x, z) if yfun else side_y(bvh, x, z)])
    ok = [r[4] for r in rows if r[4] is not None]; prev = ok[0]; secs = []
    for r in rows:
        r[4] = prev if r[4] is None else r[4]; prev = r[4]
    if smooth_y:        # running median: a ray grazing the arch flare jumps in y (saw-tooth Boolean edge)
        Y = np.array([r[4] for r in rows]); k = smooth_y
        for n, r in enumerate(rows):
            r[4] = float(np.median(Y[max(0, n - k):n + k + 1]))
    for x, z, nx, nz, y in rows:
        secs.append([(x + a*nx*w/2, y + d, z + a*nz*w/2) for a, d in ((-1, -d_out), (1, -d_out), (1, d_in), (-1, d_in))])
    return sweep(name, secs, mat, coll)


def top_shuts(bvh, coll, cuts, mats):
    """Bonnet and boot lid shut lines along the wing / quarter tops (S1 bonnet_edge and boot_deck_edge, smoothed):
    dark 0.4 mm inlay lines laid with vertical rays. Cut as Booleans they empty the mesh (the shell self-overlaps
    under these creases), so they stay inlays until the panels are split."""
    path = [(-66.4, -21.9), (-64.0, -23.4), (-58.0, -24.2), (-48.0, -24.0), (-33.6, -24.0)]
    Q = resample(np.array(path)[:, :2], 0.5); secs = []; Z = []
    for x, y in Q:
        hit = bvh.ray_cast(Vector((x, y, 70.0)), Vector((0, 0, -1)))[0]; Z.append(hit.z if hit else Z[-1])
    Z = np.array(Z)
    for _ in range(3):
        Z[1:-1] = 0.25*Z[:-2] + 0.5*Z[1:-1] + 0.25*Z[2:]
    for k, (x, y) in enumerate(Q):
        t = Q[min(k + 1, len(Q) - 1)] - Q[max(k - 1, 0)]; t /= np.linalg.norm(t); nx, ny = -t[1], t[0]; z = Z[k]
        secs.append([(x + a*nx*0.13, y + a*ny*0.13, z + d) for a, d in ((-1, 0.03), (1, 0.03), (1, -0.25), (-1, -0.25))])
    sweep('shut_bonnet', secs, mats['grille'], coll)
    boot_shut(bvh, coll, mats)


def boot_shut(bvh, coll, mats):
    """Ruling A1: the boot lid shut as one L path per side. Top leg on the deck (vertical rays; a hit counts only on
    the deck host, normal z >= 0.6 and |dz| <= 0.30 from the previous station; misses are reported, not carried),
    a corner vertex on the lid rear-edge fold at |y| 22 (45 deg ray), then the vertical leg projected along x onto
    the rear face down to z 27.25 (above the tail band top 27.143). Proud 0.03, depth 0.12, 0.26 wide."""
    yc = -22.0; xc = lin(22.0, BLE[:, 0], BLE[:, 1])
    Q = resample(np.array([(48.6, -24.4), (54.0, -24.5), (60.0, -24.2), (66.0, -23.4), (xc - 0.6, yc)]), 0.5)
    pts, miss = [], []
    for x, y in Q:
        loc, nrm = bvh.ray_cast(Vector((x, y, 70.0)), Vector((0, 0, -1)))[:2]
        if loc is None or nrm.z < 0.6 or (pts and abs(loc.z - pts[-1][0].z) > 0.30):
            miss.append((round(x, 2), round(y, 2))); continue
        pts.append((loc, nrm))
    top = pts[-1][0]
    c0 = Vector((top.x + 0.6, yc, top.z - 1.2)); d = Vector((1, 0, 1)).normalized()     # inside the corner
    loc, nrm = bvh.ray_cast(c0 + d*4.0, -d)[:2]
    if loc is not None:
        pts.append((loc, nrm))
    else:
        miss.append('corner')
    zc = pts[-1][0].z
    for z in np.arange(zc - 0.4, 27.25 + 0.15, -0.25).tolist() + [27.25]:     # no stub section near the end
        loc, nrm = bvh.ray_cast(Vector((80.0, yc, z)), Vector((-1, 0, 0)))[:2]
        if loc is None or nrm.x < 0.6:
            miss.append(('leg', round(z, 2))); continue
        pts.append((loc, nrm))
    if miss:
        print('boot_shut misses (not carried):', miss)
    P_ = [np.array(p) for p, _ in pts]; secs = []
    for k, (p, n) in enumerate(pts):
        t = P_[min(k + 1, len(P_) - 1)] - P_[max(k - 1, 0)]; t /= np.linalg.norm(t)
        n = np.array(n); b = np.cross(n, t); b /= np.linalg.norm(b)
        secs.append([tuple(P_[k] + a*b*0.13 + dd*n) for a, dd in ((-1, 0.03), (1, 0.03), (1, -0.12), (-1, -0.12))])
    sweep('shut_boot', secs, mats['grille'], coll)


def flank(bvh, coll, cuts, mats):
    """Side detail measured on photo-side: chrome window surround on the DLO, black B-pillar (x 1.5..5.7) and
    rear-door divider with the fixed quarter-light, door shut grooves (cut 0.5 mm into the shell), handles and
    the side repeater."""
    D = poly('dlo')
    zb = lambda x: float(np.interp(x, [-29.6, 4.0, 26.0, 39.2], [27.7, 28.7, 29.7, 33.3]))
    ybelt = lambda x: float(np.interp(x, [-29.6, 4.0, 26.0, 39.2], [-25.9, -24.6, -24.5, -22.9]))
    ytop = -18.0; ztop = 42.6
    yplane = lambda x, z: ybelt(x) + (ytop - ybelt(x))*float(np.clip((z - zb(x))/(ztop - zb(x)), 0, 1))
    cen = (D[:, 0].mean(), D[:, 2].mean())
    frame = lambda x, z: min(side_y(bvh, x, z) or 0.0, yplane(x, z) - 0.3)
    side_rib('dlo_chrome', bvh, D[:, [0, 2]], 0.6, 0.12, 0.2, mats['chrome'], coll, yfun=frame, push=0.35, centre=cen)
    side_rib('b_pillar', bvh, [(3.6, zb(3.6) - 0.2), (3.6, 42.8)], 4.2, 0.15, 0.6, mats['trim'], coll, yfun=yplane)
    side_rib('divider', bvh, [(23.6, 42.6), (28.7, zb(28.7) - 0.5)], 1.2, 0.2, 0.6, mats['trim'], coll, yfun=yplane)
    # black rear-door frame panel between the door glass (divider) and the fixed quarter-light: photo-side px
    # (2300,725)-(2505,975) back-projected through the registered camera -> x 23.9 at the top, 34.5 at the belt;
    # the quarter-light glass is then ~6 mm at its base, not ~13 (iter 32 review: quarter-light oversized)
    A0, A1, B0, B1 = np.array([(23.6, 42.6), (28.7, zb(28.7) - 0.5), (24.1, 42.5), (34.5, zb(34.5) - 0.5)])
    secs = []
    for t in np.linspace(0, 1, 16):
        a_, b_ = A0 + (A1 - A0)*t, B0 + (B1 - B0)*t
        secs.append([(q[0], yplane(*q) + dy, q[1]) for q, dy in ((a_, -0.15), (b_, -0.15), (b_, 0.6), (a_, 0.6))])
    sweep('quarter_panel', secs, mats['trim'], coll)
    shuts = dict(front=[(-32.1, 28.6), (-32.1, 9.6)], mid=[(3.2, 28.9), (3.2, 18.1), (3.5, 9.6)],
                 rear=[(34.6, 30.4), (35.6, 28.1), (35.9, 26.6), (35.8, 23.6), (35.8, 21.6)])   # the door bottoms sit on the sill crease (a groove there empties the Boolean)
    for k, path in shuts.items():
        cutter(side_rib('cut_shut_' + k, bvh, path, 0.4, 1.0, 0.5, mats['tub'], coll), cuts)
    # rear door edge round the arch: a dark inlay (as a Boolean it tore a saw-tooth edge into the arch flare)
    # ruling A4: the dogleg runs concentric with the rear arch lip (lip outer edge r + 0.7, inlay 0.3 wide, 0.05 clear),
    # from the rear door shut at x 35.8 round to z 9.6 (photo-side dogleg trace within 0.5 mm)
    xa, za, ra = P['arch_r']; rho = ra + 0.7 + 0.05 + 0.15
    a1 = math.degrees(math.atan2(math.sqrt(rho**2 - (35.8 - xa)**2), 35.8 - xa)); a2 = 180 + math.degrees(math.asin((za - 9.6)/rho))
    arc = [(xa + rho*math.cos(math.radians(a)), za + rho*math.sin(math.radians(a))) for a in np.linspace(a1, a2, 40)]
    side_rib('shut_arch', bvh, [(35.8, 22.3)] + arc, 0.3, 0.03, 0.3, mats['grille'], coll, smooth_y=4)
    for k, (x0, x1, z0, z1) in dict(front=(-5.3, -1.0, 23.3, 25.0), rear=(27.3, 31.5, 24.1, 25.8)).items():
        patch('handle_' + k, bvh, [(x0, -28.0), (x1, -28.0)], z0, z1, 4, 2, 0.05, 0.35, mats['grille'], coll)
    patch('repeater', bvh, [(-39.6, -28.0), (-38.2, -28.0)], 20.6, 21.5, 2, 1, 0.05, 0.25, mats['rep'], coll)


def mirror_head(bvh, coll, mats):
    """Door mirror from photo-side (head x -28.3..-19.2, z 28.0..32.2, top rising rearward, rounded nose) and
    photo-front, seated on a black sail base 6.0 x 2.6 (x -28.6..-22.6, z 26.0..28.6, 0.8 thick) laid on the door
    frame; the head's inner section sinks 0.3 into the base (P0d)."""
    base = patch('sail_base', bvh, [(-28.6, -28.0), (-22.6, -28.0)], 26.0, 28.6, 6, 3, 0.0, 0.8, mats['trim'], coll)
    yb = min(side_y(bvh, x, 27.0) for x in (-28.0, -25.6, -23.2)) - 0.8        # base outer face
    k = 9.1/8.3
    prof = [(-28.3 + (x + 28.3)*k, z + 0.1) for x, z in      # bottom on the belt chrome top (photo-side crop)
            [(-28.3, 29.6), (-27.9, 28.7), (-27.0, 28.4), (-21.0, 28.4), (-20.1, 28.8), (-20.0, 31.0), (-20.4, 32.3),
             (-21.4, 32.6), (-25.0, 32.2), (-27.3, 31.3), (-28.1, 30.5)]]
    yr, yt = yb + 0.45, -30.4        # root mid-base so it sinks >= 0.3 into the base; tip where photo-front puts it (iter 21)
    Y = lambda t: yr + (yt - yr)*t
    secs = []
    for t, sc, ax, az in ((0.0, 0.3, -25.6, 25.6), (0.21, 0.7, -26.0, 28.5), (0.4, 1.0, 0, 0), (0.79, 1.0, 0, 0),
                          (1.0, 0.8, -23.6, 30.1)):
        secs.append([(ax + (x - ax)*sc if sc != 1 else x, Y(t), az + (z - az)*sc if sc != 1 else z) for x, z in prof])
    m = sweep('mirror', secs, mats['body'], coll); m.modifiers.new('Subsurf', 'SUBSURF').levels = 2
    m.modifiers['Subsurf'].render_levels = 2
    glass = [[(-19.35, y, z) for y, z in ((Y(0.42), 28.5), (Y(0.42), 31.7), (Y(0.79), 31.7), (Y(0.79), 28.5))]]
    glass.append([(-19.15, y, z) for _, y, z in glass[0]])
    sweep('mirror_glass', glass, mats['grille'], coll)
    return base


def wipers(bvh, coll, mats):
    """Two black wiper arms parked along the windscreen base (photo-front: blades from the centre to near each
    A-pillar), resting on the lower screen frame."""
    def edge(y):
        prev = None
        for x in np.arange(-37.0, -24.0, 0.1):
            h = bvh.ray_cast(Vector((x, y, 70.0)), Vector((0, 0, -1)))[0]
            if h is None or (prev is not None and h.z < prev[1] - 2.0):
                return prev
            prev = (x, h.z)
        return prev
    for name, y0, y1 in (('wiper_l', -2.0, -21.0), ('wiper_r', 16.0, -1.0)):
        secs = []
        for y in np.linspace(y0, y1, 12):
            x, z = edge(y); x, z = x + 0.7, z + 0.15
            secs.append([(x - 0.45, y, z), (x + 0.45, y, z + 0.2), (x + 0.45, y, z + 0.85), (x - 0.45, y, z + 0.65)])
        sweep(name, secs, mats['grille'], coll, mirror=False)


def blockouts(body, coll, cuts, mats):
    bvh = surface(body)
    lamp, dark = mats['lamp'], mats['grille']
    face(bvh, coll, cuts, mats)
    flank(bvh, coll, cuts, mats)
    wipers(bvh, coll, mats)
    # rubbing strips: doors and rear bumper (photo-side traces)
    patch('strip_side', bvh, [(-38.9, -28.0), (27.8, -28.0)], [14.6, 15.2], [15.7, 16.3], 30, 2, 0.05, 0.45,
          dark, coll)
    lr = [BT, BT, 0.45, 0.0, 0.0]          # ledge along the rear strip path: the tail face stays at the length limit
    rp = [(49.3, -27.6), (69.0, -27.2), (72.5, -24.0), (74.5, -18.0)]
    patch('bumper_rear_skin', bvh, rp + [(x, -y) for x, y in rp[::-1]], [10.6, 11.6, 11.8, 11.9] * 1 + [11.9, 11.8, 11.6, 10.6],
          [17.3, 17.6, 17.7, 17.7, 17.7, 17.7, 17.6, 17.3], 80, 4, [0.02 + v - BT for v in lr[:4] + lr[3::-1]], BT,
          mats['body'], coll, mirror=False)
    patch('strip_rear', bvh, [(49.3, -27.6), (69.0, -27.2), (72.5, -24.0), (74.5, -18.0), (74.5, 0.0)],
          [16.0, 16.4, 16.5, 16.5, 16.5], [17.1, 17.4, 17.5, 17.5, 17.5], 26, 2, [0.05 + v for v in lr], 0.45, dark, coll)
    patch('strip_side_chrome', bvh, [(-38.9, -28.0), (27.8, -28.0)], [15.4, 16.0], [15.75, 16.35], 30, 1, 0.5, 0.08,
          mats['chrome'], coll)
    patch('strip_rear_chrome', bvh, [(49.3, -27.6), (69.0, -27.2), (72.5, -24.0), (74.5, -18.0), (74.5, 0.0)],
          [16.75, 17.05, 17.15, 17.15, 17.15], [17.1, 17.4, 17.5, 17.5, 17.5], 26, 1, [0.5 + v for v in lr], 0.08, mats['chrome'], coll)
    top_shuts(bvh, coll, cuts, mats)
    cutter(tail(bvh, coll, mats), cuts)
    arches(bvh, coll, mats)
    # boot spoiler (trim sheet): photo-rear-left shows a soft kick-up formed in the lid edge, not a wedge; it fades
    # out round the lid corners
    secs = []
    for k in range(15):
        yy = -22.0*k/14; xe = lin(-yy, BLE[:, 0], BLE[:, 1])
        ze = lin(-yy, BLE[:, 0], BLE[:, 2])
        hit = bvh.ray_cast(Vector((xe + 10.0, yy, ze - 0.6)), Vector((-1, 0, 0)))[0]
        xf = hit.x if hit else xe                       # lid face: the spoiler's rear face is flush with it
        h = 0.45*float(np.clip((22.0 + yy)/6.0, 0.15, 1.0))
        dz = lambda x: bvh.ray_cast(Vector((x, yy, 60.0)), Vector((0, 0, -1)))[0].z
        z1, z2 = dz(xf - 0.4), dz(xf - 2.6)
        secs.append([(xf - 2.6, yy, z2 - 0.25), (xf - 0.03, yy, ze - 0.6), (xf - 0.03, yy, z1 + h),
                     (xf - 0.5, yy, z1 + h), (xf - 1.4, yy, z1 + 0.6*h + 0.5*(z2 - z1)), (xf - 2.6, yy, z2 + 0.02)])
    secs = secs[::-1]
    sweep('spoiler', secs, mats['body'], coll)
    mirror_head(bvh, coll, mats)
    # owner's photo-side: a chrome tip 2.6 mm across, centre z 9.8, ending at x 71.4 under the bumper
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1.3, depth=5.5, location=(68.65, -16.0, 9.8),
                                        rotation=(0, math.pi/2, 0))
    e = bpy.context.active_object; e.name = 'exhaust'
    for c in e.users_collection:
        c.objects.unlink(e)
    coll.objects.link(e); e.data.materials.append(mats['exhaust'])
