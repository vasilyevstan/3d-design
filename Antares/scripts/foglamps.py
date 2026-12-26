"""Front fog lamps (R50-06 v2): the lens sits a little back in a clean bumper aperture, framed by a thin bezel.

Photo (photo-front, registered camera; near lamp, 33 px/mm at full size): the lamp unit is about 6.2 x 2.4 mm; the
pale ribbed lens fills nearly all of it inside a thin bezel (~0.1-0.15 mm; bright on the two ends, dark along top and
bottom) with tight corners (~0.3 mm), and the whole lens stays visible. A blind review of a 1.2 mm deep housing (v1)
found it hid the lens ends; the recess is therefore shallow (D_LENS 0.3 mm). The lens ribs (~0.2 mm pitch) are not
modelled.

Build, both sides (mirrored in y, each side built from its own surface):
  * `body`: the old fog step and lens pocket are removed and an aperture A is cut through the bumper shell.
    A is a rounded quad on the old fog-unit lines (top, inboard and outboard ends), bottom line at z BOTTOM_Z,
    corner radius R_CORNER. Outside A the face is rebuilt flush: new vertices are lifted onto a moving-least-squares
    fit of the untouched face around it (including the real lower lip under the old step), and the ring is a
    constrained Delaunay triangulation from the cut edge to A, refined so no visible triangle is a sliver. Dark walls
    (`Graphite`) run straight back (+x) to a floor T_LENS behind the lens front. A closed cup (walls WALL thick)
    closes the shell behind, joined to the inner skin by a second triangulated ring. The bumper face stays `Matte` and
    no vertex outside the two cut regions moves.
  * `fog_lens` is rebuilt as one closed solid per side. Its front sits D_LENS behind the face inside A, with a CLEAR
    gap all round. Front: a RIM-wide bezel (from A; `Alloy` on the two ends, `Fog ring` top and bottom), then the
    pale `Fog lens` field (details.py c8 colour, kept).
  * `foglamp_p1_lens` (the old slatted insert behind the c8 lens) is removed.

    Blender -b BASE.blend --python-exit-code 1 -P foglamps.py -- build OUT.blend [present] [hole] [v1=V1.blend]
    Blender -b X.blend    --python-exit-code 1 -P foglamps.py -- measure
    Blender -b X.blend    --python-exit-code 1 -P foglamps.py -- render OUTDIR TAG [alpha]
    Blender -b BUILT.blend --python-exit-code 1 -P foglamps.py -- flutes OUT.blend [quick]
    Blender -b BUILT.blend --python-exit-code 1 -P foglamps.py -- flutes2 OUT.blend [quick]

Flutes (R52-04, after the build; numbers in agents/ref/foglamps.json): colour only - no vertex moves, topology kept.
Each front-field face of `fog_lens` gets a grey (a copy of `Fog lens`, diffuse scaled): a darker reflector field with a
hot spot, minus a dark flute on every pitch_cells-th 0.2 mm column of the lens's own face grid (0.6 mm pitch: the
photo's 0.17 mm flutes would be ~1 px at the whole-car views and alias); the field faces next to the two bright bezel
ends become `Wheel silver` clips. Gates (each with a control that must fail): colour_only (control: the same flutes as
0.02 mm depth); lens_luma at photo-front (control: the input's flat lens); alias - the low-band residual of the lens
pattern at 1x against a 4x supersampled render at the whole-car views (control: a 0.4 mm high-contrast stripe rendered
without AA); diff_zone - nothing changes outside the projected lens boxes (control: a bumper colour shift).

Flutes2 (R52-04 v2, foglamps.json `flutes2`): the same look without face greys - one packed image on `Fog lens` through
a new UV map `flutes`, shown by the Workbench TEXTURE colour type in the render and the saved solid viewports (materials without an image keep their flat colour):
sine flutes (0.3 mm) across the lens, a smooth reflector field with the hot spot ~45 % from the outboard end, and
clean-edged `Wheel silver` end clips; the image's mip pyramid fades the flutes with view distance. Gates as flutes plus
smooth - at the 1:1 close-ups no adjacent-pixel luma step > 8 inside the field and no horizontal block edges (control:
v1's face greys); INFO: the same pitch as a hard image stripe without mip filtering.

Gates: recess (lens centre behind a quadratic fit of the surrounding face) in GATE['recess']; visible pale-lens pixels
at LENS_VIEWS >= the base's; no open/non-manifold edges or self-intersections added; no sliver in visible new faces;
nothing outside the zone moves; no new background pixels. Controls: present = the input file (must fail recess);
hole = the candidate with the housing opened (must fail see-through); v1 = the 1.2 mm deep v1 build (must fail).
Prints one GATE line per gate (INFO lines for rim and corners) and writes OUT.gates.json.
"""
import json, math, sys
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import delaunay_2d_cdt

REF = Path(__file__).resolve().parents[1] / 'agents' / 'ref'
BODY, LENS, OLD = 'body', 'fog_lens', 'foglamp_p1_lens'
D_LENS, T_LENS, T_FLOOR, WALL = 0.30, 0.50, 0.50, 0.45     # lens front depth, lens, floor, cup wall (mm)
RIM, CLEAR, R_CORNER, BOTTOM_Z = 0.15, 0.02, 0.30, 8.85
OLD_BORDER = 0.35          # old fog-unit step = c8 lens outline + 0.05 inset + 0.30 border
ZCAP_OUT = 8.42            # outer-skin cut never reaches the chin edge below this (silhouette kept)
MIN_EDGE = 0.03           # cut-edge segments shorter than this are removed with their faces (no slivers)
STEP = 0.06                # sampling of new loops on the corner arcs
STRAIGHT = 0.15            # ... and along their straight sides
DEPTHS = (0.0, 0.08, 0.2, 0.4, 0.65, 0.9, 1.1)               # wall rings, as fractions of D_LENS + T_LENS below
GATE = dict(recess=(0.2, 0.4), slivers_deg=10.0, ring_dev=0.01)
LENS_VIEWS = ('pf', 'c10', 'c11')   # visible pale-lens area at these views must be >= the base's
BOX = ((-76.0, -66.0), (13.5, 25.0), (7.6, 12.6))           # x, |y|, z of the lamp zone
SIDES = (1, -1)
import os
DEBUG = os.environ.get('FOG_DEBUG')


# ---------------------------------------------------------------- mesh access
def arr(me, what, attr, n, dt=np.float64, k=1):
    a = np.empty(n * k, dtype=dt); getattr(me, what).foreach_get(attr, a); return a.reshape(-1, k) if k > 1 else a


def local_tree(o, box=BOX, side=None):
    me = o.data; nv = len(me.vertices)
    if nv == 0:
        return None, None
    p = arr(me, 'vertices', 'co', nv, k=3)
    au = np.abs(p[:, 1]) if side is None else side * p[:, 1]
    keep = ((p[:, 0] > box[0][0]) & (p[:, 0] < box[0][1]) & (au > box[1][0]) & (au < box[1][1]) &
            (p[:, 2] > box[2][0]) & (p[:, 2] < box[2][1]))
    if not keep.any():
        return None, None
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64)
    lt = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
    kp = np.nonzero(np.add.reduceat(keep[lv].astype(np.int64), ls) > 0)[0]
    polys = [lv[ls[i]:ls[i] + lt[i]].tolist() for i in kp]
    return BVHTree.FromPolygons(p.tolist(), polys, all_triangles=False), kp


# ---------------------------------------------------------------- 2D shapes in (u = s*y, z)
def seg_dist(P, A, B):
    AB = B - A; t = np.clip(((P - A) @ AB) / max(AB @ AB, 1e-12), 0, 1)
    return np.linalg.norm(P - (A + t[:, None] * AB), axis=1)


def poly_sd(P, poly):
    """Signed distance to a convex CCW polygon (negative inside)."""
    P = np.atleast_2d(P); n = len(poly)
    d = np.min([seg_dist(P, poly[i], poly[(i + 1) % n]) for i in range(n)], axis=0)
    e = np.roll(poly, -1, 0) - poly; nrm = np.c_[e[:, 1], -e[:, 0]] / np.linalg.norm(e, axis=1)[:, None]
    inside = np.all(np.einsum('pij,ij->pi', P[:, None, :] - poly[None], nrm) <= 0, axis=1)
    return np.where(inside, -d, d)


