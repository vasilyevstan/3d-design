"""Lid roll and rear corner (REVIEW.md Step 190): the boot lid's outer band rolls flush and convex into the quarter, the
lid's front stays on the Step 189 crest, and each rear corner rolls down onto the straight hip line. Runs last, after
tailwarp.py.

    Blender -b IN.blend --python-exit-code 1 -P scripts/lidroll.py -- OUT.blend [ctl_none]

Numbers in agents/ref/lidroll.json. Finished coordinates throughout; q is the quintic and s3 the cubic smoothstep.
1. Lid band: the skin-only top (body + boot_skin) is ray-cast on a 0.25 mm grid (x 46-71, |y| <= 27). Per x and side the
   target section is a cubic Hermite in |y| from the lid's own height and 1 mm slope at |y| ya (10) to an end at |y| yc
   (24), then a line outboard. The ruled roll ends at Step 189's skin less e (0.15) with slope -0.275. Ahead of that, the
   end height and slope are solved so the section keeps the lid's own height at |y| ym (19), and the two blend by
   s3(51, 64, x), so the band never climbs behind the front shut line. A smooth minimum (k 0.05) joins the skin, the
   shut-line dip is filled over |y| 19-23 and the band is raised inboard of 19. Just ahead of the rear edge a smooth
   maximum (width 0.20) keeps the band no more than 0.10 mm under the lid's own top, fading in over x 68-69 (cl), so
   the edge's 25-65 degree arc stays >= 0.30 mm in every lane. A smooth minimum (k 0.10) against the
   Step 189 front crest (x 50-50.5, cubic-smoothed) caps the whole width, fading over |y| 25.0-25.8. Weight
   q(x0, x0 + 2.5) (1 - q(68.0, 69.5)) in x, x0 going from 52.5 inboard of |y| 16.5 to 50.5 outboard of 18.5 (s3), so
   nothing under the rear window's surround moves, and 1 - q(25, 26) in |y|. Every vertex within 0.6-1.2 mm under the top moves
   vertically by the weighted change (the same depth fade for every object, so neighbouring parts do not cross); custom
   shading normals turn with the slope change.
2. Rear corner: aft of x 67.7-68.5 (C1) and above z 27.6-29.2 (C1, so the lamp tops stay) the corner drops by
   0.95 s3(23.0, 24.5, |y|) (1 - s3(24.6, 26.0, |y|)) mm onto the straight hip line from the lid corner to the lamp's
   outer top corner; normals follow the full Jacobian.
3. Forward hold: the 20 body vertices (x 46.8-47.7) that bootskin.py's sink leaves off Step 189 are set back to Step 189.
Variant ctl_none is the no-op control.
"""
import bpy, sys, json, numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
A = sys.argv[sys.argv.index('--') + 1:]; OUT = A[0]; VAR = A[1] if len(A) > 1 else 'a'
REF = json.loads((Path(__file__).resolve().parent.parents[0] / 'agents' / 'ref' / 'lidroll.json').read_text())
O = REF['opts']
if VAR == 'ctl_none':
    bpy.ops.wm.save_as_mainfile(filepath=OUT); print('LIDROLL off'); sys.exit(0)
