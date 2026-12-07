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
  Seam-wall mask (fold witness only; r18/c3/i3/ruling-fold2.md 1): the gap of a wing face is the distance from its
  centroid along its horizontal outward normal (|n_z| <= 0.70) to `Bonnet skin` (ray <= 1.0); the median gap is taken
  over the wing faces with centroid x -67.0..-60.0. A face with gap <= 0.45 and within +-0.05 of that median is the
  shut-line wall; an edge touching such a face is masked (count and largest jump reported). Seated plus seam-masked
  edges <= 13 per side; seated masked edges stay <= 30 deg. Controls: the seam lip is masked (positive); the bonnet
  moved +0.15 aft at |y| 21.5 and a 30 deg kink on the skin at (-66.85, +-22.2) must FAIL the fold row.
  Lead deferrals (ruling-fold2.md 3, ref/inherited_fails.json "deferrals" / "item3"): a failing row listed there stays
  FAIL in the report but does not fail its subitem while it is found once, sees >= 3 faces and its largest jump (unmasked,
  seated or seam-masked) is <= the ruled max; otherwise the subitem FAILS.
P7 subitems: (a) outer sections + radius + fold jump; (b) notch jump; (c) inner sections + residual + lump + swage.
Inner box (c) rows (r18/c3/i3c/ruling-c1.md 1; they replace the generic section, residual and lump rows there):
(c-T) trough = min(left max, right max) - local min <= 0.010 on every V y, V x and N section (1.0 mm ends excluded);
(c-E) V y <= 2 curvature extrema and inflections <= c2 + 1, V x and N counts <= max(1, x66u); (c-R) residual <= 0.06 at
centres > 1.25 from the swage crest line (frozen from build.py@36c1f49 `bonnet_swage`); (c-L) lump <= 0.2533 on V y
sections at x >= -64; (c-S) at V y -63..-61 the swage step: depth (inner line - outer line at the crest, lines over
crest -2.0..-1.1 and +1.1..+2.0) >= 0.25, 10-90 % width <= 2.2, y50 within 0.25 of x66u. Frozen numbers (c2 V y
inflections, x66u V x / N counts, x66u y50, c2 and x66u deepest troughs) in ref/item3_gate.json "c_rows"
(`--freeze-c --c2-blend <c2> --blend <x66u>`). (c) is DEFERRED OPEN (ruling-c2.md 3; kind "c" in `defer`): each failing
x66u row is capped at trough <= x66u + 0.002 at the same site +-0.25, counts <= x66u; (c-R) <= x66u + 0.005 inside the
T_KEYS S band (x <= -66.5, |y| 9.5-13.25) and outside it; (c-S) is never deferred.
(c) controls (ruling-c1.md 2, ruling-c2.md 1/3; a row fails outright when it has no deferral or breaks its cap): c2 and
x66u fail (c-T) (frozen); +0.08 s0.5 bump at (-63.5, +-13.5) -> (c-R) or (c-T); -0.05 s0.5 dent at (-66, +-10.25) ->
(c-T); the swage removed, its crest moved +0.5, its step widened to 3.0 -> (c-S); a +0.010 s0.3 inflection bump at |y| 9.75 on V y -63
-> (c-E) counts above its x66u cap; the deferred V y -65 trough deepened 0.010 at |y| 11.75 and a +0.08 s0.5 bump at (-67.5, +-12.0) -> their caps.
Controls (--controls, each must FAIL its named row): +0.10 sigma 0.50 bump at (-64.5, +-24.0) outer -> the residual's response at the point (bumped minus base; the residual is linear in z, and the c2 base
carries its own defects there) > 0.06; a 50 deg kink and a 0.10 pin-prick at the notch -> notch jump; the wrong object
(`Bonnet skin` read as the outer box) and samples removed (wing faces within 1.0 of (-64.5, 24.0)) -> coverage;
synthetic true circles (6 and 24 facets) at beta 0/10/15/20/25: r 0.30 and r 0.75 FAIL the radius row, r 0.48 and
r 0.52 PASS, r 0.45 and r 0.60 read within +-0.03; beta 35 FAILS (ruling-3a.md 1); a short run ending in a -50 deg
drop: r 0.30 FAILS, r 0.48 PASSES, and a run whose 15 deg tangent falls past its end FAILS (addendum 3).
Lead amendments (r18/c3/i3/lead-gates.md): the base residual at each bump point <= 0.03 and the bumped residual > 0.06
absolute as well as in response (window constants frozen); the outer lump reports its longest run and is read once a run
reaches 6.0; a jump row whose mask removes > 13 edges or any edge > 30 deg FAILS pending the lead's review with an image.
Shoulder rows (r18/c3/i3/ruling-a.md 1, outer V y sections): onset = the first |y| >= 25.0 where the outboard descent
passes 15 deg, judged against the c2 onset frozen in ref/item3_gate.json ("onset", `--freeze-onset`) +-0.25; the residual
support stops 0.5 before the onset; roll = onset ... 27.0 on the exact mesh polyline: monotone, no inflection (turns over
1 deg changing sign), largest facet-to-facet turn <= 30 deg. Trough (ruling-a3.md 3, OPEN): the residual on the quarter
section |y| 24.75 over x -64.5..-63.5, all 5 samples, target <= 0.03.
Deferral kinds (ruling-a.md 4, ruling-a2.md, ruling-a3.md, ruling-a4.md), see `defer`: V/N rows by amplitude cap (an
entry above 0.06 needs `above_res_max`), counts no higher than c2, no lost samples and, where given, the N-row dip (fill
depth: the smaller neighbouring maximum minus the minimum on the mesh polyline) <= `dip_max`; roll rows by largest turn
<= max, monotone, inflections no more than and within 0.10 of the ruled positions; trough <= max <= 0.05. Entries with a
"type" are c3 trades (ruling-a4.md) with their cause and an A target.
Deferral controls (ruling-a2.md 5, ruling-a4.md): each cap must FAIL when pushed past it: an added inflection pair on the
middle inherited roll entry and on every traded one, a +0.3 deg turn at the first facet after the onset on every traded
one, N amp +0.010, V amp +0.002 at the recorded `amp_at`, dip +0.006. ruling-a3 controls: a bump at (-64.5, +-25.0), a
-0.08 dent at +-24.75 and a -0.02 trough dent at (-64.0, +-24.5); a 0.06 dip at |y| 25.5 and an onset moved +0.40 must
FAIL; the crisp-roll variant (onset 26.3) on the real rows must PASS.
Strict x -66 roll (ruling-a6.md 3): the two `roll V y x -66` deferrals are removed; the row is strict (<= 30 deg, monotone,
no inflection; x66u 27.5 deg, 0 inflections) and must FAIL with an added inflection pair at |y| 26.2/26.25 (curve points at
26.2 and 26.30, a 0.006 dip at 26.25) and with the
turn at the first facet after the onset pushed to 30.5 deg.
Tongue groove row (ruling-a6.md 4, ruling-a7.md; subitem a): `{s} wing front top` skin grid (vertex r*11+c, rows 0-3,
11 columns, verified by its quads or the row FAILS), faces between vertex columns 5-9: (a) no face normal z < -0.20
(normals oriented so the median z over rows 0-3 is positive), (b) the dihedral across the row lines <= 37.0 deg.
Frozen in ref/item3_gate.json "tongue" (`--freeze-tongue --nb2-row1 <json>` on c2): c2 13.94 deg / -0.069 (positive).
Controls: nb2's row 1 heights must FAIL the row; row 1 columns 6-8 moved 0.06 along the inward normal must FAIL the row
(G1) and 0.10 must FAIL (b) (G2).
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
INH = HERE.parent.parent / "ref" / "inherited_fails.json"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
STEP, K, EPS2, EPS3, SEC = 0.25, 2, 2e-3, 5e-3, 0.5
EDGE_X, KAPPA, RES_MAX, RES_WIN, RES_GAP, RES_EDGE = 1.0, 0.2533, 0.06, 2.0, 1.0, 0.5
R_LO, R_HI, JUMP_MAX, MASK_D = 0.45, 0.60, 30.0, 0.06
R_OPEN, R_OPEN_MIN, BETA_RANGE = (0.25, 1.25, 1.75, 4.25, 4.75, 5.25), 0.30, (-10.0, 30.0)   # ruling-3a.md 1-2
SHORT_DROP = -30.0                           # ruling-3a.md addendum 3: a seam drop steeper than this ends a short run
BASE_AT_BUMP, MASK_MAX_N = 0.03, 13          # lead-gates.md: base residual at a bump point; masked edges per witness
ONSET_FROM, ONSET_DEG, ONSET_BAND, ROLL_STEP_MAX, ROLL_END = 25.0, 15.0, 0.25, 30.0, 27.0   # ruling-a.md 1
TROUGH_Y, TROUGH_X, TROUGH_TARGET, TROUGH_CAP = 24.75, (-64.5, -63.5), 0.03, 0.05   # ruling-a3.md 3: the OPEN trough
ROLL_TURN_SLACK, ROLL_INFL_MOVE = 0.5, 0.10   # ruling-a2.md 1: deferred roll rows, largest turn <= c2 + 0.5, inflections within 0.10
CAMS = ["photo-front", "photo-side", "photo-rear-left", "photo-rear-right", "owner-corner", "owner-front",
        "owner-front34-high", "owner-high-front", "owner-side"]
SIDES = (("R", 1), ("L", -1))
BOX = {"outer": ((-68.0, -62.0), (20.0, 27.0)), "inner": ((-71.5, -61.0), (8.5, 14.5))}
WIT = {"notch": (-62.700, 25.314, 24.431), "fold": (-67.165, 21.941, 23.113)}
BUMP = {"outer": (-64.5, 24.0), "inner": (-64.0, 12.0)}
SEAT = ("indicator top landing", "headlamp top landing", "lamp surround")
GAP_OBJ, GAP_ACROSS, GAP_BAND, GAP_X, GAP_NZ, GAP_RAY = "Bonnet skin", 0.45, 0.05, (-67.0, -60.0), 0.70, 1.0   # ruling-fold2 1
TG_COLS, TG_NZ, TG_DIH = (5, 9), -0.20, 37.0   # ruling-a6.md 4: tongue window (vertex columns), min normal z, max dihedral
STRICT_ROLL = {"roll V y x -66": {"pair": (26.2, 26.25), "turn": 30.5}}   # ruling-a6.md 3: replacement controls
C_TROUGH, C_EXT_VY, C_REXCL, C_LUMP_X = 0.010, 2, 1.25, -64.0                # ruling-c1.md 1: (c-T), (c-E), (c-R), (c-L)
C_SWAGE_X, C_SWAGE_DEPTH, C_SWAGE_W, C_SWAGE_MOVE = (-63.0, -61.0), 0.25, 2.2, 0.25   # ruling-c1.md 1 (c-S)
C_FIT_IN, C_FIT_OUT, C_SPAN = 1.1, 2.0, 1.5   # (c-S) read: side lines over crest -2.0..-1.1 and +1.1..+2.0, fractions over +-1.5
C_BUMP, C_DENT = ((-63.5, 13.5), 0.08), ((-66.0, 10.25), -0.05)              # ruling-c1.md 2: (c) bump and dent, s 0.50
C_PAIR_SEC, C_PAIR_Y, C_PAIR_H = "V y x -63", 9.75, 0.010                    # ruling-c1.md 2: the added inflection pair (ruling-c2.md 3: a calm stretch of a deferred section)
C_SITE, C_BAND_X, C_BAND_Y = 0.25, -66.5, (9.5, 13.25)   # ruling-c2.md 1, 3: trough site +-0.25; the T_KEYS S band (x <= -66.5)
C_RBUMP, C_TPUSH = ((-67.5, 12.0), 0.08), ("V y x -65", 11.75, 0.010)       # ruling-c2.md 1, 3: cap controls


