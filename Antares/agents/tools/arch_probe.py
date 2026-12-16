"""G-arch, G-kink and G-stub (c5 final ruling W4, rulings D5/D6): the front-left wheel arch's built first-hit paint edge at
the locked photo-side camera, against the owner's photograph's traced arch line.

  python3 arch_probe.py --blend <blend> --out <new dir> [--c4 <c4 blend>] [--delete REGEX]

Edge. For every hub angle a (0.25 deg steps over 0-180; 0 = aft, 90 = up) the radial line hub + r (cos a, 0, sin a) on the
plane y -27.6 (finished mm, the trace plane) is marched outward from r 8.0 in 0.05 steps, each point cast from the camera
(first hit on the printed body, compare.py's body set); the edge is where the first hit turns from a non-paint material to the
green body paint, refined by bisection to 3e-9. The object just outside the edge is recorded. The hub is the rim lip's bbox
centre (as wheel_photo.py).

Rows.
  G-arch (sector 105-150 deg about the front hub):
    A1  two-sided pixel distance, model edge -> photo trace and photo trace -> model edge: p95 <= 7.82 and max <= 15.64 px
        each way (absolute camera; no occlusion is declared in the sector);
    A2  coverage each way >= 95 % of 1 px arc bins (model: edge found; photo: trace present);
    A3  roll presence: over 105-135 deg the paint just outside the edge is `L front rolled arch lip` in >= 95 % of samples;
    A4  135 deg gap (plane edge radius - tyre tread radius): 0.85 +/- 0.35;
    A5  crown gap (90 deg): 1.9 +/- 0.3;
    A6  crown (85-95 deg) and aft (10-75 deg) edge radius within 0.15 of the c4 blend's (--c4; its arch stub, the strut
        tower and the gutter landing, is removed for the reference: it stood inside the opening, not on its edge);
    diagnostic: whole-trace p95 / max where both exist.
  G-kink (the same edge, 1 deg about the hub, 60-170 deg): K1 tangent jump (turn between successive 1 deg chords) <= 3 deg;
    K2 convex: every turn >= 0.
  G-stub (ruling D5): object-ID first hit of every pixel whose trace-plane point lies inside the AR-.53 circle about the arch
    centre and above the tyre-top line: S1 `L strut tower` 0 px; S2 `L bonnet gutter landing` 0 px; S3 every object other
    than the tyre, the shell wheel group, tub, liner, web, arch roll and wing totals <= 50 px.
Controls computed on every run (each must FAIL its row): CA1 the photo composite (fit circle floored at 10.085) shifted
+1.00 x -> A1; CA2 the built edge with a 0.60 arc missing at 127.5 deg -> A2; CA3 the built edge with its 135-150 deg samples
deleted -> A2; CK1 the design edge with an unfilleted max() -> K2; CK2 the built edge turned 10 deg beyond 120 deg -> K1.
Run controls (each must FAIL): the base blend (A1, S1); d5 (S1/S2); --delete 'L front rolled arch lip$' (A3); d6, the
roll ending at 138.75 deg (K1/K2/A1); the straight common tangent (K2, -0.0031 deg); --c4-stub-visible (A6, a false 1.5 at
80-110 deg). The c4 reference edge (stub hidden from the ray cast only; geometry unchanged) is hash-bound in the report.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
F, XS = 1.02002, -1.5018
AX0, ARC_Z, AR, HUB_Z = -46.5, 9.35, 11.6, 9.45 / 1.02002
PLANE_Y = -27.6
SECTOR = (105.0, 150.0)
P95, PMAX = 7.82, 15.64
STEP = 0.25
C4_STUB = r"^L (strut tower|bonnet gutter landing)$"
ALLOWED_STUB = r"(L front (tyre|wheel tub|inner arch liner|wheelhouse web|rolled arch lip|perforated wheel face|rim lip|wheel well|" \
               r"lug floors|wheel nuts|brake disc|disc hat|centre cap)|L wing front top)$"


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------------------ Blender side
def worker(job_path):
    import re
    import bpy
    from mathutils import Vector
    import compare as C
    job = json.loads(Path(job_path).read_text())
    if job.get("delete"):
        rx = re.compile(job["delete"])
        for o in [o for o in bpy.data.objects if rx.search(o.name)]:
            bpy.data.objects.remove(o, do_unlink=True)
    body, _h = C._w_body(bpy, C.EXCLUDE_DEFAULT); keep = {o.name for o in body}
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get(); cache = {}
    o = bpy.data.objects["L front rim lip"]; w = [o.matrix_world @ Vector(c) for c in o.bound_box]
    hub = [(min(p.x for p in w) + max(p.x for p in w)) / 2, (min(p.z for p in w) + max(p.z for p in w)) / 2]
    ty = bpy.data.objects["L front tyre"].evaluated_get(dg); mw = ty.matrix_world
    rt = max(math.hypot((mw @ v.co).x - hub[0], (mw @ v.co).z - hub[1]) for v in ty.data.vertices)
    org = Vector(job["origin"])

    def first(q):
        dv = (Vector(q) - org).normalized(); p = org.copy()
        for _ in range(16):
            hit, loc, _n, idx, ob, _m = sc.ray_cast(dg, p, dv)
            if not hit:
                return "", ""
            if ob.name not in keep:
                p = loc + dv * 1e-3; continue
            ev = cache.get(ob.name)
            if ev is None:
                ev = cache[ob.name] = ob.evaluated_get(dg).data
            mi = ev.polygons[idx].material_index if idx < len(ev.polygons) else 0
            ms = ob.material_slots
            m = ms[mi].material if mi < len(ms) and ms[mi].material else (ms[0].material if len(ms) else None)
            return ob.name, C.palette_category(m.name if m else "") or "other"
        return "", ""

    def pt(a, r):
        return (hub[0] + r * math.cos(a), PLANE_Y, hub[1] + r * math.sin(a))
    edges = []
    for deg in job["angles"]:
        a = math.radians(deg); r = 8.0; prev = first(pt(a, r))[1]; found = None
        while r < 14.0:
            r2 = r + 0.05; nm, cat = first(pt(a, r2))
            if cat == "green" and prev != "green":
                lo, hi = r, r2
                for _ in range(24):
                    mid = (lo + hi) / 2
                    if first(pt(a, mid))[1] == "green": hi = mid
                    else: lo = mid
                found = [hi, first(pt(a, hi + 0.03))[0]]; break
            prev, r = cat, r2
        edges.append(found)
    out = {"hub": hub, "tyre_r": rt, "edges": edges}
    if job.get("stub_rays"):
        out["stub"] = [first(o_ + d)[0] for o_, d in [(np.zeros(3), np.zeros(3))][:0]] if False else None
        dirs = np.load(job["stub_rays"]); names = []
        for d in dirs:
            names.append(first(org + Vector(d.tolist()) * 100.0)[0])
        out["stub"] = names
    Path(job["result"]).write_text(json.dumps(out))


def blender(blend, job, out, tag):
    import compare as C
    jp = out / f"job_{tag}.json"; job = dict(job, result=str(out / f"res_{tag}.json")); jp.write_text(json.dumps(job))
    p = subprocess.run([C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", str(Path(__file__).resolve()),
                        "--", "_arch", str(jp)], capture_output=True, text=True)
    (out / f"blender_{tag}.log").write_text(p.stdout + p.stderr)
    if p.returncode != 0:
        raise SystemExit(f"arch_probe: Blender failed ({p.returncode}); see {out / f'blender_{tag}.log'}")
    return json.loads((out / f"res_{tag}.json").read_text())


# ------------------------------------------------------------------------------------------------------------- rows
def edge_arrays(res):
    A = np.arange(0, 180 + 1e-9, STEP); r = np.array([e[0] if e else np.nan for e in res["edges"]])
    nm = [e[1] if e else "" for e in res["edges"]]
    return A, r, nm


def uv_of(C, cam, hub, A, r):
    m = np.isfinite(r); a = np.radians(A[m])
    P = np.c_[hub[0] + r[m] * np.cos(a), np.full(m.sum(), PLANE_Y), hub[1] + r[m] * np.sin(a)]
    uv, _ = C.project(cam, P); return A[m], uv


def photo_polar(C, cam, hub, pts):
    T = C.densify(np.asarray(pts, float), 0.5); ang = []; rad = []
    for p in T:
        o, d = C.cam_ray(cam, p); t = (PLANE_Y - o[1]) / d[1]; q = o + t * d
        ang.append(math.degrees(math.atan2(q[2] - hub[1], q[0] - hub[0]))); rad.append(math.hypot(q[0] - hub[0], q[2] - hub[1]))
    return T, np.array(ang), np.array(rad)


def two_sided(model_uv, model_a, photo_uv, photo_a, sector):
    from scipy.spatial import cKDTree
    import compare as C
    ms = (model_a >= sector[0]) & (model_a <= sector[1]); ps = (photo_a >= sector[0]) & (photo_a <= sector[1])
    if ms.sum() < 2 or ps.sum() < 2:
        return None
    M = C.densify(model_uv, 0.5)   # the model edge as a polyline
    d1 = cKDTree(photo_uv).query(model_uv[ms])[0]   # model -> photo
    d2 = cKDTree(M).query(photo_uv[ps])[0]          # photo -> model
    return d1, d2


def coverage(angles, rpx, sector):
    """Fraction of 1 px arc bins over the sector holding at least one sample (rpx: arc radius in px)."""
    nb = max(1, int(round(math.radians(sector[1] - sector[0]) * rpx)))
    b = np.floor((np.asarray(angles) - sector[0]) / (sector[1] - sector[0]) * nb).astype(int)
    b = b[(b >= 0) & (b < nb)]
    return len(set(b.tolist())) / nb


def kink(A, r, lo=60, hi=170):
    a1 = np.arange(lo, hi + 1e-9, 1.0)
    rr = np.interp(a1, A[np.isfinite(r)], r[np.isfinite(r)])
    P = np.c_[rr * np.cos(np.radians(a1)), rr * np.sin(np.radians(a1))]
    t = np.diff(P, axis=0); h = np.degrees(np.arctan2(t[:, 1], t[:, 0])); turn = (np.diff(h) + 180) % 360 - 180
    return turn, a1[1:-1]


def design_edge(A, mode="tangent"):
    """The W4 edge about the front hub (finished): build.py's arch_edge, or the unfilleted max() for control CK1."""
    cf, rf, rh, rb = (AX0 + 1.020, 10.510), 9.970, 9.887, 50.0; c0 = (AX0, ARC_Z); ch = (AX0, HUB_Z)
    d1, d2 = rb - rf, rb - rh; dv = np.subtract(ch, cf); D = np.hypot(*dv); e = dv / D; aa = (d1 * d1 - d2 * d2 + D * D) / (2 * D)
    h = math.sqrt(d1 * d1 - aa * aa); perp = np.array([-e[1], e[0]]); best = None
    for sg in (1, -1):
        cb = np.add(cf, aa * e + sg * h * perp); tf = cb + rb * (np.subtract(cf, cb)) / d1; th = cb + rb * (np.subtract(ch, cb)) / d2
        if best is None or -tf[0] + tf[1] > -best[1][0] + best[1][1]: best = (cb, tf, th)
    cb, T1, T2 = best
    a1, a2 = (math.atan2(p[1] - c0[1], p[0] - c0[0]) for p in (T1, T2))

    def rc(c, R, a):
        u = np.array([math.cos(a), math.sin(a)]); w = np.subtract(c0, c); b = u @ w; return -b + math.sqrt(b * b - (w @ w - R * R))

    def edge(a):
        w = min(1, max(0, (math.degrees(a) - 75) / 30)); w = w * w * (3 - 2 * w)
        if mode == "max":
            fore = max(rc(cf, rf, a), rc(ch, rh, a))
        else:
            fore = rc(cf, rf, a) if a <= a1 else rc(ch, rh, a) if a >= a2 else rc(cb, rb, a)
        return (AR - .53) * (1 - w) + fore * w
    out = []
    for ah in A:   # angle about the hub -> radius about the hub, by bisection along the hub ray
        u = (math.cos(math.radians(ah)), math.sin(math.radians(ah))); lo, hi = 5.0, 15.0
        for _ in range(50):
            m = (lo + hi) / 2; x, z = ch[0] + m * u[0], ch[1] + m * u[1]
            if math.hypot(x - c0[0], z - c0[1]) < edge(math.atan2(z - c0[1], x - c0[0])): lo = m
            else: hi = m
        out.append(lo * F)
    return np.array(out)


