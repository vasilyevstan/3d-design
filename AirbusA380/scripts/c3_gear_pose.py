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
# N3: BR/BL two-click captive beams (main_n3: beam + leg, the bracket and doors stay run10), the N3 wing skin
# (W01-W06, gear cutters re-applied; the WR/WL gear stays the published level run9 gear, A1-5) and the N3 engines.
RUNS = dict(nose="sg01-nose/n2-final", nose_leg="sg01-nose/n4-v7",   # N4 kit-11: N-2 v7 leg (piston + open torque link)
            main="sg01-main/run10", wing="sg01-wing/run9",
            stand="roof-stand-05", engines="n3/step6-c01/engines-n3c3", engines_pub="engines-10", rotors="paired-06",
            main_n3="n3/step2-br/v3", wing_skin="n3/step6-c01/run5/parts/Wing-R-3-n3.stl")
# N3-A6 fallback (shipped): the v3 BR leg head/bar keeps 1.313 mm3 in Fuselage-1 DOWN even after the A6 pocket, and
# that overlap reaches the uncut OML (wall >= 0.45 and fold >= 0.15 cannot both hold), so all four bogies ship level:
# BR/BL use the published run10 leg + level truck (no P1 change). C3_BR_V3=1 restores the v3 two-click beam for evidence runs.
import os as _os
if not _os.environ.get("C3_BR_V3"):
    RUNS["main_n3_v3"], RUNS["main_n3"] = RUNS.pop("main_n3"), None
POSE_PUB = "pose-11"   # the kit-09 pose (published stock for the carried WR fold value)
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
        **({"BR-beam": (pivot, axis, leg)} if RUNS.get("main_n3") else {}),   # N3: the beam folds with its leg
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

    def sweep(stand_run, state="down"):
        stands = {o: stand_at(root, stand_run, *o) for o in offsets}
        worst = {}
        for name, row in mo["parts"].items():
            if not (pose_dir/state/f"{name}.npz").exists():
                continue
            m = array_mesh(pose_dir/state/f"{name}.npz")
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
    to = sweep(run, "takeoff") if (pose_dir/"takeoff").exists() else {}   # N3 G4: body beams at take-off as well as level
    if to:
        lo_ = min(to.items(), key=lambda t: t[1]["gap_mm"])
        print("GATE rear gear moving on the stand, BR/BL beams at take-off", "PASS" if lo_[1]["gap_mm"] >= NECK_GAP else "FAIL", lo_[0],
              round(lo_[1]["gap_mm"], 3), "mm at", lo_[1]["deg"], "deg", flush=True)
        res.update({k+" | takeoff": v for k, v in to.items()})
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


# N3 BR/BL two-click beam (c3_gear_main BR_V v3, deposited gates in RUNS["main_n3"]): the beam and its three
# rotors pitch about N3_O (+phi = front axle low, profile (u, w) = (x-100, z-4.60)) and shift by the journal play d.
N3_O = np.array([100., 7.2377, 4.60])


def n3_state(root):
    """Deposited BR v3 poses (phi deg, d (u, w) mm): table (G2 under aircraft load, from the unclicked crest),
    level seated, take-off seated, and the take-off play envelope (G3)."""
    b = root/RUNS["main_n3"]
    g2, ck = read(b/"gates-dep.json")["G2"]["table_0.15N"]["from_crest"], read(b/"gates2d-dep.json")
    lv, to = ck["clicks"]["level"]["settle"], ck["clicks"]["takeoff"]["settle"]
    return dict(table=(float(g2[0]), list(g2[1])), level=(float(lv["seated"]), list(lv["seated_d"])),
                takeoff=(float(to["seated"]), list(to["seated_d"])), env=[float(e) for e in ck["G3"]["env"]])


def br_pitch(m, phi, d=(0., 0.)):
    return about(m, N3_O, (0., -1., 0.), phi).translate((d[0], 0., d[1]))


def n3_truck(root, wheels, phi, d):
    """BR beam + BR1-3 at pitch phi and play d (aircraft frame, gear down)."""
    b = root/RUNS["main_n3"]
    out = {"BR-beam": br_pitch(array_mesh(b/"parts/beam-BR.npz"), phi, d)}
    for i, c in enumerate(stations("B")[0], 1):
        out[f"BR{i}"] = br_pitch(wheels[f"BR{i}"].translate(c), phi, d)
    return out


