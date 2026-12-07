#!/usr/bin/env python3
"""Lamp re-read (round 18, c2 lead ruling L2.1.4 §1-§2): the photo-front lamp outlines read on the candidate's lamp face.

  lamp.py --blend F.blend --out DIR [--targets T.json] [--controls]

1. Blender: per side, +x rays from x -90 on a (|y|, z) grid (0.05 mm) against the exact-named lamp unit (headlamp,
   indicator, lamp surround, both top landings) give the frontmost face x(y, z); the `Bonnet skin` frontmost x per |y|
   over z 19.5-23.5 gives its leading edge.
2. The photo-front lamp_opening_R/L traces are densified (1 px), shifted per column by the targets' front_dv_u (the
   photo's bank, lead L2.1 ruling R2) and each ray is intersected with the pass-2 face: per |y| column the straight
   lean x = a + b z fitted to the unit surface over z 17.5-21.5 (the top landings' step-back cannot bend the top).
3. Read (finished mm):
   z_LT     mean of L and R of the median top z over the middle 60 % of each lamp's |y| span
   bottom   R only (L's bottom is hidden by the bumper; R's wiper columns u 2000-2170 left out), median as z_LT
   T        line z = a + b |y| fitted over |y| 15-22 to the mean of the L and R top profiles at 0.5 stations;
            ptp = peak-to-peak of the residuals
   corner   from the frozen y_in, r_c (targets) and T, three fixed-point steps from y_c = y_in + r_c:
            z_c = T(y_c) - r_c, y_c = y_in + sqrt(r_c^2 - (Z_E - z_c)^2), y_e = y_c - sqrt((r_c + 0.45)^2 - (Z_E - z_c)^2)
   YCS_model  the Bonnet skin leading edge's corner start (lead rulings L2.3-a §8, L2.3-b): dx(|y|) = edge x - lamp
            face x at z 21.5; the least-squares line through dx over |y| [y_c + 0.5, 18.0] (y_c of this read: the
            edge plan's ease ends at y_c, so the window starts clear of it); YCS_model = the first |y| > 15 where
            |dx - line| > 0.05. Fails closed (NaN, the face.py row FAILs) if the window is shorter than 3.0 or the
            residual peak-to-peak over it exceeds 0.10 (the straight run is not straight). Slope and ptp are recorded.
   edge_plan  build.py's recorded edge plan (scene property "antares_edge_plan": X_E, y_f, y_in, y_e, y_c finished; the
            ease runs over [y_f, y_e], L2.3-d); face.py requires its y_c = this read's y_c +-0.10 (fail closed when missing).
   Recorded only: per side y_in and r_c on this face (lead: never used as targets; one side swaps with depth).
4. Fences (targets z_LT_ref, T_ref, bottom_ref): a read outside a fence is a DISPUTE; lamp_read.json records it and
   face.py refuses the read (load_read). lamp_read.json carries the blend's sha256; face.py refuses a stale read.
--controls (known answer, pass-2 face of this blend): a synthetic outline with a rising top (z = 21.0 + 0.05 |y|,
inner side 9.0, bottom 18.0) placed on each side's pass-2 face, projected and re-read end to end must give a 21.00 +-0.05,
b 0.050 +-0.005, ptp <= 0.12, z_LT and bottom +-0.05 (PASS); the same outline with a level top must fall outside the
slope fence (FAIL as required). The c2 face reads a -0.04, b +0.003: the far (L) lamp's top points at the
headlamp/indicator divider (|y| ~22) land on the face's step there, about 0.1 high; real trace points there do the same.
Exit 0 read inside every fence (with --controls: controls as required), 1 outside a fence / control not as required,
2 tool error.
"""
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import compare as C  # noqa: E402
import face as F  # noqa: E402

REF = HERE.parent.parent / "ref"
YG = np.round(np.arange(5.0, 29.0001, 0.05), 4)
ZG = np.round(np.arange(15.5, 24.0001, 0.05), 4)
WIPER_U = (2000, 2170)
T_FIT = (15.0, 22.0)
GAP = 0.45


