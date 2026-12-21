"""C29 G-SOCKET on the real P1 G-code (run33 bytes): support contact inside every Fuselage-hosted swept insertion envelope
(opening section swept from 0.60 outside the mouth to the full depth), bead footprints widened +0.005/side; stand peg seat
depth in CAD. usage: python gsocket_c29.py OUT"""
import json, math, re, sys, zipfile, hashlib
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))  # roads_c26.py (from C26) lives beside this script
import roads_c26 as rd  # noqa: E402

out = Path(sys.argv[1]).resolve()
geo = json.loads((out / "geometry.json").read_text())
lay = json.loads((out / "slice/layout.json").read_text())["Fuselage"]
fails, ctl_ok = [], []


def gate(name, ok, msg):
    print(f"{name} {'PASS' if ok else 'FAIL'}: {msg}", flush=True)
    if not ok:
        fails.append(name)


def ctl(name, failed, msg):
    print(f"{'NEGATIVE CONTROL OK' if failed else 'NEGATIVE CONTROL FAILED'}: {name} -> {msg}", flush=True)
    ctl_ok.append(failed)


kit = out / "Boeing747.gcode.3mf"
with zipfile.ZipFile(kit) as z:
    g = z.read("Metadata/plate_1.gcode").decode()
print("P1 G-code SHA-256", hashlib.sha256(g.encode()).hexdigest())
R, feats, objs = rd.parse(g, {})
sup = np.isin(R["feat"], [i for i, f in enumerate(feats) if f.startswith("Support")])
part = np.isin(R["feat"], [i for i, f in enumerate(feats) if "wall" in f.lower()])
Rot = np.array(lay["rot"]); off = np.array(lay["offset"])
fus = trimesh.util.concatenate([trimesh.load(p, force="mesh") for p in sorted((out / "stl").glob("Fuselage_*.stl"))])
# z frame from the bytes: lowest part-wall road bottom == the Fuselage STL minimum z
zb0 = float((R["ztop"][part] - R["h"][part]).min())
dz = float(fus.bounds[0, 2]) - zb0
print(f"frame: aircraft z = bed z {dz:+.4f} (part bottom {zb0:.3f} on the bed, STL zmin {fus.bounds[0, 2]:.4f}); x,y = R^T(bed - offset)")


def to_air(x, y, zc):
    P = np.c_[x - off[0], y - off[1], np.zeros(len(x))] @ Rot  # R^T
    return P[:, 0], P[:, 1], zc + dz


def envelope(j):
    a = -np.array(j["axis"], float); a /= np.linalg.norm(a)        # into the socket
    ref = np.array([0, 1.0, 0]) if abs(a[1]) < .9 else np.array([0, 0, 1.0])
    u = np.cross(ref, a); u /= np.linalg.norm(u); v = np.cross(a, u)
    if abs(a[1]) > .9:      # wing mortise: opening = (X, Z)
        u, v = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    elif abs(a[2]) > .99:   # gear: (X, Y)
        u, v = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    c = np.array(j["center"], float); hu, hv = j["opening"][0] / 2, j["opening"][1] / 2
    # locate the mouth and the floor in the STL: rays along the insertion axis from 30 outside
    I = trimesh.ray.ray_triangle.RayMeshIntersector(fus)
    def first(o):
        loc, _, _ = I.intersects_location([o], [a])
        return min(float(np.dot(p - o, a)) for p in loc) if len(loc) else np.nan
    o0 = c - a * 30
    rim = np.nanmean([first(o0 + du * u + dv * v) for du, dv in ((hu + .4, 0), (-hu - .4, 0), (0, hv + .4), (0, -hv - .4))])
    flo = np.nanmedian([first(o0 + du * u + dv * v) for du, dv in ((0, 0), (hu / 2, 0), (-hu / 2, 0))])
    s_m, s_f = rim - 30, min(flo - 30, rim - 30 + j["depth"])
    print(f"  envelope {j['part']}: mouth s {s_m:+.3f}, floor s {flo - 30:+.3f} (mouth+depth {s_m + j['depth']:+.3f}) from the joint centre")
    return c, a, u, v, hu, hv, s_m - .60, s_f


