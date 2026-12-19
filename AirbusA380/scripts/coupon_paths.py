"""Measure A380 coupon deposition: python coupon_paths.py OUT [--offset DX DY].

manifest.json maps specimen names to {parts: {body: STL}, center: [x,y], kind: ...}.
All STLs, including optional journal_voids {name: clearance-volume STL}, are in
bed coordinates. --offset translates all CAD into G-code XY, never fits the data.
Optional tread_pairs lists [body, body] pairs subject to the 0.60 mm tread gate
(otherwise applied between distinctly named rotor/wheelset bodies).

Writes OUT/coupon_paths.json, including failed specimens. Exit 0: clear measured
gates; 1: a measured gate failed; 2: incomplete input/evidence or control error.
This is an MG1 path measurement, not motion, support removal or print validation.
"""

import argparse
import bisect
import hashlib
import io
import itertools
import json
import math
import re
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import manifold3d as m3d
import numpy as np
import shapely as sh
import trimesh
from scipy import ndimage


CELL, ARC_ERROR = .02, .0005
HALF_DIAG = CELL / math.sqrt(2)
RUNNING, FIRST, TREAD = .25, .40, .60
LAYER, FIRST_HEIGHT = .12, .20
EPS = 1e-8
FIELDS = re.compile(r"([A-Z])\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))")


def rr(x):
    return round(float(x), 6)


@dataclass
class Bead:
    line: int
    path: object
    radius: float
    error: float
    volume: float
    feature: str
    tool: int
    arc: bool
    layer: int
    height: float
    bbox: tuple = field(init=False)
    mid: tuple = field(init=False)

    def __post_init__(self):
        x, y, X, Y = self.path.bounds
        r = self.radius + self.error
        self.bbox = (x-r, y-r, X+r, Y+r)
        p = self.path if self.path.geom_type=="Point" else self.path.interpolate(.5, normalized=True)
        self.mid = p.coords[0]

    @property
    def auxiliary(self):
        return any(s in self.feature.lower() for s in
                   ("support", "raft", "brim", "skirt", "tower", "purge", "custom", "flush", "stationary prime"))


@dataclass
class Layer:
    z: float
    h: float
    beads: list = field(default_factory=list)
    stationary: list = field(default_factory=list)


def arc_points(p, q, args, cw, center_absolute, origin, scale, start_fraction):
    p, q = np.array(p), np.array(q)
    if "R" in args:
        if "I" in args or "J" in args:
            raise ValueError("arc specifies both R and IJ")
        R = args["R"] * scale
        d = q-p
        chord = np.linalg.norm(d)
        if not (0 < chord <= 2*abs(R) + 1e-6):
            raise ValueError("impossible R arc or ambiguous R full circle")
        sign = (-1 if cw else 1) * (1 if R >= 0 else -1)
        c = (p+q)/2 + sign * np.array([-d[1], d[0]]) / chord * math.sqrt(max(0, R*R-chord*chord/4))
    else:
        if not ("I" in args or "J" in args):
            raise ValueError("arc without R/I/J")
        if center_absolute and not ("I" in args and "J" in args):
            raise ValueError("incomplete absolute arc centre")
        ij = np.array([args.get("I", 0), args.get("J", 0)]) * scale
        c = (np.array(origin[:2]) if center_absolute else p) + ij
    r = np.linalg.norm(p-c)
    mismatch = abs(np.linalg.norm(q-c)-r)
    if r <= 0 or mismatch > .02:
        raise ValueError(f"invalid arc: radius {r:g}, endpoint residual {mismatch:g}")
    a, b = math.atan2(*(p-c)[::-1]), math.atan2(*(q-c)[::-1])
    sign = -1 if cw else 1
    sweep = sign * ((sign*(b-a)) % math.tau or math.tau)
    step = 2*math.acos(max(0, 1-ARC_ERROR/r))
    n = max(1, math.ceil(abs(sweep)*(1-start_fraction)/step))
    angles = a + sweep*np.linspace(start_fraction, 1, n+1)
    pts = c + r*np.column_stack((np.cos(angles), np.sin(angles)))
    if not start_fraction:
        pts[0] = p
    pts[-1] = q
    return pts, r*abs(sweep), ARC_ERROR + mismatch


