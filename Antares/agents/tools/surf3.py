"""c3 Item 3 gates (final ruling Item 3): the outer-corner fold, the notch and the inner-arc creases, read on named meshes.

  python3 surf.py --box item3 --blend <blend> --out <dir> [--controls]
  python3 surf.py --box item3 --freeze --blend <c2 blend> --out <dir>     (writes ref/item3_gate.json once, on c2)

Roster (frozen): outer {s} = `{s} wing front top`; inner {s} = `Bonnet skin` (the only rendered mesh hit by the
owner-high-front rays at the inner-arc witnesses; `{s} nose panel` has no camera-visible face). Boxes = guard.json
regress boxes `outer {s}` (x -68..-61, |y| 19.8-28.6; read over x -68..-62, |y| 20-27) and `inner {s}` (x -71.5..-61,
|y| 8.5-14.5).

Visible exterior: a face is read only if one of the nine guard cameras sees it first (ray from the camera to the face
centroid hits this object within 0.02 of the centroid; the face's own normal faces the camera). A lining that faces open
bay space but no camera is never read.

Rows, per side and box:
- V sections: vertical rays (from z 60) on the named mesh, every 0.50 in x (y-sections) and |y| (x-sections), samples at
  0.25; a sample counts only where the first hit of all rendered meshes is the named mesh at the same point (+-0.01).
- N sections: planes normal to the frozen reference (the c2 front edge of the named mesh in plan, smoothed over 2 mm),
  one every 0.50 along it, cut through the visible faces from 1.0 ahead of the edge to 6.0 behind it, inside the box in
  plan (|y| within the box, x <= box end + 0.5: the shoulder beyond |y| 27 is not read); the cut chained into
  polylines and resampled at 0.25 of arc length.
- Each section: <= 1 inflection and <= 1 curvature extremum (surf.py stencil h 0.5, EPS2 2e-3, EPS3 5e-3; for N sections
  d2 is the signed turn h*sin(dtheta)), excluding 1.0 mm at each end of every run (the edge is judged by the radius row).
- Coverage: every station (V) / 0.25 bin of the in-plane aft coordinate (N) covered on c2, less 1.0 mm at each end of each
  c2 run, must be covered; missing or undersampled coverage FAILS.
- Radius (outer only; amended by r18/c3/i3/ruling-3a.md): on the front run's exact section polyline (not the 0.25
  resample, which reads up to +0.06 on a true r 0.45 circle), the arc from the 75 deg tangent to the (beta + 15) deg
  tangent, divided by (60 - beta) deg in radians; beta = median chord angle over arc 1.5-2.5 after the 75 deg crossing,
  outside [-10, 30] or no 75 deg crossing -> no reading. Judged stations N 0.75 and N 2.25-3.75 must read 0.45-0.60;
  the tongue (N 0.25/1.25/1.75) and tip (N 4.25/4.75/5.25) radii are OPEN and recorded, but any roll read there must be
  r >= 0.30. A run that ends at a seam drop (steeper than -30 deg) before s75 + 1.5 reads with beta 0 (75 to 15 deg /
  (pi/3)), the 15 deg tangent inside the run, flagged "short" (addendum 3). The absolute reading (75 to 15 deg / (pi/3),
  on the resample) is recorded alongside.
- Lump (supplementary): per V section run, 0.5 stations, 2 mm box, D2 over 2 mm; max |D2| <= kappa 0.2533.
- Residual: per V section run, z minus a local quadratic fitted over +-2.0 mm without the +-1.0 mm centre (support
  drops 0.5 mm at a physical run end, where the roll lives); max |residual| <= 0.06 (1.0 mm run ends excluded).
- wing_normal_jump: on the visible faces of `{s} wing front top`, every shared edge whose midpoint lies within 0.50 of a
  witness (notch (-62.700, +-25.314, 24.431); fold (-67.165, +-21.941, 23.113)); max outward-normal jump <= 30 deg; fewer
  than 3 visible faces there FAILS. Mask (frozen on c2, stored as the c2 triangles within 2.0 of a witness): an edge with
  both ends within 0.06 of `{s} indicator top landing`, `{s} headlamp top landing` or `{s} lamp surround` is a seated
  panel edge; the masked count and their largest jump are reported.
P7 subitems: (a) outer sections + radius + fold jump; (b) notch jump; (c) inner sections + residual + lump.
Controls (--controls, each must FAIL its named row): +0.10 sigma 0.50 bump at (-64.5, +-24.0) outer and (-64.0, +-12.0)
inner -> the residual's response at the point (bumped minus base; the residual is linear in z, and the c2 base
carries its own defects there) > 0.06; a 50 deg kink and a 0.10 pin-prick at the notch -> notch jump; the wrong object
(`Bonnet skin` read as the outer box) and samples removed (wing faces within 1.0 of (-64.5, 24.0)) -> coverage;
synthetic true circles (6 and 24 facets) at beta 0/10/15/20/25: r 0.30 and r 0.75 FAIL the radius row, r 0.48 and
r 0.52 PASS, r 0.45 and r 0.60 read within +-0.03; beta 35 FAILS (ruling-3a.md 1); a short run ending in a -50 deg
drop: r 0.30 FAILS, r 0.48 PASSES, and a run whose 15 deg tangent falls past its end FAILS (addendum 3).
Lead amendments (r18/c3/i3/lead-gates.md): the base residual at each bump point <= 0.03 and the bumped residual > 0.06
absolute as well as in response (window constants frozen); the outer lump reports its longest run and is read once a run
reaches 6.0; a jump row whose mask removes > 13 edges or any edge > 30 deg FAILS pending the lead's review with an image.
"""
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
REF = HERE.parent.parent / "ref" / "item3_gate.json"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
STEP, K, EPS2, EPS3, SEC = 0.25, 2, 2e-3, 5e-3, 0.5
EDGE_X, KAPPA, RES_MAX, RES_WIN, RES_GAP, RES_EDGE = 1.0, 0.2533, 0.06, 2.0, 1.0, 0.5
R_LO, R_HI, JUMP_MAX, MASK_D = 0.45, 0.60, 30.0, 0.06
R_OPEN, R_OPEN_MIN, BETA_RANGE = (0.25, 1.25, 1.75, 4.25, 4.75, 5.25), 0.30, (-10.0, 30.0)   # ruling-3a.md 1-2
SHORT_DROP = -30.0                           # ruling-3a.md addendum 3: a seam drop steeper than this ends a short run
BASE_AT_BUMP, MASK_MAX_N = 0.03, 13          # lead-gates.md: base residual at a bump point; masked edges per witness
CAMS = ["photo-front", "photo-side", "photo-rear-left", "photo-rear-right", "owner-corner", "owner-front",
        "owner-front34-high", "owner-high-front", "owner-side"]