def hull(P):
    P = sorted(map(tuple, np.round(P, 6)))
    def half(pts):
        h = []
        for p in pts:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (p[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (p[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(p)
        return h
    lo, up = half(P), half(P[::-1])
    return np.array(lo[:-1] + up[:-1])


def pip(P, poly):
    """Even-odd point in polygon (any simple polygon)."""
    x, y = P[:, 0], P[:, 1]; inside = np.zeros(len(P), bool); n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        c = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / np.where(y2 == y1, 1e-12, y2 - y1) + x1)
        inside ^= c
    return inside


class RQuad:
    """Convex quad of 4 lines n.p = c (outward unit normals, CCW), corners rounded with radius r."""
    def __init__(self, N, C, r):
        self.N, self.C, self.r = np.asarray(N, float), np.asarray(C, float), r
        self.core = self._corners(self.C - r)                  # inset quad; shape = core (+) disc r

    def _corners(self, C):
        out = []
        for k in range(4):
            j = (k + 1) % 4
            out.append(np.linalg.solve(np.array([self.N[k], self.N[j]]), np.array([C[k], C[j]])))
        return np.array(out)                                    # corner between line k and k+1

    def offset(self, d):
        return RQuad(self.N, self.C + d, self.r + d)

    def sd(self, P):
        return poly_sd(P, self.core) - self.r

    def sample(self, step=STEP, straight=None):
        pts = []
        for k in range(4):
            j = (k + 1) % 4
            c = self.core[k]; a0 = math.atan2(self.N[k][1], self.N[k][0]); a1 = math.atan2(self.N[j][1], self.N[j][0])
            if a1 < a0:
                a1 += 2 * math.pi
            na = max(2, int(math.ceil(self.r * (a1 - a0) / step)))
            for t in np.linspace(a0, a1, na + 1)[:-1]:
                pts.append(c + self.r * np.array([math.cos(t), math.sin(t)]))
            p0 = c + self.r * self.N[j]; p1 = self.core[j] + self.r * self.N[j]
            ns = max(1, int(math.ceil(np.linalg.norm(p1 - p0) / (straight or step))))
            for t in np.linspace(0, 1, ns + 1)[:-1]:
                pts.append(p0 + t * (p1 - p0))
        P = np.array(pts)
        if np.cross(np.roll(P, -1, 0) - P, P - np.roll(P, 1, 0)).sum() < 0:
            P = P[::-1]
        return P


def fit_line(P):
    c = P.mean(0); u, s, vt = np.linalg.svd(P - c); n = vt[1]
    return n, float(n @ c)


# ---------------------------------------------------------------- surfaces
class MLS:
    """Moving least squares, local quadratic x(u, z) with Gaussian weights."""
    def __init__(self, U, X, sigma=0.35):
        self.U, self.X, self.s = U, X, sigma

    def __call__(self, Q):
        Q = np.atleast_2d(Q); out = np.empty(len(Q))
        for i, q in enumerate(Q):
            d = self.U - q; w = np.exp(-(d ** 2).sum(1) / (2 * self.s ** 2) + 0.0)
            m = w > w.max() * 1e-6; d = d[m]; w = w[m]
            A = np.c_[np.ones(len(d)), d, d[:, 0] ** 2, d[:, 0] * d[:, 1], d[:, 1] ** 2]
            sw = np.sqrt(w)
            c = np.linalg.lstsq(A * sw[:, None], self.X[m] * sw, rcond=None)[0]
            out[i] = c[0]
        return out


class StepShape:
    """The old fog step / pocket as found in the mesh: the region round the lamp whose face lies > 0.1 mm behind a
    robust fit of the surrounding face (or is not face at all). sd() = signed distance in mm (negative inside)."""
    H0, DZ = 0.03, 0.1

    def __init__(self, tree, s, hull_uz):
        h = self.H0
        self.u0, self.z0 = hull_uz[:, 0].min() - 2.0, max(hull_uz[:, 1].min() - 1.4, 8.0)
        nu = int((hull_uz[:, 0].max() + 2.0 - self.u0) / h); nz = int((hull_uz[:, 1].max() + 1.4 - self.z0) / h)
        uu, zz = np.meshgrid(self.u0 + h * np.arange(nu), self.z0 + h * np.arange(nz))
        G = np.c_[uu.ravel(), zz.ravel()]
        x, nx, _ = ray_x(tree, s, G, -80.0, 1.0)
        hs = poly_sd(G, hull_uz)
        fit = (hs > 0.9) & (hs < 1.6) & np.isfinite(x) & (nx < -0.3) & (G[:, 1] >= 8.3)
        U, X = G[fit], x[fit]
        M = lambda Q: np.stack([(Q[:, 0] - 19) ** i * (Q[:, 1] - 10) ** j for i in range(5) for j in range(3) if i + j <= 4], 1)
        keep = np.ones(len(U), bool)
        for _ in range(4):
            c = np.linalg.lstsq(M(U[keep]), X[keep], rcond=None)[0]; r = X - M(U) @ c
            keep = np.abs(r) < max(3 * r[keep].std(), 0.03)
        dev = np.where(np.isfinite(x), x - M(G) @ c, 9.0)
        rec = ((dev > self.DZ) | (nx > -0.3)) & (hs < 1.0)
        rec = rec.reshape(nz, nu)
        i0 = int((hull_uz[:, 1].mean() - self.z0) / h); j0 = int((hull_uz[:, 0].mean() - self.u0) / h)
        m = flood(rec, i0, j0)
        m = m | (np.roll(m, 1, 0) & np.roll(m, -1, 0)) | (np.roll(m, 1, 1) & np.roll(m, -1, 1))   # close 1 px pinholes
        e = m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1))
        o = ~m & (np.roll(m, 1, 0) | np.roll(m, -1, 0) | np.roll(m, 1, 1) | np.roll(m, -1, 1))
        Bp = np.r_[G.reshape(nz, nu, 2)[e], G.reshape(nz, nu, 2)[o]]
        d = np.full(len(G), np.inf)
        for k in range(0, len(Bp), 400):
            d = np.minimum(d, np.sqrt(((G[:, None, :] - Bp[None, k:k + 400]) ** 2).sum(-1)).min(1))
        self.grid = np.where(m.ravel(), -d, d).reshape(nz, nu)
        self.shape = (nz, nu)
        mm = G[m.ravel()]
        self.stats = dict(fit_rms=round(float(r[keep].std()), 4), u=[round(float(mm[:, 0].min()), 2), round(float(mm[:, 0].max()), 2)],
                          z=[round(float(mm[:, 1].min()), 2), round(float(mm[:, 1].max()), 2)], area_mm2=round(float(m.sum() * h * h), 2))

    def __call__(self, P):
        return self.sd(P)

    def sd(self, P):
        P = np.atleast_2d(P); h = self.H0
        fu = np.clip((P[:, 0] - self.u0) / h, 0, self.shape[1] - 1.001); fz = np.clip((P[:, 1] - self.z0) / h, 0, self.shape[0] - 1.001)
        j = fu.astype(int); i = fz.astype(int); a = fu - j; b = fz - i; g = self.grid
        return (1 - a) * (1 - b) * g[i, j] + a * (1 - b) * g[i, j + 1] + (1 - a) * b * g[i + 1, j] + a * b * g[i + 1, j + 1]


RES_FADE = 0.25
LIP_TOP = 8.54             # the old step's floor is at z 8.58-8.6; below it the bumper face (the lip) is real


def lip_zone(G, sdO, sdA):
    """The real lower lip under the old step: below the old step floor, clear of the new aperture."""
    return (G[:, 1] >= 8.2) & (G[:, 1] <= LIP_TOP) & (sdA > 0.25) & (sdO > -0.35)
REFINE_DEG = 15.0
REFINE_CLEAR = 0.035
SPLIT_MAX = 0.25
TIP_DEG = 30.0
TIP_OLD = 0.15


class FaceModel:
    """The bumper face x(u, z) across the lamp: robust polynomial (deg 4 in u, 3 in z) + a locally linear,
    Gaussian-weighted fit of its residual (smooth across the opening, exact to ~0.01 on the face around).
    Where the old face is kept (outside the old fog step, and the real lip under it), new vertices go onto the
    original mesh itself (blended over 0.15 / 0.1 mm from the step edge / lip top), so the refilled face does not
    move."""
    TERMS = [(i, j) for i in range(5) for j in range(4) if i + j <= 4]

    def __init__(self, U, X, tree, s, Old, A, sigma=0.3):
        self.c0 = U.mean(0); self.tree, self.s, self.Old, self.A, self.sig = tree, s, Old, A, sigma
        keep = np.ones(len(U), bool)
        for _ in range(4):
            c = np.linalg.lstsq(self._M(U[keep]), X[keep], rcond=None)[0]
            r = X - self._M(U) @ c; sd = r[keep].std()
            keep = np.abs(r) < max(3 * sd, 0.03)
        self.c, self.U, self.R = c, U[keep], r[keep]
        self.stats = dict(n=int(keep.sum()), dropped=int((~keep).sum()), poly_rms=round(float(self.R.std()), 4))
        self.kd = KDTree(len(U))
        for i, (u, z) in enumerate(U):
            self.kd.insert((u, z, 0.0), i)
        self.kd.balance()

    def inner(self, Q):
        """The face continued across the opening (the smooth polynomial part, no detail residual): lens face, floor.
        It keeps the face's curvature in z, so the lens sits the same depth behind the face everywhere."""
        return self._M(np.atleast_2d(Q)) @ self.c

    def _M(self, U):
        d = U - self.c0
        return np.stack([d[:, 0] ** i * d[:, 1] ** j for i, j in self.TERMS], 1)

    def smooth(self, Q):
        out = np.empty(len(Q))
        for k, q in enumerate(Q):
            d = self.U - q; w = np.exp(-(d ** 2).sum(1) / (2 * self.sig ** 2))
            m = w > w.max() * 1e-4
            A = np.c_[np.ones(m.sum()), d[m]]; sw = np.sqrt(w[m])
            ATA = (A * w[m][:, None]).T @ A + np.diag([0, 1e-3, 1e-3]) * w[m].sum()
            out[k] = np.linalg.solve(ATA, (A * w[m][:, None]).T @ self.R[m])[0]
        return out, None

    def model(self, Q):
        Q = np.atleast_2d(Q)
        # the residual is face detail: fade it out with distance from the sampled face so nothing is extrapolated
        dd = np.array([self.kd.find((u, z, 0.0))[2] for u, z in Q])
        fade = np.exp(-(np.maximum(dd - 0.05, 0) / RES_FADE) ** 2)
        return self._M(Q) @ self.c + fade * self.smooth(Q)[0]

    def __call__(self, Q):
        Q = np.atleast_2d(Q); xm = self.model(Q)
        xo, nx, _ = ray_x(self.tree, self.s, Q, -80.0, 1.0)
        sdO = self.Old(Q); lip = lip_zone(Q, sdO, self.A.sd(Q)) & (nx < -0.7)
        w = np.maximum(np.clip(sdO / 0.15, 0, 1), np.where(lip, np.clip((LIP_TOP - Q[:, 1]) / 0.1, 0, 1), 0))
        w = np.where(np.isfinite(xo) & (nx < -0.3) & ((np.abs(xo - xm) < 0.08) | (sdO > 0.1) | lip), w, 0.0)
        return np.where(w > 0, w * np.nan_to_num(xo) + (1 - w) * xm, xm)


def ray_x(tree, s, UZ, x0, d):
    """First hit x of rays along +-x through (y = s*u, z); nan where none."""
    out = np.full(len(UZ), np.nan); nx = np.full(len(UZ), np.nan); fi = np.full(len(UZ), -1)
    for i, (u, z) in enumerate(UZ):
        h = tree.ray_cast(Vector((x0, s * u, z)), Vector((d, 0, 0)))
        if h[0] is not None:
            out[i] = h[0].x; nx[i] = h[1].x; fi[i] = h[2]
    return out, nx, fi


# ---------------------------------------------------------------- the build
def lens_outline(s):
    """c8 lens outline (fog_lens, one side) in (u, z): convex hull of its vertices."""
    o = bpy.data.objects[LENS]; p = arr(o.data, 'vertices', 'co', len(o.data.vertices), k=3)
    p = p[s * p[:, 1] > 0]
    return hull(np.c_[s * p[:, 1], p[:, 2]])


def design(s, base_lens):
    """Aperture A from the old fog-unit lines (lens hull sides + 0.35), bottom raised to BOTTOM_Z."""
    H = base_lens
    e = np.roll(H, -1, 0) - H; L = np.linalg.norm(e, axis=1); nrm = np.c_[e[:, 1], -e[:, 0]] / L[:, None]
    mid = H + e / 2
    ang = np.degrees(np.arctan2(nrm[:, 1], nrm[:, 0]))
    lines = []
    for target in (0.0, 90.0, 180.0, -90.0):                    # outboard, top, inboard, bottom (CCW)
        dlt = (ang - target + 180) % 360 - 180
        m = (np.abs(dlt) < 12) & (L > 0.05)
        pts = np.r_[H[m], (H + e)[m]]
        n, c = fit_line(pts)
        if n @ np.array([math.cos(math.radians(target)), math.sin(math.radians(target))]) < 0:
            n, c = -n, -c
        lines.append([n, c])
    N = np.array([l[0] for l in lines]); C = np.array([l[1] for l in lines]) + OLD_BORDER
    # bottom: horizontal line at BOTTOM_Z (outward normal -z)
    N[3] = (0.0, -1.0); C[3] = -BOTTOM_Z
    return RQuad(N, C, R_CORNER), H


def build(variant='cand', d_lens=D_LENS):
    ob = bpy.data.objects[BODY]; me = ob.data
    assert ob.matrix_world.is_identity
    info = {}
    hulls = {s: lens_outline(s) for s in SIDES}
    bm = bmesh.new(); bm.from_mesh(me)
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    mats = [m.name if m else None for m in me.materials]
    i_matte = mats.index('Matte'); i_dark = mats.index('Graphite')
    new_faces = {'ring_out': [], 'wall': [], 'floor': [], 'cup': [], 'ring_in': []}
    lens_parts = []
    TR, KF = {}, {}
    for s in SIDES:
        TR[s] = local_tree(ob, side=s)
        KF[s] = [bm.faces[i] for i in TR[s][1]]
    for s in SIDES:
        A, H = design(s, hulls[s])
        B = A.offset(WALL)
        tree, kp = TR[s]
        Old = StepShape(tree, s, H)
        info.setdefault(s, {})['old_step'] = Old.stats
        # samples of the untouched face (front rays) and the inner skin (rays from behind)
        g = np.mgrid[13.6:24.6:0.04, 7.9:12.4:0.04].reshape(2, -1).T
        sdA, sdO = A.sd(g), Old(g)
        band = (((np.minimum(sdO, sdA) > 0.15) & (g[:, 1] >= 8.3)) | lip_zone(g, sdO, sdA)) & (sdO < 1.2)
        xf, nxf, _ = ray_x(tree, s, g[band], -80.0, 1.0)
        ok = np.isfinite(xf) & (nxf < -0.3) & (~lip_zone(g[band], sdO[band], sdA[band]) | (nxf < -0.7))
        F = FaceModel(g[band][ok], xf[ok], tree, s, Old, A)
        info.setdefault(s, {})['face_model'] = F.stats
        xi_probe = lambda UZ: ray_x(tree, s, UZ, -66.5, -1.0)
        # ---- faces to remove
        kf = KF[s]
        cen = np.array([f.calc_center_median()[:] for f in kf])
        nrm = np.array([f.normal[:] for f in kf])
        cuz = np.c_[s * cen[:, 1], cen[:, 2]]
        xin, nin, _ = xi_probe(cuz)
        is_inner = np.isfinite(xin) & (cen[:, 0] >= xin - 0.03) & (nrm[:, 0] > 0.15)
        r_out = (np.minimum(Old(cuz), A.sd(cuz)) <= 0.2) & (cuz[:, 1] >= ZCAP_OUT) & ~is_inner & (cen[:, 0] < -69.0)
        r_in = (B.sd(cuz) <= 0.12) & is_inner
        kill = {kf[i] for i in np.nonzero(r_out | r_in)[0]}
        layer = dict(zip(kf, is_inner.tolist()))
        def gap(v, inner, A=A, B=B, s=s):
            q = np.array([[s * v.co.y, v.co.z]])
            return (B.sd(q)[0] - 0.15) if inner else (A.sd(q)[0] - 0.25)
        nfix = nsimp = 0
        for _ in range(40):
            kill, nf = close_pinches(bm, kill, layer, gap); nfix += nf
            # boundary loops after removal (outer vs inner by which set they touch)
            kfaces = list(kill)
            edges = {e for f in kfaces for e in f.edges}
            bnd = [e for e in edges if sum(1 for lf in e.link_faces if lf not in kill) == 1]
            loops = chain_loops(bnd)
            add = set()
            for L in loops:
                LUZ_ = np.array([[s * v.co.y, v.co.z] for v in L])
                # tips: where the cut loop turns back on itself (slots of the band, spikes of kept faces) no
                # triangulation fills cleanly - take the kept faces there too
                for i in loop_tips(LUZ_):
                    v = L[i]
                    if Old(LUZ_[i][None])[0] > TIP_OLD:
                        continue   # out on the kept face: refilling there would re-chord the original surface
                    if DEBUG:
                        print('DBG tip', s, LUZ_[i].round(3).tolist(), flush=True)
                    lay = [layer.get(f) for f in v.link_faces if f in kill]
                    want = max(set(lay), key=lay.count)
                    add |= {f for f in v.link_faces if f not in kill and layer.get(f) == want}
                for i in loop_crossings(LUZ_):
                    for v in (L[i], L[(i + 1) % len(L)]):
                        lay = [layer.get(f) for f in v.link_faces if f in kill]
                        want = max(set(lay), key=lay.count)
                        add |= {f for f in v.link_faces if f not in kill and layer.get(f) == want}
            if not add:
                break
            kill |= add; nsimp += len(add)
        else:
            raise RuntimeError('cut loops stay self-intersecting in (y, z)')
        info[s].update(removed_outer=int(r_out.sum()), removed_inner=int(r_in.sum()), pinch_fill=nfix, simple_fill=nsimp, removed_total=len(kill))
        assert all(len(l) > 20 for l in loops), [len(l) for l in loops]
        lx = [np.mean([v.co.x for v in l]) for l in loops]
        assert len(loops) == 2, f'side {s}: {len(loops)} boundary loops after the cut (want 2) {[len(l) for l in loops]}'
        Lo, Li = (loops[0], loops[1]) if lx[0] < lx[1] else (loops[1], loops[0])
        Lo_mat = most_common([lf.material_index for e in bnd for lf in e.link_faces if lf not in kill and e.verts[0] in set(Lo)])
        bmesh.ops.delete(bm, geom=kfaces, context='FACES_KEEP_BOUNDARY')
        loose = [v for v in set(v for f in kfaces for v in []) if not v.link_faces]
        bm.verts.ensure_lookup_table()
        orphan = [v for v in bm.verts if not v.link_edges]
        # (only verts of deleted faces can be orphaned; cheap check on the local zone below)
        # ---- new loops and lifted coordinates
        Aloop = A.sample(STEP, STRAIGHT); Bloop = B.sample(STEP, STRAIGHT)
        xA = F(Aloop)
        xB_in, _, _ = xi_probe(Bloop)
        assert np.isfinite(xB_in).all(), 'inner skin missing behind B'
        FB = F(Bloop)
        d_floor = d_lens + T_LENS
        back = np.maximum(F.inner(Bloop) + d_floor + T_FLOOR, xB_in + 0.3)
        info[s].update(dict(inner_depth_at_B=[round(float((xB_in - FB).min()), 3), round(float((xB_in - FB).max()), 3)],
                            back_minus_inner_min=round(float((back - xB_in).min()), 3), A_pts=len(Aloop)))
        # outer ring: Lo -> A
        Lo, info[s]['split_out'] = split_long(bm, Lo, s)
        LoUZ = np.array([[s * v.co.y, v.co.z] for v in Lo])
        if DEBUG:
            np.savez(f'{DEBUG}/loops_{s:+d}.npz', Lo=np.array([v.co[:] for v in Lo]), Li=np.array([v.co[:] for v in Li]),
                     A=A.sample(), B=A.offset(WALL).sample())
        st = graded_steiner(A, LoUZ, Aloop)
        vA = [bm.verts.new((x, s * u, z)) for (u, z), x in zip(Aloop, xA)]
        dev = np.abs(F(LoUZ) - np.array([v.co.x for v in Lo]))
        info[s]['face_model_vs_cut_edge'] = dict(max=round(float(dev.max()), 4), p95=round(float(np.percentile(dev, 95)), 4))
        new_faces['ring_out'] += cdt_ring(bm, s, Lo, vA, st, F, keep=lambda c: A.sd(c) > 1e-4, mat=Lo_mat, want_nx=-1)
        # cavity walls A (x = F(A) + depth), floor at d_floor
        rings = [vA]
        xfl = F.inner(Aloop) + d_floor
        for t in DEPTHS[1:]:
            k = t / DEPTHS[-1]
            rings.append([bm.verts.new((v.co.x + k * (xe - v.co.x), v.co.y, v.co.z)) for v, xe in zip(vA, xfl)])
        for k in range(len(rings) - 1):
            new_faces['wall'] += strip(bm, rings[k], rings[k + 1], i_dark, axis_uz=A, s=s, inward=True)
        new_faces['floor'] += cdt_ring(bm, s, rings[-1], [], fill_steiner(A, Aloop), lambda Q: F.inner(Q) + d_floor,
                                       keep=lambda c: np.ones(len(c), bool), mat=i_dark, want_nx=-1)
        # cup: B walls from the inner skin back to `back`, back cap over B
        vB = [bm.verts.new((x, s * u, z)) for (u, z), x in zip(Bloop, xB_in)]
        cup = [vB]
        for t in (0.25, 0.5, 0.75, 1.0):
            cup.append([bm.verts.new((xi + t * (xb - xi), s * u, z)) for (u, z), xi, xb in zip(Bloop, xB_in, back)])
        for k in range(len(cup) - 1):
            new_faces['cup'] += strip(bm, cup[k], cup[k + 1], Lo_mat, axis_uz=B, s=s, inward=False)
        backf = lambda Q: np.fmax(F.inner(Q) + d_floor + T_FLOOR, xi_probe(Q)[0] + 0.3)
        new_faces['cup'] += cdt_ring(bm, s, cup[-1], [], fill_steiner(B, Bloop), backf,
                                     keep=lambda c: np.ones(len(c), bool), mat=Lo_mat, want_nx=1)
        # inner ring: Li -> B
        Li, info[s]['split_in'] = split_long(bm, Li, s)
        LiUZ = np.array([[s * v.co.y, v.co.z] for v in Li])
        st = graded_steiner(B, LiUZ, Bloop)
        new_faces['ring_in'] += cdt_ring(bm, s, Li, vB, st, lambda Q: xi_probe(Q)[0], keep=lambda c: B.sd(c) > 1e-4, mat=Lo_mat, want_nx=1,
                                     crit3d=False)  # hidden; the inner skin is steep here, (u, z) refinement is the better guide
        # sharp edges: the lip (A), the floor edge, the cup back edge
        for loop in (vA, rings[-1], cup[0], cup[-1]):
            for a, b in zip(loop, loop[1:] + loop[:1]):
                e = bm.edges.get((a, b))
                if e:
                    e.smooth = False
        lens_parts.append((s, A, F, d_lens))
        info[s]['A'] = dict(N=np.round(A.N, 4).tolist(), C=np.round(A.C, 4).tolist(), r=A.r)
    for k, fs in new_faces.items():
        for f in fs:
            f.smooth = True
    bm.normal_update()
    stats = sliver_stats(new_faces)
    for k, fs in new_faces.items():
        ob_ = [e for f in fs for e in f.edges if e.is_boundary]; nm_ = [e for f in fs for e in f.edges if len(e.link_faces) > 2]
        stats[k].update(open_edges=len(set(ob_)), nonmanifold_edges=len(set(nm_)))
        if DEBUG and (ob_ or nm_):
            for e in list(set(ob_))[:6] + list(set(nm_))[:6]:
                print('DBG', k, 'open' if e.is_boundary else 'nm', [tuple(round(c, 3) for c in v.co) for v in e.verts], flush=True)
    bm.to_mesh(me); me.update(); bm.free()
    build_lens(lens_parts)
    if OLD in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[OLD], do_unlink=True)
    return info, stats


