"""A380 wheel coupon positive-path audit: python coupon_positive.py OUT.

Reads manifest.json, the listed bed-coordinate STLs and Metadata/plate_1.gcode.
Writes coupon_positive.json even for a failed or incomplete audit. Exit 0 means
the measured digital gates cleared, 1 a measured failure, 2 incomplete evidence.
No clearance, physical release, support removal or motion is certified here.
"""

import argparse
import hashlib
import io
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

import manifold3d as m3d
import numpy as np
import shapely as sh
from scipy.optimize import least_squares
from shapely.affinity import affine_transform

from coupon_paths import EPS, load_solid, parse_gcode, polygon, rr, section


Q = 16
EMPTY = sh.Polygon()
TANGENT, LOSS, FOOT = .40, .15, .03
CLEAR, FAIL, HOLD = "CLEAR_MEASURED_GATES", "FAIL", "INCOMPLETE"


def xyz(values):
    return [rr(v) for v in values]


def digest(b):
    return hashlib.sha256(b).hexdigest()


def rings(geom):
    for p in sh.get_parts(geom):
        if p.geom_type == "Polygon" and not p.is_empty:
            yield p.exterior
            yield from p.interiors


def prism(geom, low, high):
    loops = [np.asarray(r.coords)[:-1] for r in rings(geom)]
    if not loops or high <= low:
        return m3d.Manifold()
    return m3d.CrossSection(loops, m3d.FillRule.EvenOdd).extrude(high-low).translate((0, 0, low))


def combined(solids):
    return m3d.Manifold.batch_boolean(solids, m3d.OpType.Add)


def box3(lo, hi):
    return m3d.Manifold.cube(np.subtract(hi, lo)).translate(lo)


def band(solid, lo, hi):
    return solid.trim_by_plane((0, 0, 1), lo).trim_by_plane((0, 0, -1), -hi)


def shadow(solid):
    if solid.is_empty():
        return EMPTY
    return polygon(m3d.CrossSection(solid.project().to_polygons()))


class Gate:
    def __init__(self):
        self.failures, self.missing = {}, {}

    def issue(self, key, witness, status=FAIL):
        ledger = self.failures if status == FAIL else self.missing
        rec = ledger.setdefault(key, {"count": 0, "first": witness})
        rec["count"] += 1

    def floor(self, key, lower, upper, threshold, where):
        if lower < threshold-EPS:
            self.issue(key, dict(where, measured_bounds=xyz([lower, upper]), minimum=threshold),
                       FAIL if upper < threshold-EPS else HOLD)

    def ceiling(self, key, lower, upper, threshold, where):
        if upper > threshold+EPS:
            self.issue(key, dict(where, measured_bounds=xyz([lower, upper]), maximum=threshold),
                       FAIL if lower > threshold+EPS else HOLD)

    def result(self):
        return {"status": FAIL if self.failures else HOLD if self.missing else CLEAR,
                "violations": self.failures, "incomplete_evidence": self.missing}


class Frame:
    """Local radial (u,v), axial t, and horizontal bed (u,s); v points upwards."""
    def __init__(self, wheel):
        self.origin = np.asarray(wheel["axis_origin"], dtype=float)
        a = np.asarray(wheel["axis"], dtype=float)
        if (self.origin.shape != (3,) or a.shape != (3,) or not np.isfinite([self.origin, a]).all()
                or abs(np.linalg.norm(a)-1) > .001):
            raise ValueError("axis_origin must be finite and axis a unit 3-vector")
        self.a = a/np.linalg.norm(a)
        self.c = np.linalg.norm(self.a[:2])
        if self.c < .01:
            raise ValueError("vertical axle is outside the upright/tipped wheel ruling")
        self.s = self.a[:2]/self.c
        self.u = np.array([self.s[1], -self.s[0], 0])
        self.v = np.cross(self.u, self.a)
        self.rotation = np.vstack((self.u, self.v, self.a))
        self.transform = np.column_stack((self.rotation, -self.rotation @ self.origin))
        self.horizontal = [*self.u[:2], *self.s, -self.u @ self.origin, -self.s @ self.origin[:2]]

    def bed(self, geom):
        return affine_transform(geom, self.horizontal) if not geom.is_empty else EMPTY

    def to_bed(self, u, s):
        return xyz(self.origin[:2] + u*self.u[:2] + s*self.s)

    def strip(self, geom, z, tlo, thi):
        if geom.is_empty:
            return EMPTY
        x, y, X, Y = geom.bounds
        a = self.a[2]*(z-self.origin[2])
        lo, hi = max(y-1, (tlo-a)/self.c), min(Y+1, (thi-a)/self.c)
        return geom.intersection(sh.box(x-1, lo, X+1, hi)) if lo < hi else EMPTY


def edge_envelopes(beads):
    if not beads:
        return [], []
    paths = [b.path for b in beads]
    r = np.array([b.radius for b in beads])
    e = np.array([b.error for b in beads])
    # Inscribed/circumscribed tessellations. Never enlarge a positive witness
    # or shrink an ambiguous/forbidden contact to pass a threshold.
    return (sh.buffer(paths, np.maximum(0, r-e), quad_segs=Q),
            sh.buffer(paths, (r+e)/math.cos(math.pi/(2*Q)), quad_segs=Q))


class Body:
    def __init__(self, name, solid, layers):
        self.name, self.solid, self.layers = name, solid, layers
        self.cad, self.beads, self.inside, self.outside = [], [], [], []
        self.deposits = {}

    def add(self, cut, items):
        self.cad.append(cut)
        self.beads.append(items)
        self.inside.append(sh.union_all([b[1] for b in items]))
        self.outside.append(sh.union_all([b[2] for b in items]))

    def deposited(self, outer=False):
        if outer not in self.deposits:
            pieces = []
            for layer, items, geom in zip(self.layers, self.beads, self.outside if outer else self.inside):
                if not items:
                    continue
                pieces.append(prism(geom, layer.z-layer.h, layer.z))
                extra = defaultdict(list)
                for b, inner, outside in items:
                    if b.height > layer.h+EPS:
                        extra[b.height].append(outside if outer else inner)
                for h, shapes in extra.items():
                    pieces.append(prism(sh.union_all(shapes), layer.z-h, layer.z-layer.h))
            self.deposits[outer] = combined(pieces)
            if self.deposits[outer].status() != m3d.Error.NoError:
                raise ValueError(f"{self.name}: invalid deposited envelope")
        return self.deposits[outer]


def register(solids, layers, gate):
    bodies = {n: Body(n, s, layers) for n, s in solids.items()}
    bounds = np.array([s.bounding_box() for s in solids.values()])
    x, y = bounds.min(axis=0)[:2] - .6
    X, Y = bounds.max(axis=0)[3:5] + .6
    model_count = 0
    support = []
    for k, layer in enumerate(layers):
        z = layer.z-layer.h/2
        cuts = {n: section(s, z) for n, s in solids.items()}
        near = [b for b in layer.beads if b.bbox[0] <= X and b.bbox[2] >= x
                and b.bbox[1] <= Y and b.bbox[3] >= y]
        owned, supports = defaultdict(list), []
        if near:
            inner, outer = edge_envelopes(near)
            paths = [b.path for b in near]
            r = [b.radius+b.error for b in near]
            hits, check = [], []
            for cut in cuts.values():
                hits.append(sh.intersects(outer, cut))
                check.append(sh.distance(paths, cut) <= np.asarray(r)+EPS)
            names = list(cuts)
            for i, b in enumerate(near):
                owners = [n for n, h in zip(names, hits) if h[i]]
                verified = [n for n, h in zip(names, check) if h[i]]
                w = {"layer": k+1, "line": b.line, "xy_mm": xyz(b.mid), "feature": b.feature,
                     "body_masks": owners, "distance_masks": verified}
                if len(verified) > 1:
                    gate.issue("cross_body_bead", w)
                if owners != verified:
                    gate.issue("body_mask_disagreement", w, HOLD)
                if b.auxiliary:
                    if "support" in b.feature.lower():
                        supports.append(outer[i])
                elif len(owners) == 1 and owners == verified:
                    if b.feature.strip().lower() in ("", "untagged"):
                        gate.issue("model_vs_auxiliary_feature_not_identified", w, HOLD)
                    owned[owners[0]].append((b, inner[i], outer[i]))
                    model_count += 1
                elif not owners:
                    gate.issue("unregistered_model_move", w, HOLD)
        for prime in layer.stationary:
            px, py, _ = prime["xyz_mm"]
            if px is None or py is None or x <= px <= X and y <= py <= Y:
                gate.issue("unresolved_stationary_deposit", prime, HOLD)
        support.append(sh.union_all(supports))
        for n, b in bodies.items():
            b.add(cuts[n], owned[n])
    return bodies, support, model_count