def contact(Rr, mask, env, step=.02):
    c, a, u, v, hu, hv, s0, s1 = env
    idx = np.nonzero(mask)[0]
    zc = Rr["ztop"][idx] - Rr["h"][idx] / 2
    x0, y0, z0 = to_air(Rr["x0"][idx], Rr["y0"][idx], zc)
    x1, y1, _ = to_air(Rr["x1"][idx], Rr["y1"][idx], zc)
    # coarse prefilter by the envelope bounding sphere
    rad = math.sqrt(hu ** 2 + hv ** 2 + max(abs(s0), s1) ** 2) + 2
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    L = np.hypot(x1 - x0, y1 - y0)
    k = np.hypot(mx - c[0], my - c[1]) ** 2 + (z0 - c[2]) ** 2 < (rad + L / 2) ** 2
    area = 0.0; hits = []
    for i in np.nonzero(k)[0]:
        n = max(2, int(L[i] / step) + 1)
        t = np.linspace(0, 1, n)
        P = np.c_[x0[i] + (x1[i] - x0[i]) * t, y0[i] + (y1[i] - y0[i]) * t, np.full(n, z0[i])] - c
        hw = Rr["w"][idx[i]] / 2 + .005
        su, sv, sa = P @ u, P @ v, P @ a
        # widened footprint: in-plane (bed xy) half width; inflate the opening section by it (bed-plane directions)
        inside = (np.abs(su) <= hu + hw * abs(u[0] + u[1]) / max(1e-9, np.hypot(u[0], u[1]) or 1)) & \
                 (np.abs(sv) <= hv + hw) & (sa >= s0) & (sa <= s1)
        if inside.any():
            seg = L[i] * inside.sum() / n
            area += seg * 2 * hw; hits.append((round(float(P[inside][0][0] + c[0]), 2), round(float(z0[i]), 2)))
    return area, hits


rows, ok = [], True
envs = {}
for j in geo["joints"]:
    if j["host"] != "Fuselage":
        continue
    env = envelope(j); envs[j["part"]] = env
    A, H = contact(R, sup, env)
    ok &= A <= .005
    A5, _ = contact(R, sup, env[:6] + (env[6] + .10, env[7]))
    A0, _ = contact(R, sup, env[:6] + (env[6] + .60, env[7]))
    rows.append(f"{j['part']} {A:.4f} mm2 (approach 0.50-0.60 excluded {A5:.4f}; inside the mouth {A0:.4f})" + (f" at x,z {H[:3]}" if H else ""))
gate("G-SOCKET contact", ok, "support contact inside the swept insertion envelopes (mouth -0.60 .. depth, +0.005/side): " + "; ".join(rows)
     + " [bridge direction / landing / overlap clauses: deviation D-GM4]")


def inject(env, s_at=None):
    c, a, u, v, *_ = env
    Rj = {k: np.append(vv, vv[:1]) for k, vv in R.items()}
    p = c + a * (min(1.0, env[7] / 2) if s_at is None else s_at)
    pz = p[2] - dz
    b0 = Rot @ (p - 1.0 * u) + off; b1 = Rot @ (p + 1.0 * u) + off
    Rj["feat"][-1] = feats.index("Support"); Rj["ztop"][-1] = pz + .06; Rj["h"][-1] = .12; Rj["w"][-1] = .42
    Rj["x0"][-1], Rj["y0"][-1], Rj["x1"][-1], Rj["y1"][-1] = b0[0], b0[1], b1[0], b1[1]
    return Rj


for cls, pt in (("gear", "Gear_L_Body"), ("wing", "Wing_L"), ("stand", "Stand")):
    Rj = inject(envs[pt])
    supj = np.isin(Rj["feat"], [i for i, f in enumerate(feats) if f.startswith("Support")])
    A, _ = contact(Rj, supj, envs[pt])
    ctl(f"G-SOCKET injected 2.0 x 0.42 support cap in the {cls} socket ({pt})", A > .005, f"contact {A:.4f} mm2")

# stand peg seat: flat depth stop at q 7.0 +-0.05 (CAD): ray from the mouth along the insertion axis to the stop
js = [j for j in geo["joints"] if j["part"] == "Stand"][0]
c, a = np.array(js["center"], float), -np.array(js["axis"], float)
I = trimesh.ray.ray_triangle.RayMeshIntersector(fus)
u = np.array(js.get("slice_dir", [1, 0, 0]), float); v = np.array([0, 1.0, 0])