def parse_gcode(lines):
    """Track *all* moves/resets, including nondeposition and moves outside coupons."""
    layers, diameters, stats = [], [1.75], Counter()
    xyz, origin = [None]*3, [0.]*3
    absolute, e_absolute, center_absolute = True, None, False
    scale, plane, epos, debt, flow, tool = 1., "G17", 0., 0., 1., 0
    feature, dia_source, strand_h = "untagged", "P2S nominal 1.75", None
    for line, text in enumerate(lines, 1):
        code, _, note = text.strip().partition(";")
        note = note.strip()
        if not code:
            k, _, v = note.partition(":")
            if k.lower() == "filament_diameter":
                diameters = [float(s) for s in re.split(r"[,;\s]+", v.strip()) if s]
                if not diameters or min(diameters) <= 0:
                    raise ValueError(f"line {line}: invalid filament diameter")
                dia_source = "G-code header"
            elif k in ("Z_HEIGHT", "Z"):
                z = float(v)
                if layers and z <= layers[-1].z:
                    raise ValueError(f"line {line}: non-increasing plate layer Z {z}")
                h = z - (layers[-1].z if layers else 0)
                strand_h = h
                if not layers:
                    debt = 0.  # startup purge/retract is not object deposition
                layers.append(Layer(z, h))
            elif k in ("LAYER_HEIGHT", "HEIGHT") and layers:
                # Bambu also emits this *inside* a layer: e.g. a 0.40 mm
                # free bridge in a 0.12 mm layer. Never move the plate grid.
                strand_h = float(v)
            elif k in ("FEATURE", "TYPE"):
                feature = v.strip()
            continue
        code = code.strip().upper()
        if not re.match(r"^[GMT][-+]?\d",code):
            continue
        ws = FIELDS.findall(code)
        name, num = ws[0]
        cmd = name + (str(int(num)) if float(num).is_integer() else num)
        a = {k: float(v) for k, v in ws[1:]}
        if cmd in ("G90", "G91"):
            absolute, e_absolute = cmd == "G90", None
        elif cmd in ("G90.1", "G91.1"):
            center_absolute = cmd == "G90.1"
        elif cmd in ("M82", "M83"):
            e_absolute = cmd == "M82"
        elif cmd in ("G17", "G18", "G19"):
            plane = cmd
        elif cmd in ("G20", "G21"):
            scale = 25.4 if cmd == "G20" else 1.
        elif cmd == "G92":
            for i, k in enumerate("XYZ"):
                if k in a:
                    if xyz[i] is None:
                        raise ValueError(f"line {line}: G92 {k} without a known physical coordinate")
                    origin[i] = xyz[i] - a[k]*scale
            if "E" in a:
                epos = a["E"]*scale
        elif cmd == "M221" and "S" in a:
            flow = a["S"] / 100
            if flow < 0:
                raise ValueError(f"line {line}: negative flow")
        elif cmd == "M200" and a.get("D", 0) > 0:
            raise ValueError(f"line {line}: volumetric E unsupported")
        elif name == "T":
            tool = int(num)
        elif cmd in ("G0", "G1", "G2", "G3"):
            old = xyz.copy()
            for i, k in enumerate("XYZ"):
                if k in a:
                    xyz[i] = (origin[i]+a[k]*scale if absolute else
                              None if old[i] is None else old[i]+a[k]*scale)
            if "E" not in a:
                continue
            e = a["E"]*scale
            de = e-epos if (absolute if e_absolute is None else e_absolute) else e
            epos += de
            recovery = min(max(de, 0), debt)
            debt = max(0., debt-de)
            if not layers or de <= recovery + 1e-10 or not flow:
                continue
            arc = cmd in ("G2", "G3")
            if not arc and (not ("X" in a or "Y" in a) or old[:2] == xyz[:2]):
                # A surplus beyond the retraction debt is not an ordinary
                # unretract. Bambu wipe rounding frequently leaves 1e-5 mm E.
                layer = layers[-1]
                if None not in xyz and abs(xyz[2]-layer.z)<=.002:
                    d = diameters[tool] if 0<=tool<len(diameters) else max(diameters)
                    v = (de-recovery)*math.pi*(d/2)**2*flow
                    sphere = (3*v/(4*math.pi))**(1/3)
                    r = max(sphere, math.sqrt(v/(math.pi*layer.h)))
                    layer.beads.append(Bead(line,sh.Point(*xyz[:2]),r,0.,v,"Stationary prime",tool,False,
                                            len(layers)-1,max(2*sphere,layer.h)))
                else:
                    layer.stationary.append({"line":line,"xyz_mm":xyz.copy(),"excess_filament_mm":rr(de-recovery)})
                stats["stationary_surplus_moves"] += 1
                continue
            if None in (*old[:2], *xyz):
                raise ValueError(f"line {line}: unknown deposition position")
            layer = layers[-1]
            if abs(xyz[2]-layer.z) > .002 or old[2] is None or abs(xyz[2]-old[2]) > .002:
                raise ValueError(f"line {line}: nonplanar extrusion at {old[2]}→{xyz[2]}, layer {layer.z}")
            if strand_h <= 0:
                raise ValueError(f"line {line}: nonpositive layer height")
            if arc:
                if plane != "G17":
                    raise ValueError(f"line {line}: depositing in {plane}")
                try:
                    pts, length, err = arc_points(old[:2], xyz[:2], a, cmd == "G2",
                                                  center_absolute, origin, scale, recovery/de)
                except ValueError as ex:
                    raise ValueError(f"line {line}: {ex}") from ex
            else:
                p, q = np.array(old[:2]), np.array(xyz[:2])
                pts, length, err = [p+(q-p)*recovery/de, q], np.linalg.norm(q-p), 0.
            if not 0 <= tool < len(diameters) and len(diameters) != 1:
                raise ValueError(f"line {line}: no filament diameter for T{tool}")
            d = diameters[tool] if len(diameters) > 1 else diameters[0]
            area = de * math.pi*(d/2)**2 * flow / length
            # Stadium section when squashed; round strand for sub-height flow.
            w = (area/strand_h + strand_h*(1-math.pi/4) if area >= math.pi*strand_h**2/4
                 else math.sqrt(4*area/math.pi))
            layer.beads.append(Bead(line, sh.LineString(pts), w/2, err,
                                    (de-recovery)*math.pi*(d/2)**2*flow, feature, tool, arc,
                                    len(layers)-1, max(layer.h,strand_h)))
            stats["arcs" if arc else "straight"] += 1
        elif layers and (cmd in ("G10","G11","G52","G53","G54","G55","G56","G57","G58","G59") or
                         (name=="G" and "E" in a)):
            raise ValueError(f"line {line}: unsupported motion/extrusion state {cmd}")
    if not layers or not any(layer.beads for layer in layers):
        raise ValueError("no deposited moves on identified plate layers")
    for i, layer in enumerate(layers):
        expected = FIRST_HEIGHT if i == 0 else LAYER
        bottom = layers[i-1].z if i else 0.
        if abs(layer.h-expected) > .002 or abs(layer.z-bottom-layer.h) > .002:
            raise ValueError(f"layer {i+1}: unexpected grid (top {layer.z}, height {layer.h})")
    return layers, dict(stats, filament_diameters_mm=diameters, diameter_source=dia_source)


def load_solid(data, name, offset):
    mesh = trimesh.load_mesh(io.BytesIO(data),file_type="stl",process=True)
    solid = m3d.Manifold(m3d.Mesh(np.asarray(mesh.vertices, dtype=np.float32),
                                   np.asarray(mesh.faces, dtype=np.uint32)))
    if solid.status() != m3d.Error.NoError or solid.is_empty() or solid.volume() <= 0:
        raise ValueError(f"{name}: not a positive closed solid ({solid.status()})")
    return solid.translate((*offset, 0))


def section(solid, z):
    return polygon(solid.slice(z))


def polygon(cross):
    loops = cross.to_polygons()
    if not loops:
        return sh.Polygon()
    return sh.build_area(sh.MultiLineString([np.vstack((ring, ring[0])) for ring in loops]))