def common_components(sections):
    parents, last = [], []

    def root(i):
        while i != parents[i]:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    for shape in sections:
        now = []
        for p in sh.get_parts(shape):
            if p.area <= EPS:
                continue
            i = len(parents)
            parents.append(i)
            for j, prev in last:
                if p.intersects(prev) and p.intersection(prev).area > EPS:
                    parents[root(j)] = root(i)
            now.append((i, p))
        last = now
    return len({root(i) for i in range(len(parents))})


def support_ledger(body, support, gate):
    records = []
    for k, (inside, outside) in enumerate(zip(body.inside, body.outside)):
        if inside.is_empty:
            continue
        prev = body.inside[k-1] if k else inside
        maybe = body.outside[k-1] if k else outside
        starts = []
        for p in sh.get_parts(inside):
            if p.area <= EPS or p.intersection(prev).area > EPS:
                continue
            w = {"body": body.name, "layer": k+1, "z_mm": rr(body.layers[k].z),
                 "xy_mm": xyz(p.representative_point().coords[0]), "island_mm2": rr(p.area)}
            starts.append(w)
            possible = any(o.intersects(p) and o.intersects(maybe) for o in sh.get_parts(outside))
            external = any(p.intersects(s) for s in support[max(0, k-3):k])
            # A separately deposited support is not proof of MG6 or of an axle foot.
            gate.issue("external_support_needs_MG6" if external else "isolated_model_start", w,
                       HOLD if external or possible else FAIL)
        shared = inside.intersection(prev).area
        records.append({"layer": k+1, "z_mm": rr(body.layers[k].z), "model_area_mm2": rr(inside.area),
                        "prior_own_overlap_mm2": rr(shared) if k else None,
                        "supported_fraction": rr(shared/inside.area), "bed": not k,
                        "unwitnessed_islands": starts})
    return records


def section_chords(cad, deposit):
    """Sweep *all* s-intervals, not chosen probes. Edges are affine in an interval.

    On a CAD chord >= .40 no two disjoint runs can each cover chord-.15.
    Thus one and the same deposited interval must pass at both ends of each
    interval; coverage loss for that pair is convex between its endpoints.
    """
    events = defaultdict(lambda: [[], []])
    edges = []
    for kind, geometry in enumerate((cad, deposit)):
        for ring in rings(geometry):
            pts = np.asarray(ring.coords)
            for (x, y), (X, Y) in zip(pts[:-1], pts[1:]):
                if abs(Y-y) < 1e-10:
                    continue
                slope = (X-x)/(Y-y)
                i = len(edges)
                edges.append((kind, x-y*slope, slope))
                events[min(y, Y)][1].append(i)
                events[max(y, Y)][0].append(i)
    levels, active = sorted(events), [set(), set()]
    worst, witnessed, intervals = None, 0, 0
    for lo, hi in zip(levels, levels[1:]):
        ended, begin = events[lo]
        for i in ended:
            active[edges[i][0]].discard(i)
        for i in begin:
            active[edges[i][0]].add(i)
        if hi-lo < 1e-9 or not active[0]:
            continue
        mid = (lo+hi)/2
        order = [sorted(ids, key=lambda i: edges[i][1]+mid*edges[i][2]) for ids in active]
        if any(len(ids) % 2 for ids in order):
            raise ValueError("unpaired edges in layer chord sweep")
        def intervals_at(ids, s):
            xs = [edges[i][1]+s*edges[i][2] for i in ids]
            return list(zip(xs[::2], xs[1::2]))
        c0, c1 = (intervals_at(order[0], s) for s in (lo, hi))
        d0, d1 = (intervals_at(order[1], s) for s in (lo, hi))
        for ca, cb in zip(c0, c1):
            wa, wb = ca[1]-ca[0], cb[1]-cb[0]
            if max(wa, wb) < TANGENT-EPS:
                continue
            A, B = 0., 1.
            if min(wa, wb) < TANGENT and abs(wb-wa) > EPS:
                f = min(1., max(0., (TANGENT-wa)/(wb-wa)))
                if wa < wb:
                    A = f
                else:
                    B = f
            intervals += 1

            def at(f):
                left, right = (a+f*(b-a) for a, b in zip(ca, cb))
                widths = [max(0., min(right, a[1]+f*(b[1]-a[1])) -
                              max(left, a[0]+f*(b[0]-a[0]))) for a, b in zip(d0, d1)]
                width = max(widths, default=0.)
                idx = widths.index(width) if widths else -1
                return (right-left-width, idx, (lo+f*(hi-lo), left, right, width))

            a, b = at(A), at(B)
            samples = [a, b]
            if a[1] != b[1] and max(a[0], b[0]) <= LOSS+EPS:
                # The identity switched: locate an actual deficient chord at the handoff.
                l, h = A, B
                for _ in range(50):
                    f = (l+h)/2
                    m = at(f)
                    if m[0] > LOSS+EPS:
                        samples.append(m)
                        break
                    if m[1] == a[1]:
                        l = f
                    else:
                        h = f
            bad = max(samples, key=lambda p: p[0])
            witnessed += int(bad[0] <= LOSS+EPS and a[1] == b[1])
            if worst is None or bad[0] > worst[0]:
                worst = bad
    rec = {"eligible_intervals": intervals, "witnessed_intervals": witnessed,
           "max_chord_loss_mm": None, "worst": None}
    if worst is not None:
        s, left, right, width = worst[2]
        rec.update(max_chord_loss_mm=rr(worst[0]), worst={"bed_axial_s_mm": rr(s),
                   "radial_u_edges_mm": xyz([left, right]), "cad_chord_mm": rr(right-left),
                   "continuous_deposit_mm": rr(width), "required_mm": rr(right-left-LOSS)})
    return rec


def audit_chords(body, frame, ranges, gate):
    rows = {name: [] for name, _, _ in ranges}
    for k, layer in enumerate(body.layers):
        if body.cad[k].is_empty:
            continue
        z = layer.z-layer.h/2
        cad = frame.bed(body.cad[k])
        own = frame.bed(body.inside[k])
        outer = None
        for name, lo, hi in ranges:
            cut = frame.strip(cad, z, lo, hi)
            if cut.is_empty or not cut.area:
                continue
            # Trim only the search extent; retain the true CAD and bead edges.
            window = sh.box(*cut.bounds).buffer(.001, join_style="mitre")
            rec = section_chords(cut, own.intersection(window))
            rec.update(layer=k+1, z_mid_mm=rr(z))
            if rec["worst"]:
                w = rec["worst"]
                w["bed_xy_mm"] = frame.to_bed(sum(w["radial_u_edges_mm"])/2, w["bed_axial_s_mm"])
            if rec["witnessed_intervals"] != rec["eligible_intervals"]:
                if outer is None:
                    outer = frame.bed(body.outside[k])
                upper = section_chords(cut, outer.intersection(window))
                rec["optimistic"] = upper
                gate.issue("section_chord", dict(body=body.name, section=name, layer=k+1, **rec["worst"]),
                           FAIL if upper["witnessed_intervals"] != upper["eligible_intervals"] else HOLD)
            rows[name].append(rec)
    return rows


def intervals(geom, direction):
    rows = []
    for p in sh.get_parts(geom):
        if p.area <= EPS:
            continue
        vals = sh.get_coordinates(p) @ direction
        rows.append((float(vals.min()), float(vals.max())))
    merged = []
    for lo, hi in sorted(rows):
        if merged and lo <= merged[-1][1]+EPS:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    return merged


def runs(items):
    groups = []
    for entry in items:
        b = entry[0]
        pts = np.asarray(b.path.coords)
        if len(pts) < 2:
            continue
        d = pts[-1]-pts[0]
        length = np.linalg.norm(d)
        unit = d/max(length, EPS)
        if (groups and b.feature == groups[-1][0][0][0].feature
                and getattr(b, "predecessor", b.line-1) == groups[-1][0][-1][0].line
                and np.linalg.norm(pts[0]-groups[-1][1]) < 1e-5 and unit @ groups[-1][2] > .995):
            groups[-1][0].append(entry)
            groups[-1] = (groups[-1][0], pts[-1], groups[-1][2])
        else:
            groups.append(([entry], pts[-1], unit))
    return [g[0] for g in groups]


