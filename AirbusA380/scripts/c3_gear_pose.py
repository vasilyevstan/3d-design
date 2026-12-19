"""SG01 gear posed in aircraft coordinates (down on the table, stowed for the stand),
and the table stance of the whole printed aircraft.

    c3_gear_pose.py ROOT BODY_DIR DEST

Writes DEST/{down,stowed}/<part>.npz, DEST/parts.json and DEST/stance.json.
Rotors are the printed paired-04 wheelsets (not clearance envelopes); left units are
mirror images of the right units. Mass is uniform-density volume, which is what a
single-material slice measures up to the infill ratio.
"""
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

from c2_geometry import array_mesh, read, ref, save_mesh, write
from c3_bays import stations
from c3_detail import arr

WHITE, CHARCOAL, ALLOY, RED = 1, 2, 3, 4
MIRROR = np.diag([1., -1., 1.])
# Builder runs (under ROOT) that make up the kit; c3_kit uses the same table.
RUNS = dict(nose="sg01-nose/doors8-try3g", nose_leg="sg01-nose/v5r3", main="sg01-main/run10", wing="sg01-wing/run9",
            stand="roof-stand-05", engines="engines-10")
PLAY, DOOR_ANGLES, NECK_GAP = .174, (-85., -90., -95.), .15   # lead ruling R3: peg play per side, hanging range, gap


def inboard_doors(root, angle):
    """BR and BL inboard doors at a hanging angle (aircraft frame)."""
    b = root/RUNS["main"]
    h = read(b/"doors-BR.json")["inboard"]["hinge"]
    door = about(array_mesh(b/"parts/door-inboard-BR.npz"), h["point"], h["axis"], angle)
    return {"BR-door-inboard": door, "BL-door-inboard": mirror(door)}


def stand_at(root, run, dx=0., dy=0.):
    """The stand in aircraft coordinates, displaced by peg play (dx, dy) in its own horizontal plane."""
    seat = read(root/run/"stand.json")
    return array_mesh(ref(*seat["mesh"])[0]).translate((dx, dy, 0.)).transform(np.linalg.inv(seat["display"])[:3])


def relief(root, dst, grow=.45):
    """R3 neck-relief cutter: hull of the inboard doors near the neck over the hanging range, grown by `grow`."""
    lo, hi = np.array(stand_at(root, "roof-stand-04").bounding_box()).reshape(2, 3)
    near = md.Manifold.cube(hi-lo+2.).translate(lo-1.)
    s = np.array([[0, 0, 0]]+[d for d in np.array(np.meshgrid(*[[-1, 0, 1]]*3)).reshape(3, -1).T if any(d)], float)
    s[1:] *= grow/np.linalg.norm(s[1:], axis=1)[:, None]
    cutters = []
    for hand in ("BR", "BL"):
        pts = np.vstack([arr(inboard_doors(root, a)[f"{hand}-door-inboard"] ^ near)[0] for a in DOOR_ANGLES])
        cutters.append(md.Manifold.hull_points((pts[:, None, :]+s[None]).reshape(-1, 3)))
    cut = cutters[0]+cutters[1]
    dst.mkdir(parents=True, exist_ok=False)
    write(dst/"neck-relief.json", dict(mesh=save_mesh(dst/"neck-relief.npz", cut), grow_mm=grow, angles=DOOR_ANGLES,
                                       doors=ref(root/RUNS["main"]/"parts/door-inboard-BR.npz"), volume_mm3=cut.volume()))
    print("NECK RELIEF", round(cut.volume(), 3), "mm3 grown", grow, flush=True)


def neck_gate(root, run):
    """Smallest door-to-stand gap over peg play and hanging angles."""
    rows = []
    for a in DOOR_ANGLES:
        doors = inboard_doors(root, a)
        for dx in (-PLAY, 0., PLAY):
            for dy in (-PLAY, 0., PLAY):
                st = stand_at(root, run, dx, dy)
                rows += [(float(st.min_gap(m, 1.)), nm, a, dx, dy) for nm, m in doors.items()]
    return min(rows)


def stl_solid(path):
    m = trimesh.load(path)
    return md.Manifold(md.Mesh64(m.vertices.copy(), m.faces.astype(np.uint64)))


def mirror(m):
    return m.transform(np.c_[MIRROR, np.zeros(3)])


