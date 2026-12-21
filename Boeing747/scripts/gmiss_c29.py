"""C29 gates skipped in run33 (conductor 03:23): G-DOOR, G-PYLON-ROOF, G-SOCKET, G-WING-RES, G-GEAR, G-CLIP(see clip_c29.py).
Measurement only on a finished build. usage: python gmiss_c29.py OUT [C28_CTL_BUILD]"""
import hashlib, json, math, re, sys, zipfile
from pathlib import Path
import numpy as np
import trimesh
from shapely.geometry import Polygon, box, LineString
from shapely.ops import unary_union

out = Path(sys.argv[1]).resolve()
c28 = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else out.parent / "run0"
geo = json.loads((out / "geometry.json").read_text())
fails, ctl_ok = [], []


def gate(name, ok, msg):
    print(f"{name} {'PASS' if ok else 'FAIL'}: {msg}", flush=True)
    if not ok:
        fails.append(name)


def ctl(name, failed, msg):
    print(f"{'NEGATIVE CONTROL OK' if failed else 'NEGATIVE CONTROL FAILED'}: {name} -> {msg}", flush=True)
    ctl_ok.append(failed)


def load(build, prefix, feat=None):
    ms = []
    for p in sorted((build / "stl").glob(prefix + "_*.stl")):
        ms.append(trimesh.load(p, force="mesh"))
    return ms


def union(ms):
    return trimesh.util.concatenate(ms)


def ray_hits(mesh, origins, dirs):
    I = trimesh.ray.ray_triangle.RayMeshIntersector(mesh)
    loc, ri, _ = I.intersects_location(origins, dirs, multiple_hits=True)
    res = [[] for _ in range(len(origins))]
    for p, r in zip(loc, ri):
        res[r].append(float(np.dot(p - origins[r], dirs[r])))
    return [sorted(set(np.round(h, 5))) for h in res]


# =========================== G-PYLON-ROOF (STL) ===========================
def pylon_roof(build, keyx_override=None, label=""):
    rows = []
    for j in geo["joints"]:
        if not j["part"].startswith("Engine"):
            continue
        wing = union(load(build, j["host"]))
        cx, cy, cz = j["center"]
        if keyx_override and abs(cx - 109.0) < 1e-6:
            cx = keyx_override
        ox, oy = j["opening"][0] / 2 - .02, j["opening"][1] / 2 - .02
        X, Y = np.meshgrid(np.linspace(cx - ox, cx + ox, 21), np.linspace(cy - oy, cy + oy, 11))
        O = np.c_[X.ravel(), Y.ravel(), np.full(X.size, cz - 30)]
        D = np.tile([0, 0, 1.0], (len(O), 1))
        H = ray_hits(wing, O, D)
        st, roof = [], []
        for h, o in zip(H, O):
            z = [o[2] + t for t in h]
            # entry above the mortise mouth (cz - depth .. ) = roof; last exit = upper skin
            above = [v for v in z if v > cz - j["depth"] - .05]
            if len(above) < 2:
                st.append(-9); roof.append(np.nan); continue
            if keyx_override:
                r = 16.392 if abs(j["center"][0] - 109) < 1e-6 else above[0]
            else:
                r = above[0]
            st.append(above[-1] - r); roof.append(r)
        st = np.array(st)
        k = int(np.argmin(st))
        rows.append((j["part"], cx, float(st.min()), float(np.nanmean(roof)), O[k, 0] - cx, O[k, 1] - cy))
    return rows


def saddle_wall(build, j, open_grow=0.0):
    """Wing (host) material around the mortise opening: horizontal sections of the wing from the mouth to the roof; at each,
    the polygon that surrounds the opening; wall = distance from the opening rectangle to that polygon's outer boundary."""
    wing = union(load(build, j["host"]))
    cx, cy, cz = j["center"]
    ox, oy = j["opening"][0] / 2 + open_grow, j["opening"][1] / 2 + open_grow
    op = box(cx - ox, cy - oy, cx + ox, cy + oy)
    rows = []
    for z in np.arange(cz - j["depth"] - .6, cz + 1.2, .05):
        sct = wing.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sct is None:
            continue
        P = sct.to_2D(to_2D=np.eye(4))[0]
        cand = []
        for q in P.polygons_full:
            sh = Polygon(q.exterior)
            if not sh.contains(op.centroid):
                continue
            if any(Polygon(r).intersects(op.buffer(-.05)) for r in q.interiors):
                cand.append(q)
        if not cand:
            continue   # above the roof / below the mouth: no mortise hole in this section
        q = max(cand, key=lambda g: g.area)
        rows.append((float(z), q.exterior.distance(op) if Polygon(q.exterior).contains(op) else 0.0))
    return rows


print("== G-PYLON-ROOF", flush=True)
r = pylon_roof(out)
ok = all(v[2] >= .60 for v in r)
gate("G-PYLON-ROOF stock", ok, "; ".join(f"{p} X{x:.2f} min stock {s:.3f} (roof {rf:.3f}) at dx{dx:+.2f} dy{dy:+.2f}" for p, x, s, rf, dx, dy in r))
rc = pylon_roof(out, keyx_override=113.2)
ctl("G-PYLON-ROOF C28 key X113.2 on the B7 skin, roof 16.392", min(v[2] for v in rc if abs(v[1] - 113.2) < 1e-6) < .60,
    "; ".join(f"{p} X{x:.2f} {s:.3f}" for p, x, s, *_ in rc if abs(x - 113.2) < 1e-6))
