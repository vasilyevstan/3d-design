"""N10 A2: re-cut the stand socket axis from the N9 15.0 deg to the ruled stand pitch (+10.0 deg nose-up), so the neck is world-vertical.
The N9 socket is a prism with axis dX/dZ = -tan15 (top forward) and a roof perpendicular to the axis at axial depth 11.895 from the mouth.
New: the same perpendicular section (11.27 x 5.75 with the 1.6 x 1.55 aft-port chamfer), the same mouth centre (173.615, 0, 8.3),
the same axial depth, and axis dX/dZ = -tan(T). The old cavity is filled first (white only; no other colour volume within 4.5 of it)."""
import json, numpy as np, manifold3d as M
from shapely.geometry import Polygon
from pathlib import Path
SJ = Path(__file__).resolve().parents[1]/"sockets/sockets.json"
T0 = 15.0; Z_PROF = None; MOUTH = np.array([173.615, 0.0, 8.30]); DEPTH = 11.895
def _old_profile():
    s = json.load(open(SJ))["sockets"]["STAND"]
    P = Polygon(s["profile_xy"]).simplify(0.01)
    # this horizontal section is the level whose front wall is at 166.078: z = 8.3 + (167.78-166.078)/tan15
    z = 8.3+(167.7795-166.078)/np.tan(np.radians(T0))
    return np.array(P.exterior.coords[:-1]), z
def prism(T, grow=0.0, z0=4.0, z1=24.0, depth=DEPTH):
    xy, zp = _old_profile()
    if grow:
        xy = np.array(Polygon(xy).buffer(grow, join_style="mitre", mitre_limit=10).exterior.coords[:-1])
    t0, t = np.tan(np.radians(T0)), np.tan(np.radians(T))
    xm = xy[:, 0]-t0*(8.3-zp)                         # old horizontal profile moved to the mouth plane z 8.3 along the old axis
    xm = MOUTH[0]+(xm-MOUTH[0])*np.cos(np.radians(T0))/np.cos(np.radians(T))   # same perpendicular section on the new axis
    pts = np.vstack([np.c_[xm-t*(z-8.3), xy[:, 1], np.full(len(xy), z)] for z in (z0, z1)])
    P = M.Manifold.hull_points(pts.astype(np.float64))
    n = np.array([-np.sin(np.radians(T)), 0, np.cos(np.radians(T))]); p = MOUTH+(depth+grow)*n
    return P.trim_by_plane((-n).tolist(), float(-(n@p)))     # keep below the roof (perpendicular to the axis)
def recut(white, T, local_hull):
    """white: Manifold of the fore white volume; local_hull: Manifold hull of the local skin (fill never leaves the skin)."""
    # grow 0.5 into solid white (no other volume within 4.5) and the local skin hull raised 0.01: a 0.03 margin left
    # zero-thickness films at the coincident Y walls (genus 4 -> 5); this form keeps genus 4 and one component
    fill = prism(T0, grow=0.5) ^ local_hull.translate([0, 0, 0.01])
    w = white+fill
    r = w-prism(T)
    return r, dict(fill_added=w.volume()-white.volume(), new_cut_vol=prism(T).volume(), genus=r.genus(), components=len(r.decompose()))