# ------------------------------------------------------------------------------------------------------ Blender worker
def worker(job):
    import re
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()

    def bvh(names):
        V, Fc = [], []
        for o in bpy.data.objects:
            if o.type == "MESH" and o.name in names:
                e = o.evaluated_get(dg); m = e.to_mesh(); M = o.matrix_world; k = len(V)
                V += [M @ v.co for v in m.vertices]; Fc += [[k + i for i in p.vertices] for p in m.polygons]
                e.to_mesh_clear()
        return BVHTree.FromPolygons(V, Fc)

    res = {}
    for L, s in (("R", 1), ("L", -1)):
        names = [o.name for o in bpy.data.objects if re.match(F.LAMP_UNIT, o.name) and o.name.startswith(L + " ")]
        if not names:
            raise SystemExit(f"no lamp unit objects for side {L} (fail closed)")
        t = bvh(names); X = []
        for z in job["zg"]:
            row = []
            for y in job["yg"]:
                h = t.ray_cast(Vector((-90, s * y, z)), Vector((1, 0, 0)), 40)
                row.append(h[0].x if h[0] is not None else None)
            X.append(row)
        res[L] = {"names": names, "x": X}
    if C.BONNET_SKIN not in bpy.data.objects:
        raise SystemExit(f"no object named {C.BONNET_SKIN!r} (fail closed)")
    t = bvh([C.BONNET_SKIN]); E = []
    for y in job["yg"]:
        xs = [h[0].x for z in np.arange(19.5, 23.5001, 0.05)
              for h in [t.ray_cast(Vector((-90, y, float(z))), Vector((1, 0, 0)), 60)] if h[0] is not None]
        E.append(min(xs) if xs else None)
    res["edge_x"] = E
    ep = bpy.context.scene.get("antares_edge_plan")
    res["edge_plan"] = json.loads(ep) if ep else None
    Path(job["result"]).write_text(json.dumps(res))


def field(blend, out):
    wdir = Path(out) / "worker"; wdir.mkdir(parents=True, exist_ok=True)
    job = {"yg": YG.tolist(), "zg": ZG.tolist(), "result": str(wdir / "result.json")}
    (wdir / "job.json").write_text(json.dumps(job))
    p = subprocess.run([C.BLENDER, "-b", str(blend), "--factory-startup", "--python-exit-code", "1", "-P", str(HERE), "--",
                        "_worker", str(wdir / "job.json")], capture_output=True, text=True)
    (wdir / "blender.log").write_text(p.stdout + p.stderr)
    if p.returncode or not (wdir / "result.json").exists():
        C.die(f"lamp.py: Blender worker failed (exit {p.returncode}); log {wdir / 'blender.log'}")
    r = json.loads((wdir / "result.json").read_text())
    f = lambda a: np.array([[np.nan if v is None else v for v in row] for row in a], float)
    return ({L: f(r[L]["x"]) for L in "RL"}, {L: r[L]["names"] for L in "RL"},
            np.array([np.nan if v is None else v for v in r["edge_x"]]), r.get("edge_plan"))


# --------------------------------------------------------------------------------------------------------- face model
def lean_fit(X):
    """Pass 2: each |y| column's straight lean x = a + b z fitted over z 17.5-21.5 (nearest fitted column where empty)."""
    m = (ZG >= 17.5) & (ZG <= 21.5); Y = np.full_like(X, np.nan); ok = np.zeros(len(YG), bool)
    for j in range(len(YG)):
        c = X[m, j]; g = ~np.isnan(c)
        if g.sum() >= 20:
            b, a = np.polyfit(ZG[m][g], c[g], 1); Y[:, j] = a + b * ZG; ok[j] = True
    idx = np.where(ok)[0]
    if not len(idx):
        C.die("lamp.py: no lamp-unit column has 20 hits over z 17.5-21.5 (fail closed)")
    for j in np.where(~ok)[0]:
        Y[:, j] = Y[:, idx[np.argmin(abs(idx - j))]]
    return Y


def fill(X):
    """Pass-1 field made total: a hole takes its column's lean fit."""
    Y = lean_fit(X); return np.where(np.isnan(X), Y, X)


def interp(X, y, z):
    j = np.clip((y - YG[0]) / 0.05, 0, len(YG) - 1.001); i = np.clip((z - ZG[0]) / 0.05, 0, len(ZG) - 1.001)
    j0, i0 = int(j), int(i); a, b = j - j0, i - i0
    return (X[i0, j0] * (1 - a) * (1 - b) + X[i0, j0 + 1] * a * (1 - b) + X[i0 + 1, j0] * (1 - a) * b
            + X[i0 + 1, j0 + 1] * a * b)


def hit(cam, uv, X, s):
    """First crossing of the ray through uv with the face x(|y|, z) (side sign s), bisected; (s*y, z, x) or None."""
    o, d = C.cam_ray(cam, uv)
    lo = (-76 - o[0]) / d[0]; hi = (-60 - o[0]) / d[0]
    prev = None
    for k, q in enumerate(np.linspace(lo, hi, 1601)):
        p = o + d * q; g = p[0] - interp(X, s * p[1], p[2])
        if prev is not None and prev[1] < 0 <= g:
            q0, q1 = prev[0], q
            for _ in range(40):
                qm = (q0 + q1) / 2; pm = o + d * qm
                if pm[0] - interp(X, s * pm[1], pm[2]) < 0: q0 = qm
                else: q1 = qm
            p = o + d * q1; return np.array([s * p[1], p[2], p[0]])
        prev = (q, g)
    return None