class Grid:
    def __init__(self, bounds):
        self.o = np.floor((np.min(bounds, axis=0)[:2]-1.5)/CELL)*CELL
        end = np.max(bounds, axis=0)[3:5] + 1.5
        self.shape = tuple(np.ceil((end-self.o)/CELL).astype(int)[::-1])
        self.box = (*self.o, *(self.o+np.array(self.shape[::-1])*CELL))

    def ij(self, xy):
        return tuple(np.floor((np.array(xy)-self.o)/CELL).astype(int)[::-1])

    def xy(self, ij):
        return [rr(v) for v in self.o+(np.array(ij[::-1])+.5)*CELL]

    def paint(self, bead, outer, inner=None):
        # A cell intersecting the swept capsule cannot be missed: its centre is
        # at most half a diagonal from it. The inscribed mask proves connectivity
        # in the opposite direction and is never enlarged to rescue a thin join.
        r = bead.radius + bead.error + HALF_DIAG
        ri = max(0, bead.radius-bead.error-HALF_DIAG)
        ny, nx = self.shape
        pts = np.asarray(bead.path.coords)
        if len(pts)==1:
            pts = np.repeat(pts,2,axis=0)
        for p, q in zip(pts[:-1], pts[1:]):
            lo = np.floor((np.minimum(p,q)-r-self.o)/CELL).astype(int)
            hi = np.floor((np.maximum(p,q)+r-self.o)/CELL).astype(int)+1
            x0,y0 = np.maximum(0,lo); x1,y1 = np.minimum([nx,ny],hi)
            if x1 <= x0 or y1 <= y0:
                continue
            x = ((np.arange(x0,x1)+.5)*CELL + self.o[0] - p[0])[None,:]
            y = ((np.arange(y0,y1)+.5)*CELL + self.o[1] - p[1])[:,None]
            dx,dy = q-p
            t = np.clip((x*dx+y*dy)/max(dx*dx+dy*dy, 1e-20),0,1)
            d2 = (x-t*dx)**2 + (y-t*dy)**2
            outer[y0:y1,x0:x1] |= d2 <= r*r
            if inner is not None and ri > 0:
                inner[y0:y1,x0:x1] |= d2 <= ri*ri


class Components:
    """Union 2-D islands through common occupied cells on consecutive Z slabs."""
    def __init__(self, grid, inscribed=False):
        self.grid = grid
        self.cross = ndimage.generate_binary_structure(2, 1 if inscribed else 2)
        self.last = None
        self.parent = [0]
        self.info = []

    def root(self, a):
        while a != self.parent[a]:
            self.parent[a] = self.parent[self.parent[a]]
            a = self.parent[a]
        return a

    def layer(self, mask, k, tags=None):
        labels, n = ndimage.label(mask, self.cross)
        start = len(self.parent)-1
        self.parent.extend(range(start+1,start+n+1))
        for i, sl in enumerate(ndimage.find_objects(labels), 1):
            local = labels[sl] == i
            first = np.unravel_index(local.argmax(), local.shape)
            ij = tuple(s.start+j for s,j in zip(sl,first))
            meta = {"bodies": set(), "features": set(), "first": [k+1, self.grid.xy(ij)],
                    "window_edge": any(s.start==0 or s.stop==size for s,size in zip(sl,self.grid.shape))}
            if tags:
                for name, body_mask in tags:
                    if np.any(body_mask[sl] & local):
                        meta["bodies"].add(name)
            self.info.append(meta)
            if self.last is not None:
                for other in np.unique(self.last[sl][local]):
                    if other:
                        self.parent[self.root(int(other))] = self.root(i+start)
        labels[labels > 0] += start
        self.last = labels
        return labels

    def result(self):
        groups = {}
        for i, info in enumerate(self.info, 1):
            root = self.root(i)
            if root not in groups:
                groups[root] = dict(info, bodies=set(), features=set())
            dst = groups[root]
            dst["bodies"].update(info["bodies"])
            dst["features"].update(info["features"])
            dst["window_edge"] |= info["window_edge"]
        return [dict(v, bodies=sorted(v["bodies"]), features=sorted(v["features"])) for v in groups.values()]


class Tracks:
    def __init__(self, beads, layer):
        self.beads, self.layer = beads, layer
        self.paths = np.array([b.path for b in beads], dtype=object)
        self.r = np.array([b.radius+b.error for b in beads])
        self.tree = sh.STRtree(self.paths)


def nearest(a, b):
    """Global minimum distance of *edges*, not merely the nearest centreline.

    One real pair gives an upper bound U. Any better pair has centre distance
    <= U + r_a + max(r_b), so the second query cannot omit a variable-width bead.
    """
    (ia, ib), ds = b.tree.query_nearest(a.paths, all_matches=False, return_distance=True)
    upper = np.min(ds-a.r[ia]-b.r[ib])
    i,j = b.tree.query(a.paths, predicate="dwithin", distance=np.maximum(0,upper+a.r+b.r.max()+EPS))
    gaps = sh.distance(a.paths[i],b.paths[j])-a.r[i]-b.r[j]
    best = int(gaps.argmin())
    i,j = int(i[best]),int(j[best])
    p,q = np.array(sh.shortest_line(a.paths[i],b.paths[j]).coords)
    delta = q-p
    norm = np.linalg.norm(delta)
    if norm > EPS:
        delta /= norm
    aa,bb = a.beads[i], b.beads[j]
    return {"gap_mm": float(gaps[best]), "nominal_gap_mm": rr(norm-aa.radius-bb.radius),
            "layers": [aa.layer+1,bb.layer+1], "evaluated_slabs": [a.layer+1,b.layer+1], "lines": [aa.line,bb.line],
            "strand_heights_mm": [rr(aa.height),rr(bb.height)],
            "widths_mm": [rr(2*aa.radius),rr(2*bb.radius)], "features": [aa.feature,bb.feature],
            "edge_xy_mm": [[rr(c) for c in pt] for pt in (p+delta*a.r[i],q-delta*b.r[j])]}


def contact_line(tracks, xy):
    p = sh.Point(xy)
    idx = tracks.tree.query(p,predicate="dwithin",distance=tracks.r.max()+3*CELL)
    if not len(idx):
        return None
    j = idx[np.argmin(sh.distance(p,tracks.paths[idx])-tracks.r[idx])]
    b = tracks.beads[j]
    return {"line": b.line,"issued_layer": b.layer+1,"feature": b.feature}


def auxiliary_contacts(labels, aux_tracks, body_masks, body_tracks, grid, ledger, same):
    if aux_tracks is None:
        return
    for n,B in body_tracks.items():
        mask = body_masks[n]
        if same:
            mask = ndimage.binary_dilation(mask,structure=np.ones((3,3),bool))
        idx = np.flatnonzero(mask & (labels>0))
        ids,first = np.unique(labels.flat[idx],return_index=True)
        for node,loc in zip(ids,idx[first]):
            key = (int(node),n)
            if key not in ledger:
                xy = grid.xy(np.unravel_index(loc,grid.shape))
                ledger[key] = {"xy_mm": xy, "aux_slab": aux_tracks.layer+1,"model_slab": B.layer+1,
                               "aux_move": contact_line(aux_tracks,xy),"model_move": contact_line(B,xy)}