def first(o):
    loc, _, _ = I.intersects_location([o], [a])
    return min(float(np.dot(p - o, a)) for p in loc) if len(loc) else np.nan


o0 = c - a * 20
# mouth plane: the skin just outside the opening rim (+-(opening/2 + 0.4)) in both section directions
rim = [first(o0 + du * u + dv * v) for du, dv in ((2.2, 0), (-2.2, 0), (0, 1.8), (0, -1.8))]
q = [first(o0 + du * u + dv * v) - np.nanmean(rim) for du, dv in ((0, 0), (.6, 0), (-.6, 0), (0, .6), (0, -.6))]
print("stand mouth rim t", [round(x, 3) for x in rim])
qs = float(np.nanmedian(q))
gate("G-SOCKET stand seat", abs(qs - 7.0) <= .05, f"stand stop at q {qs:.3f} (rays {', '.join(f'{x:.3f}' for x in q)}) vs 7.0+-0.05")
ctl("G-SOCKET stand seat shrunk 0.10", abs(qs - .10 - 7.0) > .05, f"q {qs - .10:.3f}")
print(f"G-SOCKET {'PASS' if not fails else 'FAIL ' + ','.join(fails)}; controls {sum(ctl_ok)}/{len(ctl_ok)} fail as required")


# FINAL-K K4a: the insertion envelope is the ACTUAL key STL (the part of the plug that lies inside the bore when seated,
# s_mouth..s_floor along the insertion axis), sectioned every 0.05 normal to the axis; at axial station s the swept
# envelope is the union of key sections at s' >= s (the key moves in along +a); below the mouth (approach 0.60) it is
# the union of all in-bore key sections. Bead footprints are tested against the section + 0.005/side.
import shapely
from shapely.ops import polygonize, unary_union


def key_mesh(part):
    fs = sorted((out / "stl").glob(f"{part}_*.stl"))
    assert fs, part
    return trimesh.util.concatenate([trimesh.load(p, force="mesh") for p in fs])


def key_envelope(j, env):
    c, a, u, v, hu, hv, s0, s1 = env
    s_m = s0 + .60
    km = key_mesh(j["part"])
    # only the key: the plug body within 0.60 of the axis-normal opening (excludes stand base, legs, tyres far off)
    Vk = km.vertices - c
    keep = (np.abs(Vk @ u) <= hu + 1.0) & (np.abs(Vk @ v) <= hv + 1.0)
    km = km.submesh([np.nonzero(keep[km.faces].all(1))[0]], append=True)
    ss = np.arange(s_m, s1 + 1e-9, .05)
    secs = []
    for s in ss:
        segs = trimesh.intersections.mesh_plane(km, a, c + a * s)
        if len(segs) == 0:
            secs.append(None); continue
        P = (segs - c).reshape(-1, 3)
        # colour-split key STLs are open shells, so loops do not close: take the convex hull of the section points
        # (keys are convex prisms with chamfers; the hull is never smaller than the key section)
        secs.append(shapely.MultiPoint(np.c_[P @ u, P @ v]).convex_hull)
    cum, acc = [None] * len(ss), None
    for i in range(len(ss) - 1, -1, -1):
        if secs[i] is not None:
            acc = secs[i] if acc is None else acc.union(secs[i])
        cum[i] = acc
    assert acc is not None and not acc.is_empty, f"{j['part']}: no key section inside the bore"
    b = acc.bounds
    print(f"  K4a key envelope {j['part']}: {sum(x is not None for x in secs)}/{len(ss)} sections, in-bore union "
          f"{b[2] - b[0]:.3f} x {b[3] - b[1]:.3f} (opening {2 * hu:.2f} x {2 * hv:.2f}), area {acc.area:.3f} mm2", flush=True)
    return dict(env=env, ss=ss, cum=[(x.buffer(.005) if x is not None else None) for x in cum], s_m=s_m)


_ISECT = trimesh.ray.ray_triangle.RayMeshIntersector(fus)
_SKIN = {}


