"""C30 fit probes: section a mesh on a plane perpendicular to a joint axis and return the void (host) or the male (part)
rectangle bounds in the joint's (e1, e2) frame. Used by c30kit.py (recut, gate G3) on C29 and C30 STLs."""
import numpy as np
import trimesh
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union


def frame(axis):
    a = np.asarray(axis, float); a /= np.linalg.norm(a)
    e1 = np.array([1.0, 0, 0]) if abs(a[0]) < 0.9 else np.array([0, 0, 1.0])
    e1 = e1 - a * (e1 @ a); e1 /= np.linalg.norm(e1)
    e2 = np.cross(a, e1)
    return a, e1, e2


def section_polys(mesh, origin, axis):
    a, e1, e2 = frame(axis)
    s = mesh.section(plane_origin=origin, plane_normal=a)
    if s is None:
        return None
    polys = []
    for ent in s.entities:
        p = s.vertices[ent.points] - origin
        q = np.column_stack([p @ e1, p @ e2])
        if len(q) >= 4:
            pg = Polygon(q).buffer(0)
            if pg.area > 1e-6:
                polys.append(pg)
    if not polys:
        return None
    # even-odd fill: XOR of rings
    out = polys[0]
    for pg in polys[1:]:
        out = out.symmetric_difference(pg)
    return out


def void_rect(mesh, origin, axis, r=8.0):
    """Bounds (u0, u1, v0, v1) of the empty region around the origin within radius r, or None if the origin is solid."""
    S = section_polys(mesh, origin, axis)
    disk = Point(0, 0).buffer(r, 64)
    if S is None:
        return None
    if S.contains(Point(0, 0)):
        return None
    empty = disk.difference(S)
    for g in getattr(empty, "geoms", [empty]):
        if g.contains(Point(0, 0)) or g.distance(Point(0, 0)) < 1e-6:
            return g.bounds
    return None


def solid_rect(mesh, origin, axis):
    S = section_polys(mesh, origin, axis)
    if S is None:
        return None
    for g in getattr(S, "geoms", [S]):
        if g.contains(Point(0, 0)):
            return g.bounds
    return None
