#!/usr/bin/env python3
"""G-wiper (round 18, c3 Item 4; final ruling §4, Amendment 5.2): the headlamp wipers against the frozen photo-front read.

  python3 wiper.py --blend F.blend --out DIR [--controls]

Target: face_targets.json::lamp_optics.wiper (blade columns and arm rows read at the frozen photo-front camera in the face
frame (ruling-i4 §1: v - dv(u)) and projected on to the c2 lens foot and lamp chin; R side, L = y mirrored) and
lamp_optics.divider. ruling-i4b §3: the read is the shape target and the lateral anchor moves DY = +1.08 outboard, so every
read station is taken at |y| + DY. ruling-i4c §3: the blade is `<L> headlamp wiper` (counted by the face guard with the
lamp), the arm and pivot are `<L> headlamp wiper arm`; the two are read together and must be exactly three closed shells
(blade, arm, pivot; each named by the nearest read centroid). Rows per side; a station whose scan finds nothing FAILs. Each station is scanned
the way the read sampled it: a blade column along its read column (top to bottom point, in yz), an arm row (and the re-read
arm extension down to the pivot, ruling-i4b §4) along the horizontal; the run is converted to the bar's thickness across its
axis (times |d_z| for the level blade, times sin of the frozen arm angle for the arm rows, of the extension's angle for the
extension); the midpoint offset is taken uncorrected (the stricter of the two). A column whose top or bottom ray
left the lens and chin (the read hit the bumper there) scans along the direction interpolated from its nearest on-chin columns; its
frozen centre is kept as read:
  centre   the run's midpoint is <= 0.30 from the frozen centre
  width    every thickness >= 0.45; every arm thickness >= 0.50
  arm_thick every arm thickness <= 0.70 (ruling-i4b §4)
  arm_len  >= 90 % of the read arm polyline (top row, rows, extension, pivot; 0.02 steps in yz) has the arm on its
           horizontal scan within 0.30 (ruling-i4b §4)
  pivot    the pivot shell's y and z extents in [0.80, 1.10], its centre <= 0.30 from the read pivot, proud in
           [0.20, 0.35] and attach >= 0.10 at the read pivot (ruling-i4b §4)
  proud    at every station's midpoint: (host x - wiper front x) * |n_x| of the host's normal in [0.20, 0.30]
  attach   at every station's midpoint: (wiper back x - host x) * |n_x| >= 0.10 (no gap, overlap into the chin)
  divider  max |y| of the wiper + 0.60 <= min |y| of the divider read (ruling-i4 §2)
  P5       welded edges: 0 open, 0 multi-use, 0 flipped, no collapsed triangle (area < 1e-10)
  mask     every vertex inside guard.json regress box "wiper R"/"wiper L"
  placement >= 85 % of the wiper's photo-front silhouette (0.5 px raster) lies inside the photo lamp_opening polygon
           after the face grids' dv correction (ruling-i4 §2); binding on R, recorded on L (ruling-i4b §3)
  gap      the photo-front gap from the blade's inboard end (projected u extreme) to the headlamp's visible inner end
           (first-hit grid, as the face report's unit contours), over the px/mm of |y| 9.71 +-0.5 at X_E, Z_E, is the
           photo's (R 2.51, L 3.26) +-0.40 (ruling-i4b §3)
  split    the blade shell is the whole of `<L> headlamp wiper`, arm and pivot are `<L> headlamp wiper arm` (ruling-i4c §3)
  symmetry the R wiper's vertices and the L wiper's mirrored in y lie within 0.01 of each other both ways (ruling-i4c §2)
Ruling-i4c §1: placement binds on the blade shell's silhouette alone (the whole wiper is recorded as placement_whole); §2:
the gap binds on R, L is recorded under the OPEN L-registration.
Host = `<L> lamp chin`, `<L> headlamp`, `Front bumper` (the objects the read hit).
--controls mutate the R wiper and must FAIL the named row: arm compressed to 0.40 (width), all z + 0.50 (centre), arm
moved forward by its seat + 0.06 (attach), arm's outboard end stretched to |y| 22.5 (divider), all z + 0.60 on to the
lens centre (centre or placement; ruling-i4 §3); ruling-i4b: arm widened to 1.5 (arm_thick), arm cut to 50 % of its length
(arm_len), pivot removed (pivot); ruling-i4c: R wiper shifted +0.60 in |y| (gap), -0.60 (gap or centre; ruling-i4d §1a:
b6's gap sits 0.33 over the photo's, so -0.60 stays inside the band) and -0.80 (gap alone, ruling-i4d §1b), the blade alone lowered 0.60
(placement), the boss's vertices cast one by one on to the host as the first b5 had them (mask), and the L wiper alone
shifted 0.30 outboard (symmetry). A control's other failing rows are printed as "also fails".
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
REF = HERE.parent.parent / "ref"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
STEP = 0.005
DY = 1.08
CONTROLS = {"arm_040": ("width", "R"), "z_050": ("centre", "R"), "float_005": ("attach", "R"), "divider": ("divider", "R"),
            "z_060": ("centre|placement", "R"), "arm15": ("arm_thick", "R"), "arm_50": ("arm_len", "R"),
            "pivot_removed": ("pivot", "R"), "shift_p060": ("gap", "R"), "shift_m060": ("gap|centre", "R"), "shift_m080": ("gap", "R"),
            "blade_down060": ("placement", "R"), "percast": ("mask", "R")}
SYM_TOL, SYM_CTL = 0.01, 0.30
DIV_MARGIN, PLACE_MIN = 0.60, 0.85
ARM_W, ARM_MAX, LEN_MIN, LEN_STEP = 0.54, 0.70, 0.90, 0.02
PIV_D, PIV_PROUD, PIV_OFF = (0.80, 1.10), (0.20, 0.35), 0.30
GAP, GAP_TOL, PXMM_AT = {"R": 2.51, "L": 3.26}, 0.40, (-70.26, 9.71, 19.95)


def worker(out, controls):
    import bmesh
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    lo = json.loads((REF / "face_targets.json").read_text())["lamp_optics"]
    box = json.loads((REF / "guard.json").read_text())["regress"]["boxes"]
    div_y = min(abs(p["pt"][1]) for p in lo["divider"])
    dg = bpy.context.evaluated_depsgraph_get()

    def world(o):
        e = o.evaluated_get(dg); m = e.to_mesh()
        V = [tuple(o.matrix_world @ v.co) for v in m.vertices]; F = [tuple(p.vertices) for p in m.polygons]
        e.to_mesh_clear()
        return V, F

    def shells(V, F):
        par = list(range(len(V)))
        def find(i):
            while par[i] != i:
                par[i] = par[par[i]]; i = par[i]
            return i
        for f in F:
            for a in f[1:]:
                par[find(a)] = find(f[0])
        groups = {}
        for i, f in enumerate(F):
            groups.setdefault(find(f[0]), []).append(i)
        return [[F[i] for i in g] for g in groups.values()]

    def p5(V, F):
        key = {}; idx = [key.setdefault((round(x, 6), round(y, 6), round(z, 6)), len(key)) for x, y, z in V]
        use = {}; collapsed = 0
        for f in F:
            f = [idx[i] for i in f]
            for a, b in zip(f, f[1:] + f[:1]):
                use.setdefault((min(a, b), max(a, b)), []).append(a < b)
        for f in F:
            P = [Vector(V[i]) for i in f]
            for k in range(1, len(P) - 1):
                collapsed += (P[k] - P[0]).cross(P[k + 1] - P[0]).length / 2 < 1e-10
        return {"open": sum(len(u) == 1 for u in use.values()), "multi": sum(len(u) > 2 for u in use.values()),
                "flipped": sum(len(u) == 2 and u[0] == u[1] for u in use.values()), "collapsed": collapsed}

    def tree(V, F):
        return BVHTree.FromPolygons([Vector(v) for v in V], F)

    def hits(t, y, z):
        """x of every surface crossing along +x at (y, z)."""
        xs, o = [], Vector((-120.0, y, z))
        while True:
            h = t.ray_cast(o, Vector((1, 0, 0)))
            if h[0] is None:
                return xs
            xs.append(h[0].x); o = Vector((h[0].x + 1e-5, y, z))

    def run(t, c, d):
        """Hit interval along the yz direction d through c: (lo, hi) offsets of the run nearest to c, or None."""
        ts = [i * STEP for i in range(-int(1.2 / STEP), int(1.2 / STEP) + 1)]
        on = [bool(hits(t, c[0] + s * d[0], c[1] + s * d[1])) for s in ts]
        if not any(on):
            return None
        best = min((i for i, v in enumerate(on) if v), key=lambda i: abs(ts[i]))
        a = b = best
        while a > 0 and on[a - 1]: a -= 1
        while b < len(ts) - 1 and on[b + 1]: b += 1
        return ts[a] - STEP / 2, ts[b] + STEP / 2

    import itertools
    W = lo["wiper"]
    Bl, A, E, PV = W["blade"], [a["centre"]["pt"] for a in W["arm"]], [e["centre"]["pt"] for e in W["arm_ext"]], W["pivot"]
    pivot = (PV["centre"]["pt"][1] + DY, PV["centre"]["pt"][2])
    # the read arm polyline in (|y| + DY, z): top row .. lower row, extension, pivot
    POLY = [(q[1] + DY, q[2]) for q in A + E] + [pivot]
    TGT = {"blade": (sum(b["centre"]["pt"][1] for b in Bl) / len(Bl) + DY, sum(b["centre"]["pt"][2] for b in Bl) / len(Bl)),
           "arm": (sum(q[0] for q in POLY[:-1]) / (len(POLY) - 1), sum(q[1] for q in POLY[:-1]) / (len(POLY) - 1)),
           "pivot": pivot}

    def classify(V, sh):
        """Each shell named after the nearest read centroid (one name per shell); None for a part with no shell."""
        cen = [(sum(abs(V[i][1]) for f in g for i in f) / sum(len(f) for f in g),
                sum(V[i][2] for f in g for i in f) / sum(len(f) for f in g)) for g in sh]
        names = list(TGT)
        best = min(itertools.permutations(names, min(len(sh), 3)),
                   key=lambda pm: sum(((cen[i][0] - TGT[n][0]) ** 2 + (cen[i][1] - TGT[n][1]) ** 2) ** .5 for i, n in enumerate(pm)))
        parts = {n: None for n in names}
        for i, n in enumerate(best):
            parts[n] = sh[i]
        return parts

    def near_poly(q):
        """Nearest point on POLY to q (|y|, z) and its arc length from the top."""
        best, acc = None, 0.0
        for (ay, az), (by, bz) in zip(POLY, POLY[1:]):
            dy, dz = by - ay, bz - az; L2 = dy * dy + dz * dz
            t = max(0.0, min(1.0, ((q[0] - ay) * dy + (q[1] - az) * dz) / L2))
            c = (ay + t * dy, az + t * dz); d = ((q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2) ** .5
            if best is None or d < best[0]:
                best = (d, c, acc + t * L2 ** .5, (dy / L2 ** .5, dz / L2 ** .5))
            acc += L2 ** .5
        return best

    def check(L, s, V, F, host, nb):
        rows = {k: {"ok": True, "worst": None, "notes": []} for k in
                ("shells", "split", "centre", "width", "arm_thick", "arm_len", "proud", "attach", "pivot", "divider", "P5", "mask")}
        def bad(row, note):
            rows[row]["ok"] = False; rows[row]["notes"].append(note)
        sh = shells(V, F)
        if len(sh) > 3:
            bad("shells", f"{len(sh)} shells, need blade + arm + pivot")
            return rows
        parts = classify(V, sh)
        miss = [n for n, g in parts.items() if g is None]
        if miss:
            bad("shells", f"{len(sh)} shells, no {' / '.join(miss)}")
        rows["shells"]["worst"] = len(sh)
        # ruling-i4c §3: the blade alone is `<L> headlamp wiper` (the face guard's lamp groups), arm + pivot `<L> headlamp wiper arm`
        if nb is None:
            bad("split", f"no object {L} headlamp wiper arm")
        else:
            fb = {tuple(f) for f in F[:nb]}
            wrong = [n for n, g in parts.items() if g is not None and any((tuple(f) in fb) != (n == "blade") for f in g)]
            rows["split"]["worst"] = wrong
            if wrong: bad("split", f"shell(s) {wrong} in the wrong object")
        if parts["blade"] is None or parts["arm"] is None:
            return rows
        blade, arm = tree(V, parts["blade"]), tree(V, parts["arm"])
        stations = []
        on = [b["top"]["obj"].endswith(("lamp chin", "headlamp")) and b["bottom"]["obj"].endswith(("lamp chin", "headlamp")) for b in Bl]
        def col_dir(i):
            t_, b_ = Bl[i]["top"]["pt"], Bl[i]["bottom"]["pt"]
            v = (b_[1] - t_[1], b_[2] - t_[2]); n = (v[0] ** 2 + v[1] ** 2) ** .5
            return v[0] / n, v[1] / n
        for i, b in enumerate(Bl):
            if on[i]:
                dy, dz = col_dir(i)
            else:   # a ray past the chin hit another object at another depth: the image column's projection is smooth in u
                a = max(j for j in range(i) if on[j]); z = min(j for j in range(i + 1, len(Bl)) if on[j]); w = (i - a) / (z - a)
                (ay, az), (zy, zz) = col_dir(a), col_dir(z); dy, dz = ay + w * (zy - ay), az + w * (zz - az)
                n = (dy * dy + dz * dz) ** .5; dy, dz = dy / n, dz / n
            c = b["centre"]["pt"]
            stations.append(("blade", b["u"], blade, (s * (c[1] + DY), c[2]), (s * dy, dz), abs(dz), 0.45))
        sin_of = lambda p, q: abs(q[2] - p[2]) / ((q[1] - p[1]) ** 2 + (q[2] - p[2]) ** 2) ** .5
        sin_t = sin_of(A[0], A[-1]); sin_e = sin_of(A[-1], (0, pivot[0] - DY, pivot[1]))
        for a in W["arm"]:
            c = a["centre"]["pt"]; stations.append(("arm", a["v"], arm, (s * (c[1] + DY), c[2]), (1.0, 0.0), sin_t, 0.50))
        for e in W["arm_ext"]:
            c = e["centre"]["pt"]; stations.append(("arm", e["v"], arm, (s * (c[1] + DY), c[2]), (1.0, 0.0), sin_e, 0.50))
        cen = []; wid = []; awid = []; pro = []; att = []
        for kind, k, t, c, d, f, wmin in stations:
            r = run(t, c, d)
            if r is None:
                for row in ("centre", "width", "proud", "attach"):
                    bad(row, f"{kind} {k:.0f}: no wiper on the scan")
                continue
            mid = (r[0] + r[1]) / 2; w = (r[1] - r[0]) * f
            cen.append(abs(mid)); wid.append(w)
            if abs(mid) > 0.30: bad("centre", f"{kind} {k:.0f}: midpoint {mid:+.3f} from the frozen centre")
            if w < wmin: bad("width", f"{kind} {k:.0f}: {w:.3f} < {wmin}")
            if kind == "arm":
                awid.append(w)
                if w > ARM_MAX: bad("arm_thick", f"arm {k:.0f}: {w:.3f} > {ARM_MAX}")
            y, z = c[0] + mid * d[0], c[1] + mid * d[1]
            xs = hits(t, y, z); h = host.ray_cast(Vector((-120.0, y, z)), Vector((1, 0, 0)))
            if len(xs) < 2 or h[0] is None:
                bad("proud", f"{kind} {k:.0f}: no front/back/host hit"); bad("attach", f"{kind} {k:.0f}: no hit")
                continue
            nx = abs(h[1].x); p = (h[0].x - xs[0]) * nx; e = (xs[-1] - h[0].x) * nx
            pro.append(p); att.append(e)
            if not 0.20 <= p <= 0.30: bad("proud", f"{kind} {k:.0f}: {p:.3f} proud")
            if e < 0.10: bad("attach", f"{kind} {k:.0f}: overlap {e:+.3f}")
        rows["centre"]["worst"] = round(max(cen), 4) if cen else None
        rows["width"]["worst"] = round(min(wid), 4) if wid else None
        rows["arm_thick"]["worst"] = round(max(awid), 4) if awid else None
        rows["proud"]["worst"] = [round(min(pro), 4), round(max(pro), 4)] if pro else None
        rows["attach"]["worst"] = round(min(att), 4) if att else None
        # arm length: the read polyline sampled every LEN_STEP, covered where the arm is on its horizontal scan within 0.30
        cov = tot = 0
        for (ay, az), (by, bz) in zip(POLY, POLY[1:]):
            n = max(1, round(((by - ay) ** 2 + (bz - az) ** 2) ** .5 / LEN_STEP))
            for i in range(n):
                q = (ay + (by - ay) * (i + .5) / n, az + (bz - az) * (i + .5) / n); tot += 1
                r = run(arm, (s * q[0], q[1]), (1.0, 0.0))
                cov += r is not None and abs((r[0] + r[1]) / 2) <= 0.30
        rows["arm_len"]["worst"] = round(cov / tot, 4)
        if cov / tot < LEN_MIN: bad("arm_len", f"{cov / tot:.1%} of the read arm covered < {LEN_MIN:.0%}")
        if parts["pivot"] is None:
            bad("pivot", "no pivot shell")
        else:
            iv = {i for f in parts["pivot"] for i in f}
            ys, zs = [abs(V[i][1]) for i in iv], [V[i][2] for i in iv]
            dyz = (max(ys) - min(ys), max(zs) - min(zs))
            off = (((max(ys) + min(ys)) / 2 - pivot[0]) ** 2 + ((max(zs) + min(zs)) / 2 - pivot[1]) ** 2) ** .5
            xs = hits(tree(V, parts["pivot"]), s * pivot[0], pivot[1])
            h = host.ray_cast(Vector((-120.0, s * pivot[0], pivot[1])), Vector((1, 0, 0)))
            pw = {"d_yz": [round(dyz[0], 4), round(dyz[1], 4)], "centre_off": round(off, 4)}
            if not all(PIV_D[0] <= d <= PIV_D[1] for d in dyz): bad("pivot", f"diameter {dyz[0]:.3f} x {dyz[1]:.3f} not in {PIV_D}")
            if off > PIV_OFF: bad("pivot", f"centre {off:.3f} from the read pivot > {PIV_OFF}")
            if len(xs) < 2 or h[0] is None:
                bad("pivot", "no front/back/host hit at the read pivot")
            else:
                nx = abs(h[1].x); pw["proud"] = round((h[0].x - xs[0]) * nx, 4); pw["attach"] = round((xs[-1] - h[0].x) * nx, 4)
                pw["host"] = host_name(h[2])
                if not PIV_PROUD[0] <= pw["proud"] <= PIV_PROUD[1]: bad("pivot", f"proud {pw['proud']:.3f} not in {PIV_PROUD}")
                if pw["attach"] < 0.10: bad("pivot", f"attach {pw['attach']:+.3f}")
            rows["pivot"]["worst"] = pw
        ymax = max(abs(V[i][1]) for f in F for i in f)
        rows["divider"]["worst"] = round(div_y - ymax, 4)
        if ymax + DIV_MARGIN > div_y: bad("divider", f"max |y| {ymax:.3f} + {DIV_MARGIN} > divider {div_y:.3f}")
        rows["P5"]["worst"] = p5(V, F)
        if any(rows["P5"]["worst"].values()): bad("P5", str(rows["P5"]["worst"]))
        (x0, y0, z0), (x1, y1, z1) = box[f"wiper {L}"]
        out_ = [v for v in V if not (x0 <= v[0] <= x1 and y0 <= v[1] <= y1 and z0 <= v[2] <= z1)]
        rows["mask"]["worst"] = len(out_)
        if out_: bad("mask", f"{len(out_)} vertices outside the box")
        return rows

    def mutate(V, F, op, s, host):
        parts = classify(V, shells(V, F))
        armv = sorted({i for f in parts["arm"] for i in f}); V = [list(v) for v in V]
        if op in ("z_050", "z_060"):
            for v in V: v[2] += 0.50 if op == "z_050" else 0.60
        elif op == "float_005":
            for i in armv: V[i][0] -= 0.17 + 0.06
        elif op in ("arm_040", "arm15", "arm_50"):
            top, end = POLY[0], POLY[-1]; L_ = ((end[0] - top[0]) ** 2 + (end[1] - top[1]) ** 2) ** .5
            for i in armv:
                q = (abs(V[i][1]), V[i][2]); d, c, t, u = near_poly(q)
                if op == "arm_50":   # slide every vertex toward the top: the arm keeps its section, half its length
                    k = 0.5 * t
                    if t > 0:
                        y = top[0] + (end[0] - top[0]) * k / L_ + (q[0] - c[0]); z = top[1] + (end[1] - top[1]) * k / L_ + (q[1] - c[1])
                    else:
                        y, z = q
                else:
                    f = (0.40 if op == "arm_040" else 1.50) / ARM_W
                    y, z = c[0] + (q[0] - c[0]) * f, c[1] + (q[1] - c[1]) * f
                V[i][1], V[i][2] = s * y, z
        elif op == "divider":
            ym = max(V[i][1] for i in armv)
            for i in armv:
                if V[i][1] > ym - 0.6: V[i][1] = 22.5
        elif op == "pivot_removed":
            pf = {tuple(f) for f in parts["pivot"]}
            F = [f for f in F if tuple(f) not in pf]
        elif op in ("shift_p060", "shift_m060", "shift_m080"):
            for v in V: v[1] += s * {"shift_p060": 0.60, "shift_m060": -0.60, "shift_m080": -0.80}[op]
        elif op == "blade_down060":
            for i in {i for f in parts["blade"] for i in f}: V[i][2] -= 0.60
        elif op == "percast":   # the first b5's boss: every (front, back) vertex pair cast on its own along +x
            iv = sorted({i for f in parts["pivot"] for i in f})
            for j, i in enumerate(iv):
                h = host.ray_cast(Vector((-90.0, V[i][1], V[i][2])), Vector((1, 0, 0)))
                if h[0] is not None:
                    V[i][0] = h[0].x - 0.28 if j % 2 == 0 else h[0].x + 0.17
        return [tuple(v) for v in V], F

    def blade_idx(V, F):
        parts = classify(V, shells(V, F))
        return sorted({i for f in parts["blade"] for i in f}) if parts["blade"] else []

    res, meshes, units, hnames = {}, {}, {}, []
    def host_name(fi):
        for lo_, hi_, n in hnames:
            if lo_ <= fi < hi_:
                return n
        return None
    for s, L in ((1, "R"), (-1, "L")):
        o = bpy.data.objects.get(f"{L} headlamp wiper")
        if o is None:
            res[L] = {"missing": {"ok": False, "notes": [f"no object {L} headlamp wiper"]}}; continue
        hv, hf = [], []; hnames.clear()
        for n in (f"{L} lamp chin", f"{L} headlamp", "Front bumper"):
            v, f = world(bpy.data.objects[n]); k = len(hv); hnames.append((len(hf), len(hf) + len(f), n))
            hv += v; hf += [tuple(i + k for i in p) for p in f]
        host = tree(hv, hf)
        units[L] = world(bpy.data.objects[f"{L} headlamp"])[0]
        V, F = world(o); nb = len(F); oa = bpy.data.objects.get(f"{L} headlamp wiper arm")
        if oa is None:
            nb = None
        else:
            Va, Fa = world(oa); F = F + [tuple(i + len(V) for i in f) for f in Fa]; V = V + Va
        res[L] = check(L, s, V, F, host, nb); meshes[L] = (V, F, blade_idx(V, F), L)
        if controls:
            res.setdefault("controls", {})
            for op, (row, sides) in CONTROLS.items():
                if L not in sides:
                    continue
                mv = mutate(V, F, op, s, host); r = check(L, s, *mv, host, nb); meshes[f"control {op} {L}"] = (*mv, blade_idx(*mv), L)
                rs = [x for x in row.split("|") if x in r]
                c = res["controls"].setdefault(op, {"row": row, "failed": False, "notes": [], "also": []})
                c["failed"] |= any(not r[x]["ok"] for x in rs)
                c["notes"] += [f"{L}: {n}" for x in rs for n in r[x]["notes"][:2]]
                c["also"] += [f"{L} {x}" for x in r if not r[x]["ok"] and x not in rs]
    Path(out, "wiper.json").write_text(json.dumps(res, indent=1))
    Path(out, "wiper_mesh.json").write_text(json.dumps({"meshes": meshes, "units": units}))


def placement(V, F, side):
    """Fraction of the wiper's photo-front silhouette inside the dv-corrected photo lamp_opening polygon (ruling-i4 §2)."""
    import numpy as np
    sys.path.insert(0, str(HERE.parent))
    import compare as C
    import face as FA
    cp = REF / "cameras" / "photo-front.json"
    cam = C._cam_image(json.loads(cp.read_text()), str(cp))
    dv, _ = FA.optics_dv(cam)
    poly = np.asarray(json.loads((REF / "lines" / "photo-front.json").read_text())["lines"][f"lamp_opening_{side}"]["pts"], float)
    poly[:, 1] -= dv(poly[:, 0])
    uv, _ = C.project(cam, np.asarray(V, float))
    lo_, hi_ = np.floor(uv.min(0)) - 1, np.ceil(uv.max(0)) + 1
    gu, gv = np.meshgrid(np.arange(lo_[0], hi_[0], 0.5) + 0.25, np.arange(lo_[1], hi_[1], 0.5) + 0.25)
    G = np.column_stack([gu.ravel(), gv.ravel()]); sil = np.zeros(len(G), bool)
    for f in F:
        for k in range(1, len(f) - 1):
            a, b, c = uv[f[0]], uv[f[k]], uv[f[k + 1]]
            m = (G[:, 0] >= min(a[0], b[0], c[0])) & (G[:, 0] <= max(a[0], b[0], c[0])) & \
                (G[:, 1] >= min(a[1], b[1], c[1])) & (G[:, 1] <= max(a[1], b[1], c[1])) & ~sil
            if not m.any():
                continue
            P = G[m]; d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-12:
                continue
            l1 = ((b[1] - c[1]) * (P[:, 0] - c[0]) + (c[0] - b[0]) * (P[:, 1] - c[1])) / d
            l2 = ((c[1] - a[1]) * (P[:, 0] - c[0]) + (a[0] - c[0]) * (P[:, 1] - c[1])) / d
            sil[np.flatnonzero(m)[(l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)]] = True
    n = int(sil.sum())
    return (float(FA.inside_poly(G[sil], poly).mean()) if n else 0.0), n