def rest_facet(pts, cg):
    """Lower convex-hull facet of the tyre bottoms that carries the CG: (normal, point, gaps) or None."""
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
                q = cg-((cg-pts[i])@nrm)*nrm
                bary = np.linalg.lstsq(np.c_[tri[1]-tri[0], tri[2]-tri[0]], q-tri[0], rcond=None)[0]
                if bary.min() >= -1e-9 and bary.sum() <= 1+1e-9:
                    best = (nrm, pts[i], gaps)
    return best


def n3_fold(root, pose_dir):
    """N3 G5 continuous fold sweeps (A1 G5 / A1-4), written to pose_dir/fold-n3.json.
    BR: N3 leg + beam + BR1-3 at the deposited level seat, +-0.5 deg index, and the deposited radial play (0.201) in
    8 directions, folded -90 about the frozen trunnion against the body hull + BR bracket + WR rotors down (the
    published fold_BR_first stock); control: fold sense reversed (+90). WR/WL: the published fixed level truck
    against the N3 wing stock (fuselage + N3 Wing-R-3 + BR stowed + WR well door open -70); control: WR bogie
    stowed at +5 deg (C04)."""
    import time
    import c3_gear_wing as GW
    from c3_axles import fold
    from c3_detail import box, union
    t0 = time.time()
    import shapely as sh_
    import c3_gear_main as GM
    wheels = rotors(root)
    _, P, A, _ = stations("B")
    roi = box((80, -13, -1), (122, 13, 24))
    hull = union([array_mesh(pose_dir/"air"/f"Fuselage-{k}.npz") ^ roi for k in (1, 2, 3, 4)])
    fixed = union([hull, array_mesh(pose_dir/"down/BR-bracket.npz"), array_mesh(pose_dir/"down/WR1.npz"), array_mesh(pose_dir/"down/WR2.npz")])
    # The frozen trunnion hub (pin in its bore, detent arm in the collar: published pin_bore_gap 0.150 and
    # fold_arm_vs_bracket 0.180, unchanged in N3) is excluded as in the published fold_BR_first (U["rigid"]):
    # the hub cylinder R1.15 (arm tip R1.10) over its axial range -4.05..-0.95 about the fold axis.
    # The fold detent tooth (published detent_leg, axial -2.60..-1.00, r 1.30-1.45) is the intended contact with the
    # bracket collar (published tooth_collar_overlap, not in fold_BR_first's moving set): excluded to R1.50 over it.
    hub = (GM.slab(sh_.Point(0, 0).buffer(1.15, 64), -4.05, -.95, P, GM.frame(A))
           + GM.slab(sh_.Point(0, 0).buffer(1.50, 64), -2.65, -.95, P, GM.frame(A)))
    pub = array_mesh(root/RUNS["main"]/"parts/leg-BR.npz") - hub
    cal = fold(union([pub]+[wheels[f"BR{i}"].translate(x) for i, x in zip((1, 2, 3), stations("B")[0])]), fixed, P, A, -90.)
    print("CALIBRATION published BR leg (same hub exclusion) + rotors vs the same stock: lower %.3f at %.1f deg" % (cal["lower_mm"], cal["witness_deg"]), flush=True)
    fixedL = mirror(union([hull, array_mesh(pose_dir/"down/BL-bracket.npz"), array_mesh(pose_dir/"down/WL1.npz"), array_mesh(pose_dir/"down/WL2.npz")]))
    if not RUNS.get("main_n3"):
        # N3-A6 fallback: BR/BL ship the published run10 leg + level truck; BR and the y-mirrored BL sweep against the
        # N3 stock (same hub exclusion as the published fold_BR_first); control: fold sense reversed (+90).
        mov = union([pub]+[wheels[f"BR{i}"].translate(x) for i, x in zip((1, 2, 3), stations("B")[0])])
        rows = []
        for side, fx in (("BR", fixed), ("BL", fixedL)):
            f = fold(mov, fx, P, A, -90.)
            rows.append(dict(side=side, sense=-90., lower_mm=float(f["lower_mm"]), sample_mm=float(f["sample_mm"]), witness_deg=float(f["witness_deg"])))
        f = fold(mov, fixed, P, A, +90.)
        neg = dict(side="BR", sense=90., lower_mm=float(f["lower_mm"]), sample_mm=float(f["sample_mm"]), witness_deg=float(f["witness_deg"]))
        w, wl = min(rows, key=lambda r: r["lower_mm"]), rows[1]
        ok, nok, phi0, d0, play = w["lower_mm"] >= .15, neg["lower_mm"] < .15, None, None, None
        print("GATE N3-A6 fallback BR/BL fold sweep (published level leg + truck, N3 stock): BR lower %.3f at %.1f deg, BL lower %.3f at %.1f deg (>= 0.15) %s"
              " | NEGATIVE CONTROL fold sense +90: lower %.3f %s [%.0f s]" % (rows[0]["lower_mm"], rows[0]["witness_deg"], wl["lower_mm"], wl["witness_deg"],
                                                                           "PASS" if ok else "FAIL", neg["lower_mm"], "OK" if nok else "FAILED", time.time()-t0), flush=True)
    else:
        S = n3_state(root)
        leg = array_mesh(root/RUNS["main_n3"]/"parts/leg-BR.npz") - hub
        phi0, d0 = S["level"]
        play = float(read(root/RUNS["main_n3"]/"gates-dep.json")["G1"]["radial_play"])
        rows = []
        def br(phi, d, sense=-90., fx=None, side="BR"):
            t = n3_truck(root, wheels, phi, d)
            f = fold(union([leg]+list(t.values())), fixed if fx is None else fx, P, A, sense)
            r = dict(side=side, phi=float(phi), d=[float(d[0]), float(d[1])], sense=sense, lower_mm=float(f["lower_mm"]), sample_mm=float(f["sample_mm"]),
                     witness_deg=float(f["witness_deg"]))
            rows.append(r)
            return r
        for s_ in (0., -.5, .5):
            br(phi0+s_, d0)
        for t_ in np.arange(0., 360., 45.):
            for s_ in (-.5, .5):
                br(phi0+s_, (play*np.cos(np.deg2rad(t_)), play*np.sin(np.deg2rad(t_))))
        neg = br(phi0, d0, +90.)
        # N3-A6: BL is the y-mirror of BR (leg, beam, rotors and trunnion); its sweep is the BR moving set against the
        # y-mirrored BL-side stock (hull + BL-bracket + WL1/WL2 down), the same 17 seats.
        for s_ in (0., -.5, .5):
            br(phi0+s_, d0, fx=fixedL, side="BL")
        for t_ in np.arange(0., 360., 45.):
            for s_ in (-.5, .5):
                br(phi0+s_, (play*np.cos(np.deg2rad(t_)), play*np.sin(np.deg2rad(t_))), fx=fixedL, side="BL")
        wl = min([r for r in rows if r["side"] == "BL"], key=lambda r: r["lower_mm"])
        print("GATE N3-A6 BL fold sweep (mirrored stock, 17 seats): worst lower %.3f at phi %.2f d %s witness %.1f deg (>= 0.15) %s" % (
            wl["lower_mm"], wl["phi"], np.round(wl["d"], 3).tolist(), wl["witness_deg"], "PASS" if wl["lower_mm"] >= .15 else "FAIL"), flush=True)
        gate = [r for r in rows if r["sense"] < 0]
        w = min(gate, key=lambda r: r["lower_mm"])
        ok, nok = w["lower_mm"] >= .15, neg["lower_mm"] < .15
        print("GATE N3 G5 BR+BL fold sweep (level seat %.3f deg d %s, +-0.5 index, play %.3f x 8 dirs; %d sweeps): worst lower %.3f at phi %.2f d %s (>= 0.15) %s"
              " | NEGATIVE CONTROL fold sense +90: lower %.3f %s [%.0f s]" % (phi0, np.round(d0, 3).tolist(), play, len(gate), w["lower_mm"], w["phi"],
                                                                           np.round(w["d"], 3).tolist(), "PASS" if ok else "FAIL", neg["lower_mm"], "OK" if nok else "FAILED", time.time()-t0), flush=True)
    # WR/WL: published fixed truck against the N3 wing stock.
    wroi = box((84., 8., -1.), (101., 26., 15.))
    h = read(root/RUNS["wing"]/"door-WR.json")["hinge"]
    wstock = lambda pd: union([array_mesh(pd/"air"/f"{n}.npz") ^ wroi for n in ("Fuselage-1", "Fuselage-2", "Fuselage-3", "Fuselage-4", "Wing-R-3")]
                              + [array_mesh(pd/"stowed"/f"{n}.npz") ^ wroi for n in ("BR-leg", "BR-beam", "BR1", "BR2", "BR3") if (pd/"stowed"/f"{n}.npz").exists()]
                              + [about(array_mesh(pd/"down/WR-door.npz"), h["point"], h["axis"], h["open_deg"])])
    wfixed = wstock(pose_dir)
    WP, WA = np.array(read(root/RUNS["wing"]/"gates-WR.json")["pivot"]), np.array([1., 0., 0.])
    # Published legcore (c3_gear_wing gates): the leg without its pins, bumps and stop pad; the hub journal that
    # turns in the wing (line contact R1.844 about the pivot at every angle, identical on the kit-09 wing) is
    # excluded over its x range as the BR trunnion hub is: the leg hub spans x 90.878-92.50, so R1.95 over x 90.80-93.50
    # (the first cut started at 91.20 and left the 90.88-91.20 journal flank in: 0.000 at -10.47 on kit-09 and kit-10 alike).
    pw = root/RUNS["wing"]/"parts"
    whub = md.Manifold.cylinder(2.7, 1.95, 1.95, 96).rotate((0, 90, 0)).translate((90.8, WP[1], WP[2]))
    wleg = array_mesh(pose_dir/"down/WR-leg.npz") - array_mesh(pw/"pins-WR.npz") - array_mesh(pw/"bumps-WR.npz") - array_mesh(pw/"pad-WR.npz") - whub
    clip = box((86., 14., -1.), (99., 20., 3.95))
    bog = union([wleg ^ clip, array_mesh(pose_dir/"down/WR1.npz"), array_mesh(pose_dir/"down/WR2.npz")])
    wr = fold(union([wleg - clip, bog]), wfixed, WP, WA, -90.)
    wneg = fold(union([wleg - clip, GW.wr_pitch(bog, 5.)]), wfixed, WP, WA, -90.)
    # WR/WL are the published gear (A1-5): the same sweep against the kit-09 stock (pose-11) is the published value.
    # Conductor ruling (step 5): an identical value is carried as published and cited (run9 GATE fold WR 0.158 on its
    # wing host); the gate is no regression vs kit-09 (<= 0.005), and >= 0.15 where the published value had it.
    wpub = fold(union([wleg - clip, bog]), wstock(root/POSE_PUB), WP, WA, -90.)
    wok = wr["lower_mm"] >= min(.15, wpub["lower_mm"]-.005)
    wnok = wneg["lower_mm"] < min(.15, wpub["lower_mm"]-.005)
    print("GATE N3 G5 WR fold sweep (published fixed level truck vs N3 wing stock): lower %.3f (sample %.3f at %.1f deg); same sweep vs kit-09 %s"
          " stock %.3f at %.1f deg (published, carried; run9 GATE fold WR 0.158 on its host); >= min(0.15, kit-09 - 0.005) %s"
          " | NEGATIVE CONTROL WR bogie at +5 deg: lower %.3f %s [%.0f s]" % (wr["lower_mm"], wr["sample_mm"], wr["witness_deg"], POSE_PUB, wpub["lower_mm"],
                                                                         wpub["witness_deg"], "PASS" if wok else "FAIL", wneg["lower_mm"], "OK" if wnok else "FAILED", time.time()-t0), flush=True)
    write(pose_dir/"fold-n3.json", dict(BR=dict(rows=rows, worst=w, worst_BL=wl, NEG_fold_plus90=neg, ok=ok, neg_fails=nok, level=[phi0, d0], radial_play=play,
                                                calibration_published_leg=cal, hub_excluded="R1.15 x -4.05..-0.95 + fold detent tooth R1.50 x -2.65..-0.95 about the frozen fold axis",
                                                fixed="body hull x80-122 + BR-bracket + WR1/WR2 down (published fold_BR_first stock)"),
                                        WR=dict(fold=wr, kit09_published=wpub, NEG_plus5=wneg, ok=wok, neg_fails=wnok,
                                                fixed="Fuselage-1..4 + N3 Wing-R-3 + BR stowed (leg, beam, rotors) + WR door open, ROI x84-101 y8-26"),
                                        pass_=bool(ok and nok and wok and wnok)))
    if not (ok and nok and wok and wnok):
        raise ValueError(("N3 fold sweeps", w, neg, wr, wneg))