def close_pinches(bm, kill, layer, gap=None, it=40):
    """Grow the removal set until every cut-edge vertex is a simple boundary vertex (no pinch, no single-face islands)
    and keeps the clearance gap(vertex, inner) >= 0 to the new outline it will be joined to."""
    nfix = 0
    for _ in range(it):
        verts = {v for f in kill for v in f.verts}
        add = set()
        for v in verts:
            lf = v.link_faces
            k = [f in kill for f in lf]
            if all(k) or not any(k):
                continue
            if gap is not None:
                lay = [layer.get(f) for f in lf if f in kill]
                want = max(set(lay), key=lay.count)
                short = any(e.calc_length() < MIN_EDGE for e in v.link_edges
                            if any(f in kill for f in e.link_faces) and any(f not in kill for f in e.link_faces))
                if gap(v, want) < 0 or short:
                    add |= {f for f in lf if f not in kill and layer.get(f) == want}
                    continue
            # number of kill/keep runs around the vertex fan; a simple boundary vertex has exactly one of each
            fan = fan_order(v)
            if fan is None:
                continue
            ks = [f in kill for f in fan]
            runs = sum(1 for i in range(len(ks)) if ks[i] != ks[i - 1])
            if runs > 2:
                lay = [layer.get(f) for f in fan if f in kill]
                want = max(set(lay), key=lay.count)
                add |= {f for f in fan if f not in kill and layer.get(f) == want}
        # non-manifold seams of the old pocket: an edge with > 2 faces goes entirely once one of its faces goes
        for v in verts:
            for e in v.link_edges:
                if len(e.link_faces) > 2 and any(f in kill for f in e.link_faces):
                    add |= {f for f in e.link_faces if f not in kill and f in layer}
        # retained faces whose every edge neighbour is removed
        for fk in list(kill):
            for e in fk.edges:
                for f in e.link_faces:
                    if f not in kill and f in layer and all(g in kill for e2 in f.edges for g in e2.link_faces if g is not f):
                        add.add(f)
        if not add:
            break
        kill |= add; nfix += len(add)
    return kill, nfix


def fan_order(v):
    """Faces around a manifold vertex in cyclic order (None if not a closed manifold fan)."""
    lf = list(v.link_faces)
    if any(len(e.link_faces) != 2 for e in v.link_edges):
        return None
    out = [lf[0]]; e0 = [e for e in lf[0].edges if v in e.verts][0]; e = e0
    while True:
        f = [g for g in e.link_faces if g is not out[-1]][0]
        if f is out[0]:
            break
        out.append(f)
        e = [x for x in f.edges if v in x.verts and x is not e][0]
        if len(out) > 64:
            return None
    return out if len(out) == len(lf) else None