q = lambda a, b, v: (lambda t: t * t * t * (t * (6 * t - 15) + 10))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))
s3 = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(v, float) - a) / (b - a), 0, 1))
arr = lambda a: np.array([np.nan if v is None else v for v in a], float)
dg = bpy.context.evaluated_depsgraph_get()
V, T = [], []; off = 0
for n in ('body', 'boot_skin'):
    o = bpy.data.objects[n]; ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]
    tr = np.empty(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get('vertices', tr); tr = tr.reshape(-1, 3)
    box = (co[:, 0] > 45) & (co[:, 0] < 72.5) & (np.abs(co[:, 1]) < 28.5) & (co[:, 2] > 27.0)
    tr = tr[box[tr].all(1)]; V.append(co); T.append(tr + off); off += len(co); ev.to_mesh_clear()
V = np.vstack(V); T = np.vstack(T); bvh = BVHTree.FromPolygons(V.tolist(), T.tolist())
xs = np.arange(46.0, 71.01, 0.25); ys = np.arange(-27.0, 27.01, 0.25); H = np.full((len(xs), len(ys)), np.nan)
for i, x in enumerate(xs):
    for j, y in enumerate(ys):
        h = bvh.ray_cast((x, y, 60.0), (0, 0, -1))
        if h[0] is not None and h[0].z > 27.0: H[i, j] = h[0].z
sx = arr(REF['s189_x']); Z24 = {1: arr(REF['s189_zp24']), -1: arr(REF['s189_zm24'])}; cys = arr(REF['cap']['y']); cz = arr(REF['cap']['z'])
def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
ya, yc, ym, e, s1r, k, kc, bw1, mv, xqy = O['ya'], O['yc'], O['ym'], O['e'], O['s1'], O['k'], O['kc'], O['bw1'], O['mv'], O['xqy']
m = q(*O['xq'], xs) * (1 - q(*O['xa'], xs)); D = np.zeros_like(H)
for i, x in enumerate(xs):
    if m[i] <= 0: continue
    v = s3(*mv, x)
    for sg in (1, -1):
        jj = np.nonzero(sg * ys >= 0)[0]; aa = sg * ys[jj]; o_ = np.argsort(aa); zr = H[i, jj]; ok = ~np.isnan(zr)
        if ok.sum() < 20: continue
        f = lambda y: float(np.interp(y, aa[o_][ok[o_]], zr[o_][ok[o_]]))
        z0 = f(ya); s0 = f(ya + 0.5) - f(ya - 0.5); Lh = yc - ya
        z1r = (float(Z24[sg][np.argmin(np.abs(sx - x))]) if sx[0] <= x <= sx[-1] else f(yc)) - e
        z1b = f(yc); tm = (ym - ya) / Lh; H00, H10, H01, H11 = 2*tm**3-3*tm**2+1, tm**3-2*tm**2+tm, -2*tm**3+3*tm**2, tm**3-tm**2
        s1b = (f(ym) - (H00 * z0 + H10 * Lh * s0 + H01 * z1b)) / (H11 * Lh)
        z1 = z1b + v * (z1r - z1b); s1 = s1b + v * (s1r - s1b)
        t = np.clip((aa - ya) / Lh, 0, 1)
        herm = (2*t**3-3*t**2+1)*z0 + (t**3-2*t**2+t)*Lh*s0 + (-2*t**3+3*t**2)*z1 + (t**3-t**2)*Lh*s1
        prof = np.where(aa <= yc, herm, z1 + s1 * (aa - yc)); zz = np.where(ok, zr, prof)
        new = np.where(aa < ya, zz, smin(prof, zz, k)); new = np.where((aa >= 19) & (aa <= 23) & (zz < prof), prof, new)
        new = np.where(aa <= 19.0, np.maximum(new, np.minimum(prof, zz + 1)), new)
        cl = O['cl']; lo = zz - e - cl[1] - 0.6 * (1 - q(cl[2], cl[3], x)); hc = np.clip(0.5 + 0.5 * (new - lo) / cl[0], 0, 1)
        new = np.where(aa >= ya, lo * (1 - hc) + new * hc + cl[0] * hc * (1 - hc), new)
        bw = np.clip((bw1 - aa) / 0.8, 0, 1); new = new + bw * (smin(new, np.interp(sg * aa, cys, cz), kc) - new)
        st = xqy[1] + (xqy[0] - xqy[1]) * (1 - s3(xqy[3], xqy[4], aa))   # x where the weight starts: later under the rear window's surround
        w = q(st, st + xqy[2], x) * (1 - q(*O['xa'], x)) * (1 - q(25.0, 26.0, aa)); D[i, jj] = np.where(ok, (new - zz) * w, 0.0)
Dx = np.gradient(D, xs, axis=0); Dy = np.gradient(D, ys, axis=1); Hn = np.nan_to_num(H, nan=-99.0)
def bil(G, x, y):
    fx = np.clip((x - xs[0]) / 0.25, 0, len(xs) - 1.001); fy = np.clip((y - ys[0]) / 0.25, 0, len(ys) - 1.001)
    i0 = fx.astype(int); j0 = fy.astype(int); u = fx - i0; v = fy - j0
    return G[i0, j0] * (1 - u) * (1 - v) + G[i0 + 1, j0] * u * (1 - v) + G[i0, j0 + 1] * (1 - u) * v + G[i0 + 1, j0 + 1] * u * v
rep = {'D_max': float(D.max()), 'D_min': float(D.min()), 'objects': {}}
for o in bpy.data.objects:
    if o.type != 'MESH' or len(o.data.vertices) == 0: continue
    me = o.data; nv = len(me.vertices); co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); P = co @ M[:3, :3].T + M[:3, 3]
    zone = (P[:, 0] > xs[0]) & (P[:, 0] < xs[-1]) & (np.abs(P[:, 1]) < 26.9)
    if not zone.any(): continue
    Pz = P[zone]; dv = bil(D, Pz[:, 0], Pz[:, 1]); ht = bil(Hn, Pz[:, 0], Pz[:, 1])
    wz = np.where(ht > 0, 1 - s3(O['zgate'][0], O['zgate'][1], ht - Pz[:, 2]), 0.0); dz = dv * wz
    if np.abs(dz).max() < 1e-7: continue
    cust = me.has_custom_normals
    if cust:
        cn = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
        lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    P2 = P.copy(); P2[zone, 2] += dz
    Mi = np.linalg.inv(M); me.vertices.foreach_set('co', (P2 @ Mi[:3, :3].T + Mi[:3, 3]).ravel())
    if cust:   # n' = normalize(n - n_z (dD/dx, dD/dy, 0)) in world space, per corner
        gx = np.zeros(nv); gy = np.zeros(nv); idx = np.nonzero(zone)[0]
        gx[idx] = bil(Dx, Pz[:, 0], Pz[:, 1]) * wz; gy[idx] = bil(Dy, Pz[:, 0], Pz[:, 1]) * wz
        R3 = M[:3, :3]; nw = cn @ R3.T; nw /= np.maximum(np.linalg.norm(nw, axis=1), 1e-12)[:, None]
        nw[:, 0] -= nw[:, 2] * gx[lv]; nw[:, 1] -= nw[:, 2] * gy[lv]
        nl = nw @ np.linalg.inv(R3).T; nl /= np.maximum(np.linalg.norm(nl, axis=1), 1e-12)[:, None]
        me.normals_split_custom_set(nl.tolist())
    me.update()
    rep['objects'][o.name] = dict(moved=int((np.abs(dz) > 1e-6).sum()), dz_max=round(float(dz.max()), 4), dz_min=round(float(dz.min()), 4))