def local_skin(ke, su, sv):
    """FINAL-L L1: the mouth datum at a sample = s of the local skin at the nearest opening edge, ray along +a placed 0.05
    OUTSIDE that edge (not the mean rim). Rays are cached on a 0.05 grid of the edge point."""
    c, a, u, v, hu, hv, s0, s1 = ke["env"]
    eu, ev = np.clip(su, -hu, hu), np.clip(sv, -hv, hv)
    if abs(eu) < hu and abs(ev) < hv:          # inside the opening: snap to the nearest edge
        if hu - abs(eu) <= hv - abs(ev):
            eu = np.copysign(hu, eu if eu else 1.0)
        else:
            ev = np.copysign(hv, ev if ev else 1.0)
    du = eu + (np.copysign(.05, eu) if abs(eu) >= hu - 1e-9 else 0.0)
    dv = ev + (np.copysign(.05, ev) if abs(ev) >= hv - 1e-9 else 0.0)
    key = (id(ke), round(du / .05), round(dv / .05))
    if key not in _SKIN:
        o = c - a * 30 + u * du + v * dv
        loc, _, _ = _ISECT.intersects_location([o], [a])
        _SKIN[key] = (min(float(np.dot(q - o, a)) for q in loc) - 30) if len(loc) else np.inf
    return _SKIN[key]


def contact_k4a(Rr, mask, ke, step=.02, s_lo=None, local=False):
    c, a, u, v, hu, hv, s0, s1 = ke["env"]
    if s_lo is not None:
        s0 = s_lo
    idx = np.nonzero(mask)[0]
    zc = Rr["ztop"][idx] - Rr["h"][idx] / 2
    x0, y0, z0 = to_air(Rr["x0"][idx], Rr["y0"][idx], zc)
    x1, y1, _ = to_air(Rr["x1"][idx], Rr["y1"][idx], zc)
    rad = math.sqrt(hu ** 2 + hv ** 2 + max(abs(s0), s1) ** 2) + 3
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    L = np.hypot(x1 - x0, y1 - y0)
    k = np.hypot(mx - c[0], my - c[1]) ** 2 + (z0 - c[2]) ** 2 < (rad + L / 2) ** 2
    area, hits, ss = 0.0, [], ke["ss"]
    for i in np.nonzero(k)[0]:
        n = max(2, int(L[i] / step) + 1)
        t = np.linspace(0, 1, n)
        P = np.c_[x0[i] + (x1[i] - x0[i]) * t, y0[i] + (y1[i] - y0[i]) * t, np.full(n, z0[i])] - c
        su, sv, sa = P @ u, P @ v, P @ a
        sel = (sa >= s0) & (sa <= s1)
        if not sel.any():
            continue
        hw = Rr["w"][idx[i]] / 2
        inside = np.zeros(n, bool)
        for m in np.nonzero(sel)[0]:
            if local and sa[m] < local_skin(ke, su[m], sv[m]):
                continue
            ii = int(np.clip(np.ceil((sa[m] - ss[0]) / .05 - 1e-9), 0, len(ss) - 1))
            poly = ke["cum"][ii]
            if poly is not None and shapely.distance(poly, shapely.Point(su[m], sv[m])) <= hw:
                inside[m] = True
        if inside.any():
            area += L[i] * inside.sum() / n * Rr["w"][idx[i]]
            hits.append((round(float(P[inside][0][0] + c[0]), 2), round(float(z0[i]), 2)))
    return area, hits


kenv, rows, ok = {}, [], True
for j in geo["joints"]:
    if j["host"] != "Fuselage":
        continue
    ke = key_envelope(j, envs[j["part"]]); kenv[j["part"]] = ke
    A, H = contact_k4a(R, sup, ke)
    A0, _ = contact_k4a(R, sup, ke, s_lo=ke["s_m"])
    ok &= A <= .005 and A0 == 0
    rows.append(f"{j['part']} {A:.4f} mm2 (inside the bore {A0:.4f})" + (f" at x,z {H[:3]}" if H else ""))
# FINAL-L L1: in-bore contact on the local-skin datum (nearest opening edge, ray 0.05 outside the edge); must be 0 in all 8 bores
rowsL, okL = [], True
for pt, ke in kenv.items():
    AL, HL = contact_k4a(R, sup, ke, local=True)
    okL &= AL == 0
    rowsL.append(f"{pt} {AL:.4f} mm2" + (f" at x,z {HL[:3]}" if HL else ""))