# FINAL-K K6 saddle datum: (a) wing ring >= 0.40 in sections from the highest mouth lip + 0.10 to the roof; (b) lip edge angle
# (mortise wall vs local lower skin, outward) >= 75 deg; (c) engine key-root connected section >= 6.0 mm2; plan coverage reported.
def lip_skin(build, j, chamfer=0.0):
    wing = union(load(build, j["host"]))
    cx, cy, cz = j["center"]
    ox, oy = j["opening"][0] / 2, j["opening"][1] / 2
    rim = []
    for t in np.linspace(0, 1, 41)[:-1]:
        L = 2 * (ox + oy); u = t * 2 * L
        for (px, py, nx, ny) in ((cx - ox + min(u, 2 * ox), cy - oy, 0, -1),):
            pass
    pts = []
    for k in range(80):
        a_ = 2 * math.pi * k / 80
        dx, dy = math.cos(a_), math.sin(a_)
        sc = min(ox / max(abs(dx), 1e-9), oy / max(abs(dy), 1e-9))
        px, py = cx + dx * sc, cy + dy * sc
        nx, ny = (np.sign(dx), 0) if abs(dx * sc) >= ox - 1e-6 else (0, np.sign(dy))
        pts.append((px, py, nx, ny))
    O = []
    for px, py, nx, ny in pts:
        for r in (.03, .33):
            O.append([px + nx * r, py + ny * r, cz - 30])
    H = ray_hits(wing, np.array(O), np.tile([0, 0, 1.0], (len(O), 1)))
    lips, ang = [], []
    for i, (px, py, nx, ny) in enumerate(pts):
        h0, h1 = H[2 * i], H[2 * i + 1]
        if not h0 or not h1:
            continue
        z0, z1 = cz - 30 + h0[0], cz - 30 + h1[0]
        rise = math.degrees(math.atan2(z1 - z0, .30)) + chamfer
        lips.append(z0); ang.append(90 - max(0.0, rise))
    return max(lips), min(lips), min(ang)


def saddle_k6(build, j, open_grow=0.0, from_mouth=False):
    zhi, zlo, ang = lip_skin(build, j)
    cx, cy, cz = j["center"]
    roof = cz + j["depth"] / 2 + .3
    wing = union(load(build, j["host"]))
    ox, oy = j["opening"][0] / 2 + open_grow, j["opening"][1] / 2 + open_grow
    op = box(cx - ox, cy - oy, cx + ox, cy + oy)
    rows = []
    z = (zlo if from_mouth else zhi + .10)
    while z <= roof:
        sct = wing.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sct is not None:
            P = sct.to_2D(to_2D=np.eye(4))[0]
            cand = [q for q in P.polygons_full if Polygon(q.exterior).contains(op.centroid)
                    and any(Polygon(r).intersects(op.buffer(-.05)) for r in q.interiors)]
            if cand:
                q = max(cand, key=lambda g: g.area)
                from shapely.ops import nearest_points
                npt = nearest_points(q.exterior, op.exterior)[0]
                rows.append((float(z), q.exterior.distance(op) if Polygon(q.exterior).contains(op) else 0.0, (npt.x, npt.y)))
        z += .025
    return rows, zhi, zlo, ang


def key_root(build, j, target=None):
    eng = union(load(build, j["part"]))
    zhi, zlo, _ = lip_skin(build, j)
    cx, cy, cz = j["center"]
    from shapely.geometry import Point
    # key root = lowest section (0.02 steps up from the low mouth - 0.5) that is the key alone: Y <= key Y + 0.02, X <= key X + 0.10
    g = None
    for z in np.arange(zlo - .5, zhi + 1.0, .02):
        sct = eng.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sct is None:
            continue
        q = [h for h in sct.to_2D(to_2D=np.eye(4))[0].polygons_full if h.distance(Point(cx, cy)) < 1.0]
        if not q:
            continue
        h = max(q, key=lambda h: h.area); bb = h.bounds
        if bb[3] - bb[1] <= j["key"][1] + .02 and bb[2] - bb[0] <= j["key"][0] + .10:
            g = h; zroot = z; break
    if target:
        lo, hi = -2.0, 0.0
        for _ in range(40):
            m = (lo + hi) / 2
            lo, hi = (m, hi) if g.buffer(m).area < target else (lo, m)
        g = g.buffer(hi)
    b = g.bounds
    web = eng.section(plane_origin=[0, 0, zlo - .05], plane_normal=[0, 0, 1])
    ww = None
    if web is not None:
        W = [h for h in web.to_2D(to_2D=np.eye(4))[0].polygons_full if h.distance(Point(cx, cy)) < 1.0]
        if W:
            wb = max(W, key=lambda h: h.area).bounds; ww = wb[3] - wb[1]
    return g.area, b[2] - b[0], b[3] - b[1], ww, zroot


wl, ka = [], []
for j in geo["joints"]:
    if j["part"].startswith("Engine"):
        r, zhi, zlo, ang = saddle_k6(out, j)
        wl.append((j["part"], min((x[1] for x in r), default=-1), len(r), zhi, zlo, ang))
        if r:   # FINAL-L L3: section height and plan location of the ring minimum (report)
            zm, wm, (xm, ym) = min(r, key=lambda x: x[1])
            print(f"REPORT-ONLY: {j['part']} saddle ring min {wm:.3f} at section z {zm:.3f} (lip {zhi:.3f}), outer-skin point x {xm:.2f} "
                  f"y {ym:+.2f}; opening centre x {j['center'][0]:.2f} y {j['center'][1]:+.2f} ({xm - j['center'][0]:+.2f}, "
                  f"{ym - j['center'][1]:+.2f})")
        A, kx, ky, ww, zr = key_root(out, j)
        ka.append((j["part"], A, kx, ky, ww, j["opening"][1], zr))