def densify(P, step=1.0):
    out = []
    for a, b in zip(P, np.roll(P, -1, axis=0)):
        n = max(1, int(math.ceil(np.linalg.norm(b - a) / step)))
        out += [a + (b - a) * k / n for k in range(n)]
    return np.array(out)


def upper_chain(O):
    """Mask of the outline's top chain: the trace-order run from its inner end (min |y|) to its outer end (max |y|) that
    lies higher. A 0.25 bin over a gap in it (the 0.40 headlamp/indicator divider gap, |y| ~22) then gets no top,
    instead of a bottom point (c2 L2.5 item 2: the bins are anchored at min |y|, so which bin falls in the gap moved
    with the inner end)."""
    n = len(O); i0, i1 = int(np.argmin(O[:, 0])), int(np.argmax(O[:, 0]))
    run = lambda i, j: np.arange(i, j + 1) if i <= j else np.r_[np.arange(i, n), np.arange(0, j + 1)]
    a, b = run(i0, i1), run(i1, i0)
    up = np.zeros(n, bool); up[a if np.median(O[a, 1]) > np.median(O[b, 1]) else b] = True
    return up


def metrics(O, U, Z_E, side):
    """O: outline (|y|, z, x) in trace order; U: the trace u of each point."""
    y, z = O[:, 0], O[:, 1]; y0, y1 = y.min(), y.max(); span = y1 - y0
    up = upper_chain(O)
    top, bot = [], []
    for b0 in np.arange(y0, y1 + 1e-9, 0.25):
        m = (y >= b0) & (y < b0 + 0.25)
        if m.any():
            if (m & up).any(): top.append((b0 + 0.125, z[m & up].max()))
            mw = m & ~((U >= WIPER_U[0]) & (U <= WIPER_U[1]))
            if side == "R" and mw.any(): bot.append((b0 + 0.125, z[mw].min()))
    top, bot = np.array(top), (np.array(bot) if bot else np.zeros((0, 2)))
    mid = lambda A: A[(A[:, 0] >= y0 + 0.2 * span) & (A[:, 0] <= y1 - 0.2 * span)]
    z_LT = float(np.median(mid(top)[:, 1]))
    bottom = float(np.median(mid(bot)[:, 1])) if len(bot) else float("nan")
    cr = []
    for i in range(len(O)):
        a, b = O[i], O[(i + 1) % len(O)]
        if (a[1] - Z_E) * (b[1] - Z_E) <= 0 and a[1] != b[1]:
            t = (Z_E - a[1]) / (b[1] - a[1]); cr.append(a[0] + t * (b[0] - a[0]))
    y_in = float(min(cr)) if cr else float("nan")
    side_pts = O[(O[:, 1] >= Z_E - 1.5) & (O[:, 1] <= Z_E + 0.3) & (O[:, 0] <= y_in + 1.0)]
    top_pts = O[(O[:, 1] >= z_LT - 0.4) & (O[:, 0] >= y0 + 0.2 * span) & (O[:, 0] <= y0 + 0.4 * span)]
    r_c = float("nan")
    if len(side_pts) >= 3 and len(top_pts) >= 3:
        bs, as_ = np.polyfit(side_pts[:, 1], side_pts[:, 0], 1)
        bt, at = np.polyfit(top_pts[:, 0], top_pts[:, 1], 1)
        zk = (at + bt * as_) / (1 - bt * bs); yk = as_ + bs * zk
        d = float(np.min(np.hypot(O[:, 0] - yk, O[:, 1] - zk)))
        v1 = np.array([-bs, -1.0]); v1 /= np.linalg.norm(v1)
        v2 = np.array([1.0, bt]); v2 /= np.linalg.norm(v2)
        th = math.acos(np.clip(v1 @ v2, -1, 1))
        r_c = d / (1 / math.sin(th / 2) - 1)
    return {"z_LT": z_LT, "bottom": bottom, "y_in": y_in, "r_c": r_c, "span": [float(y0), float(y1)],
            "top_profile": top.tolist(), "bottom_profile": bot.tolist()}


def outline(cam, D, U, Xf, s):
    O, UU = [], []
    for uv, u in zip(D, U):
        h = hit(cam, uv, Xf, s)
        if h is not None: O.append(h); UU.append(u)
    if len(O) < 20:
        C.die(f"lamp.py: only {len(O)} trace rays met the lamp face (fail closed)")
    O = np.array(O); O[:, 0] = abs(O[:, 0]); return O, np.array(UU)


