"""MERIDIAN 380 P2S kit: every verified part in two multi-plate 3MF projects (airframe; gear).

    c3_kit.py ROOT BODY_PLATE_DIR DEST

Each part keeps the STL vertices and print pose of its own verified slice. Parts move
only through their 3MF build transform, and left-hand parts are the right-hand meshes
with y negated (exact in float32), so Bambu's re-centred mesh is the verified mesh or
its exact mirror. All plates are sliced, reopened (the delivered G-code, gated) and re-sliced
again (fixpoint). Body, rotors and stand must make the same print as their verified slices;
the other plates get the strict isolated-start / one-body gate on their deposited paths.
Reproducibility (lead ruling): the fixpoint has identical time and grams and the same deposits
layer by layer, and plates whose moves were re-ordered pass their gates again on the fixpoint.
The gear project uses the gear slices' support process.
"""
import hashlib, io, json, os, re, shutil, sys, zipfile
from pathlib import Path

import numpy as np
import shapely as sh

from airframe_plates import assemble_plates, run
from c2_geometry import read, ref, write
from c2_issue import plate_costs
from c3_cradle import components
from c3_gear_pose import RUNS
from c3_slice import MAIN, SET, SI, groups, meta, putzip, tx, xml
from coupon_slice import BS

FILES = Path("/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files")
OLD = FILES/"A380-c2-build/run2g-topology1/slice/airframe"
WHITE, CHARCOAL, ALLOY = 1, 2, 3
BED, EDGE, GAP = 256., 12., 7.
CAPS = dict(airframe_stand=(17*3600+45*60, 251.05), gear=(3*3600, 20.), total=(20*3600+45*60, 271.))
PRECISE = dict(elefant_foot_compensation="0.05")                 # was project-level on the body and gear slices
GEAR = dict(PRECISE)                                              # nose parts only; BR/WR were sliced at the 0.15 default
TITLES = {1: "body", 2: "flying surfaces", 3: "powerplants", 4: "white gear and doors", 5: "alloy gear legs",
          6: "rotors (22 tyres)", 7: "stand"}
# Bambu applies these per project, so the gear (validated with these) gets its own project.
GEAR_PROCESS = dict(independent_support_layer_height="0", support_type="normal(auto)", support_style="snug",
                    support_on_build_plate_only="0", support_remove_small_overhang="0", support_threshold_angle="40",
                    support_top_z_distance="0.24", support_object_xy_distance="0.22", support_interface_spacing="0.2")
PROJECTS = {"AirbusA380-P2S": dict(plates=[1, 2, 3, 6, 7], process={}),
            "AirbusA380-gear-P2S": dict(plates=[4, 5], process=GEAR_PROCESS)}


def stl(path):
    raw = Path(path).read_bytes()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    if len(raw) != 84+50*n:
        raise ValueError(("not a binary STL", path))
    rec = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)
    return raw, rec


def write_part(src, dst, mirror, shift=0.):
    if not mirror:
        shutil.copyfile(src, dst)
    else:
        raw, rec = stl(src)
        out = rec.copy()
        out["v"][:, :, 1] = np.float32(shift)-out["v"][:, :, 1]   # shift 0 is exact; gear uses 256 so parts start on the plate
        out["v"] = out["v"][:, ::-1]                           # keep outward winding after the reflection
        out["n"][:, 1] *= -1
        Path(dst).write_bytes(raw[:84]+out.tobytes())
    v = stl(dst)[1]["v"].reshape(-1, 3).astype(float)
    return v.min(0), v.max(0)


def verified(folder):
    """name -> ([(stl, slot)], settings) from a verified single-plate slice folder."""
    plates, spec = read(folder/"plates.json")["plates"], read(folder/"objects.json")
    out = {}
    for plate in plates:
        for o in plate["objects"]:
            rec = spec[str(o["assemble_index"][0])]
            out.setdefault(rec["name"], ([], dict(rec.get("settings", {}))))[0].append((folder/Path(o["path"]).name, o["filaments"][0]))
    return out


def moves(raw):
    """G0-G3 moves of the printed layers (no start/end G-code), without comments or the printer's conditional timelapse blocks (M622..M623)."""
    out, skip = [], False
    raw = raw.split(b"; CHANGE_LAYER", 1)[-1].split(b"; MACHINE_END_GCODE_START", 1)[0]   # printed layers only
    for l in raw.splitlines():
        l = l.split(b";")[0].strip()
        if l.startswith(b"M622 "):
            skip = True
        elif l.startswith(b"M623"):
            skip = False
        elif not skip and l[:3] in (b"G0 ", b"G1 ", b"G2 ", b"G3 "):
            out.append(l)
    return out


def motion(raw):
    return hashlib.sha256(b"\n".join(moves(raw))).hexdigest()


def compare_moves(a, b):
    """Printed-layer moves of a verified plate (a) and its kit plate (b): counts, exact matches, modal XY shift."""
    a, b = moves(a), moves(b)
    same = sum(x == y for x, y in zip(a, b))
    d = [float(v[1:])-float(u[1:]) for x, y in zip(a[:2000], b[:2000]) if x != y
         for u, v in zip(x.split()[1:], y.split()[1:]) if u[:1] == v[:1] == b"Y" and u != v]
    return dict(verified_moves=len(a), kit_moves=len(b), identical_moves=same,
                y_shift_mm=round(float(np.median(d)), 3) if d else 0.)


def plate_gcode(path, j):
    with zipfile.ZipFile(path) as z:
        return z.read(f"Metadata/plate_{j}.gcode")


def starts(raw, centres):
    """The nose-gear slice gate on one plate: isolated starts, deposited bodies, support contact."""
    from coupon_paths import parse_gcode
    layers, _ = parse_gcode(io.TextIOWrapper(io.BytesIO(raw)))

    def footprint(beads):
        return sh.union_all(sh.buffer([q.path for q in beads], [q.radius-q.error for q in beads], quad_segs=16))
    last, sup, errors, contacts = sh.Polygon(), [], [], []
    pieces = {k: [] for k in centres}
    for i, layer in enumerate(layers, 1):
        obj = footprint([q for q in layer.beads if not q.auxiliary])
        support = footprint([q for q in layer.beads if "support" in q.feature.lower()])
        if obj.intersection(support).area > 0:
            contacts.append((i, obj.intersection(support).area))
        for p in sh.get_parts(obj):
            c = np.asarray(p.centroid.coords[0])
            name = min(centres, key=lambda n: np.linalg.norm(np.asarray(centres[n])-c))
            pieces[name].append((i, p))
            if i > 1 and not p.intersection(last).area and not any(p.intersection(t).area for t in sup[-3:]):
                errors.append([name, i, p.area, p.bounds])
        last = obj
        sup.append(support)
    return dict(isolated=errors, components={k: int(components(v)) for k, v in pieces.items()},
                support_contact=contacts, layers=len(layers))