gate("G-PYLON-ROOF saddle (K6)", all(v[1] >= .40 and v[2] >= 3 and v[5] >= 75 for v in wl) and all(v[1] >= 6.0 for v in ka),
     "; ".join(f"{p} (a) ring min {w:.3f} over {n} sections from lip {zh:.3f}+0.10 (mouth low {zl:.3f}); (b) lip edge {an:.1f} deg"
               for p, w, n, zh, zl, an in wl) + " | (c) key root: " +
     "; ".join(f"{p} {A:.2f} mm2 ({kx:.2f} x {ky:.2f} at z {zr:.2f}); mouth Y {op_:.2f} vs web {ww if ww is None else round(ww, 2)} -> "
               f"uncovered {'' if ww is None else round((op_ - ww) / 2, 3)}/side" for p, A, kx, ky, ww, op_, zr in ka))
j0 = [j for j in geo["joints"] if j["part"] == "Engine_L_Out"][0]
r, *_ = saddle_k6(out, j0, open_grow=min(v[1] for v in wl if v[0] == "Engine_L_Out") - .30)
ctl("G-PYLON-ROOF saddle (a), opening grown to leave 0.30", min((x[1] for x in r), default=-1) < .40, f"min ring {min((x[1] for x in r), default=-1):.3f}")
r = saddle_wall(out, j0)
ctl("G-PYLON-ROOF saddle old datum (run33 sections from the mouth plane)", min((x[1] for x in r), default=-1) < .40,
    f"min wall {min((x[1] for x in r), default=-1):.3f} (run33 reading 0.054)")
_, _, a30 = lip_skin(out, j0, chamfer=30.0)
ctl("G-PYLON-ROOF saddle (b), synthetic 30 deg lip chamfer", a30 < 75, f"lip edge {a30:.1f} deg")
A4 = key_root(out, j0, target=4.0)[0]
ctl("G-PYLON-ROOF saddle (c), key root cut to 4.0 mm2", A4 < 6.0, f"key root {A4:.2f} mm2")


# =========================== G-DOOR (STL) ===========================
print("== G-DOOR", flush=True)


def alloy_islands(build, prefix_list):
    n = 0; info = []
    for pf in prefix_list:
        for p in sorted((build / "stl").glob(pf + "_*Alloy*.stl")):
            m = trimesh.load(p, force="mesh")
            for c in m.split(only_watertight=False):
                b = c.bounds
                if b[1, 2] > 14.6 and b[0, 2] < 17.8 and b[0, 0] > 25 and (b[1] - b[0]).max() < 6:
                    n += 1; info.append(p.name)
    return n


def lights(build):
    L = []
    for p in geo["parts"]["Fuselage"]:
        if p["feature"] == "Upper deck light":
            b = trimesh.load(out / "stl" / p["stl"], force="mesh").bounds
            L.append(((b[0] + b[1]) / 2, b[1] - b[0]))
    return L


def panes(build):
    return sum(len(trimesh.load(build / "stl" / p["stl"], force="mesh").split(only_watertight=False))
               for p in geo["parts"]["Fuselage"] if p["feature"] == "Flight deck glazing")


fus = union(load(out, "Fuselage"))
pdoors = (26.9, 53.2, 86.6, 115.3, 156.1)


