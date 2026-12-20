"""SG01 gear posed in aircraft coordinates (down on the table, stowed for the stand),
and the table stance of the whole printed aircraft.

    c3_gear_pose.py ROOT BODY_DIR DEST

Writes DEST/{down,stowed}/<part>.npz, DEST/parts.json and DEST/stance.json.
Rotors are the printed RUNS["rotors"] wheelsets (not clearance envelopes); left units are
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
RUNS = dict(nose="sg01-nose/n2-final", nose_leg="sg01-nose/n2-final", main="sg01-main/run10", wing="sg01-wing/run9",
            stand="roof-stand-05", engines="engines-10", rotors="paired-06")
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


def rear_motion(root, fps=24):
    """Hand retraction of the rear gear on the stand, then deployment in reverse (README steps 5-6).
    Every moving part turns about one hinge line from its gear-down pose; a track is [(frame, deg)].
    Port parts mirror the starboard ones: point and axis mirrored in y, angle negated."""
    hinge = read(root/RUNS["main"]/"doors-BR.json")
    _, pivot, axis, _ = stations("B")
    wd = read(root/RUNS["wing"]/"door-WR.json")["hinge"]
    wpivot = read(root/RUNS["wing"]/"gates-WR.json")["pivot"]
    _, _, waxis, _ = stations("W")
    # Retract: body legs fold (21-70), body doors close (71-90), wing doors open (91-105),
    # wing legs fold (106-155), wing doors close (156-170), hold stowed (171-190).
    leg = [(1, 0.), (21, 0.), (70, -90.), (190, -90.)]
    rows = {
        "BR-leg": (pivot, axis, leg), **{f"BR{i}": (pivot, axis, leg) for i in (1, 2, 3)},
        "BR-door-inboard": (hinge["inboard"]["hinge"]["point"], hinge["inboard"]["hinge"]["axis"],
                            [(1, 0.), (71, 0.), (90, 90.), (190, 90.)]),
        "BR-door-outboard": (hinge["outboard"]["hinge"]["point"], hinge["outboard"]["hinge"]["axis"],
                             [(1, 0.), (71, 0.), (90, -90.), (190, -90.)]),
        "WR-door": (wd["point"], wd["axis"], [(1, 0.), (91, 0.), (105, wd["open_deg"]), (156, wd["open_deg"]), (170, 0.), (190, 0.)]),
        **{k: (wpivot, waxis, [(1, 0.), (106, 0.), (155, -90.), (190, -90.)]) for k in ("WR-leg", "WR1", "WR2")},
    }
    end = 190
    parts = {}
    for name, (p, a, track) in rows.items():
        full = track+[(2*end-f, d) for f, d in reversed(track[:-1])]
        p, a = np.asarray(p, float), np.asarray(a, float)/np.linalg.norm(a)
        parts[name] = dict(point=p.tolist(), axis=a.tolist(), track=full)
        parts[name[0]+"L"+name[2:]] = dict(point=(p*[1, -1, 1]).tolist(), axis=(a*[1, -1, 1]).tolist(),
                                           track=[(f, -d) for f, d in full])
    return dict(fps=fps, frames=[1, 2*end-1], retracted_at=end, parts=parts,
                hang_deg={"BR-door-inboard": [-5., 5.], "BL-door-inboard": [-5., 5.]},
                scope="Rear (body and wing) gear folded by hand on the stand; angles relative to the gear-down pose.")


def stand_motion_gate(root, pose_dir, run, control_run="roof-stand-04"):
    """Every rear-gear part, swept through its whole hand-retraction range in 1 deg steps (inboard doors
    including their free hang), keeps >= NECK_GAP from the stand at every peg-play offset."""
    mo = rear_motion(root)
    write(pose_dir/"motion.json", mo)
    offsets = [(dx, dy) for dx in (-PLAY, 0., PLAY) for dy in (-PLAY, 0., PLAY)]
    reach = NECK_GAP+np.hypot(PLAY, PLAY)+.01

    def sweep(stand_run):
        stands = {o: stand_at(root, stand_run, *o) for o in offsets}
        worst = {}
        for name, row in mo["parts"].items():
            m = array_mesh(pose_dir/"down"/f"{name}.npz")
            degs = [d for _, d in row["track"]]
            lo, hi = min(degs), max(degs)
            if name in mo["hang_deg"]:
                lo, hi = lo+mo["hang_deg"][name][0], hi+mo["hang_deg"][name][1]
            best = (np.inf, None, None)
            for d in np.linspace(lo, hi, int(np.ceil(hi-lo))+1):
                moved = about(m, row["point"], row["axis"], d)
                g0 = float(stands[(0., 0.)].min_gap(moved, 1.))
                gaps = [(g0, (0., 0.))] if g0 >= reach else [(float(stands[o].min_gap(moved, 1.)), o) for o in offsets]
                g, o = min(gaps)
                if g < best[0]:
                    best = (g, float(d), o)
            worst[name] = dict(gap_mm=best[0], deg=best[1], offset=best[2])
        return worst

    res, ctl = sweep(run), sweep(control_run)
    low = min(res.items(), key=lambda t: t[1]["gap_mm"])
    clow = min(ctl.items(), key=lambda t: t[1]["gap_mm"])
    ok, ctl_fails = low[1]["gap_mm"] >= NECK_GAP, clow[1]["gap_mm"] < NECK_GAP
    write(pose_dir/"stand-motion.json", dict(stand=run, required_mm=NECK_GAP, peg_play_mm=PLAY, search_mm=1., parts=res, worst=low,
                                             control=dict(stand=control_run, worst=clow, fails=ctl_fails), pass_=ok and ctl_fails))
    print("GATE rear gear moving on the stand", "PASS" if ok else "FAIL", low[0], round(low[1]["gap_mm"], 3), "mm at", low[1]["deg"], "deg",
          "| NEGATIVE CONTROL", "OK" if ctl_fails else "FAILED", control_run, clow[0], round(clow[1]["gap_mm"], 3), flush=True)
    if not (ok and ctl_fails):
        raise ValueError(("rear gear on the stand", low, clow))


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
    rec = read(root/RUNS["rotors"]/"axles.json")["layout"]
    out = {}
    for name, spec in rec.items():
        if "mesh" in spec:   # N2 nose pair is already in the aircraft frame
            out[name] = array_mesh(ref(*spec["mesh"])[0])
            continue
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
    n2 = not (n/"host.npz").exists()   # N2: bay carved in the body; forward doors closed with the gear down (photo C)
    drop = np.zeros(3)   # loaded leg minus hanging leg (pivot pin fit); the bay was gated on the hanging fold
    if n2:
        pj = read(n/"parts.json")
        J, B = (np.array(pj[k]) for k in ("J", "axle_installed"))
        drop = np.array(pj.get("leg_to_installed", np.eye(4)))[:3, 3]
    host, leg = None if n2 else array_mesh(n/"host.npz"), array_mesh(root/RUNS["nose_leg"]/"leg.npz")
    ds, dp = array_mesh(n/"door-stbd.npz"), array_mesh(n/"door-port.npz")
    ax, g = read(n/"door-axis.json"), read(n/"door-gates.json")
    P0, a, sgn = np.array(ax["P0"]), np.array(ax["a"]), g["open_sign"]
    nose_open = g.get("open_deg", N.DOOR_OPEN)
    n1 = n1_flat = wheels["N1"].translate(B)
    if n2:   # free-rolling pair: show the round tread down (the 0.10 print flat spans ~39 deg of roll)
        n1 = about(n1_flat, B, (0, 1, 0), 180.)
    aft = None
    if (n/"door-aft-axis.json").exists():   # N2 hand-hinged aft doors: open along the leg with the gear down
        xa = read(n/"door-aft-axis.json")
        aft = (array_mesh(n/"door-aft-stbd.npz"), array_mesh(n/"door-aft-port.npz"),
               np.array(xa["P0"]), np.array(xa["a"]), xa["open_sign"]*xa["open_deg"])
    for p in parts:
        if host is not None:
            put(p, "N-host", WHITE, host)
        down = p == "down" and not n2
        put(p, "N-leg", ALLOY, leg if p == "down" else about(leg.translate(tuple(-drop)), J-drop, (0, 1, 0), N.FOLD))
        put(p, "N1", CHARCOAL, n1 if p == "down" else about(n1.translate(tuple(-drop)), J-drop, (0, 1, 0), N.FOLD))
        put(p, "N-door-R", WHITE, about(ds, P0, a, sgn*nose_open) if down else ds)
        put(p, "N-door-L", WHITE, about(dp, P0*[1, -1, 1], a*[1, -1, 1], -sgn*nose_open) if down else dp)
        if aft:
            s_, p_, Q, q, ang = aft
            put(p, "N-door-aft-R", WHITE, about(s_, Q, q, ang) if p == "down" else s_)
            put(p, "N-door-aft-L", WHITE, about(p_, Q*[1, -1, 1], q*[1, -1, 1], -ang) if p == "down" else p_)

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
    if n1_flat is not n1:
        stance["N1_print_flat_down_gap_mm"] = float(((arr(n1_flat)[0]-p0)@nrm).min())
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
    stand_motion_gate(root, dst, RUNS["stand"])


if __name__ == "__main__":
    if sys.argv[1] == "relief":
        relief(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    elif sys.argv[1] == "motion":  # re-run only the rear-gear-on-stand gate on an existing pose
        stand_motion_gate(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), RUNS["stand"])
    else:
        pose(*(Path(a).resolve() for a in sys.argv[1:4]))
