"""C31c: deposited gear detail and the full-span T3 fallback, in addition to Z6/J8/P5.

Usage: c31cgear.py OUT --p5=RUN --pjt=RUN --prior=C31b.gcode.3mf
RUN is the parent of design/ or pjt/. C31B_REF_PACK also supplies --prior.
All probes are in installed mm, on bead-width unions of model roads only.
For each detail test both solid stock and adjacent negative space. Controls
delete that stock or fill the space on the same deposited sections. Also
require each detail to reject the corresponding registered C31b plate, including
the natural nozzle rounding already present on square tyres.
"""
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Point

import c31pjtg as Z

Q, C = Z.Q, Z.C
PRIOR_SHA = {5: "e222b9c717c73df2f0f248e1c678689e6b53452b01e83047dfd45efcd90d9207",
             6: "f63054a8b880d2bbdd8ec00e37be1ed13ab9c258c894fd104833878bfdd1692e"}


def section(roads, obj, z, tool):
    mask = Q.om(roads, obj, tool) & (roads["zr"] == z)
    return Q.P.capsule_union(roads, mask)


def detail(roads, obj, proof):
    """Per feature: fraction of a core strip covered and of a relief strip obstructed."""
    tests = {}

    def probe(name, stock, gap, a, b, c, d, radius=.10):
        def strip(p, q):
            xy = [(obj.ox + u, obj.oy + (-v if obj.kind == "leg" else v)) for u, v in (p, q)]
            return (Point(xy[0]) if p == q else LineString(xy)).buffer(radius)

        core, relief = strip(a, b), strip(c, d)

        def measure(m, n):
            return m.intersection(core).area / core.area, n.intersection(relief).area / relief.area

        tests.setdefault(name, []).append((measure(stock, gap), measure(stock.difference(core), gap),
                                           measure(stock, gap.union(relief))))

    if obj.kind == "leg":
        wing = obj.fam == "wing"
        lo, hi = (6.05, 10.95) if wing else (5.84, 9.13)
        mid = (lo + hi) / 2
        for z in (.36, .52, .68, .84, 1.00):
            s = section(roads, obj, z, 0)
            for w in (lo, hi):
                probe("link", s, s, (-1.48, w), (-2.92, mid), (-1.76, mid), (-1.98, mid))
                if z > .60:  # above the bed-side leaf
                    probe("collar", s, s, (1.68, w - .20), (1.68, w + .20), (1.72, mid - .23), (1.72, mid + .23))
            if wing:
                probe("stay", s, s, (-1.65, 15.46), (-2.81, 19.78), (-1.76, 18.18), (-1.76, 19.30))
                if z <= .52:
                    probe("door", s, s, (3.98, 12.4), (3.98, 17.35), (3.98, 6.3), (3.98, 10.2))
                    probe("door", s, s, (2.27, 5.6), (2.27, 9.8), (4.13, 18.94), (4.13, 19.26))
        return tests, None

    nose = obj.kind == "nose"
    if nose:
        for w in (7.36, 7.66, 12.60, 12.91):
            z = round(.2 + .16 * round((obj.pz(w) + .08 - .2) / .16), 4)
            s = section(roads, obj, z, 0)
            probe("nose-band", s, s, (1.44, -.30), (1.44, .30), (1.96, -.30), (1.96, .30))
        for w in np.arange(8.1, 12.32, .16):
            z = round(.2 + .16 * round((obj.pz(w) + .08 - .2) / .16), 4)
            mid = z - .08 - obj.oz - obj.utp
            r = np.interp(mid, [7.49, 10.01, 12.67], [.74, 1.23, .74])
            # Measure between the links, outside the expected barrel and
            # its upper band lead-in (r 1.10 -> 1.68, w 11.65 -> 12.35).
            clear = max(1.125, np.interp(mid, [11.65, 12.35], [1.10, 1.68])) + .295
            s = section(roads, obj, z, 0)
            for sign in (-1, 1):
                probe("nose-link", s, s, (-r, sign * r), (-r - .12, sign * (r + .12)),
                      (-clear, -.20), (-clear, .20))

    setbacks = {}
    for z in (3.40, 3.56):  # both courses straddling the axle line
        white = section(roads, obj, z, 0)
        tread = white if proof else section(roads, obj, z, 3)
        all_roads = white.union(tread)
        for x in ([0.] if nose else obj.ti["axles_u"]):
            for sign in (-1, 1):
                v = sign * ((C.NOSE_TRACK / 2 if nose else C.DUAL) + C.TW / 2)
                face = v - sign * .26
                for side in (-1, 1):
                    probe("boss", white, all_roads, (x, face), (x + side * .30, face),
                          (x + side * 1.04, face), (x + side * 1.20, face))
                    # Face corner removed, tread still at full radius inboard.
                    tip = x + side * (C.TR - .045)
                    y = v - sign * .045
                    probe("shoulder", tread, all_roads,
                          (x + side * (C.TR - .20), v - sign * .75),
                          (x + side * (C.TR - .20), v - sign * 1.30), (tip, y), (tip, y), .045)
                    # A square wheel still has ~0.10-0.12 of setback at
                    # the corner just from the round bead. Measure both
                    # shoulders against the full square tyre envelope.
                    for label, face_y in (("outer", v), ("inner", v - sign * C.TW)):
                        corner = Point(obj.ox + x + side * C.TR, obj.oy + face_y)
                        setbacks.setdefault((x, sign, label), []).append(corner.distance(all_roads))
    # Four points (fore/aft x two courses) on each face of each tyre.
    # Inboard, measure the typical cut per tyre, not a single seam.
    outer = min(min(ds) for (_, _, label), ds in setbacks.items() if label == "outer")
    inner = min(np.median(ds) for (_, _, label), ds in setbacks.items() if label == "inner")
    limit = .20 if nose else .14
    return tests, (outer, inner, limit)