def bridge_support(group, prev, outer=False):
    i = 2 if outer else 1
    footprint = group[0][i] if len(group) == 1 else sh.union_all([b[i] for b in group])
    pts = np.vstack([np.asarray(b[0].path.coords) for b in group])
    axis = pts[-1]-pts[0]
    length = np.linalg.norm(axis)
    if length <= EPS:
        return None
    axis /= length
    chord = (pts-pts[0]) @ axis
    if np.min(np.diff(chord)) < -.001:
        return None
    if sh.covered_by(footprint, prev):
        return {"fully_supported": True, "minimum_feet_mm": [rr(length)]*2, "unsupported_spans_mm": []}
    contacts = intervals(footprint.intersection(prev), axis)
    start, end = float(pts[0] @ axis), float(pts[-1] @ axis)
    # Free tips of the round capsule outside the drawing move are not bridges.
    # Each unsupported span of the *move* needs a positive contact on either side.
    gaps, feet, details = [], [], []
    limits = [[-math.inf, -math.inf], *contacts, [math.inf, math.inf]]
    for left, right in zip(limits, limits[1:]):
        lo, hi = max(start, left[1]), min(end, right[0])
        if hi-lo > EPS:
            gaps.append(rr(hi-lo))
            feet.append([left[1]-left[0] if math.isfinite(left[0]) else 0.,
                         right[1]-right[0] if math.isfinite(right[0]) else 0.])
            details.append(dict(span=hi-lo,feet=feet[-1],left_terminal=not math.isfinite(left[0]),right_terminal=not math.isfinite(right[0])))
    if not feet:
        # Connected projected contact everywhere is not enough for a curved or
        # side-supported move. Require the actual centreline to be supported.
        lines = sh.union_all([e[0].path for e in group])
        if not prev.covers(lines):
            return None
    return {"fully_supported": not gaps, "minimum_feet_mm": xyz(np.min(feet, axis=0) if feet else [length]*2),
            "unsupported_spans_mm": gaps,"gap_details":details}


def tagged_bridges(body, declared, gate):
    found, result = set(), []
    for k, entries in enumerate(body.beads):
        for group in runs(entries):
            ids = [e[0].line for e in group]
            explicit = declared.intersection(ids)
            tagged = bool(explicit) or "bridge" in group[0][0].feature.lower()
            if not tagged and not k:
                continue
            found.update(explicit)
            prev = body.inside[k-1] if k else EMPTY
            lower = bridge_support(group, prev)
            if not tagged and (lower is None or not lower["unsupported_spans_mm"]):
                continue
            rec = {"body": body.name, "layer": k+1, "z_mm": rr(body.layers[k].z), "lines": ids,
                   "feature": group[0][0].feature, "declared": sorted(explicit), "minimum_mm": FOOT,
                   "identified_by": "declaration/feature" if tagged else "free span in lower-layer contact projection"}
            upper = bridge_support(group, body.outside[k-1] if k else EMPTY, True)
            rec.update(own_overlap=lower, optimistic_overlap=upper)
            if lower is None or min(lower["minimum_feet_mm"]) < FOOT-EPS:
                gate.issue("bridge_own_feet" if tagged else "untagged_run_without_two_own_feet", rec, FAIL if tagged and upper is not None
                           and min(upper["minimum_feet_mm"]) < FOOT-EPS else HOLD)
            result.append(rec)
    return result, found


def axial_feet(group, prev, frame, z, half_lane, outer=False):
    own = frame.bed(sh.union_all([e[2 if outer else 1] for e in group]).intersection(prev))
    lengths = []
    for lo, hi in ((-math.inf, -half_lane), (half_lane, math.inf)):
        land = frame.strip(own, z, lo, hi)
        spans = intervals(land, [0, frame.c])
        lengths.append(max((b-a for a, b in spans), default=0.))
    return lengths


def first_axle(body, frame, half_lane, gate):
    tipped = abs(frame.a[2]) > .001
    for k, entries in enumerate(body.beads):
        layer = body.layers[k]
        z = layer.z-layer.h/2
        if not entries:
            continue
        lo, hi = ((-half_lane+.001, half_lane-.001) if tipped else (-.001, .001))
        target = frame.strip(frame.bed(body.cad[k]), z, lo, hi)
        if target.is_empty:
            continue
        candidates = [g for g in runs(entries)
                      if any(frame.bed(e[1]).intersects(target) for e in g)]
        if not candidates:
            continue
        rec = {"layer": k+1, "z_mm": rr(layer.z), "runs": [], "minimum_each_foot_mm": FOOT}
        for g in candidates:
            prev = body.inside[k-1] if k else EMPTY
            maybe = body.outside[k-1] if k else EMPTY
            if tipped:
                # The two tyre faces are not both on the same horizontal layer.
                # Check the two ends of the issued run on previous own deposition;
                # full face-to-face continuity is measured in the true axle frame.
                a, b = bridge_support(g, prev), bridge_support(g, maybe, True)
                low = a["minimum_feet_mm"] if a else [0., 0.]
                high = b["minimum_feet_mm"] if b else None
            else:
                low = axial_feet(g, prev, frame, z, half_lane)
                high = axial_feet(g, maybe, frame, z, half_lane, True)
            w = {"lines": [e[0].line for e in g], "feature": g[0][0].feature,
                 "from_xy_mm": xyz(g[0][0].path.coords[0]), "to_xy_mm": xyz(g[-1][0].path.coords[-1]),
                 "previous_own_feet_mm": xyz(low), "optimistic_feet_mm": xyz(high) if high is not None else None}
            rec["runs"].append(w)
            if min(low) < FOOT-EPS:
                gate.issue("first_axle_own_feet", dict(body=body.name, layer=k+1, minimum_mm=FOOT, **w),
                           FAIL if high is not None and min(high) < FOOT-EPS else HOLD)
        return rec
    gate.issue("missing_first_axle_path", {"body": body.name})
    return None


def area_at_origin(geom):
    pieces = [p for p in sh.get_parts(geom) if p.area > EPS and p.covers(sh.Point(0, 0))]
    return max(pieces, key=lambda p: p.area, default=EMPTY)


def common_core(solid, half_lane, radius):
    # A radial point belongs to the through-core iff the whole straight line
    # between the two embedded feet is material. Project *void*, not material:
    # a disconnected axle or a local nick otherwise looks like a full shaft.
    window = box3((-radius, -radius, -half_lane-FOOT), (radius, radius, half_lane+FOOT))
    all_through = sh.box(-radius, -radius, radius, radius).difference(shadow(window-solid))
    g = area_at_origin(all_through)
    height = 0.
    if not g.is_empty:
        line = g.intersection(sh.LineString([(0, -radius), (0, radius)]))
        height = max((i.length for i in sh.get_parts(line) if i.covers(sh.Point(0, 0))), default=0.)
    return g, height


def audit_core(body, frame, cad, inside, outside, half_lane, design_d, nose, gate):
    limit = design_d/2+.25
    middle = area_at_origin(section(cad, 0))
    lower, height = common_core(inside, half_lane, limit)
    upper, high = common_core(outside, half_lane, limit)
    w = {"body": body.name, "lane_mm": rr(2*half_lane), "embed_each_mm": FOOT,
         "cad_mid_section_mm2": rr(middle.area), "deposited_mid_section_mm2": rr(section(inside, 0).area),
         "common_area_bounds_mm2": xyz([lower.area, upper.area]),
         "continuous_core_height_bounds_mm": xyz([height, high]), "required_area_fraction": .75,
         "required_height_mm": .70 if nose else .85, "layers": []}
    if middle.is_empty:
        gate.issue("CAD_axle_absent", {"body": body.name, "axial_station_mm": 0.})
    else:
        ratio = [lower.area/middle.area, upper.area/middle.area]
        w["through_area_ratio_bounds"] = xyz(ratio)
        gate.floor("axle_area", *ratio, .75, {"body": body.name})
    gate.floor("axle_core_height", height, high, w["required_height_mm"], {"body": body.name})
    # Issued layer midpoints on the mid-lane plane. At a tip, this is in
    # addition to the actual oblique CAD/bed layer chords, not a rotated XY test.
    for k, layer in enumerate(body.layers):
        v = (layer.z-layer.h/2-frame.origin[2])/frame.c
        line = sh.LineString([(-limit, v), (limit, v)])
        expected = middle.intersection(line)
        cw = expected.length
        if cw < TANGENT-EPS:
            continue
        widths = [max((s.length for s in sh.get_parts(g.intersection(expected))), default=0.) for g in (lower, upper)]
        row = {"layer": k+1, "z_mid_mm": rr(layer.z-layer.h/2), "radial_v_mm": rr(v),
               "cad_chord_mm": rr(cw), "face_to_face_chord_bounds_mm": xyz(widths)}
        gate.floor("axle_lane_chord", *widths, cw-LOSS, dict(body=body.name, **row))
        w["layers"].append(row)
    return w