def obj_of(box, s):
    return f"{s} wing front top" if box == "outer" else "Bonnet skin"


def st(a, b, h=STEP):
    return [round(a + h * i, 4) for i in range(int(round((b - a) / h)) + 1)]


def tongue_normals(G):
    """ruling-a6.md 4: face normals of the 4 x 11 tongue skin grid (face (r, c) = rows r..r+1, columns c..c+1), oriented so
    the median normal z over skin rows 0-3 is positive (the outward side)."""
    N = {}
    for r in range(3):
        for c in range(10):
            a, b, cc, d = G[r, c], G[r, c + 1], G[r + 1, c + 1], G[r + 1, c]
            n = np.cross(b - a, d - a) + np.cross(d - cc, b - cc)
            N[(r, c)] = n / (np.linalg.norm(n) + 1e-30)
    sg = 1.0 if np.median([n[2] for n in N.values()]) > 0 else -1.0
    return {k: sg * v for k, v in N.items()}


def read_tongue(G):
    """ruling-a6.md 4: over the faces between vertex columns 5-9, (a) the lowest normal z and (b) the largest dihedral
    across the row lines (faces of adjacent rows)."""
    N = tongue_normals(np.asarray(G, float))
    fc = range(TG_COLS[0], TG_COLS[1])
    nz = min((float(N[(r, c)][2]), (r, c)) for r in range(3) for c in fc)
    dh = max((math.degrees(math.acos(max(-1.0, min(1.0, float(N[(r - 1, c)] @ N[(r, c)]))))), (r, c))
             for r in (1, 2) for c in fc)
    return {"dihedral": round(dh[0], 2), "dihedral_at": list(dh[1]), "min_nz": round(nz[0], 3), "nz_at": list(nz[1]),
            "ok_a": nz[0] >= TG_NZ, "ok_b": dh[0] <= TG_DIH}


def tongue_groove(G, d, cols=(6, 7, 8)):
    """ruling-a7.md: row 1 at the given columns moved d along the inward surface normal (the mean of its four faces)."""
    G = np.asarray(G, float).copy()
    N = tongue_normals(G)
    for c in cols:
        n = sum(N[k] for k in ((0, c - 1), (0, c), (1, c - 1), (1, c)))
        G[1, c] -= d * n / np.linalg.norm(n)
    return G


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
        elif op["op"] == "shift":
            cx, cy = op["c"]
            d = np.hypot(V[:, 0] - cx, V[:, 1] - cy)
            t = np.clip((2 * op["r"] - d) / op["r"], 0.0, 1.0)
            V += np.outer(t * t * (3 - 2 * t), np.array(op["d"], float))
        elif op["op"] == "delete":
            cx, cy = op["c"]
            mesh[op["obj"]][1] = [f for f in F if math.hypot(*(V[f].mean(0)[:2] - (cx, cy))) > op["r"]]
        elif op["op"] == "groove":                       # ruling-a.md 2: a dip along x at y = c (signed)
            V[:, 2] -= op["a"] * np.exp(-((V[:, 1] - op["c"]) ** 2) / (2 * op["s"] ** 2))
        elif op["op"] == "yshift":                       # ruling-a.md 2: everything outboard of |y| y0 moves d outboard
            sg = 1.0 if op["side"] > 0 else -1.0
            t = np.clip((sg * V[:, 1] - (op["y0"] - op["w"])) / op["w"], 0.0, 1.0)
            V[:, 1] += sg * op["d"] * t * t * (3 - 2 * t)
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
    bsub = [t for t, o in enumerate(own) if o == GAP_OBJ]
    bb = BVHTree.FromPolygons(TT[bsub].reshape(-1, 3).tolist(), np.arange(len(bsub) * 3).reshape(-1, 3).tolist()) \
        if bsub else None

    def gaps_of(V, F):
        """Gap across the shut line: from each face centroid along its horizontal outward normal to `Bonnet skin`."""
        g = []
        for f in F:
            a = V[f]; v = np.zeros(3)
            for i in range(len(f)):
                v += np.cross(a[i], a[(i + 1) % len(f)])
            v /= np.linalg.norm(v) + 1e-30
            h = np.array([v[0], v[1], 0.0]); hn = float(np.linalg.norm(h))
            if bb is None or abs(v[2]) > GAP_NZ or hn < 1e-6:
                g.append(None); continue
            h /= hn
            loc, _, _, d = bb.ray_cast(Vector(a.mean(0) + h * 1e-4), Vector(h), GAP_RAY)
            g.append(None if loc is None else float(d) + 1e-4)
        return g
    for n, (V, F) in mesh.items():
        lo, hi = np.array(job["roi"][n][0]), np.array(job["roi"][n][1])
        grid = None
        if n.endswith("wing front top"):            # ruling-a6.md 4: the tongue skin grid, rows 0-3 x 11 columns
            fs = {frozenset(f) for f in F}
            gok = len(V) >= 44 and all(frozenset((r * 11 + c, r * 11 + c + 1, (r + 1) * 11 + c + 1, (r + 1) * 11 + c)) in fs
                                       for r in range(3) for c in range(10))
            grid = {"grid": V[:44].tolist() if len(V) >= 44 else None, "grid_ok": bool(gok)}
        seam_med = None
        if n.endswith("wing front top"):
            gall = gaps_of(V, F)
            band = [d for f, d in zip(F, gall) if d is not None and GAP_X[0] <= V[f].mean(0)[0] <= GAP_X[1]]
            seam_med = [float(np.median(band)) if band else None, len(band)]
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
        if seam_med is not None:
            out["named"][n]["gap"] = gaps_of(V, F); out["named"][n]["gap_median"] = seam_med
        if grid is not None:
            out["named"][n].update(grid)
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


def onset_of(cs, zs):
    """ruling-a.md 1: the shoulder onset of an outer V y run, the first |y| >= 25.0 where the descent outboard passes
    15 deg (segment slopes at their midpoints, the crossing interpolated between them); None if it never does."""
    c, z = np.asarray(cs, float), np.asarray(zs, float)
    if len(c) < 2:
        return None
    m = (c[:-1] + c[1:]) / 2
    sl = -np.diff(z) / np.diff(c)
    t = math.tan(math.radians(ONSET_DEG))
    for k in range(len(m)):
        if c[k] < ONSET_FROM - 1e-9 or sl[k] <= t:
            continue
        if k > 0 and sl[k - 1] < t:
            return float(max(ONSET_FROM, m[k - 1] + (t - sl[k - 1]) / (sl[k] - sl[k - 1]) * (m[k] - m[k - 1])))
        return float(max(ONSET_FROM, m[k]))
    return None


def read_roll(pl, onset, end=ROLL_END):
    """ruling-a.md 1: the shoulder roll over onset ... 27.0 (or the run's end), judged on its own on the mesh polyline of
    the section (one vertex per facet edge crossed): monotone in z (rise <= EPS2), no inflection (turns over 1 deg change sign), largest
    facet-to-facet slope step <= 30 deg."""
    P = np.asarray(pl, float)
    P = P[np.argsort(P[:, 0], kind="stable")]
    a, b = onset, min(end, float(P[-1, 0]))
    if b - a < STEP:
        return {"monotone": True, "rise": 0.0, "inflections": [], "step_deg": 0.0, "span": round(b - a, 3)}
    za, zb = np.interp(a, P[:, 0], P[:, 1]), np.interp(b, P[:, 0], P[:, 1])
    inner = P[(P[:, 0] > a + 1e-6) & (P[:, 0] < b - 1e-6)]
    Q = np.vstack([[a, za], inner, [b, zb]])
    d = np.diff(Q, axis=0)
    Q = Q[np.concatenate([[True], np.hypot(d[:, 0], d[:, 1]) > 0.01])]
    d = np.diff(Q, axis=0)
    rise = float(max(0.0, d[:, 1].max()))
    ang = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    turn = np.diff(ang)
    keep = [(np.sign(v), Q[i + 1, 0]) for i, v in enumerate(turn) if abs(v) > 1.0]
    infl = [x for (p, x), (q, _) in zip(keep, keep[1:]) if p != q]
    return {"monotone": rise <= EPS2, "rise": round(rise, 4), "inflections": [round(float(x), 2) for x in infl],
            "step_deg": round(float(np.abs(turn).max()) if len(turn) else 0.0, 1), "span": round(b - a, 3)}


def n_amp_at(runs):
    """ruling-a.md 4: the amplitude of an N row, the largest local quadratic residual on the top-surface tail after
    the last chord steeper than 45 deg (u rising), over the row's runs; (None, None) if no tail is long enough, else
    (amp, (run index, u, signed residual))."""
    amp, at = None, None
    for j, P in enumerate(runs):
        P = np.asarray(P, float)
        if len(P) < 3:
            continue
        d = np.diff(P, axis=0)
        st_ = [i for i, (a, b) in enumerate(d) if abs(math.degrees(math.atan2(b, a))) > 45 or a <= 0]
        T = P[(st_[-1] + 1 if st_ else 0):]
        if len(T) < 9:
            continue
        for u, b in read_vrun(list(T[:, 0]), list(T[:, 1]), (True, False))[3]:
            if amp is None or abs(b) > amp:
                amp, at = abs(b), (j, u, b)
    return (None, None) if amp is None else (round(amp, 4), at)


def n_amp(runs):
    return n_amp_at(runs)[0]


def n_dip(runs):
    """ruling-a2.md addendum: the deepest dip of an N row on the exact mesh-section polyline (one vertex per facet edge
    crossed), read as the fill depth (the smaller of the neighbouring local maxima - the local minimum; ruling-a4.md 3)
    inside the counted window (1.0 from each run end by arc length); (depth, (run index, vertex index)) or (0.0, None)."""
    best, at = 0.0, None
    for j, pl in enumerate(runs):
        P = np.asarray(pl, float)
        if len(P) < 3:
            continue
        arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        idx = [i for i in range(len(P)) if EDGE_X - 1e-9 <= arc[i] <= arc[-1] - EDGE_X + 1e-9]
        z = [(i, P[i, 1]) for i in idx]
        z = [q for k, q in enumerate(z) if k == 0 or abs(q[1] - z[k - 1][1]) > 1e-7]
        ext = []
        for k in range(1, len(z) - 1):
            a, b, c = z[k - 1][1], z[k][1], z[k + 1][1]
            if b < a and b < c:
                ext.append(("min", z[k]))
            elif b > a and b > c:
                ext.append(("max", z[k]))
        for k, (t, (i, zm)) in enumerate(ext):
            if t != "min":
                continue
            nb = [ext[k + o][1][1] for o in (-1, 1) if 0 <= k + o < len(ext) and ext[k + o][0] == "max"]
            if nb and min(nb) - zm > best:
                best, at = min(nb) - zm, (j, i)
    return round(float(best), 5), at


def read_vrun(xs, zs, phys=(True, True), stop=None):
    """One V run: (coordinate, z) at 0.25; returns inflections/extrema (1.0 mm ends excluded), lump D2, residual.
    phys: whether each end is a physical end (ray miss / other object) rather than the box boundary; the residual fit
    drops support within 0.5 of a physical end (an r <= 0.6 roll lives there and is judged by the radius row).
    stop: ruling-a.md 1, residual support ends here (shoulder onset - 0.5); the roll beyond is judged by read_roll."""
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
    if stop is not None:
        sup &= x <= stop + 1e-9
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


