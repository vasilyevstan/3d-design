"""Open-bottom main wheel wells in aircraft millimetres. No installed lock claim."""
import manifold3d as md
import numpy as np
from scipy.spatial.transform import Rotation

from c3_detail import arr, box, union


def wells():
    def section(start, end, yz):
        return md.CrossSection([yz]).extrude(end-start).transform(
            np.array([[0., 0, 1, start], [1, 0, 0, 0], [0, 1, 0, 0]]))

    # The outer walls taper inwards above the fairing. The forward step
    # in each aft well keeps the stand socket and its shoulders intact.
    wing = section(87.55, 97.10, [(4.12, 0), (10.18, 0), (10.18, 7.25), (9.35, 9.4),
                                  (8.80, 12), (8.65, 13.15), (4.12, 13.15)])
    aft = section(104., 115.30, [(.57, 0), (9.93, 0), (9.93, 7.3), (9.05, 10),
                                 (8.45, 13.25), (8.24, 20.8), (7.69, 21.5), (.57, 21.5)])
    aft += box((98.23, 2.87, 0), (104.10, 8.62, 14.8))
    return union([wing, aft, wing.mirror((0, 1, 0)), aft.mirror((0, 1, 0))])


def stations(kind):
    if kind == "W":
        xs, y, width = [89.9904, 94.6652], 17.1264, 5.17
        pivot, axis = [92.3278, 16., 11.4], [1., 0, 0]
    elif kind == "B":
        xs, y, width = [96.7541, 101.4273, 106.1005], 7.2377, 5.72
        pivot, axis = [100., 7.2377, 13.], [.16, 1., .11]
    else:
        raise ValueError(kind)
    return [(x, y, 1.925) for x in xs], np.array(pivot), np.array(axis)/np.linalg.norm(axis), width


def wheel_course(kind):
    centres, pivot, axis, width = stations(kind)
    # Circumscribe the 1.947 mm rolling envelope, including the full hub span.
    pair = md.Manifold.cylinder(width, 1.952, 1.952, 96, center=True).rotate((90, 0, 0))
    return union([pair.translate(p) for p in centres]), pivot, axis


def check_wells(body, die, stand, spars, glass):
    roi = box((75, -22, -2), (133, 22, 32))
    host = body ^ roi
    if any(part.volume() < -1e-7 for part in host.decompose()):
        raise ValueError("sealed main-gear cavity")
    walls = {name: die.min_gap(part, 3.) for name, part in
             (("stand", stand), ("spars", spars), ("glass", glass))}
    if min(walls.values()) < .8:
        raise ValueError(("thin main bay wall", walls))
    results = {}
    for kind in ("W", "B"):
        gauge, pivot, axis = wheel_course(kind)
        radius = np.linalg.norm(np.cross(arr(gauge)[0] - pivot, axis), axis=1).max()
        steps = int(np.ceil(radius * np.pi / 2 / .049))
        turns = Rotation.from_rotvec(np.linspace(0., -np.pi/2, steps+1)[:, None] * axis)
        moving = gauge.translate(-pivot)
        for hand in ("L", "R"):
            fixed = host.mirror((0, 1, 0)) if hand == "L" else host
            gap, index = min((moving.transform(np.c_[t, pivot]).min_gap(fixed, .5), i)
                             for i, t in enumerate(turns.as_matrix()))
            lower = gap - 2*radius*np.sin(np.pi/(8*steps))
            if lower < .15:
                raise ValueError(("blocked wheel well", kind+hand, lower, 90*index/steps))
            results[kind+hand] = dict(lower_mm=lower, sample_mm=gap, samples=steps+1,
                                      witness_deg=90*index/steps)
    return dict(walls_mm=walls, wheel_to_body=results,
                scope="Tyre gauges versus hull only; no legs, inserts, doors or lock qualification.")