def boundary_witness(poly, inside, grid):
    """Conservative upper bound from every CAD perimeter point to an OWN bead."""
    coords = sh.get_coordinates(sh.segmentize(poly.boundary, CELL))
    ij = np.floor((coords-grid.o)/CELL).astype(int)[:,::-1]
    lo = np.maximum(0, ij.min(axis=0)-15)
    hi = np.minimum(grid.shape, ij.max(axis=0)+16)
    region = inside[lo[0]:hi[0],lo[1]:hi[1]]
    if not region.any():
        return None, coords[0].tolist()
    d = ndimage.distance_transform_edt(~region)[tuple((ij-lo).T)]*CELL
    j = int(d.argmax())
    return rr(d[j] + HALF_DIAG + CELL/2), [rr(v) for v in coords[j]]


class VerticalVoids:
    def __init__(self, names, grid):
        self.grid = grid
        self.last = {n: np.full(grid.shape,-1,np.int32) for n in names}
        self.empty_at = {n: np.zeros(grid.shape,np.int32) for n in names}
        self.empty = np.zeros(grid.shape,np.int32)
        self.prev_blank = np.zeros(grid.shape,bool)
        self.two_end = np.full(grid.shape,-1,np.int32)

    def compare(self, k, lower, upper_mask, layers):
        last = self.last[lower]
        valid = upper_mask & (last >= 0)
        inds = np.flatnonzero(valid)
        if not len(inds):
            return None
        low = last.flat[inds]
        counts = self.empty.flat[inds] - self.empty_at[lower].flat[inds]
        two = self.two_end.flat[inds] >= low+2
        # A disjoint pair of blank layers is not a two-layer release interval.
        bad = ~two
        rank = np.flatnonzero(bad) if bad.any() else np.arange(len(inds))
        rank = rank[counts[rank] == counts[rank].min()]
        j = rank[low[rank].argmax()]
        l = int(low[j])
        dz = layers[k].z-layers[k].h-layers[l].z
        return {"layers": [l+1,k+1], "empty_layers": int(counts[j]),
                "two_consecutive": bool(two[j]), "slab_gap_mm": rr(max(0,dz)),
                "xy_mm": self.grid.xy(np.unravel_index(inds[j],valid.shape))}

    def advance(self, k, masks, occupied):
        for name, mask in masks.items():
            self.last[name][mask] = k
            self.empty_at[name][mask] = self.empty[mask]
        blank = ~occupied
        self.empty += blank
        self.two_end[blank & self.prev_blank] = k
        self.prev_blank = blank


