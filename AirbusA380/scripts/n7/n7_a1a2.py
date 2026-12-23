"""N7 A1 ATTITUDE and A2 DAYLIGHT CAD gates (ruling R2 / R6, as amended by A2: stand pitch 5.0, BLG trim 10.0).

usage: n7_a1a2.py UNITS_PARTS_DIR [--d8 R/stand/d8.json] [--out R/a1a2]
UNITS_PARTS_DIR holds <unit>-<set>.npz plus -charcoal / -white splits (body frame, x K) and ../units.json.
Axle centres are measured from the geometry: volume centroid of every tyre body, paired per axle (merged N6 meshes:
lowest tyre point + R per axle cluster). World = M @ body, D5 = Ry(-10.00) about the socket-shoulder centre @ D15.
Exit 0 only if every gate passes and every negative control fails.
"""
import sys, json, argparse, time
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
import manifold3d as md

HERE = Path(__file__).resolve().parent
R7 = HERE.parents[1]
ROOT = R7.parents[1]
AIR = ROOT/"n5/gear/g9s/air"
NDOORS = ROOT/"n5/gear/g9s/parts/N-doors.npz"
FB4 = ROOT/"n6/k16/fb4/parts"
N6NOSE = ROOT/"n5/gear/g9s/parts/N-wheels.npz"

PITCH, PTOL = 5.0, 0.05
WORLD, WTOL = dict(W=14.0, B=5.0), 0.5
TRIM, TTOL = dict(W=19.0, B=10.0), 0.3
PZ, PZTOL = dict(N=0.69, W=1.15, B=0.60), 0.10
EXT, EXTOL = dict(N=1.85, W=1.65, B=2.20), 0.10
STATZ = dict(N=2.54, W=2.80, B=2.80)
RAKE, RTOL = dict(N=-8.5, W=1.0, B=2.7), 0.5
STAG, STOL = 0.55, 0.10
REFX, XTOL = dict(N=dict(axles=[19.45]), W=dict(pivot=134.30, axles=[131.08, 137.52]),
                  B=dict(pivot=147.40, axles=[140.81, 147.40, 154.00])), 0.30
DAY_B, DAY_WN, U2U = dict(stand=2.00, table=1.50), 1.00, 0.50
RT = dict(N=2.54, W=2.80, B=2.80)
NAX = dict(N=1, W=2, B=3)
LOG, FAILS, BAD = [], [], []


def say(s):
    print(s, flush=True); LOG.append(s)


def progress(msg):
    with open(R7/"progress.log", "a") as fh:
        fh.write("a1 %s %s\n" % (time.strftime("%H:%M"), msg))


def gate(name, ok, text):
    say("GATE %s %s: %s" % (name, "PASS" if ok else "FAIL", text))
    if not ok:
        FAILS.append(name)


def control(name, failed, text):
    say("%s %s: %s" % ("NEGATIVE CONTROL OK" if failed else "CONTROL PASSED (BAD)", name, text))
    if not failed:
        BAD.append(name)


def mani(v, f):
    return md.Manifold(md.Mesh64(np.ascontiguousarray(v, float), np.ascontiguousarray(f, "u8")))


def sub(v, f):
    u, inv = np.unique(f.ravel(), return_inverse=True)
    return v[u], inv.reshape(-1, 3)


def comps(v, f):
    _, inv = np.unique(np.round(v, 6), axis=0, return_inverse=True); inv = inv.ravel(); f2 = inv[f]
    n = inv.max()+1; e = np.r_[f2[:, [0, 1]], f2[:, [1, 2]]]
    g = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    k, lab = connected_components(g, directed=False); fl = lab[f2[:, 0]]
    return [sub(v, f[fl == i]) for i in range(k) if (fl == i).any()]


def vcentroid(v, f):
    t = v[f]; vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2]))/6
    return (vol[:, None]*t.sum(1)/4).sum(0)/vol.sum()


def npz(p):
    z = np.load(p); return np.asarray(z["v"], float), np.asarray(z["f"], np.int64)


def roty_about(deg, p):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    Rm = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]); T = np.eye(4); T[:3, :3] = Rm; T[:3, 3] = p-Rm@p
    return T


def pitch_of(M):
    return float(np.degrees(np.arctan2(-M[2, 0], M[0, 0])))


# ---------------------------------------------------------------- units
def load_unit(pdir, name, meta):
    v, f = npz(pdir/("%s.npz" % name))
    cv, cf = npz(pdir/("%s-charcoal.npz" % name))
    wv, wf = npz(pdir/("%s-white.npz" % name))
    kind = name[0]; hand = name[1] if kind in "WB" else "C"
    return dict(name=name, kind=kind, hand=hand, full=(v, f), tyres=comps(cv, cf), white=(wv, wf),
                meta=meta.get(name), merged=False, src=str(pdir/("%s.npz" % name)))


def load_merged(path, name, kind, hand):
    v, f = npz(path)
    return dict(name=name, kind=kind, hand=hand, full=(v, f), tyres=None, white=None, meta=None, merged=True, src=str(path))