def loop_tips(P, tip=None):
    """Indices of loop vertices where the loop (made CCW) turns back: interior angle below TIP_DEG (a slot of the
    band) or above 360 - TIP_DEG (a spike of kept faces into the band)."""
    tip = TIP_DEG if tip is None else tip
    if (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum() < 0:
        idx = np.arange(len(P))[::-1]; P = P[::-1]
    else:
        idx = np.arange(len(P))
    u = np.roll(P, 1, 0) - P; w = np.roll(P, -1, 0) - P
    a_u = np.arctan2(u[:, 1], u[:, 0]); a_w = np.arctan2(w[:, 1], w[:, 0])
    interior = np.degrees((a_u - a_w) % (2 * np.pi))   # CCW: interior lies left of travel, from w round to u
    return idx[(interior < tip) | (interior > 360.0 - tip)].tolist()


def loop_crossings(P):
    """Indices i of edges (i, i+1) of closed polyline P that properly cross another non-adjacent edge."""
    n = len(P); A = P; B = np.roll(P, -1, 0); out = set()
    lo = np.minimum(A, B); hi = np.maximum(A, B)
    cr = lambda o, p, q: (p[..., 0] - o[..., 0]) * (q[..., 1] - o[..., 1]) - (p[..., 1] - o[..., 1]) * (q[..., 0] - o[..., 0])
    for i in range(n):
        m = (lo[:, 0] <= hi[i, 0]) & (hi[:, 0] >= lo[i, 0]) & (lo[:, 1] <= hi[i, 1]) & (hi[:, 1] >= lo[i, 1])
        m[[i, (i + 1) % n, (i - 1) % n]] = False
        j = np.nonzero(m)[0]
        if len(j) == 0:
            continue
        d1 = cr(A[i], B[i], A[j]) * cr(A[i], B[i], B[j]); d2 = cr(A[j], B[j], A[i][None]) * cr(A[j], B[j], B[i][None])
        hit = j[(d1 < 0) & (d2 < 0)]
        if len(hit):
            out.add(i); out |= set(hit.tolist())
    return sorted(out)


def most_common(xs):
    v, c = np.unique(xs, return_counts=True); return int(v[np.argmax(c)])


def chain_loops(edges):
    adj = {}
    for e in edges:
        a, b = e.verts
        adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    bad = [v for v, n in adj.items() if len(n) != 2]
    for v in bad[:12]:
        print('BADV', tuple(round(c, 3) for c in v.co), len(adj[v]), [len(e.link_faces) for e in v.link_edges], len(v.link_faces))
    assert not bad, f'{len(bad)} boundary verts with valence != 2'
    seen, loops = set(), []
    for v0 in adj:
        if v0 in seen:
            continue
        loop = [v0]; seen.add(v0); prev, cur = None, v0
        while True:
            nb = [w for w in adj[cur] if w is not prev]
            nxt = nb[0] if nb[0] not in seen or len(loop) < 3 else nb[0]
            if nxt is v0:
                break
            if nxt in seen:
                nxt = nb[-1]
                if nxt in seen:
                    break
            loop.append(nxt); seen.add(nxt); prev, cur = cur, nxt
        loops.append(loop)
    return loops


def _orient(bm, f, want_nx):
    if want_nx and f.normal.x * want_nx < 0:
        f.normal_flip()


def cdt_tris(UZ, loops_idx):
    """CDT inside the first loop (outer boundary), with the other loops as constraints; triangles as index triples."""
    edges = []
    for L in loops_idx[1:]:
        edges += [(L[i], L[(i + 1) % len(L)]) for i in range(len(L))]
    outer = list(loops_idx[0])
    P = UZ[outer]
    if (P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum() < 0:
        outer = outer[::-1]
    vs, es, fs, ov, oe, of = delaunay_2d_cdt([Vector(p) for p in UZ], edges, [outer], 1, 1e-7, True)
    assert len(vs) == len(UZ), f'CDT changed the vertex count {len(UZ)} -> {len(vs)}'
    m = [o[0] for o in ov]
    return [tuple(m[i] for i in f) for f in fs], np.array([v[:] for v in vs])


def tri_min_angle(P):
    """Min angle (deg) of 2D triangles P (n, 3, 2)."""
    out = np.full(len(P), 180.0)
    for i in range(3):
        u = P[:, i - 1] - P[:, i]; w = P[:, (i + 1) % 3] - P[:, i]
        c = (u * w).sum(1) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(w, axis=1), 1e-12)
        out = np.minimum(out, np.degrees(np.arccos(np.clip(c, -1, 1))))
    return out


def circumcenter(P):
    a, b, c = P[:, 0], P[:, 1], P[:, 2]
    d = 2 * (a[:, 0] * (b[:, 1] - c[:, 1]) + b[:, 0] * (c[:, 1] - a[:, 1]) + c[:, 0] * (a[:, 1] - b[:, 1]))
    sa, sb, sc = (a ** 2).sum(1), (b ** 2).sum(1), (c ** 2).sum(1)
    ux = (sa * (b[:, 1] - c[:, 1]) + sb * (c[:, 1] - a[:, 1]) + sc * (a[:, 1] - b[:, 1])) / np.where(d == 0, 1e-12, d)
    uy = (sa * (c[:, 0] - b[:, 0]) + sb * (a[:, 0] - c[:, 0]) + sc * (b[:, 0] - a[:, 0])) / np.where(d == 0, 1e-12, d)
    return np.c_[ux, uy]


def split_long(bm, L, s, maxlen=SPLIT_MAX):
    """Subdivide long edges of a cut boundary loop L in place, so the ring CDT can grade to it. The new vertices
    lie exactly on the old edges and the kept face beside each is re-fanned in the same plane: nothing moves."""
    out = []; nsplit = 0
    for i, a in enumerate(L):
        b = L[(i + 1) % len(L)]
        out.append(a)
        e = bm.edges.get((a, b)); ln = (b.co - a.co).length
        if e is None or ln <= maxlen or len(e.link_faces) != 1:
            continue
        f = e.link_faces[0]
        k = int(math.ceil(ln / maxlen)); A0, B0 = a.co.copy(), b.co.copy()
        pts = [A0.lerp(B0, j / k) for j in range(1, k)]
        # simulate the split polygon: f's loop with the new points inserted between a and b
        f.normal_update(); fn = f.normal.copy()
        seq = list(f.verts); ia, ib = seq.index(a), seq.index(b); n0 = len(seq)
        fwd = (ia + 1) % n0 == ib
        P = []
        for t in range(n0):
            P.append(seq[t].co.copy())
            if fwd and t == ia:
                P += pts
            if not fwd and t == ib:
                P += pts[::-1]
        n = len(P); best = None
        for ic in range(n):
            ring = [(ic + t) % n for t in range(n)]
            tri = [(ring[0], ring[t], ring[t + 1]) for t in range(1, n - 1)]
            ok, mang = True, 180.0
            for t in tri:
                x, y, z = P[t[0]], P[t[1]], P[t[2]]
                if (y - x).cross(z - x).dot(fn) <= 1e-9:
                    ok = False; break
                for q0, q1, q2 in ((x, y, z), (y, z, x), (z, x, y)):
                    mang = min(mang, math.degrees((q1 - q0).angle(q2 - q0)))
            if ok and (best is None or mang > best[0]):
                best = (mang, ic)
        if best is None:
            continue
        nv = []; cur = e; base = a
        for j, pnt in enumerate(pts):
            ne, v = bmesh.utils.edge_split(cur, base, 1.0 / (k - j))
            v.co = pnt; nv.append(v)
            base = v; cur = bm.edges.get((v, b))
        seq = list(f.verts); assert len(seq) == n
        ring = [seq[(best[1] + t) % n] for t in range(n)]
        mat, sm = f.material_index, f.smooth
        tris = [(ring[0], ring[t], ring[t + 1]) for t in range(1, n - 1)]
        bm.faces.remove(f)
        for t in tris:
            nf = bm.faces.new(t); nf.material_index = mat; nf.smooth = sm
        out += nv  # nv runs a -> b
        nsplit += 1
    return out, nsplit


def graded_steiner(Q, LUZ, QUZ, layers=((0.1, 0.1), (0.22, 0.15), (0.38, 0.22), (0.6, 0.3), (0.9, 0.4), (1.3, 0.5))):
    """Steiner points for the band between the new loop (shape Q, samples QUZ) and the kept-mesh loop LUZ:
    offset curves of Q, spacing growing with distance, so the CDT grades from the fine new loop to the coarse mesh."""
    n = len(LUZ)
    def clear(P):
        return np.min([seg_dist(P, LUZ[i], LUZ[(i + 1) % n]) for i in range(n)], axis=0)
    acc = [p for p in QUZ]; out = []
    for d, h in layers:
        P = Q.offset(d).sample(h, max(h, STRAIGHT))
        P = P[pip(P, LUZ)]
        if not len(P):
            continue
        P = P[clear(P) > 0.55 * h]
        for p in P:
            A_ = np.array(acc)
            if np.min(np.linalg.norm(A_ - p, axis=1)) > 0.6 * h:
                acc.append(p); out.append(p)
    return np.array(out).reshape(-1, 2)


def offcenter(P, beta=30.0):
    """Off-centre (Ungor) of each triangle: on the perpendicular bisector of its shortest edge, on the side of the
    third vertex, at the circumcentre or nearer (so the new point lands inside thin triangles)."""
    out = circumcenter(P)
    for k, T in enumerate(P):
        L = [np.linalg.norm(T[(i + 1) % 3] - T[i]) for i in range(3)]; i = int(np.argmin(L))
        a, b, c = T[i], T[(i + 1) % 3], T[(i + 2) % 3]
        m = (a + b) / 2; t = b - a; nrm = np.array([-t[1], t[0]]) / max(L[i], 1e-12)
        if (c - m) @ nrm < 0:
            nrm = -nrm
        h = L[i] / 2 / math.tan(math.radians(beta) / 2)
        hc = (out[k] - m) @ nrm
        if not np.isfinite(hc) or hc > h or hc < 0:
            out[k] = m + min(h, (c - m) @ nrm * 0.999) * nrm
    return out


def cdt_ring(bm, s, Lout, Lin, extraUZ, lift, keep, mat, want_nx, target=REFINE_DEG, rounds=20, crit3d=True):
    """CDT of the band between the kept-mesh loop Lout and the new loop Lin, refined (Ruppert-style
    insertion of off-centres, no boundary split) until no kept triangle is thinner than `target` in (u, z) and, with
    crit3d, on the lifted surface, where a free point can help."""
    LUZ = [np.array([[s * v.co.y, v.co.z] for v in L]).reshape(-1, 2) for L in (Lout, Lin)]
    n0, n1 = len(Lout), len(Lin)
    segs = [(L[i], L[(i + 1) % len(L)]) for L in LUZ for i in range(len(L))]
    S0 = np.array([a for a, b in segs]); S1 = np.array([b for a, b in segs])
    def seg_clear(Q):
        AB = S1 - S0; out = np.full(len(Q), np.inf)
        for k in range(len(Q)):
            t = np.clip(((Q[k] - S0) * AB).sum(1) / np.maximum((AB ** 2).sum(1), 1e-12), 0, 1)
            out[k] = np.linalg.norm(Q[k] - (S0 + t[:, None] * AB), axis=1).min()
        return out
    ex = np.asarray(extraUZ, float).reshape(-1, 2)
    L3 = np.array([v.co[:] for v in list(Lout) + list(Lin)]).reshape(-1, 3)
    for _ in range(rounds):
        UZ = np.vstack([LUZ[0], LUZ[1], ex])
        tris, _ = cdt_tris(UZ, [list(range(n0)), list(range(n0, n0 + n1))])
        X3 = np.vstack([L3, np.c_[lift(ex), s * ex[:, 0], ex[:, 1]]]) if len(ex) else L3
        T = np.array(tris); P = UZ[T]; c = P.mean(1)
        bad = ((np.minimum(tri_min_angle(P), tri_min_angle(X3[T])) if crit3d else tri_min_angle(P)) < target) & keep(c)
        if not bad.any():
            break
        cc = offcenter(P[bad])
        okc = np.isfinite(cc).all(1)
        cc = cc[okc]
        if len(cc):
            okc = keep(cc) & pip(cc, LUZ[0]) & (seg_clear(cc) > REFINE_CLEAR)
            cc = cc[okc]
        new = []
        for q in cc:
            if np.min(np.linalg.norm(UZ - q, axis=1)) > REFINE_CLEAR and all(np.linalg.norm(q - r) > REFINE_CLEAR for r in new):
                new.append(q)
        if not new:
            break
        ex = np.vstack([ex, np.array(new)])
    V = list(Lout) + list(Lin) + [bm.verts.new((x, s * u, z)) for (u, z), x in zip(ex, lift(ex))] if len(ex) else list(Lout) + list(Lin)
    UZ = np.vstack([LUZ[0], LUZ[1], ex])
    tris, _ = cdt_tris(UZ, [list(range(n0)), list(range(n0, n0 + n1))])
    if DEBUG:
        T = np.array(tris); P = UZ[T]; ma = tri_min_angle(P); kk = keep(P.mean(1))
        for i in np.nonzero((ma < 10) & kk)[0]:
            print('DBGT', round(float(ma[i]), 2), [('O' if j < n0 else 'I' if j < n0 + n1 else 'S') + str(np.round(UZ[j], 3).tolist()) for j in T[i]])
    out = []
    for t in tris:
        c = UZ[list(t)].mean(0)[None]
        if keep(c)[0]:
            f = bm.faces.new([V[i] for i in t]); f.material_index = mat; f.normal_update(); _orient(bm, f, want_nx); out.append(f)
    used = {v for f in out for v in f.verts}
    for v in V[n0 + n1:]:
        if v not in used:
            bm.verts.remove(v)
    return out


def fill_steiner(Q, QUZ, layers=((-0.1, 0.1), (-0.22, 0.15), (-0.38, 0.22), (-0.6, 0.3)), grid=0.35):
    """Steiner points inside the closed new loop (shape Q, samples QUZ): graded offset layers, then a grid."""
    acc = [p for p in QUZ]; out = []
    cand = [(Q.offset(d).sample(h, max(h, STRAIGHT)), h) for d, h in layers]
    g = np.mgrid[10.0:28.0:grid, 6.0:14.0:grid].reshape(2, -1).T
    cand.append((g[Q.sd(g) < -0.75], grid))
    for P, h in cand:
        for p in P:
            if np.min(np.linalg.norm(np.array(acc) - p, axis=1)) > 0.6 * h:
                acc.append(p); out.append(p)
    return np.array(out).reshape(-1, 2)


def strip(bm, r0, r1, mat, axis_uz, s, inward):
    out = []
    n = len(r0)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((r0[i], r0[j], r1[j], r1[i])); f.material_index = mat; f.normal_update()
        c = f.calc_center_median(); uz = np.array([[s * c.y, c.z]])
        g = np.array([[s * f.normal.y, f.normal.z]])
        # outward of the quad shape at c: step along normal and compare signed distance
        sd0 = axis_uz.sd(uz)[0]; sd1 = axis_uz.sd(uz + 0.01 * g / max(np.linalg.norm(g), 1e-9))[0]
        if (sd1 > sd0) == inward:
            f.normal_flip()
        out.append(f)
    return out


def sliver_stats(new_faces):
    res = {}
    for k, fs in new_faces.items():
        angs, edges = [], []
        for f in fs:
            P = [v.co for v in f.verts]; n = len(P)
            for i in range(n):
                a, b, c = P[i - 1], P[i], P[(i + 1) % n]
                u, w = a - b, c - b
                if u.length > 0 and w.length > 0:
                    angs.append(math.degrees(u.angle(w)))
                    if DEBUG and angs[-1] < 10 and k in ('ring_out', 'ring_in'):
                        print('DBG3', k, round(angs[-1], 2), [tuple(round(c, 3) for c in q) for q in P], flush=True)
                edges.append((c - b).length)
        res[k] = dict(faces=len(fs), min_angle_deg=round(min(angs), 2) if angs else None,
                      min_edge_mm=round(min(edges), 4) if edges else None)
    return res


def build_lens(parts):
    """Replace fog_lens: per side one closed solid (front: border RIM wide from A - bright `Alloy` bezel on the two end
    sides, dark `Fog ring` along top and bottom, as in the photo - then the pale field)."""
    old = bpy.data.objects[LENS]; me_old = old.data
    mats = list(me_old.materials)
    if 'Alloy' not in [m.name for m in mats]:
        mats.append(bpy.data.materials['Alloy'])
    names = [m.name for m in mats]
    i_pale, i_ring, i_bezel = names.index('Fog lens'), names.index('Fog ring'), names.index('Alloy')
    bm = bmesh.new()
    for s, A, F, d_lens in parts:
        Ap = A.offset(-CLEAR); P = A.offset(-RIM)
        la = Ap.sample(); lp = P.sample(); lm = A.offset(-(RIM + CLEAR) / 2).sample(0.08)
        g = np.mgrid[13.6:24.6:0.2, 7.9:12.4:0.2].reshape(2, -1).T; g = g[P.sd(g) < -0.1]
        front = lambda UZ: F.inner(UZ) + d_lens
        vA = [bm.verts.new((x, s * u, z)) for (u, z), x in zip(la, front(la))]
        vP = [bm.verts.new((x, s * u, z)) for (u, z), x in zip(lp, front(lp))]
        vM = [bm.verts.new((x, s * u, z)) for (u, z), x in zip(lm, front(lm))]
        vG = [bm.verts.new((x, s * u, z)) for (u, z), x in zip(g, front(g))]
        V = vA + vP + vM + vG
        UZ = np.array([[s * v.co.y, v.co.z] for v in V])
        tris, _ = cdt_tris(UZ, [list(range(len(vA))), list(range(len(vA), len(vA) + len(vP)))])
        for t in tris:
            c = UZ[list(t)].mean(0)[None]
            if True:
                side_k = int(np.argmin(A.C - A.N @ c[0]))          # nearest aperture side: 0 outboard, 1 top, 2 inboard, 3 bottom
                f = bm.faces.new([V[i] for i in t])
                f.material_index = i_pale if P.sd(c)[0] < 0 else (i_bezel if side_k in (0, 2) else i_ring)
                f.normal_update(); _orient(bm, f, -1)
        # back: same outline T_LENS behind (just in front of the floor), fan by CDT of the outline
        vb = [bm.verts.new((v.co.x + T_LENS - 0.01, v.co.y, v.co.z)) for v in vA]
        gb = np.mgrid[13.6:24.6:0.3, 7.9:12.4:0.3].reshape(2, -1).T; gb = gb[Ap.sd(gb) < -0.1]
        vbg = [bm.verts.new((x + T_LENS - 0.01, s * u, z)) for (u, z), x in zip(gb, front(gb))]
        Vb = vb + vbg; UZb = np.array([[s * v.co.y, v.co.z] for v in Vb])
        tris, _ = cdt_tris(UZb, [list(range(len(vb)))])
        for t in tris:
            if True:
                f = bm.faces.new([Vb[i] for i in t]); f.material_index = i_ring; f.normal_update(); _orient(bm, f, 1)
        for f in strip(bm, vA, vb, i_ring, axis_uz=Ap, s=s, inward=False):
            pass
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
    me = bpy.data.meshes.new('fog_lens'); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = False
    old.data = me
    bpy.data.meshes.remove(me_old)


# ---------------------------------------------------------------- measurement (generic: works on any variant)
GRID = 0.02
FACE_FRAME = (0.2, 0.6)     # face samples for the recess reference: this far outside the aperture box (mm)


def scene_trees(side):
    T = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.hide_render and o.visible_get():
            t, kp = local_tree(o, side=side)
            if t:
                mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
                T[o.name] = (t, kp, mi, [m.name if m else None for m in o.data.materials])
    return T


def first_hits(T, s, UZ):
    obj = np.empty(len(UZ), object); mat = np.empty(len(UZ), object); X = np.full(len(UZ), np.nan)
    for i, (u, z) in enumerate(UZ):
        best = None
        for n, (t, kp, mi, mn) in T.items():
            h = t.ray_cast(Vector((-80.0, s * u, z)), Vector((1, 0, 0)))
            if h[0] is not None and (best is None or h[0].x < best[0]):
                best = (h[0].x, n, mn[mi[kp[h[2]]]])
        if best:
            X[i], obj[i], mat[i] = best
    return X, obj, mat


def measure(label, s, hull_uz):
    """Recess, rim and corner radius of the fog lamp on side s, from front rays (x) on a 0.02 grid."""
    T = scene_trees(s)
    lo = hull_uz.min(0) - 1.3; hi = hull_uz.max(0) + 1.3
    us = np.arange(lo[0], hi[0], GRID); zs = np.arange(max(lo[1], 8.0), hi[1], GRID)
    UZ = np.array([(u, z) for z in zs for u in us])
    X, obj, mat = first_hits(T, s, UZ)
    nz, nu = len(zs), len(us)
    X = X.reshape(nz, nu); obj = obj.reshape(nz, nu); mat = mat.reshape(nz, nu)
    face = (obj == BODY) & (mat == 'Matte')
    pale = (mat == 'Fog lens')
    # aperture = connected non-face region containing the lamp centre
    c0 = hull_uz.mean(0); i0, j0 = int(round((c0[1] - zs[0]) / GRID)), int(round((c0[0] - us[0]) / GRID))
    ap = flood(~face & np.isfinite(X), i0, j0)
    ii, jj = np.nonzero(ap)
    cu, cz = us[jj].mean(), zs[ii].mean()
    ic, jc = int(round((cz - zs[0]) / GRID)), int(round((cu - us[0]) / GRID))
    # surrounding face at the centre: 4-way linear interpolation from face samples 0.4 mm outside the aperture
    off = int(round(0.4 / GRID))
    row = np.nonzero(ap[ic])[0]; col = np.nonzero(ap[:, jc])[0]
    jl, jr = row.min() - off, row.max() + off; it, ib = col.max() + off, col.min() - off
    fh = lambda i, j: X[i, j] if face[i, j] else np.nan
    xl, xr, xt, xb = fh(ic, jl), fh(ic, jr), fh(it, jc), fh(ib, jc)
    th = (jc - jl) / (jr - jl); tv = (ic - ib) / (it - ib)
    est_lin = np.nanmean([xl + th * (xr - xl), xb + tv * (xt - xb)])
    # the face is convex, so a straight line across the aperture sits behind it: fit a quadratic to the face in a
    # 0.3-1.0 mm frame around the aperture and evaluate it at the centre
    i0b, i1b, j0b, j1b = ii.min(), ii.max(), jj.min(), jj.max()
    o1, o2 = int(round(FACE_FRAME[0] / GRID)), int(round(FACE_FRAME[1] / GRID))
    I, J = np.mgrid[0:nz, 0:nu]
    inner = (I >= i0b - o1) & (I <= i1b + o1) & (J >= j0b - o1) & (J <= j1b + o1)
    outer = (I >= i0b - o2) & (I <= i1b + o2) & (J >= j0b - o2) & (J <= j1b + o2)
    fr = outer & ~inner & face & np.isfinite(X)
    du, dz = us[J[fr]] - cu, zs[I[fr]] - cz
    M = np.c_[np.ones(len(du)), du, dz, du * du, du * dz, dz * dz]
    coef = np.linalg.lstsq(M, X[fr], rcond=None)[0]
    est = float(coef[0] + coef[1] * (us[jc] - cu) + coef[2] * (zs[ic] - cz) + coef[3] * (us[jc] - cu) ** 2
                + coef[4] * (us[jc] - cu) * (zs[ic] - cz) + coef[5] * (zs[ic] - cz) ** 2)
    fit_rms = float(np.sqrt(np.mean((M @ coef - X[fr]) ** 2)))
    lens_x = X[ic, jc]
    recess = float(lens_x - est); recess_lin = float(lens_x - est_lin)
    # pale area statistics (depth everywhere on the lens, not only at the centre)
    pal_depth = None
    # rim: min distance from any aperture boundary pixel to the pale field
    bnd = ap & ~(np.roll(ap, 1, 0) & np.roll(ap, -1, 0) & np.roll(ap, 1, 1) & np.roll(ap, -1, 1))
    bi, bj = np.nonzero(bnd); pi_, pj = np.nonzero(pale & ap)
    if len(pi_):
        Bp = np.c_[us[bj], zs[bi]]; Pp = np.c_[us[pj], zs[pi_]]
        dmin = np.full(len(Bp), np.inf)
        for k in range(0, len(Pp), 4000):
            d = np.sqrt(((Bp[:, None, :] - Pp[None, k:k + 4000, :]) ** 2).sum(-1)).min(1); dmin = np.minimum(dmin, d)
        rim = float(dmin.min() - GRID / 2)   # pixel centres: boundary px is inside, pale edge px inside
        rim_p05 = float(np.percentile(dmin, 5))
    else:
        rim, rim_p05 = 0.0, 0.0
    # corner radii from the aperture boundary
    Bp = np.c_[us[bj], zs[bi]]
    corners = {}
    for name, d in (('in_top', (-1, 1)), ('out_top', (1, 1)), ('out_bot', (1, -1)), ('in_bot', (-1, -1))):
        dv = np.array(d, float) / math.sqrt(2)
        k = np.argmax(Bp @ dv); q = Bp[k]
        sel = Bp[np.linalg.norm(Bp - q, axis=1) < 0.55]
        corners[name] = round(kasa(sel), 3) if len(sel) >= 6 else None
    out = dict(label=label, side=s, centre_uz=[round(float(cu), 3), round(float(cz), 3)], lens_hit=[obj[ic, jc], mat[ic, jc]],
               lens_x=round(float(lens_x), 3), face_est_x=round(float(est), 3),
               face_samples=[round(float(v), 3) for v in (xl, xr, xt, xb)], recess=round(recess, 3),
               recess_linear=round(recess_lin, 3), face_fit=dict(n=int(fr.sum()), rms=round(fit_rms, 4)),
               rim_min=round(rim, 3), rim_p05=round(rim_p05, 3), corners=corners,
               aperture_mm=[round(float(us[jj].max() - us[jj].min()), 2), round(float(zs[ii].max() - zs[ii].min()), 2)],
               pale_px=int(pale.sum()))
    out['pass'] = dict(recess=bool(GATE['recess'][0] <= recess <= GATE['recess'][1] and mat[ic, jc] == 'Fog lens'))
    return out


def flood(M, i0, j0):
    out = np.zeros_like(M)
    if not M[i0, j0]:
        return out
    st = [(i0, j0)]; out[i0, j0] = True
    while st:
        i, j = st.pop()
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < M.shape[0] and 0 <= b < M.shape[1] and M[a, b] and not out[a, b]:
                out[a, b] = True; st.append((a, b))
    return out


def kasa(P):
    x, y = P[:, 0], P[:, 1]
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]; b = x * x + y * y
    c = np.linalg.lstsq(A, b, rcond=None)[0]
    return math.sqrt(c[2] + c[0] ** 2 + c[1] ** 2)