SIDES = (("R", 1), ("L", -1))
BOX = {"outer": ((-68.0, -62.0), (20.0, 27.0)), "inner": ((-71.5, -61.0), (8.5, 14.5))}
WIT = {"notch": (-62.700, 25.314, 24.431), "fold": (-67.165, 21.941, 23.113)}
BUMP = {"outer": (-64.5, 24.0), "inner": (-64.0, 12.0)}
SEAT = ("indicator top landing", "headlamp top landing", "lamp surround")


def obj_of(box, s):
    return f"{s} wing front top" if box == "outer" else "Bonnet skin"


def st(a, b, h=STEP):
    return [round(a + h * i, 4) for i in range(int(round((b - a) / h)) + 1)]


# ------------------------------------------------------------------------------------------------ Blender worker
def worker(job):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    sys.path.insert(0, str(HERE.parent))
    import compare as C
    dg = bpy.context.evaluated_depsgraph_get()
    body, _ = C._w_body(bpy, C.EXCLUDE_DEFAULT)
    named = sorted(set(job["named"]))
    mesh = {}
    for o in body:
        if o.name not in named:
            continue
        me = o.evaluated_get(dg).to_mesh()
        M = np.array(o.matrix_world)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
        V = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        F = [list(p.vertices) for p in me.polygons]
        mesh[o.name] = [V, F]
        o.evaluated_get(dg).to_mesh_clear()
    miss = [n for n in named if n not in mesh]
    if miss:
        raise SystemExit(f"surf3 worker: no rendered mesh named {miss} (fail closed)")
    for op in job.get("ops", []):
        V, F = mesh[op["obj"]]
        if op["op"] == "bump":
            cx, cy = op["c"]
            V[:, 2] += op["a"] * np.exp(-((V[:, 0] - cx) ** 2 + (V[:, 1] - cy) ** 2) / (2 * op["s"] ** 2))
        elif op["op"] == "kink":
            c = np.array(op["c"]); d = V[:, 0] - c[0]
            near = np.hypot(V[:, 0] - c[0], V[:, 1] - c[1]) < op["r"]
            V[:, 2] += np.where(near & (d > 0), np.minimum(d, 0.4) * math.tan(math.radians(op["deg"])), 0.0)
        elif op["op"] == "prick":
            i = int(np.argmin(np.linalg.norm(V - np.array(op["c"]), axis=1)))
            V[i, 2] -= op["d"]
        elif op["op"] == "delete":
            cx, cy = op["c"]
            mesh[op["obj"]][1] = [f for f in F if math.hypot(*(V[f].mean(0)[:2] - (cx, cy))) > op["r"]]
    tris, own, tface = [], [], []
    for o in body:
        if o.name in mesh:
            V, F = mesh[o.name]
            for fi, f in enumerate(F):
                for k in range(1, len(f) - 1):
                    tris.append(V[[f[0], f[k], f[k + 1]]]); own.append(o.name); tface.append(fi)
        else:
            t = C._w_tris(o, dg)
            tris += list(t); own += [o.name] * len(t); tface += [-1] * len(t)
    TT = np.array(tris)
    bvh = BVHTree.FromPolygons(TT.reshape(-1, 3).tolist(), np.arange(len(TT) * 3).reshape(-1, 3).tolist())
    cams = [np.array(json.loads((HERE.parent.parent / "ref" / "cameras" / f"{c}.json").read_text())["location"], float)
            for c in CAMS]
    out = {"named": {}, "vsec": {}}
    for n, (V, F) in mesh.items():
        lo, hi = np.array(job["roi"][n][0]), np.array(job["roi"][n][1])
        cen = np.array([V[f].mean(0) for f in F]) if F else np.zeros((0, 3))
        keep = np.where(np.all((cen >= lo) & (cen <= hi), axis=1))[0] if F else []
        F = [F[i] for i in keep]; cen = cen[keep] if len(keep) else np.zeros((0, 3))
        nrm = []
        for f in F:
            a = V[f]; v = np.zeros(3)
            for i in range(len(f)):
                v += np.cross(a[i], a[(i + 1) % len(f)])
            nrm.append(v / (np.linalg.norm(v) + 1e-30))
        nrm = np.array(nrm) if F else np.zeros((0, 3))
        vis = np.zeros(len(F), np.int32)
        for i in range(len(F)):
            c = cen[i]
            for j, L in enumerate(cams):
                d = c - L
                if np.dot(d, nrm[i]) >= 0:
                    continue
                dist = float(np.linalg.norm(d))
                loc, _, idx, hd = bvh.ray_cast(Vector(L), Vector(d / dist), dist + 0.05)
                if loc is not None and own[idx] == n and abs(hd - dist) < 0.02:
                    vis[i] |= 1 << j
        used = sorted({v for f in F for v in f})
        remap = {v: i for i, v in enumerate(used)}
        out["named"][n] = {"V": V[used].tolist() if used else [], "F": [[remap[v] for v in f] for f in F],
                           "vis": vis.tolist(), "nrm": nrm.tolist()}
    for key, sec in job["vsec"].items():
        n = sec["obj"]
        sub = [t for t, o in enumerate(own) if o == n]
        nb = BVHTree.FromPolygons(TT[sub].reshape(-1, 3).tolist(), np.arange(len(sub) * 3).reshape(-1, 3).tolist()) \
            if sub else None
        row = []
        for x, y in sec["pts"]:
            h = nb.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1))) if nb else (None,)
            if h[0] is None:
                row.append(None); continue
            a = bvh.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
            ok = a[0] is not None and own[a[2]] == n and abs(a[0].z - h[0].z) < 0.01
            row.append([h[0].z, bool(ok)])
        out["vsec"][key] = row
    Path(job["result"]).write_text(json.dumps(out))