def top_line(top):
    """T over |y| 15-22: mean of the L and R top profiles at 0.5 stations, line fit; (a, b, residual ptp, ys, mean)."""
    ys = np.arange(T_FIT[0], T_FIT[1] + 1e-9, 0.5)
    for s in "RL":
        P = np.asarray(top[s])
        if P[:, 0].min() > T_FIT[0] or P[:, 0].max() < T_FIT[1]:
            C.die(f"lamp.py: the {s} top profile does not cover |y| {T_FIT} (fail closed)")
    m = np.mean([np.interp(ys, np.asarray(top[s])[:, 0], np.asarray(top[s])[:, 1]) for s in "RL"], 0)
    b, a = np.polyfit(ys, m, 1)
    return float(a), float(b), float(np.ptp(m - (a + b * ys))), ys, m


def corner(t, a, b):
    """The derived corner from the frozen y_in, r_c and the re-read T: (y_c, z_c, y_e)."""
    yi, r, ze = t["y_in"], t["r_c"], t["Z_E"]
    yc = yi + r
    for _ in range(3):
        zc = a + b * yc - r
        yc = yi + math.sqrt(max(r * r - (ze - zc) ** 2, 0.0))
    zc = a + b * yc - r
    ye = yc - math.sqrt(max((r + GAP) ** 2 - (ze - zc) ** 2, 0.0))
    return yc, zc, ye


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def fences(t, rd):
    """Names of the fences the read violates (empty: inside every fence)."""
    bad = []
    lo, hi = t["z_LT_ref"]["fence"]
    if not lo <= rd["z_LT"] <= hi: bad.append(f"z_LT {rd['z_LT']:.3f} outside {lo}..{hi}")
    lo, hi = t["bottom_ref"]["fence"]
    if not lo <= rd["bottom"] <= hi: bad.append(f"bottom {rd['bottom']:.3f} outside {lo}..{hi}")
    lo, hi = t["T_ref"]["slope_fence"]
    if not lo <= rd["T"]["b"] <= hi: bad.append(f"T slope {rd['T']['b']:.4f} outside {lo}..{hi}")
    if rd["T"]["ptp"] > t["T_ref"]["ptp_max"]: bad.append(f"T residual ptp {rd['T']['ptp']:.3f} > {t['T_ref']['ptp_max']}")
    return bad


def _finite(*v):
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v)


