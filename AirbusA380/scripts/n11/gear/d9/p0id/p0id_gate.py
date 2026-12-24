"""G-P0-ID (N11 C05-WSKIN-8(d)): every bogie/leg mesh on kit-b16 P0 must equal its shipped d9 part.

Rigid registration (name match, volume check, coarse rotation search + trimmed ICP + surface refine), then
max vertex-to-surface distance both ways <= 1e-4 mm per part. Secondary column: the same P0 mesh against the
kit-b16 G1A extraction of the d9 part. Controls: positive (d9 part vs a float32 rigid copy of itself must PASS)
and negative (one vertex / a 1 mm patch shifted 0.05 mm, re-registered; whole part shifted 0.05 after
registration) must FAIL.
"""
import glob
import hashlib
import json
import os
import sys
import time

import numpy as np
import trimesh
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

RR = '/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012'
KIT = RR + '/n11/air/a3/stl-b16'
D9 = RR + '/n11/gear/d9/prod/stl'
OUT = RR + '/n11/gear/p0id'
TOL = 1e-4
SHIFT = 0.05
SLOT = {'1': 'white', '2': 'charcoal', '3': 'alloy'}
rng = np.random.default_rng(11)


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def load(p):
    return trimesh.load(p, process=True, force='mesh')


def kabsch(A, B):
    ca, cb = A.mean(0), B.mean(0)
    H = (A - ca).T @ (B - cb)
    U, _, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    return R, cb - R @ ca


def cube_rots():
    out = []
    for q in Rotation.create_group('O'):
        out.append(q.as_matrix())
    return out


CUBE = cube_rots()


def register(src, dst):
    """Rigid transform (R, t) taking src into dst's frame."""
    S, D = src.vertices, dst.vertices
    tree = cKDTree(D)
    cs, cd = src.centroid, dst.centroid
    sub = S[rng.choice(len(S), min(1500, len(S)), replace=False)]
    cands = []
    for C in CUBE:
        for a in np.radians(np.arange(0, 360, 10)):
            ca, sa = np.cos(a), np.sin(a)
            Rz = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1.0]])
            R = Rz @ C
            t = cd - R @ cs
            d, _ = tree.query(sub @ R.T + t)
            cands.append((np.median(d), R, t))
    cands.sort(key=lambda c: c[0])
    # also try the identity and bbox-centre alignment (the P0 plate frame may equal the d9 print frame)
    for R0, t0 in ((np.eye(3), np.zeros(3)), (np.eye(3), dst.bounds.mean(0) - src.bounds.mean(0))):
        d, _ = tree.query(sub @ R0.T + t0)
        cands.insert(0, (np.median(d), R0, t0))
    cands.sort(key=lambda c: c[0])
    best = None
    for _, R0, t0 in cands[:6]:
      for trim90 in (False, True):
        R, t = R0, t0
        for it in range(80 if trim90 else 0):
            X = S @ R.T + t
            d, idx = tree.query(X)
            k = d <= max(np.quantile(d, 0.9), 1e-9)
            R2, t2 = kabsch(S[k], D[idx[k]])
            done = np.abs(R2 - R).max() < 1e-12 and np.abs(t2 - t).max() < 1e-10
            R, t = R2, t2
            if done:
                break
        # robust re-fit: only correspondences within 3x the median residual (a changed region, even >10 % of the
        # part, cannot pull the fit; identical vertices converge to the exact pose)
        for it in range(60):
            d, idx = tree.query(S @ R.T + t)
            k = d <= max(3 * np.median(d), 1e-6)
            R2, t2 = kabsch(S[k], D[idx[k]])
            done = np.abs(R2 - R).max() < 1e-12 and np.abs(t2 - t).max() < 1e-10
            R, t = R2, t2
            if done:
                break
        d, _ = tree.query(S @ R.T + t)
        score = (round(float(np.median(d)), 9), float(np.quantile(d, 0.9)))
        if best is None or score < best[0]:
            best = (score, R, t)
    _, R, t = best
    # surface refine (handles different tessellation): Kabsch onto closest surface points, same robust trim
    regs = S[rng.choice(len(S), min(6000, len(S)), replace=False)]
    for it in range(6):
        X = regs @ R.T + t
        cp, d, _ = trimesh.proximity.closest_point(dst, X)
        k = d <= max(3 * np.median(d), 1e-6)
        dR, dt = kabsch(X[k], cp[k])
        R, t = dR @ R, dR @ t + dt
        if np.abs(dt).max() < 1e-9 and np.abs(dR - np.eye(3)).max() < 1e-12:
            break
    return R, t


def v2s(P, mesh, tree=None):
    """Distance of points P to the surface of mesh (exact where it matters, vertex bound elsewhere)."""
    tree = tree or cKDTree(mesh.vertices)
    dv, _ = tree.query(P)
    out = dv.copy()
    need = dv > TOL / 10
    if need.any():
        _, d, _ = trimesh.proximity.closest_point(mesh, P[need])
        out[need] = np.minimum(d, dv[need])
    return out