def bottoms(v, n, rt):
    """axle centres of a merged mesh: x clusters, lowest point + R (round tyre: lowest point lies below the centre)."""
    if n == 1:
        return None
    x = v[:, 0]; c = np.linspace(x.min()+rt, x.max()-rt, n)
    for _ in range(30):
        lab = np.abs(x[:, None]-c[None]).argmin(1); c = np.array([x[lab == i].mean() for i in range(n)])
    out = []
    for i in range(n):
        w = v[lab == i]; p = w[w[:, 2].argmin()]; out.append([p[0], (w[:, 1].min()+w[:, 1].max())/2, p[2]+rt])
    return np.array(out)


def axles_of(U):
    if U["merged"]:
        v, f = U["full"]
        if NAX[U["kind"]] == 1:
            return vcentroid(v, f)[None]
        return bottoms(v, NAX[U["kind"]], RT[U["kind"]])
    cs = sorted((vcentroid(v, f) for v, f in U["tyres"]), key=lambda c: c[0]); groups = []
    for c in cs:
        for g in groups:
            if abs(g[0][0]-c[0]) < .5 and abs(g[0][2]-c[2]) < .5:
                g.append(c); break
        else:
            groups.append([c])
    return np.array([np.mean(g, 0) for g in groups])


def pivot_of(kind, ax):
    if kind == "N" or len(ax) == 1:
        return ax[0]
    return ax.mean(0) if len(ax) == 2 else ax[1]


def front_low(ax, M=None):
    w = ax if M is None else (M[:3, :3]@ax.T).T+M[:3, 3]
    f, a = w[0], w[-1]
    ext = float(np.degrees(np.arctan2(a[2]-f[2], abs(a[0]-f[0]))))
    lsq = float(np.degrees(np.arctan(np.polyfit(w[:, 0], w[:, 2], 1)[0]))) if len(w) >= 2 else None
    return ext, lsq


def rotate_bogie(U, dtrim):
    """control helper: rotate the tyre bodies of a main unit about its pivot (axis +Y) so the trim changes by dtrim."""
    ax = axles_of(U); P = pivot_of(U["kind"], ax); a = np.radians(dtrim); c, s = np.cos(a), np.sin(a)
    out = []
    for v, f in U["tyres"]:
        d = v-P; w = v.copy(); w[:, 0] = P[0]+c*d[:, 0]-s*d[:, 2]; w[:, 2] = P[2]+s*d[:, 0]+c*d[:, 2]; out.append((w, f))
    V = dict(U); V["tyres"] = out; return V


# ---------------------------------------------------------------- A1
def a1_eval(scene, M, label, verbose=False):
    rows = []

    def row(name, val, tgt, tol, unit="deg"):
        ok = None if val is None else abs(val-tgt) <= tol+1e-9
        rows.append(dict(row=name, value=None if val is None else round(val, 4), target=tgt, tol=tol, ok=ok))

    row("pitch", pitch_of(M), PITCH, PTOL)
    piv = {}
    for nm, U in scene.items():
        k = U["kind"]; ax = axles_of(U); P = pivot_of(k, ax); piv[nm] = P
        U["_ax"] = ax
        if k in "WB":
            wext, wlsq = front_low(ax, M); bext, blsq = front_low(ax)
            row("%s world front-low" % nm, wext, WORLD[k], WTOL)
            row("%s body trim" % nm, bext, TRIM[k], TTOL)
            U["_ang"] = dict(world=wext, world_lsq=wlsq, body=bext, body_lsq=blsq)
        row("%s pivot z%s" % (nm, " (NLG axle z)" if k == "N" else ""), float(P[2]), PZ[k], PZTOL, "mm")
        m = U["meta"]
        if m is not None and "top" in m:
            top = np.asarray(m["top"], float)
            row("%s rake (shoulder centre -> pivot)" % nm, float(np.degrees(np.arctan2(P[0]-top[0], top[2]-P[2]))), RAKE[k], RTOL)
        else:
            row("%s rake (shoulder centre -> pivot)" % nm, None, RAKE[k], RTOL)
        if m is not None and U.get("_tmeta") is not None:
            ext = (m["exposed"]-U["_tmeta"]["exposed"])*np.cos(np.radians(m["rake_axis"]))
            row("%s extension (piston stroke x cos rake)" % nm, float(ext), EXT[k], EXTOL, "mm")
        else:
            row("%s extension (piston stroke x cos rake)" % nm, None, EXT[k], EXTOL, "mm")
    for h in "RL":
        if "W%s" % h in piv and "B%s" % h in piv:
            row("stagger W%s-B%s pivot z" % (h, h), float(piv["W%s" % h][2]-piv["B%s" % h][2]), STAG, STOL, "mm")
    nbad = sum(1 for r in rows if r["ok"] is False); nna = sum(1 for r in rows if r["ok"] is None)
    if verbose:
        for r in rows:
            say("  A1 %-42s %s  (target %.2f +- %.2f) %s" % (r["row"], "n/a" if r["value"] is None else "%.3f" % r["value"],
                r["target"], r["tol"], "ok" if r["ok"] else ("n/a" if r["ok"] is None else "FAIL")))
    return rows, nbad, nna, piv


def a1_report(scene, piv):
    out = []
    for nm, U in scene.items():
        k = U["kind"]; ax = U["_ax"]; ref = REFX[k]
        if "pivot" in ref:
            out.append("%s pivot x %.3f vs ref %.2f (residual %+.3f%s)" % (nm, piv[nm][0], ref["pivot"], piv[nm][0]-ref["pivot"],
                       "" if abs(piv[nm][0]-ref["pivot"]) <= XTOL else ", outside +-0.30: reported per R2 (pivot z and trim win)"))
        for a, r in zip(ax, ref["axles"]):
            out.append("%s axle x %.3f vs ref %.2f (residual %+.3f%s)" % (nm, a[0], r, a[0]-r,
                       "" if abs(a[0]-r) <= XTOL else ", outside +-0.30: reported per R2"))
    return out