def subfeature_volumes(body, frame, cad, half_lane, gate):
    # Allocate issued E without double counting. E is uniform along the
    # recovered portion of a move; split each segment at the true axial faces.
    totals = np.zeros(3)
    for layer, entries in zip(body.layers, body.beads):
        for b, _, _ in entries:
            p = np.asarray(b.path.coords)
            t = (p-frame.origin[:2]) @ frame.a[:2]+(layer.z-b.height/2-frame.origin[2])*frame.a[2]
            idx = np.searchsorted([-half_lane, half_lane], t)
            if (idx == idx[0]).all():
                totals[idx[0]] += b.volume
                continue
            lengths = np.linalg.norm(np.diff(p, axis=0), axis=1)
            for a, c, volume in zip(t, t[1:], b.volume*lengths/lengths.sum()):
                steps = [0., 1.]
                if abs(a-c) > EPS:
                    steps += [(v-a)/(c-a) for v in (-half_lane, half_lane) if min(a,c) < v < max(a,c)]
                steps.sort()
                for l, h in zip(steps, steps[1:]):
                    j = np.searchsorted([-half_lane, half_lane], a+(l+h)*(c-a)/2)
                    totals[j] += (h-l)*volume
    result = {}
    for name, material, volume in zip(("tyre_minus", "axle", "tyre_plus"), totals,
                                       (cad.trim_by_plane((0,0,-1), half_lane).volume(),
                                        band(cad, -half_lane, half_lane).volume(),
                                        cad.trim_by_plane((0,0,1), half_lane).volume())):
        ratio = material/volume if volume > EPS else None
        rec = {"cad_mm3": rr(volume), "attributed_E_mm3": rr(material),
               "ratio": rr(ratio) if ratio is not None else None}
        if ratio is None or ratio < .85-EPS:
            gate.issue("feature_volume", dict(body=body.name, feature=name, minimum_ratio=.85, **rec))
        result[name] = rec
    return result


def hole_at(geom, centre=(0., 0.)):
    point = sh.Point(centre)
    if geom.covers(point):
        return None
    holes = [sh.Polygon(r) for p in sh.get_parts(geom) if p.geom_type == "Polygon" for r in p.interiors]
    return min((p for p in holes if p.covers(point)), key=lambda p: p.area, default=None)


def fit_bore(hole, material=None):
    outline = hole.boundary if hole is not None else material
    if outline is None or outline.is_empty or outline.covers(sh.Point(0, 0)):
        return None
    # Equal angular weight on the lower half and cheeks, excluding the
    # deliberately non-circular teardrop roof. Fit x, y AND radius; nominal CAD
    # centre is only a ray seed/registration landmark, never the fit result.
    dirs = directions()[180:].tolist()+[[1., 0.]]
    rays = sh.linestrings([[[0., 0.], (np.asarray(d)*8).tolist()] for d in dirs])
    hits = sh.intersection(rays, outline)
    keep = ~sh.is_empty(hits)
    if keep.sum() < .9*len(hits) or not keep[:10].any() or not keep[-10:].any():
        return None
    distances = sh.distance(sh.Point(0, 0), hits[keep])
    pts = np.asarray(dirs)[keep]*distances[:, None]
    def residual(p):
        return np.linalg.norm(pts-p[:2], axis=1)-p[2]
    fit = least_squares(residual, [0., 0., np.median(distances)], loss="soft_l1", f_scale=.04)
    if not fit.success or not np.isfinite(fit.x).all():
        return None
    return {"centre_uv_mm": xyz(fit.x[:2]), "fitted_radius_mm": rr(fit.x[2]),
            "rms_mm": rr(np.sqrt(np.mean(fit.fun**2))), "max_residual_mm": rr(max(abs(fit.fun))),
            "sample_count": len(pts), "closed_bore_ring": hole is not None}


def directions():
    a = np.deg2rad(np.arange(360))
    return np.column_stack((np.cos(a), np.sin(a)))


def bore_evidence(hosts, frame, gate, wheelname):
    candidates = []
    for body in hosts:
        geom = section(body.solid.transform(frame.transform), 0)
        if hole_at(geom) is not None:
            candidates.append(body)
    if len(candidates) != 1:
        gate.issue("bore_host_not_unique", {"wheel": wheelname, "hosts": [b.name for b in candidates]}, HOLD)
        return None, None
    host = candidates[0]
    fits = []
    for outer in (False, True):
        geom = section(host.deposited(outer).transform(frame.transform), 0)
        fits.append(fit_bore(hole_at(geom), geom))
    result = {"host": host.name, "axial_station_mm": 0., "inner_envelope_fit": fits[0], "outer_envelope_fit": fits[1]}
    if any(f is None for f in fits):
        gate.issue("deposited_bore_fit_unresolved", dict(wheel=wheelname, **result), HOLD)
        return host, result
    provisional = any(not f["closed_bore_ring"] or f["rms_mm"] > .10 or f["max_residual_mm"] > .20 for f in fits)
    if provisional:
        gate.issue("deposited_bore_fit_provisional", dict(wheel=wheelname, **result), HOLD)
    centres = np.array([f["centre_uv_mm"] for f in fits])
    centre = centres.mean(axis=0)
    result.update(provisional=provisional, centre_uv_mm=xyz(centre), centre_bed_xyz_mm=xyz(frame.origin+centre @ frame.rotation[:2]),
                  fit_envelope_delta_mm=rr(np.linalg.norm(centres[0]-centres[1])))
    return host, result


def tyre_support(solid, side, centre):
    half = solid.trim_by_plane((0, 0, side), 0)
    if half.is_empty():
        return None
    # A support maximum of a polygonal solid is attained at a vertex. The
    # hull is taken AFTER splitting the actual 3-D slab envelope at the axle
    # midplane, so an opposite tyre, especially a tipped one, cannot mask loss.
    verts = np.asarray(half.to_mesh64().vert_properties)[:, :2]
    hull = sh.convex_hull(sh.multipoints(verts))
    if hull.geom_type != "Polygon":
        return None
    return np.max((sh.get_coordinates(hull)-centre) @ directions().T, axis=0)


def radius_gates(wheel, lo, hi, r, gate):
    for i, (l, h) in enumerate(zip(lo, hi)):
        inf, sup = int(l.argmin()), int(h.argmax())
        w = {"wheel": wheel, "tyre": i, "radius_mm": r}
        gate.floor("minimum_rolling_radius", l[inf], h.min(), r-.12,
                   dict(w, angle_deg=inf))
        gate.ceiling("maximum_rolling_radius", l.max(), h[sup], r+.12, dict(w, angle_deg=sup))
        gate.ceiling("runout_spread", max(0., l.max()-h.min()), h.max()-l.min(), .20, dict(w, angles_deg=[inf, sup]))
    min_diff = np.maximum(0, np.maximum(lo[0]-hi[1], lo[1]-hi[0]))
    max_diff = np.maximum(hi[0]-lo[1], hi[1]-lo[0])
    k = int(max_diff.argmax())
    gate.ceiling("paired_wobble", min_diff.max(), max_diff[k], .10, {"wheel": wheel, "angle_deg": k})
    return {"max_wobble_bounds_mm": xyz([min_diff.max(), max_diff[k]]), "worst_angle_deg": k}


def calipers(geom):
    p = sh.get_coordinates(geom.convex_hull)
    if len(p) < 3:
        return None
    proj = p @ directions().T
    return np.ptp(proj, axis=0)


def outer_depth(solid, face, front):
    hits = solid.ray_cast((0, 0, face+.25), (0, 0, front))
    return face-hits[0].position[2] if hits else None


def full_floor(solid, mouth, inner, outer):
    # Subtract actual material from the full aperture column. A void's axial
    # projection is an interval; a centre ray alone cannot certify the floor.
    column = prism(mouth, inner, outer)
    void = column-solid
    gaps = sorted((p.bounding_box()[2], p.bounding_box()[5]) for p in void.decompose() if p.volume() > EPS)
    bands = []
    start = inner
    for lo, hi in gaps:
        if lo > start+EPS:
            bands.append([start, min(lo, outer)])
        start = max(start, hi)
    if start < outer-EPS:
        bands.append([start, outer])
    return max((b-a for a, b in bands), default=0.), [xyz(pair) for pair in bands]