cr = O['corner']; A0 = cr['A']; yy = cr['y']; xx = cr['x']; zz_ = cr['z']; rep['corner'] = {}
ds3 = lambda a, b, v: (lambda t: 6 * t * (1 - t) / (b - a))(np.clip((v - a) / (b - a), 0, 1))
for o in bpy.data.objects:
    if o.type != 'MESH' or len(o.data.vertices) == 0: continue
    me = o.data; nv = len(me.vertices); co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(o.matrix_world); P = co @ M[:3, :3].T + M[:3, 3]; ay_ = np.abs(P[:, 1])
    zone = (P[:, 0] > xx[0]) & (ay_ > yy[0]) & (ay_ < yy[3]) & (P[:, 2] > zz_[0])
    if not zone.any(): continue
    Pz = P[zone]; a_ = np.abs(Pz[:, 1]); ya_ = A0 * s3(yy[0], yy[1], a_) * (1 - s3(yy[2], yy[3], a_)); wx_ = s3(xx[0], xx[1], Pz[:, 0]); wz_ = s3(zz_[0], zz_[1], Pz[:, 2])
    dz = -ya_ * wx_ * wz_
    if np.abs(dz).max() < 1e-7: continue
    dA = A0 * (ds3(yy[0], yy[1], a_) * (1 - s3(yy[2], yy[3], a_)) - s3(yy[0], yy[1], a_) * ds3(yy[2], yy[3], a_)) * np.sign(Pz[:, 1])
    gx_ = -ya_ * ds3(xx[0], xx[1], Pz[:, 0]) * wz_; gy_ = -dA * wx_ * wz_; gz_ = -ya_ * wx_ * ds3(zz_[0], zz_[1], Pz[:, 2])
    cust = me.has_custom_normals
    if cust:
        cn = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3)
        lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    P2 = P.copy(); P2[zone, 2] += dz; Mi = np.linalg.inv(M); me.vertices.foreach_set('co', (P2 @ Mi[:3, :3].T + Mi[:3, 3]).ravel())
    if cust:   # n' = J^-T n for z' = z + d(x, y, z): (nx(1+dz) - nz dx, ny(1+dz) - nz dy, nz)
        GX = np.zeros(nv); GY = np.zeros(nv); GZ = np.zeros(nv); idx = np.nonzero(zone)[0]; GX[idx] = gx_; GY[idx] = gy_; GZ[idx] = gz_
        R3 = M[:3, :3]; nw = cn @ R3.T; nw /= np.maximum(np.linalg.norm(nw, axis=1), 1e-12)[:, None]
        g1 = 1 + GZ[lv]; nw = np.stack([nw[:, 0] * g1 - nw[:, 2] * GX[lv], nw[:, 1] * g1 - nw[:, 2] * GY[lv], nw[:, 2]], 1)
        nl = nw @ np.linalg.inv(R3).T; nl /= np.maximum(np.linalg.norm(nl, axis=1), 1e-12)[:, None]; me.normals_split_custom_set(nl.tolist())
    me.update(); rep['corner'][o.name] = dict(moved=int((np.abs(dz) > 1e-6).sum()), dz_min=round(float(dz.min()), 4), min_1pdz=round(float((1 + gz_).min()), 3))
o = bpy.data.objects['body']; me = o.data; nv = len(me.vertices); cb = REF['copyback']; ix = np.array(cb['index'], np.int64); vb = np.array(cb['co'])
co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); M = np.array(o.matrix_world); Mi = np.linalg.inv(M)
cur = co[ix] @ M[:3, :3].T + M[:3, 3]; rep['copyback_n'] = int((np.abs(cur - vb).max(1) > 1e-7).sum()); rep['copyback_max'] = float(np.abs(cur - vb).max())
co[ix] = vb @ Mi[:3, :3].T + Mi[:3, 3]; me.vertices.foreach_set('co', co.ravel()); me.update()
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print('LIDROLL', json.dumps(rep), flush=True)