def main():
    from PIL import Image
    import compare as C
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--blend", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--c4", help="the c4 blend for row A6"); ap.add_argument("--delete", help="run control: delete objects (regex)")
    ap.add_argument("--c4-stub-visible", action="store_true", help="control: the c4 reference with its arch stub left in the ray cast")
    a = ap.parse_args()
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        print(f"arch_probe: {out} is not empty; use a new folder"); return 2
    out.mkdir(parents=True, exist_ok=True)
    cpath = HERE.parent / "ref" / "cameras" / "photo-side.json"
    cam = C._cam_image(json.loads(cpath.read_text()), cpath)
    trace = json.loads((HERE.parent / "ref" / "lines" / "photo-side.json").read_text())["lines"]["arch_FL"]["pts"]
    A = np.arange(0, 180 + 1e-9, STEP)
    org = C.cam_ray(cam, (cam["width"] / 2, cam["height"] / 2))[0]
    # G-stub pixel grid: the arch box
    hx, hz = AX0 * F + XS, HUB_Z * F
    box = np.array([[hx + dx, PLANE_Y, z] for dx in (-14, 14) for z in (0, 23)])
    uvb, _ = C.project(cam, box); u0, v0 = np.floor(uvb.min(0)).astype(int); u1, v1 = np.ceil(uvb.max(0)).astype(int)
    us, vs = np.meshgrid(np.arange(u0, u1), np.arange(v0, v1)); pix = np.stack([us.ravel() + .5, vs.ravel() + .5], 1)
    dirs = np.array([C.cam_ray(cam, p)[1] for p in pix]); np.save(out / "stub_rays.npy", dirs)
    rep = {"blend": str(Path(a.blend).resolve()), "blend_sha256": sha(a.blend), "delete": a.delete}
    res = blender(a.blend, {"origin": list(map(float, org)), "angles": A.tolist(), "stub_rays": str(out / "stub_rays.npy"),
                            "delete": a.delete}, out, "model")
    hub = res["hub"]; rt = res["tyre_r"]; _A, r, nm = edge_arrays(res)
    rep.update(hub=hub, tyre_r=rt)
    np.savez(out / "edge.npz", A=A, r=r)
    rows, ctl, diag = [], [], []
    # ---- G-arch
    T, pa, pr = photo_polar(C, cam, hub, trace)
    ma, muv = uv_of(C, cam, hub, A, r)
    rpx = float(np.hypot(*(C.project(cam, np.array([[hub[0], PLANE_Y, hub[1]], [hub[0] + 10.5, PLANE_Y, hub[1]]]))[0][1]
                           - C.project(cam, np.array([[hub[0], PLANE_Y, hub[1]]]))[0][0])))

    def a1_row(tag, m_uv, m_a):
        ts = two_sided(m_uv, m_a, T, pa, SECTOR)
        if ts is None:
            return (tag, False, "no samples in the sector")
        d1, d2 = ts; ok = all(np.percentile(d, 95) <= P95 and d.max() <= PMAX for d in (d1, d2))
        return (tag, ok, f"model->photo p95 {np.percentile(d1, 95):.2f} max {d1.max():.2f}; photo->model p95 {np.percentile(d2, 95):.2f} "
                         f"max {d2.max():.2f} px (<= {P95} / {PMAX} each way)")
    rows.append(a1_row("A1 sector 105-150 two-sided", muv, ma))

    def a2_row(tag, m_a):
        cm = coverage(m_a, rpx, SECTOR); cp = coverage(pa, rpx, SECTOR)
        return (tag, cm >= .95 and cp >= .95, f"model {cm:.3f}, photo {cp:.3f} of 1 px arc bins (>= 0.95 each way)")
    rows.append(a2_row("A2 sector coverage", ma))
    sel = (A >= 105) & (A <= 135); roll = np.mean([nm[i].endswith("front rolled arch lip") for i in np.where(sel)[0]])
    rows.append(("A3 roll presence 105-135", roll >= .95, f"edge object is the roll in {roll:.3f} of samples (>= 0.95)"))

    def at(deg):
        return float(np.interp(deg, A[np.isfinite(r)], r[np.isfinite(r)]))
    g135, g90 = at(135) - rt, at(90) - rt
    rows.append(("A4 135 deg gap", abs(g135 - .85) <= .35, f"{g135:.3f} (0.85 +/- 0.35; edge r {at(135):.3f}, tyre r {rt:.3f})"))
    rows.append(("A5 crown gap", abs(g90 - 1.9) <= .3, f"{g90:.3f} (1.9 +/- 0.3)"))
    if a.c4:
        # the c4 reference is measured without its arch stub (strut tower, gutter landing): they stood inside the opening, not
        # on its paint edge (G-stub rows S1/S2 hold the model to 0 px of both)
        r4 = edge_arrays(blender(a.c4, {"origin": list(map(float, org)), "angles": A.tolist(),
                                        "delete": None if a.c4_stub_visible else C4_STUB}, out, "c4"))[1]
        m = ((A >= 85) & (A <= 95)) | ((A >= 10) & (A <= 75)); d = np.abs(r[m] - r4[m]); worst = float(np.nanmax(d))
        rep["c4_blend_sha256"] = sha(a.c4); rep["c4_stub_hidden"] = not a.c4_stub_visible
        rep["c4_edge_sha256"] = hashlib.sha256(np.round(r4, 6).tobytes()).hexdigest()
        np.savez(out / "edge_c4.npz", A=A, r=r4)
        if a.c4_stub_visible:
            s_ = (A >= 80) & (A <= 110); diag.append(f"c4 stub visible: max |r - r_c4| over 80-110 deg {np.nanmax(np.abs(r[s_] - r4[s_])):.3f}")
        rows.append(("A6 crown and aft vs c4", bool(np.all(np.isfinite(d))) and worst <= .15,
                     f"max |r - r_c4| {worst:.3f} over 10-75 and 85-95 deg (<= 0.15)"))
    ts = two_sided(muv, ma, T, pa, (0, 180))
    diag += [f"whole trace: model->photo p95 {np.percentile(ts[0], 95):.2f} / max {ts[0].max():.2f}, photo->model p95 "
            f"{np.percentile(ts[1], 95):.2f} / max {ts[1].max():.2f} px" if ts else "whole trace: n/a",
            "edge r by hub angle: " + ", ".join(f"{d} {at(d):.3f}" for d in (30, 60, 90, 105, 120, 135, 150, 165))]
    # ---- G-kink
    turn, ta = kink(A, r)
    rows.append(("K1 tangent jump 60-170", float(np.abs(turn).max()) <= 3.0, f"max turn {np.abs(turn).max():.3f} deg at {ta[np.abs(turn).argmax()]:.0f} (<= 3)"))
    rows.append(("K2 convex 60-170", float(turn.min()) >= 0, f"min turn {turn.min():.3f} deg at {ta[turn.argmin()]:.0f} (>= 0)"))
    # ---- G-stub
    names = np.array(res["stub"]).reshape(us.shape)
    Q = []
    for p in pix:
        o, d = C.cam_ray(cam, p); t = (PLANE_Y - o[1]) / d[1]; Q.append(o + t * d)
    Q = np.array(Q); cx, cz = hx, ARC_Z * F
    inside = ((np.hypot(Q[:, 0] - cx, Q[:, 2] - cz) < (AR - .53) * F) & (Q[:, 2] > hub[1] + rt)).reshape(us.shape)
    import re
    from collections import Counter
    cnt = Counter(names[inside].tolist())
    tower, land = cnt.get("L strut tower", 0), cnt.get("L bonnet gutter landing", 0)
    other = {k: v for k, v in cnt.items() if k and not re.search(ALLOWED_STUB, k)}
    rows.append(("S1 strut tower", tower == 0, f"{tower} px (0)"))
    rows.append(("S2 bonnet gutter landing", land == 0, f"{land} px (0)"))
    rows.append(("S3 other objects", sum(other.values()) <= 50, f"{sum(other.values())} px (<= 50): " +
                 (", ".join(f"{k} {v}" for k, v in sorted(other.items(), key=lambda kv: -kv[1])) or "none")))
    diag.append(f"G-stub mask {int(inside.sum())} px: " + ", ".join(f"{k or 'no hit'} {v}" for k, v in cnt.most_common()))
    # ---- controls (each must FAIL its row)
    comp = design_edge(A)   # informational: the design edge, finished
    ph = (AX0 * F + XS, HUB_Z * F)
    fitc, fr, need = (ph[0] + 1.04, 10.72), 10.17, rt + 0.40
    comp_r = []
    for deg in A:   # photo composite: fit circle floored at the tyre + 0.40, about the model hub
        u = (math.cos(math.radians(deg)), math.sin(math.radians(deg))); w = np.subtract(hub, fitc); b = u @ w
        comp_r.append(max(-b + math.sqrt(b * b - (w @ w - fr * fr)), need))
    comp_r = np.array(comp_r)
    a_c, uv_c = uv_of(C, cam, [hub[0] + 1.0, hub[1]], A, comp_r)
    ctl.append(("CA1 composite +1.00 x -> A1",) + a1_row("", uv_c, a_c)[1:])
    arc = 0.60 / (math.radians(1) * at(127.5)); keep = ~((ma >= 127.5 - arc / 2) & (ma <= 127.5 + arc / 2))
    ctl.append(("CA2 0.60 arc missing -> A2",) + a2_row("", ma[keep])[1:])
    keep = ~((ma >= 135) & (ma <= 150))
    ctl.append(("CA3 135-150 deleted -> A2",) + a2_row("", ma[keep])[1:])
    tm, _ = kink(A, design_edge(A, "max"))
    ctl.append(("CK1 unfilleted max() -> K2", float(tm.min()) >= 0, f"min turn {tm.min():.3f} deg"))
    r10 = r.copy(); P = np.c_[r10 * np.cos(np.radians(A)), r10 * np.sin(np.radians(A))]
    piv = P[np.argmin(np.abs(A - 120))]; c, s_ = math.cos(math.radians(10)), math.sin(math.radians(10))
    sel = A > 120; Pq = P[sel] - piv; P[sel] = piv + np.c_[c * Pq[:, 0] - s_ * Pq[:, 1], s_ * Pq[:, 0] + c * Pq[:, 1]]
    A10 = np.degrees(np.arctan2(P[:, 1], P[:, 0])); r10 = np.hypot(P[:, 0], P[:, 1]); o_ = np.argsort(A10)
    t10, _ = kink(A10[o_], r10[o_])
    ctl.append(("CK2 10 deg step -> K1", float(np.abs(t10).max()) <= 3.0, f"max turn {np.abs(t10).max():.3f} deg"))
    ok = all(r_[1] for r_ in rows); ctl_ok = not any(c_[1] for c_ in ctl)
    diag.append("design edge r at 135 / 90: %.3f / %.3f (fin, about the design hub)" % (comp[np.argmin(np.abs(A - 135))], comp[np.argmin(np.abs(A - 90))]))
    lines = [f"# arch_probe: {'PASS' if ok and ctl_ok else 'FAIL'}", "", f"blend {rep['blend']} sha {rep['blend_sha256'][:12]}"
             + (f"; delete {a.delete}" if a.delete else "") + (f"; c4 {rep['c4_blend_sha256'][:12]}, reference edge sha {rep['c4_edge_sha256'][:12]}"
             f" (stub {'hidden from the ray cast' if rep['c4_stub_hidden'] else 'VISIBLE (control)'})" if a.c4 else ""), f"hub {hub[0]:.4f}, {hub[1]:.4f}; tyre r {rt:.4f}", "",
             "| Row | Result | Detail |", "|---|---|---|"] + [f"| {r_[0]} | {'PASS' if r_[1] else 'FAIL'} | {r_[2]} |" for r_ in rows]
    lines += ["", "Controls (each must FAIL):", "", "| Control | Result | Detail |", "|---|---|---|"]
    lines += [f"| {c_[0]} | {'FAIL (good)' if not c_[1] else 'PASS (BAD)'} | {c_[2]} |" for c_ in ctl]
    lines += ["", "Diagnostics: " + "; ".join(diag)]
    rep.update(rows=[list(r_) for r_ in rows], controls=[list(c_) for c_ in ctl], diagnostics=diag)
    (out / "report.json").write_text(json.dumps(rep, indent=1, default=float)); (out / "report.md").write_text("\n".join(lines) + "\n")
    # overlay
    img = Image.open(cam["image"]).convert("RGB"); im = np.asarray(img).copy()
    for P_, col in ((T, (255, 0, 255)), (muv, (0, 255, 0))):
        for u, v in np.round(P_).astype(int):
            if 0 <= v < im.shape[0] and 0 <= u < im.shape[1]: im[max(0, v - 1):v + 2, max(0, u - 1):u + 2] = col
    Image.fromarray(im[v0:v1, u0:u1]).save(out / "overlay.png")
    print("\n".join(lines))
    return 0 if ok and ctl_ok else 1


if __name__ == "__main__":
    if "--" in sys.argv and sys.argv[sys.argv.index("--") + 1:][:1] == ["_arch"]:
        worker(sys.argv[sys.argv.index("--") + 2])
    else:
        sys.exit(main())