def limits(result, feature, i=0):
    tests, setback = result
    coverage, filled = np.asarray(tests[feature])[:, i].T
    ok = min(coverage) >= .80 and max(filled) <= .10
    text = f"stock min {min(coverage):.3f} gap max {max(filled):.3f}"
    if feature == "shoulder":
        outer, inner, limit = setback
        ok &= min(outer, inner) >= limit
        text += f"; setback outer min {outer:.4f}, inner worst tyre median {inner:.4f} (require >= {limit} mm)"
    return ok, text


def full_pin(roads, obj):
    mass, cg, _ = Z.deposit(roads, obj)
    angles = (68., 69.5, 70.27) if obj.fam == "wing" else (0., 25.)

    def values(pin_g):
        return [mass * (-cg[0] * math.cos(math.radians(a)) + cg[2] * math.sin(math.radians(a))) /
                (mass + pin_g) for a in angles]

    result = values(C.PIN_MASS[9.52])
    ok = Q.gate(f"FULL-PIN {obj.name} 9.52 mm >= 1.30", min(result) >= 1.30,
                f"roads {mass:.7f} g angles {angles} L {np.round(result, 7).tolist()}")
    wrong = values(.40)
    return ok & Q.control(f"FULL-PIN {obj.name} overweight pivot 0.40 g", min(wrong) >= 1.30, f"min {min(wrong):.5f}")


def bounds(roads, obj):
    mask = Q.om(roads, obj)
    return np.array([(min(roads[k][mask]), max(roads[k][mask])) for k in ("x0", "y0")])


def plate(proof):
    path = Path(Q.opt("pjt" if proof else "p5")) / ("pjt" if proof else "design")
    info = json.loads((path / ("pjt_info.json" if proof else "p5_info.json")).read_text())
    project = path / ("C31_PJT31.gcode.3mf" if proof else "C31_P5_gear.gcode.3mf")
    assert hashlib.sha256(project.read_bytes()).hexdigest() == info["sha256"]
    rows = {k: v for k, v in info["objects"].items() if v["kind"] in ("truck", "leg", "nose")
            and v.get("role") not in ("kappa", "ctl")}
    assert len(rows) == (4 if proof else 9)
    roads, objs = Q.load(project, 1, rows)
    Q.out(f"== {project.name} sha256 {info['sha256']}")
    prior = Path(Q.opt("prior", os.environ.get("C31B_REF_PACK", "")))
    number = 6 if proof else 5
    assert Q.gcode_sha(prior, number) == PRIOR_SHA[number], f"Need C31b plate {number} for detail controls"
    old, old_objs = Q.load(prior, number, rows)
    err = max(abs(bounds(old, old_objs[k]) - bounds(roads, obj)).max() for k, obj in objs.items())
    assert err <= .05, f"Different plate layout: {err:.4f} mm"
    Q.out(f"INFO C31b plate {number} {PRIOR_SHA[number]}: max bbox difference {err:.4f} mm")
    ok = True
    for obj in objs.values():
        if obj.kind == "truck":
            ok &= full_pin(roads, obj)
        result = detail(roads, obj, proof)
        previous = detail(old, old_objs[obj.name], proof)
        for feature, data in result[0].items():
            label = f"DETAIL {obj.name} {feature}"
            good, text = limits(result, feature)
            ok &= Q.gate(label, good, f"{len(data)} probes {text}")
            for i, fault in enumerate(("stock removed", "gap filled"), 1):
                ok &= Q.control(f"{label} {fault}", *limits(result, feature, i))
            ok &= Q.control(f"{label} C31b", *limits(previous, feature))
    return ok


if __name__ == "__main__":
    passed = plate(False) & plate(True)
    Q.out("SUMMARY c31cgear: " + ("PASS" if passed else "FAIL"))
    (Q.OUT / "c31cgear.txt").write_text("\n".join(Q.LINES) + "\n")
    sys.exit(0 if passed else 1)