gate("G-SOCKET L1 in-bore (local-skin datum)", okL and len(rowsL) == 8, f"{len(rowsL)} bores, support beyond the local skin at "
     "the nearest opening edge inside the key-STL envelope +0.005/side: " + "; ".join(rowsL))
fails[:] = [f for f in fails if f != "G-SOCKET contact"]
gate("G-SOCKET K4a contact", ok, "support (all Support* ;TYPE) inside the actual key-STL swept envelope +0.005/side, "
     "mouth -0.60 .. floor, <=0.005 mm2 and 0 inside the bore: " + "; ".join(rows))
for cls, pt in (("gear", "Gear_L_Body"), ("wing", "Wing_L"), ("stand", "Stand")):
    Rj = inject(envs[pt])
    supj = np.isin(Rj["feat"], [i for i, f in enumerate(feats) if f.startswith("Support")])
    A, _ = contact_k4a(Rj, supj, kenv[pt])
    ctl(f"G-SOCKET K4a injected 2.0 x 0.42 support cap in the {cls} socket ({pt})", A > .005, f"contact {A:.4f} mm2")
# FINAL-L L1 controls. The K4a gear cap above sits at s 0.666, ABOVE the seated key tip (no key section there), so it adds
# nothing and its 10.137 is the candidate's own approach-band contact: it cannot test the in-bore clause. The L1 controls put
# a 2.0 x 0.42 support cap inside the key's in-bore span, (a) at mid-span and (b) only 0.05 beyond the local skin datum.
for pt, ke in kenv.items():
    c_, a_, u_, v_, hu_, hv_, s0_, s1_ = ke["env"]
    deep = max(s for s, q in zip(ke["ss"], ke["cum"]) if q is not None)
    sk = local_skin(ke, 0.0, 0.0)
    for tag, s_at in (("mid-span", (max(sk, ke["s_m"]) + deep) / 2), ("0.05 beyond the local skin", sk + .05 + .06)):
        Rj = inject(ke["env"], s_at)
        supj = np.isin(Rj["feat"], [i for i, f in enumerate(feats) if f.startswith("Support")])
        AL, _ = contact_k4a(Rj, supj, ke, local=True)
        ctl(f"G-SOCKET L1 in-bore cap {tag} s {s_at:+.3f} ({pt}; local skin {sk:+.3f}, key tip {deep:+.3f})", AL > 0,
            f"in-bore {AL:.4f} mm2")
r33 = out.parent / "run33" / "Boeing747.gcode.3mf"
if r33.exists() and out.name != "run33":
    with zipfile.ZipFile(r33) as z:
        g33 = z.read("Metadata/plate_1.gcode").decode()
    R33, f33, _ = rd.parse(g33, {})
    sup33 = np.isin(R33["feat"], [i for i, f in enumerate(f33) if f.startswith("Support")])
    # run33 bytes in the run33 frame (layout offset identical; P1 z datum from its own wall roads)
    part33 = np.isin(R33["feat"], [i for i, f in enumerate(f33) if "wall" in f.lower()])
    sh = float((R33["ztop"][part33] - R33["h"][part33]).min()) - zb0
    R33 = dict(R33); R33["ztop"] = R33["ztop"] - sh
    tot = sum(contact_k4a(R33, sup33, kenv[p])[0] for p in kenv)
    ctl("G-SOCKET K4a run33 P1 bytes", tot > .005, f"contact {tot:.4f} mm2 summed over the sockets")
    totL = sum(contact_k4a(R33, sup33, kenv[p], local=True)[0] for p in kenv)
    print(f"REPORT-ONLY: G-SOCKET L1 local-skin in-bore on the run33 P1 bytes -> {totL:.4f} mm2 (run33's 43.548 is approach-band "
          f"contact too, so it is not an in-bore control; the K4a run33 control above still fails)")
print(f"G-SOCKET(K4a) {'PASS' if not fails else 'FAIL ' + ','.join(fails)}; controls {sum(ctl_ok)}/{len(ctl_ok)} fail as required")
sys.exit(1 if fails else 0)