def optics_check(t, ref=None):
    """c3 Item 1 gate: the failing rows of the frozen lamp_optics binding (empty: bound). The receipt and the payload
    are bound by sha256; the inputs (photo, camera, read constants, guard base blend) by sha256; the raw trace by a fresh
    image-only re-trace of the photo; the R samples by projecting them back onto the re-traced stations; the fit by a
    refit; both sides must be present and finite and the support rule must hold."""
    ref = Path(ref or REF)
    o, rc = t.get("lamp_optics"), t.get("lamp_optics_receipt")
    if not isinstance(o, dict) or not isinstance(rc, dict):
        return ["lamp_optics: not frozen in the face targets"]
    rp = ref / str(rc.get("path"))
    if not rp.is_file():
        return [f"lamp_optics: receipt {rp.name} missing"]
    bad = []
    if sha256(rp) != rc.get("sha256"):
        bad.append("lamp_optics: receipt sha256 differs from the targets")
    rec = json.loads(rp.read_text())
    if rec.get("payload_sha256") != F.canon(o):
        bad.append("lamp_optics: payload sha256 differs from the receipt")
    inp = o.get("inputs") or {}
    if inp.get("photo_sha256") != sha256(ref / F.OPT["photo"]):
        bad.append("lamp_optics: photo sha256 changed")
    if inp.get("camera_sha256") != sha256(ref / F.OPT["camera"]):
        bad.append("lamp_optics: camera sha256 changed")
    if inp.get("opt_sha256") != F.canon(F.OPT):
        bad.append("lamp_optics: read constants (face.OPT) changed")
    dvr = t.get("front_dv_u") or {}
    if (o.get("registration") or {}).get("front_dv_u_sha256") != F.canon(dvr) or not _finite(dvr.get("a_px"), dvr.get("b_px_per_px")):
        bad.append("lamp_optics: read not registered in the face frame (front_dv_u; ruling-i4 §1)")
    gj = json.loads((ref / "guard.json").read_text())
    if inp.get("base_blend_sha256") != gj["base_blend_sha256"]:
        bad.append(f"lamp_optics: base blend sha256 is not the guard base {gj['base']}")
    raw = rec.get("raw") or {}
    fresh = F.optics_trace(ref / F.OPT["photo"], (raw.get("far") or {}).get("seed"))
    if F.canon(fresh) != inp.get("raw_trace_sha256") or F.canon(raw) != inp.get("raw_trace_sha256"):
        bad.append("lamp_optics: raw trace differs from the photo re-trace")
    sides = {}
    for side in ("R", "L"):
        d = o.get(side)
        P = np.asarray((d or {}).get("samples_xyz") or [], float)
        if not isinstance(d, dict) or P.ndim != 2 or P.shape[1] != 3 or len(P) == 0:
            bad.append(f"lamp_optics: side {side} trace missing"); continue
        if not (np.isfinite(P).all() and _finite(*(d.get("centre_yz") or [None]), d.get("r"))):
            bad.append(f"lamp_optics: side {side} data not finite"); continue
        sides[side] = (d, P)
    if "R" in sides:
        d, P = sides["R"]
        st = fresh["near"]["stations"]
        hits = rec.get("near_hits") or []
        lamp = F.OPT["lamp"]["R"]
        sel = [i for i, s in enumerate(st) if s["class"] == "ok" and i < len(hits) and hits[i].get("obj") == lamp]
        uv = np.array([[st[i]["u"], st[i]["v"]] for i in sel], float).reshape(-1, 2)
        if _finite(dvr.get("a_px"), dvr.get("b_px_per_px")):
            uv[:, 1] -= dvr["a_px"] + dvr["b_px_per_px"] * uv[:, 0]   # the face frame (ruling-i4 §1)
        cam = C._cam_image(json.loads((ref / F.OPT["camera"]).read_text()), str(ref / F.OPT["camera"]))
        if len(uv) != len(P):
            bad.append(f"lamp_optics: R has {len(P)} samples, the re-trace {len(uv)} lamp stations")
        else:
            with np.errstate(all="ignore"):
                pu, _ = C.project(cam, P)
            e = float(np.abs(pu - uv).max()) if len(P) else 0.0
            if e > 0.05:
                bad.append(f"lamp_optics: R samples do not project onto the re-traced stations (max {e:.2f} px)")
        f = F.fit_record(P[:, 1:].tolist())
        for k in ("n", "r", "residual_p95", "span_deg", "max_gap_deg"):
            if not (_finite(f.get(k), d.get(k)) and abs(f[k] - d[k]) <= 1e-3):
                bad.append(f"lamp_optics: R {k} {d.get(k)} differs from the refit {f.get(k)}")
        if not all(_finite(a, b) and abs(a - b) <= 1e-3 for a, b in zip(f["centre_yz"], d.get("centre_yz") or [])):
            bad.append(f"lamp_optics: R centre {d.get('centre_yz')} differs from the refit {f['centre_yz']}")
        v, why = F.support_verdict(f)
        if v == "UNSURE":
            bad.append(f"lamp_optics: support rule UNSURE ({'; '.join(why)})")
        if v != o.get("verdict"):
            bad.append(f"lamp_optics: verdict {o.get('verdict')} but the refit gives {v}")
        if "L" in sides:
            dl, PL = sides["L"]
            mir = np.column_stack([P[:, 0], -P[:, 1], P[:, 2]])
            if PL.shape != P.shape or np.abs(PL - mir).max() > 1e-6 or dl.get("mirrored") != "R":
                bad.append("lamp_optics: L is not the mirror of R")
    return bad


def load_read(path, blend, t, ref=None):
    """The lamp read for this blend, or stop (fail closed): missing, stale (blend sha256) or outside a fence; from c3
    (ref/guard.json frozen) also the Item 1 lamp_optics binding (optics_check)."""
    if (Path(ref or REF) / "guard.json").exists() or "lamp_optics" in t or "lamp_optics_receipt" in t:
        ob = optics_check(t, ref)
        if ob:
            C.die(f"lamp optics binding fails: {ob} (fail closed)")
    p = Path(path) if path else None
    if p is None or not p.exists():
        C.die(f"lamp read {path} missing: run lamp.py on this blend first (fail closed)")
    rd = json.loads(p.read_text())
    if rd.get("blend_sha256") != sha256(blend):
        C.die(f"lamp read {path} is stale: made from another blend (fail closed)")
    bad = fences(t, rd)
    if bad:
        C.die(f"lamp read {path} outside its fences: {bad} (DISPUTE, fail closed)")
    return rd


# ---------------------------------------------------------------------------------------------------------------- read
def setup(t):
    cam = json.loads((REF / "cameras" / "photo-front.json").read_text())
    L = json.loads((REF / "lines" / "photo-front.json").read_text())["lines"]
    tr = np.asarray(L["bonnet_front_edge"]["pts"], float); o = np.argsort(tr[:, 0])
    return cam, L, F.front_dv(cam, t, tr[o, 0], tr[o, 1])


YCS_W1, YCS_MIN_W, YCS_GUARD, YCS_DEP = 18.0, 3.0, 0.10, 0.05


def ycs_dx(X, edge_x):
    return edge_x - fill(X["R"])[np.argmin(abs(ZG - 21.5))]


