"""N15 common helpers (geometry I/O, gate/control logging). Build spec: n15/rulings/N15-lead-final.md."""
import json, math, hashlib
from pathlib import Path
import numpy as np
import manifold3d as md
import trimesh
from shapely.geometry import Polygon, MultiPolygon, Point, box, LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely import affinity

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
BUILD = RR / "n15/build"
KIT12 = RR / "n12/gear/kitrows/kit-n12"
REPO = Path("/Users/stanvasilyev/projects/pet/3d_design")
SEG = 96
LINES = []
LOGF = [None]


def emit(s):
    LINES.append(s); print(s, flush=True)
    if LOGF[0]:
        with open(LOGF[0], "a") as f: f.write(s + "\n")


def gate(n, ok, t):
    emit("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t)); return bool(ok)


def ctl(n, passed, t):
    """passed = the gate predicate evaluated on the control; a control must FAIL it"""
    emit("CONTROL %s %s: %s" % (n, "fails the gate as required: NEGATIVE CONTROL OK" if not passed else "PASSES -> CONTROL BROKEN", t))
    return not passed


def info(s): emit("INFO " + s)


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tm2mf(t):
    t = t if isinstance(t, trimesh.Trimesh) else trimesh.load(t)
    return md.Manifold(md.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32)))


def mf2tm(m):
    g = m.to_mesh(); return trimesh.Trimesh(np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts), process=True)


def cs_of(poly):
    polys = [poly] if isinstance(poly, Polygon) else list(poly.geoms)
    loops = []
    for p in polys:
        p = orient(p, 1.0)
        loops.append(np.asarray(p.exterior.coords)[:-1].tolist())
        for h in p.interiors: loops.append(np.asarray(h.coords)[:-1].tolist())
    return md.CrossSection(loops)


def prism_xy(poly, z0, z1):
    return md.Manifold.extrude(cs_of(poly), z1 - z0).translate((0, 0, z0))


def prism_uz(poly, v0, v1):
    """profile in (u, z) extruded across v in [v0, v1]"""
    return md.Manifold.extrude(cs_of(poly), v1 - v0).rotate((90, 0, 0)).translate((0, v1, 0))


def cyl_z(cx, cy, r, z0, z1, r1=None, seg=SEG):
    return md.Manifold.cylinder(z1 - z0, r, r if r1 is None else r1, seg).translate((cx, cy, z0))


def cyl_v(u, z, r, v0, v1, seg=SEG):
    """cylinder along v (y axis) at (u, z) from v0 to v1"""
    return md.Manifold.cylinder(v1 - v0, r, r, seg).rotate((-90, 0, 0)).translate((u, v0, z))


def circ(u, z, r, n=SEG): return Point(u, z).buffer(r, quad_segs=max(8, n // 4))


def rot2(g, deg, c): return affinity.rotate(g, deg, origin=c, use_radians=False)


def bodies(m): return [c for c in m.decompose() if abs(c.volume()) > 1e-6]


def save(m, p):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    mf2tm(m).export(p); return p


def section(m, z):
    """horizontal section of a manifold as a shapely (Multi)Polygon"""
    cs = m.slice(float(z)); g = Polygon()
    for comp in cs.decompose():
        q = Polygon()
        for r_ in comp.to_polygons():
            if len(r_) >= 3: q = q.symmetric_difference(Polygon(r_).buffer(0))
        g = g.union(q)
    return g


def section_v(m, v):
    """vertical section at y = v, as a shapely polygon in (x, z)"""
    mm = m.rotate((-90, 0, 0))   # (x, y, z) -> (x, z, -y)
    # after rotate(-90 about X): y' = z, z' = -y ; slice at z' = -v gives (x, y'=z)
    return section(mm, -v)


# ------------------------------------------------------------------ A3.2: free-face probe bands registered to the CAD breadth
EYE_V_FACE = 0.64


def crown_reg(meta, v):
    """N15 A3.2: a free-face probe band |v| beyond the W crown narrowing (|v| > W_CROWN_V inside u x z band) is registered to the
    CAD breadth: it reads at the same depth below the narrowed face, v_reg = sign(v) (W_CROWN_V - (EYE_V - |v|)) (0.58 -> 0.39).
    Returns (band box in (u, z) or None, v_reg). Bands inside the narrowed breadth (0, +-0.30) are unchanged."""
    wc = (meta or {}).get("w_crown")
    if not wc or abs(v) <= wc["v"] + 1e-9: return None, v
    vr = math.copysign(wc["v"] - (EYE_V_FACE - abs(v)), v)
    return box(wc["u"][0], wc["z"][0], wc["u"][1], wc["z"][1]), vr


def reg_section(fn, v, meta):
    """(u, z) section fn(v) outside the A3.2 crown band, fn(v_reg) inside it (the CAD section at each v, as A2.5 registers to
    the corrected skin); unchanged where no narrowing applies"""
    bx, vr = crown_reg(meta, v)
    s = fn(v)
    if bx is None: return s
    return s.difference(bx).union(fn(vr).intersection(bx))
