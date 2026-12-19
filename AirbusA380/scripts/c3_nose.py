"""One-piece nose bay in aircraft coordinates. The doors remain moving parts."""
from pathlib import Path

import manifold3d as md
import numpy as np

from c2_geometry import array_mesh, read, ref, save_mesh
from c3_detail import align, arr, box, mm, ray, tree, union
from c3_oml import q
from n66_registered_drawer import law, turn
from n83_conjugate_path import bound_gap
from n88_paid_track import corridor
from n104_lip_root import fore_law


def key_channel(part, dest):
    key = part("key")
    v, f = arr(key)
    head = v[:, 1] >= -1.
    if not np.allclose(np.ptp(v[head], axis=0), [1.72, .60, 1.73]):
        raise ValueError("unregistered key head")
    v[head, 1] += .09
    key = mm(v, f)
    stroke = .75
    sleeve = part("key_sleeve")
    released = key.translate((0, -stroke, 0))
    if released.min_gap(sleeve, .6) < .15:
        raise ValueError("head obstructs the key sleeve")
    # Each spring section moves monotonically in Y by at most 0.75,
    # less than its 0.84 width. The endpoint solids cover the full sweep.
    spring = part("spring0") + part("spring075")
    pad = np.full(3, .16)
    channel = key.minkowski_sum(box(-pad - [0, stroke, 0], pad))
    channel += spring.minkowski_sum(box(-pad, pad))
    if (channel ^ sleeve).volume() > 1e-7:
        raise ValueError("swept channel cuts the sleeve")
    return mm(*arr(channel)).simplify(.00004), key, spring, save_mesh(dest / "N-key.npz", key)


def latch(nose, body, dest):
    import igl.copyleft.cgal as cg
    from n108_pawl_course import pawl

    path = Path(ref(*nose["fore_bank"])[0])
    bank = read(path)["materials"]
    with np.load(ref(*nose["source"]["table"])[0], allow_pickle=False) as table:
        j = list(table["owner_names"]).index("pawlF")
        ids = np.unique(table["active_material_id"][:, j])
        if len(ids) != 12 or not np.allclose(table["active_local_to_FS_mm"][:, j], np.eye(4)):
            raise ValueError("unregistered pawl motion")
    clamps = None
    states = {}
    for idx in ids:
        row = bank[int(idx)]["active"]
        source = array_mesh(ref(path.parent / row["path"], row["sha256"])[0])
        heels, blades = [], []
        for m in source.decompose():
            lo = m.bounding_box()[:3]
            if m.num_tri() in (12, 24):
                # The third stationary root formerly floated above the inner wall.
                if lo[0] > 12:
                    m = union([m, m.translate((0, .18, -.21))]).hull().translate((0, .08, 0))
                heels.append(m)
            else:
                if lo[0] < 4 and lo[1] > 0:
                    v, f = arr(m)
                    # Lift the hidden root only. Leave all working tooth stations fixed.
                    v[:, 2] += .32 * np.clip((5.35 - v[:, 0]) / 1.10, 0, 1)
                    m = mm(v, f)
                blades.append(m)
        if len(heels) != 3 or len(blades) != 3:
            raise ValueError("unexpected pawl component count")
        fixed = union(heels)
        if clamps is None:
            clamps = fixed
            bonds = [(h ^ body).volume() for h in heels]
            if min(bonds) <= 0:
                raise ValueError(("unattached pawl heel", bonds))
        elif abs((fixed-clamps).volume()) + abs((clamps-fixed).volume()) > 1e-7:
            raise ValueError("moving clamp in pawl bank")
        # Use the existing aft blade offset with its matching fixed heel.
        moving, _, _ = pawl(union(blades), body)
        v, f = arr(moving)
        v, f, _ = cg.mesh_boolean(v, f.astype("i8"), type_str="union")
        moving = mm(v, f)
        blades = moving.decompose()
        gap = moving.min_gap(body, .6)
        engagement = [(b ^ fixed).volume() for b in blades]
        if len(blades) != 3 or gap < .15 or min(engagement) <= 0:
            raise ValueError(("unrooted or obstructed pawl", idx, gap, engagement))
        states[str(idx)] = dict(blades=save_mesh(dest / f"N-pawlF-{idx}.npz", moving),
                                clearance_mm=gap, heel_engagement_mm3=engagement)
    return clamps, dict(heels=save_mesh(dest / "N-heels.npz", clamps),
                        root_bonds_mm3=bonds, states=states)