def ycs_from_dx(dx, y_c):
    """The line read (L2.3-b): fit over [y_c + 0.5, 18]; NaN with a reason when the window or the guard fails."""
    w0 = y_c + 0.5
    info = {"window": [w0, YCS_W1], "slope": float("nan"), "resid_ptp": float("nan"), "why": None}
    m = (YG >= w0) & (YG <= YCS_W1) & ~np.isnan(dx)
    if YCS_W1 - w0 < YCS_MIN_W or m.sum() < 10:
        info["why"] = f"fit window [{w0:.2f}, {YCS_W1}] shorter than {YCS_MIN_W} or empty (fail closed)"
        return float("nan"), info
    p = np.polyfit(YG[m], dx[m], 1)
    dev = dx - np.polyval(p, YG)
    info["slope"], info["resid_ptp"] = float(p[0]), float(np.ptp(dev[m]))
    if info["resid_ptp"] > YCS_GUARD:
        info["why"] = f"residual ptp {info['resid_ptp']:.3f} > {YCS_GUARD} over the fit window (fail closed)"
        return float("nan"), info
    dep = np.where((YG > 15) & (np.abs(dev) > YCS_DEP))[0]
    return (float(YG[dep[0]]) if len(dep) else float("nan")), info


def ycs_model(X, edge_x, y_c):
    return ycs_from_dx(ycs_dx(X, edge_x), y_c)


def read(blend, out, t, field_data=None):
    cam, L, dv = setup(t)
    X, names, edge_x, plan = field_data or field(blend, out)
    per = {}
    for side, s in (("R", 1), ("L", -1)):
        D = densify(np.asarray(L[f"lamp_opening_{side}"]["pts"], float)); U = D[:, 0].copy(); D[:, 1] -= dv(D[:, 0])
        per[side] = {}
        for pas, fx in (("pass1", fill), ("pass2", lean_fit)):
            O, UU = outline(cam, D, U, fx(X[side]), s)
            per[side][pas] = metrics(O, UU, t["Z_E"], side)
            np.save(Path(out) / f"outline_{pas}_{side}.npy", O)
    p2 = {s: per[s]["pass2"] for s in "RL"}
    a, b, ptp, ys, mean = top_line({s: p2[s]["top_profile"] for s in "RL"})
    yc, zc, ye = corner(t, a, b)
    ycs, yinfo = ycs_model(X, edge_x, yc)
    rd = {"blend": str(Path(blend).resolve()), "blend_sha256": sha256(blend), "lamp_units": names,
          "z_LT": float(np.mean([p2[s]["z_LT"] for s in "RL"])), "bottom": p2["R"]["bottom"],
          "T": {"a": a, "b": b, "ptp": ptp, "fit": list(T_FIT), "ys": ys.tolist(), "mean_top": mean.tolist()},
          "y_c": yc, "z_c": zc, "y_e": ye, "edge_at_y_c": a + b * yc + GAP, "edge_at_YCS": a + b * t["YCS"] + GAP,
          "YCS_model": ycs, "ycs_fit": yinfo, "edge_plan": plan,
          "profiles": {s: {"top": p2[s]["top_profile"], "bottom": p2[s]["bottom_profile"]} for s in "RL"},
          "recorded": {s: {pas: {k: per[s][pas][k] for k in ("z_LT", "bottom", "y_in", "r_c", "span")}
                           for pas in ("pass1", "pass2")} for s in "RL"}}
    rd["outside_fences"] = fences(t, rd)
    return rd, (X, edge_x)


# ------------------------------------------------------------------------------------------------------------ controls
def synthetic_outline(Y0=9.0, Y1=24.0, ZB=18.0, A=21.0, B=0.05, R=1.4, gap=None):
    top = lambda y: A + B * y
    pts = [(y, ZB) for y in np.arange(Y1, Y0, -0.05)] + [(Y0, z) for z in np.arange(ZB, top(Y0 + R) - R, 0.05)]
    pts += [(Y0 + R - R * math.cos(q), top(Y0 + R) - R + R * math.sin(q)) for q in np.linspace(0, math.pi / 2, 60)]
    pts += [(y, top(y)) for y in np.arange(Y0 + R, Y1, 0.05) if not (gap and gap[0] < y < gap[1])]
    pts += [(Y1, z) for z in np.arange(top(Y1), ZB, -0.05)]
    return pts


