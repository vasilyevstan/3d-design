"""G-W1 / G-W2a / G-W3 (R1) wheel geometry gate (round 18 c5: ruling-c5-final W1-W3 as amended by D1-D4).

  python3 wheel_probe.py --blend <Exterior-study.blend> --out <new dir> [--controls --base <c4 blend> --scratch <dir> -j 3]

Measures the evaluated `L Front Wheel` collection of the exterior study in finished mm (the blend's world). The hub is
the rim lip's bounding-box centre in x and z; the hub plane |y| is the tyre's y centre less its profile offset (0.015
design). Angles about the hub: 0 = aft (+x), 90 = up. Axial rays run inward from outside the lip tip (+y on the left
side), radial rays inward from r 12. Every ray records all its hits (object, |y| or r), so each object's own inside /
outside intervals follow by parity.

Rows (finished mm):
  W1-tyre     tyre extent across x at hub height 19.33 +- 0.05 (mesh section)
  W1-low      tyre's lowest z 0.000 +- 0.005
  W1-contact  flat chord (x extent of the tyre faces lying on z 0) 4.06 +- 0.15
  W1-lip      first-hit silver r_max (axial rays, 0.5 deg x 0.005) 7.05 +- 0.05 at >= 95 % of azimuths outside the flat
  W1-side     sidewall (tyre r - lip r) 2.615 +- 0.08 and ratio (lip r / tyre r) 0.729 +- 0.010
  W1-core     silver axial core (lip with the face) >= 0.60 at every 3.75 deg, r 6.26-7.01 every 0.05
  W1-bead     every 3.75 deg, radial sections every 0.02 across the lip's depth: the lip seated >= 0.20 design (0.204)
              into the tyre bead and its own section >= 0.45
  W1-stance   4 hubs unchanged to 0.001 against c4 (x -48.93290 / 40.11518, z 9.45004, |y| 24.07256); wheelbase 89.04808
  A-count     5 connected through-face lobes (rays missing the face object, r 3.5-6.55)
  A-r         per lobe on its centre line: r_in 4.00 +- 0.10, r_out 6.25 +- 0.10 (bisection)
  A-width     full width at r 4.2 / 4.5 / 5.0 / 5.8: 27 / 34 / 38 / 38, -3 / +3 deg, capped 35.74 at 4.5 and 39.48 at 5.0
  A-drift     centre-angle drift <= 3 deg over r 4.3-5.6
  A-chord     spoke chords r 4.2 3.21 +- 0.35, r 5.0 >= 2.80, r 5.9 3.45 +- 0.35
  A-ring      first-hit silver ring r 6.29-7.03 closed: no non-silver run >= 0.10 of arc
  A-area      through area 0.229 +- 0.010 of pi 7.05^2 (D1)
  A-kink      half-angle monotone in r (4.0-5.8) with no overshoot above the table's 19.0 deg; edge tangent jump <= 3 deg
              at r 4.70-5.70 (D1 G-kink-win), extrapolated to zero chord: 2 T(0.05) - T(0.10), T(h) the turn between the
              chords r-h..r and r..r+h. A smooth bend of radius R turns h/R and cancels; a corner keeps its angle. The
              sides only: the corners' tessellated arcs reach r 4.5 and 5.85.
  A-recess    face front 0.30 +- 0.10 behind the lip tip
  A-dish      face front spread <= 0.15 over r 2.45-6.20 (edges excluded)
  A-web       face thickness >= 0.70 through every web core (r 4.05-6.15, >= 0.15 from a window)
  A-back-black first backing hit through the windows, r < 5.85 and r > 6.20 (guard 0.03): the `wheel well` at
              0.60 +- 0.05 behind the face front, >= 98 %
  A-back-disc  r 5.85-6.20: silver (the brake disc), >= 98 % (D3/D4)
  A-joined    the well overlaps the lip / face axially by >= 0.204 (0.20 design) at every azimuth (r 6.45-6.65)
  A-through   no silver within 0.55 of the face front in any lobe cell (the silver is open through its thickness)
  L-cap       cap diameter 1.96 +- 0.10, flat <= 0.05, proud 0.15 +- 0.05
  L-solid     every ray at r < 3.90 hits the face object (a solid centre out to r 4.00)
  L-comp      the face, hub and cap are one closed object, one island; no other silver object inside r 4.0 but the nuts
  R1-count    5 lug rings; R1-ring diameter 1.12 +- 0.04; R1-nut nut diameter 0.54 +- 0.04 (D4); R1-pcd PCD 3.56 +- 0.10,
              phase -90 + 36 + 72k +- 4 deg; R1-depth ring floor 0.35 +- 0.05 and nut top 0.10 +- 0.05 below the face;
              R1-dark first hit in the ring annulus >= 80 % black; R1-web web between rings >= 0.80; R1-land face land
              ring to cap >= 0.20; R1-stock face stock behind every ring floor >= 0.85; R1-solids 5 floor islands seated
              under the face and 5 nut islands rooted >= 0.15 in their floors

--controls runs the ruled negative controls (each must FAIL its named row): mutations of the candidate or the base in
the worker, and variant builds (build.py with literal replacements, written as scripts/build_wpctl_<name>_tmp.py,
built --shell-only into <scratch>/<name>, deleted afterwards). Certifies the wheel's measured shape against W1-W3 / R1;
NOT how it looks in the photograph (G-W2b, wheel_photo.py) nor how it slices (wheel_slice_probe.py).
Exit 0 PASS, 1 FAIL.
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
COLL = "L Front Wheel"
FACE, LIP, TYRE, WELL = "L front perforated wheel face", "L front rim lip", "L front tyre", "L front wheel well"
FLOORS, NUTS = "L front lug floors", "L front wheel nuts"
F_D = 1.02002   # design -> finished, for rows stated in design units
STANCE = {"front": -48.93290, "rear": 40.11518, "z": 9.45004, "y": 24.07256, "wb": 89.04808}
TH = np.arange(720) * 0.5 + 0.0731   # offset off the lathes' 3.75 deg edges
RA = 0.01 + 0.02 * np.arange(380)
RB = 6.0 + 0.005 * np.arange(281)
RG = np.round(np.arange(6.26, 7.04, 0.05), 4)
TH96 = np.arange(96) * 3.75 + 0.1
RHO, PHI = 0.005 * np.arange(161), np.arange(0, 360, 2.0) + 0.0731
TCAP, RCAP = np.arange(360) * 1.0 + 0.0731, 0.80 + 0.002 * np.arange(201)
RBIS = np.round(np.arange(3.95, 6.3001, 0.01), 4)
K = 14


# ------------------------------------------------------------------------------------------------------- Blender side
def worker(job_path):
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    sys.path.insert(0, str(HERE))
    import compare as C
    job = json.loads(Path(job_path).read_text()); out = Path(job["out"])
    coll = bpy.data.collections[COLL]
    wheel = [o for o in coll.all_objects if o.type == "MESH"]
    lipo = bpy.data.objects[LIP]

    def bbc(o):
        w = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return [(min(p[i] for p in w) + max(p[i] for p in w)) / 2 for i in range(3)], [min(p[i] for p in w) for i in range(3)], \
               [max(p[i] for p in w) for i in range(3)]

    def hub_y(t):
        lo, hi = -bbc(t)[2][1], -bbc(t)[1][1]
        return (lo + hi) / 2 - .015 * (hi - lo) / 5.77
    mats = {}
    for o in wheel:
        m = o.material_slots[0].material if o.material_slots else None
        if m:
            mats.setdefault(C.palette_category(m.name) or "green", m)
    for op in job.get("mutate", []):
        if op["op"] == "move":
            for o in wheel:
                if re.search(op["rx"], o.name):
                    o.location += Vector(op["d"])
        elif op["op"] == "add":
            c = bbc(lipo)[0]; hy = hub_y(bpy.data.objects[TYRE]); n = op.get("n", 192); prof = op["prof"]; m = len(prof)
            vs = [(c[0] + r * math.cos(2 * math.pi * i / n), -(hy + o), c[2] + r * math.sin(2 * math.pi * i / n))
                  for i in range(n) for o, r in prof]
            fs = [[i * m + j, ((i + 1) % n) * m + j, ((i + 1) % n) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(n) for j in range(m)]
            me = bpy.data.meshes.new(op["name"]); me.from_pydata(vs, [], fs); me.materials.append(mats[op["colour"]])
            ob = bpy.data.objects.new(op["name"], me); coll.objects.link(ob); wheel.append(ob)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    names, cols, VV, TT = [], [], [], []
    for o in sorted(wheel, key=lambda o: o.name):
        m = o.material_slots[0].material if o.material_slots else None
        ev = o.evaluated_get(dg); me = ev.to_mesh()
        bm = bmesh.new(); bm.from_mesh(me); bm.transform(o.matrix_world); bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.verts.index_update()
        V = np.array([v.co[:] for v in bm.verts], float); T = np.array([[v.index for v in f.verts] for f in bm.faces], int).reshape(-1, 3)
        bm.free(); ev.to_mesh_clear()
        names.append(o.name); cols.append(C.palette_category(m.name if m else "") or "green"); VV.append(V); TT.append(T)
    off = np.cumsum([0] + [len(v) for v in VV]); allv = np.vstack(VV); allt = np.vstack([t + off[i] for i, t in enumerate(TT)])
    tri_obj = np.concatenate([np.full(len(t), i) for i, t in enumerate(TT)])
    bvh = BVHTree.FromPolygons([tuple(v) for v in allv], [tuple(t) for t in allt], all_triangles=True)
    hub = bbc(lipo)[0]; hx, hz = hub[0], hub[2]
    tip = float(-VV[names.index(LIP)][:, 1].min()); back = float(-VV[names.index(LIP)][:, 1].max())
    y0 = -(tip + 1.0)

    def cast(o, d, k=K, maxd=40.0):
        ys, ob = [], []
        p = o0 = Vector(o)
        for _ in range(k + 8):
            left = maxd - (p - o0).length   # one budget for the whole ray, so it never runs on through the hub
            loc, _n, idx, _d = bvh.ray_cast(p, d, left) if left > 0 else (None,) * 4
            if loc is None or len(ys) == k:
                break
            q = int(tri_obj[idx]); p = loc + d * 1e-4   # world coordinates are float32 in the tree: 1e-6 does not move at 27 mm
            if ys and ob[-1] == q and (loc - ys[-1]).length < 2e-4:
                continue   # the same surface again through a shared edge or vertex
            ys.append(loc); ob.append(q)
        return ys, ob

    def axial(ths, rs, k=K, centre=(0.0, 0.0)):
        n = len(ths); Y = np.full((n, k), np.nan, np.float32); O = np.full((n, k), -1, np.int16); d = Vector((0, 1, 0))
        for i, (t, r) in enumerate(zip(ths, rs)):
            a = math.radians(t)
            hs, ob = cast((hx + centre[0] + r * math.cos(a), y0, hz + centre[1] + r * math.sin(a)), d, k)
            for j, (p, q) in enumerate(zip(hs, ob)):
                Y[i, j] = -p.y; O[i, j] = q
        return Y, O
    res = {}
    tg, rg = np.meshgrid(TH, RA, indexing="ij"); res["A_y"], res["A_o"] = axial(tg.ravel(), rg.ravel())
    tg, rg = np.meshgrid(TH, RB, indexing="ij"); res["B_y"], res["B_o"] = axial(tg.ravel(), rg.ravel(), 1)
    tg, rg = np.meshgrid(TH96, RG, indexing="ij"); res["G_y"], res["G_o"] = axial(tg.ravel(), rg.ravel())
    tg, rg = np.meshgrid(TCAP, RCAP, indexing="ij"); res["D_y"], res["D_o"] = axial(tg.ravel(), rg.ravel(), 1)
    for s in range(5):   # the lug rings, about their nominal centres (PCD 3.56)
        b = math.radians(-54 + 72 * s); c = (1.78 * math.cos(b), 1.78 * math.sin(b))
        pg, rg = np.meshgrid(PHI, RHO, indexing="ij")
        res[f"E{s}_y"], res[f"E{s}_o"] = axial(pg.ravel(), rg.ravel(), K, c)
    # radial rays inward from r 12 at |y| stations across the lip's depth
    ys = np.round(np.arange(back + .02, tip - .005, .02), 5)
    Fr = np.full((len(TH96), len(ys), K), np.nan, np.float32); Fo = np.full((len(TH96), len(ys), K), -1, np.int16)
    for i, t in enumerate(TH96):
        a = math.radians(t); u = Vector((math.cos(a), 0, math.sin(a)))
        for j, y in enumerate(ys):
            hs, ob = cast((hx + 12 * u.x, -y, hz + 12 * u.z), -u, K, 7.0)
            for q, (p, w) in enumerate(zip(hs, ob)):
                Fr[i, j, q] = math.hypot(p.x - hx, p.z - hz); Fo[i, j, q] = w
    res["F_r"], res["F_o"], res["F_ys"] = Fr, Fo, ys
    # window edges by bisection on "the face object is hit"
    fi = names.index(FACE) if FACE in names else -1

    def blocked(t, r):
        a = math.radians(t); _h, ob = cast((hx + r * math.cos(a), y0, hz + r * math.sin(a)), Vector((0, 1, 0)))
        return fi in ob
    E = np.full((5, 2, len(RBIS)), np.nan); RR = np.full((5, 2), np.nan)
    for k in range(5):
        tc = -90 + 72 * k
        for i, r in enumerate(RBIS):
            if blocked(tc, r):
                continue
            for si, sg in enumerate((-1, 1)):
                lo, hi = 0.0, 36.0
                if not blocked(tc + sg * hi, r):
                    continue
                for _ in range(26):
                    mid = (lo + hi) / 2
                    lo, hi = (mid, hi) if not blocked(tc + sg * mid, r) else (lo, mid)
                E[k, si, i] = tc + sg * (lo + hi) / 2
        for si, (lo, hi) in enumerate(((5.0, 3.0), (5.0, 6.60))):
            if blocked(tc, lo) or not blocked(tc, hi):
                continue
            for _ in range(30):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if not blocked(tc, mid) else (lo, mid)
            RR[k, si] = (lo + hi) / 2
    res["win_edges"], res["win_r"] = E, RR
    stance = {}
    for L in "LR":
        for n in ("front", "rear"):
            c = bbc(bpy.data.objects[f"{L} {n} rim lip"])[0]; t = bpy.data.objects[f"{L} {n} tyre"]
            lo, hi = abs(bbc(t)[1][1]), abs(bbc(t)[2][1]); lo, hi = min(lo, hi), max(lo, hi)
            stance[f"{L} {n}"] = [c[0], c[2], (lo + hi) / 2 - .015 * (hi - lo) / 5.77]
    meta = {"names": names, "colours": cols, "hub": [hx, hz], "tip": tip, "lip_back": back, "hub_y": hub_y(bpy.data.objects[TYRE]),
            "stance": stance, "blend": bpy.data.filepath, "mutate": job.get("mutate", [])}
    np.savez_compressed(out / "rays.npz", **res, **{f"V{i}": v for i, v in enumerate(VV)}, **{f"T{i}": t for i, t in enumerate(TT)})
    (out / "meta.json").write_text(json.dumps(meta, indent=1))


# ------------------------------------------------------------------------------------------------------- host side
def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def run_worker(blend, out, mutate=None):
    out.mkdir(parents=True, exist_ok=True)
    job = out / "job.json"; job.write_text(json.dumps({"out": str(out), "mutate": mutate or []}))
    env = dict(os.environ); env.setdefault("TMPDIR", "/Volumes/BigMac_Ext/antares_tmp/tmp")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", str(blend), "--python-exit-code", "1", "-P", __file__, "--",
                        "--worker", str(job)], capture_output=True, text=True, env=env)
    (out / "worker.log").write_text(r.stdout + r.stderr)
    if r.returncode or not (out / "meta.json").exists():
        raise SystemExit(f"worker failed for {blend}; see {out / 'worker.log'}")
    return json.loads((out / "meta.json").read_text()), dict(np.load(out / "rays.npz"))


def intervals(ys, os_, obj_ids, axial=True):
    """Inside intervals along one ray of the union of the given objects (parity per object), as [(start, end)] in the
    ray's own coordinate (|y| decreasing inward for axial rays, r decreasing for radial rays)."""
    out = []
    for oid in obj_ids:
        h = sorted([float(y) for y, o in zip(ys, os_) if o == oid and not np.isnan(y)], reverse=True)
        out += [(h[i], h[i + 1]) for i in range(0, len(h) - 1, 2)]
    out.sort(key=lambda s: -s[0]); merged = []
    for a, b in out:
        if merged and a >= merged[-1][1] - 1e-6:
            merged[-1] = (merged[-1][0], min(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def islands(T):
    p = list(range(T.max() + 1 if len(T) else 0))

    def f(i):
        while p[i] != i:
            p[i] = p[p[i]]; i = p[i]
        return i
    for a, b, c in T:
        for u, v in ((a, b), (b, c)):
            ru, rv = f(u), f(v)
            if ru != rv:
                p[ru] = rv
    roots = {f(v) for v in np.unique(T)}
    lab = {r: i for i, r in enumerate(sorted(roots))}
    return len(roots), np.array([lab[f(v)] for v in range(len(p))]) if len(p) else np.array([])


def closed(T):
    e = np.sort(np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return int((cnt != 2).sum())


def section_x(V, T, z):
    xs = []
    for t in T:
        p = V[t]; d = p[:, 2] - z
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (d[i] < 0) != (d[j] < 0):
                s = d[i] / (d[i] - d[j]); xs.append(p[i, 0] + s * (p[j, 0] - p[i, 0]))
    return np.array(xs)


def runs_max(mask):
    """Longest circular run of True."""
    if mask.all():
        return len(mask)
    m = np.roll(mask, -int(np.argmin(mask))); best = cur = 0
    for v in m:
        cur = cur + 1 if v else 0; best = max(best, cur)
    return best


def rows_of(meta, R):
    names, cols = meta["names"], meta["colours"]; idx = {n: i for i, n in enumerate(names)}
    silver = [i for i, c in enumerate(cols) if c == "silver"]; black = [i for i, c in enumerate(cols) if c == "black"]
    hx, hz = meta["hub"]; tip = meta["tip"]
    V = {n: R[f"V{i}"] for i, n in enumerate(names)}; T = {n: R[f"T{i}"] for i, n in enumerate(names)}
    rows, diag = [], []

    def row(rid, ok, txt):
        rows.append((rid, bool(ok), txt))
    fi, li, ti, wi = idx.get(FACE, -99), idx.get(LIP, -99), idx.get(TYRE, -99), idx.get(WELL, -99)
    # ---------------------------------------------------------------- W1
    tv, tt = V[TYRE], T[TYRE]
    xs = section_x(tv, tt, hz); ext = float(xs.max() - xs.min()) if len(xs) else float("nan"); tyre_r = ext / 2
    row("W1-tyre", abs(ext - 19.33) <= .05, f"extent {ext:.4f} (19.33 +- 0.05)")
    zmin = float(tv[:, 2].min()); row("W1-low", abs(zmin) <= .005, f"lowest z {zmin:.4f} (0 +- 0.005)")
    flat = tt[(tv[tt][:, :, 2] <= 1e-4).all(axis=1)]
    chord = float(tv[flat][:, :, 0].max() - tv[flat][:, :, 0].min()) if len(flat) else 0.0
    row("W1-contact", abs(chord - 4.06) <= .15, f"flat chord {chord:.4f} (4.06 +- 0.15)")
    Bo = R["B_o"][:, 0].reshape(len(TH), len(RB)); sil = np.isin(Bo, silver)
    rmax = np.array([RB[np.nonzero(s)[0].max()] if s.any() else np.nan for s in sil])
    outside = np.abs(((TH + 90 + 180) % 360) - 180) >= 15
    okf = float(np.mean(np.abs(rmax[outside] - 7.05) <= .05)); lip_r = float(np.nanmedian(rmax[outside]))
    row("W1-lip", okf >= .95, f"first-hit silver r_max median {lip_r:.3f}; within 7.05 +- 0.05 at {okf:.3f} of azimuths (>= 0.95)")
    side, ratio = tyre_r - lip_r, lip_r / tyre_r
    row("W1-side", abs(side - 2.615) <= .08 and abs(ratio - .729) <= .010, f"sidewall {side:.3f} (2.615 +- 0.08); ratio {ratio:.4f} (0.729 +- 0.010)")
    Gy, Go = R["G_y"], R["G_o"]; core = []
    for i in range(len(Gy)):
        iv = intervals(Gy[i], Go[i], silver); core.append(iv[0][0] - iv[0][1] if iv else 0.0)
    core = np.array(core); row("W1-core", core.min() >= .60, f"silver axial core min {core.min():.3f} at {TH96[np.argmin(core) // len(RG)]:.2f} deg (>= 0.60)")
    Fr, Fo, ys = R["F_r"], R["F_o"], R["F_ys"]; keys, secs = [], []
    for i in range(len(TH96)):
        kb, sb = -9.0, 9.0
        for j in range(len(ys)):
            lip = intervals(Fr[i, j], Fo[i, j], [li]); ty = intervals(Fr[i, j], Fo[i, j], [ti])
            if not lip:
                continue
            lo_out = lip[0][0]; inner = [b for a, b in ty if b <= lo_out + 1e-6 or a >= lo_out]
            tin = min((b for a, b in ty if a >= lo_out - 1e-6), default=None)
            if ty:
                tin = min(b for a, b in ty)
                kb = max(kb, lo_out - tin)
            if ys[j] < tip - .04 and ys[j] > meta["lip_back"] + .04:
                sb = min(sb, lip[0][0] - lip[0][1])
        keys.append(kb); secs.append(sb)
    keys, secs = np.array(keys), np.array(secs)
    row("W1-bead", keys.min() >= .20 * F_D and secs.min() >= .45,
        f"lip seated into the tyre bead min {keys.min():.3f} (>= 0.204, 0.20 design); lip section min {secs.min():.3f} (>= 0.45)")
    st = meta["stance"]; bad = []
    for k, (x, z, y) in st.items():
        ex = STANCE["front"] if "front" in k else STANCE["rear"]
        if max(abs(x - ex), abs(z - STANCE["z"]), abs(y - STANCE["y"])) > .001:
            bad.append(f"{k} ({x:.5f}, {z:.5f}, {y:.5f})")
    wb = [st[f"{s} rear"][0] - st[f"{s} front"][0] for s in "LR"]
    if max(abs(w - STANCE["wb"]) for w in wb) > .001:
        bad.append(f"wheelbase {wb[0]:.5f} / {wb[1]:.5f}")
    row("W1-stance", not bad, "4 hubs and wheelbase within 0.001 of c4" if not bad else "; ".join(bad))
    # ---------------------------------------------------------------- W2a
    Ay, Ao = R["A_y"].reshape(len(TH), len(RA), K), R["A_o"].reshape(len(TH), len(RA), K)
    face_hit = (Ao == fi).any(axis=2); first = Ao[:, :, 0]; firsty = Ay[:, :, 0]
    zone = (RA >= 3.5) & (RA <= 6.55); through = ~face_hit & zone[None, :]
    lab = np.zeros(through.shape, int); nl = 0
    for i0 in range(through.shape[0]):
        for j0 in range(through.shape[1]):
            if through[i0, j0] and not lab[i0, j0]:
                nl += 1; st_ = [(i0, j0)]; lab[i0, j0] = nl
                while st_:
                    i, j = st_.pop()
                    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        a, b = (i + di) % through.shape[0], j + dj
                        if 0 <= b < through.shape[1] and through[a, b] and not lab[a, b]:
                            lab[a, b] = nl; st_.append((a, b))
    sizes = [int((lab == k).sum()) for k in range(1, nl + 1)]; nlobe = sum(s >= 20 for s in sizes)
    row("A-count", nlobe == 5, f"{nlobe} through-face lobes (5); component sizes {sorted(sizes, reverse=True)[:7]}")
    E, RR = R["win_edges"], R["win_r"]
    row("A-r", np.all(np.abs(RR[:, 0] - 4.00) <= .10) and np.all(np.abs(RR[:, 1] - 6.25) <= .10),
        "r_in " + " ".join(f"{v:.3f}" for v in RR[:, 0]) + "; r_out " + " ".join(f"{v:.3f}" for v in RR[:, 1]) + " (4.00 / 6.25 +- 0.10)")
    W = E[:, 1, :] - E[:, 0, :]

    def at(arr, r):
        return arr[..., int(np.argmin(np.abs(RBIS - r)))]
    spec = [(4.2, 27, 24, 30), (4.5, 34, 31, 35.74), (5.0, 38, 35, 39.48), (5.8, 38, 35, 41)]; txt, ok = [], True
    for r, nom, lo, hi in spec:
        w = at(W, r); ok &= bool(np.all((w >= lo) & (w <= hi))); txt.append(f"r {r}: " + "/".join(f"{v:.2f}" for v in w))
    row("A-width", ok, "; ".join(txt) + " deg (27/34/38/38, -3/+3, caps 35.74 / 39.48)")
    m = (RBIS >= 4.3) & (RBIS <= 5.6); cen = (E[:, 0, :] + E[:, 1, :]) / 2
    drift = np.nanmax(cen[:, m], axis=1) - np.nanmin(cen[:, m], axis=1) if np.isfinite(cen[:, m]).any() else np.full(5, np.nan)
    row("A-drift", np.all(drift <= 3), "centre drift " + " ".join(f"{v:.3f}" for v in drift) + " deg (<= 3)")
    ch, ok = [], True
    for r, lo, hi in ((4.2, 2.86, 3.56), (5.0, 2.80, 99), (5.9, 3.10, 3.80)):
        gaps = [(at(E[(k + 1) % 5, 0], r) - at(E[k, 1], r)) % 360 for k in range(5)]
        c = [2 * r * math.sin(math.radians(g) / 2) for g in gaps]; ok &= all(lo <= v <= hi for v in c)
        ch.append(f"r {r}: " + "/".join(f"{v:.3f}" for v in c))
    row("A-chord", ok, "; ".join(ch) + " (3.21 +- 0.35; >= 2.80; 3.45 +- 0.35)")
    gap_mm = []
    for j in np.nonzero((RA >= 6.29) & (RA <= 7.03))[0]:
        gap_mm.append(runs_max(~np.isin(first[:, j], silver)) * math.radians(.5) * RA[j])
    row("A-ring", max(gap_mm) < .10, f"longest non-silver run on r 6.29-7.03: {max(gap_mm):.3f} mm of arc (< 0.10)")
    big = [k for k in range(1, nl + 1) if sizes[k - 1] >= 20]; lobe = np.isin(lab, big)
    area = float((lobe * RA[None, :] * .02 * math.radians(.5)).sum() / (math.pi * 7.05 ** 2))
    win_area = 0.0
    for k in range(5):
        w = np.nan_to_num(np.radians(W[k])); win_area += float(np.trapezoid(w * RBIS, RBIS))
    diag.append(f"area by bisection (r 3.95-6.30, corners included as cut): {win_area / (math.pi * 7.05 ** 2):.4f}")
    row("A-area", abs(area - .229) <= .010, f"through area {area:.4f} of pi 7.05^2 (0.229 +- 0.010)")
    kk, mono, over = [], [], []
    for k in range(5):
        half = W[k] / 2; mm_ = (RBIS >= 4.0) & (RBIS <= 5.80) & np.isfinite(half)
        if mm_.sum() > 3:
            d = np.diff(half[mm_]); mono.append(float(d.min())); over.append(float(np.nanmax(half)))
        for s in range(2):
            P = np.c_[RBIS * np.cos(np.radians(E[k, s])), RBIS * np.sin(np.radians(E[k, s]))]
            jumps = []
            for i in np.nonzero((RBIS >= 4.70) & (RBIS <= 5.70))[0]:
                def turn(n):
                    a, b, c = P[i - n], P[i], P[i + n]
                    return math.degrees(abs((math.atan2(*(c - b)[::-1]) - math.atan2(*(b - a)[::-1]) + math.pi) % (2 * math.pi) - math.pi))
                jumps.append(2 * turn(5) - turn(10))
            kk.append(float(np.nanmax(np.abs(jumps))) if jumps and np.isfinite(jumps).any() else 999.0)
    ok = bool(mono) and min(mono) >= -.02 and max(over) <= 19.0 + .05 and max(kk) <= 3
    row("A-kink", ok, f"half-angle min step {min(mono, default=float('nan')):.4f} deg (>= -0.02, monotone), max {max(over, default=float('nan')):.3f}"
        f" (<= 19.05); edge tangent jump max {max(kk, default=float('nan')):.3f} deg (<= 3)")
    ff_sel = (first == fi) & ((RA >= 2.6) & (RA <= 3.8))[None, :]
    face_front = float(np.median(firsty[ff_sel])) if ff_sel.any() else float("nan")
    rec = tip - face_front; row("A-recess", abs(rec - .30) <= .10, f"face front {rec:.4f} behind the lip tip (0.30 +- 0.10)")
    isface = first == fi; edge = np.zeros_like(isface)
    for di in range(-3, 4):
        for dj in range(-3, 4):
            edge |= ~np.roll(np.roll(isface, di, 0), dj, 1)
    dsel = isface & ~edge & ((RA >= 2.45) & (RA <= 6.20))[None, :]
    dish = float(firsty[dsel].max() - firsty[dsel].min()) if dsel.any() else float("nan")
    row("A-dish", dish <= .15, f"face front spread {dish:.4f} (<= 0.15)")
    thick = []
    for j in np.nonzero((RA >= 4.05) & (RA <= 6.15))[0]:
        thr = through[:, j]; n = len(TH); dcell = int(math.ceil(.15 / (RA[j] * math.radians(.5))))
        near = np.zeros(n, bool)
        for s in range(-dcell, dcell + 1):
            near |= np.roll(thr, s)
        for i in np.nonzero(~near & isface[:, j])[0]:
            iv = intervals(Ay[i, j], Ao[i, j], [fi]); thick.append(iv[0][0] - iv[0][1] if iv else 0.0)
    web = min(thick) if thick else float("nan")
    row("A-web", web >= .70, f"face thickness through the web cores min {web:.3f} over {len(thick)} rays (>= 0.70)")
    cells = lobe & np.ones_like(lobe)
    gb = np.zeros_like(cells)
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            gb |= ~np.roll(np.roll(cells, di, 0), dj, 1)
    core_c = cells & ~gb
    rr = np.broadcast_to(RA[None, :], cells.shape)
    zb = core_c & ((rr < 5.85 - .03) | (rr > 6.20 + .03)); zd = core_c & (rr > 5.85 + .03) & (rr < 6.20 - .03)
    okb = zb & (first == wi) & (np.abs(face_front - firsty - .60) <= .05)
    fb = float(okb.sum() / max(zb.sum(), 1)); fd = float((zd & np.isin(first, silver)).sum() / max(zd.sum(), 1))
    dep = face_front - firsty[zb & (first == wi)]
    row("A-back-black", zb.sum() > 0 and fb >= .98, f"first backing hit the wheel well at 0.60 +- 0.05: {fb:.3f} of {int(zb.sum())} cells"
        f" (>= 0.98); depth median {np.median(dep) if len(dep) else float('nan'):.3f}")
    row("A-back-disc", zd.sum() > 0 and fd >= .98, f"r 5.85-6.20: silver first hit {fd:.3f} of {int(zd.sum())} cells (>= 0.98)")
    jo = np.full(len(TH), 9.0)
    for j in [int(np.argmin(np.abs(RA - r))) for r in (6.45, 6.55, 6.65)]:
        for i in range(len(TH)):
            w = intervals(Ay[i, j], Ao[i, j], [wi]); s = intervals(Ay[i, j], Ao[i, j], [x for x in (li, fi) if x >= 0])
            ov = max((min(a, c) - max(b, d) for a, b in w for c, d in s), default=-9.0)
            jo[i] = ov if jo[i] == 9.0 else max(jo[i], ov)
    row("A-joined", jo.min() >= .20 * F_D, f"well-to-lip/face axial overlap min {jo.min():.3f} at {TH[np.argmin(jo)]:.1f} deg (>= 0.204)")
    shallow = np.zeros_like(lobe)
    for q in range(K):
        shallow |= np.isin(Ao[:, :, q], silver) & (face_front - Ay[:, :, q] < .55)
    nsh = int((lobe & shallow).sum())
    row("A-through", nlobe == 5 and nsh == 0, f"lobe cells with silver within 0.55 of the face front: {nsh} of {int(lobe.sum())} (0); lobes {nlobe}")
    # ---------------------------------------------------------------- W3 / R1
    Dy, Do = R["D_y"][:, 0].reshape(len(TCAP), len(RCAP)), R["D_o"][:, 0].reshape(len(TCAP), len(RCAP))
    capm = Dy >= face_front + .075
    cap_r = np.array([RCAP[np.nonzero(c)[0].max()] if c.any() else np.nan for c in capm])
    csel = RA <= .85; cy = firsty[:, csel]
    flat_ = float(np.nanmax(cy) - np.nanmin(cy)); proud = float(np.nanmedian(cy) - face_front); cd = 2 * float(np.nanmedian(cap_r))
    row("L-cap", abs(cd - 1.96) <= .10 and flat_ <= .05 and abs(proud - .15) <= .05,
        f"cap diameter {cd:.3f} (1.96 +- 0.10); flatness {flat_:.4f} (<= 0.05); proud {proud:.4f} (0.15 +- 0.05)")
    hole = ~face_hit[:, RA < 3.90]
    row("L-solid", not hole.any(), f"rays at r < 3.90 missing the face object: {int(hole.sum())} (0)")
    inner_sil = []
    for i, n in enumerate(names):
        if cols[i] == "silver" and n not in (FACE, LIP, NUTS) and not n.endswith("brake disc"):
            d = np.hypot(V[n][:, 0] - hx, V[n][:, 2] - hz)
            if d.min() < 4.0:
                inner_sil.append(n)
    nf, _ = islands(T[FACE]) if FACE in T else (0, None); op = closed(T[FACE]) if FACE in T else -1
    row("L-comp", nf == 1 and op == 0 and not inner_sil, f"face islands {nf} (1), non-manifold edges {op} (0); other silver inside r 4.0: {inner_sil or 'none'}")
    st5 = []
    for s in range(5):
        Ey, Eo = R[f"E{s}_y"].reshape(len(PHI), len(RHO), K), R[f"E{s}_o"].reshape(len(PHI), len(RHO), K)
        b = math.radians(-54 + 72 * s); c0 = np.array([1.78 * math.cos(b), 1.78 * math.sin(b)])
        top = (Eo[:, :, 0] == fi) & (Ey[:, :, 0] >= face_front - .05)
        er = np.array([RHO[np.nonzero(~t_)[0].max() + 1] if (~t_).any() and np.nonzero(~t_)[0].max() + 1 < len(RHO) else np.nan for t_ in top])
        nut = np.isin(Eo[:, :, 0], silver) & ~top & (Eo[:, :, 0] != fi)
        nr = np.array([RHO[np.nonzero(t_)[0].max()] if t_.any() else np.nan for t_ in nut])
        pts = np.c_[c0[0] + er * np.cos(np.radians(PHI)), c0[1] + er * np.sin(np.radians(PHI))]
        ctr = np.nanmean(pts, axis=0) if np.isfinite(er).any() else np.array([np.nan, np.nan])
        ring_r = float(np.nanmedian(er)) if np.isfinite(er).any() else float("nan")
        an = (RHO >= .30) & (RHO <= .53)
        ann = Eo[:, an, 0]; dark = float(np.isin(ann, black).mean())
        depth = float(face_front - np.nanmedian(Ey[:, an, 0])); ntop = float(face_front - np.nanmedian(Ey[:, RHO <= .20, 0]))
        stock = []
        for i in range(0, len(PHI), 6):
            for j in np.nonzero(an)[0][::4]:
                iv = intervals(Ey[i, j], Eo[i, j], [fi])
                deep = [a - b_ for a, b_ in iv if a < face_front - .2]
                stock.append(max(deep) if deep else 0.0)
        st5.append(dict(ring_r=ring_r, nut_r=float(np.nanmedian(nr)) if np.isfinite(nr).any() else float("nan"), ctr=ctr,
                        dark=dark, depth=depth, ntop=ntop, stock=min(stock) if stock else float("nan"),
                        nring=int(np.isfinite(er).sum())))
    present = [s for s in st5 if s["nring"] >= .9 * len(PHI) and abs(s["depth"]) > .05]
    row("R1-count", len(present) == 5, f"{len(present)} lug rings (5)")
    rd = [2 * s["ring_r"] for s in st5]; nd = [2 * s["nut_r"] for s in st5]
    row("R1-ring", all(abs(v - 1.12) <= .04 for v in rd), "ring diameters " + " ".join(f"{v:.3f}" for v in rd) + " (1.12 +- 0.04)")
    row("R1-nut", all(abs(v - .54) <= .04 for v in nd), "nut diameters " + " ".join(f"{v:.3f}" for v in nd) + " (0.54 +- 0.04)")
    pcd = [2 * float(np.hypot(*s["ctr"])) for s in st5]
    ph = [((math.degrees(math.atan2(s["ctr"][1], s["ctr"][0])) - (-54 + 72 * k) + 180) % 360) - 180 for k, s in enumerate(st5)]
    row("R1-pcd", all(abs(v - 3.56) <= .10 for v in pcd) and all(abs(v) <= 4 for v in ph),
        "PCD " + " ".join(f"{v:.3f}" for v in pcd) + " (3.56 +- 0.10); phase error " + " ".join(f"{v:.2f}" for v in ph) + " deg (+- 4)")
    row("R1-depth", all(abs(s["depth"] - .35) <= .05 and abs(s["ntop"] - .10) <= .05 for s in st5),
        "ring floor " + " ".join(f"{s['depth']:.3f}" for s in st5) + " (0.35 +- 0.05); nut top " + " ".join(f"{s['ntop']:.3f}" for s in st5) + " (0.10 +- 0.05)")
    row("R1-dark", all(s["dark"] >= .80 for s in st5), "black first hit in the ring annulus " + " ".join(f"{s['dark']:.3f}" for s in st5) + " (>= 0.80)")
    webs = []
    for k in range(5):
        a, b = st5[k], st5[(k + 1) % 5]
        webs.append(float(np.hypot(*(a["ctr"] - b["ctr"])) - a["ring_r"] - b["ring_r"]))
    row("R1-web", min(webs) >= .80, "webs " + " ".join(f"{v:.3f}" for v in webs) + " (>= 0.80)")
    land = [float(np.hypot(*s["ctr"]) - s["ring_r"] - np.nanmedian(cap_r)) for s in st5]
    row("R1-land", min(land) >= .20, "ring-to-cap land " + " ".join(f"{v:.3f}" for v in land) + " (>= 0.20)")
    row("R1-stock", all(s["stock"] >= .85 for s in st5), "face stock behind the ring floors " + " ".join(f"{s['stock']:.3f}" for s in st5) + " (>= 0.85)")
    sol = []
    if FLOORS in T and NUTS in T:
        nfl, lf = islands(T[FLOORS]); nnu, ln = islands(T[NUTS])
        fl = [V[FLOORS][lf == k] for k in range(nfl)]; nu = [V[NUTS][ln == k] for k in range(nnu)]
        for f_ in fl:
            c = f_[:, [0, 2]].mean(axis=0); rad = np.hypot(f_[:, 0] - c[0], f_[:, 2] - c[1]).max()
            rel = c - np.array([hx, hz]); s = min(st5, key=lambda s: np.hypot(*(s["ctr"] - rel)))
            sol.append(("floor seat", rad - s["ring_r"]))
            q = min(nu, key=lambda n_: np.hypot(*(n_[:, [0, 2]].mean(axis=0) - c))) if nu else None
            if q is not None:
                sol.append(("nut root", min(-f_[:, 1].min(), -q[:, 1].min()) - max(-f_[:, 1].max(), -q[:, 1].max())))
        ok = nfl == 5 and nnu == 5 and all((v >= .01 if k == "floor seat" else v >= .15) for k, v in sol)
        txt = f"floor islands {nfl}, nut islands {nnu} (5 / 5); floor seat under the face min {min(v for k, v in sol if k == 'floor seat'):.3f} (>= 0.01);" \
              f" nut root min {min((v for k, v in sol if k == 'nut root'), default=float('nan')):.3f} (>= 0.15)"
    else:
        ok, txt = False, f"missing {FLOORS if FLOORS not in T else NUTS}"
    row("R1-solids", ok, txt)
    diag += [f"hub ({hx:.5f}, {hz:.5f}); lip tip |y| {tip:.5f}; face front |y| {face_front:.5f}; tyre r {tyre_r:.4f}",
             "window widths at r 4.2/4.5/5.0/5.8 (mean): " + " / ".join(f"{np.nanmean(at(W, r)):.2f}" for r in (4.2, 4.5, 5.0, 5.8))]
    return rows, diag


# ------------------------------------------------------------------------------------------------------- controls
S_TYRE = 'rings(f"{L} {n} tyre",lathe_rows([(o,C5_TR(r)) for o,r in C5_TYRE],[math.radians(d) for d in ang]),g,"black",loop=True)'
S_LIP = "C5_LIP=[(1.75,6.274),(1.75,7.12),(2.78,7.12),(2.83,6.95),(2.86,6.85),(2.86,6.274)]"
S_FACE = "C5_FACE=[(.940,0.0),(.940,3.725),(1.733,3.725),(1.733,6.50),(2.566,6.50),(2.566,.961),(2.713,.961),(2.713,0.0)]"
S_DISC = "C5_DISC=(5.85/FIN,6.20/FIN,1.733-.40/FIN,.60/FIN)"
S_WIN = "C5_WIN=[(4.118,.2356),(4.412,.2967),(4.902,.3316),(5.784,.3316)]"
S_WINR = "C5_WIN_R,C5_WIN_RC=(3.922,6.127),(.294,.392)"
S_LUG = "C5_LUG=(1.78/FIN,.56/FIN,.27/FIN,.35/FIN,.45/FIN,.10/FIN)"
S_WINPRISM = "        prism([(p.x*cos(a)-p.y*sin(a),p.x*sin(a)+p.y*cos(a)) for p in win],1.60,2.70)"
S_LUGAPP = "b=a+pi/5; c=(pr*cos(b),pr*sin(b)); lugs.append(c)"
S_POCKET = "        prism(circ(c,rr),floor-fl,2.80)"
S_FLOORS = '    cyls(f"{L} {n} lug floors",lugs,rr+.02,floor-fl-.02,floor,"black")'
S_NUTS = '    cyls(f"{L} {n} wheel nuts",lugs,nr,floor-.20,front-nb,"silver")'
S_WELL = '    rings(f"{L} {n} wheel well",lathe_rows(C5_WELL,uni),g,"black",loop=True)'
S_BARE = "    def bare(name,v,f):"
S_HW = "def c5_hw(r):"
FLUSH = "C5_FACE=[(.940,0.0),(.940,3.725),(1.733,3.725),(1.733,6.50),(2.566,6.50),(2.566,.961),(2.5661,.961),(2.5661,0.0)]"
LINEAR = """def c5_hw(r):
    k=C5_WIN
    if r<=k[0][0]: return k[0][1]+(r-k[0][0])*(k[1][1]-k[0][1])/(k[1][0]-k[0][0])
    for (a,u),(b,v) in zip(k,k[1:]):
        if r<=b: return u+(v-u)*(r-a)/(b-a)
    return k[-1][1]
def _c5_hw_monotone(r):"""
PLATES = S_FLOORS + """
    import bmesh as _bm
    pv,pf=[],[]
    for j in range(5):
        a=-pi/2+2*pi*j/5; bm=_bm.new()
        f=bm.faces.new([bm.verts.new((p.x*cos(a)-p.y*sin(a),p.x*sin(a)+p.y*cos(a),0)) for p in win])
        _bm.ops.inset_region(bm,faces=[f],thickness=.05/FIN,use_even_offset=True)
        Q=[(v.co.x,v.co.y) for v in f.verts]; bm.free(); b=len(pv); m=len(Q)
        for o in (front-.80/FIN,front-.60/FIN): pv.extend((x+u,s*(23.6+o),HUB_Z+w) for u,w in Q)
        pf.extend([b+i,b+(i+1)%m,b+m+(i+1)%m,b+m+i] for i in range(m)); pf.append(list(range(b+m-1,b-1,-1))); pf.append(list(range(b+m,b+2*m)))
    mesh(f"{L} {n} wheel well",pv,pf,g,"black",smooth=False)"""
D = "math.radians"
VARIANTS = {
    "poly96": ([(S_TYRE, S_TYRE.replace("[math.radians(d) for d in ang]", "[2*pi*j/96 for j in range(96)]"))], ["W1-contact"], "the 96-node tyre polygon"),
    "fullround": ([(S_TYRE, 'rings(f"{L} {n} tyre",[[(x+r*cos(a),s*(23.6+o),HUB_Z+r*sin(a)) for o,r in [(o,C5_TR(r)) for o,r in C5_TYRE]]'
                    ' for a in [math.radians(d) for d in ang]],g,"black",loop=True)')], ["W1-low"], "a full-round tyre through the bed"),
    "lipgap": ([(S_LIP, "C5_LIP=[(1.75,6.274),(1.75,6.912-.05/FIN),(2.86,6.912-.05/FIN),(2.86,6.274)]")], ["W1-bead"], "a lip 0.05 clear of the tyre"),
    "sliver": ([(S_LIP, "C5_LIP=[(1.75,6.912-.30/FIN),(1.75,6.912),(2.86,6.912),(2.86,6.912-.30/FIN)]")], ["W1-bead"], "a lone 0.30 sliver lip"),
    "lobes69": ([(S_WINR, "C5_WIN_R,C5_WIN_RC=(3.922,6.9/FIN),(.294,.392)")], ["A-ring"], "lobes to r 6.9"),
    "lobes4": ([(S_WINPRISM, S_WINPRISM.replace("        prism(", "        if j<4: prism("))], ["A-count"], "4 lobes"),
    "plates": ([(S_WELL, "    pass"), (S_DISC, "C5_DISC=None"), (S_FLOORS, PLATES)], ["A-joined"], "black plates at 0.60, 0.05 clear of the face"),
    "face069": ([(S_FACE, S_FACE.replace("(1.733,3.725),(1.733,6.50)", "(2.566-.69/FIN,3.725),(2.566-.69/FIN,6.50)"))], ["A-web"], "a face 0.69 thick"),
    "proud050": ([(S_FACE, S_FACE.replace("(2.566,6.50),(2.566,.961),(2.713,.961),(2.713,0.0)", "(3.35,6.50),(3.35,.961),(3.497,.961),(3.497,0.0)")),
                  (S_WINPRISM, S_WINPRISM.replace("1.60,2.70", "1.60,3.60")), (S_POCKET, S_POCKET.replace("2.80", "3.70"))], ["A-recess"], "a face 0.50 proud"),
    "w41": ([(S_WIN, f"C5_WIN=[(4.118,.2356),(4.412,.2967),(4.902,{D}(20.5)),(5.784,{D}(20.5))]")], ["A-width"], "41 deg at r 5.0"),
    "fb12": ([(S_WINR, "C5_WIN_R,C5_WIN_RC=(3.922,6.15/FIN),(.294,.392)"),
              (S_WIN, f"C5_WIN=[(4.118,.2356-{D}(1)),(4.412,.2967-{D}(1)),(4.902,.3316-{D}(1)),(5.784,.3316-{D}(1))]")], ["A-area"], "fallbacks 1 + 2 (0.203)"),
    "plus3": ([(S_WIN, f"C5_WIN=[(4.118,.2356+{D}(1.5)),(4.412,.2967+{D}(1.5)),(4.902,.3316+{D}(1.5)),(5.784,.3316+{D}(1.5))]")], ["A-area"], "the table +3 deg"),
    "critic40": ([(S_WIN, f"C5_WIN=[(4.118,{D}(20)),(4.412,{D}(20)),(4.902,{D}(20)),(5.784,{D}(20))]"),
                  (S_WINR, "C5_WIN_R,C5_WIN_RC=(3.922,6.9/FIN),(.294,.392)")], ["A-area"], "the critic's base windows, 40 deg to r 6.9"),
    "linear": ([(S_HW, LINEAR)], ["A-kink"], "the linear width table"),
    "disc450": ([(S_DISC, "C5_DISC=(4.50/FIN,6.20/FIN,1.733-.40/FIN,.60/FIN)")], ["A-back-black"], "a disc from r 4.50"),
    "nodisc": ([(S_DISC, "C5_DISC=None")], ["A-back-disc"], "no disc"),
    "silverfloor": ([(S_LUG, "C5_LUG=(1.77/FIN,.29/FIN,.27/FIN,.32/FIN,.45/FIN,.10/FIN)"), (S_POCKET, "        prism(circ(c,rr),front-dp,2.80)"),
                     (S_FLOORS, "    pass"), (S_NUTS, "    pass")], ["R1-dark"], "the c5-final 0.58 silver-floor recesses"),
    "nutless": ([(S_NUTS, "    pass")], ["R1-nut"], "nut-less rings"),
    "studs4": ([(S_LUGAPP, "b=a+pi/5; c=(pr*cos(b),pr*sin(b)); (lugs.append(c) if j<4 else None)"),
                (S_POCKET, "        if j<4: prism(circ(c,rr),floor-fl,2.80)")], ["R1-count"], "4 studs"),
    "dots030": ([(S_LUG, "C5_LUG=(1.78/FIN,.15/FIN,.10/FIN,.35/FIN,.45/FIN,.10/FIN)")], ["R1-ring"], "0.30 dots"),
    "painted": ([(S_POCKET, "        pass"), (S_FLOORS, '    cyls(f"{L} {n} lug floors",lugs,rr,front-.02,front+.02,"black")'),
                 (S_NUTS, "    pass")], ["R1-depth"], "painted studs"),
    "web079": ([(S_LUG, "C5_LUG=(1.78/FIN,.651/FIN,.27/FIN,.35/FIN,.45/FIN,.10/FIN)")], ["R1-web"], "rings 1.30 across (web 0.79)"),
    "land019": ([(S_FACE, S_FACE.replace("(2.566,.961),(2.713,.961)", "(2.566,1.03/FIN),(2.713,1.03/FIN)"))], ["R1-land"], "a cap leaving a 0.19 land"),
    "stock070": ([(S_FACE, S_FACE.replace("(.940,0.0),(.940,3.725)", "(2.566-1.50/FIN,0.0),(2.566-1.50/FIN,3.725)"))], ["R1-stock"], "0.70 of stock"),
    "depth015": ([(S_LUG, "C5_LUG=(1.78/FIN,.56/FIN,.27/FIN,.15/FIN,.45/FIN,.10/FIN)")], ["R1-depth"], "rings 0.15 deep"),
    "flushcap": ([(S_FACE, FLUSH)], ["L-cap"], "a flush cap"),
    "coins": ([(S_FACE, FLUSH), (S_FLOORS, S_FLOORS + '\n    cyls(f"{L} {n} centre cap",[(0,0)],.961,2.5661,2.713,"silver",64)')], ["L-comp"],
              "two coplanar coins"),
    "capgap": ([(S_FACE, FLUSH), (S_FLOORS, S_FLOORS + '\n    cyls(f"{L} {n} centre cap",[(0,0)],.961,2.5661+.05/FIN,2.713,"silver",64)')], ["L-comp"],
               "a 0.05 air gap under the cap"),
    "floatcap": ([(S_FACE, FLUSH), (S_BARE, "    prism(circ((0,0),1.0),0.5,2.8)\n" + S_BARE),
                  (S_FLOORS, S_FLOORS + '\n    cyls(f"{L} {n} centre cap",[(0,0)],.961,2.5661+.05/FIN,2.713,"silver",64)')], ["L-comp", "L-solid"],
                 "a floating cap over a missing centre"),
    "slit": ([(S_BARE, "    prism([(2.4,-.05),(3.4,-.05),(3.4,.05),(2.4,.05)],0.5,2.8)\n" + S_BARE)], ["L-solid"], "an open slit in the hub"),
}
FF, FB, TIPO = 2.566 * F_D, 1.733 * F_D, 2.86 * F_D   # face front / back and lip tip, about the hub plane
FILL = {"op": "add", "name": "L front ctl fill", "colour": "silver", "prof": [[FB, 3.90], [FB, 6.30], [FF, 6.30], [FF, 3.90]]}
MUTANTS = {
    "base": ("base", [], ["W1-lip", "W1-side", "A-count", "L-cap", "R1-count"], "the c4 wheel"),
    "hiddenring": ("base", [{"op": "add", "name": "L front ctl hidden ring", "colour": "silver", "prof": [[-1.5, 6.35], [-1.5, 7.05], [-1.0, 7.05], [-1.0, 6.35]]}],
                   ["W1-lip"], "c4 with a lip ring to r 7.05 hidden behind the rubber"),
    "hubmove": ("cand", [{"op": "move", "rx": ".", "d": [.01, 0, 0]}], ["W1-stance"], "the wheel moved 0.01"),
    "fill": ("cand", [FILL], ["A-through"], "a flush silver fill"),
    "decal": ("cand", [FILL, {"op": "add", "name": "L front ctl decal", "colour": "black", "prof": [[FF, 3.95], [FF, 6.25], [FF + .01, 6.25], [FF + .01, 3.95]]}],
              ["A-through", "A-back-black"], "a black decal on a solid face"),
    "race": ("cand", [{"op": "add", "name": "L front ctl race", "colour": "silver", "prof": [[FF - .30, 3.90], [FF - .30, 6.30], [FF - .10, 6.30], [FF - .10, 3.90]]}],
             ["A-back-black"], "a silver race 0.10 behind the face front"),
    "dome": ("cand", [{"op": "add", "name": "L front ctl dome", "colour": "silver",
                       "prof": [[FF - .1, .001], [FF - .1, 1.96], [FF + .30, 1.96], [FF + .40, 1.80], [FF + .44, 1.2], [FF + .45, .001]]}], ["L-cap"], "a dome reinserted"),
}


def build_variant(name, scratch):
    reps = VARIANTS[name][0]; src = (SCRIPTS / "build.py").read_text()
    for old, new in reps:
        if src.count(old) != 1:
            raise SystemExit(f"variant {name}: '{old[:60]}' found {src.count(old)} times")
        src = src.replace(old, new)
    out = Path(scratch) / name; blend = out / "Exterior-study.blend"; h = hashlib.sha256(src.encode()).hexdigest()
    if blend.exists() and (out / "variant.sha256").exists() and (out / "variant.sha256").read_text() == h:
        return blend
    out.mkdir(parents=True, exist_ok=True); tmp = SCRIPTS / f"build_wpctl_{name}_tmp.py"; tmp.write_text(src)
    try:
        env = dict(os.environ, ANTARES_OUT=str(out)); env.setdefault("TMPDIR", "/Volumes/BigMac_Ext/antares_tmp/tmp")
        r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(tmp), "--", "--shell-only"],
                           capture_output=True, text=True, env=env)
        (out / "build.log").write_text(r.stdout + r.stderr)
        if r.returncode or not blend.exists():
            raise SystemExit(f"variant {name} build failed; see {out / 'build.log'}")
    finally:
        tmp.unlink(missing_ok=True)
    (out / "variant.sha256").write_text(h)
    return blend


def run_control(name, a):
    try:
        if name in VARIANTS:
            blend, mut, must, what = build_variant(name, a.scratch), [], VARIANTS[name][1], VARIANTS[name][2]
        else:
            src, mut, must, what = MUTANTS[name]; blend = a.base if src == "base" else a.blend
        meta, R = run_worker(blend, Path(a.scratch) / "probe" / name, mut)
        rows, _ = rows_of(meta, R); res = {r[0]: r for r in rows}
        failed = [m for m in must if not res[m][1]]
        return name, what, must, failed, [res[m][2] for m in must]
    except SystemExit as e:
        return name, str(e), [], [], []


def main():
    if "--worker" in sys.argv:
        worker(sys.argv[sys.argv.index("--worker") + 1]); return
    ap = argparse.ArgumentParser()
    ap.add_argument("--blend", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--controls", action="store_true"); ap.add_argument("--base"); ap.add_argument("--scratch")
    ap.add_argument("--only", help="comma list of controls"); ap.add_argument("-j", type=int, default=3)
    a = ap.parse_args(); out = Path(a.out)
    meta, R = run_worker(a.blend, out)
    rows, diag = rows_of(meta, R); ok = all(r[1] for r in rows)
    rep = {"blend": str(a.blend), "blend_sha256": sha(a.blend), "rows": [{"id": i, "pass": p, "value": t} for i, p, t in rows], "diag": diag}
    lines = [f"# wheel_probe: {'PASS' if ok else 'FAIL'}", "", f"blend {a.blend} sha {rep['blend_sha256'][:12]}", "",
             "| Row | Result | Measured |", "|---|---|---|"] + [f"| {i} | {'PASS' if p else 'FAIL'} | {t} |" for i, p, t in rows]
    lines += ["", "Diagnostics:"] + [f"- {d}" for d in diag]
    ctl_ok = True
    if a.controls:
        names = [*MUTANTS, *VARIANTS] if not a.only else a.only.split(",")
        with ThreadPoolExecutor(a.j) as ex:
            res = list(ex.map(lambda n: run_control(n, a), names))
        lines += ["", "## Negative controls (each must FAIL its named row)", "", "| Control | What | Must fail | Result | Measured |", "|---|---|---|---|---|"]
        rep["controls"] = []
        for name, what, must, failed, vals in res:
            good = bool(must) and set(failed) == set(must); ctl_ok &= good
            lines.append(f"| {name} | {what} | {', '.join(must)} | {'FAILS as required' if good else 'DID NOT FAIL: ' + ', '.join(sorted(set(must) - set(failed))) if must else 'ERROR'} | {' / '.join(vals)} |")
            rep["controls"].append({"name": name, "what": what, "must_fail": must, "failed": failed, "values": vals, "ok": good})
    (out / "report.json").write_text(json.dumps(rep, indent=1)); (out / "report.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if ok and ctl_ok else 1)


if __name__ == "__main__":
    main()