def dish_measure(cad, inside, outside, side, half_lane, nominal, od, gate, wheelname):
    def oriented(s):
        return (s if side > 0 else s.mirror((0, 0, 1))).trim_by_plane((0, 0, 1), half_lane)
    cad, inside, outside = map(oriented, (cad, inside, outside))
    where = {"wheel": wheelname, "side": side}
    if any(s.is_empty() for s in (cad, inside, outside)):
        gate.issue("missing_tyre_or_dish", where)
        return where
    face = cad.bounding_box()[5]
    cad_depth = outer_depth(cad, face, half_lane)
    rec = dict(where, cad_outer_t_mm=rr(face), cad_central_depth_mm=None if cad_depth is None else rr(cad_depth),
               design_diameter_mm=nominal, design_depth_mm=.30, minimum_floor_mm=.45,
               maximum_OD_fraction=.46, diameter_tolerance_mm=.10)
    if cad_depth is None or abs(cad_depth-.30) > .001:
        gate.issue("CAD_dish_depth", rec.copy())
    cadhole = hole_at(section(cad, face-.15))
    if cadhole is None:
        gate.issue("missing_CAD_outer_dish", where)
    else:
        d = calipers(cadhole)
        rec["cad_diameter_range_mm"] = xyz([d.min(), d.max()])
        if np.max(abs(d-nominal)) > .01:
            gate.issue("CAD_dish_diameter", dict(where, measured_mm=rec["cad_diameter_range_mm"], design_mm=nominal))
        inner_void = prism(cadhole, half_lane+.001, half_lane+.30)-cad
        rec["CAD_inboard_recess_mm3"] = rr(inner_void.volume())
        if inner_void.volume() > .00001:
            gate.issue("CAD_inboard_dish", dict(where, missing_mm3=rec["CAD_inboard_recess_mm3"]))
    df = inside.bounding_box()[5]
    rec["deposited_outer_t_mm"] = rr(df)
    depth = outer_depth(inside, df, half_lane)
    rec["deposited_central_depth_mm"] = None if depth is None else rr(depth)
    sections = []
    mouths = []
    for depth in (.05, .15, .225):
        t = df-depth
        # Adding deposited material shrinks an aperture: reverse lower/upper.
        # A closed pocket underneath a skin is not a dish. Its opening must
        # remain clear from the outside through the entire measured depth.
        l, h = (hole_at(shadow(band(s, t, s.bounding_box()[5]+.001))) for s in (outside, inside))
        srec = {"t_from_centre_mm": rr(t), "below_deposited_face_mm": depth}
        sections.append(srec)
        if l is None or h is None:
            centre_filled = rec["deposited_central_depth_mm"] is not None and rec["deposited_central_depth_mm"] < depth-EPS
            gate.issue("dish_mouth_not_witnessed", dict(where, **srec, centre_filled=bool(centre_filled)),
                       FAIL if centre_filled else HOLD)
            continue
        dl, dh = calipers(l), calipers(h)
        srec.update(minimum_diameter_bounds_mm=xyz([dl.min(), dh.min()]),
                    maximum_diameter_bounds_mm=xyz([dl.max(), dh.max()]))
        gate.floor("dish_diameter_min", dl.min(), dh.min(), nominal-.10, dict(where, **srec))
        gate.ceiling("dish_diameter_max", dl.max(), dh.max(), nominal+.10, dict(where, **srec))
        if od is not None:
            fractions = [float((dl/od[1]).max()), float((dh/od[0]).max())]
            srec["maximum_directional_fraction_OD_bounds"] = xyz(fractions)
            gate.ceiling("dish_to_OD", *fractions, .46, dict(where, **srec))
        else:
            gate.issue("missing_deposited_OD", where, HOLD)
        mouths.append((l, h))
    rec["outer_sections"] = sections
    if mouths:
        # The complete union of observed mouth sections (not a small centre
        # patch) must have a continuous floor. Use the opposite perturbation
        # for the optimistic bound across all valid sections.
        wide, narrow = sh.union_all([p[1] for p in mouths]), sh.intersection_all([p[0] for p in mouths])
        low, bands_low = full_floor(inside, wide, half_lane, df)
        if narrow.area <= EPS:
            gate.issue("no_common_dish_mouth", where, HOLD)
            return rec
        high, bands_high = full_floor(outside, narrow, half_lane, outside.bounding_box()[5])
        rec.update(full_floor_bounds_mm=xyz([low, high]), full_floor_axial_bands_mm=bands_low,
                   optimistic_floor_bands_mm=bands_high)
        gate.floor("deposited_dish_floor", low, high, .45, where)
        # At the inboard face the axle may hide a second recess at its centre.
        # Check the whole central footprint, not just the axial ray.
        t = half_lane+.15
        missing = [wide.difference(section(s, t)).area for s in (inside, outside)]
        rec["inner_face_section"] = {"t_mm": rr(t), "aperture_area_mm2": rr(wide.area),
                                     "uncovered_area_bounds_mm2": xyz(missing[::-1])}
        if missing[0] > EPS:
            gate.issue("inboard_dish_or_unwitnessed_inner_face", dict(where, **rec["inner_face_section"]),
                       FAIL if narrow.difference(section(outside, t)).area > EPS else HOLD)
    return rec


def rect_dims(p):
    if p.is_empty or p.area <= EPS:
        return [0., 0.]
    coords = np.array(p.minimum_rotated_rectangle.exterior.coords)
    sides = np.linalg.norm(np.diff(coords, axis=0), axis=1)
    return [float(sides.min()), float(sides.max())]


def post_check(host, body, frame, half_lane, radius, support, gate):
    bed = sh.box(-radius, -half_lane, radius, half_lane)
    foot = frame.bed(section(host.solid, .0001)).intersection(bed)
    footprints = [p for p in sh.get_parts(foot) if p.area > EPS]
    rec = {"host": host.name, "wheel": body.name, "posts": []}
    if not footprints:
        possible_support = any(frame.bed(s).intersects(bed) for s in support)
        gate.issue("anchor_post_absent", dict(rec, alternative_support_seen=possible_support),
                   HOLD if possible_support else FAIL)
        return rec
    vertices = np.asarray(host.solid.to_mesh64().vert_properties)[:, :3]
    levels = sorted({0., *[float(z) for z in vertices[:, 2] if .0001 < z <= frame.origin[2]]})
    for footprint in footprints:
        dims = rect_dims(footprint)
        c = footprint.representative_point()
        post = {"bed_xy_mm": frame.to_bed(c.x, c.y), "cad_bed_dimensions_mm": xyz(dims),
                "cad_bed_area_mm2": rr(footprint.area)}
        rec["posts"].append(post)
        if dims[0] < .45-.0001 or footprint.area < .45**2-.0001:
            gate.issue("anchor_post_footprint", dict(post, required_mm=[.45, .45]))
        else:
            rect = np.asarray(footprint.minimum_rotated_rectangle.exterior.coords)
            sides = np.diff(rect[:3], axis=0)
            sides *= (.45-.0001)/2/np.linalg.norm(sides, axis=1)[:, None]
            offsets = np.array([sides[0]+sides[1], sides[0]-sides[1], -sides[0]-sides[1], -sides[0]+sides[1]])
            if not any(footprint.covers(sh.Polygon(np.array(mid.coords[0])+offsets))
                       for mid in (footprint.centroid, c, sh.maximum_inscribed_circle(footprint).boundary.geoms[0])):
                gate.issue("solid_post_square_not_witnessed", post.copy(), HOLD)
        if dims[1] > 2*radius or footprint.area > half_lane*radius*2:
            gate.issue("sacrificial_post_not_identified", post.copy(), HOLD)
        model = frame.bed(host.inside[0])
        optimistic = frame.bed(host.outside[0])
        actual = model.intersection(footprint)
        post["first_own_footprint_mm2"] = rr(actual.area)
        if actual.area < EPS:
            gate.issue("anchor_post_missing_deposit", post.copy(), FAIL if not optimistic.intersects(footprint) else HOLD)
        # Do not clip the post bead to nominal CAD when measuring clearance.
        # Select the complete first-layer model island which touches the post.
        gaps = []
        for owner, tyre in ((optimistic, body.outside[0]), (model, body.inside[0])):
            islands = [p for p in sh.get_parts(owner) if p.intersects(footprint)]
            gaps.append(sh.union_all(islands).distance(frame.bed(tyre)) if islands and not tyre.is_empty else None)
        if all(x is not None for x in gaps):
            post["first_layer_tyre_gap_bounds_mm"] = xyz(gaps)
            gate.floor("anchor_post_first_layer_tyre_gap", *gaps, .40, {"host": host.name, **post})
        # Follow the same connected post through actual STL vertex strata.
        # The first expanded beam section is the underside. A constant-width
        # column or a floating boss is not evidence of a designed break neck.
        profile = []
        merger = None
        for a, b in zip(levels, levels[1:]):
            if b-a < .00001:
                continue
            cut = frame.bed(section(host.solid, (a+b)/2))
            touched = [p for p in sh.get_parts(cut) if p.intersects(footprint)]
            if len(touched) != 1:
                break
            g = touched[0]
            if g.area > 1.15*footprint.area and not footprint.buffer(.04).covers(g):
                merger = a
                break
            profile.append((a, b, rect_dims(g)[0]))
        narrow = [p for p in profile if p[2] < dims[0]-.02]
        if not narrow or merger is None:
            gate.issue("anchor_break_neck_unwitnessed", post.copy(), HOLD)
        else:
            neck = min(narrow, key=lambda p:p[2])
            post.update(minimum_neck_width_mm=rr(neck[2]), neck_z_mm=xyz(neck[:2]),
                        beam_merger_z_mm=rr(merger), designed_stub_upper_mm=rr(merger-neck[0]))
            if abs(neck[2]-.20) > .005 or post["designed_stub_upper_mm"] > .10+EPS:
                gate.issue("break_plane_or_stub_not_verified", post.copy(), HOLD)
    return rec