def n3_a6_controls(root, pose_dir, body_n, pocket):
    """N3-A6 controls on the BR/BL fold (level seat): pocket deleted (the fair-08n Fuselage-1) must fail on BR with the
    1.75 mm3 DOWN overlap; the BL pocket omitted (fair-08n Fuselage-1 minus the BR pocket only) must fail on BL."""
    import c3_gear_main as GM
    from c3_axles import fold
    from c3_detail import box, union
    import shapely as sh_
    S = n3_state(root)
    wheels = rotors(root)
    _, P, A, _ = stations("B")
    roi = box((80, -13, -1), (122, 13, 24))
    rec = read(body_n/"one-piece.json")
    F0 = array_mesh(ref(*rec["slots"]["1"]["mesh"])[0])
    rest = [array_mesh(pose_dir/"air"/f"Fuselage-{k}.npz") ^ roi for k in (2, 3, 4)]
    hub = (GM.slab(sh_.Point(0, 0).buffer(1.15, 64), -4.05, -.95, P, GM.frame(A))
           + GM.slab(sh_.Point(0, 0).buffer(1.50, 64), -2.65, -.95, P, GM.frame(A)))
    leg = array_mesh(root/RUNS["main_n3"]/"parts/leg-BR.npz") - hub
    phi0, d0 = S["level"]
    mv = union([leg]+list(n3_truck(root, wheels, phi0, d0).values()))
    br = lambda F: union([union([F ^ roi]+rest), array_mesh(pose_dir/"down/BR-bracket.npz"), array_mesh(pose_dir/"down/WR1.npz"), array_mesh(pose_dir/"down/WR2.npz")])
    bl = lambda F: mirror(union([union([F ^ roi]+rest), array_mesh(pose_dir/"down/BL-bracket.npz"), array_mesh(pose_dir/"down/WL1.npz"), array_mesh(pose_dir/"down/WL2.npz")]))
    out = {}
    fx = br(F0)
    out["pocket_deleted_BR"] = dict(fold(mv, fx, P, A, -90.), down_overlap_mm3=float((leg ^ fx).volume()))
    Fbr = F0 - array_mesh(pocket)
    fx = bl(Fbr)
    out["BL_pocket_omitted"] = dict(fold(mv, fx, P, A, -90.), down_overlap_mm3=float((leg ^ fx).volume()))
    for k, r in out.items():
        r["fails"] = bool(r["lower_mm"] < .15)
        print("A6 NEGATIVE CONTROL %s: fold lower %.3f at %.1f deg, DOWN overlap %.3f mm3 -> %s" % (
            k, r["lower_mm"], r["witness_deg"], r["down_overlap_mm3"], "NEGATIVE CONTROL OK" if r["fails"] else "NEGATIVE CONTROL FAILED"), flush=True)
    write(pose_dir/"a6-fold-controls.json", out)
    return out