def unit_inner(blend, out, U, side):
    """The headlamp's visible inner end (photo-front u): the extreme first-hit site of `<side> headlamp` on a 1 px grid over
    its inner end, as the face report's unit contours (the D4 table) take it; hidden lens geometry does not count."""
    import numpy as np
    sys.path.insert(0, str(HERE.parent))
    import compare as C
    import face as FA
    cp = REF / "cameras" / "photo-front.json"
    cam = C._cam_image(json.loads(cp.read_text()), str(cp))
    uv = C.project(cam, np.asarray(U, float))[0]
    e = uv[:, 0].max() if side == "R" else uv[:, 0].min()
    us = np.arange(e - 120, e + 3) if side == "R" else np.arange(e - 2, e + 121)
    G = np.array([(u, v) for v in np.arange(np.floor(uv[:, 1].min()), np.ceil(uv[:, 1].max()) + 1) for u in us])
    names, _, obj, _ = FA.run_worker(blend, out, FA.rays_for(cam, G), tag=f"gap_{side}")
    on = np.array([i >= 0 and names[i] == f"{side} headlamp" for i in obj.tolist()])
    return float(G[on, 0].max() if side == "R" else G[on, 0].min()), int(on.sum())


def mirror_dev(VR, VL):
    """Two-way nearest distance between the R wiper's vertices and the L wiper's mirrored in y (ruling-i4c §2)."""
    import numpy as np
    A = np.asarray(VR, float); B = np.asarray(VL, float) * [1.0, -1.0, 1.0]
    d = np.sqrt(((A[:, None, :] - B[None]) ** 2).sum(-1))
    return float(max(d.min(1).max(), d.min(0).max()))