def audit_wheel(w, bodies, hosts, support, mg0, mg8, f2, cradle):
    body = bodies[w["body"]]
    frame = Frame(w)
    r, pitch, width, axle_d, dish_d = [float(w[n]) for n in ("radius", "pitch", "width", "axle_d", "dish_d")]
    if not np.isfinite([r, pitch, width, axle_d, dish_d]).all() or min(r, width, axle_d, dish_d, pitch-width) <= 0:
        raise ValueError(f"{body.name}: invalid wheel dimensions")
    nose = abs(r-1.746) < abs(r-1.925)
    design_r, design_d, design_hub = (1.746, 1., 1.55) if nose else (1.925, 1.20, 1.65)
    if abs(r-design_r) > .005:
        f2.issue("nonstandard_design_radius", {"wheel": body.name, "manifest_mm": r, "required_mm": design_r})
    if abs(axle_d-design_d) > .005:
        mg0.issue("nonstandard_axle_diameter", {"wheel": body.name, "manifest_mm": axle_d, "required_mm": design_d})
    if abs(dish_d-design_hub) > .005:
        f2.issue("nonstandard_dish_diameter", {"wheel": body.name, "manifest_mm": dish_d, "required_mm": design_hub})
    half_lane = (pitch-width)/2
    cad, inside, outside = (s.transform(frame.transform) for s in (body.solid, body.deposited(), body.deposited(True)))
    bounds = [s.bounding_box() for s in (cad, inside) if not s.is_empty()]
    if not any(b[0] < 0 < b[3] and b[1] < 0 < b[4] and b[2] < 0 < b[5] for b in bounds[:1]):
        raise ValueError(f"{body.name}: axis_origin does not register to the rotor")
    result = {"body": body.name, "axis_origin_bed_mm": xyz(frame.origin), "axis": xyz(frame.a),
              "radial_u_bed": xyz(frame.u), "radial_v_bed": xyz(frame.v), "nominal_radius_mm": design_r,
              "section_chords": audit_chords(body, frame, [("tyre_minus", -math.inf, -half_lane),
                    ("axle", -half_lane, half_lane), ("tyre_plus", half_lane, math.inf)], mg0),
              "feature_volumes": subfeature_volumes(body, frame, cad, half_lane, mg0),
              "first_axle_anchors": first_axle(body, frame, half_lane, mg0),
              "axle_core": audit_core(body, frame, cad, inside, outside, half_lane, design_d, nose, mg0)}
    for n, group in result["feature_volumes"].items():
        counts = []
        for s in (inside, outside):
            part = band(s, -half_lane, half_lane) if n == "axle" else s.trim_by_plane(
                (0, 0, 1 if n == "tyre_plus" else -1), half_lane)
            counts.append(sum(p.volume() > EPS for p in part.decompose()))
        group["own_components_inner_outer"] = counts
        if counts != [1, 1]:
            mg0.issue("disconnected_wheel_feature", {"body": body.name, "feature": n, "component_counts": counts},
                      FAIL if counts == [0, 0] or min(counts) > 1 else HOLD)
    host, bore = bore_evidence(hosts, frame, mg8, body.name)
    result["deposited_bore"] = bore
    if host:
        result["anchor_posts"] = post_check(host, body, frame, half_lane, r, support, mg0)
    else:
        mg0.issue("cannot_audit_boss_and_posts_without_registered_host", {"wheel": body.name}, HOLD)
    ctr = np.array(bore["centre_uv_mm"]) if bore and "centre_uv_mm" in bore else None
    # Diameter is translation invariant. Even when the bore fit is absent the
    # dish/OD is measurable, but no radius about the CAD seed is called MG8.
    lo, hi, tyres = [], [], []
    centre = np.zeros(2) if ctr is None else ctr
    for side in (-1, 1):
        l, h = (tyre_support(s, side, centre) for s in (inside, outside))
        cs = tyre_support(cad, side, np.zeros(2))
        t = {"side": side}
        tyres.append(t)
        if cs is None:
            f2.issue("missing_CAD_tyre", {"body": body.name, "side": side})
            continue
        delta = design_r-cs[270]
        t["cad_flat_delta_mm"] = rr(delta)
        if delta > .06+.0002:
            f2.issue("permanent_CAD_flat", {"wheel": body.name, "side": side, "delta_mm": rr(delta), "maximum_mm": .06})
        if l is None or h is None:
            mg8.issue("missing_deposited_tyre", {"wheel": body.name, "side": side})
            f2.issue("missing_deposited_tyre", {"wheel": body.name, "side": side})
            continue
        od = [a+np.roll(a, 180) for a in (l, h)]
        t["deposited_OD_bounds_mm"] = xyz([od[0].min(), od[1].max()])
        if ctr is not None:
            # Include the observed fit change between inner/outer bead bounds.
            err = bore["fit_envelope_delta_mm"]/2
            lo.append(l-err)
            hi.append(h+err)
            t.update(support_lower_mm=xyz(lo[-1]), support_upper_mm=xyz(hi[-1]),
                     min_radius_mm=rr(lo[-1].min()), max_radius_mm=rr(hi[-1].max()),
                     spread_bounds_mm=xyz([max(0., lo[-1].max()-hi[-1].min()), hi[-1].max()-lo[-1].min()]))
        else:
            t["diagnostic_support_at_manifest_origin_not_MG8"] = {"lower_mm": xyz(l), "upper_mm": xyz(h)}
        if not cradle and abs(frame.a[2]) < .001:
            footprints = [frame.strip(frame.bed(s[0]), body.layers[0].z/2,
                          -math.inf if side < 0 else half_lane, -half_lane if side < 0 else math.inf)
                          for s in (body.inside, body.outside)]
            # A disjoint pair of contacts does not span the gap between them.
            chords = [max((b-a for a, b in intervals(p, [1, 0])), default=0.) for p in footprints]
            t["first_layer_contact_chord_bounds_mm"] = xyz(chords)
            f2.floor("first_layer_tread_chord", *chords, .80 if nose else .85, {"wheel": body.name, "side": side})
        else:
            t["first_layer_tread_chord_basis"] = "not the upright on-tread configuration"
        t["dish"] = dish_measure(cad, inside, outside, side, half_lane, design_hub, od, f2, body.name)
    if len(lo) == 2 and not bore["provisional"]:
        result["paired_runout"] = radius_gates(body.name, lo, hi, design_r, mg8)
    elif len(lo) < 2:
        mg8.issue("two_bore_referenced_support_profiles_required", {"wheel": body.name, "count": len(lo)}, HOLD)
    result["tyres"] = tyres
    return result


def overall(states):
    states = set(states)
    return FAIL if FAIL in states else HOLD if not states or HOLD in states else CLEAR