def deposit_layers(raw):
    from coupon_paths import parse_gcode
    return [(round(l.z, 3), l.beads) for l in parse_gcode(io.TextIOWrapper(io.BytesIO(raw)))[0]]


def compare_deposits(a, b, align=False, tower_expected=None, a5=False):
    """Order-insensitive deposits of two parsed plates (lead reproducibility rule 2b with addendum Repro-b): per
    layer, the bead-width footprints differ by <= 0.01 mm2, or every feature type's paths lie within 0.02 mm of each
    other (two-way Hausdorff) with every bead end of either plate on the other's same-feature path within 0.02 mm.
    In both cases every feature type of every tool lays the same length (<= 0.01 mm + 0.001 mm per bead for the
    G-code's 0.001 mm coordinate rounding) and volume (<= 0.001 mm3 + 0.1 %), so a narrowed bead or a bead on the
    wrong tool fails. Bead counts are not compared: Bambu re-splits identical paths when it re-plans; a feature/tool
    on one side only (e.g. a zero-length prime) is listed and judged by those length and volume limits.
    align: b is the same plate in another project (a kit plate), whose prime tower sits elsewhere on the bed; the
    prime-tower beads are moved by the difference of the towers' bounding-box corners first. Model deposits are
    compared in place.
    a5 (N3-A5, narrowed after the N3 final challenge C07): off by default, so the release gate is strict. When on,
    only beads of the exact classes Prime tower / Stationary prime / Wipe tower lying inside that layer's physical
    prime-tower footprint (bbox of the layer's Prime tower beads + 0.5) in BOTH plates are waivable; each such class
    keeps its own per-tool footprint XOR (<= 0.025 mm2), length and volume limits. Off-tower purge/prime and model
    paths are always compared strictly."""
    if [z for z, _ in a] != [z for z, _ in b]:
        return dict(same_layers=False, pass_=False)
    shift_xy = (0., 0.)
    tower_bbox_dev, tower_layers = np.inf, [None, None]   # A5: a plate expected to have a tower and without one fails
    if align and any(q.feature == "Prime tower" for _, s in b for q in s):
        from dataclasses import replace
        from shapely.affinity import translate

        def towered(p):   # tower beads and the stationary primes made on the tower
            box = np.array([q.path.bounds for _, s in p for q in s if q.feature == "Prime tower"])
            lo, hi = box[:, :2].min(0)-1., box[:, 2:].max(0)+1.
            inside = lambda q: q.feature == "Prime tower" or (
                q.feature == "Stationary prime" and np.all(lo <= q.path.bounds[:2]) and np.all(q.path.bounds[2:] <= hi))
            return inside, lo
        (ta, la), (tb, lb) = towered(a), towered(b)
        shift_xy = tuple(round(float(v), 4) for v in lb-la)
        b = [(z, [replace(q, path=translate(q.path, -shift_xy[0], -shift_xy[1])) if tb(q) else q for q in s]) for z, s in b]
        if tower_expected is not None:
            # N3-A5: the tower must sit where the project settings put it (wipe_tower_x/y difference), bbox +-0.02
            tw = lambda p, d=(0., 0.): np.r_[np.array([q.path.bounds[:2] for _, s in p for q in s if q.feature == "Prime tower"]).min(0),
                                               np.array([q.path.bounds[2:] for _, s in p for q in s if q.feature == "Prime tower"]).max(0)] - np.r_[d, d]
            tower_bbox_dev = float(np.abs(tw(b, (tower_expected[0]-shift_xy[0], tower_expected[1]-shift_xy[1])) - tw(a)).max())
            tower_layers = [sum(any(q.feature == "Prime tower" for q in s) for _, s in p) for p in (a, b)]
    worst, at, length, excess, shift, breaks, failed, missing = 0., 0, 0., 0., 0., 0., [], []
    shift_w, breaks_w, waived, purge = 0., 0., [], 0.
    def tower_mask(s):
        tb = [q.path.bounds for q in s if q.feature == "Prime tower"]
        if not tb:
            return None
        tb = np.array(tb)
        return np.r_[tb[:, :2].min(0)-.5, tb[:, 2:].max(0)+.5]

    def tag(s):   # A5: on-tower auxiliary beads of the exact classes get their own key "TOWER:<feature>"
        if not a5:
            return s
        from dataclasses import replace
        m = tower_mask(s)
        on = lambda q: m is not None and q.feature in A5_CLASSES and np.all(m[:2] <= q.path.bounds[:2]) and np.all(q.path.bounds[2:] <= m[2:])
        return [replace(q, feature="TOWER:"+q.feature) if on(q) else q for q in s]
    for i, ((_, x), (_, y)) in enumerate(zip(a, b), 1):
        x, y = tag(x), tag(y)
        fx, fy = (sh.union_all(sh.buffer([q.path for q in s], [q.radius for q in s], quad_segs=8)) if s else sh.Polygon()
                  for s in (x, y))
        d = fx.symmetric_difference(fy).area
        if d > worst:
            worst, at = d, i
        lx, ly, vx, vy, nx, ny, ax, ay = {}, {}, {}, {}, {}, {}, {}, {}
        for s, out, vol, cnt, area in ((x, lx, vx, nx, ax), (y, ly, vy, ny, ay)):
            for q in s:
                k = q.feature, q.tool
                out[k], vol[k], cnt[k] = out.get(k, 0.)+q.path.length, vol.get(k, 0.)+q.volume, cnt.get(k, 0)+1
                area[k] = area.get(k, 0.)+2*q.radius*q.path.length
        keys = set(lx) | set(ly)
        dl = max([0.]+[abs(lx.get(f, 0.)-ly.get(f, 0.))-.001*max(nx.get(f, 0), ny.get(f, 0)) for f in keys])
        dv = max([0.]+[abs(vx.get(f, 0.)-vy.get(f, 0.))-(.001+.001*max(vx.get(f, 0.), vy.get(f, 0.))) for f in keys])
        da = max([0.]+[abs(ax.get(f, 0.)-ay.get(f, 0.))-(.005+.001*max(ax.get(f, 0.), ay.get(f, 0.))) for f in keys])
        # N3-A5: per-layer purge volume per tool (all whitelisted features of a tool together)
        pt = {t for f, t in keys if waived_feature(f)}
        pv = max([0.]+[abs(sum(v for (f, t_), v in vx.items() if t_ == t and waived_feature(f)) -
                           sum(v for (f, t_), v in vy.items() if t_ == t and waived_feature(f))) for t in pt])
        purge = max(purge, pv)
        dv = max(dv, max([0.]+[pv-(.001+.001*sum(v for (f, t_), v in vx.items() if t_ == t and waived_feature(f))) for t in pt]))
        length, excess = max(length, dl), max(excess, dv, da)
        one_sided = sorted(f"{f}/T{t}" for f, t in keys ^ (set(lx) & set(ly)))
        if one_sided:
            missing.append((i, one_sided))
        # C07: untagged auxiliary classes (off-tower primes/purges, or every one with A5 off) are footprint-blind (a prime
        # over the model hides in the model's own beads, a zero-length prime has no width), so their paths and bead ends
        # are always compared, on every layer, at the strict limits (<= 0.025 path, <= 0.02 ends).
        # C07 (re-check): the only beads left out of the path/end checks are untagged "Stationary prime" POINTS (path
        # length <= 1e-9 mm) at or below the comparator's volume floor (AUX_VMIN = 0.001 mm3; P1's 1667 stationary primes
        # are all zero-length, <= 0.0002 mm3, and Bambu re-places them freely). Any positive-length auxiliary path, however
        # small its volume, is position-checked. Every bead still counts in the per-feature/tool/layer sums above.
        dep = lambda q: not aux_point(q)
        x, y = [q for q in x if dep(q)], [q for q in y if dep(q)]
        aux = {(q.feature, q.tool) for q in x+y if q.feature in A5_CLASSES}
        quiet = d <= .01 and dl <= .01 and dv <= 0 and da <= 0
        if quiet and not aux:
            continue
        hs, bs, hw, bw = 0., 0., 0., 0.
        for f in (aux if quiet else ({(q.feature, q.tool) for q in x} & {(q.feature, q.tool) for q in y}) | aux):
            if not any((q.feature, q.tool) == f for q in x) or not any((q.feature, q.tool) == f for q in y):
                hs, bs = max(hs, np.inf), max(bs, np.inf)   # a depositing auxiliary path on one side only
                continue
            gx, gy = (sh.GeometryCollection([q.path for q in s if (q.feature, q.tool) == f]) for s in (x, y))
            h_ = sh.hausdorff_distance(gx, gy, densify=.25)
            b_ = 0.
            for s, g in ((x, gy), (y, gx)):
                ends = [p for q in s if (q.feature, q.tool) == f for p in sh.get_coordinates(q.path)[[0, -1]]]
                b_ = max(b_, float(sh.distance(sh.points(ends), g).max()))
            if waived_feature(f[0]):
                hw, bw = max(hw, h_), max(bw, b_)
            else:
                hs, bs = max(hs, h_), max(bs, b_)
        shift, breaks = max(shift, hs), max(breaks, bs)
        shift_w, breaks_w = max(shift_w, hw), max(breaks_w, bw)
        # N3-A5: a whitelisted (tower/purge) feature's break and path offset is waived when its bead count per tool is
        # equal, its length and volume are equal (dl/dv/da above) and the layer symdiff is <= 0.025 (E6).
        same_n = all(nx.get(f, 0) == ny.get(f, 0) for f in keys if waived_feature(f[0]))
        # C07: each waived class/tool keeps its own footprint (XOR <= 0.025 mm2), besides the length/volume limits above
        fw = max([0.]+[sh.union_all(sh.buffer([q.path for q in x if (q.feature, q.tool) == f], [q.radius for q in x if (q.feature, q.tool) == f], quad_segs=8)).symmetric_difference(
                       sh.union_all(sh.buffer([q.path for q in y if (q.feature, q.tool) == f], [q.radius for q in y if (q.feature, q.tool) == f], quad_segs=8))).area
                       for f in keys if waived_feature(f[0])])
        w_ok = (hw <= .025 and bw <= .02) or (same_n and d <= .025 and fw <= .025)
        if (hw > .025 or bw > .02) and w_ok:
            waived.append((i, round(bw, 3)))
        # Amendment E6: paths may differ by 0.025 (not 0.02) because length, volume and width are all equal here.
        if dl > .01 or dv > 0 or da > 0 or (d > .01 and not (hs <= .025 and bs <= .02 and w_ok)) or (quiet and (hs > .025 or bs > .02)):
            failed.append(i)
    rec = dict(same_layers=True, aligned_shift_mm=shift_xy, max_symdiff_mm2=worst, worst_layer=at,
               max_feature_length_excess_mm=length, max_volume_or_width_excess=excess, max_shift_mm=float(shift),
               max_break_offset_mm=float(breaks), failed_layers=failed[:20], one_sided_features=missing[:20],
               waived_layers_A5=waived[:20], max_waived_break_mm=float(breaks_w), max_waived_shift_mm=float(shift_w),
               max_purge_volume_dev_mm3=float(purge), pass_=not failed)
    if tower_expected is not None:
        rec.update(tower_expected_shift_mm=list(tower_expected), tower_bbox_dev_mm=tower_bbox_dev, tower_layers=tower_layers,
                   pass_=not failed and tower_bbox_dev <= .02 and tower_layers[0] == tower_layers[1])
    return rec


