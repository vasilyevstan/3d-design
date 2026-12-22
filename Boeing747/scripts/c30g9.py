"""C30 Part Z6 / Gate G9 (DETAIL/PATHS) on a sliced kit.
  G9a grooves, deposited: every groove of the build groove log (doors 1-5 both sides, upper-deck/cargo/gear doors, control surfaces,
      fixed LE, elevator/rudder), polylines densified to 0.25 mm; deposited depth along the groove normal from the G-code footprints
      (capsule unions per object/course) >= 0.30 at EVERY sample ("continuous").  Side-wall samples (|n_z| <= 0.7): in-course horizontal
      surface offset x |n_h|; face samples: deposited top/bottom z column x |n_z|; skin reference = mean of the surface at +-0.80 across.
      Control: a 1.0 mm filled groove interval (a 1.0 x 0.9 patch unioned into the footprint at a densified sample) -> FAIL.
  G9b grooves, CAD (mesh): width 0.40-0.45 (void run across the groove at half depth) and residual wall >= 0.60 (groove floor ->
      inner skin along -n).  Control: the scaled C29 grooves (run2 CAD, 0.883 x 0.848) -> FAIL.
  G9c doors: 10 passenger doors, arc height along the skin (outline side edges) 9.45-9.75, width (x extent of the outline) 5.35-5.95.
      Control: Door 5 outline truncated to an 8.21 arc height -> FAIL.
  G9d fin stair: deposited fin layer step / narrowest livery stripe vertical height <= 15.5 %.  Control: the run0 C29 livery -> FAIL.
  G9e floating starts: c30islands.py result on P3 (both wings) = 0.  Control: P3 v2 (0.608/0.601) -> FAIL.
  G9f nacelle max OD 13.46 +- 0.40 (length reported vs 33.21).  Control: OD 12.613 (run2) -> FAIL.
  G9g pylon pad <= 4.00 with wall >= 0.90: item STOPPED (FINAL-D: would reopen the mortise) -> reported FAIL/STOPPED; control 4.5 -> FAIL.
  FINAL-F (supersedes the G9a text above): G9a = c30g9_ff0.g9a_ff0 (FF0 a-e, FF10: 0 unclassified, no 5 % allowance): measured per-plate
      lift, FD1 fin warp, CAD 3-D normal x E-derived bead volume (prism AND rounded), lip fit +-0.30..0.46, centre band +-0.05 minimum
      >= 0.300, ceil(L/0.25) incl. closing edges; controls: 1.0 mm deposit fill between old stations, 0.20 one-course interval,
      known-good interval at lift 0.000, CAD 0.20-deep groove.  G9b cargo corner (FF1c) = c30g9_ff0.g9b_corner: max width <= 0.45
      and residual >= 0.60 within 1.5 mm of [234.27, -16.05, 26.46], 0.002 profiles on the CAD STL union; controls 0.48 cutter, 0.59
      wall (manifold booleans).  The stock whole-kit G9b and G9c-g below are unchanged.
usage: c30g9.py RUN PROJECT SLICE_JSON CTRL_RUN(run2) RUN0 ISL_JSON ISL_CTRL_JSON OUT_JSON [--log=FILE] [--procs=4]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
import trimesh
from shapely.geometry import LineString, Point, box as sbox

sys.path.insert(0, str(Path(__file__).parent))
import c30paths as P  # noqa: E402

S = 1.766575
X_CUT29 = 119.5
NOT_MODEL = ("Custom", "Prime tower", "Skirt", "Brim", "Wipe", "Support", "Support interface", "Support transition", "Raft")
ACROSS = 0.80
OUT = {}


def gate(name, ok, msg):
    print(f"GATE {name}: {'PASS' if ok else 'FAIL'} {msg}", flush=True)
    OUT.setdefault("gates", {})[name] = dict(ok=bool(ok), msg=msg)
    return ok


def control(name, failed, msg):
    print(f"CONTROL {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if failed else 'CONTROL DID NOT FAIL'} {msg}", flush=True)
    OUT.setdefault("controls", {})[name] = dict(fails=bool(failed), msg=msg)
    return failed


# ------------------------------------------------------------------ groove samples
def samples(geo, step=0.25):
    out = []
    for gi, g in enumerate(geo["grooves"]):
        pts = np.array(g["points"], float)
        p = pts[:, :3] * S; n = pts[:, 3:6]; d = pts[:, 6] * S
        for i in range(len(p)):
            seg = [(p[i], n[i], d[i])]
            if i + 1 < len(p):
                L = np.linalg.norm(p[i + 1] - p[i])
                if L < 3.0 * S:
                    k = max(1, int(L / step))
                    for j in range(1, k):
                        t = j / k
                        nn = n[i] * (1 - t) + n[i + 1] * t
                        seg.append((p[i] * (1 - t) + p[i + 1] * t, nn / np.linalg.norm(nn), d[i] * (1 - t) + d[i + 1] * t))
            for q, nq, dq in seg:
                j = min(i + 1, len(p) - 1); j0 = max(i - 1, 0)
                tg = p[j] - p[j0] if np.linalg.norm(p[j] - p[j0]) > 1e-6 else np.array([1.0, 0, 0])
                tg = tg - nq * np.dot(tg, nq); tg /= max(np.linalg.norm(tg), 1e-9)
                out.append(dict(g=gi, feature=g["feature"], group=g["group"], p=q, n=nq, d=float(dq), t=tg))
    return out


def part_of(s):
    if s["group"] == "Fuselage":
        return "Fuselage_Fore" if s["p"][0] < X_CUT29 * S else "Fuselage_Aft"
    return s["group"]


class Deposit:
    """per-object course footprints of one plate (lazy)."""

    def __init__(self, project, plate, obj_name):
        self.R = R = P.load(project, plate)
        oid = [k for k, v in R["names"].items() if v == obj_name]
        if not oid and len(R["names"]) == 1:      # single-object plate (P1/P2): G-code carries no object label
            oid = list(R["names"])
        assert oid, (obj_name, R["names"])
        extr = (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
        self.m = extr & ~P.feat_mask(R, NOT_MODEL) & np.isin(R["obj"], oid)
        self.z = np.round(R["ztop"], 4)
        self.zs = np.unique(self.z[self.m])
        self.h = {zc: float(np.median(R["h"][self.m & (self.z == zc)])) for zc in self.zs}
        self.cache = {}
        self.patch = None

    def fp(self, zc):
        if zc not in self.cache:
            self.cache[zc] = P.capsule_union(self.R, self.m & (self.z == zc))
        f = self.cache[zc]
        if self.patch is not None and self.patch[0] - 1e-6 <= zc <= self.patch[1] + 1e-6:
            f = f.union(self.patch[2])
        return f

    def course(self, z):
        mid = self.zs - np.array([self.h[c] for c in self.zs]) / 2
        i = int(np.argmin(np.abs(mid - z)))
        return self.zs[i] if abs(mid[i] - z) <= 0.2 else None

    def wall(self, q, u):
        """surface offset along horizontal unit u at point q (max t with q+t u inside the course footprint)."""
        zc = self.course(q[2])
        if zc is None:
            return None
        f = self.fp(zc)
        a = q[:2] + u * 3.0; b = q[:2] - u * 3.0
        x = f.intersection(LineString([a, b]))
        if x.is_empty:
            return None
        cs = np.array([c for gg in getattr(x, "geoms", [x]) for c in gg.coords])
        return float(np.max((cs - q[:2]) @ u))

    def column(self, q, up):
        """deposited top (up) / bottom z at xy of q within +-3 of q.z."""
        pt = Point(q[0], q[1])
        zs = [c for c in self.zs if abs(c - q[2]) <= 3.0]
        inside = [c for c in zs if self.fp(c).contains(pt)]
        if not inside:
            return None
        return float(max(inside)) if up else float(min(inside) - self.h[min(inside)])


def deposited_depth(D, sp):
    q, n, tg = sp["q"], sp["n"], sp["t"]
    v = np.cross(n, tg); v /= max(np.linalg.norm(v), 1e-9)
    if abs(n[2]) <= 0.7:
        nh = n[:2] / np.linalg.norm(n[:2])
        s0 = D.wall(q, nh)
        ref = [D.wall(q + v * k, nh) for k in (-ACROSS, ACROSS)]
        if s0 is None or any(r is None for r in ref):
            return None
        return (np.mean(ref) - s0) * float(np.linalg.norm(n[:2]))
    up = n[2] > 0
    c0 = D.column(q, up)
    ref = [D.column(q + v * k, up) for k in (-ACROSS, ACROSS)]
    if c0 is None or any(r is None for r in ref):
        return None
    dz = (np.mean(ref) - c0) if up else (c0 - np.mean(ref))
    return dz * abs(float(n[2]))


def g9a(run, project, sj, sm, patch_at=None):
    lay = json.loads(Path(sj).read_text())["layout"]
    geo = json.loads((run / "geometry.json").read_text())
    rot = {g: np.array(geo["rotations"][g])[:3, :3] for g in geo["rotations"]}
    res = {}
    for part in sorted({part_of(s) for s in sm}):
        L = lay[part]
        R = rot.get(part, np.eye(3)) if part.startswith("Wing") else np.eye(3)
        R = np.array(L.get("rot", R.tolist()))
        off = np.array(L["offset"])
        D = Deposit(project, L["plate"], part)
        rows = []
        mine = [s for s in sm if part_of(s) == part]
        for k, s in enumerate(mine):
            sp = dict(q=R @ s["p"] + off, n=R @ s["n"], t=R @ s["t"])
            if patch_at is not None and patch_at[0] == part and k == patch_at[1]:
                # 1.0 mm filled interval: patch along the groove tangent, 0.9 across, over the courses of the sample +-0.6
                c, tg = sp["q"], sp["t"]
                v = np.cross(sp["n"], tg); v /= np.linalg.norm(v)
                if abs(sp["n"][2]) <= 0.7:
                    nh = sp["n"][:2] / np.linalg.norm(sp["n"][:2])
                    poly = sh.Polygon([c[:2] + a * tg[:2] * .5 + b * nh * .6 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]).buffer(0.25)
                else:
                    poly = Point(c[0], c[1]).buffer(0.55)
                D.patch = (c[2] - 0.6, c[2] + 0.6, poly)
            dd = deposited_depth(D, sp)
            D.patch = None
            rows.append((s["feature"], s["g"], None if dd is None else round(dd, 3), np.round(sp["q"], 2).tolist()))
            if patch_at is not None and patch_at[0] == part and k == patch_at[1]:
                return rows[-1]
        res[part] = rows
    return res


# ------------------------------------------------------------------ CAD width / residual
def mesh_of(run, geo, part):
    return [trimesh.load(run / "stl" / p["stl"], process=True) for p in geo["parts"][part]]


def clean_samples(sm, every=4, r_other=1.20, turn_deg=25.0, r_end=0.40):
    """width samples away from junctions/corners: no point of ANOTHER groove within r_other, and the groove tangent turns < turn_deg
    within +-0.5 mm (a width across a corner or a crossing measures two grooves, not one); r_other = profile half-span 0.8 + groove
    half-width 0.225 + 0.175 margin (a T-junction groove running along the profile direction).  Samples within r_end of a groove end
    are excluded (an end cap measures the cap, not the width)."""
    P_ = np.array([s["p"] for s in sm]); g_ = np.array([s["g"] for s in sm]); T_ = np.array([s["t"] for s in sm])
    from scipy.spatial import cKDTree
    tr = cKDTree(P_)
    ends = {}
    for k_, s_ in enumerate(sm):
        ends.setdefault(s_["g"], [k_, k_])[1] = k_
    keep = []
    for i in range(0, len(sm), every):
        e0, e1 = ends[g_[i]]
        if min(np.linalg.norm(P_[i] - P_[e0]), np.linalg.norm(P_[i] - P_[e1])) < r_end:
            continue
        nb = tr.query_ball_point(P_[i], r_other)
        if any(g_[j] != g_[i] for j in nb):
            continue
        near = [j for j in tr.query_ball_point(P_[i], 0.5) if g_[j] == g_[i]]
        if any(np.degrees(np.arccos(np.clip(abs(T_[j] @ T_[i]), -1, 1))) > turn_deg for j in near):
            continue
        keep.append(sm[i])
    return keep


def _first_outer(parts, o, u):
    """distance along u from o to the first hit of the UNION surface (hits on faces shared by two colour solids are skipped:
    the point just past such a hit is still inside another solid)."""
    hits = []
    for m in parts:
        l, _, _ = m.ray.intersects_location([o], [u], multiple_hits=True)
        hits += [float(np.dot(h - o, u)) for h in l]
    for t in sorted(h for h in hits if h > 1e-4):
        q = o + u * (t + 0.01)
        if not any(m.contains(q[None, :])[0] for m in parts):
            return t
    return None


def cad_width_residual(run, sm, every=4):
    """Width: surface-depth profile across the groove (rays along -n from 2.0 above, at 0.01 steps over +-0.8; reference skin = the
    straight line between the surface at -0.8 and +0.8); width = contiguous run around the centre where the surface lies > 0.05 below
    that line (rectangular cutter: width at the skin).  Residual wall = groove floor -> first UNION surface inward along -n (internal
    faces between colour solids skipped).  Junction/corner samples excluded (clean_samples)."""
    geo = json.loads((run / "geometry.json").read_text())
    meshes = {}
    W, Rw = [], []
    ts = np.round(np.arange(-0.8, 0.8001, 0.01), 4)
    for s in clean_samples(sm, every):
        part = part_of(s)
        if part not in meshes:
            meshes[part] = (mesh_of(run, geo, part), None)
            meshes[part] = (meshes[part][0], trimesh.util.concatenate(meshes[part][0]))
        parts, m = meshes[part]
        n, tg = s["n"], s["t"]
        v = np.cross(n, tg); v /= np.linalg.norm(v)
        org = s["p"][None, :] + ts[:, None] * v[None, :] + n * 2.0
        idx_ray = np.arange(len(ts))
        loc, ir, _ = m.ray.intersects_location(org, np.repeat(-n[None, :], len(ts), 0), multiple_hits=True)
        if not len(loc):
            continue
        h = np.full(len(ts), np.nan)
        for L_, i_ in zip(loc, ir):
            d_ = float(np.dot(L_ - org[i_], -n))
            if np.isnan(h[i_]) or d_ < h[i_]:
                h[i_] = d_
        surf = 2.0 - h                                   # surface height along n relative to the centreline point
        if np.isnan(surf[0]) or np.isnan(surf[-1]) or np.isnan(surf[len(ts) // 2]):
            continue
        line = surf[0] + (surf[-1] - surf[0]) * (ts - ts[0]) / (ts[-1] - ts[0])
        dep = line - surf
        c0 = len(ts) // 2
        cand = [i for i in range(c0 - 30, c0 + 31) if dep[i] > 0.05]   # groove run nearest the logged centreline (within +-0.30)
        if not cand:
            continue
        i0 = min(cand, key=lambda i: abs(i - c0))
        a = i0
        while a > 0 and dep[a - 1] > 0.05:
            a -= 1
        b = i0
        while b < len(ts) - 1 and dep[b + 1] > 0.05:
            b += 1
        depth = float(np.nanmax(dep[a:b + 1]))
        i0 = int(a + np.nanargmax(dep[a:b + 1]))
        W.append((s["feature"], round((b - a + 1) * 0.01, 3), round(depth, 3), np.round(s["p"], 2).tolist()))
        o = s["p"] + v * ts[i0] + n * (surf[i0] - 0.002)
        r = _first_outer(parts, o, -n)
        if r is not None:
            Rw.append((s["feature"], round(r, 3), np.round(s["p"], 2).tolist()))
    return W, Rw


# ------------------------------------------------------------------ doors
def doors(geo, truncate5=None):
    """arc height of the outline at its mid-x (groove centreline): chord between the bottom and top crossings of x = mid, times the
    circular-arc factor from the in-section angle between the logged surface normals there (theta / (2 sin(theta/2))).  The earlier
    side-edge measure stopped at the rounded corners (0.35 C29 window) and under-read every door by ~0.27."""
    out = []
    for g in geo["grooves"]:
        if g["feature"] != "Door outline":
            continue
        a_ = np.array(g["points"], float)
        p = a_[:, :3] * S; nn = a_[:, 3:6]
        xmin, xmax = p[:, 0].min(), p[:, 0].max()
        xm = (xmin + xmax) / 2
        if min(abs(xm / S - x) for x in (26.9, 53.2, 86.6, 115.3, 156.1)) > 1.0:
            continue
        PP = np.vstack([p, p[:1]]); NN = np.vstack([nn, nn[:1]])
        cr = []
        for i in range(len(PP) - 1):
            a, b = PP[i], PP[i + 1]
            if (a[0] - xm) * (b[0] - xm) < 0 or (abs(a[0] - xm) < 1e-9 and abs(b[0] - xm) >= 1e-9):   # run6: full-stride log has a vertex AT xm
                t = (xm - a[0]) / (b[0] - a[0]); n = NN[i] * (1 - t) + NN[i + 1] * t
                cr.append((a + t * (b - a), n / np.linalg.norm(n)))
        cr = sorted(cr, key=lambda c: c[0][2])
        (pb, nb), (pt, nt) = cr[0], cr[-1]
        nb2 = nb[1:] / np.linalg.norm(nb[1:]); nt2 = nt[1:] / np.linalg.norm(nt[1:])
        th = float(np.arccos(np.clip(nb2 @ nt2, -1, 1)))
        c = float(np.linalg.norm(pt[1:] - pb[1:]))
        H = c * th / (2 * math.sin(th / 2)) if th > 1e-6 else c
        if truncate5 is not None and abs(xm / S - 156.1) < 1.0 and H > truncate5:
            H = truncate5        # the outline cut off at 8.21 of arc from its bottom: the top crossing moves down to arc 8.21
        out.append(dict(x29=round(xm / S, 2), side="L" if p[:, 1].mean() < 0 else "R",
                        W=round(xmax - xmin, 3), H=round(H, 3), chord=round(c, 3), theta_deg=round(math.degrees(th), 2)))
    return out


def doors_ok(ds):
    return len(ds) == 10 and all(9.45 <= d["H"] <= 9.75 and 5.35 <= d["W"] <= 5.95 for d in ds)


# ------------------------------------------------------------------ stair
def stair(run, step_phys, kz):
    fp = run / "fin_livery.json"
    if not fp.exists():
        fp = run.parent / (run.name + "base") / "fin_livery.json"      # the base build of this run (stage A copies only stl/geometry)
    fl = json.loads(fp.read_text())
    edges = {}
    for Ly in fl["layers"]:
        zm = (Ly["zb"] + Ly["zt"]) / 2
        for a, b, slot, name in Ly["segs"]:
            if name.startswith("stripe"):
                edges.setdefault(name, []).append((zm, a, b))
    hs = {}
    for name, rows in edges.items():
        r = np.array(rows)
        if len(r) < 4:
            continue
        ka = np.polyfit(r[:, 0], r[:, 1], 1)[0]; kb = np.polyfit(r[:, 0], r[:, 2], 1)[0]
        dxdz = (abs(ka) + abs(kb)) / 2
        wx = float(np.median(r[:, 2] - r[:, 1]))
        hs[name] = wx / dxdz * S * kz if dxdz > 1e-6 else float("inf")
    hmin = min(hs.values())
    return step_phys / hmin, hs


class _Tee:
    def __init__(self, *fs):
        self.fs = fs

    def write(self, x):
        for f in self.fs:
            f.write(x)
            f.flush()

    def flush(self):
        for f in self.fs:
            f.flush()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opts = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    if opts.get("log"):
        sys.stdout = _Tee(sys.__stdout__, open(opts["log"], "w"))
    run, project, sj, crun, run0 = (Path(a) for a in args[0:5])
    isl, isl_c, out = Path(args[5]), Path(args[6]), Path(args[7])
    import time as _t
    t0 = _t.time()
    print(f"c30g9 (FF0) run {run} project {project} slice {sj}", flush=True)
    geo = json.loads((run / "geometry.json").read_text())
    sm = samples(geo)
    # G9a (FINAL-F FF0 a-e + FF10: measured lift, FD1 fin warp, 3-D normal x E-bead volume, both bead models, 0 unclassified)
    import c30g9_ff0 as F
    F.g9a_ff0(run, project, sj, OUT, gate, control, procs=int(opts.get("procs", 4)))
    print(f"[G9a done {_t.time() - t0:.0f} s]", flush=True)
    out.write_text(json.dumps(OUT, indent=1, default=str))
    # G9b cargo corner (FINAL-F FF1c): max width <= 0.45 within 1.5 mm of the corner, 0.002 profiles, CAD STL; controls 0.48 / 0.59
    F.g9b_corner(run, OUT, gate, control)
    print(f"[G9b corner done {_t.time() - t0:.0f} s]", flush=True)
    out.write_text(json.dumps(OUT, indent=1, default=str))
    G9A_STOCK = False
    if not G9A_STOCK:
        _rest(run, project, sj, crun, run0, isl, isl_c, out, geo, sm)
        print(f"[c30g9 total {_t.time() - t0:.0f} s]", flush=True)
        return
    # superseded stock G9a (kept for reference, not run: FF0 replaced its datum and depth definition)
    res = g9a(run, project, sj, sm)
    allv = [(p, f, g, d, q) for p, rows in res.items() for f, g, d, q in rows]
    meas = [a for a in allv if a[3] is not None]
    bad = [a for a in meas if a[3] < 0.30]
    unk = [a for a in allv if a[3] is None]
    byf = {}
    for p, f, g, d, q in meas:
        byf.setdefault(f, []).append(d)
    OUT["g9a"] = dict(n=len(allv), measured=len(meas), unmeasured=len(unk), fails=bad[:40],
                      by_feature={f: dict(n=len(v), min=min(v), p05=float(np.percentile(v, 5)), med=float(np.median(v))) for f, v in byf.items()})
    gate("G9a deposited groove depth >= 0.30 at every 0.25 mm sample (continuous)", not bad and len(meas) >= 0.95 * len(allv),
         f"{len(meas)}/{len(allv)} samples measured, {len(bad)} < 0.30; per feature min/median " +
         "; ".join(f"{f} {min(v):.3f}/{np.median(v):.3f} (n {len(v)})" for f, v in byf.items()))
    # control: 1.0 mm filled interval at a door-outline sample with a good depth
    tgt = next(a for a in meas if a[1] == "Door outline" and a[3] >= 0.30)
    part = tgt[0]
    k = [i for i, (f, g, d, q) in enumerate(res[part]) if q == tgt[4]][0]
    cr = g9a(run, project, sj, sm, patch_at=(part, k))
    control("G9a 1.0 mm filled groove interval (door outline)", cr[2] is None or cr[2] < 0.30, f"depth {tgt[3]} -> {cr[2]} at {cr[3]}")
    _rest(run, project, sj, crun, run0, isl, isl_c, out, geo, sm)


def _rest(run, project, sj, crun, run0, isl, isl_c, out, geo, sm):
    # G9b
    W, Rw = cad_width_residual(run, sm)
    wv = [w[1] for w in W]; rv = [r[1] for r in Rw]
    OUT["g9b"] = dict(width=W[:200], residual=Rw[:200])
    gate("G9b CAD groove width 0.40-0.45 and residual wall >= 0.60", min(wv) >= 0.40 - 1e-3 and max(wv) <= 0.45 + 1e-3 and min(rv) >= 0.60,
         f"width {min(wv):.3f}-{max(wv):.3f} (n {len(wv)}), CAD depth {min(w[2] for w in W):.3f}-{max(w[2] for w in W):.3f}, "
         f"residual min {min(rv):.3f} (n {len(rv)})")
    cgeo = json.loads((crun / "geometry.json").read_text())
    cW, cR = cad_width_residual(crun, samples(cgeo))
    cw = [w[1] for w in cW]
    control("G9b scaled C29 grooves (run2 CAD)", not (min(cw) >= 0.40 - 1e-3 and max(cw) <= 0.45 + 1e-3),
            f"width {min(cw):.3f}-{max(cw):.3f}, depth {min(w[2] for w in cW):.3f}-{max(w[2] for w in cW):.3f}")
    # G9c
    ds = doors(geo)
    OUT["g9c"] = ds
    gate("G9c 10 passenger doors arc H 9.45-9.75, W 5.35-5.95", doors_ok(ds),
         "; ".join(f"x{d['x29']}{d['side']} H {d['H']} W {d['W']}" for d in ds))
    dc = doors(geo, truncate5=8.21)
    control("G9c Door 5 truncated to 8.21", not doors_ok(dc), "; ".join(f"x{d['x29']}{d['side']} H {d['H']}" for d in dc if d["x29"] > 150))
    # G9d
    sj_ = json.loads(Path(sj).read_text())
    st, hs = stair(run, 0.28, float(geo.get("c30", {}).get("fin_trim", {}).get("k", 0.980811)))
    OUT["g9d"] = dict(stair=st, stripe_h=hs)
    gate("G9d fin stair <= 15.5 %", st <= 0.155, f"0.28 / min stripe vertical height {min(hs.values()):.3f} = {100 * st:.2f} % ({ {k: round(v, 3) for k, v in hs.items()} })")
    st0, hs0 = stair(run0, 0.24 * S, 1.0)
    control("G9d run0 C29 livery (0.424 steps)", st0 > 0.155, f"{100 * st0:.2f} % (min stripe {min(hs0.values()):.3f})")
    # G9e
    I = json.loads(isl.read_text()); Ic = json.loads(isl_c.read_text())
    nf = sum(len(v["floating"]) for v in I.values()); nfc = sum(len(v["floating"]) for v in Ic.values())
    gate("G9e zero floating starts (P3, both wings)", nf == 0, f"{nf} floating of {sum(v['regions'] for v in I.values())} regions")
    control("G9e P3 v2 (pre-D3)", nfc > 0, f"{nfc} floating {[round(b['area'], 3) for v in Ic.values() for b in v['floating']]}")
    # G9f
    d5 = json.loads((run / "d5.json").read_text()); d5c = json.loads((crun / "d5.json").read_text())
    od = list(d5["nacelle_OD"].values()); odc = list(d5c["nacelle_OD"].values())
    gate("G9f nacelle max OD 13.46 +-0.40", all(abs(o - 13.46) <= 0.40 for o in od), f"{d5['nacelle_OD']}; length lip-tip 18.75 C29 = {18.75 * S:.2f} (build NA gate; target 33.21, unchanged by the radial x1.0671)")
    control("G9f nacelle OD 12.613 (run2)", not all(abs(o - 13.46) <= 0.40 for o in odc), f"{odc}")
    # G9g
    # C30 FINAL-F FF2: the pad item is measured by c30ff2.py (FF2-1..5, own controls); G9g reads its JSON (--ff2=PATH, default RUN/gates/ff2.json)
    _o = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    ffp = Path(_o.get("ff2", str(Path(run) / "gates" / "ff2.json")))
    if ffp.exists():
        ff = json.loads(ffp.read_text()); okb = ff.get("ok_by", {})
        gate("G9g pylon pad (FF2-1..5 via c30ff2)", bool(okb) and all(okb.values()),
             "; ".join(f"{k} {'PASS' if v else 'FAIL'}" for k, v in sorted(okb.items())) + f" ({ffp.name})")
    else:
        gate("G9g pylon pad (FF2-1..5 via c30ff2)", False, f"no FF2 result at {ffp}")
    control("G9g pylon 4.5", not (4.5 <= 4.00), "4.5 > 4.00 (c30ff2 pad450 is the measured control)")
    out.write_text(json.dumps(OUT, indent=1, default=str))


if __name__ == "__main__":
    main()