def evaluate(spec, solids, layers):
    mg0, mg8, f2 = Gate(), Gate(), Gate()
    wheels = spec["wheels"]
    if not isinstance(wheels, list) or not wheels:
        raise ValueError("wheel specimen has no wheel descriptions")
    names = [w["body"] for w in wheels]
    if len(set(names)) != len(names) or not set(names) <= solids.keys():
        raise ValueError(f"unregistered or duplicate wheel body: {names}")
    omitted = [n for n in solids if n.lower().startswith(("rotor", "wheelset")) and n not in names]
    if omitted:
        raise ValueError(f"parts without wheel descriptions: {omitted}")
    bodies, support, registered = register(solids, layers, mg0)
    if not registered:
        raise ValueError("no deposited model registered to the specimen in bed coordinates")
    declared, found = set(), set()
    for desc in spec.get("draped_lines", []):
        ids = [desc] if isinstance(desc, int) else desc.get("lines", [desc.get("line")]) if isinstance(desc, dict) else []
        if not ids or not all(isinstance(n, int) and n > 0 for n in ids):
            mg0.issue("unregistered_draped_line_declaration", desc, HOLD)
        else:
            declared.update(ids)
    reports = {}
    hosts = [b for n, b in bodies.items() if n not in names]
    cradles = [b for b in hosts if "cradle" in b.name.lower()]
    tyre_supports = [sh.union_all([s, *[b.outside[k] for b in cradles]]) for k, s in enumerate(support)] if cradles else support
    for name, body in bodies.items():
        volume = sum(b[0].volume for row in body.beads for b in row)
        cad_volume = body.solid.volume()
        ratio = volume/cad_volume
        comps = [common_components(s) for s in (body.inside, body.outside)]
        if comps != [1, 1]:
            mg0.issue("own_model_not_one_component", {"body": name, "component_counts_inner_outer": comps},
                      FAIL if comps == [0, 0] or comps[1] > 1 and comps[0] > 1 else HOLD)
        if ratio < .85-EPS:
            mg0.issue("own_model_volume", {"body": name, "ratio": rr(ratio), "minimum": .85})
        if body.solid.bounding_box()[5] > layers[-1].z+layers[-1].h/2+.001:
            mg0.issue("incomplete_print_height", {"body": name, "cad_top_mm": rr(body.solid.bounding_box()[5]),
                                                  "last_z_mm": rr(layers[-1].z)}, HOLD)
        records, reached = tagged_bridges(body, declared, mg0)
        found.update(reached)
        reports[name] = {"cad_mm3": rr(cad_volume), "attributed_E_mm3": rr(volume),
                         "E_to_CAD_ratio": rr(ratio), "own_model_moves": sum(map(len, body.beads)),
                         "connected_components_inner_outer": comps,
                         "supported_deposit": support_ledger(body, tyre_supports if name in names else support, mg0),
                         "bridge_runs": records}
        if name not in names:
            reports[name]["section_chords"] = audit_chords(body, Frame(wheels[0]),
                                                          [("host", -math.inf, math.inf)], mg0)["host"]
    if declared-found:
        mg0.issue("declared_drape_not_deposited", {"unmatched_Gcode_lines": sorted(declared-found)})
    wheel_reports = []
    cradle = bool(spec.get("cradle")) or bool(cradles)
    for w in wheels:
        wheel_reports.append(audit_wheel(w, bodies, hosts, support, mg0, mg8, f2, cradle))
    checks = {"MG0": mg0.result(), "F2": f2.result(), "MG8": mg8.result()}
    return {"status": overall(g["status"] for g in checks.values()), **checks,
            "MG1": {"status": "NOT_EVALUATED" if checks["MG0"]["status"] == CLEAR else "BLOCKED_BY_MG0",
                    "clearance_claim": False},
            "bodies": reports, "wheels": wheel_reports}


def controls():
    """Analytical controls for the measuring code, not substitute C0-N slices."""
    out = {}

    def check(name, observed, expected, ok, negative=True):
        out[name] = {"observed": observed, "threshold": expected, "ok": bool(ok), "negative": negative}
        if not ok:
            raise RuntimeError(f"control {name}: observed {observed}; expected {expected}")

    def cylinder(r, z0, z1):
        return m3d.Manifold.cylinder(z1-z0, r, circular_segments=128).translate((0, 0, z0))

    full = cylinder(.60, -1.5, 1.5)
    for name, solid, want in (("known_full_axle", full, 1.2),
                              ("axle_deleted", full-band(full, -.1, .1), 0.),
                              ("axle_diameter_0.60", cylinder(.30, -1.5, 1.5), .60)):
        core, h = common_core(solid, 1.1, .85)
        check(name, {"height_mm": rr(h), "area_mm2": rr(core.area)}, "main height >= 0.85 mm",
              abs(h-want) < .001 and (h >= .85) == (want == 1.2), want != 1.2)
    cad = sh.box(-.5, -1, .5, 1)
    cut = cad.difference(sh.box(-.004, .1234, .004, .1236))
    r = section_chords(cad, cut)
    check("sub_pitch_section_dropout", r["worst"], "continuous chord >= 0.85 on every eligible section",
          r["witnessed_intervals"] < r["eligible_intervals"] and r["worst"]["continuous_deposit_mm"] < .50)
    tangent = section_chords(sh.box(0, 0, .399, 1), EMPTY)
    check("known_tangent_exemption", tangent["eligible_intervals"], "0 eligible", not tangent["eligible_intervals"], False)
    frame = Frame({"axis_origin": [0, 0, 1.8], "axis": [0, 1, 0]})

    def bridge_fixture(tip):
        cmds = ["G90", "M83"]
        rows = [(.2, .2, [((-.3, -.65), (.3, -.65), .30), ((-.3, .65), (.3, .65), .30)]),
                (.32, .12, [((0, -.51), (0, tip), .12)])]
        for z, h, row in rows:
            cmds.extend([f"; Z_HEIGHT: {z}", f"; LAYER_HEIGHT: {h}", f"G0 Z{z}",
                         f"; FEATURE: {'Bridge' if z>.2 else 'Outer wall'}"])
            for p, q, w in row:
                e = math.dist(p, q)*(w*h-h*h*(1-math.pi/4))/(math.pi*(1.75/2)**2)
                cmds.extend([f"G0 X{p[0]} Y{p[1]}", f"G1 X{q[0]} Y{q[1]} E{e:.10f}"])
        ls, _ = parse_gcode(iter(cmds))
        body = Body("rotor", full, ls)
        for row in ls:
            i, o = edge_envelopes(row.beads)
            items = list(zip(row.beads, i, o))
            body.add(sh.union_all(o), items)
        gate = Gate()
        record = first_axle(body, frame, .5, gate)
        bridges, _ = tagged_bridges(body, set(), gate)
        return gate, record["runs"][0], bridges[0]

    for name, tip in (("known_two_bridge_feet", .51), ("bridge_foot_clipped_0.10", .41)):
        g, run, bridge = bridge_fixture(tip)
        ok = g.result()["status"] == CLEAR if tip == .51 else {"bridge_own_feet", "first_axle_own_feet"} <= g.failures.keys()
        check(name, {"first_axle_feet_mm": run["previous_own_feet_mm"], "bridge": bridge["own_overlap"]},
              "previous own deposit >= 0.03 mm at BOTH ends", ok, tip != .51)
    tyre = cylinder(1.925, -2.80, 2.80)
    for flat in (.06, .19):
        rolled = tyre.trim_by_plane((0, 1, 0), -1.925+flat)
        hs = [tyre_support(rolled, i, [0, 0]) for i in (-1, 1)]
        g = Gate()
        radius_gates("test", hs, hs, 1.925, g)
        check("flat_0.19" if flat > .1 else "known_flat_0.06", rr(min(hs[0])), "R-0.12 = 1.805 mm",
              ("minimum_rolling_radius" in g.failures) if flat > .1 else g.result()["status"] == CLEAR, flat > .1)
    for diameter in (1.65, 2.20):
        dish = tyre-cylinder(diameter/2, 2.50, 3.)
        g = Gate()
        row = dish_measure(dish, dish, dish, 1, 1.35, 1.65, [3.85, 3.85], g, "test")
        observed = row["outer_sections"][1]["maximum_directional_fraction_OD_bounds"][1]
        check("dish_diameter_2.20" if diameter > 2 else "known_dish_1.65", observed,
              "deposited diameter within 1.65 +/- 0.10 and <= 46% of OD",
              {"dish_diameter_max","dish_to_OD"} <= g.failures.keys() if diameter > 2 else g.result()["status"] == CLEAR,
              diameter > 2)
    beam = box3((-.5,-.4,.43), (.5,.4,.95))
    post = box3((-.25,-.25,0), (.25,.25,.37))+box3((-.10,-.10,.37), (.10,.10,.43))
    for missing in (False, True):
        g = Gate()
        host, body = Body("beam", beam if missing else beam+post, []), Body("rotor", full, [])
        host.inside = host.outside = [EMPTY if missing else sh.box(-.25, -.25, .25, .25)]
        body.inside = body.outside = [sh.box(-.5, 1.1, .5, 2.)]
        evidence = post_check(host, body, frame, 1., 1.925, [], g)
        check("anchor_post_deleted" if missing else "known_supported_post", len(evidence["posts"]),
              ">= 1 same-body deposited bed foot + 0.20 break neck; or qualified MG6 alternative",
              "anchor_post_absent" in g.failures if missing else g.result()["status"] == CLEAR, missing)
    fit = fit_bore(sh.Point(.13,-.04).buffer(.90,quad_segs=96))
    check("known_offset_bore", fit["centre_uv_mm"], "fitted (+0.13,-0.04) within 0.001 mm, not the CAD origin",
          np.linalg.norm(np.array(fit["centre_uv_mm"])-[.13,-.04]) < .001, False)
    tipped = Frame({"axis_origin": [12, 35, 6], "axis": [0, math.sqrt(.5), math.sqrt(.5)]})
    bed = full.transform(np.column_stack((tipped.rotation.T, tipped.origin)))
    h = tyre_support(bed.transform(tipped.transform), 1, [0, 0])
    check("known_tipped_frame", xyz([min(h), max(h)]), "radius 0.60 +/- 0.001",
          max(abs(h-.60)) < .001, False)
    return out