def topo(o):
    bm = bmesh.new(); bm.from_mesh(o.data)
    r = (sum(e.is_boundary for e in bm.edges), sum(not e.is_manifold for e in bm.edges))
    bm.free(); return r


def selfx(o, box=BOX):
    """Pairs of intersecting faces (sharing no vertex) among faces in the lamp zone (both sides)."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    p = arr(o.data, 'vertices', 'co', len(o.data.vertices), k=3)
    keep = ((p[:, 0] > box[0][0]) & (p[:, 0] < box[0][1]) & (np.abs(p[:, 1]) > box[1][0]) & (np.abs(p[:, 1]) < box[1][1]) &
            (p[:, 2] > box[2][0]) & (p[:, 2] < box[2][1]))
    me = o.data
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64)
    kp = np.minimum.reduceat(keep[lv].astype(np.int64), ls) > 0
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(~kp)[0]], context='FACES_ONLY')
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    t = BVHTree.FromBMesh(bm, epsilon=0.0)
    vs = [set(v.index for v in f.verts) for f in bm.faces]
    n = sum(1 for a, b in t.overlap(t) if a < b and not (vs[a] & vs[b]))
    bm.free(); return n


def fingerprint(skip=(BODY, LENS, OLD)):
    out = {}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name not in skip:
            p = arr(o.data, 'vertices', 'co', len(o.data.vertices), k=3)
            out[o.name] = (len(p), float(np.round(p, 5).sum()) if len(p) else 0.0)
    return out


def body_outside(box=BOX):
    o = bpy.data.objects[BODY]; p = arr(o.data, 'vertices', 'co', len(o.data.vertices), k=3)
    zone = ((p[:, 0] > box[0][0]) & (p[:, 0] < box[0][1]) & (np.abs(p[:, 1]) > box[1][0]) & (np.abs(p[:, 1]) < box[1][1]) &
            (p[:, 2] > box[2][0]) & (p[:, 2] < box[2][1]))
    q = np.round(p[~zone], 5)
    return len(q), float(q.sum()), float((q ** 2).sum())


def face_ring_dev(base_samples, s, A_ring):
    """Face x on rays in the band 0.25-0.9 mm outside the old step and outside A: candidate minus base."""
    T = {BODY: scene_trees(s)[BODY]}
    X, obj, mat = first_hits(T, s, A_ring)
    d = X - base_samples
    k = int(np.nanargmax(np.abs(d)))
    if DEBUG:
        big = np.abs(d) > GATE['ring_dev']
        print('DBG face_ring', s, 'n>tol', int(big.sum()), 'of', len(d), 'worst at', A_ring[k].round(3).tolist(), round(float(d[k]), 4),
              'sample', np.round(A_ring[big][::max(1, big.sum() // 15)], 2).tolist(), flush=True)
    return float(np.nanmax(np.abs(d))), int(np.isnan(d).sum()), [round(float(c), 3) for c in A_ring[k]]


# ---------------------------------------------------------------- renders
CAMS = ((2, 'c02'), (10, 'c10'), (11, 'c11'))
CLOSE_T = (-72.0, 18.9, 9.9)
CLOSE = (('fogq', (-211.7, 108.0, 47.9), 900, CLOSE_T), ('fogf', (-260.0, 18.9, 9.9), 700, CLOSE_T),
         ('fogs', (-150.0, 120.0, 4.0), 600, CLOSE_T), ('fogt', (-200.0, 40.0, 70.0), 700, CLOSE_T),
         ('fogfar', (-211.7, -60.0, 47.9), 800, (-72.0, -18.9, 9.9)))


def cmd_render(outdir, tag, alpha=False, only=None, scale=1):
    sc = bpy.context.scene
    sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = bool(alpha); sc.render.image_settings.color_mode = 'RGBA' if alpha else 'RGB'
    mk = {m.frame: m.camera for m in sc.timeline_markers}
    w0, h0 = sc.render.resolution_x, sc.render.resolution_y
    saved = [(m.name, m.frame, m.camera) for m in sc.timeline_markers]
    cam0 = sc.camera
    for m in list(sc.timeline_markers):   # camera-bound markers would override sc.camera during render
        sc.timeline_markers.remove(m)
    shots = [(nm, mk[f], 1440, round(h0 * 1440 / w0)) for f, nm in CAMS]
    j = json.loads((REF / 'cameras' / 'photo-front.json').read_text())
    cd = bpy.data.cameras.new('pf'); co = bpy.data.objects.new('pf', cd); sc.collection.objects.link(co)
    co.matrix_world = Matrix.Translation(Vector(j['location'])) @ Quaternion(j['rotation_quat_wxyz']).to_matrix().to_4x4()
    cd.lens = j['lens_mm']; cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = j['sensor_width_mm']; cd.clip_start = 10; cd.clip_end = 2000
    shots.append(('pf', co, 1440, 960))
    for nm, loc, lens, tgt in CLOSE:
        c = bpy.data.objects.new(nm, bpy.data.cameras.new(nm)); sc.collection.objects.link(c); c.location = loc
        c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
        c.data.lens = lens; c.data.clip_start = 1; c.data.clip_end = 2000
        shots.append((nm, c, 1200, 700))
    for nm, c, w, h in shots:
        if only and nm not in only:
            continue
        sc.camera = c; sc.render.resolution_x = w * scale; sc.render.resolution_y = h * scale
        sc.render.filepath = f'{outdir}/{tag}_{nm}.png'; bpy.ops.render.render(write_still=True)
        print('RENDERED', tag, nm, flush=True)
    sc.render.resolution_x, sc.render.resolution_y = w0, h0; sc.camera = cam0
    for nm, c, w, h in shots[len(CAMS):]:
        cdata = c.data; bpy.data.objects.remove(c, do_unlink=True); bpy.data.cameras.remove(cdata)
    for name, f, c in saved:
        m = sc.timeline_markers.new(name, frame=f); m.camera = c


def seethrough(dirpath, a, b, ref):
    """Per view: new background pixels (alpha < 0.5 in b where >= 0.5 in a), and those of them that are opaque in
    `ref` (a without the replaced lamp parts) - i.e. not explained by removing the old proud lens: see-through."""
    out, raw = {}, {}
    al = lambda nm, t: (lambda im: (np.array(im.pixels[:]).reshape(-1, 4)[:, 3], bpy.data.images.remove(im))[0])(
        bpy.data.images.load(f'{dirpath}/{t}_{nm}.png'))
    for nm in [n for _, n in CAMS] + ['pf'] + [c[0] for c in CLOSE]:
        pa, pb, pr = al(nm, a), al(nm, b), al(nm, ref)
        new = (pa >= 0.5) & (pb < 0.5)
        raw[nm] = int(new.sum()); out[nm] = int((new & (pr >= 0.5)).sum())
    return out, raw


def lens_px(outdir, tag):
    """Visible pale-lens pixels per view (LENS_VIEWS, 2x resolution): flat-lit render with `Fog lens` pure green and
    every other material black; counts green pixels. Restores all settings and colours."""
    sc = bpy.context.scene; sh = sc.display.shading
    keep = dict(light=sh.light, color_type=sh.color_type, show_cavity=sh.show_cavity, show_shadows=sh.show_shadows,
                show_specular_highlight=sh.show_specular_highlight, show_object_outline=sh.show_object_outline)
    cols = {m.name: tuple(m.diffuse_color) for m in bpy.data.materials}
    pct = sc.render.resolution_percentage
    sh.light = 'FLAT'; sh.color_type = 'MATERIAL'; sh.show_cavity = sh.show_shadows = False
    sh.show_specular_highlight = sh.show_object_outline = False
    for m in bpy.data.materials:
        m.diffuse_color = (0.0, 1.0, 0.0, 1.0) if m.name == 'Fog lens' else (0.0, 0.0, 0.0, 1.0)
    try:
        cmd_render(outdir, tag + '_lensmask', alpha=True, only=LENS_VIEWS, scale=2)
    finally:
        for k, v in keep.items():
            setattr(sh, k, v)
        for m in bpy.data.materials:
            m.diffuse_color = cols[m.name]
        sc.render.resolution_percentage = pct
    out = {}
    for nm in LENS_VIEWS:
        im = bpy.data.images.load(f'{outdir}/{tag}_lensmask_{nm}.png')
        q = np.array(im.pixels[:]).reshape(-1, 4); bpy.data.images.remove(im)
        out[nm] = int(((q[:, 1] > 0.5) & (q[:, 0] < 0.3) & (q[:, 2] < 0.3) & (q[:, 3] > 0.5)).sum())
    return out


# ---------------------------------------------------------------- commands
def gate_line(name, label, value, thr, ok):
    print(f'GATE {name:<14} {label:<9} {value} (need {thr}) {"PASS" if ok else "FAIL"}', flush=True)


def cmd_build(out, controls):
    out = Path(out); res = {'controls': {}, 'cand': {}}
    hulls = {s: lens_outline(s) for s in SIDES}
    t0 = {n: topo(bpy.data.objects[n]) for n in (BODY, LENS)}
    x0 = {BODY: selfx(bpy.data.objects[BODY])}
    fp0 = fingerprint(); bo0 = body_outside()
    # base face samples in the band outside the old step (for the 'nothing outside moves' check)
    bands = {}
    for s in SIDES:
        A, H = design(s, hulls[s])
        g = np.mgrid[13.6:24.6:0.05, 7.9:12.4:0.05].reshape(2, -1).T
        sO = StepShape(scene_trees(s)[BODY][0], s, H).sd(g)
        m = (sO > 0.25) & (sO < 0.9) & (A.sd(g) > 0.25) & (g[:, 1] >= ZCAP_OUT)
        X, _, _ = first_hits({BODY: scene_trees(s)[BODY]}, s, g[m]); bands[s] = (g[m], X)
    st_dir = out.parent / (out.stem + '_seethrough'); st_dir.mkdir(exist_ok=True)
    quick = 'quick' in controls
    if not quick:
        cmd_render(str(st_dir), 'base', alpha=True)
        # the same with the old lamp parts (which the build replaces) hidden: where the old lens stood proud of the
        # body silhouette, background behind it is the body's own, not see-through
        hid = [o for o in (bpy.data.objects.get(LENS), bpy.data.objects.get(OLD)) if o]
        for o in hid:
            o.hide_render = True
        cmd_render(str(st_dir), 'base_nolamp', alpha=True)
        for o in hid:
            o.hide_render = False
        lp0 = lens_px(str(st_dir), 'base'); res['base_lens_px'] = lp0
    rng = f'{GATE["recess"][0]}..{GATE["recess"][1]}'
    def info_line(label, s, m):
        print(f'INFO rim/corner  {label:<9} side {s:+d} rim {m["rim_min"]:.3f} mm, corners {m["corners"]}, recess (linear '
              f'estimate) {m["recess_linear"]:.3f}, face fit {m["face_fit"]}', flush=True)
    if 'present' in controls:
        r = {s: measure('present', s, hulls[s]) for s in SIDES}; res['controls']['present'] = r
        for s in SIDES:
            m = r[s]
            gate_line('recess', 'present', f'side {s:+d} {m["recess"]:.3f} mm', rng, m['pass']['recess'])
            info_line('present', s, m)
        ok = not all(r[s]['pass']['recess'] for s in SIDES)
        gate_line('CONTROL', 'present', 'must fail recess', 'fail', ok); res['controls']['present_valid'] = ok
    info, stats = build('cand')
    res['cand']['build'] = info; res['cand']['slivers'] = stats
    m = {s: measure('cand', s, hulls[s]) for s in SIDES}; res['cand']['measure'] = m
    for s in SIDES:
        gate_line('recess', 'cand', f'side {s:+d} {m[s]["recess"]:.3f} mm (lens {m[s]["lens_hit"]})', rng, m[s]['pass']['recess'])
        info_line('cand', s, m[s])
    t1 = {n: topo(bpy.data.objects[n]) for n in (BODY, LENS)}
    x1 = {BODY: selfx(bpy.data.objects[BODY]), LENS: selfx(bpy.data.objects[LENS])}
    # no open or non-manifold edge added: body counts may only fall (the cut removes old 4-face seams), every new
    # face is closed and manifold, and the new lens is a closed manifold
    new_bad = {k: (v['open_edges'], v['nonmanifold_edges']) for k, v in stats.items()}
    topo_ok = (t1[BODY][0] <= t0[BODY][0] and t1[BODY][1] <= t0[BODY][1] and t1[LENS] == (0, 0)
               and all(v == (0, 0) for v in new_bad.values()))
    gate_line('open_edges', 'cand', f'body (open, non-manifold) {t0[BODY]}->{t1[BODY]}, new faces {sum(a for a, b in new_bad.values())}/'
              f'{sum(b for a, b in new_bad.values())}, fog_lens {t1[LENS]}', 'none added; lens (0,0)', topo_ok)
    sx_ok = x1[BODY] <= x0[BODY] and x1[LENS] == 0
    gate_line('self_x', 'cand', f'body zone {x0[BODY]}->{x1[BODY]}, fog_lens {x1[LENS]}', 'no new', sx_ok)
    vis = min(v['min_angle_deg'] for k, v in stats.items() if k in ('ring_out', 'wall', 'floor') and v['min_angle_deg'] is not None)
    gate_line('slivers', 'cand', f'visible new faces min angle {vis:.1f} deg; all {json.dumps(stats)}', f'>= {GATE["slivers_deg"]}', vis >= GATE['slivers_deg'])
    fp1 = fingerprint(); bo1 = body_outside()
    same = {k: fp0[k] == fp1.get(k) for k in fp0}
    out_ok = all(same.values()) and bo0 == bo1
    gate_line('outside', 'cand', f'other objects unchanged {sum(same.values())}/{len(same)}, body verts outside zone {"same" if bo0 == bo1 else "CHANGED"}', 'all', out_ok)
    devs = {s: face_ring_dev(bands[s][1], s, bands[s][0]) for s in SIDES}
    dv_ok = all(d[0] <= GATE['ring_dev'] and d[1] == 0 for d in devs.values())
    gate_line('face_ring', 'cand', f'max |dx| {[round(d[0], 4) for d in devs.values()]} mm, lost {[d[1] for d in devs.values()]}', f'<= {GATE["ring_dev"]}', dv_ok)
    if not quick:
        cmd_render(str(st_dir), 'cand', alpha=True)
        lp1 = lens_px(str(st_dir), 'cand'); res['cand']['lens_px'] = lp1
    la_ok = not quick and all(lp1[v] >= lp0[v] for v in LENS_VIEWS)
    gate_line('lens_area', 'cand', f'visible pale lens px {lp1 if not quick else "skipped"} vs base {lp0 if not quick else ""}', '>= base each view', la_ok)
    st, st_raw = seethrough(str(st_dir), 'base', 'cand', 'base_nolamp') if not quick else ({'skipped': -1}, {})
    st_ok = not quick and sum(st.values()) == 0
    gate_line('see_through', 'cand', f'new background px behind body {st}', '0 behind body', st_ok)
    bg_ok = not quick and sum(st_raw.values()) == 0
    gate_line('new_bg_px', 'cand', f'all new background px {st_raw} (any here are where the old lamp stood out past the '
              f'body outline: background in base_nolamp)', '0', bg_ok)
    res['cand'].update(topo=[t0, t1], selfx=[x0, x1], outside=dict(same=same, body=bo0 == bo1), face_ring=devs, seethrough=st,
                       seethrough_raw=st_raw)
    res['cand']['all_pass'] = bool(all(m[s]['pass']['recess'] for s in SIDES) and la_ok and topo_ok and sx_ok
                                   and vis >= GATE['slivers_deg'] and out_ok and dv_ok and st_ok and bg_ok)
    bpy.context.scene.render.film_transparent = False; bpy.context.scene.render.image_settings.color_mode = 'RGB'
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
    print('SAVED', out, flush=True)
    if 'hole' in controls:
        # negative control for see_through: open the housing (delete every new face inside the aperture, hide the lens)
        bpy.ops.wm.open_mainfile(filepath=str(out))
        ob = bpy.data.objects[BODY]; bm = bmesh.new(); bm.from_mesh(ob.data)
        dead = []
        for s in SIDES:
            A, _ = design(s, hulls[s])
            for f in bm.faces:
                c = f.calc_center_median()
                if s * c.y > 0 and -73.5 < c.x < -60 and A.sd(np.array([[s * c.y, c.z]]))[0] < -0.02:
                    dead.append(f)
        bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(ob.data); ob.data.update(); bm.free()
        bpy.data.objects[LENS].hide_render = True
        cmd_render(str(st_dir), 'hole', alpha=True)
        sh, sh_raw = seethrough(str(st_dir), 'base', 'hole', 'base_nolamp')
        ok = sum(sh.values()) > 0
        gate_line('see_through', 'hole', f'new background px behind body {sh}', '0 behind body', not ok)
        gate_line('CONTROL', 'hole', f'must fail see_through ({len(dead)} faces opened)', 'fail', ok)
        res['controls']['hole'] = dict(px=sh, valid=ok)
    v1 = [c.split('=', 1)[1] for c in controls if c.startswith('v1=')]
    if v1:
        # must-lose control: the v1 build (1.2 mm deep housing) - must fail the recess range and the lens-area gate
        bpy.ops.wm.open_mainfile(filepath=v1[0])
        r = {s: measure('v1', s, hulls[s]) for s in SIDES}; res['controls']['v1'] = r
        for s in SIDES:
            gate_line('recess', 'v1', f'side {s:+d} {r[s]["recess"]:.3f} mm', rng, r[s]['pass']['recess'])
        lpv = lens_px(str(st_dir), 'v1'); res['controls']['v1_lens_px'] = lpv
        la = all(lpv[v] >= lp0[v] for v in LENS_VIEWS)
        gate_line('lens_area', 'v1', f'visible pale lens px {lpv} vs base {lp0}', '>= base each view', la)
        ok = not all(r[s]['pass']['recess'] for s in SIDES) and not la
        gate_line('CONTROL', 'v1', 'must fail recess and lens_area', 'fail', ok); res['controls']['v1_valid'] = ok
    out.with_suffix('.gates.json').write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)))
    print('ALL_PASS', res['cand']['all_pass'], flush=True)


# ---------------------------------------------------------------- flutes (R52-04): colour only, after the build
FLUTE_CFG = REF / 'foglamps.json'


def fl_cfg():
    return json.loads(FLUTE_CFG.read_text())['flutes']


def mesh_state():
    """Vertex positions and face loops of every mesh object (for the colour-only gate)."""
    out = {}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            me = o.data
            out[o.name] = (arr(me, 'vertices', 'co', len(me.vertices), np.float32, 3).copy(),
                           arr(me, 'loops', 'vertex_index', len(me.loops), np.int64).copy(),
                           arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64).copy(), len(me.edges))
    return out


def same_state(a, b):
    bad = [k for k in a if k not in b or a[k][3] != b[k][3] or any(
        x.shape != y.shape or not np.array_equal(x, y) for x, y in zip(a[k][:3], b[k][:3]))]
    moved = sum(int((np.abs(a[k][0] - b[k][0]) > 0).any(1).sum()) for k in a if k in b and a[k][0].shape == b[k][0].shape)
    return bad + [k for k in b if k not in a], moved


def field_faces(me):
    """Front field faces of fog_lens (material `Fog lens`) with their side, (u, z) centroid and normalised (un, zn)."""
    names = [m.name for m in me.materials]; i_pale = names.index('Fog lens')
    mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
    ctr = arr(me, 'polygons', 'center', len(me.polygons), k=3)
    idx = np.nonzero(mi == i_pale)[0]
    s = np.sign(ctr[idx, 1]); u = s * ctr[idx, 1]; z = ctr[idx, 2]
    un, zn = np.empty_like(u), np.empty_like(z)
    for sd in SIDES:
        k = s == sd
        un[k] = (u[k] - u[k].min()) / np.ptp(u[k]); zn[k] = (z[k] - z[k].min()) / np.ptp(z[k])
    return idx, s, u, z, un, zn, ctr, mi


def grey_mat(base, f, tag='Fog lens'):
    nm = f'{tag} {f:.2f}'
    m = bpy.data.materials.get(nm)
    if m is None:
        m = base.copy(); m.name = nm
        m.diffuse_color = tuple(min(1.0, c * f) for c in base.diffuse_color[:3]) + (1.0,)
        if m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Base Color'].default_value = m.diffuse_color
    return m


def assign_factors(o, idx, fac):
    """Give face idx[i] the grey material with factor fac[i] (`Fog lens` itself for 1.00)."""
    me = o.data; base = bpy.data.materials['Fog lens']
    mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
    names = [m.name for m in me.materials]
    for f in sorted(set(np.round(fac, 2).tolist())):
        if abs(f - 1.0) < 1e-6:
            j = names.index('Fog lens')
        else:
            m = grey_mat(base, f)
            if m.name not in names:
                me.materials.append(m); names.append(m.name)
            j = names.index(m.name)
        mi[idx[np.isclose(np.round(fac, 2), f)]] = j
    me.polygons.foreach_set('material_index', mi.astype(np.int32)); me.update()


def flute_design(o, cfg):
    """Per field face: reflector field (dark, with a hot spot) minus the dark flute, quantised; Alloy at the two ends
    (clips). Returns (field idx, factor per face, clip mask, dark-flute mask)."""
    me = o.data
    idx, s, u, z, un, zn, ctr, mi = field_faces(me)
    F = cfg['field']; g = cfg['grid']
    cell = np.floor((u - g['u0']) / g['cell'] + 1e-6).astype(int)
    row = np.floor((z - g['z0']) / g['cell'] + 1e-6).astype(int)
    # the field is sampled at the centre of each 0.2 mm grid cell, so both triangles of a cell share a grey and the
    # grey steps run along the grid lines (no triangle teeth)
    for sd in SIDES:
        k = s == sd
        un[k] = (g['u0'] + (cell[k] + 0.5) * g['cell'] - u[k].min()) / np.ptp(u[k])
        zn[k] = (g['z0'] + (row[k] + 0.5) * g['cell'] - z[k].min()) / np.ptp(z[k])
    hot = np.exp(-((un - F['uc']) / F['su']) ** 2 - ((zn - F['zc']) / F['sz']) ** 2)
    fac = F['dark'] + (F['hot'] - F['dark']) * hot
    dark = (cell % cfg['pitch_cells']) < cfg['dark_cells']
    fac = np.where(dark, fac - cfg['flute_drop'], fac)
    q = cfg['quant']; fac = np.clip(np.round(fac / q) * q, q, 1.0)
    # clips: field faces within clip_mm of the bright `Alloy` bezel ends become `Alloy`
    names = [m.name for m in me.materials]; i_al = names.index('Alloy')
    al = ctr[mi == i_al]; clip = np.zeros(len(idx), bool)
    for sd in SIDES:
        A = al[np.sign(al[:, 1]) == sd][:, 1:] * [sd, 1]; k = np.nonzero(s == sd)[0]
        Q = np.c_[u[k], z[k]]; mid = A[:, 0].mean()
        for end in (A[A[:, 0] < mid], A[A[:, 0] >= mid]):       # inboard and outboard bezel ends: a line each
            c = end.mean(0); t = np.linalg.svd(end - c)[2][0]; n = np.array([-t[1], t[0]])
            n = n if (np.array([mid, c[1]]) - c) @ n > 0 else -n  # pointing into the lens
            d = (Q - c) @ n
            clip[k] |= (d > 0) & (d < cfg['clip_mm'] + RIM / 2)
    return idx, fac, clip, dark


def apply_flutes(cfg, stripe=None):
    """stripe=(cells, (f_light, f_dark)): fine-stripe control instead of the design (no field, no clips)."""
    o = bpy.data.objects[LENS]
    idx, fac, clip, dark = flute_design(o, cfg)
    if stripe:
        cells, (fl, fd) = stripe; g = cfg['grid']
        _, s, u, *_ = field_faces(o.data)
        cell = np.floor((u - g['u0']) / g['cell'] + 1e-6).astype(int)
        fac = np.where((cell // cells) % 2 == 0, fl, fd); clip[:] = False
    assign_factors(o, idx[~clip], fac[~clip])
    if clip.any():
        cm = cfg.get('clip_material', 'Alloy')
        if cm not in [m.name for m in o.data.materials]:
            o.data.materials.append(bpy.data.materials[cm])
        names = [m.name for m in o.data.materials]
        mi = arr(o.data, 'polygons', 'material_index', len(o.data.polygons), np.int64)
        mi[idx[clip]] = names.index(cm); o.data.polygons.foreach_set('material_index', mi.astype(np.int32)); o.data.update()
    return dict(faces=int(len(idx)), clip_faces=int(clip.sum()), dark_faces=int(dark.sum()),
                factors=sorted(set(np.round(fac[~clip], 2).tolist()))), (idx, dark, clip)


FL_CAMS = Path(__file__).resolve().parents[1] / 'agents' / 'ref' / 'cameras'


def fl_render(outdir, tag, views, scale=1, aa='16'):
    """Render views (cNN = scene marker cameras at 1440 x 893; else a camera json, 1440 wide) as RGB PNG; returns
    {view: (path, camera, w, h)} (temporary cameras are removed, markers restored)."""
    sc = bpy.context.scene; sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.film_transparent = False
    aa0, cam0, w0, h0 = sc.display.render_aa, sc.camera, sc.render.resolution_x, sc.render.resolution_y
    saved = [(m.name, m.frame, m.camera) for m in sc.timeline_markers]
    mk = {'c%02d' % f: c for _, f, c in saved}
    for m in list(sc.timeline_markers):
        sc.timeline_markers.remove(m)
    sc.display.render_aa = aa; tmp = []; out = {}
    for v in views:
        if v in mk:
            c, w, h = mk[v], 1440, 893
        else:
            j = json.loads((FL_CAMS / (v + '.json')).read_text())
            d = bpy.data.cameras.new(v); c = bpy.data.objects.new(v, d); sc.collection.objects.link(c); tmp.append(c)
            c.location = j['location']; c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Quaternion(j['rotation_quat_wxyz'])
            d.type = j['type']
            if d.type == 'PERSP':
                d.lens = j['lens_mm']
            else:
                d.ortho_scale = j['ortho_scale']
            for k in ('sensor_fit', 'shift_x', 'shift_y'):
                if j.get(k) is not None:
                    setattr(d, k, j[k])
            d.sensor_width = j.get('sensor_width_mm') or 36; d.clip_start = 10; d.clip_end = 2000
            w, h = 1440, round(1440 * j['height'] / j['width'])
        sc.camera = c; sc.render.resolution_x, sc.render.resolution_y = w * scale, h * scale
        bpy.context.view_layer.update()
        sc.render.filepath = f'{outdir}/{tag}_{v}{"" if scale == 1 else f"_x{scale}"}.png'
        bpy.ops.render.render(write_still=True)
        out[v] = (sc.render.filepath, zone_boxes(c, w, h))
    sc.display.render_aa, sc.camera = aa0, cam0; sc.render.resolution_x, sc.render.resolution_y = w0, h0
    for c in tmp:
        d = c.data; bpy.data.objects.remove(c, do_unlink=True); bpy.data.cameras.remove(d)
    for name, f, c in saved:
        m = sc.timeline_markers.new(name, frame=f); m.camera = c
    return out


def zone_boxes(cam, w, h):
    """Pixel boxes (x0, y0, x1, y1, top-left origin, 1x scale) of each fog lens as projected in cam."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene; o = bpy.data.objects[LENS]
    P = arr(o.data, 'vertices', 'co', len(o.data.vertices), k=3)
    rx, ry = sc.render.resolution_x, sc.render.resolution_y
    sc.render.resolution_x, sc.render.resolution_y = w, h
    out = []
    for s in SIDES:
        Q = P[s * P[:, 1] > 0]
        uv = np.array([world_to_camera_view(sc, cam, o.matrix_world @ Vector(q))[:2] for q in Q])
        x, y = uv[:, 0] * w, (1 - uv[:, 1]) * h
        out.append((float(x.min()), float(y.min()), float(x.max()), float(y.max())))
    sc.render.resolution_x, sc.render.resolution_y = rx, ry
    return out


