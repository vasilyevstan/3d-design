"""A13.3 item 1: cradle classification input (shared by every P1F reader; not a metric).

A road is a cradle road iff every 0.05 sample lies within the Belly-cradle section at the course mid-height (+) 0.25.
Sections are cut from the exported cradle part meshes (Belly-cradle-<n>.stl, body frame; sha checked against cradle.json)
at body Z = course mid + DZ. The top course of each cradle column (course k where the road midpoint is not inside the
section of course k+1) is "Support interface"; the rest "Support". Brim samples within 6.0 of a cradle first-course road
and farther than 2.0 from every permanent first-course road are SUP-R (both streams); a brim road is split at the
class boundary (point-sampled readers are split-invariant: C-SPLIT).
"""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np
import shapely
from shapely import wkt as _wkt

sys.path.insert(0, str(Path(__file__).resolve().parent / "mouth"))
import mouth_lib as M  # noqa: E402

STEP = 0.05
BUF = 0.25
TOL_Z = 1e-3
SUPR_ROLES = ("Support", "Support interface")


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _section(mesh, z):
    """Plane section as a shapely polygon (even-odd over closed loops); networkx-free so every reader venv can run it."""
    import trimesh
    segs = trimesh.intersections.mesh_plane(mesh, plane_normal=[0, 0, 1], plane_origin=[0, 0, z])
    if segs is None or not len(segs): return shapely.Polygon()
    lines = shapely.union_all(shapely.linestrings(np.round(np.asarray(segs)[:, :, :2], 6)))   # noded
    faces = shapely.get_parts(shapely.polygonize(shapely.get_parts(lines)))
    g = shapely.Polygon()
    for f in faces: g = g.symmetric_difference(shapely.Polygon(f.exterior))   # even-odd over closed rings
    return shapely.make_valid(g) if not g.is_valid else g