def load_parts(out, paths):
    if not isinstance(paths, dict) or not paths:
        raise ValueError("parts must name separate STL bodies")
    solids, hashes = {}, {}
    for name, p in paths.items():
        path = (out/p).resolve()
        if Path(p).is_absolute() or not path.is_relative_to(out.resolve()) or path.suffix.lower() != ".stl":
            raise ValueError(f"expected STL relative to OUT: {p}")
        payload = path.read_bytes()
        solids[name] = load_solid(payload, name, (0.,0.))
        hashes[name] = digest(payload)
    return solids, hashes


def link_issued_moves(code, layers):
    """Keep comment/width-split moves together, but never splice across travel."""
    ids = {b.line: b for layer in layers for b in layer.beads}
    previous = None
    for line, text in enumerate(code.splitlines(), 1):
        if line in ids:
            ids[line].predecessor = previous
            previous = line
        else:
            cmd = text.partition(b";")[0].strip().upper()
            if re.match(rb"^(?:G(?:0?[0123]|28|92)\s*[XYZEF]|G1[01](?:\s|$)|T\d)", cmd):
                previous = None


def sliced_controls(name, spec, result):
    """Require the injected defect's own measurement, not just a red specimen."""
    labels = spec.get("controls") or spec.get("control") or []
    labels = [labels] if isinstance(labels, str) else labels
    defect = spec.get("injection", spec.get("defect", ""))
    if not labels and (spec.get("control_of") or re.match(r"^(?:C0[-_]N|N[-_]|bad[-_])", name, re.I)):
        labels = [name]
    checks = {}
    for label in labels:
        text = f"{label} {defect} {name}".lower()
        if "flat" in text and ("019" in text or "0.19" in text or "f2" in text or "flat" in str(label).lower()):
            gate, keys, requirement = "MG8", ("minimum_rolling_radius","maximum_rolling_radius","runout_spread"), "R +/- 0.12; spread <= 0.20"
        elif "dish" in text:
            gate, keys, requirement = "F2", ("dish_diameter_max","dish_to_OD"), "nominal +/- 0.10; diameter/OD <= 0.46"
        elif ("clip" in text or "short" in text) and ("foot" in text or "bridge" in text):
            gate, keys, requirement = "MG0", ("first_axle_own_feet","bridge_own_feet"), ">= 0.03 previous own material at both ends"
        elif "post" in text and any(s in text for s in ("delet","miss","absent","remove","no_post")):
            gate, keys, requirement = "MG0", ("anchor_post_absent","anchor_post_missing_deposit"), "deposited same-body bed foot or qualified MG6 alternative"
        elif "axle" in text and any(s in text for s in ("delet","miss","absent","remove","no_axle")):
            gate, keys, requirement = "MG0", ("missing_first_axle_path","CAD_axle_absent"), "deposited axle through full lane"
        elif "axle" in text and any(s in text for s in ("thin","060","0.60","0.6","undersize")):
            gate, keys, requirement = "MG0", ("axle_core_height",), "continuous height >= 0.85 main / 0.70 nose"
        else:
            continue
        violations = result.get(gate, {}).get("violations", {})
        witness = next(({"check": k, **violations[k]["first"]} for k in keys if k in violations), None)
        checks[str(label)] = {"gate": gate, "targeted_failure_observed": witness is not None,
                              "witness": witness, "threshold": requirement}
    return checks


def incomplete(error):
    return {"status": HOLD, "input_error": str(error), "MG0": {"status": HOLD},
            "MG1": {"status": "BLOCKED_BY_MG0", "clearance_claim": False}}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    args = p.parse_args(argv)
    report = {"schema": 1, "status": HOLD, "evaluation_order": ["MG0", "F2", "MG8"],
              "scope": "wheel digital deposition only; MG1 and physical behaviour not evaluated",
              "method": {"units": "mm; one-based issued layer and G-code line; STLs in the bed frame",
                         "deposit": "E-derived swept bead capsules; conservative inner/outer XY bounds, "
                                    "slab from nozzle Z down by strand height. Only previously issued own "
                                    "model paths can anchor a bridge. No auxiliary E is credited to a body.",
                         "attribution": "outer swept polygon vs CAD section, checked against centreline-to-CAD "
                                        "distance plus bead radius and arc error; ambiguous moves never credited",
                         "chords": "live CAD at layer midheight; sweep all transverse chords >= 0.40, "
                                   "one continuous overlapping deposit interval >= chord-0.15",
                         "core": "complement of the void projected through the full lane plus 0.03 in each tyre",
                         "support_angles": "360 entries at 0..359 degrees from radial u towards v; about a "
                                           "lower-half geometric circle fit to the deposited host bore, not CAD",
                         "controls": "analytical harness controls are not claims about C0-N slice results"},
              "specimens": {}, "not_wheel_specimens": []}
    try:
        report["controls"] = controls()
        for name, v in report["controls"].items():
            print(f"{'NEGATIVE' if v['negative'] else 'KNOWN GOOD'} CONTROL OK {name} {v['observed']} | {v['threshold']}")
        data = (args.out/"manifest.json").read_bytes()
        code = (args.out/"Metadata"/"plate_1.gcode").read_bytes()
        report.update(manifest_sha256=digest(data), gcode_sha256=digest(code))
        specs = json.loads(data)
        if not isinstance(specs, dict) or not specs:
            raise ValueError("missing specimen map")
        with io.TextIOWrapper(io.BytesIO(code), encoding="utf-8") as f:
            layers, report["gcode"] = parse_gcode(f)
        link_issued_moves(code, layers)
        report["gcode"]["layer_tops_mm"] = xyz([l.z for l in layers])
        for name, spec in specs.items():
            try:
                if not isinstance(spec, dict) or "kind" not in spec:
                    raise ValueError("specimen missing kind")
                if spec["kind"] != "wheel":
                    if spec.get("wheels"):
                        raise ValueError("wheel description on a non-wheel specimen")
                    report["not_wheel_specimens"].append(name)
                    continue
                solids, hashes = load_parts(args.out, spec["parts"])
                rec = evaluate(spec, solids, layers)
                rec["part_sha256"] = hashes
                checks = sliced_controls(name, spec, rec)
                if checks:
                    rec["sliced_controls"] = checks
                    if not all(c["targeted_failure_observed"] for c in checks.values()) and rec["status"] == CLEAR:
                        rec["status"] = HOLD
            except (OSError, ValueError, TypeError, KeyError, RuntimeError, sh.errors.ShapelyError) as ex:
                rec = incomplete(ex)
            report["specimens"][name] = rec
            print(f"{name}: MG0 {rec['MG0']['status']}; F2 {rec.get('F2',{}).get('status',HOLD)}; "
                  f"MG8 {rec.get('MG8',{}).get('status',HOLD)}; MG1 {rec['MG1']['status']}")
            for label, c in rec.get("sliced_controls", {}).items():
                prefix = "NEGATIVE CONTROL OK" if c["targeted_failure_observed"] else "CONTROL NOT VERIFIED"
                print(f"{prefix} {name}/{label} {c['gate']} {c['witness']} | {c['threshold']}")
        report["status"] = overall(s["status"] for s in report["specimens"].values())
        if not report["specimens"]:
            report["error"] = "no wheel specimens"
    except (OSError, ValueError, TypeError, KeyError, RuntimeError, sh.errors.ShapelyError) as ex:
        report["error"] = str(ex)
        print(f"measurement incomplete: {ex}", file=sys.stderr)
    if args.out.is_dir():
        (args.out/"coupon_positive.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    return {CLEAR: 0, FAIL: 1, HOLD: 2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
