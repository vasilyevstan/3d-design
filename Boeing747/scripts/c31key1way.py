"""C31b G-KEY-1WAY (D-C31b-KEY1W): the seam key goes in one way only.

Key: centred asymmetric octagon (KEY_Y 0; W 14.0, H 17.2, flat top KEY_TOP_FLAT 12.0, pointed underneath with the 0.8 bottom flat), so
it has no 180 deg symmetry: rolled about the barrel axis no free translation re-seats it.  Frame: aircraft y, z about (0, KEY_Z).

Rows (all must hold):
  CAD 0 deg fit, every station: the male section lies inside the receiver hole at the same station; full section (s <= KEY_LEN)
          minimum clearance and the per-side horizontal clearance at z = KEY_Z both 0.08-0.15; lead (s > KEY_LEN) inside >= 0.08.
          Stations (C02): every distinct vertex x of the Fuselage_Fore / Fuselage_Aft meshes in [X_CUT - 0.05, X_CUT + 18.8] (each
          sectioned EPS 0.002 either side), the midpoints between neighbours, and the C31 fixed stations; s <= 0 has no receiver.
  CAD wall, every station outside the vent band: the receiver hole >= SLEEVE_OFF 1.5 inside the section outline.
  CAD coaxial (C31 rows): rolled 180 deg about (0, KEY_Z) the tip (s 18.7) and every fixed station overlap the mouth (s 0.05)
          by >= 2.0; 90 / 270 deg tip >= 1.0 (seam_check overlap: deepest male vertex outside the hole).
  CAD free-approach sweep: g(theta) = min over (dy, dz) in [-6, 6]^2 of the deepest point of the rolled male section outside the
          receiver mouth section (reliefs included).  Certified lower bounds over each roll band:
            sampled min - h/sqrt2 - R*dtheta/2 - s/2 - 2.5*PX
          (h translation step, dtheta roll step, R the largest male radius about the roll axis, s = 0.02 boundary spacing,
          PX = 0.01 the distance raster; the raster term covers the pixel rounding of the male point, PX/sqrt2, and of the hole
          edge, <= 1.71 PX for interior angles >= 90 deg; checked against exact shapely distances at the band minima).
          Sampling: roll every 1 deg, bisected where needed; translation every 0.10, refined by branch and bound to 0.05 / 0.02 /
          0.01 around nodes that could fall below the need; male boundary every 0.02.
            full section (s = KEY_LEN - 0.01):  |theta| >= 2 deg > 0;  5-355 >= 0.10;  20-340 >= 1.00;  160-200 >= 1.30
            tip section (s 18.7) at 180 deg >= 0.50
  Deposited (P1 Fuselage_Fore vs P2 Fuselage_Aft; P7 PJS_fore vs PJS_aft): course material envelopes = per course the analytic
          chord of every road capsule (width-true, round caps) on the line x = station; the male's outer extent per course, the
          receiver's free span around the key centre per course.
          0 deg, every station: per-side clearance on the vertical-flat rows (z - KEY_Z in [vflat lo + 0.2, vflat hi - 0.2]) 0.08-0.15
          (full section, s >= s_m) / >= 0.08 (lead, and the mouth corner s < s_m); stations = every road-segment endpoint x of
          both objects' key-window roads in [X_CUT - 0.05, X_CUT + 18.8], the midpoints and the fixed stations.
          D-C31b-KEY1W-MO: s_m = the receiver pocket-wall roads' first (mouth-side) endpoint, max over course and side, must be
          <= 0.25 (the face bead's round outside corner is a lead-in); stations before the receiver's first bead (no receiver
          material, s < s_face + 0.005) skip with the reason; a male row with no bracketing receiver course fails.
          coaxial: tip (s 18.5) rolled 180 deg overlaps the mouth (s 0.5) by >= 2.0, every full station >= 2.0; 90 / 270 tip >= 1.0.
          The upper bound applies only to the running flats at s_m <= s <= KEY_LEN; the tip lead (s > KEY_LEN) is its own
          inside >= 0.08 clause, separate from the MO exception.
          full-section exclusion (D-C31b-KEY1W-COV C02.1), the same row, at every deposited station plus the six G5 stations,
          over every course of both halves (the cap-extrema key / pocket courses included): every road crossing the plane gives
          its bead section - a capsule (stadium) of the packed road width w and height h, round flanks, in the course's own band
          [top - h, top]; nothing is filled across gaps between beads; the halves' courses are compared wherever their bands
          overlap (no layer alignment assumed).  (a) male bead / receiver bead common area <= 1e-6 mm2; (b) the male's filled
          section (bead union, interior holes filled) has <= 1e-6 mm2 outside the receiver void that contains the key centre (the
          void = a window around the male section and the centre + 1.0, less the receiver beads).  Logged: min separation with
          station, y, z and the course pair.  INFO: the same with slab beads (full-width rectangles) at the G5 stations.
          free sweep (male stations 1, 4, 8, 12, 16, 17.5; every one must hold): 20-340 >= 0.70; 160-200 >= 1.00; tip at 180 >= 0.30.
  CAD stations (D-C31b-KEY1W-COV C02.2 / COV2): each exact vertex x (rounded 1e-7), one-sided sections at x +- 1e-4, x +- 0.002 and
          the midpoints.  No station plane is moved: at each exact vertex x_v the station clearance is the least of the running fits
          of the one-sided sections at x_v -+ 1e-9 and the on-plane geometry measured explicitly - every mesh vertex within 1e-7 of
          x_v as a point and every in-plane edge as a segment, receiver features against the male section and male features
          against the receiver hole at each side (D-C31b-KEY1W-COV2).  The seam plane (the float32 butt faces at s 5e-7) is taken on
          its aft side only: the fore butt face is the mating face, as the s <= 0 skip.
Controls (must FAIL, each names its row): K1W-c1 main 8caf095 STLs; K1W-c1b run57 C31b STLs (KEY_Y +1.5: the +3.0 lateral
re-seat; its coaxial tip row passes); K1W-c2 main plates 1/2/7 deposited; K1W-c3' ship CAD with KEY_TOP_FLAT 8.0; K1W-c4 receiver
closed by 0.10; K1W-c5 hole moved +10.5 y; K1W-c6 receiver lip x +5.8..+6.2, y -7.15..-6.70, z 32.75..33.55 (0.4 into the
clearance, a between-station: CAD 0 deg row); K1W-c7 the same lip as a 0.4 road in a P2 receiver course (deposited 0 deg row);
MO-c1 P2 pocket-wall roads moved out 0.06 (band); MO-c2 their first endpoint at s 0.60 (s_m); MO-c3 one P2 course deleted for
s 3-4 (no receiver rows); MO-c3b one P2 wall road deleted for s 3-4 (band: the next perimeter bounds the row).
D-C31b-KEY1W-COV, on KIT and PJS31, each must FAIL the exclusion clause at stations within x +5.6..+6.4: COV-c1 the validator's
lower-flank receiver bead (0.40 x h, x +5.8..+6.2, y = wall + 0.10 at the course nearest z-KZ -5.5, joined to the wall; (a));
COV-c2 the same bead on the pocket roof over the male top flat, y -3 ((a)); COV-c3 on the pocket floor under the bottom flat, y 0
((a)); COV-c4 a receiver bead along x in a real interior lane of the shipped male (between its solid infill and inner wall),
searched over the key courses outside the vertical-flat rows, widths 0.40..0.20, >= 0.02 plan clearance from every male road
whose band meets it, and verified on the bead model before use ((b) only, a <= 1e-6).  COV-c5 the
validator's CAD prism (base x +6.127..+6.133 at y -7.115, apex x +6.130 / y -7.065, z 32.75..33.55) joined to the left wall:
CAD 0 deg fit row, reading the true apex 0.0650 +- 0.0003 < 0.08; the pre-C02.2 station set is reported beside it.  COV-c6
(D-C31b-KEY1W-COV2) the validator's narrow prism (base x +6.12985..+6.13015 at y -7.140, apex x +6.130 / y -7.076, z
32.75..33.55) joined to the left wall: CAD 0 deg fit row at its exact apex x only, reading 0.0760 +- 0.0003 < 0.08; the pre-COV2
kernel (plane moved +1e-5, 0.0803) and the nearest non-exact station are reported beside it.
usage: c31key1way.py STL_DIR P1 P2 P7 SLICE_JSON CTL_STL_DIR CTL_PACK CTL_SLICE_JSON OUT_JSON --c1b=STL_DIR --c3=STL_DIR
"""
import argparse
import glob
import json
import math
import os
import struct
import sys
import time
from pathlib import Path

import numpy as np
import shapely as sh
from scipy import ndimage as ndi
from shapely import affinity
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import linemerge, unary_union

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30paths as P  # noqa: E402


X, KZ = G.X_CUT, G.KEY_Z
LO, HI = 0.08, 0.15                       # G5 band per side
BLOCK180, BLOCK90, WALL = 2.0, 1.0, G.SLEEVE_OFF
MALE_S = [0.3, 1.0, 4.0, 8.0, 12.0, 16.0, 17.5, 18.0, 18.4, 18.7]
TIP_CAD, MOUTH_CAD = 18.7, 0.05
TIP_DEP, MOUTH_DEP = 18.5, 0.5
FULL_CAD = G.KEY_LEN - 0.01
DEP_FULL = [1.0, 4.0, 8.0, 12.0, 16.0, 17.5]
S_LO, S_HI, EPS = -0.05, 18.8, 0.002
EPS_X = 1e-4                                 # C02.2: one-sided sections at each exact vertex x (D-C31b-KEY1W-COV)
SIDE_X, ON_TOL, ON_EXACT = 1e-9, 1e-7, 1e-12  # COV2: one-sided limits x_v -+ 1e-9; on-plane vertices / edges |x - x_v| < 1e-7
SEAM_TOL = 2e-5                              # COV2: the seam plane = a vertex x within 2e-5 of X_CUT (float32 ulp 3.05e-5 at x 264)
PRISM = dict(xy=((6.127, -7.115), (6.133, -7.115), (6.130, -7.065)), z=(32.75, 33.55))   # COV-c5 (validator cad_apex), joined to the left wall
PRISM6 = dict(xy=((6.12985, -7.140), (6.13015, -7.140), (6.130, -7.076)), z=(32.75, 33.55))  # COV-c6 (validator thin apex, D-C31b-KEY1W-COV2)
COV5_T, COV6_T, COV_TOL = 0.0650, 0.0760, 0.0003  # the true apex clearances the controls must read
VENT = (G.REC_DEPTH - 0.9 - G.VENT_D / 2 - 0.3, G.REC_DEPTH + 0.1)     # the O1.2 vent band (merges the hole into the belly)
VF = G.hex_vflat()
VROWS = (VF[0] + 0.2, VF[1] - 0.2)        # deposited 0 deg rows: the vertical flats less 0.2
# free sweep
PX, EXT, TR, BND = 0.01, 19.5, 6.0, 0.02
HPX = (10, 5, 2, 1)
DTH_MIN = 1.0 / 256
SLACK0 = BND / 2 + 2.5 * PX               # s/2 (conservative: the sampled boundary max is already a lower bound) + raster
                                           # (male pixel rounding PX/sqrt2 + hole edge <= 1.71 PX at interior angles >= 90 deg)
CAD_BANDS = [("|theta|>=2", 2, 358, 0.0, True), ("5-355", 5, 355, 0.10, False), ("20-340", 20, 340, 1.00, False),
             ("160-200", 160, 200, 1.30, False)]
CAD_TIP = 0.50
DEP_BANDS = [("20-340", 20, 340, 0.70, False), ("160-200", 160, 200, 1.00, False)]
DEP_TIP = 0.30
LIP = dict(x=(5.8, 6.2), y=(-7.15, -6.70), z=(KZ - 0.41, KZ + 0.39))   # K1W-c6 / c7 (validator C02 lip on the new flank)

LINES, RES, NFAIL, OPEN = [], {}, [0], []
T0 = time.time()


def gate(name, ok, msg):
    s = f"GATE {name}: {'PASS' if ok else 'FAIL'} {msg}"
    LINES.append(s); print(s, flush=True)
    if not ok:
        NFAIL[0] += 1
    return ok


def control(name, failed, msg):
    s = f"CONTROL {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if failed else 'CONTROL DID NOT FAIL'} {msg}"
    LINES.append(s); print(s, flush=True)
    if not failed:
        NFAIL[0] += 1
    return failed


def info(name, msg):
    s = f"INFO {name}: {msg}"
    LINES.append(s); print(s, flush=True)


def tick(msg):
    print(f"  [{time.time() - T0:7.1f}s] {msg}", flush=True)


# ------------------------------------------------------------------ CAD sections (seam_check.py method, vectorised)
def load_stl(path):
    b = open(path, "rb").read(); n = struct.unpack("<I", b[80:84])[0]
    assert 84 + 50 * n == len(b), path
    a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")]))
    return a["v"].reshape(-1, 3, 3).astype(float)


def box_mesh(x0, x1, y0, y1, z0, z1):
    v = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    f = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]
    return v[np.array(f)]