def evaluate(spec, solids, voids, layers):
    names = list(solids)
    bounds = [s.bounding_box() for s in solids.values()]
    grid = Grid(bounds)
    bx,by,bX,bY = grid.box
    all_conn = Components(grid)
    aux_conn, aux_hits = Components(grid), {}
    prior_aux, prior_aux_labels, prior_masks = None, None, {}
    body_conn = {n: Components(grid, True) for n in names}
    hist = VerticalVoids(names,grid)
    viol, unresolved = {}, {}

    def issue(group, key, witness):
        rec = group.setdefault(key, {"count": 0, "first": witness})
        rec["count"] += 1

    tread_pairs = {tuple(sorted(v)) for v in spec.get("tread_pairs", [])}
    rotor_names = [n for n in names if re.search(r"rotor|wheel[_ -]?set",n,re.I)]
    if "tread_pairs" not in spec:
        tread_pairs = {tuple(sorted(p)) for p in itertools.combinations(rotor_names,2)}
    if any(len(p)!=2 or p[0]==p[1] or not set(p)<=set(names) for p in tread_pairs):
        raise ValueError(f"invalid tread_pairs {tread_pairs}")
    pairs = {tuple(sorted((a,b))): {"bodies": sorted((a,b)), "same_layer": [], "adjacent_layer": [],
                                     "vertical": [], "worst_xy": None, "smallest_xy": None,
                                     "xy_basis": "whole-rotor tread screen" if tuple(sorted((a,b))) in tread_pairs
                                                 else "whole-body running/axial screen",
                                     "worst_z": None} for a,b in itertools.combinations(names,2)}
    bodies = {n: {"cad_mm3": rr(solids[n].volume()), "attributed_e_mm3": 0., "beads": 0,
                  "sections_expected": 0, "sections_witnessed": 0, "layers_with_own_model": [],
                  "worst_perimeter_distance_bound_mm": None} for n in names}
    void_report = {n: {"occupied_moves": 0, "worst": None, "nonempty_slabs": 0,
                       "nearest_cad_mm": {}} for n in voids}
    last_tracks = {}
    feature_counts = Counter()
    dangle = []
    strata = [[] for _ in layers]
    cuts_at = []
    tops = [l.z for l in layers]
    for k, layer in enumerate(layers):
        zmid = layer.z-layer.h/2
        cuts = {n: section(s,zmid) for n,s in solids.items()}
        cuts_at.append(cuts)
        for prime in layer.stationary:
            x,y,z = prime["xyz_mm"]
            if (None in (x,y,z) or (bx<=x<=bX and by<=y<=bY and
                                    min(v[2] for v in bounds)-EPS<=z<=max(v[5] for v in bounds)+EPS)):
                issue(unresolved,"stationary_excess_in_measurement_window",prime)
        near = [b for b in layer.beads if b.bbox[0]<=bX and b.bbox[2]>=bx
                and b.bbox[1]<=bY and b.bbox[3]>=by]
        # Label against the live solids; don't crop a single path at a CAD edge.
        paths = np.array([b.path for b in near],dtype=object)
        radii = np.array([b.radius+b.error for b in near])
        ds = np.full((len(names),len(near)),math.inf)
        for j,n in enumerate(names):
            if not cuts[n].is_empty:
                ds[j] = sh.distance(paths,cuts[n])
        hits = ds <= radii+EPS
        for i,b in enumerate(near):
            feature_counts[b.feature] += 1
            reached = [names[j] for j in np.flatnonzero(hits[:,i])]
            xy = [rr(v) for v in b.mid]
            point = {"layer": k+1, "z_mm": rr(layer.z), "xy_mm": xy,
                     "line": b.line, "feature": b.feature, "bodies": reached}
            if len(reached)>1:
                issue(viol,"bead_reaches_multiple_cad_bodies",point)
            owner = None
            if b.auxiliary or not reached:
                if not b.auxiliary:
                    issue(unresolved,"unattributed_model_bead",point)
            else:
                owner = names[int(np.argmin(ds[:,i]))]
                bodies[owner]["attributed_e_mm3"] += b.volume
                bodies[owner]["beads"] += 1
            # Conservative prismatic Z envelope [nozzle Z - strand height, Z].
            # A thick free bridge can occupy *more than two* nominal slabs.
            bottom = bisect.bisect_right(tops,layer.z-b.height+EPS)
            for slab in range(bottom,k+1):
                strata[slab].append((b,owner))
    for k, layer in enumerate(layers):
        cuts = cuts_at[k]
        near = [b for b,_ in strata[k]]
        paths = np.array([b.path for b in near],dtype=object)
        radii = np.array([b.radius+b.error for b in near])
        assigned, actual = defaultdict(list), defaultdict(list)
        masks = {n: np.zeros(grid.shape,bool) for n in names}
        inner = {n: np.zeros(grid.shape,bool) for n in names}
        other = np.zeros(grid.shape,bool)
        for b,owner in strata[k]:
            if owner is None:
                grid.paint(b,other)
            else:
                assigned[owner].append(b)
                if b.layer == k:
                    actual[owner].append(b)
                grid.paint(b,masks[owner],inner[owner] if b.layer==k else None)
        occupied = other.copy()
        for n in names:
            occupied |= masks[n]
        labels = all_conn.layer(occupied,k,list(masks.items()))
        aux_labels = aux_conn.layer(other,k)
        aux_beads = [b for b,n in strata[k] if n is None]
        AT = Tracks(aux_beads,k) if aux_beads else None
        tracks = {n: Tracks(v,k) for n,v in assigned.items() if v}
        auxiliary_contacts(aux_labels,AT,masks,tracks,grid,aux_hits,True)
        auxiliary_contacts(aux_labels,AT,prior_masks,last_tracks,grid,aux_hits,False)
        auxiliary_contacts(prior_aux_labels,prior_aux,masks,tracks,grid,aux_hits,False)
        for b,owner in strata[k]:
            ij = grid.ij(b.mid)
            if all(0<=idx<size for idx,size in zip(ij,grid.shape)) and labels[ij]:
                all_conn.info[labels[ij]-1]["features"].add(b.feature)
                if owner is None and aux_labels[ij]:
                    aux_conn.info[aux_labels[ij]-1]["features"].add(b.feature)
            if b.feature=="Stationary prime":
                # Do not certify a zero-travel blob on an unprinted interface.
                # Only a dot entirely swallowed by an existing, own model bead
                # is immaterial to the measured clearance.
                enclosed = False
                for T in tracks.values():
                    ii = T.tree.query(b.path,predicate="dwithin",distance=T.r.max())
                    if any(sh.distance(b.path,T.paths[i])+b.radius <= T.beads[i].radius-T.beads[i].error for i in ii):
                        enclosed = True
                        break
                if not enclosed:
                    issue(unresolved,"stationary_prime_not_enclosed",{"line":b.line,"layer":k+1,"xy_mm":list(b.mid),
                          "volume_mm3":rr(b.volume),"dot_radius_mm":rr(b.radius)})
        for n in names:
            body = bodies[n]
            if actual[n]:
                body["layers_with_own_model"].append(k+1)
            if n in prior_masks:
                islands, _ = ndimage.label(masks[n],np.ones((3,3),bool))
                for j,sl in enumerate(ndimage.find_objects(islands),1):
                    local = islands[sl] == j
                    if np.any(prior_masks[n][sl][local]):
                        continue
                    for lower in names:
                        if lower != n and np.any(hist.last[lower][sl][local]>=0):
                            ij = np.argwhere(local & (hist.last[lower][sl]>=0))[0]
                            where = tuple(int(s.start+i) for s,i in zip(sl,ij))
                            dangle.append({"upper": n, "lower": lower, "layer": k+1,
                                           "z_mm": rr(layer.z), "xy_mm": grid.xy(where)})
            body_conn[n].layer(inner[n],k)
            for poly in sh.get_parts(cuts[n]):
                if poly.is_empty or poly.buffer(-.20).is_empty:
                    continue  # no guaranteed 0.40 mm printable core on this tangent island
                body["sections_expected"] += 1
                centreline = [b.path for b in actual[n]]
                if not any(sh.intersects(poly,centreline)):
                    issue(viol,"missing_section",{"body": n, "layer": k+1, "z_mm": rr(layer.z),
                                                   "xy_mm": list(poly.representative_point().coords[0])})
                    continue
                body["sections_witnessed"] += 1
                dist,xy = boundary_witness(poly,inner[n],grid)
                worst = body["worst_perimeter_distance_bound_mm"]
                if dist is not None and (worst is None or dist>worst["distance_mm"]):
                    body["worst_perimeter_distance_bound_mm"] = {"distance_mm": dist, "xy_mm": xy,
                                                                  "z_mm": rr(layer.z), "layer": k+1}
                if dist is None or dist>.15+EPS:
                    # Incomplete facing walls can masquerade as an excellent gap.
                    # This is an evidence hold, not a measured weld or an MG0 chord proof.
                    issue(unresolved,"unconfirmed_section_perimeter",{"body": n, "layer": k+1,
                          "distance_upper_bound_mm": dist,"screen_mm": .15,"xy_mm": xy,"z_mm": rr(layer.z)})
        for n,solid in voids.items():
            slab = solid.trim_by_plane((0,0,1),layer.z-layer.h+1e-8).trim_by_plane((0,0,-1),-layer.z+1e-8)
            if slab.is_empty():
                continue
            mask = polygon(m3d.CrossSection(slab.project().to_polygons()))
            if mask.is_empty:
                continue
            item = void_report[n]
            item["nonempty_slabs"] += 1
            for body,cut in cuts.items():
                if not cut.is_empty:
                    d = rr(cut.distance(mask))
                    item["nearest_cad_mm"][body] = min(d,item["nearest_cad_mm"].get(body,d))
            margins = sh.distance(paths,mask)-radii
            for i in np.flatnonzero(margins < -EPS):
                b = near[i]
                pt = sh.shortest_line(b.path,mask).coords[-1]
                w = {"layer": k+1,"issued_layer": b.layer+1, "z_mm": rr(layer.z),"line": b.line,"feature": b.feature,
                     "mask": n, "xy_mm": [rr(v) for v in pt], "bead_reach_margin_mm": rr(margins[i])}
                item["occupied_moves"] += 1
                if item["worst"] is None or margins[i]<item["worst"]["bead_reach_margin_mm"]:
                    item["worst"] = w
                issue(viol,"journal_void_occupied",w)
        for (a,b), rec in pairs.items():
            trials = [(tracks.get(a),tracks.get(b),"same_layer"),
                      (last_tracks.get(a),tracks.get(b),"adjacent_layer"),
                      (tracks.get(a),last_tracks.get(b),"adjacent_layer")]
            for A,B,which in trials:
                if A is None or B is None:
                    continue
                w = nearest(A,B)
                floor = max(TREAD if (a,b) in tread_pairs else RUNNING,
                            FIRST if A.layer==B.layer==0 else RUNNING)
                gap = w["gap_mm"]
                w.update(gap_mm=rr(gap), threshold_mm=floor, margin_mm=rr(gap-floor),
                         z_mm=[rr(layers[i-1].z) for i in w["layers"]])
                rec[which].append(w)
                if rec["worst_xy"] is None or w["margin_mm"]<rec["worst_xy"]["margin_mm"]:
                    rec["worst_xy"] = w
                if rec["smallest_xy"] is None or gap<rec["smallest_xy"]["gap_mm"]:
                    rec["smallest_xy"] = w
                if gap < floor-EPS:
                    issue(viol,"xy_gap",dict(w,bodies=[a,b],relation=which))
            for lower,upper in ((a,b),(b,a)):
                w = hist.compare(k,lower,masks[upper],layers)
                if w:
                    w.update(lower=lower,upper=upper,z_mm=[rr(layers[i-1].z) for i in w["layers"]])
                    rec["vertical"].append(w)
            overlap = masks[a] & masks[b]
            if overlap.any():
                ij = np.unravel_index(overlap.argmax(),overlap.shape)
                rec["vertical"].append({"lower": a,"upper": b,"layers": [k+1,k+1], "slab_gap_mm": 0.,
                                        "xy_mm": grid.xy(ij),"z_mm": [rr(layer.z)]*2,
                                        "empty_layers": 0, "two_consecutive": False})
        hist.advance(k,masks,occupied)
        last_tracks = tracks
        prior_aux, prior_aux_labels, prior_masks = AT, aux_labels, masks
    for pair,rec in pairs.items():
        if rec["vertical"]:
            rec["worst_z"] = min(rec["vertical"],key=lambda w:(w["two_consecutive"],w["empty_layers"],w["slab_gap_mm"]))
            for w in rec["vertical"]:
                if not w["two_consecutive"] or w["slab_gap_mm"]<.24-EPS:
                    issue(viol,"z_gap",dict(w,bodies=list(pair),minimum_empty_layers=2))
    comps = all_conn.result()
    aux_groups = {}
    for j,meta in enumerate(aux_conn.info,1):
        root = aux_conn.root(j)
        g = aux_groups.setdefault(root,{"first":meta["first"],"features":set(),"body_contacts":{},"window_edge":False})
        g["features"].update(meta["features"])
        g["window_edge"] |= meta["window_edge"]
    for (node,n),w in aux_hits.items():
        aux_groups[aux_conn.root(node)]["body_contacts"].setdefault(n,w)
    for g in aux_groups.values():
        g["features"] = sorted(g["features"])
        if len(g["body_contacts"])>1:
            issue(viol,"auxiliary_connects_bodies",g)
    model_comps = [c for c in comps if c["bodies"]]
    for c in model_comps:
        if len(c["bodies"])>1:
            issue(viol,"joined_deposited_component",c)
        if c["window_edge"]:
            issue(unresolved,"component_leaves_measurement_window",c)
    if len(model_comps)!=len(names):
        issue(viol,"model_component_count",{"observed": len(model_comps), "expected": len(names)})
    for n in names:
        body = bodies[n]
        count = len(body_conn[n].result())
        volume = body["attributed_e_mm3"]
        ratio = volume/solids[n].volume()
        body.update(own_inscribed_components=count, attributed_e_mm3=rr(volume), e_to_cad_ratio=rr(ratio))
        if count!=1:
            issue(viol,"missing_or_disconnected_body",{"body": n, "components": count, "expected": 1})
        if ratio<.85-EPS:
            issue(viol,"body_volume",{"body": n, "ratio": rr(ratio), "minimum": .85})
        if solids[n].bounding_box()[5] > layers[-1].z+LAYER/2+EPS:
            issue(unresolved,"G-code_ends_below_CAD",{"body": n, "cad_top_mm": rr(solids[n].bounding_box()[5]),
                                                    "last_layer_mm": rr(layers[-1].z)})
    if dangle:
        issue(viol,"isolated_start_above_other_body",dangle[0])
    if not voids and len(names)>1:
        issue(unresolved,"journal_void_masks_not_supplied","F4 annulus exclusion is not certified")
    for n,item in void_report.items():
        if sum(d<=.05+EPS for d in item["nearest_cad_mm"].values()) < 2:
            issue(unresolved,"unregistered_journal_void",{"mask":n,"nearest_cad_mm":item["nearest_cad_mm"],
                  "screen":"a supplied annular mask must approach at least two CAD bodies within 0.05 mm"})
    registered = any(b["beads"] for b in bodies.values())
    if not registered:
        issue(unresolved,"no_registered_model","No model bead corresponded to any STL; inspect bed transform and payload")
    worst = min((dict(p["worst_xy"],bodies=p["bodies"]) for p in pairs.values() if p["worst_xy"]),
                key=lambda w:w["margin_mm"],default=None)
    return {"status": "INCOMPLETE" if not registered else "FAIL" if viol else "INCOMPLETE" if unresolved else "CLEAR_MEASURED_GATES",
            "kind": spec.get("kind"), "center": spec.get("center"), "violations": viol,
            "incomplete_evidence": unresolved,"worst_xy": worst, "bodies": bodies, "pairs": list(pairs.values()),
            "components": comps, "components_with_model": len(model_comps), "expected_bodies": len(names),
            "journal_voids": void_report, "isolated_starts_above_other_body": dangle,
            "auxiliary_islands": list(aux_groups.values()),
            "feature_counts": dict(feature_counts), "measurement_window_xy_mm": list(map(rr,grid.box))}