def about(m, point, axis, deg):
    rot = Rotation.from_rotvec(np.deg2rad(deg)*np.asarray(axis, float)/np.linalg.norm(axis)).as_matrix()
    point = np.asarray(point, float)
    return m.transform(np.c_[rot, point-rot@point])


def rotors(root):
    """Printed paired wheelsets centred on their axle, axis along aircraft y (c3_axles.envelopes rule)."""
    rec = read(root/"paired-04/axles.json")["layout"]
    out = {}
    for name, spec in rec.items():
        m = stl_solid(ref(*spec["stl"])[0])
        out[name] = m.translate((-spec["xy"][0], -spec["xy"][1], -(spec["pitch"]+spec["width"])/2)).rotate((-90, 0, 0))
    return out


def centroid(m):
    v, f = arr(m)
    t = v[f]
    vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2]))/6
    return vol.sum(), (vol[:, None]*(t.sum(1)/4)).sum(0)/vol.sum()


def pose(root, body, dst):
    import c3_gear_nose as N
    dst.mkdir(parents=True, exist_ok=False)
    wheels = rotors(root)
    parts = {"down": {}, "stowed": {}}

    def put(p, name, slot, m):
        parts[p][name] = (slot, m)

    # Nose: host fixed; leg + N1 fold FOLD about J (y); doors open 90 deg with the gear down.
    _, J, _, _, B = N.datum()
    n = root/RUNS["nose"]
    host, leg = array_mesh(n/"host.npz"), array_mesh(root/RUNS["nose_leg"]/"leg.npz")
    ds, dp = array_mesh(n/"door-stbd.npz"), array_mesh(n/"door-port.npz")
    ax, g = read(n/"door-axis.json"), read(n/"door-gates.json")
    P0, a, sgn = np.array(ax["P0"]), np.array(ax["a"]), g["open_sign"]
    nose_open = g.get("open_deg", N.DOOR_OPEN)
    n1 = wheels["N1"].translate(B)
    for p in parts:
        put(p, "N-host", WHITE, host)
        down = p == "down"
        put(p, "N-leg", ALLOY, leg if down else about(leg, J, (0, 1, 0), N.FOLD))
        put(p, "N1", CHARCOAL, n1 if down else about(n1, J, (0, 1, 0), N.FOLD))
        put(p, "N-door-R", WHITE, about(ds, P0, a, sgn*nose_open) if down else ds)
        put(p, "N-door-L", WHITE, about(dp, P0*[1, -1, 1], a*[1, -1, 1], -sgn*nose_open) if down else dp)

    # Body trucks: leg + 3 rotors fold -90 deg about the B axis; doors open with the gear down.
    b = root/RUNS["main"]
    hinge = read(b/"doors-BR.json")
    centres, pivot, axis, _ = stations("B")
    br = dict(bracket=array_mesh(b/"parts/bracket-BR.npz"), leg=array_mesh(b/"parts/leg-BR.npz"),
              door_inboard=array_mesh(b/"parts/door-inboard-BR.npz"), door_outboard=array_mesh(b/"parts/door-outboard-BR.npz"))
    # Wing trucks: leg (with its plug door) + 2 rotors fold -90 deg about x at the lowered pivot;
    # the well door is closed both down and stowed.
    w = root/RUNS["wing"]
    wpivot = np.array(read(w/"gates-WR.json")["pivot"])
    wcentres, _, waxis, _ = stations("W")
    wr = dict(leg=array_mesh(w/"parts/leg-WR.npz"), door=array_mesh(w/"parts/door-well-WR.npz"))
    for hand in "RL":
        f = (lambda m: m) if hand == "R" else mirror
        for p in parts:
            down = p == "down"
            put(p, f"B{hand}-bracket", WHITE, f(br["bracket"]))
            fold = (lambda m: m) if down else (lambda m: about(m, pivot, axis, -90.))
            put(p, f"B{hand}-leg", ALLOY, f(fold(br["leg"])))
            for i, c in enumerate(centres, 1):
                put(p, f"B{hand}{i}", CHARCOAL, f(fold(wheels[f"BR{i}"].translate(c))))
            for k in ("inboard", "outboard"):
                h = hinge[k]["hinge"]
                door = br[f"door_{k}"]
                # Inboard door has no open stop: with the gear down it hangs vertical (-90),
                # also at the 15 deg stand pitch (pitch is about y, the hinge is along x).
                # The outboard door rests on its +90 lug stop.
                ang = -90. if k == "inboard" else h["open_deg"]
                put(p, f"B{hand}-door-{k}", WHITE, f(about(door, h["point"], h["axis"], ang) if down else door))
            wfold = (lambda m: m) if down else (lambda m: about(m, wpivot, waxis, -90.))
            put(p, f"W{hand}-leg", ALLOY, f(wfold(wr["leg"])))
            for i, c in enumerate(wcentres, 1):
                put(p, f"W{hand}{i}", CHARCOAL, f(wfold(wheels[f"WR{i}"].translate(c))))
            put(p, f"W{hand}-door", WHITE, f(wr["door"]))

    rows = {}
    for p, items in parts.items():
        (dst/p).mkdir()
        for name, (slot, m) in items.items():
            if m.is_empty():
                raise ValueError(("empty part", p, name))
            save_mesh(dst/p/f"{name}.npz", m)
            rows.setdefault(name, {"slot": slot})[p] = str(dst/p/f"{name}.npz")

    # Airframe in aircraft coordinates: one-piece body, SG01 wings, frozen tail, spars and engines
    # (engine fans with the R2 flat spinner; the snip-off pin and the hidden core tube are not shown).
    rec = read(body/"one-piece.json")
    frozen = read(ref(*read(body.parent/"inputs.json")["frozen"])[0])
    layout = read(ref(*frozen["layout"])[0])["groups"]
    air = {f"Fuselage-{s}": array_mesh(ref(*r["mesh"])[0]) for s, r in rec["slots"].items()}
    for name, path in frozen["bed"].items():
        group = name.rsplit("-", 1)[0]
        if group.startswith("Fuselage-") or group.startswith("Wing-"):
            continue
        src = root/RUNS["engines"]/name if name.startswith("GP7270-") and name.endswith("-2.stl") else ref(*path)[0]
        air[name[:-4]] = stl_solid(src).translate(-np.asarray(layout[group]["offset"])).rotate(-np.asarray(layout[group]["rotation"]))
    wing = stl_solid(w/"parts/Wing-R-3-sg01.stl").translate(-np.asarray(layout["Wing-R"]["offset"])).rotate(-np.asarray(layout["Wing-R"]["rotation"]))
    air["Wing-R-3"], air["Wing-L-3"] = wing, mirror(wing)
    (dst/"air").mkdir()
    airrows = {}
    for nm, m in air.items():
        save_mesh(dst/"air"/f"{nm}.npz", m)
        airrows[nm] = {"slot": int(nm.rsplit("-", 1)[1]), "air": str(dst/"air"/f"{nm}.npz")}
    write(dst/"parts.json", dict(parts=rows, air=airrows, scope="SG01 gear posed for inspection; aircraft coordinates."))

    # Table stance: the aircraft rests on the lower convex hull of the 11 tyre bottoms.
    names = ["N1"]+[f"{k}{h}{i}" for k, n_ in (("B", 3), ("W", 2)) for h in "RL" for i in range(1, n_+1)]
    low = {}
    for k in names:
        v = arr(parts["down"][k][1])[0]
        low[k] = v[np.argmin(v[:, 2])]
    pts = np.array([low[k] for k in names])
    mass = [(nm, *centroid(m)) for nm, m in air.items()]+[(nm, *centroid(m)) for nm, (_, m) in parts["down"].items()]
    total = sum(v for _, v, _ in mass)
    cg = sum(v*c for _, v, c in mass)/total
    best = None
    for i in range(len(pts)):
        for j in range(i+1, len(pts)):
            for k in range(j+1, len(pts)):
                nrm = np.cross(pts[j]-pts[i], pts[k]-pts[i])
                if np.linalg.norm(nrm) < 1e-9:
                    continue
                nrm = nrm/np.linalg.norm(nrm)*np.sign(nrm[2] or 1)
                gaps = (pts-pts[i])@nrm
                if gaps.min() < -1e-6:
                    continue
                tri = pts[[i, j, k]]
                # Rests on this facet if the CG projects inside it.
                q = cg-((cg-pts[i])@nrm)*nrm
                bary = np.linalg.lstsq(np.c_[tri[1]-tri[0], tri[2]-tri[0]], q-tri[0], rcond=None)[0]
                if bary.min() >= -1e-9 and bary.sum() <= 1+1e-9:
                    best = (nrm, pts[i], gaps)
    if best is None:
        raise ValueError("CG outside every tyre facet: the model tips on the table")
    nrm, p0, gaps = best
    contact = [k for k, gp in zip(names, gaps) if gp <= .05]
    cpts = pts[[names.index(k) for k in contact]]
    e1 = np.cross(nrm, [0, 1, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(nrm, e1)
    flat = np.c_[(cpts-p0)@e1, (cpts-p0)@e2]
    hull = ConvexHull(flat)
    c2 = np.array([(cg-p0)@e1, (cg-p0)@e2])
    margin = -max((hull.equations[:, :2]@c2+hull.equations[:, 2]))
    heights = {nm: float(((arr(m)[0]-p0)@nrm).min()) for nm, m in air.items()}
    stance = dict(tyre_gap_to_resting_plane_mm={k: float(g_) for k, g_ in zip(names, gaps)},
                  contact_within_0_05=contact, resting_normal=nrm.tolist(), resting_point=p0.tolist(),
                  pitch_deg=float(np.degrees(np.arctan2(-nrm[0], nrm[2]))), roll_deg=float(np.degrees(np.arctan2(nrm[1], nrm[2]))),
                  cg=cg.tolist(), cg_margin_inside_contact_polygon_mm=float(margin),
                  min_height_above_table_mm=dict(sorted(heights.items(), key=lambda t: t[1])[:6]),
                  volume_mm3=float(total), scope="Uniform density, gear down, printed parts only.")
    write(dst/"stance.json", stance)
    print("STANCE pitch %.2f deg roll %.3f; tyre gaps" % (stance["pitch_deg"], stance["roll_deg"]),
          {k: round(v, 3) for k, v in stance["tyre_gap_to_resting_plane_mm"].items()},
          "contact", contact, "CG margin %.2f mm" % margin, "lowest", {k: round(v, 2) for k, v in stance["min_height_above_table_mm"].items()}, flush=True)

    # Stand: no posed part may touch the stand, gear stowed or down (liftoff display).
    seat = read(root/RUNS["stand"]/"stand.json")
    stand = array_mesh(ref(*seat["mesh"])[0]).transform(np.linalg.inv(seat["display"])[:3])
    clear = {p: {nm: float(stand.min_gap(m, 3.)) for nm, (_, m) in items.items()} for p, items in parts.items()}
    worst = {p: min(c.items(), key=lambda t: t[1]) for p, c in clear.items()}
    # Control: a body-bogie tyre moved onto the neck at its own height must overlap.
    nm = min((k for k in clear["down"] if k[:2] == "BR" and k[2:].isdigit()), key=lambda k: clear["down"][k])
    m = parts["down"][nm][1]
    _, c = centroid(m)
    rings = [np.asarray(r).mean(0) for r in stand.slice(c[2]).to_polygons()]
    target = min(rings, key=lambda q: np.linalg.norm(q-c[:2]))
    probe = m.translate(np.r_[target-c[:2], 0.])
    control = (stand ^ probe).volume()
    # R3: every inboard-door gap to the stand stays >= NECK_GAP over peg play and hanging angle;
    # the unrelieved stand must fail.
    neck, old = neck_gate(root, RUNS["stand"]), neck_gate(root, "roof-stand-04")
    write(dst/"stand-clearance.json", dict(min_gap_mm=clear, worst=worst, control=dict(part=nm, overlap_mm3=control),
                                           neck=dict(stand=RUNS["stand"], worst=neck, control_unrelieved=old, required_mm=NECK_GAP)))
    if min(g for _, g in worst.values()) <= 0 or control < 1. or neck[0] < NECK_GAP or old[0] >= NECK_GAP:
        raise ValueError(("stand clearance", worst, control, neck, old))
    print("STAND CLEARANCE", {p: (k, round(g, 3)) for p, (k, g) in worst.items()},
          "NEGATIVE CONTROL OK" if control > 0 else "CONTROL FAILED", nm, "pushed onto the neck overlaps %.2f mm3" % control,
          "| NECK over play/angles", neck, "unrelieved control", old, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "relief":
        relief(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    else:
        pose(*(Path(a).resolve() for a in sys.argv[1:4]))