def luma(path, rgb=False):
    im = bpy.data.images.load(path); w, h = im.size
    q = np.empty(w * h * im.channels, np.float32); im.pixels.foreach_get(q); bpy.data.images.remove(im)
    q = q.reshape(h, w, -1)[::-1, :, :3] * 255.0
    return q if rgb else q @ np.array([0.299, 0.587, 0.114], np.float32)


def box_mask(shape, boxes, pad, scale=1):
    m = np.zeros(shape, bool)
    for x0, y0, x1, y1 in boxes:
        m[max(0, int((y0 - pad) * scale)):max(0, int(np.ceil((y1 + pad) * scale))),
          max(0, int((x0 - pad) * scale)):max(0, int(np.ceil((x1 + pad) * scale)))] = True
    return m


def blur(D, sigma):
    r = int(np.ceil(3 * sigma)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2); k /= k.sum()
    D = np.apply_along_axis(lambda a: np.convolve(np.pad(a, r, mode='edge'), k, 'valid'), 0, D)
    return np.apply_along_axis(lambda a: np.convolve(np.pad(a, r, mode='edge'), k, 'valid'), 1, D)


def alias_rms(v1, v4, b1, b4, pad, sigma, erode=2):
    """Moire (low-band aliasing) of the lens pattern. D1 = variant - base at 1x; D4 = the same rendered at 4x and box
    filtered to 1x (16x the samples, the alias-free reference); both low-passed by a Gaussian (sigma px), where aliased
    fine stripes leave their beat and a well-sampled pattern agrees. Returns RMS and max of the low-band residual over the
    lens-zone pixels the pattern touches (eroded by `erode` px), and the full-band RMS (INFO)."""
    L = lambda r: luma(r[0])
    D1 = L(v1) - L(b1); h, w = D1.shape
    D4 = (L(v4) - L(b4))[:h * 4, :w * 4].reshape(h, 4, w, 4).mean((1, 3))
    m = box_mask(D1.shape, v1[1], pad) & ((np.abs(D1) > 0.5) | (np.abs(D4) > 0.5))
    if not m.any():
        return 0.0, 0.0, 0, 0.0
    y, x = np.nonzero(m); y0, y1, x0, x1 = y.min() - 8, y.max() + 9, x.min() - 8, x.max() + 9
    y0, x0 = max(0, y0), max(0, x0)
    mi = m.copy()                                            # interior: the lens outline (a filter-shape step) left out
    for _ in range(erode):
        mi[1:-1, 1:-1] &= mi[:-2, 1:-1] & mi[2:, 1:-1] & mi[1:-1, :-2] & mi[1:-1, 2:]
    if not mi.any():
        return 0.0, 0.0, 0, 0.0
    R = blur((D1 - D4)[y0:y1, x0:x1], sigma)[mi[y0:y1, x0:x1]]; F = (D1 - D4)[mi]; m = mi
    return float(np.sqrt(np.mean(R ** 2))), float(np.abs(R).max()), int(m.sum()), float(np.sqrt(np.mean(F ** 2)))