def clusters(P, d, top=4):
    bad = np.where(d > TOL)[0]
    if len(bad) == 0:
        return []
    Q = P[bad]
    parent = np.arange(len(Q))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, j in cKDTree(Q).query_pairs(1.0):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj
    roots = np.array([find(i) for i in range(len(Q))])
    out = []
    for r in np.unique(roots):
        m = roots == r
        dd = d[bad][m]
        q = Q[m]
        out.append(dict(n=int(m.sum()), dmax=float(dd.max()), at=q[dd.argmax()].round(3).tolist(),
                        lo=q.min(0).round(2).tolist(), hi=q.max(0).round(2).tolist()))
    out.sort(key=lambda c: -c['dmax'])
    return out[:top]


def gate_pair(src, dst, post=None):
    """Register src into dst, optionally perturb after registration, return two-way max v2s and details."""
    R, t = register(src, dst)
    A = src.vertices @ R.T + t
    if post is not None:
        A = post(A)
    srcA = trimesh.Trimesh(A, src.faces, process=False)
    d_ab = v2s(A, dst)
    d_ba = v2s(dst.vertices, srcA)
    return dict(R=R, t=t, d_ab=d_ab, d_ba=d_ba, A=A, mx=float(max(d_ab.max(), d_ba.max())),
                cl_ab=clusters(A, d_ab), cl_ba=clusters(dst.vertices, d_ba))


def feat(c):
    zlo, zhi = c['lo'][2], c['hi'][2]
    if zlo >= 2.6 and zhi <= 3.3:
        return 'M2 brake-disc band (print Z 2.65-3.25)'
    if zlo >= -0.05 and zhi <= 0.7:
        return 'G1v2 wheel outer face (print Z 0-0.66)'
    return 'other'


def fmt_cl(cls):
    return '; '.join(f"[{feat(c)}] n{c['n']} max {c['dmax']:.4f} at {c['at']} box {c['lo']}..{c['hi']}" for c in cls)