def recover(cam, X, t, pts, A, B):
    """Place the outline on each side's pass-2 face, project it and re-read it end to end, every point kept as a photo
    trace keeps it. Points whose ray meets the face first elsewhere (the step at the headlamp/indicator divider, |y| ~22)
    are re-read where the ray lands, as real trace points there are; their count is recorded. z_LT truth: the same median
    of A + B |y| over the read span."""
    top, res, moved, zlt = {}, {}, {}, []
    for side, s in (("R", 1), ("L", -1)):
        Xf = lean_fit(X[side])
        P3 = np.array([[interp(Xf, y, z), s * y, z] for y, z in pts])
        uv, _ = C.project(cam, P3)        # a banked trace (v + dv) less dv, as read() treats the traces, is this uv
        O, U = outline(cam, uv, uv[:, 0] * 0, Xf, s)
        Q = np.asarray(pts)
        moved[side] = int(np.sum(np.hypot(O[:, 0] - Q[:, 0], O[:, 1] - Q[:, 1]) > 0.01)) if len(O) == len(Q) else None
        res[side] = metrics(O, U, t["Z_E"], side); top[side] = res[side]["top_profile"]
        y0, y1 = res[side]["span"]; w = y1 - y0
        zlt.append(float(np.median([A + B * y for y in np.arange(y0 + 0.2 * w, y1 - 0.2 * w + 1e-9, 0.05)])))
    a, b, ptp, _, _ = top_line(top)
    return ({"a": a, "b": b, "ptp": ptp, "z_LT": float(np.mean([res[s]["z_LT"] for s in "RL"])), "bottom": res["R"]["bottom"],
             "moved_points": moved, "spans": {s: res[s]["span"] for s in "RL"}}, float(np.mean(zlt)))


def ycs_controls(t, dx, y_c):
    """L2.3-a §8 / L2.3-b §1.3-1.4: synthetic dx on the candidate's own field, window fixed at its y_c + 0.5."""
    lo, hi = t["YCS"] + 0.20, t["YCS"] + 0.80
    w0 = y_c + 0.5
    W = (YG >= w0) & (YG <= YCS_W1) & ~np.isnan(dx)
    p = np.polyfit(YG[W], dx[W], 1)
    dev0 = dx - np.polyval(p, YG); line0 = dx - dev0
    tr = lambda k: k * (YG - 12)
    shift = lambda dd: line0 + np.interp(YG - dd, YG, dev0)
    y_in = t["y_in"]

    def ease_in(dd):
        o = dx.copy(); m = (YG >= y_in + dd) & (YG <= y_c + dd)
        o[m] = np.interp(YG[m] - dd, YG, dx) - np.interp(y_c, YG, dx) + np.interp(y_c + dd, YG, line0)
        return o
    cases = [("candidate's own field (positive)", dx, "PASS"), ("candidate + trend +0.03/mm", dx + tr(.03), "PASS"),
             ("candidate + trend -0.03/mm", dx + tr(-.03), "PASS"), ("straight line only, trend 0.03, no corner", line0 + tr(.03), "FAIL"),
             ("departure moved 1.0 inboard", shift(-1.0), "FAIL"), ("departure moved 1.0 inboard + trend", shift(-1.0) + tr(.03), "FAIL"),
             ("departure moved 1.0 outboard + trend", shift(1.0) + tr(.03), "FAIL"),
             ("+ 0.01(|y| - 17)^2 for |y| > 17 (corner inside the fit window)", dx + np.where(YG > 17, .01 * (YG - 17) ** 2, 0), "FAIL"),
             ("edge-plan ease moved +1.5 into the window", ease_in(1.5), "FAIL"),
             ("edge-plan ease moved +1.0 (recorded)", ease_in(1.0), "recorded")]
    out = []
    for n, d, want in cases:
        v, info = ycs_from_dx(d, y_c)
        r = "PASS" if lo <= v <= hi else "FAIL"
        out.append({"name": f"YCS: {n}", "required": want, "result": r, "ok": want == "recorded" or r == want,
                    "read": {"YCS_model": v, **info}})
    return out