A5_CLASSES = ("Prime tower", "Stationary prime", "Wipe tower")   # N3-A5 (C07): exact classes, on the same-layer tower only
AUX_VMIN = .001             # C07: stationary-prime points at or below the comparator's volume floor are not position-checked
AUX_LMAX = 1e-9             # C07 (re-check): ... and only when the path is a point (length <= 1e-9 mm)


def aux_point(q):
    """C07 positional exemption: exactly an untagged "Stationary prime" bead that is a point and <= AUX_VMIN mm3."""
    return q.feature == "Stationary prime" and q.path.length <= AUX_LMAX and q.volume <= AUX_VMIN
BREAK_WAIVED = A5_CLASSES


def waived_feature(f):
    """only beads tagged on-tower by compare_deposits(a5=True) are waivable (exact class + same-layer tower mask)."""
    return f.startswith("TOWER:")


def tower_xy(path, k):
    """Prime-tower position (wipe_tower_x/y) of plate k in a project's settings."""
    with zipfile.ZipFile(path) as z:
        s = json.loads(z.read(SET))
    pick = lambda v: float(v[min(k, len(v))-1]) if isinstance(v, list) else float(v)
    return np.array([pick(s["wipe_tower_x"]), pick(s["wipe_tower_y"])])


def a5_controls(a, b, expected):
    """N3-A5 negative controls on a kit plate (each must FAIL): a model bead moved 8 mm (its break and path, beads,
    lengths and volumes equal), the prime tower moved +0.5 mm in X, the tower volume cut 5 % at one layer."""
    from dataclasses import replace
    from shapely.affinity import translate
    L = next((i for i, (_, s) in enumerate(b) if len(b)//3 <= i and any(q.feature == "Prime tower" for q in s)
              and any(q.feature == "Outer wall" and q.path.length >= .5 for q in s)), len(b)//2)
    z, s = b[L]
    k = min((j for j, q in enumerate(s) if q.feature == "Outer wall" and q.path.length >= .5), key=lambda j: s[j].path.length)
    c1 = b[:L]+[(z, s[:k]+[replace(s[k], path=translate(s[k].path, 8.))]+s[k+1:])]+b[L+1:]
    lo = np.array([q.path.bounds for _, s_ in b for q in s_ if q.feature == "Prime tower"])
    lo, hi = lo[:, :2].min(0)-1., lo[:, 2:].max(0)+1.
    on_tower = lambda q: q.feature == "Prime tower" or (q.feature == "Stationary prime" and np.all(lo <= q.path.bounds[:2]) and np.all(q.path.bounds[2:] <= hi))
    c2 = [(z_, [replace(q, path=translate(q.path, .5)) if on_tower(q) else q for q in s_]) for z_, s_ in b]
    c3 = b[:L]+[(z, [replace(q, volume=.95*q.volume) if q.feature == "Prime tower" else q for q in s])]+b[L+1:]
    # C07 (challenger) controls, each must FAIL with A5 on:
    # (1) an off-tower stationary prime made a real deposit (0.01 mm3, > AUX_VMIN) on both plates and moved 10 mm on the
    #     kit plate (P1 has no depositing off-tower auxiliary bead: all are zero-length, <= 0.0002 mm3);
    # (2) a same-tool tower purge bead (the longest Prime tower bead of the control layer) moved off the tower by the
    #     tower depth + 10 mm: off-tower auxiliary paths are never waived.
    off = lambda q: q.feature in A5_CLASSES and not on_tower(q)
    ctl = [("model_bead_moved_8mm", c1), ("tower_moved_x_0.5", c2), ("tower_volume_minus_5pct", c3)]
    A, Ls = {}, None
    for i in list(range(len(b)//3, len(b)))+list(range(len(b)//3)):
        cand = [(j, q) for j, q in enumerate(b[i][1]) if off(q)]
        for j, q in cand:
            c0 = sh.get_coordinates(q.path)[0]
            m = [k for k, r in enumerate(a[i][1]) if r.feature == q.feature and r.tool == q.tool and np.linalg.norm(sh.get_coordinates(r.path)[0]-c0) < .005]
            if m:
                Ls, ks, ka = i, j, m[0]
                break
        if Ls is not None:
            break
    if Ls is not None:
        zs, ss = b[Ls]
        za_, sa = a[Ls]
        aa = a[:Ls]+[(za_, sa[:ka]+[replace(sa[ka], volume=.01)]+sa[ka+1:])]+a[Ls+1:]
        A["off_tower_prime_moved_10mm"] = aa
        ctl.append(("off_tower_prime_moved_10mm", b[:Ls]+[(zs, ss[:ks]+[replace(ss[ks], volume=.01, path=translate(ss[ks].path, 0., 10.))]+ss[ks+1:])]+b[Ls+1:]))
    # (3) C07 re-check: a synthetic OFF-tower positive-length "Stationary prime" line, 0.020 mm wide, 0.00095 mm3 (below
    #     AUX_VMIN), added on both plates at the control layer beside the model bead and moved 10 mm on the kit plate:
    #     only zero-length points are position-exempt, so this must fail.
    from shapely.geometry import LineString
    q0 = s[k]
    c0 = sh.get_coordinates(q0.path)[0]+np.array([0., 3.])
    ln = LineString([c0, c0+np.array([.5, 0.])])
    sub = replace(q0, feature="Stationary prime", path=ln, radius=.010, volume=.00095)
    assert not on_tower(sub) and not aux_point(sub) and sub.volume <= AUX_VMIN
    za_, sa_ = a[L]
    A["subfloor_offtower_line_moved_10mm"] = a[:L]+[(za_, sa_+[sub])]+a[L+1:]
    ctl.append(("subfloor_offtower_line_moved_10mm", b[:L]+[(z, s+[replace(sub, path=translate(ln, 0., 10.))])]+b[L+1:]))
    A["subfloor_offtower_line_moved_10mm_strict"] = A["subfloor_offtower_line_moved_10mm"]   # same control, release mode (A5 off)
    ctl.append(("subfloor_offtower_line_moved_10mm_strict", ctl[-1][1]))
    kp = max((j for j, q in enumerate(s) if q.feature == "Prime tower"), key=lambda j: s[j].path.length)
    ctl.append(("tower_purge_moved_off_tower", b[:L]+[(z, s[:kp]+[replace(s[kp], path=translate(s[kp].path, 0., -(hi[1]-lo[1])-10.))]+s[kp+1:])]+b[L+1:]))
    out = {}
    for nm, bb in ctl:
        r = compare_deposits(A.get(nm, a), bb, align=True, tower_expected=expected, a5=not nm.endswith("_strict"))
        out[nm] = dict(layer=(Ls if nm.startswith("off_tower") else L)+1, pass_=r["pass_"], max_break_offset_mm=r["max_break_offset_mm"], max_shift_mm=r["max_shift_mm"],
                       tower_bbox_dev_mm=r.get("tower_bbox_dev_mm"), max_volume_or_width_excess=r["max_volume_or_width_excess"],
                       failed_layers=r["failed_layers"][:5])
    return out


def deposit_controls(a):
    """Rule 2b negative controls on a delivered plate (compared on the changed layer): the longest bead of the
    middle layer deleted, halved in width, or moved to another tool; the outer walls of layer 41 (or the middle
    layer) moved 0.03 mm (amendment E6); the longest support bead moved 0.2 mm. A plate without support has no
    support control (a model bead moved inside solid infill can stay covered by its neighbours)."""
    from dataclasses import replace
    from shapely.affinity import translate
    mid = len(a)//2
    z, beads = a[mid]
    k = max(range(len(beads)), key=lambda i: beads[i].path.length)
    out = dict(deleted_bead=compare_deposits([a[mid]], [(z, beads[:k]+beads[k+1:])]))
    q = beads[k]
    out["half_width"] = compare_deposits([a[mid]], [(z, beads[:k]+[replace(q, radius=q.radius/2, volume=q.volume/2)]+beads[k+1:])])
    out["wrong_tool"] = compare_deposits([a[mid]], [(z, beads[:k]+[replace(q, tool=q.tool % 4+1)]+beads[k+1:])])
    w = 40 if len(a) > 40 and any(q.feature == "Outer wall" for q in a[40][1]) else mid
    zw, sw = a[w]
    out["wall_shift_003"] = compare_deposits([a[w]], [(zw, [replace(q, path=translate(q.path, .03)) if q.feature == "Outer wall" else q
                                                            for q in sw])])
    sup = [(q.path.length, i, j) for i, (_, s) in enumerate(a) for j, q in enumerate(s) if "support" in q.feature.lower()]
    if sup:
        _, i, j = max(sup)
        zs, s = a[i]
        out["moved_support_02"] = compare_deposits([a[i]], [(zs, s[:j]+[replace(s[j], path=translate(s[j].path, .2))]+s[j+1:])])
    else:
        out["moved_support_02"] = "N/A: no support beads"
    return out


def kit(root, body, dst, reuse=None):
    """reuse: an earlier kit folder. A project whose objects, part bytes, slots and settings are all identical to that
    kit's is carried forward unchanged (same 3MF and gates) instead of being re-sliced."""
    dst.mkdir(parents=True, exist_ok=False)
    objs = layout(root, body, dst)
    reference = {1: body/"reopened.3mf", 6: root/RUNS["rotors"]/"reopened.3mf", 7: root/RUNS["stand"]/"reopened.3mf"}
    kit_projects(objs, dst, reference, reuse)


def same_inputs(objs, spec_, prev, prev_dir):
    """True when this project's inputs are byte-identical to an earlier kit's project."""
    if prev["process"] != spec_["process"] or prev["plates"] != spec_["plates"]:
        return False
    old = {o["name"]: o for o in prev["objects"]}
    if sorted(old) != sorted(o["name"] for o in objs):
        return False
    for o in objs:
        q = old[o["name"]]
        if (q["plate"], bool(q["mirror"])) != (o["plate"], bool(o["mirror"])) or [s for _, s in q["files"]] != [s for _, s in o["files"]]:
            return False
        if any(Path(a).read_bytes() != Path(f).read_bytes() for (a, _), (f, _) in zip(q["files"], o["files"])):
            return False
    spec = {o["name"]: dict(extruder=o["files"][0][1], settings=o["settings"]) for o in objs}
    was = {v["name"]: dict(extruder=v["extruder"], settings=v["settings"]) for v in read(prev_dir/"objects.json").values()}
    return json.loads(json.dumps(spec)) == was


def layout(root, body, dst):
    """Every kit object with its part files written to dst, plate and bed placement."""
    objs = []                                          # name, plate, parts [(src, slot, mirror)], settings, move

    def add(name, plate, parts, settings, move=None, mirror=False):
        objs.append(dict(name=name, plate=plate, parts=[(p, s) for p, s in parts], settings=settings, move=move, mirror=mirror,
                         mshift=256. if mirror and plate in (4, 5) else 0.))

    # P1 body: the audited one-piece plate, placed by its own bed offset.
    (parts, settings), = verified(body).values()
    add("Fuselage", 1, parts, dict(settings, **PRECISE), move=tuple(read(body/"slices.json")["offset"]))
    # P2 flying surfaces and P3 powerplants: the frozen exterior, with the SG01 slotted wings.
    old = verified(OLD)
    names = {o["path"].rsplit("/", 1)[-1] for o in read(OLD/"plates.json")["plates"][1]["objects"]}
    wing = root/RUNS["wing_skin"] if RUNS.get("wing_skin") else root/RUNS["wing"]/"parts/Wing-R-3-sg01.stl"
    for name, (parts, settings) in old.items():
        if name.startswith("Fuselage-"):
            continue
        plate = 2 if parts[0][0].name in names else 3
        if name == "Wing-R":
            parts = [(wing, ALLOY)]
        if name == "Wing-L":                           # Wing-L bed = (x-112, 168-y, z) of Wing-R bed
            add(name, 2, [(wing, ALLOY)], settings, move=(-112., 168., 0.), mirror=True)
            continue
        if name.startswith("GP7270-"):                 # R2: backed core tube and spinner pin
            parts = [(root/RUNS["engines"]/p.name, s) for p, s in parts]
        add(name, plate, parts, settings)
    # P4 white gear, P5 alloy legs: packed; left-hand units mirror the right-hand parts.
    nose, legs = verified(root/RUNS["nose"]/"slice-doors"), verified(root/RUNS["nose_leg"]/"slice")
    br, wr = verified(root/RUNS["main"]/"slice"), verified(root/RUNS["wing"]/"slice")
    n3 = verified(root/RUNS["main_n3"]/"slice") if RUNS.get("main_n3") else None   # N3: BR beam + its leg
    for src, tag in ((nose, "N"),):
        if "host" in src:   # kit-07g only; N2 carves the bay in the body
            add("N-host", 4, [(src["host"][0][0][0], WHITE)], dict(src["host"][1], **GEAR))
        add("N-door-R", 4, [(src["door-stbd"][0][0][0], WHITE)], dict(src["door-stbd"][1], **GEAR))
        add("N-door-L", 4, [(src["door-port"][0][0][0], WHITE)], dict(src["door-port"][1], **GEAR))
        for part, name in (("door-aft-stbd", "N-door-aft-R"), ("door-aft-port", "N-door-aft-L")):
            if part in src:   # N2 hand-hinged aft doors
                add(name, 4, [(src[part][0][0][0], WHITE)], dict(src[part][1], **GEAR))
    add("N-leg", 5, [(legs["leg"][0][0][0], ALLOY)], dict(legs["leg"][1], **GEAR))
    for side, mirror in (("R", False), ("L", True)):
        for part, colour in (("bracket", WHITE), ("door_inboard", WHITE), ("door_outboard", WHITE), ("leg", ALLOY)):
            src = n3 if n3 and part == "leg" else br
            add(f"B{side}-{part}", 4 if colour == WHITE else 5, [(src[part][0][0][0], colour)], dict(src[part][1]), mirror=mirror)
        if n3:
            add(f"B{side}-beam", 5, [(n3["beam"][0][0][0], ALLOY)], dict(n3["beam"][1]), mirror=mirror)
        for part, colour in (("door", WHITE), ("leg", ALLOY)):
            add(f"W{side}-{part}", 4 if colour == WHITE else 5, [(wr[part][0][0][0], colour)], dict(wr[part][1]), mirror=mirror)
    # P6 rotors, P7 stand: their verified plates as they are (Bambu reproduces their verified placement).
    for name, (parts, settings) in verified(root/RUNS["rotors"]).items():
        add(name, 6, parts, settings)
    for name, (parts, settings) in verified(root/RUNS["stand"]).items():
        add(name, 7, parts, settings)

    # Write unique part files, then pack the gear plates in rows by footprint.
    for o in objs:
        o["files"], lo, hi = [], np.full(3, np.inf), np.full(3, -np.inf)
        for k, (src, slot) in enumerate(o["parts"]):
            f = dst/f"{o['name']}-{slot}.stl"
            a, b = write_part(src, f, o["mirror"], o.get("mshift", 0.))
            lo, hi = np.minimum(lo, a), np.maximum(hi, b)
            o["files"].append((f, slot))
        o["bounds"] = (lo, hi)
    for plate in (4, 5):
        x, y, row = EDGE, EDGE, 0.
        for o in sorted((o for o in objs if o["plate"] == plate), key=lambda o: -(o["bounds"][1][1]-o["bounds"][0][1])):
            lo, hi = o["bounds"]
            w, d = hi[:2]-lo[:2]
            if x+w > BED-EDGE:
                x, y, row = EDGE, y+row+GAP, 0.
            if y+d > BED-EDGE:
                raise ValueError(("gear plate full", plate, o["name"]))
            o["move"] = (x-lo[0], y-lo[1], 0.)
            x, row = x+w+GAP, max(row, d)
    for o in objs:
        m = np.zeros(3) if o["move"] is None else np.asarray(o["move"], float)
        lo, hi = o["bounds"][0]+m, o["bounds"][1]+m
        if lo[0] < 2 or lo[1] < 2 or hi[0] > BED-2 or hi[1] > BED-2 or abs(lo[2]) > 1e-3:
            raise ValueError(("off the bed", o["name"], lo.round(3).tolist(), hi.round(3).tolist()))
        o["centre"] = ((lo+hi)/2)[:2].tolist()
    return objs


def _finite(o):
    """kit.json: JSON has no inf/nan (C07 A5 controls report an absent tower as inf); write them as strings."""
    if isinstance(o, dict):
        return {k: _finite(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_finite(v) for v in o]
    if isinstance(o, float) and not np.isfinite(o):
        return str(o)
    if isinstance(o, np.generic):
        return _finite(o.item())
    return o


def kit_projects(objs, dst, reference, reuse=None):
    results, prev = {}, (read(reuse/"kit.json")["projects"] if reuse else {})
    for label, spec_ in PROJECTS.items():
        mine = [o for o in objs if o["plate"] in spec_["plates"]]
        pdir = Path(prev[label].get("reused_from", reuse/label)) if label in prev else None   # follow a chained reuse
        if label in prev and same_inputs(mine, spec_, prev[label], pdir):
            results[label] = dict(prev[label], reused_from=str(pdir))
            print(label, "REUSED unchanged inputs", ref(prev[label]["project"][0]), flush=True)
            continue
        rdir = Path(os.environ["C3_KIT_RESUME"])/label if os.environ.get("C3_KIT_RESUME") else None
        results[label] = project(dst/label, mine, spec_, reference, rdir if rdir is not None and (rdir/"reopened.3mf").exists() else None)
        if rdir is not None and (rdir/"reopened.3mf").exists():
            results[label]["resumed_from"] = str(rdir)
    rows = {int(o_plate): r for res in results.values() for o_plate, r in res["rows"].items()}
    tot = lambda js: (sum(rows[j]["seconds"] for j in js), round(sum(rows[j]["grams"] for j in js), 2))
    totals = dict(airframe_stand=tot((1, 2, 3, 7)), gear=tot((4, 5, 6)), total=tot(range(1, 8)))
    within = {k: v[0] <= CAPS[k][0] and v[1] <= CAPS[k][1] for k, v in totals.items()}
    ok = all(r["pass"] for r in results.values()) and all(within.values())
    write(dst/"kit.json", _finite(dict(scope="Two P2S projects (airframe settings; gear settings); physical print not performed.",
                               projects=results, totals=totals, caps=CAPS, within_caps=within, pass_=ok)))
    print("TOTALS", {k: (f"{v[0]//3600}h{v[0]%3600//60:02d}m", v[1]) for k, v in totals.items()}, "WITHIN CAPS", within, flush=True)
    print("KIT", "PASS" if ok else "FAIL", {k: ref(v["project"][0]) for k, v in results.items()}, flush=True)


def resume_project(dst, objs, spec_, rdir):
    """C06: carry a crashed kit's already-sliced project forward without re-slicing (the P1 re-slice is not
    repeatable). Inputs must be identical: objects.json equal, plates.json equal modulo the kit root, every part file
    byte-identical. The 3MFs are copied byte-for-byte; every gate is then re-run on them by project()."""
    kit_old, kit_new = rdir.parent, dst.parent
    plates_old, spec_old = read(rdir/"plates.json"), read(rdir/"objects.json")
    order = spec_["plates"]
    plates, spec = [], {}
    for j in order:
        entries = []
        for i, o in enumerate(objs, 1):
            if o["plate"] == j:
                entries += [dict(path=str(Path(f).relative_to(kit_new)), count=1, filaments=[s], assemble_index=[i]) for f, s in o["files"]]
                spec[str(i)] = dict(name=o["name"], extruder=o["files"][0][1], settings=o["settings"])
        plates.append(dict(plate_name=f"MERIDIAN 380 P{j} {TITLES[j]}", need_arrange=False, objects=entries))
    norm = [dict(p, objects=[dict(e, path=str(Path(e["path"]).relative_to(kit_new if Path(e["path"]).is_relative_to(kit_new) else kit_old)))
                             for e in p["objects"]]) for p in plates_old["plates"]]
    if json.loads(json.dumps(norm)) != json.loads(json.dumps(plates)) or json.loads(json.dumps(spec)) != spec_old:
        raise ValueError(("resume: project inputs differ", rdir))
    for o in objs:
        for f, _ in o["files"]:
            if Path(f).read_bytes() != (kit_old/Path(f).relative_to(kit_new)).read_bytes():
                raise ValueError(("resume: part bytes differ", f))
    shutil.copytree(rdir, dst)
    print(dst.name, "RESUMED (no re-slice) from", rdir, {k: hashlib.sha256((dst/f"{k}.3mf").read_bytes()).hexdigest()
                                                       for k in ("placed", "sliced", "reopened", "fixpoint")}, flush=True)


def project(dst, objs, spec_, reference, resume=None):
    """Assemble, place, slice, reopen and gate one project. Plate numbers stay the kit's (P1..P7).
    resume: an earlier, interrupted kit's project folder with identical inputs; its 3MFs are gated, not re-sliced."""
    if resume is not None:
        resume_project(dst, objs, spec_, resume)
    else:
        dst.mkdir()
    order = spec_["plates"]
    plates, spec = [], {}
    for j in order:
        entries = []
        for i, o in enumerate(objs, 1):
            if o["plate"] == j:
                entries += [dict(path=str(f), count=1, filaments=[s], assemble_index=[i]) for f, s in o["files"]]
                spec[str(i)] = dict(name=o["name"], extruder=o["files"][0][1], settings=o["settings"])
        plates.append(dict(plate_name=f"MERIDIAN 380 P{j} {TITLES[j]}", need_arrange=False, objects=entries))
    if resume is None:
        write(dst/"plates.json", dict(plates=plates))
        write(dst/"objects.json", spec)
        assemble_plates(dst)

    # Place by build transform only (the packed meshes stay the verified ones); apply the project process.
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        top, _, owners = groups(z)
        placed = {}
        for o in objs:
            item = owners[o["name"]][2]
            t = tx(item.get("transform"))
            if not np.allclose(t[:3, :3], np.eye(3)):
                raise ValueError(("rotated on assembly", o["name"]))
            if o["move"] is not None:
                t[:3, 3] += o["move"]
                item.set("transform", "1 0 0 0 1 0 0 0 1 "+" ".join(repr(float(v)) for v in t[:3, 3]))
            placed[o["name"]] = t[:3, 3].tolist()
        process = dict(json.loads(z.read(SET)), **spec_["process"])
        if resume is None:
            putzip(dst/"placed.3mf", z, {MAIN: xml(top), SET: json.dumps(process).encode()})
    if resume is not None:
        with zipfile.ZipFile(dst/"placed.3mf") as z:
            _, _, owners_p = groups(z)
            bad = [o["name"] for o in objs if not np.allclose(tx(owners_p[o["name"]][2].get("transform"))[:3, 3], placed[o["name"]], atol=1e-9)]
        if bad:
            raise ValueError(("resume: placement differs", bad))
    passes, source = {}, dst/"placed.3mf"
    for label in ("sliced", "reopened", "fixpoint"):
        target = dst/f"{label}.3mf"
        if resume is None:
            run(dst, label, [BS, "--slice", "0", "--export-3mf", target, source])
        rows, _ = plate_costs(target)
        with zipfile.ZipFile(target) as z:
            _, _, owners = groups(z)
            info = E_plates(z)
            settings = json.loads(z.read(SET))
            for o in objs:
                ob = owners[o["name"]][0]
                if meta(ob, "extruder") != str(o["files"][0][1]) or any(meta(ob, k) != v for k, v in o["settings"].items()):
                    raise ValueError(("changed object settings", label, o["name"]))
        if any(settings.get(k) != v for k, v in spec_["process"].items()):
            raise ValueError(("changed project settings", label))
        if len(rows) != len(order) or any(p.get("outside") not in (None, "false") for p in info):
            raise ValueError(("incomplete or outside plates", label, info))
        passes[label] = dict(project=ref(target), rows=rows, motion=[motion(plate_gcode(target, k)) for k in range(1, len(order)+1)])
        print(dst.name, label, [(f"P{j}", r["time"], r["grams"], r["transitions"]) for j, r in zip(order, rows)], flush=True)
        source = target
    final = dst/"reopened.3mf"
    rows_ = passes["reopened"]["rows"]
    same = passes["sliced"]["motion"] == passes["reopened"]["motion"]
    gates = {}
    for k, j in enumerate(order, 1):
        if j in reference:
            # Same mesh, transform and settings (checked above); Bambu re-plans a plate inside a
            # multi-plate project (plate shift, 0.001 mm rounding), so require the same print, not bytes.
            r = plate_costs(reference[j])[0][0]
            g = compare_moves(plate_gcode(reference[j], 1), plate_gcode(final, k))
            row = rows_[k-1]
            g.update(verified=(r["seconds"], r["grams"]), kit=(row["seconds"], row["grams"]))
            # Move counts are diagnostic only: the print is the same if cost and deposits are (rule 2b).
            cost = abs(row["seconds"]-r["seconds"]) <= .002*r["seconds"] and abs(row["grams"]-r["grams"]) <= .002*r["grams"]
            # C07: the release gate is strict (A5 off); the tower must still sit where the settings put it. The narrowed
            # A5 (exact on-tower classes, same-layer tower mask) is exercised by its controls only.
            exp = (tower_xy(final, k)-tower_xy(reference[j], 1)).round(4).tolist()
            da_, db_ = deposit_layers(plate_gcode(reference[j], 1)), deposit_layers(plate_gcode(final, k))
            # A5 applies to plates with a prime tower (P1); towerless plates (P6, P7) keep the published deposit gate.
            towered = any(q.feature == "Prime tower" for _, s in da_ for q in s)
            g["deposits"] = compare_deposits(da_, db_, align=True, tower_expected=exp if towered else None)
            g["A5_controls"] = a5_controls(da_, db_, exp) if towered else {}
            ctl = all(not c["pass_"] for c in g["A5_controls"].values())
            if towered: print(f"P{j} STRICT deposits (A5 off): failed layers {g['deposits']['failed_layers']}, max symdiff {g['deposits']['max_symdiff_mm2']:.5f} at L{g['deposits']['worst_layer']}; "
                              f"narrowed-A5 classes {A5_CLASSES} on the same-layer tower; waived layers {g['deposits']['waived_layers_A5']}, model break "
                  f"{g['deposits']['max_break_offset_mm']:.3f} (<= 0.02), tower bbox dev {g['deposits']['tower_bbox_dev_mm']:.3f} (<= 0.02), "
                  f"tower layers {g['deposits']['tower_layers']}, purge volume dev {g['deposits']['max_purge_volume_dev_mm3']:.4f} mm3 | "
                  + ("NEGATIVE CONTROL OK" if ctl else "NEGATIVE CONTROL FAILED") + ": " +
                  "; ".join(f"{n} {'FAIL' if not c['pass_'] else 'PASS'} (layer {c['layer']}, break {c['max_break_offset_mm']:.2f}, "
                            f"tower dev {c['tower_bbox_dev_mm']:.3f}, vol excess {c['max_volume_or_width_excess']:.4f})"
                            for n, c in g["A5_controls"].items()), flush=True)
            g["pass"] = cost and g["deposits"]["pass_"] and ctl
        else:
            g = starts(plate_gcode(final, k), {o["name"]: o["centre"] for o in objs if o["plate"] == j})
            g["pass"] = not g["isolated"] and all(v == 1 for v in g["components"].values())
        gates[j] = g
        print(f"P{j} GATE", "PASS" if g["pass"] else "FAIL", {k_: v for k_, v in g.items() if k_ in ("verified", "kit", "verified_moves", "kit_moves", "identical_moves", "y_shift_mm", "new_isolated", "deposits")},
              "isolated", len(g.get("isolated", [])), "bodies", {n: v for n, v in g.get("components", {}).items() if v != 1} or "all 1",
              "support contact", g.get("support_contact", [])[:3], flush=True)
    # Lead reproducibility rule: re-slicing the delivered project must give the same print. Same time and
    # grams, the same deposits layer by layer (order-insensitive), and the plate gates again where moves differ.
    fix, repro = dst/"fixpoint.3mf", {}
    for k, j in enumerate(order, 1):
        a_raw, b_raw = plate_gcode(final, k), plate_gcode(fix, k)
        r0, r1 = rows_[k-1], passes["fixpoint"]["rows"][k-1]
        a, b = deposit_layers(a_raw), deposit_layers(b_raw)
        rec = dict(cost_identical=(r0["seconds"], r0["grams"]) == (r1["seconds"], r1["grams"]),
                   moves_identical=motion(a_raw) == motion(b_raw), deposits=compare_deposits(a, b))
        rec["controls"] = deposit_controls(a)
        ok = rec["cost_identical"] and rec["deposits"]["pass_"] and not any(c["pass_"] for c in rec["controls"].values() if isinstance(c, dict))
        if not rec["moves_identical"]:
            centres = {o["name"]: o["centre"] for o in objs if o["plate"] == j}
            g0 = starts(a_raw, centres) if j in reference else gates[j]
            g1 = starts(b_raw, centres)
            rec["fixpoint_gate"] = dict(isolated=len(g1["isolated"]), components=g1["components"],
                                        support_contact=g1["support_contact"][:3],
                                        same_as_delivered=len(g1["isolated"]) == len(g0["isolated"]) and g1["components"] == g0["components"])
            ok = ok and rec["fixpoint_gate"]["same_as_delivered"] and (j in reference or (not g1["isolated"] and all(
                v == 1 for v in g1["components"].values())))
        rec["pass"] = ok
        repro[j] = rec
        print(f"P{j} FIXPOINT", "PASS" if ok else "FAIL", "cost", rec["cost_identical"], "moves", rec["moves_identical"],
              {k_: round(v, 5) if isinstance(v, float) else v for k_, v in rec["deposits"].items()},
              "controls fail", {n: (not c["pass_"]) if isinstance(c, dict) else c for n, c in rec["controls"].items()}, rec.get("fixpoint_gate", ""), flush=True)
    return dict(project=ref(final), fixpoint=ref(fix), plates=order, rows=dict(zip(order, passes["reopened"]["rows"])),
                reopen_identical=same, gates=gates, reproducibility=repro, placed=placed, process=spec_["process"],
                objects=[dict(name=o["name"], plate=o["plate"], mirror=o["mirror"], files=[[str(f), s] for f, s in o["files"]],
                              sources=[ref(q) for q, _ in o["parts"]]) for o in objs],
                **{"pass": all(g["pass"] for g in gates.values()) and all(r["pass"] for r in repro.values())})


def E_plates(z):
    from xml.etree import ElementTree as E
    return [{m.get("key"): m.get("value") for m in p.findall("metadata")} for p in E.fromstring(z.read(SI)).findall("plate")]


if __name__ == "__main__":
    kit(*(Path(a).resolve() for a in sys.argv[1:5]))