def n3_g4(root, dst, parts, wheels, S):
    """N3 G4 (ruling 1.2, A1-3): on the stand with BR/BL clicked to take-off (deposited seated pose and both ends of
    the G3 play envelope) and every other posed part, everything >= 0.15 from the stand over the +-0.174 peg play.
    Control (A1-3): from the worst peg offset, shift the stand further along the measured closest witness line by
    the smallest amount that brings that witness to <= 0.05; the same gate must then report < 0.15."""
    offs = [(dx, dy) for dx in (-PLAY, 0., PLAY) for dy in (-PLAY, 0., PLAY)]
    stands = {o: stand_at(root, RUNS["stand"], *o) for o in offs}
    sets = {"takeoff_seated": parts["takeoff"]}
    for tag, phi in (("env_lo", S["env"][0]), ("env_hi", S["env"][1])):
        sets[tag] = {}
        for hand in "RL":
            f = (lambda m: m) if hand == "R" else mirror
            for k, m in n3_truck(root, wheels, phi, S["takeoff"][1]).items():
                sets[tag][f"B{hand}{k[2:]}"] = (None, f(m))
    to_names = set(parts["takeoff"])
    sets["down_rest"] = {k: v for k, v in parts["down"].items() if k not in to_names}
    rows = {}
    for tag, items in sets.items():
        for nm, (_, m) in items.items():
            g, o = min((float(stands[o].min_gap(m, 5.)), o) for o in offs)   # search 5: report the real take-off gaps
            rows[f"{tag} | {nm}"] = dict(gap_mm=g, offset=list(o))
    worst = min(rows.items(), key=lambda t: t[1]["gap_mm"])
    wto = min(((k, v) for k, v in rows.items() if not k.startswith("down_rest")), key=lambda t: t[1]["gap_mm"])
    ok = worst[1]["gap_mm"] >= NECK_GAP
    # A1-3 control on the swept truck's closest witness.
    tag, nm = wto[0].split(" | ")
    m = sets[tag][nm][1]
    o = tuple(wto[1]["offset"])
    st = stands[o]
    sv, sf = arr(st)
    mv = arr(m)[0]
    lo, hi = np.array(st.bounding_box()).reshape(2, 3)
    near = mv[np.all((mv > lo-1.5) & (mv < hi+1.5), axis=1)]
    tm = trimesh.Trimesh(sv, sf, process=False)
    q, dist, _ = trimesh.proximity.closest_point(tm, near)
    i = int(np.argmin(dist))
    u = (near[i]-q[i])/np.linalg.norm(near[i]-q[i])
    shift, g = 0., wto[1]["gap_mm"]
    for _ in range(8):
        shift += g-.05+.002
        g = float(st.translate(tuple(u*shift)).min_gap(m, 5.))
        if g <= .05:
            break
    cfail = g < NECK_GAP
    out = dict(rows=rows, worst=dict(part=worst[0], **worst[1]), worst_takeoff_truck=dict(part=wto[0], **wto[1]), required_mm=NECK_GAP, peg_play_mm=PLAY,
               poses=dict(takeoff_seated=S["takeoff"], envelope=S["env"]), pass_=bool(ok),
               control=dict(part=wto[0], peg_offset=list(o), witness_part_point=near[i].tolist(), witness_stand_point=q[i].tolist(),
                            direction=u.tolist(), extra_shift_mm=float(shift), transform=np.r_[np.array(o+(0.,))+0., u*shift].tolist(),
                            gate_reports_mm=g, fails=bool(cfail)))
    write(dst/"stand-takeoff.json", out)
    print("GATE N3 G4 stand, BR/BL at take-off (seated %.2f deg, envelope %.2f..%.2f) + all other parts, peg play +-%.3f: worst %s %.3f mm (>= 0.15) %s;"
          " take-off truck worst %s %.3f | NEGATIVE CONTROL A1-3 stand shifted %.3f mm further along the witness line %s: gate reports %.3f %s"
          % (S["takeoff"][0], *S["env"], PLAY, worst[0], worst[1]["gap_mm"], "PASS" if ok else "FAIL", wto[0], wto[1]["gap_mm"], shift,
             np.round(u, 3).tolist(), g, "OK" if cfail else "FAILED"), flush=True)
    if not (ok and cfail):
        raise ValueError(("N3 G4 stand at take-off", worst, out["control"]))
    return out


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
    n3s = n3_state(root) if RUNS.get("main_n3") else None
    if n3s:   # N3: the two-click beam on the v3 leg; gear down = the deposited table pose (level click under load)
        br["leg"] = array_mesh(root/RUNS["main_n3"]/"parts/leg-BR.npz")
        truck = n3_truck(root, wheels, *n3s["table"])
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
            if n3s:
                put(p, f"B{hand}-beam", ALLOY, f(fold(truck["BR-beam"])))
            for i, c in enumerate(centres, 1):
                put(p, f"B{hand}{i}", CHARCOAL, f(fold(truck[f"BR{i}"] if n3s else wheels[f"BR{i}"].translate(c))))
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

    if n3s:   # N3: BR/BL beams + rotors clicked to take-off (deposited seated pose), shown on the stand
        parts["takeoff"] = {}
        for hand in "RL":
            f = (lambda m: m) if hand == "R" else mirror
            for k, m in n3_truck(root, wheels, *n3s["takeoff"]).items():
                put("takeoff", f"B{hand}{k[2:]}", ALLOY if k.endswith("beam") else CHARCOAL, f(m))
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
        if name.startswith("GP7270-") and RUNS.get("engines_pub") and \
                (root/RUNS["engines"]/name).read_bytes() != (root/RUNS["engines_pub"]/name).read_bytes():
            src = root/RUNS["engines"]/name   # N3 pylon neck (P3), changed against the published engines
        air[name[:-4]] = stl_solid(src).translate(-np.asarray(layout[group]["offset"])).rotate(-np.asarray(layout[group]["rotation"]))
    wing = stl_solid(root/RUNS["wing_skin"] if RUNS.get("wing_skin") else w/"parts/Wing-R-3-sg01.stl").translate(-np.asarray(layout["Wing-R"]["offset"])).rotate(-np.asarray(layout["Wing-R"]["rotation"]))
    air["Wing-R-3"], air["Wing-L-3"] = wing, mirror(wing)
    (dst/"air").mkdir()
    airrows = {}
    for nm, m in air.items():
        save_mesh(dst/"air"/f"{nm}.npz", m)
        airrows[nm] = {"slot": int(nm.rsplit("-", 1)[1]), "air": str(dst/"air"/f"{nm}.npz")}
    write(dst/"parts.json", dict(parts=rows, air=airrows, scope="SG01 gear posed for inspection; aircraft coordinates."))
    if n3s:   # the scene's BR/BL click animation reads the two deposited poses and the pitch axis
        write(dst/"n3-state.json", dict(n3s, axis_point=N3_O.tolist(), axis_direction=[0., -1., 0.], source=ref(root/RUNS["main_n3"]/"gates2d-dep.json")))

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
    best = rest_facet(pts, cg)   # rests on the lower-hull facet that carries the CG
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
    if n3s:
        # N3 G2 (ruling 1.2 + A4): BR/BL in the level click under load -> all 11 tyre bottoms within 0.05 of the
        # resting plane. Control: BR/BL seat +0.5 deg (same play) must fail.
        def bottoms(trk):
            q = dict(low)
            for hand in "RL":
                f = (lambda m: m) if hand == "R" else mirror
                for i in (1, 2, 3):
                    v = arr(f(trk[f"BR{i}"]))[0]
                    q[f"B{hand}{i}"] = v[np.argmin(v[:, 2])]
            return np.array([q[k] for k in names])
        g2 = float(gaps.max())
        phi_t, d_t = n3s["table"]
        cb = rest_facet(bottoms(n3_truck(root, wheels, phi_t+.5, d_t)), cg)
        g2c = np.inf if cb is None else float(cb[2].max())
        stance["N3_G2"] = dict(table_pose=dict(phi_deg=phi_t, d_uw=d_t), max_gap_mm=g2, pass_=bool(g2 <= .05),
                               NEG_seat_plus_0p5=dict(max_gap_mm=g2c, fails=bool(g2c > .05)))
        print("GATE N3 G2 table stance (BR/BL level click under load, deposited %.3f deg d %s): 11 tyre bottoms within %.4f of the resting plane (<= 0.05) %s"
              " | NEGATIVE CONTROL BR/BL seat +0.5 deg: %.4f %s" % (phi_t, np.round(d_t, 4).tolist(), g2, "PASS" if g2 <= .05 else "FAIL", g2c,
                                                                   "OK" if g2c > .05 else "FAILED"), flush=True)
    write(dst/"stance.json", stance)
    if n3s and not (stance["N3_G2"]["pass_"] and stance["N3_G2"]["NEG_seat_plus_0p5"]["fails"]):
        raise ValueError(("N3 G2 stance", stance["N3_G2"]))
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
    if n3s:
        n3_g4(root, dst, parts, wheels, n3s)
    stand_motion_gate(root, dst, RUNS["stand"])


if __name__ == "__main__":
    if sys.argv[1] == "relief":
        relief(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    elif sys.argv[1] == "n3-a6-ctl":  # N3-A6 fold controls: ROOT POSE BODY_N POCKET
        n3_a6_controls(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), Path(sys.argv[4]).resolve(), Path(sys.argv[5]).resolve())
    elif sys.argv[1] == "n3-fold":  # N3 G5 fold sweeps on an existing pose
        n3_fold(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    elif sys.argv[1] == "motion":  # re-run only the rear-gear-on-stand gate on an existing pose
        stand_motion_gate(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), RUNS["stand"])
    else:
        pose(*(Path(a).resolve() for a in sys.argv[1:4]))