def controls(t, X):
    cam = setup(t)[0]
    out = []
    A, B, ZB = 21.0, 0.05, 18.0
    r, zlt = recover(cam, X, t, synthetic_outline(A=A, B=B, ZB=ZB), A, B)
    err = [abs(r["a"] - A) <= 0.05, abs(r["b"] - B) <= 0.005, r["ptp"] <= 0.12, abs(r["z_LT"] - zlt) <= 0.05,
           abs(r["bottom"] - ZB) <= 0.05]
    out.append({"name": "known answer: rising top 21.0 + 0.05 |y|, inner side 9.0, bottom 18.0", "required": "PASS",
                "result": "PASS" if all(err) else "FAIL", "read": r, "truth": {"a": A, "b": B, "z_LT": zlt, "bottom": ZB}})
    r, zlt = recover(cam, X, t, synthetic_outline(A=A, B=B, ZB=ZB, gap=(21.95, 22.35)), A, B)
    err = [abs(r["a"] - A) <= 0.05, abs(r["b"] - B) <= 0.005, r["ptp"] <= 0.12, abs(r["z_LT"] - zlt) <= 0.05]
    out.append({"name": "known answer with a 0.40 gap in the top over a whole 0.25 bin (|y| 21.95-22.35, the divider)",
                "required": "PASS", "result": "PASS" if all(err) else "FAIL", "read": r, "truth": {"a": A, "b": B, "z_LT": zlt}})
    r, _ = recover(cam, X, t, synthetic_outline(A=22.0, B=0.0, ZB=ZB), 22.0, 0.0)
    lo, hi = t["T_ref"]["slope_fence"]
    out.append({"name": "level top (b 0) against the slope fence", "required": "FAIL",
                "result": "PASS" if lo <= r["b"] <= hi else "FAIL", "read": r})
    for c in out:
        c["ok"] = c["result"] == c["required"]
    return out


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(prog="lamp.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--blend", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--targets", default=str(REF / "face_targets.json"))
    p.add_argument("--controls", action="store_true")
    a = p.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    t = json.loads(Path(a.targets).read_text())
    miss = [k for k in ("Z_E", "y_in", "r_c", "YCS", "front_dv_u", "z_LT_ref", "T_ref", "bottom_ref") if k not in t]
    if miss:
        C.die(f"targets {a.targets}: missing {miss}")
    rd, (X, edge_x) = read(a.blend, out, t)
    (out / "lamp_read.json").write_text(json.dumps(rd, indent=1) + "\n")
    rec = rd["recorded"]
    md = ["# Lamp re-read (lead ruling L2.1.4)", "", f"blend `{rd['blend']}` (sha256 {rd['blend_sha256'][:12]})", "",
          "| read | value | fence | in fence |", "|---|---|---|---|",
          f"| z_LT (pass 2, mean L/R) | {rd['z_LT']:.3f} | {t['z_LT_ref']['fence']} | "
          f"{'yes' if t['z_LT_ref']['fence'][0] <= rd['z_LT'] <= t['z_LT_ref']['fence'][1] else 'NO'} |",
          f"| bottom (pass 2, R) | {rd['bottom']:.3f} | {t['bottom_ref']['fence']} | "
          f"{'yes' if t['bottom_ref']['fence'][0] <= rd['bottom'] <= t['bottom_ref']['fence'][1] else 'NO'} |",
          f"| T slope b | {rd['T']['b']:.4f} | {t['T_ref']['slope_fence']} | "
          f"{'yes' if t['T_ref']['slope_fence'][0] <= rd['T']['b'] <= t['T_ref']['slope_fence'][1] else 'NO'} |",
          f"| T residual ptp | {rd['T']['ptp']:.3f} | <= {t['T_ref']['ptp_max']} | {'yes' if rd['T']['ptp'] <= t['T_ref']['ptp_max'] else 'NO'} |",
          "", f"T(|y|) = {rd['T']['a']:.4f} + {rd['T']['b']:.4f} |y|; corner y_c {rd['y_c']:.3f} z_c {rd['z_c']:.3f} "
          f"y_e {rd['y_e']:.3f}; edge at y_c {rd['edge_at_y_c']:.3f}, at YCS {rd['edge_at_YCS']:.3f}",
          f"YCS_model {rd['YCS_model']:.2f} (line over [{rd['ycs_fit']['window'][0]:.2f}, {rd['ycs_fit']['window'][1]:.1f}]: "
          f"slope {rd['ycs_fit']['slope']:+.4f}, residual ptp {rd['ycs_fit']['resid_ptp']:.3f}"
          f"{'; ' + rd['ycs_fit']['why'] if rd['ycs_fit']['why'] else ''}); build edge_plan {json.dumps(rd['edge_plan'])}",
          "Recorded only (per side on this face; never targets): " + "; ".join(
              f"{s} {pas} y_in {rec[s][pas]['y_in']:.3f} r_c {rec[s][pas]['r_c']:.2f}" for s in "RL" for pas in ("pass1", "pass2"))]
    failing = [f"fence: {b}" for b in rd["outside_fences"]]
    if a.controls:
        ctl = controls(t, X) + ycs_controls(t, ycs_dx(X, edge_x), rd["y_c"])
        md += ["", "## Controls", "", "| control | required | result | as required |", "|---|---|---|---|"]
        md += [f"| {c['name']} | {c['required']} | {c['result']} | {'yes' if c['ok'] else 'NO'} |" for c in ctl]
        md += ["", "Reads: " + json.dumps([{k: c[k] for k in ("name", "read")} for c in ctl], default=float)]
        failing += [f"control {c['name']} not as required" for c in ctl if not c["ok"]]
        rd["controls"] = ctl
    return C.write_report(out, "lamp re-read", rd, md, failing)


if __name__ == "__main__":
    if "_worker" in sys.argv:
        worker(json.loads(Path(sys.argv[sys.argv.index("_worker") + 1]).read_text()))
    else:
        sys.exit(main())