def cmd_flutes(out, controls):
    """Apply the R52-04 colour design to a built file; gates with controls (see foglamps.json)."""
    cfg = fl_cfg(); G = cfg['gate']; C = cfg['control']; out = Path(out); src = bpy.data.filepath
    rd = out.parent / (out.stem + '_flutes'); rd.mkdir(exist_ok=True); res = {}
    quick = 'quick' in controls
    st0 = mesh_state()
    if not quick:
        rb = fl_render(str(rd), 'base', G['diff_views'])
        ra = {v: (rb[v], fl_render(str(rd), 'base', [v], scale=4)[v]) for v in G['alias_views']}
        ra_off = {v: tuple(fl_render(str(rd), 'base_aaoff', [v], scale=k, aa='OFF')[v] for k in (1, 4)) for v in G['alias_views']}
    info, (idx, dark, clip) = apply_flutes(cfg); res['design'] = info
    print('INFO flutes', json.dumps(info), flush=True)
    st1 = mesh_state(); bad, moved = same_state(st0, st1)
    gate_line('colour_only', 'cand', f'objects changed {bad}, vertices moved {moved}', 'none', not bad and moved == 0)
    res['colour_only'] = dict(changed=bad, moved=moved, ok=not bad and moved == 0)
    # control: the same flutes as depth (dark flutes pushed back depth_mm) - must fail
    o = bpy.data.objects[LENS]; co0 = arr(o.data, 'vertices', 'co', len(o.data.vertices), k=3)
    vs = sorted({v for i in idx[dark & ~clip] for v in o.data.polygons[i].vertices})
    co = co0.copy(); co[vs, 0] += C['depth_mm']; o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
    badc, movedc = same_state(st0, mesh_state())
    gate_line('colour_only', 'depth', f'objects changed {badc}, vertices moved {movedc}', 'none', not badc and movedc == 0)
    gate_line('CONTROL', 'depth', 'must fail colour_only', 'fail', bool(badc or movedc)); res['depth_valid'] = bool(badc or movedc)
    o.data.vertices.foreach_set('co', co0.ravel()); o.data.update()
    assert not any(same_state(st0, mesh_state())), 'restore failed'
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True); print('SAVED', out, flush=True)
    if quick:
        rc = fl_render(str(rd), 'cand', ['photo-front'])
    else:
        rc = fl_render(str(rd), 'cand', G['diff_views'])
    # luma at photo-front
    def lstat(path, box):
        L = luma(path); x0, y0, x1, y1 = box; b = L[y0:y1, x0:x1]; return round(float(b.mean()), 1), round(float(b.std()), 1)
    res['luma'] = {}
    for tag, path in (('base', None if quick else rb['photo-front'][0]), ('cand', rc['photo-front'][0])):
        if path is None:
            continue
        mn, sd = lstat(path, G['lens_box']); imn, isd = lstat(path, G['inner_box'])
        ok = G['mean'][0] <= mn <= G['mean'][1] and sd >= G['std'] and isd >= G['inner_std']
        gate_line('lens_luma', tag, f'lens box mean {mn} std {sd}; inner mean {imn} std {isd} (photo {cfg["photo"]["lens_box"]}, '
                  f'inner {cfg["photo"]["inner"]})', f'mean {G["mean"]}, std >= {G["std"]}, inner std >= {G["inner_std"]}', ok)
        res['luma'][tag] = dict(box=[mn, sd], inner=[imn, isd], ok=ok)
        if tag == 'base':
            gate_line('CONTROL', 'base', 'flat lens must fail lens_luma', 'fail', not ok); res['flat_valid'] = not ok
    if quick:
        out.with_suffix('.flutes.json').write_text(json.dumps(res, indent=1)); return
    # aliasing at the whole-car views, against the 4x supersampled render
    res['alias'] = {}
    rc4 = {v: fl_render(str(rd), 'cand', [v], scale=4)[v] for v in G['alias_views']}
    for v in G['alias_views']:
        e = alias_rms(rc[v], rc4[v], *ra[v], G['alias_pad_px'], G['alias_sigma_px']); ok = e[0] <= G['alias_rms']
        gate_line('alias', f'cand {v}', f'low-band rms {e[0]:.2f} max {e[1]:.1f} over {e[2]} px (full-band rms {e[3]:.2f})', f'rms <= {G["alias_rms"]}', ok)
        res['alias'][v] = dict(rms=e[0], max=e[1], px=e[2], full=e[3], ok=ok)
    # controls (from the input file): the fine stripe (stripe_cells x 0.2 mm, high contrast) unfiltered (AA off) - must
    # fail; the same with the normal AA16 filter (INFO)
    bpy.ops.wm.open_mainfile(filepath=src)
    apply_flutes(cfg, stripe=(C['stripe_cells'], C['stripe_factors']))
    for aa, lab in (('OFF', 'stripe_raw'), ('16', 'stripe_aa16')):
        fail = False
        for v in G['alias_views']:
            r1 = fl_render(str(rd), lab, [v], aa=aa)[v]; r4 = fl_render(str(rd), lab, [v], scale=4, aa=aa)[v]
            e = alias_rms(r1, r4, *(ra_off[v] if aa == 'OFF' else ra[v]), G['alias_pad_px'], G['alias_sigma_px'])
            ok = e[0] <= G['alias_rms']; fail |= not ok
            (gate_line if aa == 'OFF' else lambda *a: print('INFO alias', *a[1:], flush=True))(
                'alias', f'{lab} {v}', f'low-band rms {e[0]:.2f} max {e[1]:.1f} over {e[2]} px (full-band rms {e[3]:.2f})', f'rms <= {G["alias_rms"]}', ok)
            res['alias'][f'{lab}_{v}'] = dict(rms=e[0], max=e[1], px=e[2], full=e[3], ok=ok)
        if aa == 'OFF':
            gate_line('CONTROL', lab, 'unfiltered fine stripe must fail alias', 'fail', fail); res['stripe_raw_valid'] = fail
    # diff map: changes only inside the fog-lamp zones (renderer spill <= spill levels)
    def diff(ra_, rb_, lab):
        worst = {}
        for v in G['diff_views']:
            A = luma(ra_[v][0], True); B = luma(rb_[v][0], True); d = np.abs(A - B).max(2)
            m = box_mask(d.shape, ra_[v][1], G['zone_pad_px'])
            worst[v] = [round(float(d[~m].max()), 1), int((d[~m] > G['spill']).sum()), round(float(d[m].max()), 1) if m.any() else 0.0]
        ok = all(w[0] <= G['spill'] for w in worst.values())
        gate_line('diff_zone', lab, f'per view [max outside, px > {G["spill"]} outside, max inside] {worst}', f'<= {G["spill"]} outside', ok)
        return worst, ok
    res['diff'] = diff(rb, rc, 'cand')
    bpy.ops.wm.open_mainfile(filepath=str(out))
    m = bpy.data.materials['Matte']; m.diffuse_color = tuple(min(1, c + C['matte_shift']) for c in m.diffuse_color[:3]) + (1,)
    rm = fl_render(str(rd), 'ctrl_matte', G['diff_views'])
    w, ok = diff(rb, rm, 'ctrl_matte'); res['diff_ctrl'] = w
    gate_line('CONTROL', 'ctrl_matte', 'bumper colour shift must fail diff_zone', 'fail', not ok); res['matte_valid'] = not ok
    res['all_pass'] = bool(res['colour_only']['ok'] and res['luma']['cand']['ok'] and res['diff'][1]
                           and all(res['alias'][v]['ok'] for v in G['alias_views'])
                           and all(res[k] for k in ('depth_valid', 'flat_valid', 'stripe_raw_valid', 'matte_valid')))
    print('ALL_PASS', res['all_pass'], flush=True)
    out.with_suffix('.flutes.json').write_text(json.dumps(res, indent=1, default=float))
    print('DONE flutes', flush=True)


# ---------------------------------------------------------------- flutes2 (R52-04 v2): one smooth lens texture
# Workbench (the study's renderer) does not evaluate shader nodes; with the TEXTURE colour type it shows the active image
# texture of each material (materials without one keep their flat colour). So v2 is one image on `Fog lens` through a
# new UV map: smooth sine flutes, a smooth reflector field with the hot spot, and clean-edged bright end clips. The
# image's mip pyramid is the distance fade: far views sample the averaged tone, close views the flutes.
def fl2_cfg():
    return json.loads(FLUTE_CFG.read_text())['flutes2']


def clip_lines(me, idx, s):
    """Per side: the two lines (point c, inward normal n, in (u, z)) fitted to the bright `Alloy` bezel ends."""
    names = [m.name for m in me.materials]
    mi = arr(me, 'polygons', 'material_index', len(me.polygons), np.int64)
    ctr = arr(me, 'polygons', 'center', len(me.polygons), k=3); al = ctr[mi == names.index('Alloy')]
    out = {}
    for sd in SIDES:
        A = al[np.sign(al[:, 1]) == sd][:, 1:] * [sd, 1]; mid = A[:, 0].mean(); out[sd] = []
        for end in (A[A[:, 0] < mid], A[A[:, 0] >= mid]):
            c = end.mean(0); t = np.linalg.svd(end - c)[2][0]; n = np.array([-t[1], t[0]])
            out[sd].append((c, n if (np.array([mid, c[1]]) - c).dot(n) > 0 else -n))
    return out


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def lin2srgb(c):
    c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)


def flute_texture(cfg, ext, lines, stripe=None):
    """sRGB pixels (H, W, 4) of the lens image: side +1 in the lower half, side -1 in the upper half; each half spans
    the side's field extent (u, z) plus pad_mm. stripe=pitch_mm: a hard 50 % square stripe instead (control)."""
    t = cfg['texel_mm']; pad = cfg['pad_mm']; F = cfg['field']; K = cfg['clip']
    base = np.array(bpy.data.materials['Fog lens'].diffuse_color[:3]); clipc = np.array(bpy.data.materials[K['material']].diffuse_color[:3])
    W = int(np.ceil(max(e[1] - e[0] for e in ext.values()) / t + 2 * pad / t))
    Hh = int(np.ceil(max(e[3] - e[2] for e in ext.values()) / t + 2 * pad / t))
    halves = []
    for sd in SIDES:
        u0, u1, z0, z1 = ext[sd]
        u = u0 - pad + (np.arange(W) + 0.5) * t; z = z0 - pad + (np.arange(Hh) + 0.5) * t
        U, Z = np.meshgrid(u, z); un = (U - u0) / (u1 - u0); zn = (Z - z0) / (z1 - z0)
        if stripe:
            fac = np.where(np.floor((U - u0) / (stripe / 2)) % 2 == 0, cfg['stripe_factors'][0], cfg['stripe_factors'][1]); w = 0 * U
        else:
            hot = np.exp(-((un - F['uc']) / F['su']) ** 2 - ((zn - F['zc']) / F['sz']) ** 2)
            fac = (F['dark'] + (F['hot'] - F['dark']) * hot) * (1 + cfg['amp'] * np.sin(2 * np.pi * (U - u0) / cfg['pitch_mm']))
            w = 0 * U
            for c, n in lines[sd]:
                d = (U - c[0]) * n[0] + (Z - c[1]) * n[1]
                w = np.maximum(w, 1 - smoothstep(K['width_mm'] + RIM / 2 - K['edge_mm'], K['width_mm'] + RIM / 2 + K['edge_mm'], d))
        col = (1 - w)[..., None] * (base * fac[..., None]) + w[..., None] * clipc
        halves.append(np.dstack([lin2srgb(col), np.ones_like(U), w]))
    px = np.concatenate(halves, 0)
    return px[..., :4], (W, Hh), px[..., 4]


FL2_CLIPW = [None]   # clip weight per texel of the last image (the smoothness mask leaves the clip bands out)