class Cradle:
    def __init__(self, cdir, check_wkt=True):
        import trimesh
        self.dir = Path(cdir)
        self.meta = json.loads((self.dir / "cradle.json").read_text())
        self.parts = []
        meshes = []
        for p in self.meta["parts"]:
            f = self.dir / p["stl"]
            h = sha(f)
            assert h == p["stl_sha256"], ("cradle STL sha", f, h, p["stl_sha256"])
            self.parts.append((p["name"], h))
            meshes.append(trimesh.load(f, process=False))
        mesh = trimesh.util.concatenate(meshes) if len(meshes) > 1 else meshes[0]
        self.courses = []            # (top, mid, bottom, section polygon body-plan)
        for r in self.meta["courses"]:
            z = r["mid"] + M.DZ
            g = _section(mesh, z)
            if check_wkt:
                w = _wkt.loads(r["wkt"])
                d = g.symmetric_difference(w).area
                assert d < 0.02 + 1e-4 * max(w.area, 1.0), ("section vs WKT", r["k"], d, w.area)
            self.courses.append((round(r["top"], 3), r["mid"], r["bottom"], g))
        self.tops = np.array([c[0] for c in self.courses])
        self.bufg = [c[3].buffer(BUF, quad_segs=16) for c in self.courses]
        self.buf = [None if g.is_empty else g for g in self.bufg]
        for g in self.bufg + [c[3] for c in self.courses]: shapely.prepare(g)
        self.first = self.courses[0][3]
        self.omega = _wkt.loads(self.meta["courses"][0]["wkt"])       # course 1 section = Omega (cradle plan)
        self.bbox = self.omega.buffer(BUF + 0.5).bounds

    def course_index(self, ztop):
        k = int(np.argmin(np.abs(self.tops - ztop)))
        return k if abs(self.tops[k] - ztop) <= TOL_Z else None

    def classify(self, seg, ztop):
        """seg (n,4) plate XY -> (is_cradle bool[n], is_top bool[n]) for the course with print Z top ztop."""
        n = len(seg)
        out = np.zeros(n, bool); top = np.zeros(n, bool)
        k = self.course_index(ztop)
        if k is None or not n or self.buf[k] is None: return out, top
        a = M.to_body(seg[:, 0:2]); b = M.to_body(seg[:, 2:4])
        x0, y0, x1, y1 = self.bbox
        cand = np.where((np.minimum(a[:, 0], b[:, 0]) >= x0) & (np.maximum(a[:, 0], b[:, 0]) <= x1) &
                        (np.minimum(a[:, 1], b[:, 1]) >= y0) & (np.maximum(a[:, 1], b[:, 1]) <= y1))[0]
        if not len(cand): return out, top
        g = self.bufg[k]
        ok = shapely.contains_xy(g, a[cand, 0], a[cand, 1]) & shapely.contains_xy(g, b[cand, 0], b[cand, 1])
        cand = cand[ok]
        if len(cand):
            L = np.hypot(*(b[cand] - a[cand]).T)
            ns = np.maximum(1, np.ceil(L / STEP).astype(int))
            idx = np.repeat(np.arange(len(cand)), ns - 1) if (ns > 1).any() else np.zeros(0, int)
            if len(idx):
                j = np.concatenate([np.arange(1, m) for m in ns if m > 1])
                t = j / ns[idx]
                P = a[cand][idx] + t[:, None] * (b[cand][idx] - a[cand][idx])
                inside = shapely.contains_xy(g, P[:, 0], P[:, 1])
                bad = np.zeros(len(cand), bool); np.logical_or.at(bad, idx, ~inside)
                cand = cand[~bad]
            out[cand] = True
            mid = 0.5 * (a[cand] + b[cand])
            nxt = self.courses[k + 1][3] if k + 1 < len(self.courses) else shapely.Polygon()
            top[cand] = ~shapely.contains_xy(nxt, mid[:, 0], mid[:, 1]) if not nxt.is_empty else True
        return out, top

    # ---------------------------------------------------------------- brim SUP-R (course 1 only)
    def brim_split(self, rows, cradle_first, perm_first, role_idx=5):
        """rows: course-1 road tuples (x0,y0,x1,y1,E,role,...). cradle_first / perm_first: (n,4) plate segs of the N15 cradle
        first-course roads and of the stream's own permanent first-course roads. Returns new rows with each Brim road split
        into sub-roads at 0.05 samples; sub-roads with SUP-R samples get role 'Support' (E pro rata)."""
        if not len(cradle_first): return rows, 0.0
        cf = shapely.union_all(shapely.linestrings(np.asarray(cradle_first, float).reshape(-1, 2, 2))).buffer(6.0, quad_segs=8)
        pf = shapely.union_all(shapely.linestrings(np.asarray(perm_first, float).reshape(-1, 2, 2))).buffer(2.0, quad_segs=8) if len(perm_first) else shapely.Polygon()
        out = []; supr_len = 0.0
        for r in rows:
            if not str(r[role_idx]).startswith("Brim"): out.append(r); continue
            x0, y0, x1, y1, e = r[:5]
            L = math.hypot(x1 - x0, y1 - y0); ns = max(1, int(math.ceil(L / STEP)))
            t = np.linspace(0, 1, ns + 1); P = np.c_[x0 + t * (x1 - x0), y0 + t * (y1 - y0)]
            mids = 0.5 * (P[1:] + P[:-1])
            s = shapely.contains_xy(cf, mids[:, 0], mids[:, 1]) & ~shapely.contains_xy(pf, mids[:, 0], mids[:, 1]) if not pf.is_empty else shapely.contains_xy(cf, mids[:, 0], mids[:, 1])
            if not s.any(): out.append(r); continue
            i = 0
            while i < ns:
                j = i
                while j < ns and s[j] == s[i]: j += 1
                sub = (P[i, 0], P[i, 1], P[j, 0], P[j, 1], e * (j - i) / ns, "Support" if s[i] else r[role_idx]) + tuple(r[6:])
                if s[i]: supr_len += float(np.hypot(*(P[j] - P[i])))
                out.append(sub); i = j
        return out, supr_len


def relabel_course(C, z, rows, role_idx=5):
    """relabel one course of paths_a380-style rows: cradle -> 'Support interface' (column top) / 'Support'."""
    if not rows: return rows, 0
    seg = np.array([r[:4] for r in rows], float)
    isc, top = C.classify(seg, z)
    if not isc.any(): return rows, 0
    new = []
    for i, r in enumerate(rows):
        if isc[i]:
            r = tuple(r[:role_idx]) + ("Support interface" if top[i] else "Support",) + tuple(r[role_idx + 1:])
        new.append(r)
    return new, int(isc.sum())