def run_worker(blend, out, job, tag):
    w = Path(out) / f"worker3_{tag}"
    w.mkdir(parents=True, exist_ok=True)
    job = dict(job, result=str(w / "result.json"))
    (w / "job.json").write_text(json.dumps(job))
    p = subprocess.run([BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P",
                        str(HERE.parent / "surf.py"), "--", "_worker3", str(w / "job.json")], capture_output=True, text=True)
    (w / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0 or not (w / "result.json").exists():
        sys.exit(f"surf3: Blender worker failed (exit {p.returncode}); log {w / 'blender.log'}")
    return json.loads((w / "result.json").read_text())


# ------------------------------------------------------------------------------------------------ section geometry
def vsections(box, s):
    (x0, x1), (y0, y1) = BOX[box]
    secs = {}
    for ay in st(y0, y1, SEC):
        secs[f"V x |y| {ay:g}"] = ("x", [(x, s * ay) for x in st(x0, x1)])
    for x in st(x0, x1, SEC):
        secs[f"V y x {x:g}"] = ("y", [(x, s * ay) for ay in st(y0, y1)])
    return secs


def reference(V, F, vis, nrm, box, s):
    """Front edge in plan: per 0.25 |y| bin, the front-most vertex of the visible top-facing faces (n_z > 0.3)."""
    (x0, x1), (y0, y1) = BOX[box]
    fr = {}
    for f, v, n in zip(F, vis, nrm):
        if not v or n[2] <= 0.3:
            continue
        for p in V[f]:
            ay = s * p[1]
            if y0 - 0.5 <= ay <= y1 + 0.5 and x0 - 2.0 <= p[0] <= x1:
                b = round(ay * 4) / 4
                fr[b] = min(fr.get(b, 1e9), float(p[0]))
    ys = sorted(fr)
    xs = np.array([fr[y] for y in ys])
    sm = np.array([xs[max(0, i - 4):i + 5].mean() for i in range(len(xs))])   # 2 mm moving mean
    return [[round(float(x), 4), round(s * y, 4)] for x, y in zip(sm, ys) if y0 <= y <= y1]


def nstations(ref):
    P = np.array(ref, float)
    if len(P) < 3:
        return []
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    arc = np.concatenate([[0], np.cumsum(seg)])
    out = []
    for a in np.arange(0.25, arc[-1] - 0.25 + 1e-9, SEC):
        i = min(int(np.searchsorted(arc, a)) - 1, len(P) - 2)
        f = (a - arc[i]) / max(seg[i], 1e-12)
        c = P[i] + f * (P[i + 1] - P[i])
        t = P[min(i + 2, len(P) - 1)] - P[max(i - 1, 0)]
        t = t / np.linalg.norm(t)
        m = np.array([t[1], -t[0]])
        if m[0] < 0:
            m = -m                       # m points aft (+x)
        out.append({"c": c.tolist(), "t": t.tolist(), "m": m.tolist(), "arc": round(float(a), 3)})
    return out


def nslice(V, F, vis, sta, box, s):
    """Cut the visible faces with the vertical plane through c normal to t; return runs of (u, z), u = aft along m, kept
    from 1.0 ahead of the edge to 6.0 behind it and inside the box in plan (x <= x1 + 0.5, |y| within the box)."""
    c, t, m = np.array(sta["c"]), np.array(sta["t"]), np.array(sta["m"])
    (bx0, bx1), (by0, by1) = BOX[box]
    def inbox(u):
        x, y = c + u * m
        return x <= bx1 + 0.5 and by0 - 1e-6 <= s * y <= by1 + 1e-6
    segs = []
    for f, v in zip(F, vis):
        if not v:
            continue
        P = V[f]
        d = (P[:, :2] - c) @ t
        if d.max() < 0 or d.min() > 0:
            continue
        pts = []
        for i in range(len(f)):
            a, b = i, (i + 1) % len(f)
            if (d[a] < 0) != (d[b] < 0) or d[a] == 0:
                if d[a] == d[b]:
                    continue
                w = d[a] / (d[a] - d[b])
                q = P[a] + w * (P[b] - P[a])
                key = (min(f[a], f[b]), max(f[a], f[b]))
                pts.append((key, ((q[:2] - c) @ m, q[2])))
        if len(pts) == 2:
            segs.append(pts)
    segs = [g for g in segs if -1.0 <= min(g[0][1][0], g[1][1][0]) and max(g[0][1][0], g[1][1][0]) <= 6.0
            and inbox(g[0][1][0]) and inbox(g[1][1][0])]
    adj = {}
    for i, ((ka, _), (kb, _)) in enumerate(segs):
        adj.setdefault(ka, []).append(i); adj.setdefault(kb, []).append(i)
    used, runs = set(), []
    for i0 in range(len(segs)):
        if i0 in used:
            continue
        used.add(i0)
        (ka, pa), (kb, pb) = segs[i0]
        chain = [(ka, pa), (kb, pb)]
        for end in (1, 0):
            while True:
                key = chain[-1][0] if end else chain[0][0]
                nxt = [j for j in adj.get(key, []) if j not in used]
                if not nxt:
                    break
                j = nxt[0]; used.add(j)
                (k1, p1), (k2, p2) = segs[j]
                new = (k2, p2) if k1 == key else (k1, p1)
                chain = chain + [new] if end else [new] + chain
        pl = [p for _, p in chain]
        if pl[0][0] > pl[-1][0]:
            pl = pl[::-1]
        runs.append(pl)
    return runs


def resample(pl, h=STEP):
    P = np.array(pl, float)
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    keep = np.concatenate([[True], seg > 1e-9])
    P = P[keep]
    if len(P) < 2:
        return P, 0.0
    seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    arc = np.concatenate([[0], np.cumsum(seg)])
    a = np.arange(0, arc[-1] + 1e-9, h)
    return np.column_stack([np.interp(a, arc, P[:, 0]), np.interp(a, arc, P[:, 1])]), float(arc[-1])


def changes(v, eps, pts):
    keep = [(np.sign(d), p) for d, p in zip(v, pts) if abs(d) > eps]
    return [p for (a, p), (b, _) in zip(keep, keep[1:]) if a != b]


def count(d2, pos):
    infl = changes(d2, EPS2, pos[K:len(d2) + K])
    ext = []
    if len(d2) > K:
        d3 = d2[K:] - d2[:-K]
        ext = changes(d3, EPS3, pos[2 * K:len(d3) + 2 * K])
    return infl, ext


def read_vrun(xs, zs, phys=(True, True)):
    """One V run: (coordinate, z) at 0.25; returns inflections/extrema (1.0 mm ends excluded), lump D2, residual.
    phys: whether each end is a physical end (ray miss / other object) rather than the box boundary; the residual fit
    drops support within 0.5 of a physical end (an r <= 0.6 roll lives there and is judged by the radius row)."""
    n = len(zs); e = int(round(EDGE_X / STEP))
    z = np.array(zs); x = np.array(xs)
    infl, ext = [], []
    if n - 2 * e >= 2 * K + 1:
        zz, xx = z[e:n - e], x[e:n - e]
        d2 = zz[2 * K:] - 2 * zz[K:-K] + zz[:-2 * K]
        infl, ext = count(d2, list(xx))
    lump = None
    z5 = z[::2]
    if len(z5) >= 5 + 8:
        sm = np.convolve(z5, np.ones(5) / 5, "valid")
        d2l = sm[8:] - 2 * sm[4:-4] + sm[:-8]
        lump = float(np.abs(d2l).max()) if len(d2l) else 0.0
    res = []
    sup = np.ones(n, bool)
    if phys[0]:
        sup &= x >= x[0] + RES_EDGE - 1e-9
    if phys[1]:
        sup &= x <= x[-1] - RES_EDGE + 1e-9
    for i in range(e, n - e):
        w = sup & (np.abs(x - x[i]) <= RES_WIN) & (np.abs(x - x[i]) >= RES_GAP)
        if w.sum() >= 8 and (x[w] < x[i]).sum() >= 3 and (x[w] > x[i]).sum() >= 3:
            c = np.polyfit(x[w] - x[i], z[w], 2)
            res.append((float(x[i]), float(z[i] - c[2])))
    return infl, ext, lump, res


def read_nrun(P):
    """One N run resampled at 0.25 (u aft, z): inflections/extrema with 1.0 mm ends excluded (signed turn)."""
    e = int(round(EDGE_X / STEP))
    Q = P[e:len(P) - e]
    if len(Q) < 2 * K + 1:
        return [], []
    a, b = Q[K:-K] - Q[:-2 * K], Q[2 * K:] - Q[K:-K]
    d2 = (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / (K * STEP)
    return count(d2, [tuple(np.round(q, 3)) for q in Q])


def roll_radius(P):
    """Front roll of a run ordered front->aft: arc from the 75 deg to the 15 deg tangent (below horizontal), / (pi/3)."""
    d = np.diff(P, axis=0)
    L = np.linalg.norm(d, axis=1)
    ok = L > 1e-9
    d, L = d[ok], L[ok]
    if len(d) < 2:
        return None
    phi = np.degrees(np.arctan2(d[:, 1], d[:, 0]))         # rising aft: 90 at a vertical front face, 0 on a flat top
    s = np.concatenate([[0], np.cumsum(L)])
    mid = (s[:-1] + s[1:]) / 2
    i75 = next((i for i in range(len(phi)) if phi[i] <= 75), None)
    if i75 is None or i75 == 0 or phi[:i75].max() < 75:
        return None
    i15 = next((i for i in range(i75, len(phi)) if phi[i] <= 15), None)
    if i15 is None:
        return None
    def at(i, th):
        if phi[i - 1] == phi[i]:
            return mid[i]
        return mid[i - 1] + (mid[i] - mid[i - 1]) * (phi[i - 1] - th) / (phi[i - 1] - phi[i])
    return float((at(i15, 15) - at(i75, 75)) / (math.pi / 3))


def rel_radius(P):
    """Slope-relative roll radius of a run ordered front->aft (ruling-3a.md 1): (radius or None, beta or None)."""
    P = np.asarray(P, float)
    d = np.diff(P, axis=0)
    L = np.linalg.norm(d, axis=1)
    ok = L > 1e-9
    d, L = d[ok], L[ok]
    if len(d) < 2:
        return None, None
    phi = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    s = np.concatenate([[0], np.cumsum(L)])
    mid = (s[:-1] + s[1:]) / 2
    i75 = next((i for i in range(len(phi)) if phi[i] <= 75), None)
    if i75 is None or i75 == 0 or phi[:i75].max() < 75:
        return None, None
    def at(i, th):
        if phi[i - 1] == phi[i]:
            return mid[i]
        return mid[i - 1] + (mid[i] - mid[i - 1]) * (phi[i - 1] - th) / (phi[i - 1] - phi[i])
    s75 = at(i75, 75)
    idrop = next((i for i in range(i75, len(phi)) if phi[i] < SHORT_DROP), None)
    if idrop is not None and mid[idrop] < s75 + 1.5:
        # ruling-3a.md addendum 3: the run ends at a seam drop before s75 + 1.5 -> beta 0, the 15 deg tangent inside the run
        ie = next((i for i in range(i75, idrop) if phi[i] <= 15), None)
        if ie is None:
            return None, "short"
        return float((at(ie, 15) - s75) / math.radians(60)), "short"
    sel = (mid >= s75 + 1.5) & (mid <= s75 + 2.5)
    if sel.sum() < 1:
        return None, None
    beta = float(np.median(phi[sel]))
    if not BETA_RANGE[0] <= beta <= BETA_RANGE[1]:
        return None, beta
    ie = next((i for i in range(i75, len(phi)) if phi[i] <= beta + 15), None)
    if ie is None:
        return None, beta
    return float((at(ie, beta + 15) - s75) / math.radians(60 - beta)), beta


def synth_circle(r, beta, n, top=5.0, drop=False, upto=None):
    """Vertical face, a true circle of radius r in n facets (to the beta deg tangent, or to `upto` deg), then a straight
    top `top` long rising aft at beta deg, optionally ending in a -50 deg seam drop (ruling-3a.md 1 and addendum 3)."""
    b = math.radians(beta)
    face = [(0.0, z) for z in np.linspace(-1.2, 0.0, 6)]
    end = math.pi / 2 + (b if upto is None else math.radians(upto))
    arc = [(r + r * math.cos(t), r * math.sin(t)) for t in np.linspace(math.pi, end, n + 1)][1:]
    x1, z1 = arc[-1]
    pts = [(x1 + t * math.cos(b), z1 + t * math.sin(b)) for t in np.linspace(min(0.25, top / 4), top, 20)] if upto is None else []
    if drop:
        xd, zd = (pts or arc)[-1]
        pts += [(xd + t * math.cos(math.radians(-50)), zd + t * math.sin(math.radians(-50))) for t in np.linspace(0.1, 1.0, 6)]
    return np.array(face + arc + pts)


# ------------------------------------------------------------------------------------------------ reading
def job_for(ref, ops=None, swap=None):
    named, roi, vsec = set(), {}, {}
    for box in BOX:
        (x0, x1), (y0, y1) = BOX[box]
        for sd, s in SIDES:
            n = (swap or {}).get((box, sd), obj_of(box, sd))
            named.add(n)
            lo = [x0 - 2.0, min(s * y0, s * y1) - 1.5, 0.0]
            hi = [x1 + 1.0, max(s * y0, s * y1) + 1.5, 60.0]
            if n in roi:
                lo = [min(a, b) for a, b in zip(roi[n][0], lo)]; hi = [max(a, b) for a, b in zip(roi[n][1], hi)]
            roi[n] = [lo, hi]
            for name, (_, pts) in vsections(box, s).items():
                vsec[f"{box} {sd} {name}"] = {"obj": n, "pts": pts}
    return {"named": sorted(named), "roi": roi, "vsec": vsec, "ops": ops or []}


def evaluate(res, ref, swap=None, freeze=False):
    rows, fz = [], {"vcov": {}, "ncov": {}, "ref": {}, "roll": {}}
    def row(sub, box, sd, check, value, limit, ok, **kw):
        rows.append(dict(sub=sub, box=box, side=sd, check=check, value=value, limit=limit, pass_=bool(ok), **kw))
    for box in BOX:
        sub = "a" if box == "outer" else "c"
        for sd, s in SIDES:
            n = (swap or {}).get((box, sd), obj_of(box, sd))
            g = res["named"][n]
            V, F, vis, nrm = np.array(g["V"]), g["F"], g["vis"], np.array(g["nrm"])
            allres = []
            lumpmax = None; longest = 0.0
            for name, (kind, pts) in vsections(box, s).items():
                key = f"{box} {sd} {name}"
                samples = res["vsec"][key]
                runs, cur, ends, i0 = [], [], [], 0
                for k, (p, v) in enumerate(zip(pts, samples)):
                    if v is None or not v[1]:
                        if cur:
                            runs.append(cur); ends.append((i0 > 0, True))
                        cur = []
                    else:
                        if not cur:
                            i0 = k
                        cur.append((p[0] if kind == "x" else s * p[1], v[0], p))
                if cur:
                    runs.append(cur); ends.append((i0 > 0, False))
                cov = []
                e = int(round(EDGE_X / STEP))
                for r in runs:
                    cov += [str(q[2]) for q in r[e:len(r) - e]]
                if freeze:
                    fz["vcov"][key] = cov
                need = ref["vcov"].get(key, []) if ref else []
                have = {str(q[2]) for r in runs for q in r}
                lost = [c for c in need if c not in have]
                infl, ext = [], []
                for r, ph in zip(runs, ends):
                    longest = max(longest, r[-1][0] - r[0][0])
                    i, x_, l_, rs = read_vrun([q[0] for q in r], [q[1] for q in r], ph)
                    infl += i; ext += x_
                    if l_ is not None:
                        lumpmax = max(lumpmax or 0.0, l_)
                    allres += [(name, a, b) for a, b in rs]
                hits = sum(len(r) for r in runs)
                row(sub, box, sd, f"{name}", {"runs": len(runs), "hits": hits, "inflections": len(infl), "extrema": len(ext),
                                              "lost": len(lost)}, "<=1, <=1, coverage", len(infl) <= 1 and len(ext) <= 1 and not lost,
                    kind="V", at_infl=[round(float(a), 2) for a in infl[:6]], at_ext=[round(float(a), 2) for a in ext[:6]],
                    lost_at=lost[:4])
            rmax = max(allres, key=lambda t: abs(t[2]), default=("-", 0, 0.0))
            row(sub, box, sd, "residual (local quadratic, +-2.0 without +-1.0)", round(abs(rmax[2]), 4) if allres else None,
                f"<= {RES_MAX}, sampled", bool(allres) and abs(rmax[2]) <= RES_MAX, kind="residual", at=[rmax[0], round(rmax[1], 2)],
                samples=[[a, round(b, 3), round(c, 4)] for a, b, c in allres])
            row(sub, box, sd, "lump (2 mm box, D2 over 2 mm, supplementary)",
                f"n/a: longest run {longest:.2f} < 6.0 mm" if lumpmax is None else round(lumpmax, 4), f"<= {KAPPA}",
                lumpmax is None or lumpmax <= KAPPA, kind="lump", longest_run=round(longest, 2))
            rf = reference(V, F, vis, nrm, box, s) if freeze else ref["ref"][f"{box} {sd}"]
            if freeze:
                fz["ref"][f"{box} {sd}"] = rf
            for sta in nstations(rf):
                key = f"{box} {sd} N {sta['arc']:.2f}"
                runs = nslice(V, F, vis, sta, box, s)
                rs = [resample(pl) for pl in runs]
                infl, ext, cov = [], [], set()
                e = int(round(EDGE_X / STEP))
                for P, _ in rs:
                    if len(P) < 2:
                        continue
                    i, x_ = read_nrun(P); infl += i; ext += x_
                    cov |= {round(u * 4) / 4 for u in P[e:len(P) - e, 0]}
                have = set()
                for P, _ in rs:
                    have |= {round(u * 4) / 4 for u in P[:, 0]}
                if freeze:
                    fz["ncov"][key] = sorted(cov)
                need = ref["ncov"].get(key, []) if ref else []
                lost = [b for b in need if b not in have]
                front = min(rs, key=lambda t: t[0][0, 0] if len(t[0]) else 1e9)[0] if rs else np.zeros((0, 2))
                rad = roll_radius(front) if len(front) > 2 else None
                raw = min((np.asarray(pl, float) for pl in runs if len(pl) > 2), key=lambda t: t[0, 0], default=None)
                rel, beta = rel_radius(raw) if raw is not None else (None, None)
                row(sub, box, sd, f"N {sta['arc']:.2f} at ({sta['c'][0]:.2f}, {sta['c'][1]:.2f})",
                    {"runs": len(rs), "inflections": len(infl), "extrema": len(ext), "lost": len(lost)}, "<=1, <=1, coverage",
                    len(infl) <= 1 and len(ext) <= 1 and not lost, kind="N", at_infl=[list(map(float, a)) for a in infl[:6]],
                    at_ext=[list(map(float, a)) for a in ext[:6]], lost_at=lost[:4],
                    profile=[[round(float(a), 3), round(float(b), 4)] for P, _ in rs for a, b in P])
                if box == "outer":                 # ruling-3a.md: judged stations 0.45-0.60; tongue/tip OPEN, any roll >= 0.30
                    if freeze:
                        fz["roll"][key] = rad is not None
                    open_ = any(abs(sta["arc"] - a) < 1e-6 for a in R_OPEN)
                    if open_:
                        ok_r, lim = rel is None or rel >= R_OPEN_MIN, f"OPEN: any roll >= {R_OPEN_MIN}"
                    else:
                        ok_r, lim = rel is not None and R_LO <= rel <= R_HI, f"{R_LO}-{R_HI}"
                    row("a", box, sd, f"radius N {sta['arc']:.2f}", None if rel is None else round(rel, 4), lim, ok_r,
                        kind="radius", beta=beta if beta is None or isinstance(beta, str) else round(beta, 1),
                        absolute=None if rad is None else round(rad, 4), open=open_)
            if box == "outer":
                for wn, w in WIT.items():
                    wv = np.array([w[0], s * w[1], w[2]])
                    E, near = {}, set()
                    for fi, f in enumerate(F):
                        for a, b in zip(f, f[1:] + f[:1]):
                            E.setdefault((min(a, b), max(a, b)), []).append(fi)
                    mask = np.array(ref["mask"][sd]) if ref and ref["mask"].get(sd) else np.zeros((0, 3, 3))
                    worst, at, nmask, mworst = 0.0, None, 0, 0.0
                    for (a, b), fs in E.items():
                        mid = (V[a] + V[b]) / 2
                        if np.linalg.norm(mid - wv) > 0.5:
                            continue
                        for fi in fs:
                            if vis[fi]:
                                near.add(fi)
                        if len(fs) != 2 or not (vis[fs[0]] and vis[fs[1]]):
                            continue
                        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(nrm[fs[0]], nrm[fs[1]]))))))
                        if len(mask) and all(tri_dist(V[q], mask) <= MASK_D for q in (a, b)):
                            nmask += 1; mworst = max(mworst, ang)
                            continue
                        if ang > worst:
                            worst, at = ang, [round(float(c), 3) for c in mid]
                    mrev = nmask > MASK_MAX_N or mworst > JUMP_MAX   # lead-gates.md 5: lead review with an image first
                    row("b" if wn == "notch" else "a", box, sd, f"wing_normal_jump {wn}", round(worst, 2),
                        f"<= {JUMP_MAX} deg, >= 3 visible faces, mask <= {MASK_MAX_N} edges all <= {JUMP_MAX}",
                        worst <= JUMP_MAX and len(near) >= 3 and not mrev, kind="jump", at=at,
                        faces=len(near), masked=nmask, masked_max_deg=round(mworst, 2),
                        note="MASK REVIEW REQUIRED (lead-gates.md 5)" if mrev else "")
    return rows, fz