def section(T, x):
    """even-odd section of triangle soup T at plane x.  The requested plane is never moved (D-C31b-KEY1W-COV2): a plane that
    carries a vertex exactly (|d| < ON_EXACT) has no unique open section, so it returns the closed solid's section, the union of
    the two one-sided limits at x -+ SIDE_X (cad_fit evaluates exact vertex stations explicitly: one-sided fits plus the on-plane
    vertices and edges, cad_station)."""
    d = T[:, :, 0] - x
    if np.any(np.abs(d) < ON_EXACT):
        return unary_union([section(T, x - SIDE_X), section(T, x + SIDE_X)])
    k = (d.min(1) < 0) & (d.max(1) > 0)
    T, d = T[k], d[k]
    if not len(T):
        return Polygon()
    pts, msk = [], []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        m = d[:, i] * d[:, j] < 0
        neg = d[:, i] < 0                    # canonical edge direction (negative end first): both triangles of an edge give
        dn = np.where(neg, d[:, i], d[:, j]); dp = np.where(neg, d[:, j], d[:, i])     # bit-identical points, so rings close
        Vn = np.where(neg[:, None], T[:, i, 1:], T[:, j, 1:]); Vp = np.where(neg[:, None], T[:, j, 1:], T[:, i, 1:])
        t = np.where(m, dn / np.where(m, dn - dp, 1.0), 0.0)
        pts.append(Vn + t[:, None] * (Vp - Vn)); msk.append(m)
    M = np.stack(msk, 1); Pp = np.stack(pts, 1)
    ok = M.sum(1) == 2
    M, Pp = M[ok], Pp[ok]
    first = np.argmax(M, 1); second = 2 - np.argmax(M[:, ::-1], 1)
    raw = np.stack([Pp[np.arange(len(Pp)), first], Pp[np.arange(len(Pp)), second]], 1)

    def merge(seg):
        seg = seg[np.abs(seg[:, 0] - seg[:, 1]).sum(1) > 0]
        rings = linemerge(list(sh.linestrings(seg)))
        gs = list(rings.geoms) if hasattr(rings, "geoms") else [rings]
        return gs, sum(not g.is_closed for g in gs)
    gs, nop = merge(np.round(raw, 6))
    if nop:     # a plane within ~1e-6 of a tangent vertex (the one-sided limits x_v -+ SIDE_X) leaves a sliver thinner than the
        gs2, nop2 = merge(raw)      # 1e-6 rounding, which pinches into a node: the rings are traced on the unrounded canonical
        if not nop2:                # points (bit-identical across shared edges), then put on the same 1e-6 grid as every other
            gs, nop = [sh.linestrings(np.round(np.asarray(g.coords), 6)) for g in gs2], 0     # section (the sliver collapses to
                                    # a spike that make_valid drops); the rounded linework is kept unless this closes
    shape = Polygon()
    for g in gs:
        if not g.is_closed:
            OPEN.append(round(x - X, 5))
            continue
        if len(g.coords) >= 4:       # closed rings; a self-touching ring (skin meets a feature) is split by make_valid
            pg = Polygon(g.coords)
            pg = pg if pg.is_valid else unary_union([q for q in parts(sh.make_valid(pg)) if q.geom_type in ("Polygon", "MultiPolygon")])
            shape = shape.symmetric_difference(pg)
    return shape


def parts(g):
    return [p for p in (list(g.geoms) if hasattr(g, "geoms") else [g]) if not p.is_empty]


class Cad:
    def __init__(self, d, ky=0.0, label=""):
        self.label, self.ky = label, ky
        lo, hi = X + S_LO - 1.0, X + 21.0
        cut = lambda T: T[(T[:, :, 0].max(1) >= lo) & (T[:, :, 0].min(1) <= hi)]
        self.F = [cut(load_stl(p)) for p in sorted(glob.glob(f"{d}/Fuselage_Fore_*.stl"))]
        self.A = [cut(load_stl(p)) for p in sorted(glob.glob(f"{d}/Fuselage_Aft_*.stl"))]
        assert self.F and self.A, d
        self._c = {}
        self.c = Point(ky, KZ)

    def sec(self, half, s):
        k = (half, round(s, 7))
        if k not in self._c:
            self._c[k] = unary_union([section(T, X + s) for T in (self.F if half == "F" else self.A)])
        return self._c[k]

    def sec_x(self, half, x):
        """the section at the exact plane x (absolute; cad_station's one-sided limits x_v -+ SIDE_X)."""
        k = (half, "x", float(x))
        if k not in self._c:
            self._c[k] = unary_union([section(T, x) for T in (self.F if half == "F" else self.A)])
        return self._c[k]

    def male(self, s):
        M = self.sec("F", s)
        return unary_union([g for g in parts(M) if g.distance(self.c) < 1.0])

    def male_x(self, x):
        M = self.sec_x("F", x)
        return unary_union([g for g in parts(M) if g.distance(self.c) < 1.0])

    def vertex_s(self, extra=()):
        V = np.concatenate([T[:, :, 0].ravel() for T in list(self.F) + list(self.A) + list(extra)])
        v = np.unique(np.round(V[(V >= X + S_LO - 1e-9) & (V <= X + S_HI + 1e-9)] - X, 7))
        return v

    def vertex_x(self, extra=()):
        """the exact (unrounded) vertex x in the station window, sorted unique (cad_fit's exact vertex stations)."""
        V = np.concatenate([T[:, :, 0].ravel() for T in list(self.F) + list(self.A) + list(extra)])
        return np.unique(V[(V >= X + S_LO - 1e-6) & (V <= X + S_HI + 1e-6)])


def stations_from(vs, fixed, exact=True):
    """each vertex x: the exact plane (cad_fit evaluates it as an exact vertex station: one-sided x_v -+ 1e-9 plus the on-plane
    vertices and edges, D-C31b-KEY1W-COV2), one-sided x +- EPS_X and x +- EPS;
    the midpoints between neighbouring vertex x; the fixed stations.  exact=False: the pre-C02.2 set (x +- EPS, midpoints)."""
    st = set(fixed)
    for v in vs:
        st |= {round(v - EPS, 5), round(v + EPS, 5)}
        if exact:
            st |= {round(float(v), 7), round(v - EPS_X, 7), round(v + EPS_X, 7)}
    for a, b in zip(vs[:-1], vs[1:]):
        st.add(round((a + b) / 2, 7 if exact else 5))
    return sorted(s for s in st if S_LO <= s <= S_HI)


def prism_mesh(xy, z):
    V = np.array([[X + a, b, zz] for zz in z for a, b in xy], float)
    F = [[0, 2, 1], [3, 4, 5], [0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4], [2, 0, 3], [2, 3, 5]]
    return V[np.array(F)]


def hole_at(sec, pt):
    """the receiver: the interior ring around pt; in the vent band (the O1.2 vent opens the pocket floor into the belly) the empty
    region around pt clipped to the receiver's own z band (relief bottom .. relief top), which cuts the vent tube off."""
    hs = [Polygon(r) for g in parts(sec) for r in g.interiors if Polygon(r).contains(pt)]
    if hs:
        return hs[0]
    b = G.KEY_H / 2 + G.REC_GAP + G.REC_RELIEF + 0.02
    loc = sbox(pt.x - 12, pt.y - 12, pt.x + 12, pt.y + 12).difference(sec)
    hs = [g for g in parts(loc) if g.contains(pt)]
    if not hs:
        return None
    h = hs[0].intersection(sbox(pt.x - 12, pt.y - b, pt.x + 12, pt.y + b))
    h = [g for g in parts(h) if g.contains(pt)]
    return Polygon(h[0].exterior) if h and h[0].bounds[0] > pt.x - 11.9 and h[0].bounds[2] < pt.x + 11.9 else None


def overlap(R, H):
    """seam_check overlap: deepest vertex of R outside H, distance to H's outline (0 when R lies inside H)."""
    if R.within(H):
        return 0.0
    pts = [Point(c) for g in parts(R) for c in np.asarray(g.exterior.coords)]
    out = [H.boundary.distance(p) for p in pts if not H.contains(p)]
    if out:
        return max(out)
    hv = [Point(c) for g in parts(H) for c in np.asarray(g.exterior.coords)]
    return max((R.boundary.distance(p) for p in hv if R.contains(p)), default=0.0)


def hchord_clear(M, H, z):
    ln = sbox(-40, z - 1e-4, 40, z + 1e-4)
    mb, hb = M.intersection(ln).bounds, H.intersection(ln).bounds
    if not mb or not hb or len(mb) < 4 or len(hb) < 4:
        return (float("nan"), float("nan"))
    return round(mb[0] - hb[0], 4), round(hb[2] - mb[2], 4)


# ------------------------------------------------------------------ free-approach sweep (certified)
def boundary_pts(poly, step=BND):
    out = []
    for g in parts(poly):
        for ring in [g.exterior] + list(g.interiors):
            c = np.asarray(ring.coords)
            for p, q in zip(c[:-1], c[1:]):
                L = float(np.hypot(*(q - p))); m = max(1, int(math.ceil(L / step)))
                out.append(p + (q - p) * (np.arange(m)[:, None] / m))
    return np.vstack(out)