def gap(V, bidx, inner, side):
    """Photo-front gap (mm) from the blade's inboard end to the headlamp's inner end (ruling-i4b §3, the D4 measure)."""
    import numpy as np
    sys.path.insert(0, str(HERE.parent))
    import compare as C
    if not bidx:
        return None
    cp = REF / "cameras" / "photo-front.json"
    cam = C._cam_image(json.loads(cp.read_text()), str(cp))
    sg = 1 if side == "R" else -1   # R inboard is +u in the photo, L inboard is -u
    ub = C.project(cam, np.asarray(V, float)[bidx])[0][:, 0]
    x, y, z = PXMM_AT
    q = C.project(cam, np.array([[x, sg * (y - .5), z], [x, sg * (y + .5), z]]))[0]
    pxmm = abs(q[1, 0] - q[0, 0])
    bend = ub.max() if side == "R" else ub.min()
    return {"gap_mm": round(float(sg * (inner - bend) / pxmm), 4), "unit_inner_u": round(float(inner), 1),
            "blade_inboard_u": round(float(bend), 1), "px_per_mm": round(float(pxmm), 3), "photo": GAP[side]}


def main():
    if "--" in sys.argv:
        a = sys.argv[sys.argv.index("--") + 1:]
        worker(a[0], a[1] == "1")
        return
    if "--blend" not in sys.argv or "--out" not in sys.argv:
        raise SystemExit(__doc__)
    blend = Path(sys.argv[sys.argv.index("--blend") + 1]).resolve()
    out = Path(sys.argv[sys.argv.index("--out") + 1]).resolve(); out.mkdir(parents=True, exist_ok=True)
    ctl = "--controls" in sys.argv
    p = subprocess.run([BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", str(HERE), "--",
                        str(out), "1" if ctl else "0"], capture_output=True, text=True)
    (out / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode or not (out / "wiper.json").exists():
        raise SystemExit(f"wiper.py: Blender worker failed (rc {p.returncode}): {(p.stdout + p.stderr)[-1500:]}")
    res = json.loads((out / "wiper.json").read_text()); ok = True
    M = json.loads((out / "wiper_mesh.json").read_text())
    inner = {L: unit_inner(blend, out, M["units"][L], L) for L in M["units"]}
    for L, (u, n) in inner.items():
        if L in res:
            res[L]["unit_inner"] = {"ok": n > 0, "worst": u, "notes": [] if n else ["no visible headlamp site"]}
    for key, (V, F, bidx, side) in M["meshes"].items():
        bs = set(bidx)
        frac, n = placement(V, [f for f in F if f[0] in bs], side)
        whole = placement(V, F, side)[0]
        pr = {"ok": frac >= PLACE_MIN or side == "L", "worst": round(frac, 4),
              "notes": [] if frac >= PLACE_MIN else [f"{frac:.1%} of {n} blade-shell silhouette samples inside the dv-corrected opening < {PLACE_MIN:.0%}"
                                                     + (" (L: recorded only, ruling-i4b §3)" if side == "L" else "")]}
        g = gap(V, bidx, inner[side][0], side)
        gin = g is not None and abs(g["gap_mm"] - GAP[side]) <= GAP_TOL
        gr = {"ok": gin or side == "L", "worst": g,
              "notes": [] if gin else [(f"gap {g['gap_mm']:.3f} vs photo {GAP[side]} +-{GAP_TOL}" if g else "no blade")
                                       + (" (L: recorded, OPEN L-registration, ruling-i4c §2)" if side == "L" else "")]}
        if not key.startswith("control"):
            res[key]["placement"] = pr; res[key]["gap"] = gr
            res[key]["placement_whole"] = {"ok": True, "worst": round(whole, 4), "notes": ["recorded (ruling-i4c §1)"]}
        else:
            c = res["controls"][key.split(" ")[1]]
            for row, r in (("placement", pr), ("gap", gr)):
                if row in c["row"].split("|") and not r["ok"]:
                    c["failed"] = True; c["notes"] += [f"{side}: {x}" for x in r["notes"]]
            c.setdefault("placement", {})[side] = pr["worst"]; c.setdefault("gap", {})[side] = g["gap_mm"] if g else None
    if "R" in M["meshes"] and "L" in M["meshes"]:
        VR, VL = M["meshes"]["R"][0], M["meshes"]["L"][0]
        dev = mirror_dev(VR, VL)
        for L in ("R", "L"):
            res[L]["symmetry"] = {"ok": dev <= SYM_TOL, "worst": round(dev, 6),
                                  "notes": [] if dev <= SYM_TOL else [f"R and L wipers mirror within {dev:.4f} > {SYM_TOL}"]}
        if ctl:   # ruling-i4c §2: an L-only outboard shift must FAIL the symmetry row
            d2 = mirror_dev(VR, [(x, y - SYM_CTL, z) for x, y, z in VL])
            res["controls"]["L_only_p030"] = {"row": "symmetry", "failed": d2 > SYM_TOL, "notes": [f"mirror {d2:.4f}"], "also": []}
    for L in ("R", "L"):
        for row, r in res[L].items():
            ok &= r["ok"]
            print(f"{L} {row:8s} {'PASS' if r['ok'] else 'FAIL'} {r.get('worst')} {'; '.join(r['notes'][:3])}")
    for op, c in res.get("controls", {}).items():
        ok &= c["failed"]
        print(f"CONTROL {op} -> {c['row']}: {'FAIL as required' if c['failed'] else 'PASSED, the gate is blind'}"
              f" {'; '.join(c['notes'])}" + (f" [also fails: {', '.join(c['also'])}]" if c.get("also") else ""))
    # c4 Item 0: the receipt names the blend it measured (packet_check binds it to the packet's blend)
    res["provenance"] = {"blend": str(blend), "blend_sha256": hashlib.sha256(blend.read_bytes()).hexdigest(),
                         "controls": ctl, "result": "PASS" if ok else "FAIL"}
    (out / "wiper.json").write_text(json.dumps(res, indent=1))
    print("RESULT:", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


main()