def summary(rows):
    return "; ".join("%s %s" % (r["row"], "%.2f" % r["value"]) for r in rows if r["ok"] is False)


# ---------------------------------------------------------------- A2
class Air:
    def __init__(self):
        self.parts = {}
        for p in sorted(AIR.glob("*.npz")):
            v, f = npz(p); t = v[f]
            self.parts[p.stem] = dict(v=v, f=f, lo=t.min(1), hi=t.max(1), m=None)

    def tris(self, lo, hi):
        out = []
        for d in self.parts.values():
            s = np.all(d["hi"][:, :2] >= lo[:2], 1) & np.all(d["lo"][:, :2] <= hi[:2], 1) & (d["hi"][:, 2] >= lo[2])
            if s.any():
                out.append(d["v"][d["f"][s]])
        return np.concatenate(out) if out else np.zeros((0, 3, 3))

    def manifold(self, name):
        d = self.parts[name]
        if d["m"] is None:
            d["m"] = mani(d["v"], d["f"])
            if d["m"].is_empty():
                say("INFO airframe part %s is not a valid manifold (%s): skipped in min-gap rows" % (name, d["m"].status()))
        return d["m"]

    def near(self, lo, hi, pad=3.):
        for n, d in self.parts.items():
            blo, bhi = d["v"].min(0), d["v"].max(0)
            if np.all(bhi >= lo-pad) and np.all(blo <= hi+pad):
                yield n


def z_above(P, T, chunk=256):
    """first airframe surface directly above each point (+Z): min (z_surface - z_point) >= 0, inf if none."""
    if len(T) == 0:
        return np.full(len(P), np.inf)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; v0 = b[:, :2]-a[:, :2]; v1 = c[:, :2]-a[:, :2]
    den = v0[:, 0]*v1[:, 1]-v1[:, 0]*v0[:, 1]; okd = np.abs(den) > 1e-14; den = np.where(okd, den, 1.)
    out = np.empty(len(P))
    for i in range(0, len(P), chunk):
        p = P[i:i+chunk]; d = p[:, None, :2]-a[None, :, :2]
        u = (d[..., 0]*v1[:, 1]-v1[:, 0]*d[..., 1])/den; w = (v0[:, 0]*d[..., 1]-d[..., 0]*v0[:, 1])/den
        ins = (u >= -1e-9) & (w >= -1e-9) & (u+w <= 1+1e-9) & okd
        z = a[:, 2]+u*(b[:, 2]-a[:, 2])+w*(c[:, 2]-a[:, 2]); dz = z-p[:, None, 2]
        dz[~ins | (dz < -1e-9)] = np.inf; out[i:i+chunk] = dz.min(1)
    return out


def tyre_tops(U):
    """per tyre: upper-surface points (z > tyre centre + 1.0)."""
    if not U["merged"]:
        res = []
        for v, f in U["tyres"]:
            c = vcentroid(v, f); res.append(v[v[:, 2] > c[2]+1.0])
        return res
    v, _ = U["full"]; ax = axles_of(U); rt = RT[U["kind"]]
    dxz = np.min(np.hypot(v[:, None, 0]-ax[None, :, 0], v[:, None, 2]-ax[None, :, 2]), 1)
    k = np.argmin(np.hypot(v[:, None, 0]-ax[None, :, 0], v[:, None, 2]-ax[None, :, 2]), 1)
    sel = (dxz >= rt-0.6) & (v[:, 2] > ax[k, 2]+1.0)
    return [v[sel & (k == i)] for i in range(len(ax))]


def door_of(U):
    """WLG leg door (convex plate): white vertices inside the units.json door polygon (x, z) and outboard of the
    cylinder (|y| > |y_leg| + 0.88), hulled with their copy 0.80 inboard (the ruled 0.80 plate)."""
    m = U["meta"]
    if U["merged"] or m is None or "door" not in m:
        return None, None
    import shapely
    poly = shapely.Polygon(np.asarray(m["door"], float)).buffer(0.05); wv, _ = U["white"]; yl = abs(m["P"][1]); sg = np.sign(m["P"][1])
    sel = shapely.contains_xy(poly, wv[:, 0], wv[:, 2]) & (wv[:, 1]*sg > yl+0.88)
    pts = wv[sel]
    if len(pts) < 4:
        return None, None
    th = pts[:, 1]*sg; outer = pts[th > th.max()-0.02]
    inner = outer.copy(); inner[:, 1] -= sg*0.80
    allp = np.r_[outer, inner]
    return md.Manifold.hull_points(allp), allp