class Mouth:
    """distance-outside raster of the receiver mouth section H (PX grid, +-EXT about the roll axis (0, KEY_Z))."""

    def __init__(self, H):
        n = int(round(2 * EXT / PX)) + 1
        ax = np.arange(n) * PX - EXT
        inside = np.zeros((n, n), bool)
        sh.prepare(H)
        lines = sh.linestrings([[[-EXT - 1, KZ + v], [EXT + 1, KZ + v]] for v in ax])
        cuts = sh.intersection(lines, H)
        for i, g in enumerate(cuts):
            for p in parts(g):
                if p.geom_type != "LineString":
                    continue
                ys = [c[0] for c in p.coords]
                a, b = min(ys), max(ys)
                j0, j1 = int(math.ceil((a + EXT) / PX)), int(math.floor((b + EXT) / PX))
                if j1 >= j0:
                    inside[i, max(j0, 0):min(j1, n - 1) + 1] = True
        self.D = (ndi.distance_transform_edt(~inside) * PX).astype(np.float32)
        self.n = n
        self.H = H

    def f_region(self, ij, h, a0, a1, b0, b1):
        F = np.zeros(((a1 - a0) // h + 1, (b1 - b0) // h + 1), np.float32)
        D = self.D
        for i, j in ij:
            np.maximum(F, D[i + a0:i + a1 + 1:h, j + b0:j + b1 + 1:h], out=F)
        return F

    def g_eval(self, pts, th, need):
        """pts: male boundary (y, z - KEY_Z) about the roll axis.  Returns (sampled min, translation-certified lower bound L,
        best (dy, dz)) at roll th (deg); nodes whose bound could fall below `need` are refined 10 -> 5 -> 2 -> 1 px."""
        c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
        u = c * pts[:, 0] - s * pts[:, 1]; v = s * pts[:, 0] + c * pts[:, 1]
        ij = np.unique(np.column_stack([np.rint((v + EXT) / PX), np.rint((u + EXT) / PX)]).astype(np.int64), axis=0)
        T = int(round(TR / PX))
        assert ij.min() - T >= 0 and ij.max() + T < self.n, "male + translation range leaves the raster"
        regions = [(-T, T, -T, T)]
        Lb, smin, best = math.inf, math.inf, None
        for k, h in enumerate(HPX):
            nxt = []
            for (lo_a, hi_a, lo_b, hi_b) in regions:
                a0 = max(-T, int(math.floor(lo_a / h)) * h); a1 = min(T, int(math.ceil(hi_a / h)) * h)
                b0 = max(-T, int(math.floor(lo_b / h)) * h); b1 = min(T, int(math.ceil(hi_b / h)) * h)
                F = self.f_region(ij, h, a0, a1, b0, b1)
                r, q = np.unravel_index(int(F.argmin()), F.shape)
                if F[r, q] < smin:
                    smin = float(F[r, q]); best = (round((b0 + q * h) * PX, 4), round((a0 + r * h) * PX, 4))
                lb = F - h * PX / math.sqrt(2)
                cand = lb < need
                if k == len(HPX) - 1 or not cand.any():
                    Lb = min(Lb, float(lb.min()))
                    continue
                if (~cand).any():
                    Lb = min(Lb, float(lb[~cand].min()))
                lab, _ = ndi.label(cand, structure=np.ones((3, 3), int))
                for sl in ndi.find_objects(lab):
                    nxt.append((a0 + sl[0].start * h - h / 2, a0 + (sl[0].stop - 1) * h + h / 2,
                                b0 + sl[1].start * h - h / 2, b0 + (sl[1].stop - 1) * h + h / 2))
            regions = nxt
            if not regions:
                break
        return smin, Lb, best

    def exact(self, pts, th, best):
        """exact (shapely) deepest male boundary sample outside H at roll th and translation best = (dy, dz)."""
        c, s = math.cos(math.radians(th)), math.sin(math.radians(th))
        u = c * pts[:, 0] - s * pts[:, 1] + best[0]; v = s * pts[:, 0] + c * pts[:, 1] + best[1] + KZ
        P_ = sh.points(np.column_stack([u, v]))
        d = sh.distance(self.H, P_)
        return float(d.max())

    def sweep(self, male, bands, curve=True, tip=None, tip_thr=None):
        """certified band minima of g(theta) for the male section polygon `male` (aircraft y, z)."""
        pts = boundary_pts(male) - np.array([0.0, KZ])
        R = float(np.hypot(pts[:, 0], pts[:, 1]).max())
        cache = {}

        def ev(th, need):
            th = th % 360.0
            c = cache.get(th)
            if c is None or (c[1] < need and c[2] < need):
                sm, L, b = self.g_eval(pts, th, need)
                c = (sm, L, need, b); cache[th] = c
            return c

        def req_of(a, b):
            r = [(thr + (1e-6 if strict else 0.0)) for _, lo, hi, thr, strict in bands if lo <= a and b <= hi]
            return max(r) if r else None

        lo_all = min(b[1] for b in bands); hi_all = max(b[2] for b in bands)
        work = [(float(a), float(a + 1)) for a in range(lo_all, hi_all)]
        done = []
        while work:
            a, b = work.pop()
            req = req_of(a, b)
            if req is None:
                continue
            d = math.radians(b - a)
            need = req + R * d / 2 + SLACK0
            ca, cb = ev(a, need), ev(b, need)
            Bv = min(ca[1], cb[1]) - R * d / 2 - SLACK0
            if Bv >= req:
                done.append((a, b, Bv, True))
            elif min(ca[1], cb[1]) < req + SLACK0 or (b - a) <= DTH_MIN:
                done.append((a, b, Bv, False))          # an endpoint's final bound already rules certification out
            else:
                m = (a + b) / 2
                work += [(a, m), (m, b)]
        out = dict(R=round(R, 4), n_pts=len(pts), bands={})
        rc = []
        for th in sorted(cache, key=lambda t: cache[t][0])[:4] + ([180.0] if 180.0 in cache else []):
            sm, _, _, b = cache[th]
            rc.append((th, round(sm - self.exact(pts, th, b), 4)))
        out["raster_check"] = rc
        for name, lo, hi, thr, strict in bands:
            iv = [t for t in done if lo <= t[0] and t[1] <= hi]
            cert = min(t[2] for t in iv)
            ths = [th for th in cache if lo <= th <= hi]
            sm = min(cache[th][0] for th in ths)
            thm = min(ths, key=lambda th: cache[th][0])
            ok = all(t[3] for t in iv) and (cert > thr if strict else cert >= thr)
            out["bands"][name] = dict(thr=thr, strict=strict, certified=round(cert, 4), sampled_min=round(sm, 4), at=thm,
                                      n_intervals=len(iv), finest=min(t[1] - t[0] for t in iv), ok=bool(ok))
        if curve:
            for th in range(0, 360):
                ev(float(th), -math.inf)
            out["curve"] = [(th, round(cache[th][0], 4), round(cache[th][1], 4)) for th in sorted(cache) if float(th).is_integer()]
            out["best180"] = cache[180.0][3]
            out["g180"] = round(cache[180.0][0], 4)
        if tip is not None:
            tp = boundary_pts(tip) - np.array([0.0, KZ])
            sm, L, b = self.g_eval(tp, 180.0, tip_thr + SLACK0)
            out["tip180"] = dict(sampled=round(sm, 4), certified=round(L - SLACK0, 4), best=b, thr=tip_thr,
                                 ok=bool(L - SLACK0 >= tip_thr))
        return out


def sweep_msg(sw):
    s = "; ".join(f"{n} certified {v['certified']} (sampled min {v['sampled_min']} at {v['at']:g} deg, {v['n_intervals']} roll "
                  f"intervals, finest {v['finest']:.4f} deg) {'>' if v['strict'] else '>='} {v['thr']} {'ok' if v['ok'] else 'FAIL'}"
                  for n, v in sw["bands"].items())
    if "tip180" in sw:
        t = sw["tip180"]
        s += f"; tip at 180 deg certified {t['certified']} (sampled {t['sampled']} at dy, dz {t['best']}) >= {t['thr']} {'ok' if t['ok'] else 'FAIL'}"
    if "g180" in sw:
        s += f"; g(180) sampled {sw['g180']} at dy, dz {sw['best180']}; R {sw['R']}"
    s += f"; raster - exact at the sampled minima {[d for _, d in sw['raster_check']]} (<= {2.5 * PX:.3f})"
    return s


def sweep_ok(sw):
    return all(v["ok"] for v in sw["bands"].values()) and sw.get("tip180", {}).get("ok", True) and \
        all(d <= 2.5 * PX + 1e-6 for _, d in sw["raster_check"])


# ------------------------------------------------------------------ CAD rows
_XI = {}


def _near_tris(T, x, tol):
    """indices of the triangles of T with a vertex within tol of plane x (sorted-x index, cached per mesh)."""
    k = id(T)
    if k not in _XI:
        xs = T[:, :, 0].ravel()
        o = np.argsort(xs, kind="stable")
        _XI[k] = (T, o, xs[o])
    _, o, xs = _XI[k]
    a, b = np.searchsorted(xs, x - tol, "left"), np.searchsorted(xs, x + tol, "right")
    return np.unique(o[a:b] // 3)


def plane_feats(Ts, x, tol=ON_TOL, aft_only=False):
    """the on-plane features of the triangle soups Ts at the exact vertex plane x (D-C31b-KEY1W-COV2): every mesh vertex with
    |vx - x| < tol as a point and every mesh edge with both ends within tol (an edge lying in the plane) as a segment, in (y, z).
    aft_only (the seam plane, male side): only the triangles that leave the plane aftward (the key's walls), not the fore half's
    own butt face (coplanar, the mating face) nor its skin (forward)."""
    P_, S_ = [], []
    for T in Ts:
        ti = _near_tris(T, x, tol)
        if not len(ti):
            continue
        Tk = T[ti]
        if aft_only:
            Tk = Tk[Tk[:, :, 0].max(1) > x + tol]
            if not len(Tk):
                continue
        on = np.abs(Tk[:, :, 0] - x) < tol
        P_.append(Tk[:, :, 1:][on])
        for i, j in ((0, 1), (1, 2), (2, 0)):
            m = on[:, i] & on[:, j]
            if m.any():
                a, b = Tk[m, i, 1:], Tk[m, j, 1:]
                sw = (a[:, 0] > b[:, 0]) | ((a[:, 0] == b[:, 0]) & (a[:, 1] > b[:, 1]))
                S_.append(np.stack([np.where(sw[:, None], b, a), np.where(sw[:, None], a, b)], 1))
    pts = np.unique(np.concatenate(P_), axis=0) if P_ else np.zeros((0, 2))
    seg = np.unique(np.concatenate(S_), axis=0) if S_ else np.zeros((0, 2, 2))
    if len(seg):
        seg = seg[np.abs(seg[:, 0] - seg[:, 1]).sum(1) > 0]
    return pts, seg


def _geoms(pts, seg):
    return (list(sh.points(pts)) if len(pts) else []) + (list(sh.linestrings(seg)) if len(seg) else [])


def feat_clear(gs, Q, inside):
    """min clearance of on-plane point / segment features gs to the region Q (D-C31b-KEY1W-COV2):
    inside=False - receiver features against the male section Q: the distance when disjoint, minus the depth (deepest feature
    point inside Q to Q's outline) when they meet it;
    inside=True - male features against the receiver hole Q: the distance to the hole outline when inside it, minus the
    largest distance of a feature point outside it."""
    if not gs:
        return None
    g = np.array(gs, dtype=object)
    if not inside:
        d = sh.distance(g, Q)
        hit = sh.intersects(g, Q)
        for k_ in np.flatnonzero(hit):
            c = sh.get_coordinates(sh.intersection(g[k_], Q))
            d[k_] = -float(max(sh.distance(sh.points(c), Q.boundary).max(), 0.0)) if len(c) else 0.0
        return float(d.min())
    w = sh.within(g, Q)
    d = np.where(w, sh.distance(g, Q.boundary), 0.0)
    for k_ in np.flatnonzero(~w):
        c = sh.get_coordinates(g[k_])
        d[k_] = -float(sh.distance(sh.points(c), Q).max())
    return float(d.min())


def _hole(cad, Asec, lsec, rec_off):
    H = hole_at(Asec, cad.c)
    if H is not None and lsec is not None and not lsec.is_empty:
        Hd = H.difference(lsec)
        H = Polygon(Hd.exterior) if Hd.geom_type == "Polygon" else max(parts(Hd), key=lambda g: g.area)
    if H is not None and rec_off:
        H = H.buffer(rec_off, join_style=2, mitre_limit=10)
    return H


def _fit(H, M, s):
    """the running-section 0 deg fit at one plane (station s)."""
    if M.is_empty and s > G.KEY_LEN:
        return dict(skip="past the male tip")
    if H is None or M.is_empty:
        return dict(ok=False, why="no hole" if H is None else "no male")
    inside = M.within(H)
    mn = H.exterior.distance(M) if inside else -overlap(M, H)
    lr = hchord_clear(M, H, KZ)
    lead = s > G.KEY_LEN
    ok = bool(inside and LO <= mn and (lead or (mn <= HI and all(LO <= v <= HI for v in lr))))
    return dict(min=mn, lr=lr, lead=lead, ok=ok)


def cad_station(cad, s, xs, lip, rec_off):
    """an exact vertex station (D-C31b-KEY1W-COV2): the plane is not moved.  For each exact vertex x_v of the station: (i) the
    running fit of the one-sided sections at x_v -+ SIDE_X (each with its own lead flag; a side past the male tip is skipped);
    (ii) the on-plane features - every receiver vertex / in-plane edge (aft meshes and the lip / prism) against the male at
    x_v -+ SIDE_X, and every male vertex / in-plane edge within 0.5 of the key against the receiver hole at x_v -+ SIDE_X
    (feat_clear; inside >= LO, no upper bound).  Station min = the least of (i) and (ii).
    The seam plane (a vertex x within SEAM_TOL of X_CUT: the float32 rendering of the cut plane, both halves' butt faces) starts
    the receiver: its fore side lies in front of the aft face (as s <= 0) and is not a key station; it is evaluated on its aft
    side, with every receiver on-plane feature (the aft butt face and the mouth rim) and the male's on-plane features of the
    key walls (aft_only), the fore butt face being the mating face."""
    sides, onp, nfe, H0 = [], [], 0, None
    for xv in xs:
        Hs, Ms = [], []
        seam = abs(float(xv) - X) <= SEAM_TOL
        for sg in ((1.0,) if seam else (-1.0, 1.0)):
            xx = float(xv) + sg * SIDE_X
            H = _hole(cad, cad.sec_x("A", xx), section(lip, xx) if lip is not None else None, rec_off)
            M = cad.male_x(xx)
            sides.append(_fit(H, M, xx - X))
            Hs.append(H); Ms.append(M)
            H0 = H if H0 is None else H0
        Mv = [m for m in Ms if not m.is_empty]
        Hv = [h for h in Hs if h is not None]
        gr = _geoms(*plane_feats(list(cad.A) + ([lip] if lip is not None else []), float(xv)))
        gm = _geoms(*plane_feats(list(cad.F), float(xv), aft_only=seam))
        if Mv:
            Mu = unary_union(Mv)
            gm = [g for g in gm if g.distance(Mu) <= 0.5]
            for M in Mv:
                c = feat_clear(gr, M, inside=False)
                if c is not None:
                    onp.append(c + rec_off)
        else:
            gm = []
        for H in Hv:
            c = feat_clear(gm, H, inside=True)
            if c is not None:
                onp.append(c)
        nfe += len(gr) + len(gm)
    meas = [v for v in sides if "skip" not in v]
    ex = dict(n_x=len(xs), n_sides=len(meas), sides=[round(v["min"], 4) if "min" in v else v.get("why") for v in meas],
              onp=round(min(onp), 4) if onp else None, n_feat=nfe)
    if not meas and not onp:
        return dict(skip="past the male tip", exact=ex), H0
    whys = [v["why"] for v in meas if "why" in v]
    if whys:
        return dict(ok=False, why=whys[0], exact=ex), H0
    mn = min([v["min"] for v in meas] + onp)
    lead = all(v["lead"] for v in meas) if meas else s > G.KEY_LEN
    ok = bool(all(v["ok"] for v in meas) and all(c >= LO for c in onp))
    lr = tuple(x for v in meas for x in v["lr"])
    return dict(min=round(mn, 4), lr=lr, lead=lead, ok=ok, exact=ex), H0


def cad_fit(cad, stations, lip=None, rec_off=0.0):
    """0 deg fit at every station; lip: extra receiver mesh subtracted from the hole (K1W-c6, COV-c5 / c6); rec_off: receiver
    grown/closed.  A station within ON_TOL of a vertex x of the meshes (or of the lip) is an exact vertex station (cad_station,
    D-C31b-KEY1W-COV2); any other station is sectioned at its own plane X + s."""
    res, holes = {}, {}
    VXs = cad.vertex_x(extra=[lip] if lip is not None else [])
    for s in stations:
        if s <= 0:
            res[s] = dict(skip="s <= 0: no receiver (the aft face is X_CUT)")
            continue
        x = X + s
        xs = VXs[np.searchsorted(VXs, x - ON_TOL, "left"):np.searchsorted(VXs, x + ON_TOL, "right")]
        if len(xs):
            res[s], holes[s] = cad_station(cad, s, xs, lip, rec_off)
            continue
        H = _hole(cad, cad.sec("A", s), section(lip, x) if lip is not None else None, rec_off)
        holes[s] = H
        r = _fit(H, cad.male(s), s)
        if "min" in r:
            r["min"] = round(r["min"], 4)
        res[s] = r
    return res, holes


def fit_msg(res, fixed):
    meas = {s: v for s, v in res.items() if "skip" not in v}
    bad = {s: v for s, v in meas.items() if not v.get("ok")}
    full = [v["min"] for v in meas.values() if "min" in v and not v["lead"]]
    sides = [x for v in meas.values() if "lr" in v and not v["lead"] for x in v["lr"] if x == x]
    between = [s for s in bad if s not in fixed]
    ld = {s: v for s, v in meas.items() if v.get("lead") and "min" in v}
    sl = min(ld, key=lambda s: ld[s]["min"]) if ld else None
    se = max(ld) if ld else None
    lds = (f"; tip lead (s > KEY_LEN, inside >= {LO}, no upper bound) {len(ld)} stations, min {ld[sl]['min']} at s {sl} "
           f"(z=KEY_Z sides {'/'.join(f'{x:.4f}' for x in ld[sl]['lr'])}), at the tip end s {se} {ld[se]['min']} (sides "
           f"{'/'.join(f'{x:.4f}' for x in ld[se]['lr'])})" if ld else "; tip lead: no station")
    ex = {s: v for s, v in meas.items() if "exact" in v}
    exo = [v["exact"]["onp"] for v in ex.values() if v["exact"]["onp"] is not None]
    exs = (f"; exact vertex stations {len(ex)} (plane not moved: one-sided x_v -+ {SIDE_X:g} sections "
           f"{sum(v['exact']['n_sides'] for v in ex.values())}, on-plane vertices / in-plane edges "
           f"{sum(v['exact']['n_feat'] for v in ex.values())} measured against the opposite part, min {min(exo, default=None)})")
    return (f"{len(meas) - len(bad)}/{len(meas)} stations ok ({len(res) - len(meas)} skipped: s <= 0 / past the tip), full running "
            f"section (s <= KEY_LEN) clearance min {min(full, default=None)} max {max(full, default=None)}, z=KEY_Z sides "
            f"{min(sides, default=None)}..{max(sides, default=None)}{lds}{exs}; failing stations {len(bad)} (between-stations "
            f"{len(between)}) {[(s, bad[s].get('min'), bad[s].get('why')) for s in sorted(bad)[:6]]}")


def cad_wall(cad, stations, rec_dy=0.0):
    out = {}
    for s in sorted(set(stations) | {19.6}):
        if s <= 0 or VENT[0] <= s <= VENT[1]:
            continue
        sec = cad.sec("A", s)
        H = hole_at(sec, cad.c)
        if H is None:
            out[s] = None
            continue
        if rec_dy:
            H = affinity.translate(H, rec_dy, 0)
        comp = [g for g in parts(sec) if g.buffer(1e-6).intersects(H.buffer(-0.05))]
        outline = Polygon(comp[0].exterior) if comp else Polygon(max(parts(sec), key=lambda g: g.area).exterior)
        out[s] = round(outline.exterior.distance(H) if H.within(outline) else -outline.exterior.distance(H), 4)
    return out


def wall_msg(w):
    v = [x for x in w.values() if x is not None]
    worst = min(w, key=lambda s: -1e9 if w[s] is None else w[s]) if w else None
    return f"{len(w)} stations outside the vent band {VENT[0]:.2f}-{VENT[1]:.2f}, wall min {min(v, default=None)} at s {worst}; " \
           f"no hole at {[s for s, x in w.items() if x is None][:4]}"


def cad_coax(cad):
    Hm = hole_at(cad.sec("A", MOUTH_CAD), cad.c)
    out = {}
    for ang in (90, 180, 270):
        per = {}
        for s in MALE_S:
            M = cad.male(s)
            per[s] = round(overlap(affinity.rotate(M, ang, origin=(0.0, KZ)), Hm), 4) if Hm is not None and not M.is_empty else None
        out[ang] = per
    r180 = out[180]
    tip = r180.get(TIP_CAD)
    b180 = tip is not None and tip >= BLOCK180 and all(v is not None and v >= BLOCK180 for v in r180.values())
    b90 = all(out[a].get(TIP_CAD) is not None and out[a][TIP_CAD] >= BLOCK90 for a in (90, 270))
    msg = (f"180 deg tip (s {TIP_CAD}) {tip}, min over stations {min((v for v in r180.values() if v is not None), default=None)} "
           f">= {BLOCK180}; 90/270 tip {out[90].get(TIP_CAD)}/{out[270].get(TIP_CAD)} >= {BLOCK90}")
    return dict(rolled=out, ok=bool(b180 and b90), b180=bool(b180), b90=bool(b90), msg=msg), Hm


def cad_sweep(cad, Hm, bands=CAD_BANDS, tip=True):
    mouth = Mouth(Hm)
    sw = mouth.sweep(cad.male(FULL_CAD), bands, tip=cad.male(TIP_CAD) if tip else None, tip_thr=CAD_TIP)
    return sw


# ------------------------------------------------------------------ deposited (analytic capsule chords)
def dep_load(project, plate, sj, obj):
    R = P.load(project, plate)
    lay = json.loads(Path(sj).read_text())["layout"][obj]
    ids = [k for k, v in R["names"].items() if v == obj]
    sel = (R["obj"] == ids[0]) if ids else np.ones(len(R["x0"]), bool)
    m = (~P.feat_mask(R, P.SKIP_TEST)) & (np.hypot(R["x1"] - R["x0"], R["y1"] - R["y0"]) > 1e-5) & (R["feat"] >= 0)
    zall = R["ztop"][m]
    bed = float(zall.min() - np.median(R["h"][m][zall == zall.min()]))
    m &= sel
    Rm, off = np.array(lay["rot"]), np.array(lay["offset"])
    Ri = Rm[:2, :2].T
    for a, b in (("x0", "y0"), ("x1", "y1")):
        xy = Ri @ np.vstack([R[a] - off[0], R[b] - off[1]])
        R[a], R[b] = xy[0], xy[1]
    za = R["ztop"] - (bed + float(off[2]))
    w = np.clip(np.where(np.isfinite(R["w"]), R["w"], .42), .05, 1.2)
    win = m & (np.maximum(R["x0"], R["x1"]) >= X - 1.0) & (np.minimum(R["x0"], R["x1"]) <= X + 21.0) & \
        (np.minimum(R["y0"], R["y1"]) <= 12.5) & (np.maximum(R["y0"], R["y1"]) >= -12.5) & (za >= KZ - G.KEY_H / 2 - 1.5) & (za - R["h"] <= KZ + G.KEY_H / 2 + 1.5)
    k = np.flatnonzero(win)
    return dict(x0=R["x0"][k], y0=R["y0"][k], x1=R["x1"][k], y1=R["y1"][k], r=w[k] / 2, za=np.round(za[k], 4), h=R["h"][k],
                name=obj, n=len(k))


def inject_road(D, x0, y0, x1, y1, w, za, h):
    D = dict(D)
    for k_, v in (("x0", x0), ("y0", y0), ("x1", x1), ("y1", y1), ("r", w / 2), ("za", za), ("h", h)):
        D[k_] = np.r_[D[k_], v]
    D["n"] += 1
    return D


def road_edit(D, idx=None, dy_out=0.0, first_s=None, cut=None):
    """synthetic receiver edits for the MO controls: move roads idx outward by dy_out (away from the key centre); set their
    mouth-side endpoint to X + first_s; cut = (mask, s0, s1) removes the part of the masked roads with x in [X+s0, X+s1]."""
    D = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in D.items()}
    if idx is not None and dy_out:
        sg = np.sign((D["y0"][idx] + D["y1"][idx]) / 2)
        D["y0"][idx] += sg * dy_out; D["y1"][idx] += sg * dy_out
    if idx is not None and first_s is not None:
        lo0 = D["x0"][idx] <= D["x1"][idx]
        D["x0"][idx] = np.where(lo0, X + first_s, D["x0"][idx]); D["x1"][idx] = np.where(lo0, D["x1"][idx], X + first_s)
    if cut is not None:
        m, s0, s1 = cut
        keep = np.ones(D["n"], bool); add = []
        for i in np.flatnonzero(m):
            x0, y0, x1, y1 = D["x0"][i], D["y0"][i], D["x1"][i], D["y1"][i]
            a, b = (X + s0 - x0), (X + s1 - x0)
            dx = x1 - x0
            if abs(dx) < 1e-9:
                if X + s0 <= x0 <= X + s1:
                    keep[i] = False
                continue
            t0, t1 = sorted((a / dx, b / dx))
            if t1 <= 0 or t0 >= 1:
                continue
            keep[i] = False
            for ta, tb in ((0.0, t0), (t1, 1.0)):
                if tb - ta > 1e-9 and 0 <= ta < tb <= 1:
                    add.append((x0 + ta * dx, y0 + ta * (y1 - y0), x0 + tb * dx, y0 + tb * (y1 - y0), D["r"][i], D["za"][i], D["h"][i]))
        for k_ in ("x0", "y0", "x1", "y1", "r", "za", "h"):
            D[k_] = D[k_][keep]
        if add:
            A_ = np.array(add)
            for c, k_ in enumerate(("x0", "y0", "x1", "y1", "r", "za", "h")):
                D[k_] = np.r_[D[k_], A_[:, c]]
        D["n"] = len(D["x0"])
    return D


def cap_chords(x0, y0, x1, y1, r, xs):
    """(n caps, m stations) -> lo, hi of each capsule's chord on x = xs (inf / -inf when empty)."""
    return _chords(*(a[:, None] for a in (x0, y0, x1, y1, r)), xs[None, :])


def pair_chords(x0, y0, x1, y1, r, xs):
    """elementwise: capsule i cut by the plane x = xs[i] -> lo, hi (inf / -inf when empty)."""
    return _chords(x0, y0, x1, y1, r, xs)


def _chords(X0, Y0, X1, Y1, Rr, c):
    shp = np.broadcast(X0, c).shape
    lo = np.full(shp, np.inf); hi = np.full(shp, -np.inf)
    for px, py in ((X0, Y0), (X1, Y1)):
        q = Rr ** 2 - (c - px) ** 2
        ok = q >= 0
        s = np.sqrt(np.where(ok, q, 0.0))
        lo = np.where(ok, np.minimum(lo, py - s), lo); hi = np.where(ok, np.maximum(hi, py + s), hi)
    dx, dy = X1 - X0, Y1 - Y0
    L = np.sqrt(dx * dx + dy * dy)
    with np.errstate(divide="ignore", invalid="ignore"):
        # perpendicular band |(c - x0) dy - (y - y0) dx| <= r L
        nz = np.abs(dx) > 1e-9
        pa = np.where(nz, Y0 + ((c - X0) * dy - Rr * L) / np.where(nz, dx, 1), -np.inf)
        pb = np.where(nz, Y0 + ((c - X0) * dy + Rr * L) / np.where(nz, dx, 1), np.inf)
        plo = np.where(nz, np.minimum(pa, pb), np.where(np.abs(c - X0) <= Rr, -np.inf, np.inf))
        phi = np.where(nz, np.maximum(pa, pb), np.where(np.abs(c - X0) <= Rr, np.inf, -np.inf))
        # along the segment 0 <= (c - x0) dx + (y - y0) dy <= L^2
        ny = np.abs(dy) > 1e-9
        ta = np.where(ny, Y0 + (0 - (c - X0) * dx) / np.where(ny, dy, 1), -np.inf)
        tb = np.where(ny, Y0 + (L * L - (c - X0) * dx) / np.where(ny, dy, 1), np.inf)
        inseg = ((c - X0) * dx >= 0) & ((c - X0) * dx <= L * L)
        tlo = np.where(ny, np.minimum(ta, tb), np.where(inseg, -np.inf, np.inf))
        thi = np.where(ny, np.maximum(ta, tb), np.where(inseg, np.inf, -np.inf))
    blo, bhi = np.maximum(plo, tlo), np.minimum(phi, thi)
    okb = (bhi >= blo) & (L > 1e-9)
    lo = np.where(okb, np.minimum(lo, blo), lo); hi = np.where(okb, np.maximum(hi, bhi), hi)
    return lo, hi


def dep_rows(D, stations, role, ky=0.0, chunk=1500):
    """per station: list of (z_mid, z_top, h, a, b): male outer extent / receiver free span around ky, per course."""
    xs = X + np.asarray(stations, float)
    out = {s: [] for s in stations}
    for zc in np.unique(D["za"]):
        k = D["za"] == zc
        h = float(np.median(D["h"][k]))
        x0, y0, x1, y1, r = (D[a][k] for a in ("x0", "y0", "x1", "y1", "r"))
        for c0 in range(0, len(xs), chunk):
            xc = xs[c0:c0 + chunk]
            lo, hi = cap_chords(x0, y0, x1, y1, r, xc)
            emp = ~(hi >= lo)
            if role == "male":
                a = np.where(emp, np.inf, np.maximum(lo, ky - 8.5)); b = np.where(emp, -np.inf, np.minimum(hi, ky + 8.5))
                good = b > a
                A_ = np.where(good, a, np.inf).min(0); B_ = np.where(good, b, -np.inf).max(0)
                for j in np.flatnonzero(np.isfinite(A_)):
                    out[stations[c0 + j]].append((round(float(zc) - h / 2, 4), float(zc), h, float(A_[j]), float(B_[j])))
            else:
                cover = (~emp & (lo <= ky) & (hi >= ky)).any(0)
                below = np.where(~emp & (hi < ky), hi, -np.inf).max(0)
                above = np.where(~emp & (lo > ky), lo, np.inf).min(0)
                for j in np.flatnonzero(~cover & (below > ky - 16) & (above < ky + 16)):
                    out[stations[c0 + j]].append((round(float(zc) - h / 2, 4), float(zc), h, float(below[j]), float(above[j])))
    return {s: sorted(v) for s, v in out.items()}


def dep_poly(rows, ky=0.0):
    # course rectangles on a 1e-4 z grid, 1e-5 overlap: adjacent courses must join (float residue splits them otherwise)
    rect = [sbox(a, round(zt - h, 4) - 1e-5, b, round(zt, 4) + 1e-5) for _, zt, h, a, b in rows
            if KZ - G.KEY_H / 2 - 1.2 <= zt and zt - h <= KZ + G.KEY_H / 2 + 1.2]
    U = unary_union(rect) if rect else Polygon()
    c = Point(ky, KZ)
    comp = [g for g in parts(U) if g.buffer(1e-6).contains(c) or g.distance(c) < 1e-6]
    return Polygon(comp[0].exterior) if comp else Polygon()


HOLE_HW = G.KEY_W / 2 + G.REC_GAP        # 7.10: the pocket's vertical-flat half width
SM_MAX = 0.25                             # D-C31b-KEY1W-MO: the receiver mouth corner s_m must be <= 0.25
WALL_WIN = 0.5                            # pocket-wall road search window about the nominal hole edge (innermost one kept)


def wall_roads(D, ky=0.0):
    """the receiver pocket-wall roads: along x (|dx| >= 5 |dy|, >= 1.0 long), on the vertical-flat courses, inner edge
    |y - ky| - r within 7.10 +-0.5 (WALL_WIN), and per (course, side) only the innermost of those (inner edge within 0.02 of
    the course-side's minimum): the road that bounds the pocket wherever it sits.  Returns the index array and (s_m,
    s_m_min, n per side) where s_m = max over (course, side) of the course-side's first (mouth-side) endpoint."""
    dx, dy = D["x1"] - D["x0"], D["y1"] - D["y0"]
    yc = (D["y0"] + D["y1"]) / 2 - ky
    zm = D["za"] - D["h"] / 2 - KZ
    k = (np.abs(dx) >= 5 * np.abs(dy)) & (np.abs(dx) >= 1.0) & (VROWS[0] <= zm) & (zm <= VROWS[1]) & \
        (np.abs(np.abs(yc) - D["r"] - HOLE_HW) <= WALL_WIN) & (np.minimum(D["x0"], D["x1"]) - X <= S_HI)
    idx = np.flatnonzero(k)
    inner = np.abs(yc) - D["r"]
    mn = {}
    for i in idx:
        key = (float(D["za"][i]), int(np.sign(yc[i])))
        mn[key] = min(mn.get(key, np.inf), float(inner[i]))
    idx = np.array([i for i in idx if inner[i] <= mn[(float(D["za"][i]), int(np.sign(yc[i])))] + 0.02], dtype=int)
    first = {}
    for i in idx:
        key = (float(D["za"][i]), int(np.sign(yc[i])))
        first[key] = min(first.get(key, np.inf), float(min(D["x0"][i], D["x1"][i]) - X))
    if not first:
        return idx, dict(s_m=None, s_m_min=None, n=0, sides=(0, 0))
    v = np.array(list(first.values()))
    return idx, dict(s_m=round(float(v.max()), 4), s_m_min=round(float(v.min()), 4), n=len(first),
                     sides=(sum(1 for c, sd in first if sd < 0), sum(1 for c, sd in first if sd > 0)))


def dep_fit(Mrows, Hrows, stations, s_m, s_face):
    """0 deg per-side clearance on the vertical-flat rows.  D-C31b-KEY1W-MO: below s_m (the receiver mouth corner) the stations are
    held to inside >= 0.08; stations before the receiver's first bead (s < s_face + 0.005) with no receiver rows skip; the
    0.08-0.15 band holds at every station s >= s_m up to KEY_LEN; a male row with no bracketing receiver course (gap > 1.25 h)
    fails ('no receiver rows')."""
    res = {}
    for s in stations:
        if s <= 0:
            res[s] = dict(skip="s <= 0")
            continue
        mr = [r for r in Mrows.get(s, []) if VROWS[0] <= r[0] - KZ <= VROWS[1]]
        hr = Hrows.get(s, [])
        if not mr:
            res[s] = dict(skip="no male rows (past the tip)") if s > G.KEY_LEN else dict(ok=False, why="no male rows")
            continue
        hz = [r for r in hr if VROWS[0] - 0.6 <= r[0] - KZ <= VROWS[1] + 0.6]
        if len(hz) < 2 and s < s_m and s < s_face + 0.005:
            res[s] = dict(skip=f"before the receiver's first bead (s < s_face {s_face:.4f}): no receiver material")
            continue
        if len(hz) < 2:
            res[s] = dict(ok=False, why="no receiver rows")
            continue
        za = np.array([r[0] for r in hz])
        hmax = 1.25 * max(r[2] for r in hz)
        cl, miss = [], 0
        for z, _, _, a, b in mr:
            j = int(np.searchsorted(za, z))
            exact = j < len(za) and abs(za[j] - z) < 1e-4
            if not exact and (j == 0 or j == len(za) or za[j] - za[j - 1] > hmax):
                miss += 1
                continue
            lo = float(np.interp(z, za, [r[3] for r in hz])); hi = float(np.interp(z, za, [r[4] for r in hz]))
            cl += [round(a - lo, 4), round(hi - b, 4)]
        if miss or not cl:
            res[s] = dict(ok=False, why=f"no receiver rows at {miss} male rows", min=min(cl, default=None), max=max(cl, default=None))
            continue
        lead = s > G.KEY_LEN
        mouth = s < s_m
        ok = min(cl) >= LO and (lead or mouth or max(cl) <= HI)
        res[s] = dict(min=min(cl), max=max(cl), n=len(cl), lead=lead, mouth=mouth, ok=bool(ok))
    return res


def dep_fit_msg(res, fixed):
    meas = {s: v for s, v in res.items() if "skip" not in v}
    bad = {s: v for s, v in meas.items() if not v.get("ok")}
    full = [v for v in meas.values() if "n" in v and not v["lead"] and not v["mouth"]]
    mo = [v for v in meas.values() if "n" in v and v["mouth"]]
    between = [s for s in bad if s not in fixed]
    sk = sorted({v["skip"].split(":")[0] for v in res.values() if "skip" in v})
    return (f"{len(meas) - len(bad)}/{len(meas)} stations ok ({len(res) - len(meas)} skipped: {sk}); mouth band s < s_m: "
            f"{len(mo)} stations inside, min {min((v['min'] for v in mo), default=None)} (max {max((v['max'] for v in mo), default=None)}); "
            f"s >= s_m full-section "
            f"sides min {min((v['min'] for v in full), default=None)} max {max((v['max'] for v in full), default=None)} "
            f"({sum(v['n'] for v in full)} sides); failing stations {len(bad)} (between-stations {len(between)}) "
            f"{[(s, bad[s].get('min'), bad[s].get('max'), bad[s].get('why')) for s in sorted(bad)[:6]]}")


def dep_stations(Dm, Dr):
    e = np.concatenate([Dm["x0"], Dm["x1"], Dr["x0"], Dr["x1"]]) - X
    v = np.unique(np.round(e[(e >= S_LO) & (e <= S_HI)], 4))
    st = set(DEP_FULL + [TIP_DEP, MOUTH_DEP]) | set(np.round(v, 4).tolist())
    st |= {round((a + b) / 2, 5) for a, b in zip(v[:-1], v[1:])}
    return sorted(float(s) for s in st if S_LO <= s <= S_HI), len(v)


# ------------------------------------------------------------------ deposited full-section exclusion (D-C31b-KEY1W-COV, C02.1)
NSEG = 16                                   # flank-profile segments per bead side
_DA = math.pi / NSEG
_AL = -math.pi / 2 + _DA * np.arange(NSEG + 1)
PU = np.cos(_AL) / math.cos(_DA / 2)        # circumscribed half-disk: tangent-polygon vertices (horizontal, vertical offsets)
PV = np.sin(_AL) / math.cos(_DA / 2)
PU[0] = PU[-1] = math.tan(_DA / 4)          # the end vertices sit on the course faces (each course keeps its own z band)
PV[0], PV[-1] = -1.0, 1.0
AREA_TOL = 1e-6                             # mm^2: (a) common bead material; (b) male filled area outside the receiver void
VOID_PAD = 1.0                              # the receiver void is found in the bounds of the male and the key centre + 1.0
EXCL_CHUNK = 60
NEAR_D = 0.6                                # mm: nearest-pair search radius (falls back to the full nearest query when empty)
EXCL_PROCS = max(1, int(os.environ.get("C31_EXCL_PROCS", "4")))   # worker processes (stations are independent)


def dep_beads(D, xs, mode="capsule"):
    """bead sections on the planes x = xs -> per station (polygons, course tops, road indices).
    capsule (the ruled bead model): the slicer flow section, a capsule (stadium) of the road's width w and height h - flat
    w - h between round flanks of radius h/2 (a road narrower than h: elliptic flanks, semi-axes w/2 and h/2).  At height z in
    the course the bead's plan footprint is the road capsule (round plan ends) of radius r(z) = (w - h)/2 + flank(z), cut
    analytically on the plane at NSEG + 1 levels; the flank is the circumscribed polygon of the round profile, so the section
    contains the flow-model bead where the plane cuts the road's straight part (at a plan end cap the chord is exact at each
    level).  Every course keeps its own band [z_top - h, z_top]; nothing is filled across gaps between beads or courses.
    slab (INFO only): the full-width plan chord over the whole course height."""
    xs = np.asarray(xs, float)
    acc = [[] for _ in xs]
    J = NSEG // 2
    for zc in np.unique(D["za"]):
        kk = np.flatnonzero(D["za"] == zc)
        x0, y0, x1, y1, r, h = (D[a][kk] for a in ("x0", "y0", "x1", "y1", "r", "h"))
        hh = h / 2
        rf = np.maximum(r - hh, 0.0); aa = r - rf
        lo, hi = cap_chords(x0, y0, x1, y1, r if mode == "slab" else rf + aa * PU[J], xs)
        ri, si = np.nonzero(hi >= lo)
        if not len(ri):
            continue
        if mode == "slab":
            pg = sh.box(lo[ri, si], zc - h[ri], hi[ri, si], np.full(len(ri), float(zc)))
        else:
            L = np.empty((len(ri), NSEG + 1)); H = np.empty_like(L)
            L[:, J], H[:, J] = lo[ri, si], hi[ri, si]
            args = (x0[ri], y0[ri], x1[ri], y1[ri])
            for j in range(NSEG + 1):
                if j != J:
                    L[:, j], H[:, j] = pair_chords(*args, rf[ri] + aa[ri] * PU[j], xs[si])
            Z = (zc - hh[ri])[:, None] + hh[ri][:, None] * PV[None, :]
            ok = H >= L
            for rng, nb in ((range(J - 1, -1, -1), 1), (range(J + 1, NSEG + 1), -1)):
                for j in rng:                   # a level past the plan end at its radius collapses onto its neighbour's chord centre
                    b = ~ok[:, j]
                    if b.any():
                        m = (L[b, j + nb] + H[b, j + nb]) / 2
                        L[b, j] = m; H[b, j] = m; Z[b, j] = Z[b, j + nb]; ok[b, j] = True
            ring = np.concatenate([np.stack([L, Z], -1), np.stack([H[:, ::-1], Z[:, ::-1]], -1)], axis=1)
            pg = sh.polygons(ring)
            iv = ~sh.is_valid(pg)
            if iv.any():
                pg[iv] = [unary_union([q for q in parts(sh.make_valid(g)) if q.geom_type in ("Polygon", "MultiPolygon")]) for g in pg[iv]]
        o = np.argsort(si, kind="stable")
        su, i0 = np.unique(si[o], return_index=True)
        for a_, grp in zip(su, np.split(o, i0[1:])):
            acc[a_].append((pg[grp], np.full(len(grp), float(zc)), kk[ri[grp]]))
    return [tuple(np.concatenate(v) for v in zip(*lst)) if lst else (np.array([], dtype=object), np.array([]), np.array([], int))
            for lst in acc]


def excl_station(pm, zm, pr, zr, c):
    """one station: (a) male bead / receiver bead common area; (b) the male's filled section (bead union, interior holes filled)
    area outside the receiver void that contains the key centre c; the nearest male / receiver bead pair (distance, male course
    top, receiver course top, y, z)."""
    a_area, near = 0.0, (float("inf"), None, None, None, None)
    T = sh.STRtree(pr) if len(pr) else None
    if T is not None:
        ii, jj = T.query(pm, predicate="intersects")
        if len(ii):
            a_area = float(sh.area(sh.intersection(sh.union_all(pm[np.unique(ii)]), sh.union_all(pr[np.unique(jj)]))))
        im, ir = T.query(pm, predicate="dwithin", distance=NEAR_D)      # the nearest pair lies within NEAR_D when any pair does
        dn = sh.distance(pm[im], pr[ir]) if len(im) else np.array([])
        if not len(dn):
            (im, ir), dn = T.query_nearest(pm, return_distance=True, all_matches=False)
        if len(dn):
            n = int(np.argmin(dn))
            p, q = np.asarray(sh.shortest_line(pm[im[n]], pr[ir[n]]).coords)
            near = (float(dn[n]), float(zm[im[n]]), float(zr[ir[n]]), float((p[0] + q[0]) / 2), float((p[1] + q[1]) / 2))
    Mu = sh.union_all(pm)
    Mf = unary_union([Polygon(g.exterior) for g in parts(Mu) if g.geom_type == "Polygon"])
    if T is None or Mf.is_empty:
        return a_area, 0.0, near
    bx = Mf.bounds                          # the window holds the male section and the key centre (a tip section need not surround c)
    win = sbox(min(bx[0], c.x) - VOID_PAD, min(bx[1], c.y) - VOID_PAD, max(bx[2], c.x) + VOID_PAD, max(bx[3], c.y) + VOID_PAD)
    loc = pr[T.query(win, predicate="intersects")]
    Vd = win.difference(sh.union_all(loc)) if len(loc) else win
    comp = [g for g in parts(Vd) if g.covers(c)]
    b_area = float(Mf.difference(comp[0]).area) if comp else float(Mf.area)
    return a_area, b_area, near


def dep_excl(Dm, Dr, stations, ky=0.0, mode="capsule"):
    """C02.1 full-section exclusion at every station: male beads (the whole key-window section of the fore object) vs receiver
    beads (the aft object), each course in its own z band, wherever the two halves' bands overlap (no layer alignment assumed)."""
    st = sorted(stations)
    jobs = [(Dm, Dr, st[c0:c0 + EXCL_CHUNK], ky, mode) for c0 in range(0, len(st), EXCL_CHUNK)]
    if EXCL_PROCS > 1 and len(jobs) > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(min(EXCL_PROCS, len(jobs))) as pool:
            out = pool.map(_excl_chunk, jobs)
    else:
        out = [_excl_chunk(j) for j in jobs]
    res = {}
    for o in out:
        res.update(o)
    return res


def _excl_chunk(job):
    Dm, Dr, ss, ky, mode = job
    c = Point(ky, KZ)
    res = {}
    xs = X + np.asarray(ss, float)
    BM, BR = dep_beads(Dm, xs, mode), dep_beads(Dr, xs, mode)
    for i, s in enumerate(ss):
        pm, zm, _ = BM[i]; pr, zr, _ = BR[i]
        km = ~sh.is_empty(pm) if len(pm) else np.zeros(0, bool); kr = ~sh.is_empty(pr) if len(pr) else np.zeros(0, bool)
        pm, zm, pr, zr = pm[km], zm[km], pr[kr], zr[kr]
        if not len(pm):
            res[s] = dict(skip="no male beads (past the deposited tip)") if s > G.KEY_LEN else dict(ok=False, why="no male beads")
            continue
        a, b, nr = excl_station(pm, zm, pr, zr, c)
        k_ = np.abs(zm - KZ) <= G.KEY_H / 2 + 1.0
        res[s] = dict(a=a, b=b, d=nr[0], zm=nr[1], zr=nr[2], y=nr[3], z=nr[4], ok=bool(a <= AREA_TOL and b <= AREA_TOL),
                      mtop=float(zm[k_].max()) if k_.any() else None, mbot=float(zm[k_].min()) if k_.any() else None)
    return res


def excl_msg(res, mode="capsule"):
    meas = {s: v for s, v in res.items() if "a" in v}
    bad = {s: v for s, v in res.items() if not v.get("ok", True)}
    if not meas:
        return "full-section exclusion: no station measured"
    sa = max(meas, key=lambda s: meas[s]["a"]); sb = max(meas, key=lambda s: meas[s]["b"])
    sn = min(meas, key=lambda s: meas[s]["d"]); v = meas[sn]
    key = {s: w for s, w in meas.items() if 0 < s <= G.KEY_LEN + 1.0 and w["mtop"] is not None}   # stations aft of the seam face
    mt = max(w["mtop"] for w in key.values()) if key else float("nan")
    mb = min(w["mbot"] for w in key.values()) if key else float("nan")
    nt = sum(1 for w in key.values() if w["mtop"] == mt); nb = sum(1 for w in key.values() if w["mbot"] == mb)
    loc = (f"s {sn}, y {v['y']:+.3f}, z-KZ {v['z'] - KZ:+.3f}, courses male {v['zm'] - KZ:+.4f} / receiver {v['zr'] - KZ:+.4f}"
           if v["zm"] is not None else f"s {sn}")
    sk = sorted({w["skip"] for w in res.values() if "skip" in w})
    return (f"full-section exclusion [{mode} beads] {len(meas)} stations ({len(res) - len(meas)} skipped: {sk}); cap-extrema "
            f"key courses (s > 0) top {mt - KZ:+.4f} compared at {nt} stations / bottom "
            f"{mb - KZ:+.4f} at {nb} stations; (a) common material max {meas[sa]['a']:.3g} mm2 at s {sa} "
            f"<= {AREA_TOL:g}; (b) male filled area outside the receiver void max {meas[sb]['b']:.3g} mm2 at s {sb} <= {AREA_TOL:g}; "
            f"min separation {v['d']:.4f} at {loc}; failing stations {len(bad)} "
            f"{[(s, round(bad[s].get('a', 0), 6), round(bad[s].get('b', 0), 6), bad[s].get('why')) for s in sorted(bad)[:4]]}")


COV_X, COV_W = (5.8, 6.2), 0.40               # the COV controls' bead: x +5.8..+6.2, 0.40 wide, the receiver's course height


def cov_local(st):
    """the ship stations whose plane meets a COV bead (its capsule spans x +5.6..+6.4) plus its end and centre x"""
    lo, hi = COV_X[0] - COV_W / 2, COV_X[1] + COV_W / 2
    return sorted({s for s in st if lo <= s <= hi} | {COV_X[0], round(sum(COV_X) / 2, 4), COV_X[1]})


def cov_c1(Dr):
    """the validator's lower-flank bead: the receiver course nearest z-KZ -5.5, y = its left free-span edge at s 6 + 0.10"""
    zcs = np.unique(Dr["za"])
    za = float(zcs[np.argmin(np.abs(zcs - (KZ - 5.5)))])
    src = next(t for t in dep_rows(Dr, [6.0], "rec")[6.0] if t[1] == za)
    y = src[3] + 0.10
    return inject_road(Dr, X + COV_X[0], y, X + COV_X[1], y, COV_W, za, src[2]), dict(y=y, zmid=za - src[2] / 2 - KZ, courses=[round(za - KZ, 4)])


def cov_column(Dm, Dr, y, side):
    """COV-c2 (roof) / COV-c3 (floor): the same 0.40 bead in each receiver course from the pocket roof (floor) at y, s 6, to the
    male's top (bottom) course - the last bead's band overlaps that male course by >= h/2; each bead sits on the next"""
    xs = np.array([X + 6.0])
    pm, zm, _ = dep_beads(Dm, xs)[0]
    pr, zr, _ = dep_beads(Dr, xs)[0]
    h = float(np.median(Dr["h"]))
    cov = lambda P_, Z_: [float(z) for g, z in zip(P_, Z_) if not g.is_empty and g.bounds[0] <= y <= g.bounds[2] and abs(z - KZ) < 11]
    zmc, zrc = cov(pm, zm), cov(pr, zr)
    zcs = np.unique(Dr["za"])
    if side == "roof":
        zt = max(zmc)
        roof = min(z for z in zrc if z - h >= zt - 1e-4) - h
        tops = [float(z) for z in zcs if zt - h / 2 <= z <= roof + 1e-4]
        ref, bound = zt, roof
    else:
        zb = min(zmc)
        floor = max(z for z in zrc if z <= zb - h + 1e-4)
        tops = [float(z) for z in zcs if floor + 1e-4 < z <= zb + h / 2]
        ref, bound = zb, floor
    D = Dr
    for z in tops:
        D = inject_road(D, X + COV_X[0], y, X + COV_X[1], y, COV_W, z, h)
    return D, dict(y=y, courses=[round(z - KZ, 4) for z in tops], male_course=round(ref - KZ, 4), bound=round(bound - KZ, 4))


COV4_W = (0.40, 0.35, 0.30, 0.25, 0.20)      # COV-c4 bead widths tried, widest first (the slicer's own gap fill runs to 0.2)
COV4_CLR = 0.02                               # its plan clearance from the same-level male roads
COV4_TRY = 12                                 # candidates verified on the bead model, best first
COV4_DZ = 0.01                                # a male course shares the bead's band by >= this (a fore/aft phase sliver is left to the bead model)


def cov_gap(Dm, Dr, loc):
    """COV-c4: a receiver bead in a real interior gap of the shipped male.  The key is solid infill, so its only gaps are the narrow
    lanes between the infill edge and the inner wall.  Search: every receiver course inside the key (|z-KZ| < KEY_H/2 - 1) outside
    the vertical-flat rows (so the running-flat clause is not touched), y on a 0.005 grid between the outermost male roads of the
    same-level course; the bead runs x +5.8..+6.2; its plan capsule must clear that course's male road capsules by >= COV4_CLR.
    Candidates widest first, then by clearance; each is verified on the ruled bead model at the local stations - (a) <= tol at
    every station and (b) > tol at one (the bead lies inside the male's filled section, clear of its beads) - and the first that
    verifies is used.  None verifying returns the best candidate, and the control reports it did not fail."""
    zcs = np.unique(Dr["za"]); h = float(np.median(Dr["h"]))
    xw0, xw1 = X + COV_X[0] - 1.5, X + COV_X[1] + 1.5
    near = (np.minimum(Dm["x0"], Dm["x1"]) - Dm["r"] <= xw1) & (np.maximum(Dm["x0"], Dm["x1"]) + Dm["r"] >= xw0)
    ys = np.round(np.arange(-6.0, 6.0001, 0.005), 3)
    lines = sh.linestrings([[(X + COV_X[0], y), (X + COV_X[1], y)] for y in ys])
    cands = []
    for zc in zcs:
        zrel = float(zc - h / 2 - KZ)
        if abs(zrel) >= G.KEY_H / 2 - 1.0 or VROWS[0] <= zrel <= VROWS[1]:
            continue
        sel = near & (np.minimum(Dm["za"], zc) - np.maximum(Dm["za"] - Dm["h"], zc - h) >= COV4_DZ)   # the male courses sharing the bead's band
        if sel.sum() < 2:
            continue
        U = sh.union_all(sh.buffer(sh.linestrings(np.stack([np.c_[Dm["x0"][sel], Dm["y0"][sel]], np.c_[Dm["x1"][sel], Dm["y1"][sel]]], 1)),
                                   Dm["r"][sel], quad_segs=16))
        ylo = min(Dm["y0"][sel].min(), Dm["y1"][sel].min()); yhi = max(Dm["y0"][sel].max(), Dm["y1"][sel].max())
        d = sh.distance(lines, U)
        for w in COV4_W:
            clr = d - w / 2
            for i in np.flatnonzero((clr >= COV4_CLR) & (ys > ylo) & (ys < yhi)):
                cands.append((-w, -float(clr[i]), abs(zrel), float(zc), float(ys[i]), w, float(clr[i]), int(sel.sum())))
    cands.sort()
    best, tried = None, []
    for c in cands[:COV4_TRY]:
        _, _, _, zc, y, w, clr, nm = c
        Dx = inject_road(Dr, X + COV_X[0], y, X + COV_X[1], y, w, zc, h)
        ex = dep_excl(Dm, Dx, loc)
        a = max((v["a"] for v in ex.values() if "a" in v), default=0.0)
        b = max((v["b"] for v in ex.values() if "b" in v), default=0.0)
        tried.append((round(zc - KZ, 4), y, w, round(clr, 4), round(a, 6), round(b, 6)))
        meta = dict(y=y, w=w, zmid=zc - h / 2 - KZ, clear=clr, courses=[round(zc - KZ, 4)], n_male=nm, n_candidates=len(cands),
                    tried=list(tried))
        if best is None:
            best = (Dx, meta)
        if a <= AREA_TOL and b > AREA_TOL:
            return Dx, meta
    if best is None:
        return Dr, dict(y=float("nan"), w=None, courses=[], n_candidates=0, tried=[])
    return best[0], dict(best[1], tried=list(tried))


def cov_verdict(d, loc, clause):
    """a COV control FAILS its row on the exclusion clause, at stations meeting the injected bead only"""
    ex = d["excl"]
    bad = sorted(s for s, v in ex.items() if not v.get("ok", True))
    amax = max((v["a"] for v in ex.values() if "a" in v), default=0.0)
    bmax = max((v["b"] for v in ex.values() if "b" in v), default=0.0)
    lo, hi = min(loc), max(loc)
    where = bool(bad) and all(lo <= s <= hi for s in bad)
    if clause == "a":
        ok = (not d["excl_ok"]) and amax > AREA_TOL and where
    else:
        ok = (not d["excl_ok"]) and amax <= AREA_TOL and bmax > AREA_TOL and where
    return ok, (f"clause (a) common bead area max {amax:.4g} mm2, clause (b) male filled area outside the receiver void max {bmax:.4g} "
                f"mm2 (both <= {AREA_TOL:g} to pass); exclusion fails at {len(bad)} of {len(ex)} stations, s {bad[:1] + bad[-1:]}; "
                f"running-flat fit clause {'PASS' if d['fit_ok'] else 'FAIL'}; evaluated at the {len(loc)} stations meeting the bead "
                f"(s {lo}..{hi}) plus the fixed {DEP_FULL + [TIP_DEP, MOUTH_DEP]}; elsewhere the input, and so the clause, is the ship's")


def dep_job(Dm, Dr, ky=0.0, stations=None, sweep=True, excl=True):
    st, nend = dep_stations(Dm, Dr) if stations is None else (stations, None)
    fixed = DEP_FULL + [TIP_DEP, MOUTH_DEP]
    widx, wm = wall_roads(Dr, ky)
    near = (np.minimum(Dr["y0"], Dr["y1"]) <= ky + 12.0) & (np.maximum(Dr["y0"], Dr["y1"]) >= ky - 12.0)
    s_face = float((np.minimum(Dr["x0"], Dr["x1"]) - Dr["r"])[near].min() - X)
    # the band starts at the measured s_m; if s_m is unmeasured or over SM_MAX (that FAILS the s_m clause) the band still
    # starts at SM_MAX, so a bad mouth can never hide band failures
    s_m = wm["s_m"] if (wm["s_m"] is not None and wm["s_m"] <= SM_MAX) else SM_MAX
    Mrows = dep_rows(Dm, st, "male", ky); Hrows = dep_rows(Dr, st, "rec", ky)
    fit = dep_fit(Mrows, Hrows, st, s_m, s_face)
    sm_ok = wm["s_m"] is not None and min(wm["sides"]) >= 2 and wm["s_m"] <= SM_MAX
    Hm = dep_poly(Hrows[MOUTH_DEP], ky)
    Ms = {s: dep_poly(Mrows[s], ky) for s in DEP_FULL + [TIP_DEP]}
    coax = {}
    for ang in (90, 180, 270):
        coax[ang] = {s: (round(overlap(affinity.rotate(M, ang, origin=(0.0, KZ)), Hm), 4) if not M.is_empty and not Hm.is_empty else None)
                     for s, M in Ms.items()}
    t180 = coax[180].get(TIP_DEP)
    b180 = t180 is not None and t180 >= BLOCK180 and all(v is not None and v >= BLOCK180 for v in coax[180].values())
    b90 = all(coax[a].get(TIP_DEP) is not None and coax[a][TIP_DEP] >= BLOCK90 for a in (90, 270))
    out = dict(n_stations=len(st), n_endpoint_x=nend, fit=fit, fit_ok=bool(sm_ok and all(v.get("ok", True) for v in fit.values())),
               s_m=wm, s_face=round(s_face, 4), sm_ok=bool(sm_ok),
               fit_msg=(f"s_m {wm['s_m']} (min {wm['s_m_min']}, {wm['n']} wall course-sides {wm['sides']}) <= {SM_MAX} "
                        f"{'ok' if sm_ok else 'FAIL'}; s_face {s_face:.4f}; " + dep_fit_msg(fit, fixed)), coax=coax, coax_ok=bool(b180 and b90),
               coax_msg=(f"180 deg tip (s {TIP_DEP}) {t180}, min over stations {min((v for v in coax[180].values() if v is not None), default=None)} "
                         f">= {BLOCK180}; 90/270 tip {coax[90].get(TIP_DEP)}/{coax[270].get(TIP_DEP)} >= {BLOCK90}; mouth width "
                         f"{round(Hm.bounds[2] - Hm.bounds[0], 3) if not Hm.is_empty else None}"),
               mouth=Hm, males=Ms)
    if excl:
        ex = dep_excl(Dm, Dr, st, ky)
        out["excl"] = ex
        out["excl_ok"] = bool(ex) and all(v.get("ok", True) for v in ex.values())
        out["excl_msg"] = excl_msg(ex)
    if sweep:
        mouth = Mouth(Hm)
        sws = {}
        for s in DEP_FULL:
            sws[s] = mouth.sweep(Ms[s], DEP_BANDS, curve=(s == DEP_FULL[-1]), tip=Ms[TIP_DEP] if s == DEP_FULL[-1] else None,
                                 tip_thr=DEP_TIP)
            tick(f"deposited sweep {Dm['name']} s {s}: " + "; ".join(f"{n} {v['certified']}" for n, v in sws[s]["bands"].items()))
        out["sweep"] = sws
        out["sweep_ok"] = all(sweep_ok(v) for v in sws.values())
        worst = {n: min(sws[s]["bands"][n]["certified"] for s in DEP_FULL) for n, *_ in DEP_BANDS}
        at = {n: min(DEP_FULL, key=lambda s: sws[s]["bands"][n]["certified"]) for n, *_ in DEP_BANDS}
        t = sws[DEP_FULL[-1]]["tip180"]
        out["sweep_msg"] = ("; ".join(f"{n} certified min over male stations {worst[n]} (at s {at[n]}) >= {thr}"
                                      f" {'ok' if worst[n] >= thr and all(sws[s]['bands'][n]['ok'] for s in DEP_FULL) else 'FAIL'}"
                                      for n, _, _, thr, _ in DEP_BANDS)
                            + f"; tip at 180 deg certified {t['certified']} (sampled {t['sampled']}) >= {DEP_TIP} {'ok' if t['ok'] else 'FAIL'}"
                            + f"; g(180) s 17.5 sampled {sws[DEP_FULL[-1]]['g180']} at dy, dz {sws[DEP_FULL[-1]]['best180']}")
    return out


def jsonable(o):
    if isinstance(o, dict):
        return {str(k): jsonable(v) for k, v in o.items() if not hasattr(v, "geom_type")}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    return o


def coords(poly):
    return [np.round(np.asarray(g.exterior.coords), 4).tolist() for g in parts(poly)]


def main():
    global A
    ap = argparse.ArgumentParser()
    for a in ("stl", "p1", "p2", "p7", "sj", "cstl", "cpack", "csj", "out"):
        ap.add_argument(a)
    ap.add_argument("--c1b", required=True, help="run57 C31b STL dir (KEY_Y +1.5)")
    ap.add_argument("--c3", required=True, help="ship CAD with KEY_TOP_FLAT 8.0 (STL dir)")
    A = ap.parse_args()
    # ================================================================== run: ship CAD
    cad = Cad(A.stl, 0.0, "ship")
    vs = cad.vertex_s()
    st = stations_from(vs, MALE_S + [MOUTH_CAD])
    tick(f"CAD: {len(vs)} distinct vertex x in [{S_LO}, {S_HI}], {len(st)} stations")
    fit, holes = cad_fit(cad, st)
    fixed = MALE_S + [MOUTH_CAD]
    RES["cad_fit"] = fit
    gate(f"G-KEY-1WAY CAD 0 deg fit every station ({len(vs)} exact vertex x: one-sided x_v -+ {SIDE_X:g} plus on-plane vertices / "
         f"edges, seam plane aft side; one-sided x +-{EPS_X:g} and +-{EPS}, midpoints, fixed; D-C31b-KEY1W-COV / COV2): full running section 0.08-0.15 (min and z=KEY_Z sides), the tip lead (s > KEY_LEN) inside >= 0.08",
         all(v.get("ok", True) for v in fit.values()), fit_msg(fit, fixed))
    wall = cad_wall(cad, st)
    RES["cad_wall"] = wall
    gate("G-KEY-1WAY CAD sections closed: no open section linework at any ship station (key window, both halves)",
         not OPEN, f"{len(OPEN)} open pieces at s {sorted(set(OPEN))[:8]}")
    gate(f"G-KEY-1WAY CAD wall every station: receiver hole >= SLEEVE_OFF {WALL} inside the section outline",
         bool(wall) and all(v is not None and v >= WALL for v in wall.values()), wall_msg(wall))
    coax, Hm = cad_coax(cad)
    RES["cad_coax"] = coax
    gate(f"G-KEY-1WAY CAD coaxial: rolled 180 deg tip and every station overlap the mouth >= {BLOCK180}; 90/270 tip >= {BLOCK90}",
         coax["ok"], coax["msg"])
    tick("CAD sweep")
    sw = cad_sweep(cad, Hm)
    RES["cad_sweep"] = sw
    gate("G-KEY-1WAY CAD free-approach sweep (dy, dz in [-6, 6]^2), certified: |theta| >= 2 > 0; 5-355 >= 0.10; 20-340 >= 1.00; "
         f"160-200 >= 1.30; tip (s {TIP_CAD}) at 180 >= {CAD_TIP}", sweep_ok(sw), sweep_msg(sw))
    RES["figure"] = dict(male_full=coords(cad.male(FULL_CAD)), male_tip=coords(cad.male(TIP_CAD)), mouth=coords(Hm),
                         hole_full=coords(holes.get(min(holes, key=lambda s: abs(s - 12.0))) or Polygon()))

    # ================================================================== deposited
    dep, DM = {}, {}
    for job, (pm, plm, om), (pr, plr, orr) in (("KIT", (A.p1, 1, "Fuselage_Fore"), (A.p2, 2, "Fuselage_Aft")),
                                              ("PJS31", (A.p7, 7, "PJS_fore"), (A.p7, 7, "PJS_aft"))):
        Dm, Dr = dep_load(pm, plm, A.sj, om), dep_load(pr, plr, A.sj, orr)
        tick(f"deposited {job}: {Dm['n']} male / {Dr['n']} receiver key-window roads")
        d = dep_job(Dm, Dr)
        dep[job] = d
        DM[job] = (Dm, Dr, sorted(d["fit"]))
        gate(f"G-KEY-1WAY deposited {job} 0 deg every station ({d['n_endpoint_x']} road-endpoint x, midpoints, fixed): running flats "
             f"(vertical-flat rows {VROWS[0]:+.1f}..{VROWS[1]:+.1f}) sides 0.08-0.15 at s_m <= s <= KEY_LEN (mouth corner s_m <= {SM_MAX}); "
             f"s < s_m inside >= 0.08 (D-C31b-KEY1W-MO); the tip lead (s > KEY_LEN) inside >= 0.08, separate from the MO exception; "
             f"before the first receiver bead skipped; no receiver rows FAIL; AND full-section exclusion at every station incl. the six G5 "
             f"stations and the cap-extrema courses (D-C31b-KEY1W-COV) - capsule beads of each road's w x h, each course in its own "
             f"z band, compared wherever bands overlap: (a) male/receiver common bead area <= {AREA_TOL:g} mm2, (b) the male's filled "
             f"section inside the receiver void containing the key centre", d["fit_ok"] and d["excl_ok"],
             d["fit_msg"] + "; " + d["excl_msg"])
        sl = dep_excl(Dm, Dr, DEP_FULL, mode="slab")
        info(f"G-KEY-1WAY deposited {job} exclusion with slab beads (full-width rectangle over the whole course height; not the ruled "
             f"bead model) at the six G5 stations", excl_msg(sl, "slab") + "; a slab squares off the round flanks, so on a flank where "
             f"the fore and aft course tops differ (KIT P1/P2 by 0.0009 mm; PJ-S31's align) a receiver step corner and the male's adjacent course "
             f"share a sliver (the capsule section keeps them apart; min separation above)")
        RES.setdefault("excl_slab", {})[job] = jsonable(sl)
        gate(f"G-KEY-1WAY deposited {job} coaxial: 180 deg tip overlap >= {BLOCK180}, 90/270 >= {BLOCK90}", d["coax_ok"], d["coax_msg"])
        gate(f"G-KEY-1WAY deposited {job} free-approach sweep, certified, every male station {DEP_FULL}: 20-340 >= 0.70; 160-200 >= 1.00; "
             f"tip (s {TIP_DEP}) at 180 >= {DEP_TIP}", d["sweep_ok"], d["sweep_msg"])
        if job == "KIT":
            RES["figure"]["dep_mouth"] = coords(d["mouth"]); RES["figure"]["dep_male"] = coords(d["males"][17.5])
            RES["figure"]["dep_curve"] = d["sweep"][17.5]["curve"]
            RES["figure"]["dep_best180"] = d["sweep"][17.5]["best180"]
        if job == "KIT":
            DmK, DrK, stK = Dm, Dr, sorted(d["fit"])
    RES["deposited"] = {k: jsonable({a: b for a, b in v.items() if a not in ("mouth", "males")}) for k, v in dep.items()}
    # D-C31b-KEY1W-COV controls: each mutates the receiver at s +5.8..+6.2 only, so the row is evaluated where the bead is met
    tick("COV controls")
    cov = {}
    for job, (Dm, Dr, stj) in DM.items():
        loc = cov_local(stj)
        sts = sorted(set(loc) | set(DEP_FULL + [TIP_DEP, MOUTH_DEP]))
        for tag, mk, clause, what in (
                ("COV-c1", lambda: cov_c1(Dr), "a", "the validator's lower-flank bead (0.40 x 0.24, joined to the wall)"),
                ("COV-c2", lambda: cov_column(Dm, Dr, -3.0, "roof"), "a", "the same bead stacked from the pocket roof inside the male "
                 "top-flat span (y -3.0) down into the male's top course"),
                ("COV-c3", lambda: cov_column(Dm, Dr, 0.0, "floor"), "a", "the same bead stacked from the pocket floor under the male "
                 "bottom flat (y 0) up into the male's bottom course"),
                ("COV-c4", lambda: cov_gap(Dm, Dr, loc), "b", "one receiver bead in a real interior gap of the male (the lane between "
                 "its solid infill and inner wall), clear of every male bead")):
            Dx, meta = mk()
            dx = dep_job(Dm, Dx, stations=sts, sweep=False)
            ok, msg = cov_verdict(dx, loc, clause)
            control(f"{tag} {job}: {what}, x +{COV_X[0]}..+{COV_X[1]}, y {meta['y']:+.3f}, w {meta.get('w') or COV_W}, receiver course(s) z-KZ {meta['courses']}: "
                    f"row deposited {job} 0 deg, clause ({clause}){' only' if clause == 'b' else ''}", ok,
                    msg + f"; construction {jsonable({a: b for a, b in meta.items() if a not in ('y', 'courses')})}")
            cov[f"{tag}_{job}"] = dict(meta=jsonable(meta), failed=ok,
                                       excl={str(a): b for a, b in jsonable(dx["excl"]).items() if not b.get("ok", True)})
    RES["ctl_cov"] = cov

    # ================================================================== controls (must FAIL; each names its row)
    tick("controls")
    c1 = Cad(A.cstl, 0.0, "main")
    coax1, Hm1 = cad_coax(c1)
    sw1 = Mouth(Hm1).sweep(c1.male(FULL_CAD), [("160-200", 160, 200, 1.30, False)], curve=False)
    control("K1W-c1 main 8caf095 STLs (centred symmetric key): row CAD free-approach 160-200 >= 1.30", not sweep_ok(sw1),
            sweep_msg(sw1) + f"; (coaxial row {coax1['msg']})")
    RES["ctl_c1"] = dict(sweep=sw1, coax=coax1)
    c1b = Cad(A.c1b, 1.5, "run57")
    coax1b, Hm1b = cad_coax(c1b)
    sw1b = Mouth(Hm1b).sweep(c1b.male(FULL_CAD), [("160-200", 160, 200, 1.30, False)], curve=False)
    control("K1W-c1b run57 C31b STLs (KEY_Y +1.5): row CAD free-approach 160-200 >= 1.30 (its coaxial tip row passes: "
            f"{'PASS' if coax1b['b180'] else 'FAIL'})", not sweep_ok(sw1b) and coax1b["b180"],
            sweep_msg(sw1b) + f"; coaxial row {'PASS' if coax1b['ok'] else 'FAIL'}: {coax1b['msg']}")
    RES["ctl_c1b"] = dict(sweep=sw1b, coax=coax1b)
    c3 = Cad(A.c3, 0.0, "tf8")
    coax3, Hm3 = cad_coax(c3)
    sw3 = Mouth(Hm3).sweep(c3.male(FULL_CAD), [("20-340", 20, 340, 1.00, False), ("160-200", 160, 200, 1.30, False)], curve=False)
    control("K1W-c3' ship CAD with KEY_TOP_FLAT 8.0: rows CAD free-approach 20-340 >= 1.00 / 160-200 >= 1.30", not sweep_ok(sw3),
            sweep_msg(sw3))
    RES["ctl_c3"] = dict(sweep=sw3, coax=coax3)
    f4, _ = cad_fit(cad, st, rec_off=-G.REC_GAP)
    control("K1W-c4 receiver closed by REC_GAP 0.10: row CAD 0 deg fit", not all(v.get("ok", True) for v in f4.values()), fit_msg(f4, fixed))
    w5 = cad_wall(cad, st, rec_dy=10.5)
    control("K1W-c5 receiver hole moved +10.5 y: row CAD wall", not all(v is not None and v >= WALL for v in w5.values()), wall_msg(w5))
    lip = box_mesh(X + LIP["x"][0], X + LIP["x"][1], LIP["y"][0], LIP["y"][1], LIP["z"][0], LIP["z"][1])
    st6 = stations_from(cad.vertex_s(extra=[lip]), MALE_S + [MOUTH_CAD])
    f6, _ = cad_fit(cad, st6, lip=lip)
    bad6 = sorted(s for s, v in f6.items() if "skip" not in v and not v.get("ok"))
    control(f"K1W-c6 receiver lip x +{LIP['x'][0]}..+{LIP['x'][1]}, y {LIP['y'][0]}..{LIP['y'][1]}, z {LIP['z'][0]:.2f}..{LIP['z'][1]:.2f} "
            f"(0.4 into the clearance): row CAD 0 deg fit at a between-station",
            bool(bad6) and all(s not in fixed for s in bad6), fit_msg(f6, fixed) + f"; failing stations {[round(float(s), 7) for s in bad6]}")
    RES["ctl_c4"] = jsonable(f4); RES["ctl_c5"] = w5; RES["ctl_c6"] = dict(failing=bad6)
    pr5 = prism_mesh(PRISM["xy"], PRISM["z"])
    xa = PRISM["xy"][2][0]
    st5 = stations_from(cad.vertex_s(extra=[pr5]), MALE_S + [MOUTH_CAD])
    f5, _ = cad_fit(cad, st5, lip=pr5)
    bad5 = sorted(s for s, v in f5.items() if "skip" not in v and not v.get("ok"))
    lo5, hi5 = PRISM["xy"][0][0], PRISM["xy"][1][0]
    win5 = lambda F: {s: v for s, v in F.items() if lo5 - 0.003 <= s <= hi5 + 0.003 and "min" in v}
    w5n = win5(f5)
    s5 = min(w5n, key=lambda s: w5n[s]["min"]) if w5n else None
    st5o = [s for s in stations_from(cad.vertex_s(extra=[pr5]), MALE_S + [MOUTH_CAD], exact=False) if lo5 - 0.003 <= s <= hi5 + 0.003]
    f5o, _ = cad_fit(cad, st5o, lip=pr5)
    w5o = win5(f5o)
    so = min(w5o, key=lambda s: w5o[s]["min"]) if w5o else None
    m5 = w5n[s5]["min"] if s5 is not None else None
    control(f"COV-c5 the validator's prism joined to the left wall (base x +{lo5}..+{hi5} at y {PRISM['xy'][0][1]}, apex x +{xa} / "
            f"y {PRISM['xy'][2][1]}, z {PRISM['z'][0]}..{PRISM['z'][1]}): row CAD 0 deg fit at its exact apex x, reading the true apex "
            f"{COV5_T:.4f} +- {COV_TOL:g}",
            bool(bad5) and round(xa, 7) in bad5 and all(lo5 - EPS_X <= s <= hi5 + EPS_X for s in bad5) and m5 is not None
            and m5 < LO and abs(m5 - COV5_T) <= COV_TOL,
            f"min {m5} at s {s5} < {LO} (|min - {COV5_T:.4f}| {abs(m5 - COV5_T) if m5 is not None else None:.4f} <= {COV_TOL:g}; "
            f"exact {w5n[s5].get('exact') if s5 is not None else None}); failing stations {[round(float(s), 7) for s in bad5]}; the pre-C02.2 station set "
            f"(x +-{EPS}, midpoints) reads min {w5o[so]['min'] if so is not None else None} at s {so} "
            f"({'inside the band: the coverage C02.2 adds' if so is not None and w5o[so]['min'] >= LO else 'also below the band'})")
    RES["ctl_cov5"] = dict(failing=bad5, min=m5, s=s5, old_min=w5o[so]["min"] if so is not None else None, old_s=so)
    # COV-c6 (D-C31b-KEY1W-COV2): the validator's 0.0003 mm prism; its apex exists only on the exact plane x +6.130, so the
    # pre-COV2 kernel (plane moved +1e-5) and every midpoint read the band; only the exact on-plane measure sees 0.0760
    pr6 = prism_mesh(PRISM6["xy"], PRISM6["z"])
    xa6 = PRISM6["xy"][2][0]
    lo6, hi6 = PRISM6["xy"][0][0], PRISM6["xy"][1][0]
    stc6 = stations_from(cad.vertex_s(extra=[pr6]), MALE_S + [MOUTH_CAD])
    fc6, _ = cad_fit(cad, stc6, lip=pr6)
    badc6 = sorted(s for s, v in fc6.items() if "skip" not in v and not v.get("ok"))
    wc6 = {s: v for s, v in fc6.items() if lo6 - 0.003 <= s <= hi6 + 0.003 and "min" in v}
    sc6 = min(wc6, key=lambda s: wc6[s]["min"]) if wc6 else None
    mc6 = wc6[sc6]["min"] if sc6 is not None else None
    nex6 = {s: v["min"] for s, v in wc6.items() if "exact" not in v}
    sn6 = min(nex6, key=lambda s: (abs(s - xa6), nex6[s])) if nex6 else None
    xo6 = X + xa6 + 1e-5
    old6 = _fit(_hole(cad, cad.sec_x("A", xo6), section(pr6, xo6), 0.0), cad.male_x(xo6), xo6 - X)
    control(f"COV-c6 the validator's narrow prism joined to the left wall (base x +{lo6}..+{hi6} at y {PRISM6['xy'][0][1]}, apex x +{xa6} / "
            f"y {PRISM6['xy'][2][1]}, z {PRISM6['z'][0]}..{PRISM6['z'][1]}): row CAD 0 deg fit at its exact apex x only, reading "
            f"{COV6_T:.4f} +- {COV_TOL:g}",
            bool(badc6) and round(xa6, 7) in badc6 and all(lo6 - EPS_X <= s <= hi6 + EPS_X for s in badc6) and mc6 is not None
            and mc6 < LO and abs(mc6 - COV6_T) <= COV_TOL,
            f"min {mc6} at s {sc6} < {LO} (|min - {COV6_T:.4f}| {abs(mc6 - COV6_T) if mc6 is not None else None:.4f} <= {COV_TOL:g}; "
            f"exact {wc6[sc6].get('exact') if sc6 is not None else None}); failing stations {[round(float(s), 7) for s in badc6]}; "
            f"the pre-COV2 kernel (plane moved to x +{xa6} + 1e-5) reads {round(old6['min'], 4)}; the nearest non-exact station "
            f"s {sn6} reads {nex6.get(sn6)}")
    RES["ctl_cov6"] = dict(failing=badc6, min=mc6, s=sc6, old_kernel=round(old6["min"], 4), nearest_nonexact=[sn6, nex6.get(sn6)])
    # K1W-c7: the lip as a 0.4 road in the P2 receiver course nearest KEY_Z, its edge 0.4 into the deposited clearance
    zcs = np.unique(DrK["za"])
    zc7 = float(zcs[np.argmin(np.abs(zcs - DrK["h"].mean() / 2 - KZ))])
    rows7 = dep_rows(DrK, [6.0], "rec")[6.0]
    r7 = min(rows7, key=lambda r: abs(r[1] - zc7))
    yc7 = r7[3] + 0.4 - 0.2
    Dr7 = inject_road(DrK, X + LIP["x"][0], yc7, X + LIP["x"][1], yc7, 0.4, zc7, float(np.median(DrK["h"])))
    d7 = dep_job(DmK, Dr7, stations=sorted(set(stK) | {LIP["x"][0], LIP["x"][1], round(sum(LIP["x"]) / 2, 4)}), sweep=False, excl=False)
    bad7 = sorted(s for s, v in d7["fit"].items() if "skip" not in v and not v.get("ok"))
    control(f"K1W-c7 the lip as a 0.4 road (x +{LIP['x'][0]}..+{LIP['x'][1]}, y {yc7:.3f}, course z-KZ {zc7 - KZ:.4f}) in the P2 receiver: "
            f"row deposited KIT 0 deg at a between-station, only within the road's span", bool(bad7) and
            all(s not in DEP_FULL + [TIP_DEP, MOUTH_DEP] and LIP["x"][0] - 0.21 <= s <= LIP["x"][1] + 0.21 for s in bad7),
            d7["fit_msg"] + f"; failing stations {len(bad7)} at s {min(bad7, default=None)}..{max(bad7, default=None)}")
    RES["ctl_c7"] = dict(failing=bad7, y=yc7, z=zc7)
    # D-C31b-KEY1W-MO controls on the KIT receiver (P2)
    widx, wm = wall_roads(DrK)
    mo1 = dep_job(DmK, road_edit(DrK, idx=widx, dy_out=0.06), sweep=False, excl=False)
    bad = [(s, v["max"]) for s, v in mo1["fit"].items() if "n" in v and not v["ok"] and not v["mouth"] and not v["lead"] and v["max"] > HI]
    control(f"MO-c1 the {len(widx)} P2 pocket-wall roads moved outward 0.06: row deposited KIT 0 deg band 0.08-0.15 at s >= s_m",
            bool(bad), f"{len(bad)} band stations over {HI}, worst {max(bad, key=lambda t: t[1]) if bad else None}; " + mo1["fit_msg"][:300])
    mo2 = dep_job(DmK, road_edit(DrK, idx=widx, first_s=0.60), sweep=False, excl=False)
    control(f"MO-c2 the P2 pocket-wall roads' first endpoint moved to s 0.60: row deposited KIT 0 deg s_m <= {SM_MAX}",
            not mo2["sm_ok"] and not mo2["fit_ok"], f"s_m {mo2['s_m']}")
    zcs = np.unique(DrK["za"][widx])
    zc3 = float(zcs[np.argmin(np.abs(zcs - DrK["h"].mean() / 2 - KZ))])
    m3 = DrK["za"] == zc3
    mo3 = dep_job(DmK, road_edit(DrK, cut=(m3, 3.0, 4.0)), sweep=False, excl=False)
    bad3 = [s for s, v in mo3["fit"].items() if not v.get("ok", True) and str(v.get("why", "")).startswith("no receiver rows")]
    control(f"MO-c3 the P2 course z-KZ {zc3 - KZ:.4f} deleted for s 3-4 (all its window roads): row deposited KIT 0 deg 'no receiver rows' "
            f"at s >= s_m", bool(bad3) and all(3.0 <= s <= 4.0 for s in bad3),
            f"{len(bad3)} stations with no receiver rows, s {min(bad3, default=None)}..{max(bad3, default=None)}")
    w3 = widx[(DrK["za"][widx] == zc3) & ((DrK["y0"][widx] + DrK["y1"][widx]) < 0)]
    mw = np.zeros(DrK["n"], bool); mw[w3] = True
    mo3b = dep_job(DmK, road_edit(DrK, cut=(mw, 3.0, 4.0)), sweep=False, excl=False)
    bad3b = [(s, v.get("max")) for s, v in mo3b["fit"].items() if not v.get("ok", True)]
    control(f"MO-c3b one P2 wall road ({len(w3)} road, course z-KZ {zc3 - KZ:.4f}, -y side) deleted for s 3-4: row deposited KIT 0 deg band "
            f"(the next perimeter bounds the row)", bool(bad3b) and all(3.0 <= s <= 4.0 for s, _ in bad3b),
            f"{len(bad3b)} failing stations s {min(bad3b, default=(None,))[0]}..{max(bad3b, default=(None,))[0]}, worst side "
            f"{max((m for _, m in bad3b if m is not None), default=None)}")
    RES["ctl_mo"] = dict(mo1=len(bad), mo2=mo2["s_m"], mo3=len(bad3), mo3b=len(bad3b), wall=wm)
    dc = {}
    for job, (plm, om), (plr, orr) in (("KIT", (1, "Fuselage_Fore"), (2, "Fuselage_Aft")), ("PJS31", (7, "PJS_fore"), (7, "PJS_aft"))):
        Dm, Dr = dep_load(A.cpack, plm, A.csj, om), dep_load(A.cpack, plr, A.csj, orr)
        st2 = sorted(set(DEP_FULL + [TIP_DEP, MOUTH_DEP]))
        Mrows = dep_rows(Dm, st2, "male"); Hrows = dep_rows(Dr, st2, "rec")
        Hm2 = dep_poly(Hrows[MOUTH_DEP]); M2 = dep_poly(Mrows[17.5])
        sw2 = Mouth(Hm2).sweep(M2, [("160-200", 160, 200, 1.00, False)], curve=False)
        dc[job] = sw2
        control(f"K1W-c2 main packed plates {plm}/{plr} deposited {job} (centred key): row deposited free-approach 160-200 >= 1.00",
                not sweep_ok(sw2), sweep_msg(sw2))
    RES["ctl_c2"] = dc
    RES["lines"] = LINES
    RES["params"] = dict(PX=PX, EXT=EXT, TR=TR, BND=BND, HPX=HPX, DTH_MIN=DTH_MIN, SLACK0=SLACK0, VROWS=VROWS, LIP=LIP)
    Path(A.out).parent.mkdir(parents=True, exist_ok=True)
    Path(A.out).write_text(json.dumps(jsonable(RES), indent=1, default=str))
    print(f"G-KEY-1WAY SUMMARY: {'PASS' if NFAIL[0] == 0 else 'FAIL'} ({NFAIL[0]} failing gate/control lines) [{time.time() - T0:.0f}s]")
    sys.exit(1 if NFAIL[0] else 0)


if __name__ == "__main__":
    main()