def run(blend, out, ref, ops=None, swap=None, tag="main", freeze=False):
    res = run_worker(blend, out, job_for(ref, ops, swap), tag)
    return evaluate(res, ref, swap, freeze)


def summary(rows):
    by = {}
    for r in rows:
        by.setdefault(r["sub"], []).append(r)
    return {k: [r for r in v if not r["pass_"]] for k, v in by.items()}


def residual_at(rows, box, sd, pt, signed=False):
    """Largest residual at the point over the sections through it (signed: the x-section value, else the y-section)."""
    got = {}
    for r in rows:
        if r["kind"] == "residual" and r["box"] == box and r["side"] == sd:
            for name, x, v in r["samples"]:
                if name.startswith("V x |y| ") and abs(float(name.split()[-1]) - abs(pt[1])) < 1e-6 and abs(x - pt[0]) < 0.13:
                    got["x"] = v
                if name.startswith("V y x ") and abs(float(name.split()[-1]) - pt[0]) < 1e-6 and abs(x - abs(pt[1])) < 0.13:
                    got["y"] = v
    if not got:
        return None
    if signed:
        return got.get("x", got.get("y"))
    return max(abs(v) for v in got.values())


def tri_dist(p, T):
    """Distance from point p to the nearest of triangles T (n, 3, 3)."""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    ab, ac, ap = b - a, c - a, p - a
    n = np.cross(ab, ac); nn = (n * n).sum(1) + 1e-30
    q = p - ((ap * n).sum(1) / nn)[:, None] * n
    def inside(q):
        w = q - a
        d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
        d20, d21 = (w * ab).sum(1), (w * ac).sum(1)
        den = d00 * d11 - d01 * d01 + 1e-30
        v = (d11 * d20 - d01 * d21) / den; u = (d00 * d21 - d01 * d20) / den
        return (v >= 0) & (u >= 0) & (u + v <= 1)
    best = np.where(inside(q), np.linalg.norm(p - q, axis=1), np.inf)
    for s0, s1 in ((a, b), (b, c), (c, a)):
        e = s1 - s0
        t = np.clip(((p - s0) * e).sum(1) / ((e * e).sum(1) + 1e-30), 0, 1)
        best = np.minimum(best, np.linalg.norm(p - (s0 + t[:, None] * e), axis=1))
    return float(best.min()) if len(best) else math.inf