# ------------------------------------------------------------------------------- (c) rows, r18/c3/i3c/ruling-c1.md 1
def ease_(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def ease5_(t):
    t = max(0.0, min(1.0, t)); return t * t * t * (t * (6 * t - 15) + 10)


def swage_frozen():
    """The swage line as built at 36c1f49 (build.py crease_y / bonnet_swage, finished mm = design * 1.02002, x - 1.5018):
    per x station with a live swage, the step's inner and outer ends ya/yb (|y|), its centre (the crest line) and height."""
    fin, xo, out = 1.02002, 1.5018, []
    for xf in st(-71.5, -61.0):
        xd = (xf + xo) / fin
        amp = 0.3 * fin * ease5_((xd + 66.5) / 6)
        if amp <= 0:
            continue
        cy = 10.1 + 8.65 * ease_((xd + 70.2) / 36.2)
        ya, yb = fin * (cy - 1.25), fin * (cy + 0.75)
        out.append([xf, round(ya, 4), round(yb, 4), round((ya + yb) / 2, 4), round(amp, 4)])
    return out


def swage_profile(sw, x, ay, shift=0.0, width=None):
    """The frozen swage's height at (x, |y|), optionally moved outboard by shift or re-spread to a 10-90 % width."""
    X = [r[0] for r in sw]
    if not sw or x < X[0] - 1e-9 or x > X[-1] + 1e-9:
        return 0.0
    ya, yb, c, amp = (float(np.interp(x, X, [r[k] for r in sw])) for k in (1, 2, 3, 4))
    L = (yb - ya) if width is None else width / 0.6084         # smoothstep: 10-90 % spans 0.6084 of its length
    return amp * (1 - ease_((ay - shift - (c - L / 2)) / L))


def crest_dist(sw, x, ay):
    """Plan distance from (x, |y|) to the frozen crest polyline (inf if no swage)."""
    if len(sw) < 2:
        return math.inf
    P = np.array([[r[0], r[3]] for r in sw]); p = np.array([x, ay])
    a, b = P[:-1], P[1:]; e = b - a
    t = np.clip(((p - a) * e).sum(1) / ((e * e).sum(1) + 1e-30), 0, 1)
    return float(np.linalg.norm(p - (a + t[:, None] * e), axis=1).min())


def trough_depth(zs, at, e=None):
    """(c-T): inside the counted window (e samples off each end), for every local minimum the smaller of the highest point
    on its left and on its right, minus the minimum; returns (deepest, its coordinate)."""
    e = int(round(EDGE_X / STEP)) if e is None else e
    z = list(zs)[e:len(zs) - e]; c = list(at)[e:len(at) - e]
    best, where = 0.0, None
    for i in range(1, len(z) - 1):
        if z[i] < z[i - 1] and z[i] <= z[i + 1]:
            d = min(max(z[:i]), max(z[i + 1:])) - z[i]
            if d > best:
                best, where = d, c[i]
    return float(best), where


def lump_vals(xs, zs):
    """The lump's D2 values with their support (first, last station), the same stencil as read_vrun."""
    z5, x5 = np.array(zs)[::2], np.array(xs)[::2]
    if len(z5) < 5 + 8:
        return []
    sm = np.convolve(z5, np.ones(5) / 5, "valid")
    d2l = sm[8:] - 2 * sm[4:-4] + sm[:-8]
    return [(float(x5[k]), float(x5[k + 12]), float(abs(v))) for k, v in enumerate(d2l)]


def swage_read(cs, zs, c):
    """(c-S) on one V y run: lines fitted on the inner side (c-2.0..c-1.1) and outer side (c+1.1..c+2.0); depth = inner
    minus outer at c; f = (inner line - z) / (inner line - outer line) over c+-1.5; width = |y| at f 0.9 (last upward
    crossing) minus at f 0.1 (first); y50 = first f 0.5 crossing. None if a side has < 3 samples or a crossing is missing."""
    y, z = np.asarray(cs, float), np.asarray(zs, float)
    mi = (y >= c - C_FIT_OUT - 1e-9) & (y <= c - C_FIT_IN + 1e-9)
    mo = (y >= c + C_FIT_IN - 1e-9) & (y <= c + C_FIT_OUT + 1e-9)
    if mi.sum() < 3 or mo.sum() < 3:
        return None
    pi, po = np.polyfit(y[mi], z[mi], 1), np.polyfit(y[mo], z[mo], 1)
    depth = float(np.polyval(pi, c) - np.polyval(po, c))
    m = (y >= c - C_SPAN - 1e-9) & (y <= c + C_SPAN + 1e-9)
    yy, zz = y[m], z[m]
    den = np.polyval(pi, yy) - np.polyval(po, yy)
    if len(yy) < 3 or np.any(np.abs(den) < 1e-6):
        return {"depth": round(depth, 4), "width": None, "y50": None}
    f = (np.polyval(pi, yy) - zz) / den
    def ups(lv):
        return [yy[k] + (lv - f[k]) / (f[k + 1] - f[k]) * (yy[k + 1] - yy[k]) for k in range(len(f) - 1) if f[k] < lv <= f[k + 1]]
    u10, u50, u90 = ups(0.1), ups(0.5), ups(0.9)
    w = float(u90[-1] - u10[0]) if u10 and u90 else None
    return {"depth": round(depth, 4), "width": None if w is None else round(w, 4),
            "y50": round(float(u50[0]), 4) if u50 else None}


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
            if box == "outer":                   # ruling-a3.md 3: the quarter-spaced section through the trough
                vsec[f"{box} {sd} T x |y| {TROUGH_Y:g}"] = {"obj": n, "pts": [(x, s * TROUGH_Y) for x in st(x0, x1)]}
    return {"named": sorted(named), "roi": roi, "vsec": vsec, "ops": ops or []}


def evaluate(res, ref, swap=None, freeze=False, tweak=None):
    """tweak(kind, box, side, check, data) -> data: a control's edit of one row's read data (kinds V, T, roll, Nraw, N)."""
    tw = tweak or (lambda k, b, sd_, c_, d_: d_)
    rows, fz = [], {"vcov": {}, "ncov": {}, "ref": {}, "roll": {}, "onset": {}}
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
            crw, clump = (ref or {}).get("c_rows") or {}, []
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
                runs = tw("V", box, sd, name, runs)
                cov = []
                e = int(round(EDGE_X / STEP))
                for r in runs:
                    cov += [str(q[2]) for q in r[e:len(r) - e]]
                if freeze:
                    fz["vcov"][key] = cov
                need = ref["vcov"].get(key, []) if ref else []
                have = {str(q[2]) for r in runs for q in r}
                lost = [c for c in need if c not in have]
                jo, on = None, None
                if box == "outer" and kind == "y":       # ruling-a.md 1: the shoulder onset and the roll beyond it
                    ov = [min(r[-1][0], ROLL_END) - max(r[0][0], ONSET_FROM) for r in runs]
                    if ov and max(ov) > 0:
                        jo = int(np.argmax(ov))
                        on = onset_of([q[0] for q in runs[jo]], [q[1] for q in runs[jo]])
                    if freeze:
                        fz["onset"][key] = on
                    fon = (ref.get("onset") or {}).get(key) if ref else None
                    base_on = on if on is not None else fon
                infl, ext, amp, amp_at = [], [], 0.0, None
                for j, (r, ph) in enumerate(zip(runs, ends)):
                    longest = max(longest, r[-1][0] - r[0][0])
                    stop = base_on - 0.5 if j == jo and jo is not None and base_on is not None else None
                    i, x_, l_, rs = read_vrun([q[0] for q in r], [q[1] for q in r], ph, stop)
                    infl += i; ext += x_
                    if l_ is not None:
                        lumpmax = max(lumpmax or 0.0, l_)
                    allres += [(name, a, b) for a, b in rs]
                    for a_, b_ in rs:
                        if abs(b_) > amp:
                            amp, amp_at = abs(b_), [float(a_), float(b_)]
                hits = sum(len(r) for r in runs)
                if box == "inner":                       # ruling-c1.md 1: (c-E) counts, (c-T) trough, coverage
                    tdep, tat = 0.0, None
                    for r in runs:
                        d_, a_ = trough_depth([q[1] for q in r], [q[0] for q in r])
                        if d_ > tdep:
                            tdep, tat = d_, a_
                    if kind == "y":
                        c2i = (crw.get("c2_infl") or {}).get(key)
                        ok_e = c2i is not None and len(infl) <= c2i + 1 and len(ext) <= C_EXT_VY
                        lim_e = f"(c-E) inflections <= c2 {c2i} + 1, extrema <= {C_EXT_VY}"
                    else:
                        xc = (crw.get("x66u_counts") or {}).get(key)
                        ok_e = xc is not None and len(infl) <= max(1, xc[0]) and len(ext) <= max(1, xc[1])
                        lim_e = (f"(c-E) inflections <= max(1, x66u {None if xc is None else xc[0]}), extrema <= "
                                 f"max(1, x66u {None if xc is None else xc[1]})")
                    ok_t = tdep <= C_TROUGH
                    row(sub, box, sd, f"{name}", {"runs": len(runs), "hits": hits, "inflections": len(infl), "extrema": len(ext),
                                                  "lost": len(lost), "trough": round(tdep, 4)},
                        f"{lim_e}; (c-T) trough <= {C_TROUGH}; coverage", ok_e and ok_t and not lost, kind="V", ok_e=ok_e,
                        ok_t=ok_t, trough_at=None if tat is None else round(float(tat), 2),
                        at_infl=[round(float(a), 2) for a in infl[:6]], at_ext=[round(float(a), 2) for a in ext[:6]],
                        lost_at=lost[:4], amp=round(amp, 4), amp_at=amp_at)
                    xsec = float(name.split()[-1])
                    for r in runs:
                        for lo, hi, v in lump_vals([q[0] for q in r], [q[1] for q in r]):
                            if (xsec if kind == "y" else lo) >= C_LUMP_X - 1e-9:
                                clump.append((v, name))
                    if kind == "y" and C_SWAGE_X[0] - 1e-9 <= xsec <= C_SWAGE_X[1] + 1e-9:   # (c-S)
                        sw = crw.get("swage") or []
                        c = float(np.interp(xsec, [q[0] for q in sw], [q[3] for q in sw])) if sw else None
                        rr = next((r for r in runs if c is not None and r[0][0] <= c - C_FIT_OUT + 1e-9
                                   and r[-1][0] >= c + C_FIT_OUT - 1e-9), None)
                        rd = None if rr is None else swage_read([q[0] for q in rr], [q[1] for q in rr], c)
                        y50f = (crw.get("y50") or {}).get(key)
                        ok_s = rd is not None and rd["depth"] >= C_SWAGE_DEPTH and rd["width"] is not None \
                            and rd["width"] <= C_SWAGE_W and rd["y50"] is not None and y50f is not None \
                            and abs(rd["y50"] - y50f) <= C_SWAGE_MOVE + 1e-9
                        row(sub, box, sd, f"swage {name}", rd, f"(c-S) depth >= {C_SWAGE_DEPTH}, width 10-90 % <= {C_SWAGE_W}, "
                            f"y50 within {C_SWAGE_MOVE} of x66u {y50f}", ok_s, kind="swage", crest=None if c is None else round(c, 3),
                            profile=[] if rr is None else [[round(q[0], 3), round(q[1], 4)] for q in rr])
                    continue
                row(sub, box, sd, f"{name}", {"runs": len(runs), "hits": hits, "inflections": len(infl), "extrema": len(ext),
                                              "lost": len(lost)}, "<=1, <=1, coverage", len(infl) <= 1 and len(ext) <= 1 and not lost,
                    kind="V", at_infl=[round(float(a), 2) for a in infl[:6]], at_ext=[round(float(a), 2) for a in ext[:6]],
                    lost_at=lost[:4], amp=round(amp, 4), amp_at=amp_at)
                if box == "outer" and kind == "y" and not freeze:
                    prof = [[round(q[0], 3), round(q[1], 4)] for q in runs[jo]] if jo is not None else []
                    if ref is None or "onset" not in ref:
                        row("a", box, sd, f"onset {name}", on, "frozen c2 onset missing (run --freeze-onset)", False,
                            kind="onset")
                    else:
                        ok_o = fon is None or (on is not None and abs(on - fon) <= ONSET_BAND)
                        row("a", box, sd, f"onset {name}", None if on is None else round(on, 3),
                            f"c2 {fon if fon is None else round(fon, 3)} +-{ONSET_BAND}" if fon is not None else "n/a: no c2 onset",
                            ok_o, kind="onset", c2=fon, profile=prof, phys=list(ends[jo]) if jo is not None else None)
                    if on is not None:
                        x_s = float(name.split()[-1])
                        sta = {"c": [x_s, s * (ONSET_FROM - 3.0)], "t": [1.0, 0.0], "m": [0.0, float(s)]}
                        pls = [np.array(pl, float) for pl in nslice(V, F, vis, sta, box, s) if len(pl) > 1]
                        u_on = on - (ONSET_FROM - 3.0)
                        pl = next((P for P in pls if P[0, 0] <= u_on + 1e-6 <= P[-1, 0] + 1e-6), None)
                        if pl is None:
                            row("a", box, sd, f"roll {name}", "no mesh run through the onset", "monotone, 0 inflections, "
                                f"step <= {ROLL_STEP_MAX} deg", False, kind="roll")
                        else:
                            pl = pl.copy(); pl[:, 0] += ONSET_FROM - 3.0
                            pl = tw("roll", box, sd, f"roll {name}", pl)
                            rr = read_roll(pl, on)
                            row("a", box, sd, f"roll {name}", rr, f"monotone, 0 inflections, step <= {ROLL_STEP_MAX} deg",
                                rr["monotone"] and not rr["inflections"] and rr["step_deg"] <= ROLL_STEP_MAX, kind="roll")
            rmax = max(allres, key=lambda t: abs(t[2]), default=("-", 0, 0.0))
            if box == "inner":                       # ruling-c1.md 1 (c-R) off the swage, (c-L) support wholly at x >= -64
                sw = crw.get("swage") or []
                pt = lambda t: (float(t[0].split()[-1]), t[1]) if t[0].startswith("V y") else (t[1], float(t[0].split()[-1]))
                kept = [t for t in allres if crest_dist(sw, *pt(t)) > C_REXCL] if sw else []
                rk = max(kept, key=lambda t: abs(t[2]), default=("-", 0, 0.0))
                row(sub, box, sd, f"residual off the swage (c-R: local quadratic, +-2.0 without +-1.0, > {C_REXCL} from the crest)",
                    round(abs(rk[2]), 4) if kept else None, f"<= {RES_MAX}, sampled{'' if sw else ', crest line not frozen'}",
                    bool(kept) and abs(rk[2]) <= RES_MAX, kind="residual", at=[rk[0], round(rk[1], 2)], n=len(kept),
                    dropped=len(allres) - len(kept), samples=[[a, round(b, 3), round(c, 4)] for a, b, c in kept])
                lm = max(clump, default=None)
                row(sub, box, sd, f"lump (c-L: 2 mm box, D2 over 2 mm, support wholly at x >= {C_LUMP_X:g})",
                    "n/a: no support wholly at x >= -64" if lm is None else round(lm[0], 4), f"<= {KAPPA}",
                    lm is None or lm[0] <= KAPPA, kind="lump", at=None if lm is None else lm[1], n=len(clump))
                rf = reference(V, F, vis, nrm, box, s) if freeze else ref["ref"][f"{box} {sd}"]
                if freeze:
                    fz["ref"][f"{box} {sd}"] = rf
                for sta in nstations(rf):               # (c-E) and (c-T) on the N sections
                    key = f"{box} {sd} N {sta['arc']:.2f}"
                    nm = f"N {sta['arc']:.2f} at ({sta['c'][0]:.2f}, {sta['c'][1]:.2f})"
                    runs = tw("Nraw", box, sd, nm, nslice(V, F, vis, sta, box, s))
                    rs = tw("N", box, sd, nm, [resample(pl) for pl in runs])
                    infl, ext, cov, have, tdep, tat = [], [], set(), set(), 0.0, None
                    e = int(round(EDGE_X / STEP))
                    for P, _ in rs:
                        if len(P) < 2:
                            continue
                        i, x_ = read_nrun(P); infl += i; ext += x_
                        cov |= {round(u * 4) / 4 for u in P[e:len(P) - e, 0]}
                        have |= {round(u * 4) / 4 for u in P[:, 0]}
                        d_, a_ = trough_depth(P[:, 1], P[:, 0])
                        if d_ > tdep:
                            tdep, tat = d_, a_
                    if freeze:
                        fz["ncov"][key] = sorted(cov)
                    need = ref["ncov"].get(key, []) if ref else []
                    lost = [b for b in need if b not in have]
                    xc = (crw.get("x66u_counts") or {}).get(key)
                    ok_e = xc is not None and len(infl) <= max(1, xc[0]) and len(ext) <= max(1, xc[1])
                    ok_t = tdep <= C_TROUGH
                    row(sub, box, sd, nm, {"runs": len(rs), "inflections": len(infl), "extrema": len(ext), "lost": len(lost),
                                           "trough": round(tdep, 4)},
                        f"(c-E) inflections <= max(1, x66u {None if xc is None else xc[0]}), extrema <= max(1, x66u "
                        f"{None if xc is None else xc[1]}); (c-T) trough <= {C_TROUGH}; coverage", ok_e and ok_t and not lost,
                        kind="N", ok_e=ok_e, ok_t=ok_t, key=key, trough_at=None if tat is None else round(float(tat), 2),
                        at_infl=[list(map(float, a)) for a in infl[:6]], at_ext=[list(map(float, a)) for a in ext[:6]],
                        lost_at=lost[:4], amp=n_amp([P for P, _ in rs]), dip=n_dip(runs)[0],
                        profile=[[round(float(a), 3), round(float(b), 4)] for P, _ in rs for a, b in P])
                continue
            row(sub, box, sd, "residual (local quadratic, +-2.0 without +-1.0)", round(abs(rmax[2]), 4) if allres else None,
                f"<= {RES_MAX}, sampled", bool(allres) and abs(rmax[2]) <= RES_MAX, kind="residual", at=[rmax[0], round(rmax[1], 2)],
                samples=[[a, round(b, 3), round(c, 4)] for a, b, c in allres])
            row(sub, box, sd, "lump (2 mm box, D2 over 2 mm, supplementary)",
                f"n/a: longest run {longest:.2f} < 6.0 mm" if lumpmax is None else round(lumpmax, 4), f"<= {KAPPA}",
                lumpmax is None or lumpmax <= KAPPA, kind="lump", longest_run=round(longest, 2))
            if box == "outer":                          # ruling-a3.md 3: the OPEN trough, read on its own quarter section
                tsam = res["vsec"].get(f"{box} {sd} T x |y| {TROUGH_Y:g}") or []
                truns, tends, cur, i0 = [], [], [], 0
                for k, (p, v) in enumerate(zip([(x, s * TROUGH_Y) for x in st(*BOX[box][0])], tsam)):
                    if v is None or not v[1]:
                        if cur:
                            truns.append(cur); tends.append((i0 > 0, True))
                        cur = []
                    else:
                        if not cur:
                            i0 = k
                        cur.append((p[0], v[0], p))
                if cur:
                    truns.append(cur); tends.append((i0 > 0, False))
                truns = tw("T", box, sd, f"T x |y| {TROUGH_Y:g}", truns)
                tres = []
                for r_, ph in zip(truns, tends):
                    tres += read_vrun([q[0] for q in r_], [q[1] for q in r_], ph)[3]
                win = [(a, b) for a, b in tres if TROUGH_X[0] - 1e-6 <= a <= TROUGH_X[1] + 1e-6]
                tv = max((abs(b) for _, b in win), default=None)
                full = len(win) == int(round((TROUGH_X[1] - TROUGH_X[0]) / STEP)) + 1
                row("a", box, sd, f"trough T x |y| {TROUGH_Y:g} x {TROUGH_X[0]:g}..{TROUGH_X[1]:g}",
                    None if tv is None else round(tv, 4), f"<= {TROUGH_TARGET} (join-patch target, ruling-a3.md 3), all "
                    f"{int(round((TROUGH_X[1] - TROUGH_X[0]) / STEP)) + 1} samples", tv is not None and full and tv <= TROUGH_TARGET,
                    kind="trough", n=len(win), full=full, samples=[[f"T x |y| {TROUGH_Y:g}", a, round(b, 4)] for a, b in tres])
            rf = reference(V, F, vis, nrm, box, s) if freeze else ref["ref"][f"{box} {sd}"]
            if freeze:
                fz["ref"][f"{box} {sd}"] = rf
            for sta in nstations(rf):
                key = f"{box} {sd} N {sta['arc']:.2f}"
                nm = f"N {sta['arc']:.2f} at ({sta['c'][0]:.2f}, {sta['c'][1]:.2f})"
                runs = tw("Nraw", box, sd, nm, nslice(V, F, vis, sta, box, s))
                rs = tw("N", box, sd, nm, [resample(pl) for pl in runs])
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
                row(sub, box, sd, nm,
                    {"runs": len(rs), "inflections": len(infl), "extrema": len(ext), "lost": len(lost)}, "<=1, <=1, coverage",
                    len(infl) <= 1 and len(ext) <= 1 and not lost, kind="N", at_infl=[list(map(float, a)) for a in infl[:6]],
                    at_ext=[list(map(float, a)) for a in ext[:6]], lost_at=lost[:4], amp=n_amp([P for P, _ in rs]),
                    dip=n_dip(runs)[0],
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
                    med, nmed = g.get("gap_median", [None, 0])
                    gp = g.get("gap") or [None] * len(F)
                    seam = {fi for fi, d in enumerate(gp) if wn == "fold" and d is not None and med is not None
                            and d <= GAP_ACROSS and abs(d - med) <= GAP_BAND}
                    nseam, sworst = 0, 0.0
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
                        if fs[0] in seam or fs[1] in seam:      # ruling-fold2 1: the shut-line wall at the real gap
                            nseam += 1; sworst = max(sworst, ang)
                            continue
                        if len(mask) and all(tri_dist(V[q], mask) <= MASK_D for q in (a, b)):
                            nmask += 1; mworst = max(mworst, ang)
                            continue
                        if ang > worst:
                            worst, at = ang, [round(float(c), 3) for c in mid]
                    mrev = nmask + nseam > MASK_MAX_N or mworst > JUMP_MAX   # lead-gates.md 5: lead review with an image
                    row("b" if wn == "notch" else "a", box, sd, f"wing_normal_jump {wn}", round(worst, 2),
                        f"<= {JUMP_MAX} deg, >= 3 visible faces, mask <= {MASK_MAX_N} edges, seated all <= {JUMP_MAX}",
                        worst <= JUMP_MAX and len(near) >= 3 and not mrev, kind="jump", at=at,
                        faces=len(near), masked=nmask, masked_max_deg=round(mworst, 2),
                        seam_masked=nseam, seam_masked_max_deg=round(sworst, 2),
                        gap_median=None if med is None else round(med, 4), gap_median_n=nmed,
                        note="MASK REVIEW REQUIRED (lead-gates.md 5)" if mrev else "")
    for sd, s in SIDES:                              # ruling-a6.md 4: the tongue groove row
        g = res["named"].get(f"{sd} wing front top", {})
        lim = f"rows 0-3, columns {TG_COLS[0]}-{TG_COLS[1]}: min normal z >= {TG_NZ}, row-line dihedral <= {TG_DIH} deg"
        if not g.get("grid_ok"):
            row("a", "outer", sd, "tongue groove", "skin grid rows 0-3 x 11 not found (fail closed)", lim, False, kind="tongue")
            continue
        G = tw("tongue", "outer", sd, "tongue groove", np.array(g["grid"], float).reshape(4, 11, 3))
        t = read_tongue(G)
        row("a", "outer", sd, "tongue groove", {"dihedral": t["dihedral"], "min_nz": t["min_nz"]}, lim,
            t["ok_a"] and t["ok_b"], kind="tongue", at={"dihedral": t["dihedral_at"], "nz": t["nz_at"]},
            ok_a=t["ok_a"], ok_b=t["ok_b"])
    return rows, fz


def run(blend, out, ref, ops=None, swap=None, tag="main", freeze=False):
    res = run_worker(blend, out, job_for(ref, ops, swap), tag)
    return evaluate(res, ref, swap, freeze)


def defer(rows):
    """Lead deferrals (ref/inherited_fails.json "deferrals" / "item3", bound like X_IN): a failing row named there is
    excused only while it is found exactly once and stays inside its entry: fold jump rows see >= 3 faces and their largest
    jump, masked or not, <= max; kind V/N: amp <= max, inflections/extrema <= the entry, nothing lost, dip <= dip_max;
    kind roll: monotone, largest turn <= max, inflections no more than and within ROLL_INFL_MOVE of `inflections_at`;
    kind trough: value <= max <= TROUGH_CAP with all samples. Returns [(subitem, reason)] for every broken entry."""
    inh = json.loads(INH.read_text()) if INH.exists() else {}
    bad = []
    for d in inh.get("deferrals", {}).get("item3", []):
        hit = [r for r in rows if r["check"] == d["check"] and r["side"] == d["side"] and r["box"] == d.get("box", r["box"])]
        if len(hit) != 1:
            bad.append((d.get("sub", "a"), f"deferred row {d['check']} {d['side']} found {len(hit)} times"))
            continue
        r = hit[0]
        why = None
        if d.get("kind") in ("V", "N"):          # ruling-a.md 4 / ruling-a2.md 2-3 + addendum: amp cap, counts may not grow
            v, amp = r["value"], r.get("amp")
            cap = d["max"]
            why = []
            if cap is not None and cap > RES_MAX and not d.get("above_res_max"):
                why.append(f"entry max {cap} above {RES_MAX} without a ruling")
            if cap is None:
                why += [f"amp {amp} readable, c2 had none" for _ in [0] if amp is not None]
            elif amp is None or amp > cap:
                why.append(f"amp {amp} > max {cap}")
            why += [f"{k} {v[k]} > c2 {d[k]}" for k in ("inflections", "extrema") if v[k] > d[k]]
            why += [f"lost {v['lost']}" for _ in [0] if v["lost"]]
            if "dip_max" in d and (r.get("dip") is None or r["dip"] > d["dip_max"]):
                why.append(f"dip {r.get('dip')} > c2 {d['dip_max']} (mesh polyline)")
            ok_txt = (f"amp {amp} <= {cap}, inflections {v['inflections']} <= {d['inflections']}, extrema {v['extrema']} <= "
                      f"{d['extrema']}" + (f", dip {r.get('dip')} <= {d['dip_max']}" if "dip_max" in d else ""))
        elif d.get("kind") == "roll":            # ruling-a2.md 1: turn <= c2 + 0.5, inflections <= c2 and within 0.10, monotone
            v, c2i = r["value"], d["inflections_at"]
            why = [] if isinstance(v, dict) else [f"no roll read: {v}"]
            if not why:
                why += [f"not monotone (rise {v['rise']})" for _ in [0] if not v["monotone"]]
                why += [f"largest turn {v['step_deg']} > max {d['max']}" for _ in [0] if v["step_deg"] > d["max"]]
                why += [f"inflections {len(v['inflections'])} > ruled {len(c2i)}" for _ in [0] if len(v["inflections"]) > len(c2i)]
                why += [f"inflection at {a} not within {ROLL_INFL_MOVE} of ruled {c2i}" for a in v["inflections"]
                        if not any(abs(a - b) <= ROLL_INFL_MOVE + 1e-9 for b in c2i)]
                ok_txt = f"turn {v['step_deg']} <= {d['max']}, inflections {v['inflections']} vs ruled {c2i}"
        elif d.get("kind") == "c":               # ruling-c2.md 3: (c) DEFERRED OPEN at the x66u mesh values; (c-S) never
            v, why, ok_txt = r["value"], [], ""
            if r["kind"] in ("V", "N"):
                t, at = v["trough"], r.get("trough_at")
                if t > d["trough_max"] + 1e-9:
                    why.append(f"trough {t} > max {d['trough_max']}")
                if t > C_TROUGH and (at is None or d.get("trough_at") is None or abs(at - d["trough_at"]) > C_SITE + 1e-9):
                    why.append(f"trough at {at}, not within {C_SITE} of the ruled site {d.get('trough_at')}")
                why += [f"{k} {v[k]} > x66u {d[k]}" for k in ("inflections", "extrema") if v[k] > d[k]]
                if v["lost"]:
                    why.append(f"lost {v['lost']}")
                ok_txt = (f"trough {t} <= {d['trough_max']} at {at} (site {d.get('trough_at')}), inflections "
                          f"{v['inflections']} <= {d['inflections']}, extrema {v['extrema']} <= {d['extrema']} (OPEN)")
            elif r["kind"] == "residual":
                band, rest = c_rsplit(r.get("samples") or [])
                if band > d["band_max"] + 1e-9:
                    why.append(f"S band {band} > max {d['band_max']}")
                if rest > d["out_max"] + 1e-9:
                    why.append(f"outside the S band {rest} > max {d['out_max']}")
                ok_txt = f"S band {band} <= {d['band_max']}, outside {rest} <= {d['out_max']} (OPEN)"
            elif r["kind"] == "lump" and isinstance(v, (int, float)):
                if v > d["max"] + 1e-9:
                    why.append(f"lump {v} > max {d['max']}")
                ok_txt = f"lump {v} <= {d['max']} (OPEN)"
            else:
                why.append(f"row kind {r['kind']} is not deferrable under ruling-c2.md 3")
        elif d.get("kind") == "trough":          # ruling-a3.md 3: OPEN, capped at c2 + 0.005 and never above 0.05
            why = [f"entry max {d['max']} above {TROUGH_CAP}" for _ in [0] if d["max"] > TROUGH_CAP]
            why += [f"trough {r['value']} > max {d['max']}" for _ in [0] if r["value"] is None or r["value"] > d["max"]]
            why += [f"{r.get('n')} samples in the window" for _ in [0] if not r.get("full")]
            ok_txt = f"trough {r['value']} <= {d['max']} (OPEN, target {TROUGH_TARGET})"
        if why is not None:
            if r["pass_"]:
                r["deferred"] = "not needed (row passes)"
            elif not why:
                r["deferred"] = f"{d['ruling']}: {ok_txt}"
            else:
                bad.append((r["sub"], f"deferred row {d['check']} {d['side']}: " + "; ".join(why)))
            continue
        top = max(r["value"], r.get("masked_max_deg", 0.0), r.get("seam_masked_max_deg", 0.0))
        if r["pass_"]:
            r["deferred"] = "not needed (row passes)"
        elif math.isfinite(top) and top <= d["max"] and r.get("faces", 0) >= 3:
            r["deferred"] = f"{d['ruling']}: largest jump {top} <= max {d['max']}"
        else:
            bad.append((r["sub"], f"deferred row {d['check']} {d['side']} largest jump {top} above its max {d['max']}"))
    return bad


def c_rsplit(samples):
    """ruling-c2.md 1: the (c-R) samples' largest |residual| inside the T_KEYS S band (x <= -66.5, |y| 9.5-13.25) and
    outside it."""
    band, rest = 0.0, 0.0
    for name, p, v in samples:
        x, ay = (float(name.split()[-1]), p) if name.startswith("V y") else (p, float(name.split()[-1]))
        if x <= C_BAND_X + 1e-9 and C_BAND_Y[0] - 1e-9 <= ay <= C_BAND_Y[1] + 1e-9:
            band = max(band, abs(v))
        else:
            rest = max(rest, abs(v))
    return round(band, 4), round(rest, 4)


def summary(rows, bad=()):
    by = {}
    for r in rows:
        by.setdefault(r["sub"], []).append(r)
    out = {k: [r for r in v if not r["pass_"] and not r.get("deferred")] for k, v in by.items()}
    for sub, msg in bad:
        out.setdefault(sub, []).append({"check": msg, "box": "", "side": ""})
    return out


def residual_at(rows, box, sd, pt, signed=False):
    """The residual at the point, read only on sections through it (ruling-a3.md 4: a control's base is read at its own
    x and |y|): V x and T x sections at exactly |y|, V y sections at exactly x; signed: the x-section value, else the
    largest; None if no section through the point has a residual there."""
    got = {}
    for r in rows:
        if r["kind"] in ("residual", "trough") and r["box"] == box and r["side"] == sd:
            for name, x, v in r["samples"]:
                if name[:4] in ("V x ", "T x ") and abs(float(name.split()[-1]) - abs(pt[1])) < 1e-6 \
                        and abs(x - pt[0]) < 0.13 and abs(v) >= abs(got.get("x", 0.0)):
                    got["x"] = v
                if name.startswith("V y x ") and abs(float(name.split()[-1]) - pt[0]) < 1e-6 \
                        and abs(x - abs(pt[1])) < 0.13 and abs(v) >= abs(got.get("y", 0.0)):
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
    if "--freeze-onset" in a:                    # ruling-a.md 1: add the c2 shoulder onsets to the frozen reference
        cur = json.loads(REF.read_text())
        if sha != cur.get("base_blend_sha256"):
            sys.exit("surf3: --freeze-onset must run on the frozen c2 base blend (sha differs)")
        if "onset" in cur and "--force" not in a:
            sys.exit("surf3: onset already frozen; refusing to overwrite")
        _, fz = run(blend, out, cur, freeze=True, tag="onset")
        cur["onset"] = {k: None if v is None else round(v, 4) for k, v in fz["onset"].items()}
        REF.write_text(json.dumps(cur, separators=(",", ":")))
        print("frozen onsets", json.dumps(cur["onset"]))
        sys.exit(0)
    if "--freeze-tongue" in a:                   # ruling-a6.md 4, ruling-a7.md: the tongue row's c2 reading and nb2 control
        cur = json.loads(REF.read_text())
        if sha != cur.get("base_blend_sha256"):
            sys.exit("surf3: --freeze-tongue must run on the frozen c2 base blend (sha differs)")
        if "tongue" in cur and "--force" not in a:
            sys.exit("surf3: tongue already frozen; refusing to overwrite")
        nb2 = json.loads(Path(a[a.index("--nb2-row1") + 1]).read_text())
        rows_c2, _ = evaluate(run_worker(blend, out, job_for(cur), "tongue"), cur)
        c2 = {r["side"]: r["value"] for r in rows_c2 if r["kind"] == "tongue"}
        if not all(r["pass_"] for r in rows_c2 if r["kind"] == "tongue") or len(c2) != 2:
            sys.exit(f"surf3: the c2 tongue positive does not PASS: {c2}")
        cur["tongue"] = {"ruling": "r18/c3/i3/ruling-a6.md 4, ruling-a7.md", "object": "{s} wing front top",
                         "grid": "vertex r*11+c, skin rows 0-3, 11 columns (col 0 seam ... col 10 seal)",
                         "cols": list(TG_COLS), "nz_min": TG_NZ, "dihedral_max": TG_DIH, "c2": c2,
                         "c2_all_columns_dihedral": 37.05, "x66u": {"dihedral": 34.55, "min_nz": -0.08},
                         "nb2_row1_z": {sd: [round(float(z), 5) for z in nb2[sd]] for sd, _ in SIDES},
                         "groove_controls": [{"tag": "G1", "d": 0.06, "cols": [6, 7, 8], "must_fail": "row"},
                                             {"tag": "G2", "d": 0.10, "cols": [6, 7, 8], "must_fail": "b"}]}
        REF.write_text(json.dumps(cur, separators=(",", ":")))
        print("frozen tongue", json.dumps({k: v for k, v in cur["tongue"].items() if k != "nb2_row1_z"}))
        sys.exit(0)
    if "--freeze-c" in a:                        # ruling-c1.md 1: the (c) rows' frozen numbers, read on c2 and x66u
        cur = json.loads(REF.read_text())
        if "c_rows" in cur and "--force" not in a:
            sys.exit("surf3: c_rows already frozen; refusing to overwrite")
        c2b = Path(a[a.index("--c2-blend") + 1])
        c2sha = hashlib.sha256(c2b.read_bytes()).hexdigest()
        if c2sha != cur.get("base_blend_sha256"):
            sys.exit("surf3: --c2-blend is not the frozen c2 base blend (sha differs)")
        prov = dict(cur); prov["c_rows"] = {"swage": swage_frozen()}
        rows2, _ = evaluate(run_worker(c2b, out, job_for(prov), "c2"), prov)
        rowsx, _ = evaluate(run_worker(blend, out, job_for(prov), "x66u"), prov)
        inner = lambda rr, k: [r for r in rr if r["box"] == "inner" and r["kind"] == k]
        c2_infl = {f"inner {r['side']} {r['check']}": r["value"]["inflections"] for r in inner(rows2, "V")
                   if r["check"].startswith("V y")}
        cnt = {f"inner {r['side']} {r['check']}": [r["value"]["inflections"], r["value"]["extrema"]] for r in inner(rowsx, "V")
               if r["check"].startswith("V x")}
        cnt.update({r["key"]: [r["value"]["inflections"], r["value"]["extrema"]] for r in inner(rowsx, "N")})
        y50 = {f"inner {r['side']} {r['check'][6:]}": (r["value"] or {}).get("y50") for r in inner(rowsx, "swage")}
        bt = {tag: {sd: max(r["value"]["trough"] for r in rr if r["box"] == "inner" and r["side"] == sd
                            and r["kind"] in ("V", "N")) for sd, _ in SIDES} for tag, rr in (("c2", rows2), ("x66u", rowsx))}
        if any(v is None for v in y50.values()) or len(y50) != 2 * len(st(*C_SWAGE_X, SEC)):
            sys.exit(f"surf3: the x66u swage does not read on every (c-S) section: {y50}")
        cur["c_rows"] = {"ruling": "r18/c3/i3c/ruling-c1.md 1-2", "c2_sha256": c2sha, "x66u_sha256": sha,
                         "swage_note": "[x, ya, yb, crest, height] finished mm, build.py@36c1f49 crease_y/bonnet_swage",
                         "swage": prov["c_rows"]["swage"], "c2_infl": c2_infl, "x66u_counts": cnt, "y50": y50,
                         "base_trough": bt}
        REF.write_text(json.dumps(cur, separators=(",", ":")))
        print("frozen c_rows", json.dumps({k: v for k, v in cur["c_rows"].items() if k not in ("swage",)}))
        sys.exit(0)
    ref = json.loads(REF.read_text())
    tg = ref.get("tongue")
    if not tg or tg["cols"] != list(TG_COLS) or tg["nz_min"] != TG_NZ or tg["dihedral_max"] != TG_DIH:
        sys.exit("surf3: the frozen tongue row (ruling-a6.md 4) is missing or differs from the code (run --freeze-tongue)")
    res0 = run_worker(blend, out, job_for(ref), "main")
    rows, _ = evaluate(res0, ref)
    fails = summary(rows, defer(rows))
    md = [f"# c3 Item 3 gates: {blend} (sha {sha[:12]})", "",
          "Subitem (a) outer fold: V/N sections, radius, fold jump. (b) notch jump. (c) inner-arc creases: trough, extrema, "
          "residual off the swage, lump, swage step (ruling-c1.md; DEFERRED OPEN under ruling-c2.md).", ""]
    for sub in ("a", "b", "c"):
        rr = [r for r in rows if r["sub"] == sub]
        md += [f"## ({sub}) {len(rr) - len(fails.get(sub, []))}/{len(rr)} rows pass -> {'PASS' if not fails.get(sub) else 'FAIL'}", "",
               "| box | side | row | value | limit | result |", "|---|---|---|---|---|---|"]
        for r in rr:
            res = "PASS" if r["pass_"] else f"FAIL, DEFERRED ({r['deferred']})" if r.get("deferred") else "FAIL"
            md.append(f"| {r['box']} | {r['side']} | {r['check']} | {json.dumps(r['value'])} | {r['limit']} | {res} |")
        md += [f"- {m['check']}" for m in fails.get(sub, []) if not m["box"]]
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
        for box in ("outer",):                       # ruling-c1.md 2: the inner bump is replaced by the (c) controls below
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
        base_ok = {(r["box"], r["side"], r["check"]): r["pass_"] or bool(r.get("deferred")) for r in rows}
        crw = ref.get("c_rows") or {}
        sw_c = crw.get("swage") or []
        def c_newly(cr, sd, flag):                   # (c) rows that fail outright here (no deferral, or its cap broken,
            defer(cr)                                # ruling-c2.md 3) and passed or were deferred on this blend
            return [r["check"] for r in cr if r["box"] == "inner" and r["side"] == sd and not r["pass_"]
                    and not r.get("deferred") and base_ok.get(("inner", sd, r["check"]), False)
                    and ((r["kind"] in ("V", "N") and r.get("ok_t") is False) if flag == "ok_t" else r["kind"] == flag)]
        def c_cap(cr, sd, check):                    # ruling-c2.md 3: why the named row's (c) deferral no longer holds
            p = f"deferred row {check} {sd}: "
            return [m[len(p):] for _, m in defer(cr) if m.startswith(p)]
        cdef = {(d["check"], d["side"]) for d in (json.loads(INH.read_text()).get("deferrals", {}).get("item3", [])
                                                   if INH.exists() else []) if d.get("kind") == "c"}
        for tag in ("c2", "x66u"):                   # ruling-c1.md 2: c2 and x66u FAIL (c-T), read at --freeze-c
            for sd, _ in SIDES:
                v = ((crw.get("base_trough") or {}).get(tag) or {}).get(sd)
                ctl(f"(c-T) on the {tag} blend {sd} (frozen at --freeze-c)", v is not None and v > C_TROUGH,
                    f"deepest trough {v} (limit {C_TROUGH})")
        for sd, s in SIDES:
            (cx, cy), a_ = C_BUMP
            c = (cx, s * cy)
            v0 = residual_at(rows, "inner", sd, c, signed=True)
            md.append(f"- base (c-R) residual at the (c) bump point inner {sd} {c}: {v0}"
                      f"{'' if v0 is not None else ' -> NOT READABLE at its own point (control invalid, ruling-a3.md 4)'}")
            cr, _ = run(blend, out, ref, [{"op": "bump", "obj": obj_of("inner", sd), "c": list(c), "a": a_, "s": 0.50}],
                        tag=f"cbump_{sd}")
            vb = residual_at(cr, "inner", sd, c, signed=True)
            resp = None if vb is None or v0 is None else vb - v0
            nr, nt = c_newly(cr, sd, "residual"), c_newly(cr, sd, "ok_t")
            ctl(f"(c) bump +{a_} s0.50 inner {sd} at {c} (must FAIL (c-R) or (c-T))",
                v0 is not None and (bool(nr) or bool(nt) or (resp is not None and resp > RES_MAX)),
                f"point {vb} (base {v0}, response {None if resp is None else round(resp, 4)}); newly failing (c-R) {nr}, "
                f"(c-T) {nt[:6]}")
            (cx, cy), a_ = C_DENT
            c = (cx, s * cy)
            t0 = next((r["value"]["trough"] for r in rows if r["box"] == "inner" and r["side"] == sd
                       and r["check"] == f"V y x {cx:g}"), None)
            md.append(f"- base (c-T) trough on V y x {cx:g} inner {sd} (through the dent point {c}): {t0}")
            cr, _ = run(blend, out, ref, [{"op": "bump", "obj": obj_of("inner", sd), "c": list(c), "a": a_, "s": 0.50}],
                        tag=f"cdent_{sd}")
            nt = c_newly(cr, sd, "ok_t")
            ctl(f"(c) dent {a_} s0.50 inner {sd} at {c} (must FAIL (c-T))", t0 is not None and bool(nt),
                f"newly failing (c-T) {nt[:6]}")
            for tag, fn in (("the swage removed", lambda x, ay: -swage_profile(sw_c, x, ay)),
                            ("the swage crest moved +0.5 outboard", lambda x, ay: swage_profile(sw_c, x, ay, 0.5)
                             - swage_profile(sw_c, x, ay)),
                            ("the swage step widened to 3.0 (10-90 %)", lambda x, ay: swage_profile(sw_c, x, ay, 0.0, 3.0)
                             - swage_profile(sw_c, x, ay))):
                n = []
                def tw(k, box, s_, c_, d_, fn=fn, n=n):
                    if k == "V" and box == "inner" and s_ == sd and c_.startswith("V y x "):
                        xs_ = float(c_.split()[-1])
                        if C_SWAGE_X[0] - 1e-9 <= xs_ <= C_SWAGE_X[1] + 1e-9:
                            n.append(1)
                            return [[(q[0], q[1] + fn(xs_, q[0]), q[2]) for q in r] for r in d_]
                    return d_
                cr, _ = evaluate(res0, ref, tweak=tw)
                ns = c_newly(cr, sd, "swage")
                pre = all(base_ok.get(("inner", sd, f"swage V y x {x_:g}"), False) for x_ in st(*C_SWAGE_X, SEC))
                ctl(f"(c-S) {tag} inner {sd}", pre and bool(ns) and len(n) == len(st(*C_SWAGE_X, SEC)),
                    f"base swage rows pass {pre}; edited {len(n)} sections; newly failing {ns}")
            n = []
            def tw(k, box, s_, c_, d_, n=n):
                if k == "V" and box == "inner" and s_ == sd and c_ == C_PAIR_SEC:
                    n.append(1)
                    return [[(q[0], q[1] + C_PAIR_H * math.exp(-((q[0] - C_PAIR_Y) ** 2) / (2 * 0.3 ** 2)), q[2]) for q in r]
                            for r in d_]
                return d_
            cr, _ = evaluate(res0, ref, tweak=tw)
            r1 = next(r for r in cr if r["box"] == "inner" and r["side"] == sd and r["check"] == C_PAIR_SEC)
            r0 = next(r for r in rows if r["box"] == "inner" and r["side"] == sd and r["check"] == C_PAIR_SEC)
            why = c_cap(cr, sd, C_PAIR_SEC)
            e_bad = not r1["pass_"] and not r1.get("deferred") and (r1.get("ok_e") is False
                                                                    or any("inflections" in w or "extrema" in w for w in why))
            ctl(f"(c-E) an added inflection pair (+{C_PAIR_H} s0.30 at |y| {C_PAIR_Y}) on {C_PAIR_SEC} inner {sd}",
                len(n) == 1 and base_ok.get(("inner", sd, C_PAIR_SEC), False) and e_bad,
                f"base {r0['value']} (c-E {'ok' if r0.get('ok_e') else 'FAIL'}, deferred {bool(r0.get('deferred'))}); "
                f"now {r1['value']}; {why[0] if why else 'no deferral broken'}")
            if (C_TPUSH[0], sd) in cdef:             # ruling-c2.md 3: the deferred trough deepened by 0.010 at its site
                n = []
                def tw(k, box, s_, c_, d_, n=n):
                    if k == "V" and box == "inner" and s_ == sd and c_ == C_TPUSH[0]:
                        n.append(1)
                        return [[(q[0], q[1] - C_TPUSH[2] * math.exp(-((q[0] - C_TPUSH[1]) ** 2) / (2 * 0.3 ** 2)), q[2])
                                 for q in r] for r in d_]
                    return d_
                cr, _ = evaluate(res0, ref, tweak=tw)
                r0 = next(r for r in rows if r["box"] == "inner" and r["side"] == sd and r["check"] == C_TPUSH[0])
                r1 = next(r for r in cr if r["box"] == "inner" and r["side"] == sd and r["check"] == C_TPUSH[0])
                why = c_cap(cr, sd, C_TPUSH[0])
                ctl(f"(c-T) deferred {C_TPUSH[0]} inner {sd} deepened {C_TPUSH[2]} at |y| {C_TPUSH[1]} (must FAIL its cap)",
                    len(n) == 1 and bool(r0.get("deferred")) and any(w.startswith("trough") for w in why),
                    f"base trough {r0['value']['trough']} at {r0.get('trough_at')} (deferred {bool(r0.get('deferred'))}); "
                    f"now {r1['value']['trough']} at {r1.get('trough_at')}; {why[0] if why else 'deferral still holds'}")
            rc = next((r["check"] for r in rows if r["box"] == "inner" and r["side"] == sd and r["kind"] == "residual"), None)
            if (rc, sd) in cdef:                     # ruling-c2.md 1: a +0.08 bump in the S band must FAIL the (c-R) cap
                (cx, cy), a_ = C_RBUMP
                c = (cx, s * cy)
                v0 = residual_at(rows, "inner", sd, c, signed=True)
                md.append(f"- base (c-R) residual at the S-band bump point inner {sd} {c}: {v0}"
                          f"{'' if v0 is not None else ' -> NOT READABLE at its own point (control invalid, ruling-a3.md 4)'}")
                cr, _ = run(blend, out, ref, [{"op": "bump", "obj": obj_of("inner", sd), "c": list(c), "a": a_, "s": 0.50}],
                            tag=f"crbump_{sd}")
                vb = residual_at(cr, "inner", sd, c, signed=True)
                why = c_cap(cr, sd, rc)
                ctl(f"(c-R) S-band bump +{a_} s0.50 inner {sd} at {c} (must FAIL the cap)",
                    v0 is not None and any(w.startswith("S band") for w in why),
                    f"point {vb} (base {v0}); {why[0] if why else 'deferral still holds'}")
        def newly(cr, sd, kinds):
            return [r["check"] for r in cr if r["box"] == "outer" and r["side"] == sd and r["kind"] in kinds
                    and not r["pass_"] and base_ok.get((r["box"], r["side"], r["check"]), False)]
        def rbase(sd, c, tag):                       # ruling-a3.md 4: a control's base is read at its own x and |y|
            v0 = residual_at(rows, "outer", sd, c, signed=True)
            md.append(f"- base residual at the {tag} point outer {sd} {c}: {v0}"
                      f"{'' if v0 is not None else ' -> NOT READABLE at its own point (control invalid, ruling-a3.md 4)'}")
            rep["controls"][f"base at {tag} {sd}"] = {"value": v0, "ok": v0 is not None}
            return v0
        for sd, s in SIDES:                          # ruling-a.md 2, moved by ruling-a3.md 1-2
            c = (-64.5, s * 25.0)
            v0 = rbase(sd, c, "ruling-a3 bump")
            bok = v0 is not None and abs(v0) <= BASE_AT_BUMP
            cok = cok and bok
            md.append(f"  base {'<= ' + str(BASE_AT_BUMP) + ' as required' if bok else 'over ' + str(BASE_AT_BUMP) + ' (ruling-a3.md 1)'}")
            cr, _ = run(blend, out, ref, [{"op": "bump", "obj": obj_of("outer", sd), "c": list(c), "a": 0.08, "s": 0.50}],
                        tag=f"bump08_{sd}")
            vb = residual_at(cr, "outer", sd, c, signed=True)
            resp = None if vb is None or v0 is None else vb - v0
            rrow = next(r for r in cr if r["kind"] == "residual" and r["box"] == "outer" and r["side"] == sd)
            ctl(f"ruling-a3 bump +0.08 s0.50 outer {sd} at {c}", not rrow["pass_"] and resp is not None and resp > RES_MAX,
                f"residual row {rrow['value']} at {rrow['at']}; point {vb} (base {v0}), response {None if resp is None else round(resp, 4)}")
            c = (-64.5, s * TROUGH_Y)
            v0 = rbase(sd, c, "ruling-a3 dent")
            cr, _ = run(blend, out, ref, [{"op": "bump", "obj": obj_of("outer", sd), "c": list(c), "a": -0.08, "s": 0.50}],
                        tag=f"dent08_{sd}")
            rrow = next(r for r in cr if r["kind"] == "residual" and r["box"] == "outer" and r["side"] == sd)
            ctl(f"ruling-a3 dent -0.08 s0.50 outer {sd} at {c}", v0 is not None and not rrow["pass_"],
                f"residual row {rrow['value']} at {rrow['at']}; point {residual_at(cr, 'outer', sd, c, signed=True)} (base {v0})")
            c = (-64.0, s * 24.5)
            v0 = rbase(sd, c, "trough-cap dent")
            cr, _ = run(blend, out, ref, [{"op": "bump", "obj": obj_of("outer", sd), "c": list(c), "a": -0.02, "s": 0.50}],
                        tag=f"dent02_{sd}")
            tb = [m for _, m in defer(cr) if m.startswith("deferred row trough") and m.split(":")[0].endswith(f" {sd}")]
            trow = next(r for r in cr if r["kind"] == "trough" and r["side"] == sd)
            ctl(f"ruling-a3 dent -0.02 s0.50 outer {sd} at {c} against the trough cap", v0 is not None and bool(tb),
                f"trough {trow['value']}; {tb[0] if tb else 'trough deferral still holds'}")
            cr, _ = run(blend, out, ref, [{"op": "groove", "obj": obj_of("outer", sd), "c": s * 25.5, "a": 0.06, "s": 0.30}],
                        tag=f"dip_{sd}")
            nf = newly(cr, sd, ("onset", "roll", "residual"))
            ctl(f"dip 0.06 deep 0.6 wide at |y| 25.5 outer {sd}", bool(nf),
                f"newly failing: {nf[:8]}{' ...' if len(nf) > 8 else ''} (roll rows: {sum('roll' in c_ for c_ in nf)})")
            cr, _ = run(blend, out, ref, [{"op": "yshift", "obj": obj_of("outer", sd), "side": s, "y0": ONSET_FROM, "w": 0.5,
                                           "d": 0.40}], tag=f"onset40_{sd}")
            nf = newly(cr, sd, ("onset",))
            ctl(f"onset moved +0.40 outboard outer {sd}", bool(nf), f"newly failing onset rows: {len(nf)} {nf[:4]}")
        md.append("")
        pos_all = True
        for r in rows:                               # ruling-a.md 3: the crisp-roll variant (onset 26.3) on the real rows
            if r["kind"] != "onset" or not r.get("profile"):
                continue
            A = np.array(r["profile"], float); y, z = A[:, 0], A[:, 1]
            if y[0] > 24.5 or y[-1] < 26.75:
                continue
            yo, ye = 26.3, min(ROLL_END, float(y[-1]))
            zf, ze = float(np.interp(24.5, y, z)), float(np.interp(ye, y, z))
            t = np.clip((y - yo) / (ye - yo), 0.0, 1.0)
            zv = np.where(y <= 24.5, z, zf - (zf - ze) * (1 - np.sqrt(1 - t * t)))
            onv = onset_of(y, zv)
            ph = tuple(r.get("phys") or (True, True))
            r0 = max([abs(b) for _, b in read_vrun(list(y), list(zv), ph)[3]], default=None)
            r1 = max([abs(b) for _, b in read_vrun(list(y), list(zv), ph, None if onv is None else onv - 0.5)[3]], default=0.0)
            th = np.linspace(0, math.pi / 2, 25)
            poly = np.vstack([A[y <= 24.5], [[yo, zf]], np.column_stack([yo + (ye - yo) * np.sin(th[1:]),
                                                                       zf - (zf - ze) * (1 - np.cos(th[1:]))])])
            rl = read_roll(poly, onv) if onv is not None else None
            good = onv is not None and r1 <= RES_MAX and rl["monotone"] and not rl["inflections"] and rl["step_deg"] <= ROLL_STEP_MAX
            pos_all = pos_all and good
            band = r.get("c2") is not None and onv is not None and abs(onv - r["c2"]) > ONSET_BAND
            md.append(f"- positive: crisp roll (onset 26.3) on {r['side']} {r['check'][6:]}: onset {None if onv is None else round(onv, 3)}, "
                      f"residual {round(r1, 4)} (without the stop {None if r0 is None else round(r0, 4)}), roll {rl} -> "
                      f"{'PASS as required' if good else 'FAILED (row broken)'}; band check (off here) "
                      f"{'would flag it vs c2 ' + str(r.get('c2')) if band else 'clear'}")
        cok = cok and pos_all
        md.append("")
        dbad = defer(rows)                           # the main rows' own deferral state (defer() is idempotent on rows)
        def tctl(tag, kind, sd, rc, fn, want):       # ruling-a2.md 5: each deferral cap must FAIL when pushed past it
            hold = next((r for r in rows if r["box"] == "outer" and r["side"] == sd and r["check"] == rc), None)
            pre = hold is not None and bool(hold.get("deferred")) and not hold["pass_"] \
                and not any(m.startswith(f"deferred row {rc} {sd}") for _, m in dbad)
            n = []
            def tw(k, box, s_, c_, d_):
                if k == kind and box == "outer" and s_ == sd and c_ == rc:
                    n.append(1)
                    return fn(d_)
                return d_
            cr, _ = evaluate(res0, ref, tweak=tw)
            r1 = next(r for r in cr if r["box"] == "outer" and r["side"] == sd and r["check"] == rc)
            bad_ = [m for _, m in defer(cr) if m.startswith(f"deferred row {rc} {sd}")]
            hit = bool(bad_) and want in bad_[0]
            ctl(tag, pre and len(n) == 1 and hit, f"base deferred {pre}; edited {len(n)}x; now {r1['value']}, amp {r1.get('amp')}, "
                f"dip {r1.get('dip')}; {bad_[0] if bad_ else 'deferral still holds'}")
        def roll_pair(pl, on, avoid):
            P = np.asarray(pl, float).copy()
            ym = next((y for y in np.arange(on + 0.15, min(ROLL_END, P[-1, 0]) - 0.1, 0.05)
                       if all(abs(y - a) > 0.25 for a in avoid)), None)
            if ym is None:
                return P
            keep = P[np.abs(P[:, 0] - ym) > 0.05]
            ins = np.array([[y, np.interp(y, P[:, 0], P[:, 1]) - (0.004 if k == 1 else 0.0)]
                            for k, y in enumerate((ym - 0.04, ym, ym + 0.04))])
            Q = np.vstack([keep, ins])
            return Q[np.argsort(Q[:, 0], kind="stable")]
        def roll_turn(pl, on, add):              # ruling-a4.md 1: raise the first vertex after the onset until the turn grows by add
            P = np.asarray(pl, float).copy()
            P = P[np.argsort(P[:, 0], kind="stable")]
            i1 = int(np.argmax(P[:, 0] > on + 1e-6))
            t0 = read_roll(P, on)["step_deg"]
            lo, hi = 0.0, 0.1
            for _ in range(50):
                mid = (lo + hi) / 2
                Q = P.copy(); Q[i1, 1] += mid
                lo, hi = (lo, mid) if read_roll(Q, on)["step_deg"] >= t0 + add else (mid, hi)
            P[i1, 1] += hi
            return P
        def n_push(rs, h):
            amp, at = n_amp_at([P for P, _ in rs])
            if at is None:
                return rs
            j, u, b = at
            out_ = [(P.copy(), L) for P, L in rs]
            i = int(np.argmin(np.abs(out_[j][0][:, 0] - u)))
            out_[j][0][i, 1] += math.copysign(h, b)
            return out_
        def v_push(runs, at, h):
            return [[(q[0], q[1] + (math.copysign(h, at[1]) if abs(q[0] - at[0]) < 1e-6 else 0.0), q[2]) for q in r]
                    for r in runs]
        def dip_push(runs, h):
            _, at = n_dip(runs)
            if at is None:
                return runs
            out_ = [list(pl) for pl in runs]
            u, z = out_[at[0]][at[1]]
            out_[at[0]][at[1]] = (u, z - h)
            return out_
        inh = json.loads(INH.read_text()).get("deferrals", {}).get("item3", []) if INH.exists() else []
        for sd, s in SIDES:
            rl = [d for d in inh if d.get("kind") == "roll" and d["side"] == sd]
            inh_r = [d for d in rl if not d.get("type")]
            for d in inh_r[len(inh_r) // 2:len(inh_r) // 2 + 1] + [d for d in rl if d.get("type")]:
                on = next(r["value"] for r in rows if r["side"] == sd and r["check"] == "onset " + d["check"][5:])
                tctl(f"deferred {d['check']} {sd} with an added inflection pair", "roll", sd, d["check"],
                     lambda pl, on=on, av=d["inflections_at"]: roll_pair(pl, on, av), "inflections")
                if d.get("type"):                    # ruling-a4.md 1-2: the traded rows also fail at turn + 0.3
                    tctl(f"deferred {d['check']} {sd} turn +0.3 at the first facet after the onset", "roll", sd, d["check"],
                         lambda pl, on=on: roll_turn(pl, on, 0.3), "largest turn")
            for d in inh:
                if d["side"] != sd or d.get("kind") not in ("V", "N"):
                    continue
                if d["check"].startswith("N 3.25"):
                    tctl(f"deferred {d['check']} {sd} amp +0.010", "N", sd, d["check"], lambda rs: n_push(rs, 0.010), "amp")
                if d["check"] == "V x |y| 26":
                    at = next(r.get("amp_at") for r in rows if r["side"] == sd and r["box"] == "outer" and r["check"] == d["check"])
                    tctl(f"deferred {d['check']} {sd} amp +0.002", "V", sd, d["check"],
                         lambda runs, at=at: v_push(runs, at, 0.002), "amp")
                if "dip_max" in d:
                    tctl(f"deferred {d['check']} {sd} dip +0.006", "Nraw", sd, d["check"], lambda runs: dip_push(runs, 0.006), "dip")
        def roll_pair_at(pl, ys, h=0.006):           # ruling-a6.md 3: curve, dip, curve at ys[0], ys[1], 2*ys[1]-ys[0]
            P = np.asarray(pl, float).copy()          # (read_roll reports the pair at ys[0] and ys[1]; 0.006 is the
            P = P[np.argsort(P[:, 0], kind="stable")]  # least dip that turns the x -66 facet corner at |y| 26.232)
            y = (ys[0], ys[1], 2 * ys[1] - ys[0])
            keep = P[(P[:, 0] < y[0] - 0.01) | (P[:, 0] > y[2] + 0.01)]
            ins = np.array([[v, np.interp(v, P[:, 0], P[:, 1]) - (h if k == 1 else 0.0)] for k, v in enumerate(y)])
            Q = np.vstack([keep, ins])
            return Q[np.argsort(Q[:, 0], kind="stable")]
        def roll_to(pl, on, deg):                    # ruling-a6.md 3: the first facet after the onset turned to deg
            P = np.asarray(pl, float)
            return roll_turn(P, on, deg - read_roll(P[np.argsort(P[:, 0], kind="stable")], on)["step_deg"])
        def rtw(kind, sd, rc, fn, n):
            def tw(k, box, s_, c_, d_):
                if k == kind and box == "outer" and s_ == sd and c_ == rc:
                    n.append(1)
                    return fn(d_)
                return d_
            return tw
        for sd, s in SIDES:                          # ruling-a6.md 3: the strict x -66 roll rows (deferrals removed)
            for rc, sp in STRICT_ROLL.items():
                hold = next((r for r in rows if r["box"] == "outer" and r["side"] == sd and r["check"] == rc), None)
                on = next((r["value"] for r in rows if r["side"] == sd and r["check"] == "onset " + rc[5:]), None)
                pre = hold is not None and hold["pass_"] and not hold.get("deferred") and on is not None
                cok = cok and pre
                md.append(f"- strict row {rc} {sd} (no deferral): {None if hold is None else hold['value']} -> "
                          f"{'PASS strictly as required' if pre else 'NOT A STRICT PASS (ruling-a6.md 3)'}")
                for tag, fn in ((f"an added inflection pair at |y| {sp['pair'][0]}/{sp['pair'][1]}",
                                 lambda pl, sp=sp: roll_pair_at(pl, sp["pair"])),
                                (f"the turn pushed to {sp['turn']} deg at the first facet after the onset",
                                 lambda pl, on=on, sp=sp: roll_to(pl, on, sp["turn"]))):
                    n = []
                    cr, _ = evaluate(res0, ref, tweak=rtw("roll", sd, rc, fn, n))
                    defer(cr)
                    r1 = next(r for r in cr if r["box"] == "outer" and r["side"] == sd and r["check"] == rc)
                    ctl(f"strict {rc} {sd} with {tag}", pre and len(n) == 1 and not r1["pass_"] and not r1.get("deferred"),
                        f"edited {len(n)}x; now {r1['value']}")
        for sd, s in SIDES:                          # ruling-a6.md 4, ruling-a7.md: the tongue groove row
            hold = next(r for r in rows if r["kind"] == "tongue" and r["side"] == sd)
            c2v = tg["c2"][sd]
            pos = hold["pass_"] and c2v["dihedral"] <= TG_DIH and c2v["min_nz"] >= TG_NZ
            cok = cok and pos
            md.append(f"- positive: tongue row {sd}: this blend {hold['value']}; frozen c2 {c2v} -> "
                      f"{'both PASS as required' if pos else 'FAILED (ruling-a6.md 4)'}")
            def row1_at(G, z):
                G = np.asarray(G, float).copy(); G[1, :, 2] = z
                return G
            cases = [("nb2's row 1 at seal height", lambda G, sd=sd: row1_at(G, tg["nb2_row1_z"][sd]), "row")]
            cases += [(f"{g['tag']} row 1 cols {g['cols'][0]}-{g['cols'][-1]} moved {g['d']} along the inward normal",
                       lambda G, g=g: tongue_groove(G, g["d"], tuple(g["cols"])), g["must_fail"]) for g in tg["groove_controls"]]
            for tag, fn, must in cases:
                n = []
                cr, _ = evaluate(res0, ref, tweak=rtw("tongue", sd, "tongue groove", fn, n))
                r1 = next(r for r in cr if r["kind"] == "tongue" and r["side"] == sd)
                failed = not r1["pass_"] if must == "row" else not r1["ok_b"]
                ctl(f"tongue {sd} {tag} (must FAIL {'the row' if must == 'row' else '(b) the dihedral'})", len(n) == 1 and failed,
                    f"now {r1['value']} at {r1['at']}; (a) {'ok' if r1['ok_a'] else 'FAIL'}, (b) {'ok' if r1['ok_b'] else 'FAIL'}")
        for sd, s in SIDES:
            w = [WIT["notch"][0], s * WIT["notch"][1], WIT["notch"][2]]
            for op in ({"op": "kink", "obj": f"{sd} wing front top", "c": w, "r": 0.8, "deg": 50},
                       {"op": "prick", "obj": f"{sd} wing front top", "c": w, "d": 0.10}):
                cr, _ = run(blend, out, ref, [op], tag=f"{op['op']}_{sd}")
                j = next(r for r in cr if r["check"] == "wing_normal_jump notch" and r["side"] == sd)
                ctl(f"{op['op']} at the notch {sd}", not j["pass_"], f"notch jump {j['value']} deg at {j['at']}")
        for sd, s in SIDES:        # ruling-fold2 1: the seam-wall mask at the real gap
            j0 = next(r for r in rows if r["check"] == "wing_normal_jump fold" and r["side"] == sd)
            pos = j0.get("seam_masked", 0) > 0; cok = cok and pos
            md.append(f"- positive: seam-lip edges with the real bonnet across the gap are masked {sd}: "
                      f"{j0.get('seam_masked')} edges, max {j0.get('seam_masked_max_deg')} deg, median gap "
                      f"{j0.get('gap_median')} (n {j0.get('gap_median_n')}) -> {'masked as required' if pos else 'NOT MASKED (rule broken)'}")
            for tag, op in ((f"bonnet +0.15 aft at |y| 21.5 {sd}",
                             {"op": "shift", "obj": GAP_OBJ, "c": [-67.0, s * 21.5], "r": 0.5, "d": [0.15, 0.0, 0.0]}),
                            (f"30 deg kink on unmasked skin within 0.5 of the fold witness {sd}",
                             {"op": "kink", "obj": f"{sd} wing front top", "c": [-66.85, s * 22.2, 23.2], "r": 0.4, "deg": 30})):
                cr, _ = run(blend, out, ref, [op], tag=tag.split()[0] + f"_{op['op']}_{sd}")
                j = next(r for r in cr if r["check"] == "wing_normal_jump fold" and r["side"] == sd)
                ctl(tag, not j["pass_"], f"fold jump {j['value']} deg at {j['at']}, seam-masked {j.get('seam_masked')} "
                    f"(base {j0.get('seam_masked')})")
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