def controls():
    """Analytically dimensioned G-code, not changes to a measured result dictionary."""
    out = {}

    def check(name, passed, measured, threshold):
        out[name] = {"ok": bool(passed), "observed": measured, "expected": threshold}
        if not passed:
            raise RuntimeError(f"control {name}: observed {measured!r}, expected {threshold!r}")

    def e_for(length,w,h):
        area = w*h-h*h*(1-math.pi/4) if w>=h else math.pi*w*w/4
        return length*area/(math.pi*(1.75/2)**2)

    def code(rows):
        g = ["G90","M83","G17","; filament_diameter: 1.75"]
        z = 0.
        for i,row in enumerate(rows):
            h = LAYER if i else FIRST_HEIGHT
            z += h
            g += [f"; Z_HEIGHT: {z:.5f}",f"; LAYER_HEIGHT: {h:.5f}",f"G1 Z{z:.5f}"]
            for geom,w,feat in row:
                g.append(f"; FEATURE: {feat}")
                if isinstance(geom,float):
                    r = geom
                    g += [f"G0 X{r} Y0",f"G3 X{r} Y0 I{-r} J0 E{e_for(math.tau*r,w,h):.9f}"]
                else:
                    p,q = geom
                    g += [f"G0 X{p[0]} Y{p[1]}",
                          f"G1 X{q[0]} Y{q[1]} E{e_for(math.dist(p,q),w,h):.9f}"]
        return "\n".join(g)

    def cyl(r):
        return m3d.Manifold.cylinder(.56,r,circular_segments=128)

    solids = {"shaft": cyl(.38), "carrier": cyl(1.28)-cyl(.84)}
    voids = {"journal": cyl(.82)-cyl(.40)}
    shaft = (.18,.40,"Inner wall")
    carrier = (1.06,.44,"Outer wall")

    def journal(change=None):
        rows = [[shaft,carrier] for _ in range(4)]
        if change:
            change(rows)
        layers,_ = parse_gcode(io.StringIO(code(rows)))
        return evaluate({},solids,voids,layers)

    good = journal()
    gap = good["pairs"][0]["smallest_xy"]["gap_mm"]
    check("known_good_round_journal",good["status"]=="CLEAR_MEASURED_GATES" and abs(gap-.46)<.003,
          {"status": good["status"],"gap_mm": gap,"components": good["components_with_model"]},
          "two components, analytical edge gap 0.460 mm ±0.003")
    web = (((.34,0),(.89,0)),.05,"Inner wall")
    weld = journal(lambda rows: rows[2].append(web))
    check("same_layer_0.05_web",weld["components_with_model"]==1 and
          "bead_reaches_multiple_cad_bodies" in weld["violations"],weld["components_with_model"],"1 joined component")
    support = journal(lambda rows: rows[2].append((*web[:2],"Support interface")))
    check("support_only_link",support["components_with_model"]==1 and "auxiliary_connects_bodies" in support["violations"] and
          support["pairs"][0]["smallest_xy"]["gap_mm"]==gap,
          {"components":support["components_with_model"],"model_only_gap_mm":gap},
          "1 joined component despite clear model-only gap")
    isolated = journal(lambda rows: rows[2].append((((.61,-.08),(.61,.08)),.08,"Support")))
    check("detached_support_in_annulus",isolated["components_with_model"]==2 and
          "journal_void_occupied" in isolated["violations"],isolated["journal_voids"]["journal"]["worst"],
          "occupied forbidden volume despite 2 separate bodies")
    missing = journal(lambda rows: [r.remove(shaft) for r in rows])
    check("whole_body_dropout",missing["bodies"]["shaft"]["attributed_e_mm3"]==0 and
          "missing_or_disconnected_body" in missing["violations"],missing["bodies"]["shaft"]["attributed_e_mm3"],
          "0 mm³; not clear")
    skipped = journal(lambda rows: rows[2].remove(shaft))
    check("internal_layer_dropout","missing_section" in skipped["violations"] and
          skipped["bodies"]["shaft"]["own_inscribed_components"]==2,
          skipped["bodies"]["shaft"]["own_inscribed_components"],"2 disconnected shaft fragments")
    slit = journal(lambda rows: rows[2].append((((.34,0),(.62,0)),.05,"Inner wall")))
    s = slit["pairs"][0]["smallest_xy"]["gap_mm"]
    check("subfloor_open_journal",slit["components_with_model"]==2 and 0<s<RUNNING and
          "xy_gap" in slit["violations"],s,"0 < gap < 0.25 mm, no contact")

    def stacked(y, blank, thick=False):
        bottom = m3d.Manifold.cube((2,.44,FIRST_HEIGHT)).translate((-1,-.22,0))
        top = m3d.Manifold.cube((2,.44,LAYER)).translate((-1,y-.22,FIRST_HEIGHT+blank*LAYER))
        row = lambda v: [(((-1,v),(1,v)),.44,"Outer wall")]
        text = code([row(0)]+[[] for _ in range(blank)]+[row(y)])
        if thick:
            text = text[:text.rfind("G1 X")] + f"; LAYER_HEIGHT: 0.4\nG1 X1 Y{y} E{e_for(2,.44,.40):.9f}"
        layers,_ = parse_gcode(io.StringIO(text))
        return evaluate({},{"lower":bottom,"upper":top},{},layers)

    adj = stacked(.38,0)
    w = adj["pairs"][0]["smallest_xy"]
    check("adjacent_layer_only_weld",not adj["pairs"][0]["same_layer"] and
          adj["components_with_model"]==1 and abs(w["gap_mm"]+.06)<.00001,w,"adjacent layers, −0.060 mm")
    one,two = (stacked(0,n)["pairs"][0]["worst_z"] for n in (1,2))
    check("one_empty_layer",not one["two_consecutive"] and one["empty_layers"]==1,one,"reject 1 empty layer")
    check("two_empty_layers",two["two_consecutive"] and two["empty_layers"]==2,two,"2 empty layers / 0.24 mm")
    thick = stacked(.38,2,True)
    w = thick["pairs"][0]["smallest_xy"]
    check("thick_bridge_across_two_nominally_empty_layers",thick["components_with_model"]==1 and
          w["layers"]==[1,4] and abs(w["gap_mm"]+.06)<.00001,w,"0.40 mm strand reaches layer 1 from layer 4")

    def rails(y, extra=None, tread=False):
        names = ["rotor1","rotor2"] if tread else ["pin","host"]
        rows = [[(((-1,v),(1,v)),.44,"Outer wall") for v in (0,y)] for _ in range(3)]
        if extra:
            rows[1].append(extra)
        bodies = {n:m3d.Manifold.cube((2,.44,.44)).translate((-1,v-.22,0)) for n,v in zip(names,(0,y))}
        return evaluate({},bodies,{},parse_gcode(io.StringIO(code(rows)))[0])

    narrow = rails(.64)["pairs"][0]["same_layer"][1]
    check("0.20_running_gap_copy",abs(narrow["gap_mm"]-.20)<.00001 and narrow["margin_mm"]<0,
          narrow,"0.20 < 0.25 mm on regular layer")
    first = rails(.74)["pairs"][0]["same_layer"]
    check("first_layer_only_floor",first[0]["margin_mm"]<0<first[1]["margin_mm"],
          [w["margin_mm"] for w in first[:2]],"0.30 fails 0.40 first, clears 0.25 regular")
    filled = rails(1.20,(((0,.18),(0,1.02)),.10,"Inner wall"),True)
    check("filled_inter_rotor_tread_gap",filled["components_with_model"]==1 and
          filled["worst_xy"]["threshold_mm"]==TREAD,filled["worst_xy"],"fails 0.60 mm tread floor")
    g = "\n".join(("G90","M82","; Z_HEIGHT: 0.2","; LAYER_HEIGHT: 0.2","G0 X4 Y1 Z.2",
                   "G92 E37","G1 X5 E37.03","G1 E36.83","G92 E0","G1 E.2","G1 X6 E.23",
                   "G91","G1 X1 E.03","G90","M83","G2 X9 Y1 R1 E.09"))
    moves = parse_gcode(io.StringIO(g))[0][0].beads
    check("absolute_E_reset_relative_XY_and_R_arc",len(moves)==4 and
          max(abs(m.radius-moves[0].radius) for m in moves[:3])<1e-8 and
          moves[-1].arc and abs(moves[-1].path.length-math.pi)<.002,
          [rr(m.volume) for m in moves],"three equal 1 mm beads and a semicircle")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",nargs="?",type=Path)
    parser.add_argument("--offset",type=float,nargs=2,default=(0.,0.),metavar=("DX","DY"))
    parser.add_argument("--self-test",action="store_true",help="run synthetic controls without a trial folder")
    args = parser.parse_args(argv)
    if not args.self_test and args.out is None:
        parser.error("OUT is required")
    report = {"schema": 1, "status": "INCOMPLETE", "specimens": {}, "cad_to_gcode_offset_xy_mm": args.offset,
              "thresholds": {"running_xy_mm": RUNNING, "first_layer_xy_mm": FIRST, "tread_xy_mm": TREAD,
                             "z_empty_consecutive_layers": 2,"z_min_mm": .24,"positive_volume_ratio": .85},
              "method": {"cell_mm": CELL,"arc_sagitta_mm": ARC_ERROR,
                         "dimensions": "mm in G-code bed frame; layer and G-code line numbers are one-based",
                         "xy": "signed continuous E-derived capsule edge gap; reduced by arc chord/radius error",
                         "z": "prismatic strand from nozzle Z down by max(layer height, feature height); "
                              "all feature types occlude voids, including supports and brims",
                         "connectivity": "outer 0.02 mm supercover detects possible joins; separate inscribed "
                                         "face-connected own-material raster witnesses internal continuity",
                         "scope": "MG1 path screens plus positive body evidence; no MG0 feature-level bridge/axle "
                                  "certification, motion, drape geometry, support extraction or physical release"}}
    try:
        report["controls"] = controls()
        for name,c in report["controls"].items():
            prefix = ("KNOWN GOOD CONTROL OK" if name in ("known_good_round_journal","two_empty_layers",
                      "absolute_E_reset_relative_XY_and_R_arc") else "NEGATIVE CONTROL OK")
            print(f"{prefix} {name}: {c['observed']} | {c['expected']}")
        if args.self_test:
            return 0
        manifest = args.out/"manifest.json"
        gcode = args.out/"Metadata"/"plate_1.gcode"
        data,code = manifest.read_bytes(),gcode.read_bytes()
        report.update(manifest_sha256=hashlib.sha256(data).hexdigest(), gcode_sha256=hashlib.sha256(code).hexdigest())
        specs = json.loads(data)
        if not isinstance(specs,dict) or not specs:
            raise ValueError("empty or invalid specimen manifest")
        with io.TextIOWrapper(io.BytesIO(code),encoding="utf-8") as f:
            layers,report["gcode"] = parse_gcode(f)
        report["gcode"]["layer_tops_mm"] = [rr(l.z) for l in layers]
        for name,spec in specs.items():
            try:
                paths = spec["parts"]
                if not isinstance(paths,dict) or not paths:
                    raise ValueError("parts must name at least one separate STL body")
                masks = spec.get("journal_voids",{})
                def inputs(files):
                    geoms,hashes = {},{}
                    for n,p in files.items():
                        path = (args.out/p).resolve()
                        if Path(p).is_absolute() or not path.is_relative_to(args.out.resolve()) or path.suffix.lower()!=".stl":
                            raise ValueError(f"expected STL relative to OUT: {p}")
                        payload = path.read_bytes()
                        geoms[n] = load_solid(payload,p,args.offset)
                        hashes[n] = hashlib.sha256(payload).hexdigest()
                    return geoms,hashes
                solids,part_hash = inputs(paths)
                voids,void_hash = inputs(masks)
                r = evaluate(spec,solids,voids,layers)
                r["part_sha256"],r["journal_void_sha256"] = part_hash,void_hash
            except (OSError,ValueError,TypeError,KeyError) as ex:
                r = {"status":"INCOMPLETE","input_error":str(ex)}
            report["specimens"][name] = r
            print(f"{name}: {r['status']}; worst XY: {r.get('worst_xy')}")
        states = {s["status"] for s in report["specimens"].values()}
        report["status"] = "FAIL" if "FAIL" in states else "INCOMPLETE" if "INCOMPLETE" in states else "CLEAR_MEASURED_GATES"
    except (OSError,ValueError,TypeError,KeyError,RuntimeError) as ex:
        report["error"] = str(ex)
        print(f"measurement incomplete: {ex}",file=sys.stderr)
    if not args.self_test and args.out.is_dir():
        (args.out/"coupon_paths.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    return {"CLEAR_MEASURED_GATES":0, "FAIL":1, "INCOMPLETE":2}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