def main():
    t0 = time.time()
    lines, res = [], {}
    p0s = sorted(glob.glob(KIT + '/P0-*.stl'))
    for p in p0s:
        stem = os.path.basename(p)[3:-4]           # e.g. BR-bogie-A-2
        name, slot = stem.rsplit('-', 1)
        d9p = f'{D9}/{name}__{SLOT[slot]}.stl'
        kitp = f'{KIT}/{stem}.stl'
        src, dst, kit = load(p), load(d9p), load(kitp)
        g = gate_pair(src, dst)
        gk = gate_pair(src, kit)
        ang = np.degrees(np.arccos(np.clip((np.trace(g['R']) - 1) / 2, -1, 1)))
        dv = (src.volume - dst.volume) / dst.volume * 100
        ok = g['mx'] <= TOL
        okk = gk['mx'] <= TOL
        line = (f"GATE G-P0-ID {stem} {'PASS' if ok else 'FAIL'} max v2s {g['mx']:.6f} mm "
                f"(P0->d9 {g['d_ab'].max():.6f}, d9->P0 {g['d_ba'].max():.6f}; tol {TOL:g}) vs d9/prod {os.path.basename(d9p)}; "
                f"V {src.volume:.3f}/{dst.volume:.3f} mm3 ({dv:+.3f}%), tris {len(src.faces)}/{len(dst.faces)}, "
                f"reg rot {ang:.2f} deg t {np.round(g['t'], 3).tolist()} | vs kit-b16 G1A {stem}.stl "
                f"{'PASS' if okk else 'FAIL'} {gk['mx']:.6f}")
        lines.append(line)
        if not ok:
            lines.append(f"  where P0->d9 (d9 print frame): {fmt_cl(g['cl_ab'])}")
            lines.append(f"  where d9->P0 (d9 print frame): {fmt_cl(g['cl_ba'])}")
        print(lines[-1] if ok else '\n'.join(lines[-3:]), flush=True)
        res[stem] = dict(p0=p, p0_sha=sha(p), d9=d9p, d9_sha=sha(d9p), kit=kitp, pass_=bool(ok), max=g['mx'],
                         ab=float(g['d_ab'].max()), ba=float(g['d_ba'].max()), kit_pass=bool(okk), kit_max=gk['mx'],
                         vol_p0=float(src.volume), vol_d9=float(dst.volume), R=g['R'].tolist(), t=g['t'].tolist(),
                         cl_ab=g['cl_ab'], cl_ba=g['cl_ba'], cl_kit_ab=gk['cl_ab'], cl_kit_ba=gk['cl_ba'])
    npass = sum(r['pass_'] for r in res.values())
    overall = 'PASS' if npass == len(res) else 'FAIL'
    failing = [k for k, r in res.items() if not r['pass_']]
    diff = ', '.join('%s %.4f' % (k, res[k]['max']) for k in failing)
    lines.append(f"GATE G-P0-ID OVERALL {overall} {npass}/{len(res)} parts within {TOL:g} mm"
                 + (f"; differ: {diff}" if failing else ''))
    print(lines[-1], flush=True)

    # controls on a bogie part: positive (self, float32 rigid copy) and negative (0.05 planted)
    cstem = 'WR-bogie-A-3'
    d9m = load(f'{D9}/WR-bogie-A__alloy.stl')
    Rr = Rotation.from_euler('z', 73.7, degrees=True).as_matrix()
    tr = np.array([81.3, -42.6, 3.1])
    cp = trimesh.Trimesh((d9m.vertices @ Rr.T + tr).astype(np.float32).astype(np.float64), d9m.faces, process=False)
    pos = gate_pair(cp, d9m)
    lines.append(f"CONTROL G-P0-ID positive d9 {cstem} vs its float32 rigid copy (Rz 73.7, t {tr.tolist()}): "
                 f"{'PASS' if pos['mx'] <= TOL else 'FAIL'} max {pos['mx']:.6f} -> "
                 f"{'POSITIVE CONTROL OK' if pos['mx'] <= TOL else 'POSITIVE CONTROL BROKEN'}")
    print(lines[-1], flush=True)
    vn = cp.vertex_normals
    iv = int(np.argmax(cp.vertices[:, 2]))
    V1 = cp.vertices.copy()
    V1[iv] += SHIFT * vn[iv]
    neg1 = gate_pair(trimesh.Trimesh(V1, cp.faces, process=False), d9m)
    c = cp.vertices[iv]
    patch = np.linalg.norm(cp.vertices - c, axis=1) <= 1.0
    nrm = vn[patch].mean(0)
    nrm /= np.linalg.norm(nrm)
    V2 = cp.vertices.copy()
    V2[patch] += SHIFT * nrm
    neg2 = gate_pair(trimesh.Trimesh(V2, cp.faces, process=False), d9m)
    neg3 = gate_pair(cp, d9m, post=lambda A: A + np.array([SHIFT, 0, 0]))
    negs = [('one vertex', neg1, f'v{iv} along its normal, re-registered'),
            (f'1 mm patch ({int(patch.sum())} v)', neg2, 'along mean normal, re-registered'),
            ('whole part', neg3, '+X after registration (not re-registered)')]
    allneg = True
    for lab, n, how in negs:
        f = n['mx'] > TOL
        allneg &= f
        lines.append(f"CONTROL G-P0-ID {cstem} {lab} +{SHIFT} {how}: {'FAIL' if f else 'PASS'} max {n['mx']:.6f} "
                     f"-> {'NEGATIVE CONTROL OK' if f else 'NEGATIVE CONTROL BROKEN'}")
        print(lines[-1], flush=True)
    # the same planted vertex on P0 parts themselves: a part that passed (the leg) and the ruling's P0 bogie vertex
    for pstem, d9name in (('WR-leg-lower-3', 'WR-leg-lower__alloy'), (cstem, 'WR-bogie-A__alloy')):
        p0m = load(f'{KIT}/P0-{pstem}.stl')
        dref = load(f'{D9}/{d9name}.stl')
        vn0 = p0m.vertex_normals
        iv0 = int(np.argmax(p0m.vertices[:, 2]))
        V0 = p0m.vertices.copy()
        V0[iv0] += SHIFT * vn0[iv0]
        negp = gate_pair(trimesh.Trimesh(V0, p0m.faces, process=False), dref)
        f = negp['mx'] > TOL
        allneg &= f
        note = '' if res[pstem]['pass_'] else ' (part already FAILs unplanted; trivially fails)'
        lines.append(f"CONTROL G-P0-ID P0-{pstem} one vertex +{SHIFT} (v{iv0}) vs d9, re-registered: {'FAIL' if f else 'PASS'} "
                     f"max {negp['mx']:.6f} -> {'NEGATIVE CONTROL OK' if f else 'NEGATIVE CONTROL BROKEN'}{note}")
        print(lines[-1], flush=True)
    if allneg and pos['mx'] <= TOL:
        lines.append('NEGATIVE CONTROL OK')
    else:
        lines.append('NEGATIVE CONTROL BROKEN')
    print(lines[-1], flush=True)
    lines.append(f"# {time.strftime('%H:%M')} runtime {time.time() - t0:.0f} s; P0 source kit-b16 stl-b16 (plate P0 gcode "
                 f"06b581eb); d9 = {D9}")
    open(OUT + '/gate-lines.txt', 'w').write('\n'.join(lines) + '\n')
    json.dump(dict(overall=overall, parts=res), open(OUT + '/gate-results.json', 'w'), indent=1)
    return 0 if overall == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