def match_edge(door, stock):
    """Carry the outboard door edge forward with the chin, clear of the folding tyre."""
    surface = tree(stock, "nose")
    v, f = arr(door)
    dx = .05 * q((np.abs(v[:, 1])-1.1)/.65) * q((4.1-v[:, 0])/.55)
    selected = dx > 0

    def height():
        lo = v[selected].copy()
        lo[:, 2] = 4
        return ray(surface, lo, lo + [0, 0, 11])[0][:, 2]

    before = height()
    v[:, 0] -= dx
    v[selected, 2] += height() - before
    return mm(v, f)


def wheel_fold(wheel, pivot, body):
    radius = np.linalg.norm((arr(wheel)[0]-pivot)[:, [0, 2]], axis=1).max()
    angles = np.linspace(0, 119.15, 1 + int(np.ceil(radius*np.deg2rad(119.15)/.049)))
    gap, angle = min((align(wheel, turn(pivot, a)).min_gap(body, .3), a) for a in angles)
    lower = gap - 2*radius*np.sin(np.deg2rad(angles[1])/4)
    if lower < .15:
        raise ValueError(("wheel fold too close to bay", lower, gap, angle))
    return dict(lower_mm=lower, sample_mm=gap, witness_deg=angle, samples=len(angles))


def triangulate_rim(vertices, faces):
    """Keep the planar bay walls intact when Bambu re-centres the white volume."""
    inside = (vertices[:, 0] < 29) & (np.abs(vertices[:, 1]) < 4) & (vertices[:, 2] < 13)
    return triangulate_patch(vertices, faces, inside)


def triangulate_patch(vertices, faces, inside):
    from c2r_resplit import area, flip
    from c3_h2_partition import alt

    patch = np.flatnonzero(inside[faces].all(axis=1))
    # Roundoff at the nose is one float32 step around -95 mm in the slicer.
    limit = .00004
    narrow = patch[alt(vertices, faces[patch]) < limit]
    edges = {(a, b): i for i in patch for a, b in zip(faces[i], np.roll(faces[i], -1))}
    changed = set()
    for i in narrow:
        if i in changed:
            continue
        tri = faces[i]
        lengths = np.linalg.norm(vertices[tri] - vertices[np.roll(tri, -1)], axis=1)
        a, b, c = np.roll(tri, -lengths.argmax())
        j = edges.get((b, a))
        if j is None or j in changed:
            continue
        d, = set(faces[j]) - {a, b}
        if (c, d) in edges or (d, c) in edges:
            continue
        pair = faces[[i, j]].astype(np.int64)
        replacement = flip(pair.copy(), 0, 1)
        if alt(vertices, replacement).min() < limit:
            continue
        normals = area(vertices, np.vstack([pair, replacement]))
        lengths = np.linalg.norm(normals, axis=1)
        if not np.all(lengths > 0):
            raise ValueError("collapsed rim face")
        normals /= lengths[:, None]
        # An almost collinear tip can have an ill-conditioned normal. Bound
        # the actual distance to the neighbour's plane, not just that normal.
        if (abs((vertices[c] - vertices[a]) @ normals[1]) > 1e-6 or
                normals[0] @ normals[1] <= 0 or
                np.min(normals[2:] @ normals[1]) < .99999999):
            continue
        faces[[i, j]] = replacement
        edges[c, d] = edges[d, c] = i
        changed.update((i, j))
    return len(changed) // 2