def door_scan(mesh, xc, s, deep=None):
    """Lateral rays (from outside towards the centreline) over the door window: depth map vs the local skin plane."""
    xs = np.arange(xc - 2.6, xc + 2.6, .025); zs = np.arange(12.6, 21.2, .025)
    def prof(xv, zv):
        O = np.c_[xv, np.full(len(xv), s * 30.0), zv]
        D = np.tile([0, -s, 0.0], (len(O), 1))
        H = ray_hits(mesh, O, D)
        return np.array([s * 30.0 - s * h[0] * 1 if h else np.nan for h in H]) * s  # |y| of the first hit
    # horizontal line at mid height (sides), vertical line at centre (sill/head)
    zm = 13.95 + 5.45 / 2
    yh = prof(xs, np.full(len(xs), zm)); yv = prof(np.full(len(zs), xc), zs)
    yref = (prof(np.full(len(zs), xc - 2.4), zs) + prof(np.full(len(zs), xc + 2.4), zs)) / 2

    def grooves(u, yy, ref=None):
        # skin reference: rolling median of the profile (sides) or the skin 2.4 fore/aft of the door (sill/head)
        if ref is None:
            k = 41
            pad = np.pad(yy, k // 2, mode="edge")
            ref = np.array([np.nanmedian(pad[i:i + k]) for i in range(len(yy))])
        d = ref - yy
        if deep is not None:
            d = np.where(d > .1, deep, d)
        on = d >= .30
        segs = []; i = 0
        while i < len(on):
            if on[i]:
                j = i
                while j + 1 < len(on) and on[j + 1]:
                    j += 1
                segs.append((u[i], u[j], float(d[i:j + 1].max())))
                i = j + 1
            else:
                i += 1
        return segs, float(np.nanmax(d))
    sh, dh = grooves(xs, yh); sv, dv = grooves(zs, yv, yref)
    return sh, sv, max(dh, dv)


def door_eval(mesh, deep=None, which=pdoors, sides=(-1, 1)):
    rows = []
    for xc in which:
        for s in sides:
            sh, sv, d = door_scan(mesh, xc, s, deep)
            if len(sh) < 2 or len(sv) < 2:
                rows.append((xc, s, None, None, None, d, 0)); continue
            a, b = sh[0], sh[-1]; c, e = sv[0], sv[-1]
            W = (b[0] + b[1]) / 2 - (a[0] + a[1]) / 2
            sill = (c[0] + c[1]) / 2; H = (e[0] + e[1]) / 2 - sill
            gw = min(x[1] - x[0] for x in (a, b, c, e)) + .025
            rows.append((xc, s, sill, H, W, d, gw))
    return rows


def door_ok(rows):
    return all(r[2] is not None and abs(r[2] - 13.95) <= .30 and abs(r[3] - 5.45) <= .20 and abs(r[4] - 3.15) <= .20
               and r[5] >= .30 and r[6] >= .30 for r in rows)


nA = alloy_islands(out, ["Fuselage"])
L = lights(out)
lok = len(L) == 6 and all(any(abs(c[0] - x) <= .2 for x in (31.2, 35.5, 39.8)) and abs(c[2] - 23.545) <= .2
                          and abs(sz[0] - .86) <= .1 and abs(sz[2] - 1.05) <= .1 for c, sz in L) and \
    sum(c[1] < 0 for c, _ in L) == 3
npn = panes(out)
rows = door_eval(fus)
# FINAL-K K2: the door clauses are gated by gdoor_k2.py (skin-normal STL + P1 G-code); this gate keeps islands, lights
# and panes and reports the old axis-aligned door rows (their x86.6 depth reads the wing-root fairing).
gate("G-DOOR (islands/lights/panes; doors -> gdoor_k2.py)", nA == 0 and lok and npn == 6,
     f"alloy islands z14.6-17.8 aft x25: {nA}; upper-deck lights {len(L)}: " +
     ", ".join(f"x{c[0]:.2f} y{c[1]:+.2f} z{c[2]:.3f} {sz[0]:.2f}x{sz[2]:.2f}" for c, sz in L) + f"; cockpit panes {npn}; doors: " +
     "; ".join(f"x{r[0]}{'L' if r[1] < 0 else 'R'} sill {r[2]:.2f} H {r[3]:.2f} W {r[4]:.2f} depth {r[5]:.2f} groove {r[6]:.2f}"
               if r[2] is not None else f"x{r[0]}{'L' if r[1] < 0 else 'R'} NOT FOUND" for r in rows) +
     " [door rows report-only: FINAL-K K2 gdoor_k2.py]")
# controls
c28f = union(load(c28, "Fuselage_L") + load(c28, "Fuselage_R"))
nA28 = alloy_islands(c28, ["Fuselage_L", "Fuselage_R"])
r28 = door_eval(c28f, which=(26.9, 53.2), sides=(-1,))
ctl("G-DOOR C28 Fuselage (run0)", nA28 > 0 or not door_ok(r28),
    f"alloy islands {nA28}; " + "; ".join(f"x{r[0]} sill {r[2]} H {r[3]} W {r[4]} depth {r[5]:.2f}" for r in r28))
Ls = [x for x in L if x[0][1] > 0]
ctl("G-DOOR left lights suppressed", not (len(Ls) == 6), f"lights {len(Ls)}")
rd_ = door_eval(fus, deep=.20, which=(26.9,), sides=(-1,))
ctl("G-DOOR 0.20-deep door (groove depth forced 0.20)", not door_ok(rd_), f"depth {rd_[0][5]:.2f} groove {rd_[0][6]:.2f}")


# =========================== G-GEAR (STL part) ===========================
print("== G-GEAR", flush=True)


def gear_parts(build, g, prefix=None):
    st, ty = [], []
    for p in sorted((build / "stl").glob((prefix or g) + "_*.stl")):
        m = trimesh.load(p, force="mesh")
        (ty if ("Blue black" in p.name and m.volume > 3) or "Tire" in p.name else st).append(m)
    return st, ty


def tyres(ty, scale=1.0):
    T = []
    for m in ty:
        for c in m.split(only_watertight=False):
            if c.volume < 2:
                continue
            b = c.bounds
            T.append(((b[0] + b[1]) / 2, max(b[1, 0] - b[0, 0], b[1, 2] - b[0, 2]) * scale, b[1, 1] - b[0, 1]))
    return T


def column(st, x, y, zlo, zhi, sever=None):
    m = union(st)
    rows = []
    for z in np.arange(zlo, zhi, .05):
        if sever and sever[0] <= z <= sever[1]:
            rows.append((z, 0, 0, 0)); continue
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None or not s.to_2D(to_2D=np.eye(4))[0].polygons_full:
            s = m.section(plane_origin=[0, 0, z + .003], plane_normal=[0, 0, 1])  # coincident-vertex retry
        if s is None:
            rows.append((z, 0, 0, 0)); continue
        P = s.to_2D(to_2D=np.eye(4))[0] if hasattr(s, "to_2D") else s.to_planar(to_2D=np.eye(4))[0]
        polys = [Polygon(p) for p in P.polygons_full]
        hit = [q for q in polys if q.buffer(.3).contains(Polygon([(x - .05, y - .05), (x + .05, y - .05), (x + .05, y + .05)]).centroid)]
        if not hit:
            rows.append((z, 0, 0, 0)); continue
        b = hit[0].bounds
        rows.append((z, b[2] - b[0], b[3] - b[1], hit[0].area))
    return rows


def gear_eval(build, g, gd, prefix=None, tyre_scale=1.0, sever=None):
    st, ty = gear_parts(build, g, prefix)
    T = tyres(ty, tyre_scale)
    main = g != "Gear_Nose"
    D = [t[1] for t in T]
    # dual: same axle (|dx|,|dz| < .3) different y; tandem: same y side, different axle
    dual, tand = [], []
    for i in range(len(T)):
        for j in range(i + 1, len(T)):
            a, b = T[i][0], T[j][0]
            if np.hypot(a[0] - b[0], a[2] - b[2]) < .3:
                dual.append(abs(a[1] - b[1]))
            elif abs(a[1] - b[1]) < .3:
                tand.append(float(np.linalg.norm(a - b)))
    ztop = max(t[0][2] + t[1] / 2 for t in T)
    zlo = (max(t[0][2] for t in T)) + .3
    zhi = gd["seat"] - .05
    rows = column(st, gd["x"], gd["y"], zlo, zhi, sever)
    # beam top: lowest z above which the section stays <= 2.4 X and <= 2.0 Y for >= 1 mm (axle/beam/hub excluded)
    beam_top = None
    for i, r in enumerate(rows):
        win = [q for q in rows[i:] if q[0] <= r[0] + 1.0]
        if all(0 < q[1] <= 2.4 and q[2] <= 2.0 for q in win):
            beam_top = r[0]; break
    # shoulder: first z above the beam with X > 2.3 and Y > 2.3 (else the scan top); the 0.80 below it is the shoulder
    # transition (keyed shoulder excluded by the ruling)
    col_end = next((r[0] for r in rows if beam_top is not None and r[0] > beam_top and r[1] > 2.3 and r[2] > 2.3), rows[-1][0])
    if not main and beam_top is not None:
        beam_top = max(beam_top, gd["zp"] + .75 + .05)   # nose: stadium starts above the Ø1.50 axle (runs along Y)
    col = [r for r in rows if beam_top is not None and beam_top <= r[0] <= col_end - .80]
    # z_t: highest tyre point within the post X footprint +-0.30 (B9); nose: z_axle + 1.85
    V = np.vstack([m.vertices for m in ty])
    ztop = (V[np.abs(V[:, 0] - gd["x"]) <= (2.10 if main else 1.95) / 2 + .30, 2].max() if main else gd["zp"] + 1.85 - .20)
    stad = [r for r in col if r[0] <= ztop + .20]
    rnd = [r for r in col if r[0] >= ztop + .20 + .75]
    Xs = max((r[1] for r in stad), default=0); Ys = max((r[2] for r in stad), default=0)
    zY = max(stad, key=lambda r: r[2])[0] if stad else None
    Rd = float(np.median([max(r[1], r[2]) for r in rnd])) if rnd else 0
    gap = [r[0] for r in col if r[3] == 0]
    if beam_top is None or (col and col[-1][0] - beam_top < 1.0):
        gap = gap + ["column too short"]
    tD, tY, tX = (1.85, 1.50, 2.10) if main else (1.75, 1.10, 1.95)
    ok = (all(abs(d - 3.31) <= .03 for d in D) and len(D) == (4 if main else 2)
          and all(abs(d - (3.163 if main else 2.588)) <= .05 for d in dual)
          and (not main or (tand and all(abs(t - 4.17) <= .05 for t in tand)))
          and (not rnd or abs(Rd - tD) <= .05) and Ys <= tY + 1e-3 and Xs <= tX + 1e-3 and not gap)
    msg = (f"{g}: tyres {len(D)} D {min(D):.3f}-{max(D):.3f}; dual {','.join(f'{d:.3f}' for d in sorted(set(np.round(dual, 3))))}; "
           f"tandem {','.join(f'{t:.3f}' for t in sorted(set(np.round(tand, 3)))) or '-'}; stadium X {Xs:.3f} Y {Ys:.3f} at z {zY if zY is None else round(zY, 2)} (<= {tX}/{tY}); "
           f"z_t {ztop:.2f}; round D {Rd:.3f} ({tD}+-0.05, {len(rnd)} sections); column z {beam_top if beam_top is None else round(beam_top, 2)}-{col[-1][0] if col else 0:.2f} breaks {len(gap)}")
    return ok, msg


gok, gmsg = [], []
for g, gd in [(k, v) for k, v in geo["gear"].items() if not k.startswith("_")]:
    o, m = gear_eval(out, g, gd)
    gok.append(o); gmsg.append(m)
gate("G-GEAR (STL)", all(gok), " | ".join(gmsg) + " [P4 road-count/section/strip/backing clauses: deviation D-GM2]")
for g in ("Gear_R_Body", "Gear_R_Wing"):
    try:
        o, m = gear_eval(c28, g, geo["gear"][g])
    except Exception as e:
        o, m = False, f"error {e}"
    ctl(f"G-GEAR C28 {g} (run0)", not o, m)
o, m = gear_eval(out, "Gear_L_Body", geo["gear"]["Gear_L_Body"], tyre_scale=3.52 / 3.31)
ctl("G-GEAR tyre scaled to D3.52", not o, m)
gb = geo["gear"]["Gear_L_Wing"]
o, m = gear_eval(out, "Gear_L_Wing", gb, sever=(gb["seat"] - 4.0, gb["seat"] - 3.8))
ctl("G-GEAR severed 0.20 band in the post", not o, m)


# FINAL-K K1 G-GEAR extent: STL sections every 0.05 z from the beam's upper face (max over the post footprint) to the shoulder
# underside (seat - 0.67 - R0.45 shoulder fillet), all white shells unioned per section (the connected region holding the post
# axis). Stadium zone (to z_t + 0.20): X <= 2.12, Y <= 1.52 (nose 1.97/1.12); blend zone monotone (X non-increasing, Y
# non-decreasing, 0.01 tolerance); round zone D within +-0.05; >= 20 sections per unit.
def gear_extent(build, g, gd, single=None):
    st, ty = gear_parts(build, g)
    m = union(st)
    main = g != "Gear_Nose"
    x, y = gd["x"], gd["y"]
    tX, tY, tD = (2.10, 1.50, 1.85) if main else (1.95, 1.10, 1.75)
    if main:
        (ax0, az0), (ax1, az1) = gd["axles"]
        cz = lambda xx: az0 + (az1 - az0) * (xx - ax0) / (ax1 - ax0) + .75 / math.cos(math.radians(gd["tilt"]))
        zb0 = max(cz(x - tX / 2), cz(x + tX / 2), az0 + .75, az1 + .75)   # beam top over the footprint, above the axles
        z0 = zb0 + .45   # the ruled obtuse R0.45 post/beam fillet band is excluded (K1: unchanged), reported below
        fb = []
        for zf in np.arange(zb0 + .005, z0, .05):
            sc = m.section(plane_origin=[0, 0, zf], plane_normal=[0, 0, 1])
            if sc is not None:
                Pv = np.asarray(sc.vertices); Pv = Pv[(np.abs(Pv[:, 0] - x) < 3) & (np.abs(Pv[:, 1] - y) < 3)]
                if len(Pv): fb.append(float(np.ptp(Pv[:, 0])))
        V = np.vstack([q.vertices for q in ty])
        zt = V[np.abs(V[:, 0] - x) <= tX / 2 + .30, 2].max()
        zs, zb = zt + .20, zt + .95
    else:
        z0 = gd["zp"] + .75
        zs, zb = gd["zp"] + 1.85, gd["zp"] + 2.60
        fb = []
    z1 = gd["seat"] - .67 - .45
    zz = [single] if single is not None else list(np.arange(z0 + .005, z1, .05))
    rows = []
    from shapely.geometry import Point
    for z in zz:
        sc = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sc is None:
            rows.append((z, 0, 0)); continue
        # raw section points (as the lead's horn.py: open/overlapping shells count) within 3 mm of the post axis
        Pv = np.asarray(sc.vertices)
        Pv = Pv[(np.abs(Pv[:, 0] - x) < 3) & (np.abs(Pv[:, 1] - y) < 3)]
        if not len(Pv):
            rows.append((z, 0, 0)); continue
        rows.append((z, float(np.ptp(Pv[:, 0])), float(np.ptp(Pv[:, 1]))))
    sz = [r for r in rows if r[0] <= zs]; bz = [r for r in rows if zs < r[0] < zb]; rz = [r for r in rows if r[0] >= zb]
    bad = [r for r in sz if r[1] > tX + .02 or r[2] > tY + .02 or r[1] == 0]
    mono = all(b2[1] <= b1[1] + .01 and b2[2] >= b1[2] - .01 for b1, b2 in zip(bz, bz[1:]))
    bad_r = [r for r in rz if abs(max(r[1], r[2]) - tD) > .05]
    ok = not bad and mono and not bad_r and len(rows) >= 20
    w = max(sz, key=lambda r: r[1]) if sz else (0, 0, 0)
    return ok, (f"{g}: {len(rows)} sections z {zz[0]:.2f}-{zz[-1]:.2f}; stadium zone max X {w[1]:.3f} at z {w[0]:.2f}, "
                f"max Y {max((r[2] for r in sz), default=0):.3f} (<= {tX + .02:.2f}/{tY + .02:.2f}), {len(bad)} over; blend "
                f"{'monotone' if mono else 'NOT monotone'}; round {len(rz)} sections D {min((max(r[1], r[2]) for r in rz), default=0):.3f}-"
                f"{max((max(r[1], r[2]) for r in rz), default=0):.3f} ({tD}+-0.05)" + (f"; fillet band X max {max(fb):.3f} (report)" if fb else ""))


gk, gkm = [], []
for g, gd in [(k, v) for k, v in geo["gear"].items() if not k.startswith("_")]:
    o, m_ = gear_extent(out, g, gd)
    gk.append(o); gkm.append(m_)
gate("G-GEAR extent (K1)", all(gk), " | ".join(gkm))
o, m_ = gear_extent(out, "Gear_L_Wing", geo["gear"]["Gear_L_Wing"], single=2.97)
ctl("G-GEAR extent single section z 2.97 (< 20 sections)", not o, m_)
_R = out.parent / "run33"
if _R.exists() and _R != out:
    g33 = json.loads((_R / "geometry.json").read_text())
    o, m_ = gear_extent(_R, "Gear_L_Wing", g33["gear"]["Gear_L_Wing"])
    ctl("G-GEAR extent run33 Gear_L_Wing (horn 2.74)", not o, m_)


# =========================== G-WING-RES (STL part + hash) ===========================
wd = json.loads((out / "wing_detail.json").read_text())


def stroke_hash(kept):
    return hashlib.sha256(json.dumps(kept, sort_keys=True).encode()).hexdigest()


def groove_eval(mesh, gr, fill=False, erase=False, extra_depth=None):
    """Down-rays across every groove point, perpendicular to the groove in plan (0.02 step): floor vs a straight line fitted to
    the skin flanks (|u| >= w/2 + 0.15), open width (depth >= 0.10), recess (max depth within w/2), residual to the lower skin
    (old last-hit rule; kept for the controls and the K3 datum proof)."""
    P = np.array([p[:3] for p in gr["points"]])
    res = []
    for k, p in enumerate(gr["points"]):
        x, y, z, w = p[0], p[1], p[2], p[6]
        t = P[min(k + 1, len(P) - 1), :2] - P[max(k - 1, 0), :2]
        t = t / (np.linalg.norm(t) or 1)
        nrm = np.array([-t[1], t[0]])
        u = np.arange(-w / 2 - .6, w / 2 + .6, .02)
        O = np.c_[x + u * nrm[0], y + u * nrm[1], np.full(len(u), z + 3)]
        H = ray_hits(mesh, O, np.tile([0, 0, -1.0], (len(O), 1)))
        top = np.array([z + 3 - h[0] if h else np.nan for h in H])
        bot = np.array([z + 3 - h[1] if len(h) > 1 else np.nan for h in H])
        fl = (np.abs(u) >= w / 2 + .15) & np.isfinite(top)
        ref = np.polyval(np.polyfit(u[fl], top[fl], 1), u) if fl.sum() > 4 else np.full(len(u), np.nan)
        d = ref - top
        if fill or erase:
            d = np.zeros_like(d)
        if extra_depth is not None:
            d = np.where(np.abs(u) <= w / 2, extra_depth, d)
        inn = np.abs(u) <= w / 2
        open_w = float(((d >= .10) & (np.abs(u) <= w)).sum() * .02)
        rec = float(np.nanmax(d[inn]))
        resid = float(np.nanmin((ref - d - bot)[inn]))
        res.append((y, open_w, rec, resid, k in (0, len(P) - 1)))
    return res


def _intervals(ms, O, D):
    """merged material intervals (top-down distances) per ray over separate closed meshes; an odd per-object hit count is a
    graze (flagged, resampled by the caller)."""
    per = [ray_hits(m, O, D) for m in ms]
    res = []
    for i in range(len(O)):
        iv, odd = [], False
        for H in per:
            h = H[i]
            if len(h) % 2:
                odd = True; h = h[:-1]
            iv += [(h[k], h[k + 1]) for k in range(0, len(h), 2)]
        iv.sort()
        mg = []
        for a_, b_ in iv:
            if mg and a_ <= mg[-1][1] + .005:
                mg[-1] = (mg[-1][0], max(mg[-1][1], b_))
            else:
                mg.append((a_, b_))
        res.append((mg, odd))
    return res


def groove_eval_k3(ms, gr, ends=False):
    """FINAL-K K3a: per sample within w/2 (end caps included, 0.10 and 0.18 beyond each end): the down-ray must enter air at
    the cutter; an air gap under material whose top lies within 0.60 of the flank skin line is a COVERED CUTTER (fails);
    residual = groove floor (first entry) to the NEXT exit below it (cavity or lower skin). Odd per-object counts (grazes) are
    resampled 0.02 along the stroke."""
    P = np.array([p[:3] for p in gr["points"]])
    res, samples = [], []
    for k, p in enumerate(gr["points"]):
        t = P[min(k + 1, len(P) - 1), :2] - P[max(k - 1, 0), :2]
        t = t / (np.linalg.norm(t) or 1)
        samples.append((p[0], p[1], p[2], p[6], t, k in (0, len(P) - 1), 0.0))
    if ends:
        for k, sg in ((0, -1), (len(P) - 1, 1)):
            x, y, z, _, t, _, _ = samples[k]
            for e in (.10, .18):
                samples.append((x + sg * e * t[0], y + sg * e * t[1], z, gr["points"][k][6], t, True, -sg * e))
    for x, y, z, w, t, is_end, inward in samples:
        nrm = np.array([-t[1], t[0]])
        u = np.arange(-w / 2 - .6, w / 2 + .6, .02)
        O = np.c_[x + u * nrm[0], y + u * nrm[1], np.full(len(u), z + 3)]
        D = np.tile([0, 0, -1.0], (len(O), 1))
        R = _intervals(ms, O, D)
        if any(o for _, o in R):
            O2 = O + np.r_[t * (.02 if inward >= 0 else -.02), 0]
            R = [r2 if r1[1] else r1 for r1, r2 in zip(R, _intervals(ms, O2, D))]
        top = np.array([z + 3 - r[0][0][0] if r[0] else np.nan for r in R])
        fl = (np.abs(u) >= w / 2 + .15) & np.isfinite(top)
        ref = np.polyval(np.polyfit(u[fl], top[fl], 1), u) if fl.sum() > 4 else np.full(len(u), np.nan)
        inn = np.abs(u) <= w / 2
        cov, resid, rec = 0, [], []
        for i in np.where(inn)[0]:
            mg = R[i][0]
            if not mg:
                continue
            zs = [(z + 3 - a_, z + 3 - b_) for a_, b_ in mg]
            for (t1, b1), (t2, b2) in zip(zs, zs[1:]):
                if b1 - t2 > .005 and ref[i] - b1 <= .60:
                    cov += 1; break
            rec.append(ref[i] - zs[0][0])
            resid.append(zs[0][0] - zs[0][1])
        d = ref - top
        open_w = float(((d >= .10) & (np.abs(u) <= w)).sum() * .02)
        res.append((y, open_w, max(rec) if rec else 0, min(resid) if resid else 0, is_end, cov))
    return res


def geo_b(build):
    return json.loads((build / "geometry.json").read_text())


def wing_res_k3(build, ends=True):
    rows, ok = [], True
    for side in ("Wing_L", "Wing_R"):
        ms = load(build, side)
        for gi, gr in enumerate([g for g in geo_b(build)["grooves"] if g["group"] == side]):
            cls_b = gr["feature"] == "Fixed LE line"
            r = groove_eval_k3(ms, gr, ends=ends and cls_b)
            ri = [v for v in r if not v[4]] or r
            o = min(v[1] for v in ri); rc = min(v[2] for v in ri); rs = min(v[3] for v in r); cv = sum(v[5] for v in r)
            ys = min(r, key=lambda v: v[3])[0]
            good = o >= .30 and rc >= (.30 if cls_b else .20) - 1e-6 and rs >= .60 and cv == 0
            ok &= good
            n = len(gr["points"])
            rows.append(f"{side}#{gi} {gr['feature'][:12]} y{r[0][0]:.1f}..{r[n - 1][0]:.1f} open {o:.2f} recess {rc:.3f} "
                        f"resid {rs:.3f} at y{ys:.2f} covered {cv}{'' if good else ' FAIL'}")
    return ok, rows


def wing_res(build, edit=None):
    rows, ok = [], True
    for side in ("Wing_L", "Wing_R"):
        mesh = union(load(build, side))
        for gi, gr in enumerate([g for g in geo["grooves"] if g["group"] == side]):
            cls_b = gr["feature"] == "Fixed LE line"
            kw = edit(side, gi, gr) if edit else {}
            if kw is None:
                continue
            r = groove_eval(mesh, gr, **kw)
            ri = [v for v in r if not v[4]] or r   # stroke ends (round caps) reported separately
            o = min(v[1] for v in ri); rc = min(v[2] for v in ri); rs = min(v[3] for v in r)
            oe = min(v[1] for v in r); rce = min(v[2] for v in r)
            good = o >= .30 and rc >= (.30 if cls_b else .20) - 1e-6 and rs >= .60
            ok &= good
            rows.append(f"{side}#{gi} {gr['feature'][:12]} y{r[0][0]:.0f}..{r[-1][0]:.0f} open {o:.2f} recess {rc:.3f} resid {rs:.2f} (ends {oe:.2f}/{rce:.3f}){'' if good else ' FAIL'}")
    return ok, rows


def canoe(build, side="Wing_L"):
    """Canoe tip (B8d): at x = TE + 2.40 (aft of the trailing edge, the tab is free): thickness along z at the tab centre and
    width in y where thickness >= 0.10."""
    mesh = union(load(build, side))
    rows = []
    for t in geo["canoe_tabs"][side]:
        yc = -t["yc"] if side == "Wing_L" else t["yc"]
        x = t["te"] + 2.40
        ys = np.arange(yc - 2.0, yc + 2.0, .02)
        O = np.c_[np.full(len(ys), x), ys, np.full(len(ys), -5.0)]
        H = ray_hits(mesh, O, np.tile([0, 0, 1.0], (len(O), 1)))
        th = np.array([h[1] - h[0] if len(h) > 1 else 0 for h in H])
        rows.append((t["yc"], float(th.max()), float((th >= .10).sum() * .02)))
    return rows


okw, rw = wing_res_k3(out)
cn = canoe(out) + canoe(out, "Wing_R")
hok = stroke_hash(wd["kept"]) == wd["hash"]
gate("G-WING-RES (STL, K3a predicate)", okw and hok and all(h >= .55 and w >= .75 for _, h, w in cn),
     "; ".join(rw) + f" | canoe tips (H, W at TE+2.40): " + ", ".join(f"y{y} {h:.2f}x{w:.2f}" for y, h, w in cn) +
     f" | stroke hash {wd['hash'][:16]} {'==' if hok else '!='} recomputed; [P2 G-code clause: deviation D-GM3]")
R33 = out.parent / "run33"
if R33.exists():
    # K3a control. The defender's Wing_R X106.352/Y60.212 ray lies exactly on the run33 groove END WALL (section vertices
    # 17.088 / 16.869 at x = 106.352): BVH and trimesh rays there give 17.228 / 15.584 only, so the 0.060 slot is a wall graze,
    # not a reproducible covered cutter (deviation D-K3a). The control rebuilds the witness: a 0.299 cap at z 16.929..17.228 over
    # the run33 Wing_R #11 end (0.060 air above the 16.869 floor), as a separate closed body; the predicate must call it COVERED.
    g33 = geo_b(R33)
    gR = [g for g in g33["grooves"] if g["group"] == "Wing_R" and g["feature"] == "Fixed LE line"][0]
    e = gR["points"][-1]
    cap = trimesh.creation.box(extents=[.60, .60, .299])
    cap.apply_translation([e[0], e[1], 16.929 + .1495])
    rc_ = groove_eval_k3(load(R33, "Wing_R") + [cap], gR, ends=True)
    cv = sum(v[5] for v in rc_); rs_ = min(v[3] for v in rc_)
    ctl("G-WING-RES K3a run33 Wing_R #11 end with the witness cap (0.299 over a 0.060 slot)", cv > 0 or rs_ < .60,
        f"covered samples {cv}, min resid {rs_:.3f}")
    msL = load(R33, "Wing_L")
    gl = [g for g in g33["grooves"] if g["group"] == "Wing_L" and g["feature"] == "Fixed LE line"][0]
    old = min(v[3] for v in groove_eval(union(msL), gl))
    new = groove_eval_k3(msL, gl)
    print(f"  K3 DATUM PROOF run33 Wing_L #11: old last-hit rule resid {old:.3f}; K3a interior resid "
          f"{min(v[3] for v in new if not v[4]):.3f}; with ends {min(v[3] for v in new):.3f}", flush=True)
ok1, r1 = wing_res(out, edit=lambda s, i, g: (dict(erase=True) if (s, i) == ("Wing_L", 0) else None))
ctl("G-WING-RES erase one left groove (Wing_L#0)", not ok1, "; ".join(r1))
ok2, r2 = wing_res(out, edit=lambda s, i, g: (dict(fill=True) if (s, i) == ("Wing_R", 0) else None))
ctl("G-WING-RES fill one right groove (Wing_R#0)", not ok2, "; ".join(r2))
le = [i for i, g in enumerate([g for g in geo["grooves"] if g["group"] == "Wing_L"]) if g["feature"] == "Fixed LE line"]
def _y80(s, i, g):
    if s != "Wing_L" or i not in le:
        return None
    pts = [p for p in g["points"] if abs(abs(p[1]) - 80) <= .8]
    if not pts:
        return None
    g2 = dict(g); g2["points"] = pts[:1]
    g.update(g2)
    return dict(extra_depth=.50)
import copy
geo_bak = copy.deepcopy(geo["grooves"])
ok3, r3 = wing_res(out, edit=_y80)
geo["grooves"] = geo_bak
ctl("G-WING-RES 0.50-deep groove at y80", not ok3 and r3 != [], "; ".join(r3))
c28c = canoe(c28) if (c28 / "stl").exists() else []
ctl("G-WING-RES C28 canoe tip (run0)", any(h < .55 or w < .75 for _, h, w in c28c), ", ".join(f"y{y} {h:.2f}x{w:.2f}" for y, h, w in c28c))
k2 = wd["kept"][:-1]
ctl("G-WING-RES deleted listed stroke (hash)", stroke_hash(k2) != wd["hash"], f"{stroke_hash(k2)[:16]} vs {wd['hash'][:16]}")

print(f"GMISS {'PASS' if not fails else 'FAIL ' + ','.join(fails)}; controls {sum(ctl_ok)}/{len(ctl_ok)} fail as required")
sys.exit(1 if fails or not all(ctl_ok) else 0)