def a2_eval(sets, air, ndoors, label, door_move=None, verbose=False):
    """door_move: {(set, unit): (dx, dy, dz)} real translation of that unit's door mesh (A4 controls). Row names are
    stable ids (no perturbation annotation). A moved door / moved tyres (U['_extra']) are unioned into the unit body
    for the unit-to-unit rows."""
    rows = []

    def row(name, val, lim):
        ok = val >= lim-1e-9
        rows.append(dict(row=name, value=round(float(val), 4), min=lim, ok=bool(ok)))
        if verbose:
            say("  A2 %-58s %.3f (>= %.2f) %s" % (name, val, lim, "ok" if ok else "FAIL"))

    nd = mani(*ndoors)
    for st, scene in sets.items():
        ms, moved_door = {}, {}
        for nm, U in scene.items():
            k = U["kind"]
            if k == "B":
                for i, P in enumerate(tyre_tops(U)):
                    lo, hi = P.min(0)-[.5, .5, 0], P.max(0)+[.5, .5, 0]
                    dz = z_above(P, air.tris(lo, hi)); val = float(dz.min()) if len(dz) else np.inf
                    row("%s %s tyre %d top to skin above (Z)" % (st, nm, i), val, DAY_B[st])
            tv = U["tyres"]
            tm = mani(*U["full"]) if U["merged"] else mani(*_cat(tv))
            if k == "B" and not U["merged"]:
                lo, hi = _bbox(U); g3 = 9.
                for an in air.near(lo, hi):
                    am = air.manifold(an)
                    if not am.is_empty():
                        g3 = min(g3, tm.min_gap(am, 3.))
                row("%s %s tyres 3D min gap to airframe (no interference; report)" % (st, nm), min(g3, 3.), 0.0)
            if k == "W":
                lo, hi = _bbox(U)
                best, who = 9., "-"
                for an in air.near(lo, hi):
                    am = air.manifold(an)
                    if am.is_empty():
                        continue
                    g = tm.min_gap(am, 3.)
                    if g < best:
                        best, who = g, an
                row("%s %s tyres to wing/flap/fairing (%s)" % (st, nm, who if who != "-" else "none within 3.0: >= 3.0"), min(best, 3.), DAY_WN)
                dm, _ = door_of(U)
                if dm is not None:
                    mv = (door_move or {}).get((st, nm))
                    if mv is not None:
                        dm = dm.translate(tuple(float(q) for q in mv)); moved_door[nm] = dm
                    row("%s %s tyres to own leg door" % (st, nm), min(tm.min_gap(dm, 5.), 5.), DAY_WN)
                else:
                    row("%s %s tyres to own leg door (door not found)" % (st, nm), -1., DAY_WN)
            if k == "N":
                row("%s %s tyres to nose-bay doors" % (st, nm), min(tm.min_gap(nd, 5.), 5.), DAY_WN)
            ms[nm] = mani(*U["full"])
            if U.get("_extra") is not None:
                ms[nm] = ms[nm]+U["_extra"]
            if nm in moved_door:
                ms[nm] = ms[nm]+moved_door[nm]
        names = list(ms)
        for i in range(len(names)):
            for j in range(i+1, len(names)):
                row("%s unit %s to unit %s" % (st, names[i], names[j]), min(ms[names[i]].min_gap(ms[names[j]], 2.), 2.), U2U)
    nbad = sum(1 for r in rows if not r["ok"])
    return rows, nbad


def _cat(parts):
    vs, fs, o = [], [], 0
    for v, f in parts:
        vs.append(v); fs.append(f+o); o += len(v)
    return np.concatenate(vs), np.concatenate(fs)


def _bbox(U):
    v = np.concatenate([v for v, _ in U["tyres"]]) if not U["merged"] else U["full"][0]
    return v.min(0), v.max(0)


def _aft_ids(U):
    ax = axles_of(U); xa = ax[-1, 0]
    return [i for i, (v, f) in enumerate(U["tyres"]) if abs(vcentroid(v, f)[0]-xa) < .5]


def raise_aft(U, dz):
    """A4 (b): real linear raise of the aft-axle tyre bodies by dz (+Z body frame). The daylight and 3D rows re-run on
    the moved tyres; the unit-to-unit rows use the as-built body unioned with the moved tyres (superset)."""
    ax = axles_of(U); xa = ax[-1, 0]; out, mv = [], []
    for v, f in U["tyres"]:
        c = vcentroid(v, f); w = v.copy()
        if abs(c[0]-xa) < .5:
            w[:, 2] += dz; mv.append((w, f))
        out.append((w, f))
    V = dict(U); V["tyres"] = out; V["full"] = U["full"]
    V["_extra"] = mani(*_cat(mv)) if mv else None
    return V


