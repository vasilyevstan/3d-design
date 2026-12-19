"""N-L4: compare the exposed nose leg in the registered port camera.

Run `python nose_profile.py airborne-c.jpg` to remeasure the source. For CAD,
pass compare(airborne.calibrate(), parts) all installed leg solids in aircraft
mm, including links and retention hardware, excluding tyres, panels and skin.
"""

import argparse
import json
from pathlib import Path

import manifold3d as md
import numpy as np
from scipy.ndimage import map_coordinates

import airborne


HEIGHTS = np.r_[np.arange(3.625, 7., .25), 7.075]
OBSERVED = [1.60, 1.90, 1.82, 1.56, 1.65, 2.38, 2.99, 2.68, 2.16, 2.45, 2.08, 1.99]
TARGET = np.r_[OBSERVED, [OBSERVED[-1]] * 3]


def bands(widths):
    if np.shape(widths) != HEIGHTS.shape or not np.isfinite(widths).all():
        raise ValueError("Need all 15 registered nose-leg widths")
    rows = []
    for i, (z, width, target) in enumerate(zip(HEIGHTS, widths, TARGET)):
        rows.append(dict(z_mm=z, target_mm=target, width_mm=width, delta_mm=width-target,
                         source="photo C" if i < len(OBSERVED) else "design limit (door obscures strut)",
                         passed=bool(abs(width-target) <= .50 + 1e-10)))
    return rows


def runs(x, occupied):
    spans = np.flatnonzero(np.diff(np.r_[False, occupied, False])).reshape(-1, 2)
    # Ten 0.01 mm samples; report first and last sample centres, not cell edges.
    return [(x[i], x[j-1]) for i, j in spans if j-i >= 10]


def remeasure(path):
    from PIL import Image

    camera = np.asarray(airborne.calibrate(path)["projection"])
    with Image.open(path) as image:
        luma = np.asarray(image.convert("L"), float)
    x = np.arange(500, 1641) / 100
    xx, zz = np.meshgrid(x, HEIGHTS)
    uv = airborne.project(camera, np.stack((xx, np.zeros_like(xx), zz), axis=-1))
    values = map_coordinates(luma, np.moveaxis(uv[..., ::-1], -1, 0) - .5, order=1)
    lines = [runs(x, row <= 120) for row in values]
    if not all(lines):
        raise ValueError("Missing photo-C silhouette")
    widths = np.array([row[-1][1] - row[0][0] for row in lines])
    if not np.allclose(widths[:12], OBSERVED, atol=1e-9, rtol=0):
        raise ValueError(f"Photo-C leg trace changed: {widths[:12]}")
    piston = widths.copy()
    piston[:4] = [row[0][1] - row[0][0] for row in lines[:4]]
    if any(row["passed"] for row in bands(piston)[:4]):
        raise ValueError("Piston without torque link passed N-L4")
    if widths[-2:].min() <= 4.14 or any(row["passed"] for row in bands(widths)[12:]):
        raise ValueError("Door mistaken for strut")
    return dict(visible_mm=widths[:12].tolist(), obscured_design_limit_mm=TARGET[12:].tolist(),
                piston_control_mm=piston[:4].tolist(), door_control_mm=widths[12:].tolist())


def projected_widths(triangles):
    """Intersect projected triangles, combining touching runs before filtering."""
    x, z = triangles.transpose(2, 0, 1)
    grid = np.arange(np.floor(x.min()*100)-1, np.ceil(x.max()*100)+2) / 100
    low, high = z.min(axis=1), z.max(axis=1)
    widths = []
    for height in HEIGHTS:
        keep = (low <= height) & (high >= height)
        u, v = x[keep], z[keep]
        w = np.roll(v, -1, axis=1)
        cross = (v > height) != (w > height)
        t = np.divide(height-v, w-v, out=np.zeros_like(v), where=cross)
        hits = u + t*(np.roll(u, -1, axis=1) - u)
        end = cross | (v == height)
        start = grid.searchsorted(np.where(end, hits, np.inf).min(axis=1) - 1e-10)
        stop = grid.searchsorted(np.where(end, hits, -np.inf).max(axis=1) + 1e-10)
        counts = np.bincount(start, minlength=len(grid)) - np.bincount(stop, minlength=len(grid))
        line = runs(grid, counts.cumsum() > 0)
        widths.append(line[-1][1] - line[0][0] if line else 0.)
    return widths


def compare(report, parts):
    camera = np.asarray(report["projection"])
    ref = airborne.calibrate()
    if (report["photo_sha256"] != ref["photo_sha256"] or camera.shape != (3, 4)
            or not np.allclose(camera, ref["projection"], atol=1e-7, rtol=0)):
        raise ValueError("N-L4 requires the registered photo-C perspective camera")
    # A ray through each vertex, expressed at y=0. Dropping y instead would
    # displace outboard features by up to 0.30 mm (more than a whole band).
    plane = np.linalg.solve(camera[:, [0, 2, 3]], camera)
    triangles, boxes = [], []
    for name, part in parts.items():
        if part.status() != md.Error.NoError or part.is_empty() or part.volume() <= 0:
            raise ValueError(f"Invalid nose-leg owner: {name}")
        leg = part.trim_by_plane([0, 0, -1], -7.15)
        body = leg.trim_by_plane([0, 0, 1], 3.50)
        if leg.status() != md.Error.NoError or body.status() != md.Error.NoError:
            raise ValueError(f"Failed to section nose-leg owner: {name}")
        if not body.is_empty():
            boxes.append(body.bounding_box())
        if not leg.is_empty():
            mesh = leg.to_mesh64()
            triangles.append(airborne.project(plane, mesh.vert_properties[:, :3])[mesh.tri_verts])
    if not boxes:
        raise ValueError("No exposed leg between 3.50 and 7.15 mm")
    lo = np.min(boxes, axis=0)[:2]
    hi = np.max(boxes, axis=0)[3:5]
    dx, width = hi-lo
    symmetry = abs(hi[1]+lo[1])
    rows = bands(projected_widths(np.concatenate(triangles)))
    caps_ok = bool(dx <= 4.0 and width <= 4.14 and symmetry <= .25)
    return dict(owners=sorted(parts), camera_sha256=ref["photo_sha256"], bands=rows,
                dx_mm=dx, width_mm=width, asymmetry_mm=symmetry, caps_passed=caps_ok,
                passed=caps_ok and all(r["passed"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photo", type=Path)
    print(json.dumps(remeasure(parser.parse_args().photo), indent=2, allow_nan=False))
    print("NEGATIVE CONTROL OK piston only and door-contaminated bands")