def fit(stock, active, lip, article, dest):
    registered = read(ref(*article)[0])
    source = ref(*registered["variant_sources"]["nose_fit"])
    nose = read(source[0])

    def part(name):
        path, digest = nose["assets"][name]
        return array_mesh(ref(Path(source[0]).parent / path, digest)[0])

    aft, fore = part("A"), part("F")
    rails = [part("railL"), part("railR")]
    guides = union(rails)
    course = nose["law"]
    parked = align(aft, law(course, 1.))
    roi = box((-1, -6, 3), (30, 6, 21))
    local = stock ^ roi
    outside = roi - local
    control = (local - active) + lip
    old = [(control ^ m).volume() for m in (parked, fore)]
    if not np.allclose(old, [7.12168833, 1.34983874], atol=1e-6, rtol=0):
        raise ValueError(("unrecognized nose contact control", old))

    # Use the skin itself up to the projected moving edge. The flange laps
    # the wall by 0.10 mm instead of attaching a second skin at a single edge.
    limit = md.Manifold.cylinder(4, .845, .845, 96).translate((2.9, 0, 14))
    door = fore.trim_by_plane((0, 0, -1), -16.039) - (box((2, -1, 14.9), (4, 1.25, 17)) - limit)
    door = door.simplify(.00004)
    tip_trim = fore.volume() - door.volume()
    door = match_edge(door, local)
    lower = door ^ box((2, -3, 6), (5, 3, 11))
    opening = lower.project().simplify(.0001).offset(.15, md.JoinType.Round, 2., 128)
    flange = box((1.79, -2.83, 6), (4.2, 2.83, 13)) - local.translate((0, 0, 1.26))
    flange -= opening.extrude(14)

    pin = door.trim_by_plane((0, 0, 1), 14.6)
    plunge = union([pin, pin.translate((0, 0, -1.2))]).hull()
    recess = plunge.minkowski_sum(md.Manifold.sphere(.155, 24))
    if len(door.decompose()) != 1 or door.status() != md.Error.NoError:
        raise ValueError("disconnected forward cover")

    # Sweep the actual conjugate slots, not a hull between display poses.
    # Limit the lower cut to buried stock, leaving the visible rim intact.
    tool, sweep = corridor(aft, course)
    floor = (local ^ box((9, -4, 4), (20, 4, 11))).translate((0, 0, .785))
    rear = box((23.7, -4, 7), (26.1, 4, 15.2))
    # Discard the 37 cells' internal face IDs before simplifying the cutter.
    # Otherwise near-coincident borders of adjacent cells survive as slivers.
    relief = (tool - guides) ^ (floor + rear)
    relief = mm(*arr(relief)).simplify(.00004) - guides
    aperture = active - flange
    uncut = local - aperture
    channel, key, spring, key_asset = key_channel(part, dest)
    reservation = union([aperture, recess, relief, channel])
    # At layer 26 the two guide toes start below their surrounding wall.
    # Bevel only their underside until the wall is continuous at Z7.70.
    # Share the registered STL wall coordinates instead of leaving a sliver.
    toe = box((10.52, 1.88, 7.3), np.array([11.07, 2.15, 7.73], "f4")).trim_by_plane(
        (0, -.09, -1.), -(7.715 + .09*1.93))
    toes = toe + toe.mirror((0, 1, 0))
    removed = (local - reservation) ^ toes
    reservation += toes
    result = local - reservation
    pocket = uncut ^ (relief + channel)
    cap_cut = uncut ^ recess
    depth = [pocket.min_gap(outside, 4.), cap_cut.min_gap(outside, 2.)]
    protected = {k: (part(k) ^ (pocket + removed)).volume() for k in
                 ("spring_root", "port", "star", "cam_rootL", "cam_rootR", "railL", "railR",
                  "key_sleeve", "stop_faces")}
    if min(depth) < .60 or max(map(abs, protected.values())) > 1e-7:
        raise ValueError(("unsafe nose relief", depth, protected))

    clamps, pawl = latch(nose, result, dest)
    if (clamps - local).volume() > 1e-7:
        raise ValueError("pawl root outside the skin")
    reservation -= clamps
    result = local - reservation
    key_gaps = [m.min_gap(result, .6) for m in (key, key.translate((0, -.75, 0)), spring)]
    if min(key_gaps) < .15:
        raise ValueError(("key or return obstructed", key_gaps))
    bonds = [(result ^ rail).volume() for rail in rails]
    travel = bound_gap(aft, result + guides, course, tol=.002)
    fold = wheel_fold(part("wheelC"), np.asarray(nose["datum"]["J"]), result)
    contacts = [(result ^ m).volume() for m in (parked, door, align(door, fore_law(1.)))]
    if min(bonds) <= 0 or travel["lower_mm"] < .15 or max(map(abs, contacts)) > 1e-7:
        raise ValueError(("nose cover or guide interference", contacts, travel, bonds))
    return reservation, dict(
        source=source, forward_cover=save_mesh(dest / "N-F.npz", door),
        pawl=pawl, key=key_asset, key_return_gaps_mm=key_gaps,
        control_aft_fore_mm3=old, aft_sweep=sweep, aft_clearance=travel,
        rail_bonds_mm3=bonds, protected_loss_mm3=protected,
        pocket_pin_wall_mm=depth, pocket_mm3=pocket.volume(), toe_relief_mm3=removed.volume(),
        wheel_fold=fold, aft_parked_fore_closed_open_mm3=contacts, tip_trim_mm3=tip_trim,
        scope="Cover fit trial only; no lock, installation or print qualification.")