def freeze_seat(blend, out):
    """Seated-edge mask: the c2 triangles of the landing/surround objects within 2.0 of a witness (world space)."""
    job = {"named": [f"{sd} {p}" for sd, _ in SIDES for p in SEAT],
           "roi": {f"{sd} {p}": [[-70.0, -30.0, 0.0], [-58.0, 30.0, 60.0]] for sd, _ in SIDES for p in SEAT},
           "vsec": {}, "ops": []}
    res = run_worker(blend, out, job, "seat")
    mask = {}
    for sd, s in SIDES:
        tris = []
        for p in SEAT:
            g = res["named"][f"{sd} {p}"]
            V = np.array(g["V"])
            for f in g["F"]:
                P = V[f]
                if min(np.linalg.norm(P - np.array([w[0], s * w[1], w[2]]), axis=1).min() for w in WIT.values()) > 2.0:
                    continue
                tris += [[P[0], P[k], P[k + 1]] for k in range(1, len(f) - 1)]
        mask[sd] = np.round(np.array(tris), 5).tolist()
    return mask


def main(a):
    blend, out = Path(a[a.index("--blend") + 1]), Path(a[a.index("--out") + 1])
    out.mkdir(parents=True, exist_ok=True)
    sha = hashlib.sha256(blend.read_bytes()).hexdigest()
    if "--freeze" in a:
        rows, fz = run(blend, out, None, freeze=True)
        fz["mask"] = freeze_seat(blend, out)
        fz.update({"base_blend_sha256": sha, "note": "c3 Item 3 gate reference frozen on the c2 base before any Item 3 edit "
                   "(coverage footprints, front-edge references, roll sections, seated-edge mask); see surf3.py.",
                   "roster": {"outer R": "R wing front top", "outer L": "L wing front top", "inner R": "Bonnet skin",
                              "inner L": "Bonnet skin"}})
        if REF.exists() and "--force" not in a:
            sys.exit(f"surf3: {REF} exists (frozen); refusing to overwrite")
        REF.write_text(json.dumps(fz, separators=(",", ":")))
        print("frozen", REF, {k: len(v) for k, v in fz.items() if isinstance(v, dict)})
    if not REF.exists():
        sys.exit("surf3: ref/item3_gate.json missing (run --freeze on the c2 base)")
    ref = json.loads(REF.read_text())
    rows, _ = run(blend, out, ref)
    fails = summary(rows)
    md = [f"# c3 Item 3 gates: {blend} (sha {sha[:12]})", "",
          "Subitem (a) outer fold: V/N sections, radius, fold jump. (b) notch jump. (c) inner sections, residual, lump.", ""]
    for sub in ("a", "b", "c"):
        rr = [r for r in rows if r["sub"] == sub]
        md += [f"## ({sub}) {len(rr) - len(fails.get(sub, []))}/{len(rr)} rows pass -> {'PASS' if not fails.get(sub) else 'FAIL'}", "",
               "| box | side | row | value | limit | result |", "|---|---|---|---|---|---|"]
        for r in rr:
            md.append(f"| {r['box']} | {r['side']} | {r['check']} | {json.dumps(r['value'])} | {r['limit']} | "
                      f"{'PASS' if r['pass_'] else 'FAIL'} |")
        md.append("")
    rep = {"blend": str(blend), "blend_sha256": sha, "ref_sha256": hashlib.sha256(REF.read_bytes()).hexdigest(),
           "rows": rows, "fail": {k: [r["check"] + " " + r["box"] + " " + r["side"] for r in v] for k, v in fails.items()}}
    cok = True
    if "--controls" in a:
        md += ["## Controls (each must FAIL its named row)", ""]
        rep["controls"] = {}
        def ctl(tag, ok_failed, detail):
            nonlocal cok
            cok = cok and ok_failed
            md.append(f"- {tag}: {detail} -> {'FAILS as required' if ok_failed else 'PASSED (control broken)'}")
            rep["controls"][tag] = {"failed": ok_failed, "detail": detail}
        for box in BOX:
            for sd, s in SIDES:
                c = (BUMP[box][0], s * BUMP[box][1])
                cr, _ = run(blend, out, ref, [{"op": "bump", "obj": obj_of(box, sd), "c": list(c), "a": 0.10, "s": 0.50}],
                            tag=f"bump_{box}_{sd}")
                vb, v0 = residual_at(cr, box, sd, c, signed=True), residual_at(rows, box, sd, c, signed=True)
                resp = None if vb is None or v0 is None else vb - v0
                # lead-gates.md 3: the bump must read > 0.06 both as the response and absolute; the base there <= 0.03
                ctl(f"bump +0.10 s0.50 {box} {sd} at {c}", resp is not None and resp > RES_MAX and abs(vb) > RES_MAX,
                    f"residual at the point {vb} (base {v0}); response to the bump (residual is linear in z) {resp}")
                bok = v0 is not None and abs(v0) <= BASE_AT_BUMP
                cok = cok and bok
                md.append(f"- base residual at the bump point {box} {sd}: {v0} -> "
                          f"{'<= ' + str(BASE_AT_BUMP) + ' as required' if bok else 'over ' + str(BASE_AT_BUMP) + ' (lead-gates.md 3)'}")
                rep["controls"][f"base at bump {box} {sd}"] = {"value": v0, "ok": bok}
        for sd, s in SIDES:
            w = [WIT["notch"][0], s * WIT["notch"][1], WIT["notch"][2]]
            for op in ({"op": "kink", "obj": f"{sd} wing front top", "c": w, "r": 0.8, "deg": 50},
                       {"op": "prick", "obj": f"{sd} wing front top", "c": w, "d": 0.10}):
                cr, _ = run(blend, out, ref, [op], tag=f"{op['op']}_{sd}")
                j = next(r for r in cr if r["check"] == "wing_normal_jump notch" and r["side"] == sd)
                ctl(f"{op['op']} at the notch {sd}", not j["pass_"], f"notch jump {j['value']} deg at {j['at']}")
        cr, _ = run(blend, out, ref, swap={("outer", "R"): "Bonnet skin"}, tag="wrong_object")
        lost = sum(r["value"]["lost"] for r in cr if r["box"] == "outer" and r["side"] == "R" and r["kind"] in ("V", "N"))
        ctl("wrong object (Bonnet skin read as outer R)", lost > 0, f"{lost} frozen stations/bins lost")
        cr, _ = run(blend, out, ref, [{"op": "delete", "obj": "R wing front top", "c": [-64.5, 24.0], "r": 1.0}], tag="removed")
        lost = sum(r["value"]["lost"] for r in cr if r["box"] == "outer" and r["side"] == "R" and r["kind"] in ("V", "N"))
        ctl("samples removed (R wing faces within 1.0 of (-64.5, 24.0))", lost > 0, f"{lost} frozen stations/bins lost")
        for beta in (0, 10, 15, 20, 25):
            for n in (6, 24):
                rd = {r: rel_radius(synth_circle(r, beta, n))[0] for r in (0.30, 0.45, 0.48, 0.52, 0.60, 0.75)}
                inb = lambda v: v is not None and R_LO <= v <= R_HI
                for r in (0.30, 0.75):
                    ctl(f"synthetic r {r:.2f} circle beta {beta} ({n} facets) against the radius row", not inb(rd[r]),
                        f"reads r {rd[r]}")
                for r in (0.48, 0.52):
                    pos = inb(rd[r]); cok = cok and pos
                    md.append(f"- positive: synthetic r {r:.2f} circle beta {beta} ({n} facets) reads r {rd[r]} -> "
                              f"{'PASS as required' if pos else 'FAILED (row broken)'}")
                for r in (0.45, 0.60):
                    acc = rd[r] is not None and abs(rd[r] - r) <= 0.03; cok = cok and acc
                    md.append(f"- accuracy: synthetic r {r:.2f} circle beta {beta} ({n} facets) reads r {rd[r]} -> "
                              f"{'within 0.03 as required' if acc else 'OUTSIDE 0.03 (row broken)'}")
        r35 = rel_radius(synth_circle(0.52, 35, 24))[0]
        ctl("synthetic r 0.52 circle beta 35 against the radius row", not (r35 is not None and R_LO <= r35 <= R_HI),
            f"reads r {r35}")
        for r in (0.30, 0.48):     # ruling-3a.md addendum 3: a short run (0.4 top) ending in a -50 deg seam drop
            rs_ = rel_radius(synth_circle(r, 0, 6, top=0.4, drop=True))
            good = rs_[0] is not None and R_LO <= rs_[0] <= R_HI and rs_[1] == "short"
            if r < 0.4:
                ctl(f"synthetic short run r {r:.2f} with a -50 deg drop against the radius row", not good, f"reads {rs_}")
            else:
                cok = cok and good
                md.append(f"- positive: synthetic short run r {r:.2f} with a -50 deg drop reads {rs_} -> "
                          f"{'PASS as required' if good else 'FAILED (row broken)'}")
        rs_ = rel_radius(synth_circle(0.48, 0, 6, drop=True, upto=40))
        ctl("synthetic short run whose 15 deg tangent falls past its end", rs_[0] is None, f"reads {rs_}")
    ok = not any(fails.values())
    md += ["", f"RESULT: {'PASS' if ok else 'FAIL'} (a {'FAIL' if fails.get('a') else 'PASS'}, b {'FAIL' if fails.get('b') else 'PASS'},"
           f" c {'FAIL' if fails.get('c') else 'PASS'})" + ("" if cok else " (CONTROLS BROKEN)")]
    (out / "report.md").write_text("\n".join(md) + "\n")
    (out / "report.json").write_text(json.dumps(rep, indent=1, default=float))
    print("\n".join(l for l in md if not l.startswith("| ") or "FAIL" in l))
    sys.exit(0 if ok and cok else 1)