def apply_flutes2(cfg, stripe=None, closest=False):
    """UV map `flutes` on the `Fog lens` faces of fog_lens, one packed image on `Fog lens`, Workbench TEXTURE colour."""
    o = bpy.data.objects[LENS]; me = o.data
    idx, s, *_ = field_faces(me)
    lv = arr(me, 'loops', 'vertex_index', len(me.loops), np.int64)
    ls = arr(me, 'polygons', 'loop_start', len(me.polygons), np.int64); lt = arr(me, 'polygons', 'loop_total', len(me.polygons), np.int64)
    P = arr(me, 'vertices', 'co', len(me.vertices), k=3)
    loops = {sd: np.concatenate([np.arange(ls[i], ls[i] + lt[i]) for i in idx[s == sd]]) for sd in SIDES}
    ext = {}
    for sd in SIDES:
        Q = P[lv[loops[sd]]]; u = sd * Q[:, 1]; z = Q[:, 2]; ext[sd] = (u.min(), u.max(), z.min(), z.max())
    lines = clip_lines(me, idx, s)
    px, (W, Hh), clipw = flute_texture(cfg, ext, lines, stripe)
    t = cfg['texel_mm']; pad = cfg['pad_mm']
    uv = me.uv_layers.get('flutes') or me.uv_layers.new(name='flutes')
    me.uv_layers.active = uv; uv.active_render = True
    UV = np.zeros((len(me.loops), 2), np.float32)
    for k, sd in enumerate(SIDES):
        Q = P[lv[loops[sd]]]; u0, _, z0, _ = ext[sd]
        UV[loops[sd], 0] = (sd * Q[:, 1] - (u0 - pad)) / t / W
        UV[loops[sd], 1] = (k * Hh + (Q[:, 2] - (z0 - pad)) / t) / (2 * Hh)
    uv.data.foreach_set('uv', UV.ravel())
    im = bpy.data.images.get('Fog lens flutes')
    if im:
        bpy.data.images.remove(im)
    im = bpy.data.images.new('Fog lens flutes', W, 2 * Hh, alpha=False)
    im.colorspace_settings.name = 'sRGB'; im.pixels.foreach_set(px.ravel().astype(np.float32))
    im.update(); im.pack()
    m = bpy.data.materials['Fog lens']; m.use_nodes = True; nt = m.node_tree
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = im; tex.interpolation = 'Closest' if closest else 'Linear'
    tex.extension = 'EXTEND'
    uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'flutes'; nt.links.new(uvn.outputs['UV'], tex.inputs['Vector'])
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.nodes.active = tex
    bpy.context.scene.display.shading.color_type = 'TEXTURE'
    for scr in bpy.data.screens:  # the saved solid viewports show the image too, so the file opens with the flutes
        for area in scr.areas:
            for sp in area.spaces:
                if sp.type == 'VIEW_3D' and sp.shading.color_type == 'MATERIAL':
                    sp.shading.color_type = 'TEXTURE'
    FL2_CLIPW[0] = clipw
    return dict(faces=int(len(idx)), image=[W, 2 * Hh], texel_mm=t, pitch_mm=stripe or cfg['pitch_mm'],
                ext={str(k): [round(float(x), 3) for x in v] for k, v in ext.items()})


def fl_closeups(outdir, tag, cfg):
    """1:1 lens close-ups (fixed cameras from foglamps.json); returns {name: path}."""
    sc = bpy.context.scene; cam0, w0, h0, aa0 = sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.display.render_aa
    sc.display.render_aa = '16'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    saved = [(m.name, m.frame, m.camera) for m in sc.timeline_markers]
    for m in list(sc.timeline_markers):
        sc.timeline_markers.remove(m)
    out = {}
    for nm, c in cfg['closeups'].items():
        d = bpy.data.cameras.new(nm); o = bpy.data.objects.new(nm, d); sc.collection.objects.link(o); o.location = c['loc']
        o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (Vector(c['target']) - Vector(c['loc'])).to_track_quat('-Z', 'Y')
        d.lens = c['lens']; d.clip_start = 1; d.clip_end = 2000; sc.camera = o
        sc.render.resolution_x, sc.render.resolution_y = c['size']; sc.render.filepath = f'{outdir}/{tag}_{nm}.png'
        bpy.ops.render.render(write_still=True); out[nm] = sc.render.filepath
        bpy.data.objects.remove(o, do_unlink=True); bpy.data.cameras.remove(d)
    sc.camera, sc.display.render_aa = cam0, aa0; sc.render.resolution_x, sc.render.resolution_y = w0, h0
    for name, f, c in saved:
        m = sc.timeline_markers.new(name, frame=f); m.camera = c
    return out


def smooth_metric(path, mask, cfg):
    """On a 1:1 close-up: share of adjacent-pixel luma steps > step inside the field mask, and the longest horizontal run
    of vertical steps > run_step (an axis-aligned block edge; the flutes run near-vertical, so a smooth field has none)."""
    S_ = cfg['smooth']; L = luma(path); m = mask
    dx = np.abs(np.diff(L, axis=1)); mx = m[:, 1:] & m[:, :-1]
    dy = np.abs(np.diff(L, axis=0)); my = m[1:, :] & m[:-1, :]
    steps = np.r_[dx[mx], dy[my]]; frac = float((steps > S_['step']).mean())
    e = (dy > S_['run_step']) & my; run = 0
    for row in e:
        r = np.diff(np.r_[0, row.astype(np.int8), 0]); st, en = np.nonzero(r == 1)[0], np.nonzero(r == -1)[0]
        if len(st):
            run = max(run, int((en - st).max()))
    return frac, run, int(m.sum()), float(np.percentile(steps, 99.5))


def cmd_flutes2(out, controls):
    """R52-04 v2 on a built file: smooth one-image lens; gates with controls (foglamps.json flutes2 + flutes.gate)."""
    cfg = fl2_cfg(); G = fl_cfg()['gate']; C = fl_cfg()['control']; out = Path(out); src = bpy.data.filepath
    rd = out.parent / (out.stem + '_flutes2'); rd.mkdir(exist_ok=True); res = {}
    quick = 'quick' in controls
    st0 = mesh_state()
    if not quick:
        rb = fl_render(str(rd), 'base', G['diff_views'])
        ra = {v: (rb[v], fl_render(str(rd), 'base', [v], scale=4)[v]) for v in G['alias_views']}
        ra_off = {v: tuple(fl_render(str(rd), 'base_aaoff', [v], scale=k, aa='OFF')[v] for k in (1, 4)) for v in G['alias_views']}
        cb = fl_closeups(str(rd), 'base', cfg)
    info = apply_flutes2(cfg); res['design'] = info; print('INFO flutes2', json.dumps(info), flush=True)
    st1 = mesh_state(); bad, moved = same_state(st0, st1)
    gate_line('colour_only', 'cand', f'objects changed {bad}, vertices moved {moved}', 'none', not bad and moved == 0)
    res['colour_only'] = dict(changed=bad, moved=moved, ok=not bad and moved == 0)
    o = bpy.data.objects[LENS]; co0 = arr(o.data, 'vertices', 'co', len(o.data.vertices), k=3)
    idx = field_faces(o.data)[0]; vs = sorted({v for i in idx[::3] for v in o.data.polygons[i].vertices})
    co = co0.copy(); co[vs, 0] += C['depth_mm']; o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
    badc, movedc = same_state(st0, mesh_state())
    gate_line('colour_only', 'depth', f'objects changed {badc}, vertices moved {movedc}', 'none', not badc and movedc == 0)
    gate_line('CONTROL', 'depth', 'must fail colour_only', 'fail', bool(badc or movedc)); res['depth_valid'] = bool(badc or movedc)
    o.data.vertices.foreach_set('co', co0.ravel()); o.data.update()
    assert not any(same_state(st0, mesh_state())), 'restore failed'
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True); print('SAVED', out, flush=True)
    rc = fl_render(str(rd), 'cand', ['photo-front'] if quick else G['diff_views'])
    cc = fl_closeups(str(rd), 'cand', cfg)
    def lstat(path, box):
        L = luma(path); x0, y0, x1, y1 = box; b = L[y0:y1, x0:x1]; return round(float(b.mean()), 1), round(float(b.std()), 1)
    res['luma'] = {}
    for tag, path in (('base', None if quick else rb['photo-front'][0]), ('cand', rc['photo-front'][0])):
        if path is None:
            continue
        mn, sd = lstat(path, G['lens_box']); imn, isd = lstat(path, G['inner_box'])
        ok = G['mean'][0] <= mn <= G['mean'][1] and sd >= G['std'] and isd >= G['inner_std']
        gate_line('lens_luma', tag, f'lens box mean {mn} std {sd}; inner mean {imn} std {isd}',
                  f'mean {G["mean"]}, std >= {G["std"]}, inner std >= {G["inner_std"]}', ok)
        res['luma'][tag] = dict(box=[mn, sd], inner=[imn, isd], ok=ok)
        if tag == 'base':
            gate_line('CONTROL', 'base', 'flat lens must fail lens_luma', 'fail', not ok); res['flat_valid'] = not ok
    # smoothness at 1:1: field mask from a render with the image painted pure red, the clip bands and their soft edge
    # (clip weight > 0.001) black
    S_ = cfg['smooth']
    im = bpy.data.images['Fog lens flutes']; W, H = im.size
    q = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(q); q = q.reshape(H, W, 4)
    isclip = FL2_CLIPW[0] > 0.001
    mk = np.zeros_like(q); mk[..., 3] = 1; mk[~isclip, 0] = 1; im.pixels.foreach_set(mk.ravel()); im.update()
    cm = fl_closeups(str(rd), 'mask', cfg); im.pixels.foreach_set(q.ravel()); im.update()
    masks = {}
    for nm, path in cm.items():
        R = luma(path, True); m = (R[..., 0] > 150) & (R[..., 1] < 60) & (R[..., 2] < 60)
        for _ in range(S_['erode']):
            m[1:-1, 1:-1] &= m[:-2, 1:-1] & m[2:, 1:-1] & m[1:-1, :-2] & m[1:-1, 2:]
        masks[nm] = m
    def smooth_gate(paths, lab):
        r = {nm: smooth_metric(paths[nm], masks[nm], cfg) for nm in paths}
        ok = all(f <= S_['frac'] and run <= S_['run_px'] for f, run, _, _ in r.values())
        gate_line('smooth', lab, ' '.join(f'{nm}: steps>{S_["step"]} {100 * f:.2f}% , block-edge run {run} px, p99.5 step {p:.1f} over {n} px'
                                          for nm, (f, run, n, p) in r.items()),
                  f'<= {100 * S_["frac"]:.2f}% and run <= {S_["run_px"]} px', ok)
        return r, ok
    res['smooth'] = smooth_gate(cc, 'cand')
    if quick:
        out.with_suffix('.flutes2.json').write_text(json.dumps(res, indent=1, default=float)); return
    res['alias'] = {}
    rc4 = {v: fl_render(str(rd), 'cand', [v], scale=4)[v] for v in G['alias_views']}
    for v in G['alias_views']:
        e = alias_rms(rc[v], rc4[v], *ra[v], G['alias_pad_px'], G['alias_sigma_px']); ok = e[0] <= G['alias_rms']
        gate_line('alias', f'cand {v}', f'low-band rms {e[0]:.2f} max {e[1]:.1f} over {e[2]} px (full-band rms {e[3]:.2f})', f'rms <= {G["alias_rms"]}', ok)
        res['alias'][v] = dict(rms=e[0], max=e[1], px=e[2], full=e[3], ok=ok)
    # control: v1 (hard per-face greys) on the same input must fail smoothness
    bpy.ops.wm.open_mainfile(filepath=src); apply_flutes(fl_cfg())
    res['smooth_v1'] = smooth_gate(fl_closeups(str(rd), 'v1', cfg), 'v1')
    gate_line('CONTROL', 'v1', 'hard face greys must fail smooth', 'fail', not res['smooth_v1'][1]); res['v1_valid'] = not res['smooth_v1'][1]
    # controls: the unfiltered fine stripe (face stripe, AA off) must fail alias; INFO: the same pitch as a hard image
    # stripe without mip filtering (Closest)
    bpy.ops.wm.open_mainfile(filepath=src)
    apply_flutes(fl_cfg(), stripe=(C['stripe_cells'], C['stripe_factors']))
    fail = False
    for v in G['alias_views']:
        r1 = fl_render(str(rd), 'stripe_raw', [v], aa='OFF')[v]; r4 = fl_render(str(rd), 'stripe_raw', [v], scale=4, aa='OFF')[v]
        e = alias_rms(r1, r4, *ra_off[v], G['alias_pad_px'], G['alias_sigma_px']); ok = e[0] <= G['alias_rms']; fail |= not ok
        gate_line('alias', f'stripe_raw {v}', f'low-band rms {e[0]:.2f} max {e[1]:.1f} over {e[2]} px (full-band rms {e[3]:.2f})', f'rms <= {G["alias_rms"]}', ok)
        res['alias'][f'stripe_raw_{v}'] = dict(rms=e[0], px=e[2], ok=ok)
    gate_line('CONTROL', 'stripe_raw', 'unfiltered fine stripe must fail alias', 'fail', fail); res['stripe_raw_valid'] = fail
    bpy.ops.wm.open_mainfile(filepath=src); apply_flutes2(cfg, stripe=cfg['pitch_mm'], closest=True)
    for v in G['alias_views']:
        r1 = fl_render(str(rd), 'imgstripe_closest', [v])[v]; r4 = fl_render(str(rd), 'imgstripe_closest', [v], scale=4)[v]
        e = alias_rms(r1, r4, *ra[v], G['alias_pad_px'], G['alias_sigma_px'])
        print('INFO alias', f'imgstripe_closest {v}', f'low-band rms {e[0]:.2f} over {e[2]} px', flush=True)
        res['alias'][f'imgstripe_closest_{v}'] = dict(rms=e[0], px=e[2])
    def diff(ra_, rb_, lab):
        worst = {}
        for v in G['diff_views']:
            A = luma(ra_[v][0], True); B = luma(rb_[v][0], True); d = np.abs(A - B).max(2)
            m = box_mask(d.shape, ra_[v][1], G['zone_pad_px'])
            worst[v] = [round(float(d[~m].max()), 1), int((d[~m] > G['spill']).sum()), round(float(d[m].max()), 1) if m.any() else 0.0]
        ok = all(w[0] <= G['spill'] for w in worst.values())
        gate_line('diff_zone', lab, f'per view [max outside, px > {G["spill"]} outside, max inside] {worst}', f'<= {G["spill"]} outside', ok)
        return worst, ok
    res['diff'] = diff(rb, rc, 'cand')
    bpy.ops.wm.open_mainfile(filepath=str(out))
    m = bpy.data.materials['Matte']; m.diffuse_color = tuple(min(1, c + C['matte_shift']) for c in m.diffuse_color[:3]) + (1,)
    w, ok = diff(rb, fl_render(str(rd), 'ctrl_matte', G['diff_views']), 'ctrl_matte'); res['diff_ctrl'] = w
    gate_line('CONTROL', 'ctrl_matte', 'bumper colour shift must fail diff_zone', 'fail', not ok); res['matte_valid'] = not ok
    res['all_pass'] = bool(res['colour_only']['ok'] and res['luma']['cand']['ok'] and res['diff'][1] and res['smooth'][1]
                           and all(res['alias'][v]['ok'] for v in G['alias_views'])
                           and all(res[k] for k in ('depth_valid', 'flat_valid', 'stripe_raw_valid', 'matte_valid', 'v1_valid')))
    print('ALL_PASS', res['all_pass'], flush=True)
    out.with_suffix('.flutes2.json').write_text(json.dumps(res, indent=1, default=float))
    print('DONE flutes2', flush=True)


if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]
    if a[0] == 'build':
        cmd_build(a[1], a[2:])
    elif a[0] == 'measure':
        hl = {s: lens_outline(s) for s in SIDES}
        for s in SIDES:
            print('MEASURE', json.dumps(measure('file', s, hl[s]), default=str), flush=True)
    elif a[0] == 'flutes':
        cmd_flutes(a[1], a[2:])
    elif a[0] == 'flutes2':
        cmd_flutes2(a[1], a[2:])
    elif a[0] == 'render':
        cmd_render(a[1], a[2], alpha=len(a) > 3 and a[3] == 'alpha')
    else:
        sys.exit('usage: build OUT.blend [present] [hole] [v1=V1.blend] [quick] | measure | render OUTDIR TAG [alpha] | '
                 'flutes OUT.blend [quick] | flutes2 OUT.blend [quick]')