def door_tyre_closest(U, dm):
    """closest-point pair between the (convex) door hull and the unit's tyres: door vertices -> tyre surfaces and tyre
    vertices -> door surface (trimesh exact point-to-mesh); returns (dist, door_pt, tyre_pt, tyre index)."""
    import trimesh
    m = dm.to_mesh(); dv = np.asarray(m.vert_properties, float)[:, :3]; df = np.asarray(m.tri_verts, np.int64)
    D = trimesh.Trimesh(dv, df, process=False); best = (np.inf, None, None, -1)
    for ti, (v, f) in enumerate(U["tyres"]):
        Tm = trimesh.Trimesh(v, f, process=False)
        cp, d, _ = trimesh.proximity.closest_point(Tm, dv); i = int(d.argmin())
        if d[i] < best[0]:
            best = (float(d[i]), dv[i], cp[i], ti)
        near = v[np.linalg.norm(v-dv.mean(0), axis=1) < 12.]
        if len(near):
            cp2, d2, _ = trimesh.proximity.closest_point(D, near); j = int(d2.argmin())
            if d2[j] < best[0]:
                best = (float(d2[j]), cp2[j], near[j], ti)
    return best


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parts"); ap.add_argument("--d8", default=str(R7/"stand/d8.json")); ap.add_argument("--out", default=str(R7/"a1a2"))
    a = ap.parse_args(); pdir = Path(a.parts).resolve(); out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    progress("n7_a1a2 start on %s" % pdir)
    d8 = json.loads(Path(a.d8).read_text()); D15 = np.asarray(d8["D15"]); D8 = np.asarray(d8["D8"]); piv = np.asarray(d8["pivot"])
    D5 = roty_about(-10., piv)@D15
    e8 = float(np.abs(roty_about(-7., piv)@D15-D8).max())
    say("INFO D5 = Ry(-10.00) about the socket-shoulder centre %s @ D15; pitch D15 %.4f, D8 %.4f, D5 %.4f; D8 rebuilt from D15 max|d| %.2e"
        % (np.round(piv, 3).tolist(), pitch_of(D15), pitch_of(D8), pitch_of(D5), e8))
    d5p = R7/"stand/d5.json"; d5x = None
    if d5p.exists():
        try:
            dj = json.loads(d5p.read_text()); M5 = np.asarray(dj.get("D5") or dj.get("M") or dj.get("display"), float)
            d5x = float(np.abs(M5-D5).max())
            gate("D5 cross-check (R/stand/d5.json vs own D5)", d5x <= 1e-6, "max|d| %.2e (<= 1e-6)" % d5x)
            D5 = M5
        except Exception as ex:
            say("INFO R/stand/d5.json present but unreadable (%s): own D5 used" % ex)
    else:
        say("INFO R/stand/d5.json not present: own D5 used")
    meta = json.loads((pdir.parent/"units.json").read_text())
    names = ["N", "WR", "WL", "BR", "BL"]
    stand = {n: load_unit(pdir, "%s-stand" % n, meta) for n in names}
    table = {n: load_unit(pdir, "%s-table" % n, meta) for n in names}
    for n in names:
        stand[n]["_tmeta"] = table[n]["meta"]
    # geometry vs units.json axles
    xd = max(float(np.abs(axles_of(U)-np.asarray(U["meta"]["axles"], float)).max()) for S_ in (stand, table) for U in S_.values())
    say("INFO axle centres from tyre-body centroids vs units.json axles: max|d| %.3f mm (tread flat 0.10 bias)" % xd)

    # ---------------- A1
    say("== A1 ATTITUDE (stand set at D5)")
    rows, nbad, nna, pv = a1_eval(stand, D5, "%s stand @ D5" % pdir.parent.name, verbose=True)
    for r in rows:
        if r["ok"] is not None:
            gate("A1 %s" % r["row"], r["ok"], "%.3f (%.2f +- %.2f)" % (r["value"], r["target"], r["tol"]))
    a1_ok = nbad == 0 and nna == 0
    gate("A1 ATTITUDE", a1_ok, "%d rows, %d fail, %d n/a; world WLG %s BLG %s" % (len(rows), nbad, nna,
         "/".join("%.2f" % stand[h]["_ang"]["world"] for h in ("WR", "WL")), "/".join("%.2f" % stand[h]["_ang"]["world"] for h in ("BR", "BL"))))
    refs = a1_report(stand, pv)
    for s in refs:
        say("  A1 REPORT " + s)
    for h in ("WR", "WL", "BR", "BL"):
        g = stand[h]["_ang"]; say("  A1 REPORT %s world front-low LSQ %.3f, body trim LSQ %.3f" % (h, g["world_lsq"], g["body_lsq"]))
    J = dict(D5=D5.tolist(), D5_pitch=pitch_of(D5), D8_rebuild_err=e8, d5_json_diff=d5x, axle_meta_diff=xd,
             a1=dict(rows=rows, ok=a1_ok, reference=refs,
                     axles={n: stand[n]["_ax"].tolist() for n in names}), a1_controls={}, a2_controls={})
    progress("A1 %s; controls next" % ("PASS" if a1_ok else "FAIL"))

    def a1c(label, scene, M):
        r, nb, nn, _ = a1_eval(scene, M, label)
        control("A1(%s)" % label, nb > 0, "%d/%d rows fail: %s" % (nb, len(r), summary(r)[:400]))
        J["a1_controls"][label] = dict(rows=r, fails=nb)

    n6 = {"N": load_merged(N6NOSE, "N", "N", "C")}
    for h in ("WR", "WL", "BR", "BL"):
        n6[h] = load_merged(FB4/("%s-bogie-T-posed.npz" % h), h, h[0], h[1])
    a1c("a N6 k16 stand scene (fb4 tilted bogies, static nose) at D15", n6, D15)
    sc = dict(stand); [sc.__setitem__(h, rotate_bogie(stand[h], 14.5-stand[h]["_ang"]["body"])) for h in ("WR", "WL", "BR", "BL")]
    for h in ("WR", "WL", "BR", "BL"):
        sc[h]["_tmeta"] = table[h]["meta"]
    a1c("b both mains at a common trim 14.5", sc, D5)
    sc = dict(stand); [sc.__setitem__(h, rotate_bogie(stand[h], -2*stand[h]["_ang"]["body"])) for h in ("WR", "WL", "BR", "BL")]
    a1c("c trim sign reversed", sc, D5)
    sc = dict(stand); sc["N"] = dict(table["N"]); sc["N"]["_tmeta"] = table["N"]["meta"]
    a1c("d static NLG (N-table) in the stand set", sc, D5)
    a1c("e1 stand set at the D15 matrix", stand, D15)
    a1c("e2 stand set at the D8 matrix", stand, D8)
    tb = {n: dict(table[n]) for n in names}
    for n in names:
        tb[n]["_tmeta"] = table[n]["meta"]
    a1c("f table set posed on the stand (D5)", tb, D5)
    progress("A1 controls done; A2 daylight next")

    # ---------------- A2
    say("== A2 DAYLIGHT (stand and table sets, body frame)")
    air = Air(); ndoors = npz(NDOORS)
    rows2, nbad2 = a2_eval(dict(stand=stand, table=table), air, ndoors, pdir.parent.name, verbose=True)
    for r in rows2:
        gate("A2 %s" % r["row"], r["ok"], "%.3f (>= %.2f)" % (r["value"], r["min"]))
    mins = {}
    for r in rows2:
        key = r["row"].split()[0]+(" BLG skin" if "skin" in r["row"] else " WLG air" if "wing/flap" in r["row"] else " WLG door" if "door" in r["row"] and "nose" not in r["row"] else " NLG doors" if "nose-bay" in r["row"] else " unit-unit")
        if "3D min gap" in r["row"]:
            key = r["row"].split()[0]+" BLG 3D (report)"
        mins[key] = min(mins.get(key, 99.), r["value"])
    a2_ok = nbad2 == 0
    gate("A2 DAYLIGHT", a2_ok, "%d rows, %d fail; minima %s" % (len(rows2), nbad2, ", ".join("%s %.3f" % kv for kv in sorted(mins.items()))))
    J["a2"] = dict(rows=rows2, ok=a2_ok, minima=mins)
    progress("A2 %s (%s); A2 controls next" % ("PASS" if a2_ok else "FAIL", ", ".join("%s %.2f" % kv for kv in sorted(mins.items()))))

    def a2c(label, sets, **kw):
        r, nb = a2_eval(sets, air, ndoors, label, **kw)
        bad = [x for x in r if not x["ok"]]
        control("A2(%s)" % label, nb > 0, "%d/%d rows fail: %s" % (nb, len(r), "; ".join("%s %.3f" % (x["row"], x["value"]) for x in bad)[:500]))
        J["a2_controls"][label] = dict(rows=r, fails=nb)

    sc = dict(stand); sc["BR"] = load_merged(FB4/"BR-bogie-T-posed.npz", "BR", "B", "R"); sc["BL"] = load_merged(FB4/"BL-bogie-T-posed.npz", "BL", "B", "L")
    a2c("a N6 0.20-extension BLG (fb4 tilted bogies) in the stand set", dict(stand=sc))
    # ---------------- A4 section 1: calibrated bracketing controls (rules 1-8)
    base = {r["row"]: r for r in rows2}
    if len(base) != len(rows2):
        gate("A2 row ids unique", False, "%d rows, %d ids" % (len(rows2), len(base)))

    def r3(x):
        return round(float(x), 3)

    def rerun(sets, **kw):
        r, _ = a2_eval(sets, air, ndoors, "a4", **kw)
        return {x["row"]: x for x in r}

    def unit_rows(st, hands):
        return {n for n in base if n.startswith(st+" unit ") and (n.split()[2] in hands or n.split()[5] in hands)}

    def locality(new, sts, expect_fail, moved):
        """rule 3: failing rows == expect_fail exactly; every row outside the moved body changes <= 0.005 (at 0.001);
        no row missing or added."""
        b = {k: v for k, v in base.items() if k.split()[0] in sts}
        missing = sorted(set(b)-set(new)); added = sorted(set(new)-set(b))
        failing = {k for k, v in new.items() if not v["ok"]}
        changed = {k: r3(r3(new[k]["value"])-r3(b[k]["value"])) for k in b if k in new and abs(r3(new[k]["value"])-r3(b[k]["value"])) > .005+1e-9}
        stray = {k: d for k, d in changed.items() if k not in moved}
        ok = not missing and not added and failing == set(expect_fail) and not stray
        txt = ("failing %s (expected %s); changed > 0.005: %s; outside the moved body: %s%s%s"
               % (sorted(failing), sorted(expect_fail), "; ".join("%s %+.3f" % kv for kv in sorted(changed.items())) or "none",
                  "; ".join("%s %+.3f" % kv for kv in sorted(stray.items())) or "none (<= 0.005)",
                  "; MISSING %s" % missing if missing else "", "; EXTRA %s" % added if added else ""))
        return ok, txt

    A4 = J.setdefault("a4", {})
    for st, S_ in (("stand", stand), ("table", table)):
        lim = DAY_B[st]; tgt = {}; moved = unit_rows(st, ("BR", "BL"))
        for h in ("BR", "BL"):
            aft = ["%s %s tyre %d top to skin above (Z)" % (st, h, i) for i in _aft_ids(S_[h])]
            k = min(aft, key=lambda n: base[n]["value"]); tgt[h] = (k, base[k]["value"], base[k]["value"]-lim)
            moved |= set(aft) | {"%s %s tyres 3D min gap to airframe (no interference; report)" % (st, h)}
            say("INFO A4 (b) %s magnitude: targeted row '%s' as-built %.3f, limit %.2f, margin %.3f (own row, not the global minimum; "
                "aft-axle rows %s)" % (st, k, base[k]["value"], lim, base[k]["value"]-lim, ", ".join("%s %.3f" % (n.split()[3], base[n]["value"]) for n in aft)))
        A4.setdefault(st, {})["b_targets"] = {h: dict(row=k, asbuilt=v, limit=lim, margin=m) for h, (k, v, m) in tgt.items()}
        for sgn, must_fail in ((+1, True), (-1, False)):
            sc = dict(S_)
            for h, (k, v, m) in tgt.items():
                sc[h] = raise_aft(S_[h], m+sgn*.05)
            new = rerun({st: sc}); want = lim-sgn*.05
            reads = {h: new[k]["value"] for h, (k, _, _) in tgt.items()}
            rd_ok = all(abs(r3(x)-want) <= .005+1e-9 for x in reads.values())
            lo_ok, ltxt = locality(new, [st], [k for k, _, _ in tgt.values()] if must_fail else [], moved)
            txt = ("%s; raise %s; reading %s (want %.3f +- 0.005 at 0.001: %s); locality %s: %s"
                   % (st, ", ".join("%s %.3f (margin %.3f %s 0.050, row '%s', limit %.2f)" % (h, m+sgn*.05, m, "+" if sgn > 0 else "-", k, lim) for h, (k, v, m) in tgt.items()),
                      ", ".join("%s %.3f" % (h, x) for h, x in reads.items()), want, "ok" if rd_ok else "OFF", "ok" if lo_ok else "VIOLATED", ltxt))
            A4[st]["b_cal_plus" if must_fail else "b_cal_minus"] = dict(reads=reads, want=want, reading_ok=rd_ok, locality_ok=lo_ok, text=ltxt)
            if must_fail:
                control("A2(b-cal %s: BLG aft axle raised margin+0.050, must fail reading limit-0.050)" % st, rd_ok and lo_ok, txt)
            else:
                gate("A2 resolution (b) %s: BLG aft axle raised margin-0.050 passes reading limit+0.050" % st, rd_ok and lo_ok, txt)
        sc = dict(S_)
        for h in tgt:
            sc[h] = raise_aft(S_[h], .40)
        new = rerun({st: sc}); drops = {h: base[k]["value"]-new[k]["value"] for h, (k, _, _) in tgt.items()}
        rs_ok = all(abs(r3(d)-.400) <= .005+1e-9 for d in drops.values())
        say("%s A2(b 0.40 %s): targeted rows drop %s (want 0.400 +- 0.005 at 0.001)" % ("RESPONSE OK" if rs_ok else "RESPONSE FAIL", st,
            ", ".join("%s '%s' %.3f -> %.3f (drop %.3f)" % (h, k, base[k]["value"], new[k]["value"], drops[h]) for h, (k, _, _) in tgt.items())))
        if not rs_ok:
            FAILS.append("A2 response (b) 0.40 %s" % st)
        A4[st]["b_response_0p40"] = dict(drops=drops, ok=rs_ok)

        # (c) door lowered in 0.05 steps, per hand from its own row
        tg = {}; movedc = unit_rows(st, ("WR", "WL"))
        for h in ("WR", "WL"):
            k = "%s %s tyres to own leg door" % (st, h); movedc.add(k)
            dm, _ = door_of(S_[h]); tm = mani(*_cat(S_[h]["tyres"])); n = 0
            while n < 400:
                n += 1
                if min(tm.min_gap(dm.translate((0., 0., -.05*n)), 5.), 5.) < DAY_WN-1e-9:
                    break
            tg[h] = (k, base[k]["value"], round(.05*n, 2))
            say("INFO A4 (c) %s magnitude: row '%s' as-built %.3f, limit %.2f, margin %.3f; first failing 0.05 step %.2f" % (st, k, base[k]["value"], DAY_WN, base[k]["value"]-DAY_WN, .05*n))
        new = rerun({st: S_}, door_move={(st, h): (0., 0., -low) for h, (_, _, low) in tg.items()})
        reads = {h: new[k]["value"] for h, (k, _, _) in tg.items()}
        rd_ok = all(.950-1e-9 <= r3(x) < 1.000-1e-9 for x in reads.values())
        lo_ok, ltxt = locality(new, [st], [k for k, _, _ in tg.values()], movedc)
        control("A2(c-cal %s: WLG door lowered to the first failing 0.05 step, must read in [0.950, 1.000))" % st, rd_ok and lo_ok,
                "%s; reading %s (%s); locality %s: %s" % (", ".join("%s lowered %.2f (row '%s', as-built %.3f, margin %.3f)" % (h, low, k, v, v-DAY_WN) for h, (k, v, low) in tg.items()),
                ", ".join("%s %.3f" % (h, x) for h, x in reads.items()), "ok" if rd_ok else "OFF", "ok" if lo_ok else "VIOLATED", ltxt))
        A4[st]["c_cal"] = dict(steps={h: low for h, (_, _, low) in tg.items()}, reads=reads, reading_ok=rd_ok, locality_ok=lo_ok, text=ltxt)
        new = rerun({st: S_}, door_move={(st, h): (0., 0., -(low-.05)) for h, (_, _, low) in tg.items()})
        reads = {h: new[k]["value"] for h, (k, _, _) in tg.items()}
        rd_ok = all(1.000-1e-9 <= r3(x) <= 1.050+1e-9 for x in reads.values())
        lo_ok, ltxt = locality(new, [st], [], movedc)
        gate("A2 resolution (c) %s: previous step passes reading in [1.000, 1.050]" % st, rd_ok and lo_ok,
             "%s; reading %s; locality %s: %s" % (", ".join("%s lowered %.2f" % (h, low-.05) for h, (_, _, low) in tg.items()),
             ", ".join("%s %.3f" % (h, x) for h, x in reads.items()), "ok" if lo_ok else "VIOLATED", ltxt))
        A4[st]["c_prev"] = dict(reads=reads, reading_ok=rd_ok, locality_ok=lo_ok)
        new = rerun({st: S_}, door_move={(st, h): (0., 0., -1.) for h in tg})
        say("INFO A2(c 1.0 %s, nonlinear response): %s" % (st, ", ".join("%s '%s' %.3f -> %.3f (drop %.3f)" % (h, k, v, new[k]["value"], v-new[k]["value"])
                                                                         for h, (k, v, _) in tg.items())))
        A4[st]["c_info_1p0"] = {h: new[k]["value"] for h, (k, _, _) in tg.items()}

    # (c-gross): door moved toward the nearest tyre along the closest-point vector by (gap - 1.00) + 0.30, both sets
    mv, tgc, movedg = {}, [], set()
    for st, S_ in (("stand", stand), ("table", table)):
        movedg |= unit_rows(st, ("WR", "WL"))
        for h in ("WR", "WL"):
            k = "%s %s tyres to own leg door" % (st, h); gap = base[k]["value"]; tgc.append(k); movedg.add(k)
            dm, _ = door_of(S_[h]); dist, pd, pt, ti = door_tyre_closest(S_[h], dm)
            u = (pt-pd)/np.linalg.norm(pt-pd); t = (gap-1.00)+.30; mv[(st, h)] = u*t
            say("INFO A4 (c-gross) %s: row '%s' gap %.3f (closest-point pair %.4f, tyre %d, door %s -> tyre %s), limit 1.00, move %.3f = (%.3f - 1.00) + 0.30 along %s"
                % (st, k, gap, dist, ti, np.round(pd, 3).tolist(), np.round(pt, 3).tolist(), t, gap, np.round(u, 4).tolist()))
    new = rerun(dict(stand=stand, table=table), door_move=mv)
    reads = {k: new[k]["value"] for k in tgc}
    rd_ok = all(abs(r3(x)-.70) <= .02+1e-9 for x in reads.values())
    lo_ok, ltxt = locality(new, ["stand", "table"], tgc, movedg)
    control("A2(c-gross both sets: door moved toward the nearest tyre by (gap-1.00)+0.30, must fail reading 0.70 +- 0.02)", rd_ok and lo_ok,
            "reading %s (%s); locality %s: %s" % (", ".join("'%s' %.3f" % kv for kv in reads.items()), "ok" if rd_ok else "OFF", "ok" if lo_ok else "VIOLATED", ltxt))
    A4["c_gross"] = dict(move={"%s %s" % k: v.tolist() for k, v in mv.items()}, reads=reads, reading_ok=rd_ok, locality_ok=lo_ok, text=ltxt)

    ok = not FAILS and not BAD
    say("RESULT A1/A2: %s (gate fails %d, controls passed %d)" % ("PASS" if ok else "FAIL", len(FAILS), len(BAD)))
    J.update(fails=FAILS, controls_passed_bad=BAD, ok=ok, log=LOG)
    (out/"a1a2.json").write_text(json.dumps(J, indent=1, default=float))
    md_ = ["# N7 A1 / A2 CAD gates (ruling R2 / R6, amendments A2 and A4)", "",
           "A4 section 1: A2 controls (b)/(c) are calibrated bracketing controls (real perturbation re-run from the meshes, magnitude from "
           "the targeted row's own margin, locality: failing rows exactly the targeted rows on both hands, every row outside the moved body "
           "changes <= 0.005 at 0.001; moved body = the moved tyres' / door's own rows and the unit-to-unit rows of that unit); "
           "(c-gross) door moved along the closest-point vector; (b) 0.40 is a RESPONSE line, (c) 1.0 is INFO.", "",
           "Units: `%s`. D5 = Ry(-10.00 deg) about the socket-shoulder centre %s applied after D15 (`%s`)." % (pdir, np.round(piv, 3).tolist(), a.d8),
           "Axle centres: volume centroids of the tyre bodies, paired per axle; merged N6 meshes: lowest tyre point + R per axle cluster.",
           "Daylight: BLG tyre top to the first skin surface directly above (+Z, body frame, vertical ray per tyre-top vertex); "
           "WLG tyres to wing/flap/fairing and to the own leg door, NLG tyres to the nose-bay doors and unit to unit: exact mesh min gap (manifold3d).", "",
           "Result: **%s** (gate fails %d, controls passed %d). JSON: `a1a2.json`." % ("PASS" if ok else "FAIL", len(FAILS), len(BAD)), "", "```"] + LOG + ["```", ""]
    (out/"report-a1a2.md").write_text("\n".join(md_))
    progress("n7_a1a2 done: %s; %s" % ("PASS" if ok else "FAIL", out/"report-a1a2.md"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
