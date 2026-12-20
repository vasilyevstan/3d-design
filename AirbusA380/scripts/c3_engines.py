"""GP7270 print backing (lead ruling R2): the frozen engine parts with two hidden additions.

    c3_engines.py SOURCE_DIR DEST

The engines print inlet-down. The core-cowl ring (alloy, slot 3) used to start 4.8 mm above the
fan disc (charcoal, slot 2), and the spinner tip started in the open inlet, so both deposited
in air. Slot 1 (white, already on those layers) gains a tube at the core-cowl radius, from inside the fan top up under the
ring; the real core splitter sits just behind the fan. The fan and ring trim the tube, so colours
do not overlap. The spinner tip ends in a flat on a white (slot 1) snip-off pin from the bed.
"""
import json
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh

ENGINES = ("InL", "OutL", "InR", "OutR")
# Ruling R2 with its fallback 1: a Ø0.5/0.3 pin deposits only on some layers and a charcoal pin adds
# 26 colour changes, so the spinner tip ends in a Ø0.6 flat on a Ø0.8 white (nacelle slot, present on
# every layer below the tip) snip-off pin.
WALL, PIN_D, FLAT_D, TUBE_TOP = .50, .80, .60, 9.0


def load(path):
    t = trimesh.load(path)
    return md.Manifold(md.Mesh64(t.vertices.astype(float), t.faces.astype(np.uint64)))


def save(m, path):
    mesh = m.to_mesh64()
    trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts)).export(path)


def core_ring(alloy, z=9.0):
    """The central core-cowl ring of the alloy part at height z: centre and outer radius."""
    rings = [c for c in alloy.slice(z).decompose() if c.area() > 1.]
    x, y, X, Y = min(rings, key=lambda c: c.area()).bounds()
    return np.array([(x+X)/2, (y+Y)/2]), (X-x+Y-y)/4


def build(src, dst):
    dst.mkdir(parents=True, exist_ok=False)
    report = {}
    for name in ENGINES:
        f = {s: src/f"GP7270-{name}-{s}.stl" for s in (1, 2, 3)}
        white, fan, alloy = (load(f[s]) for s in (1, 2, 3))
        c, r = core_ring(alloy)
        fan_top = fan.bounding_box()[5]
        # White like the nacelle (present on these layers, so no extra colour changes); it is hidden
        # behind the fan and ends under the alloy ring's first deposited layer.
        tube = (md.Manifold.cylinder(TUBE_TOP-(fan_top-.20), r, r, 96) - md.Manifold.cylinder(TUBE_TOP, r-WALL, r-WALL, 96).translate((0, 0, -.5))
                ).translate((c[0], c[1], fan_top-.20)) - fan - alloy
        # Spinner tip: the lowest fan vertex inside the core radius; flatten it where it reaches FLAT_D.
        v = np.asarray(fan.to_mesh64().vert_properties)[:, :3]
        tip = v[np.argmin(np.where(np.linalg.norm(v[:, :2]-c, axis=1) < r, v[:, 2], np.inf))]
        flat = next(z for z in np.arange(tip[2], tip[2]+1., .01) if fan.slice(z).area() >= np.pi*FLAT_D**2/4)
        flat = round(float(flat), 3)
        pin = md.Manifold.cylinder(flat, PIN_D/2, PIN_D/2, 48).translate((tip[0], tip[1], 0))
        new_fan = fan.trim_by_plane((0, 0, 1), flat)
        new_alloy, new_white = alloy, white + pin + tube
        clash = dict(tube_vs_white=(tube ^ white).volume(), tube_vs_fan=(tube ^ fan).volume(), tube_vs_alloy=(tube ^ alloy).volume(),
                     pin_vs_white=(pin ^ white).volume(), pin_vs_fan=(pin ^ new_fan).volume(), pin_vs_alloy=(pin ^ alloy).volume())
        bodies = dict(alloy=len(new_alloy.decompose()), fan=len(new_fan.decompose()), white=len(new_white.decompose()))
        if (max(clash.values()) > 1e-6 or bodies["fan"] != 1 or bodies["white"] != len(white.decompose())+2):
            raise ValueError((name, clash, bodies))
        save(new_white, dst/f[1].name)
        save(new_fan, dst/f[2].name)
        save(new_alloy, dst/f[3].name)
        report[name] = dict(core_centre=c.round(4).tolist(), core_radius=round(r, 4), fan_top=fan_top,
                            tube=dict(slot=1, z=[fan_top-.20, TUBE_TOP], wall=WALL), tube_mm3=round(tube.volume(), 4), tip=tip.round(4).tolist(),
                            spinner_flat=dict(z=flat, d=FLAT_D, removed_mm3=round(fan.volume()-new_fan.volume(), 5)),
                            pin=dict(d=PIN_D, slot=1, z=[0., flat], contact_mm2=round(new_fan.slice(flat+.001).area(), 4)),
                            clash_mm3=clash, bodies=bodies)
        print(name, "core r", round(r, 3), "fan top", round(fan_top, 3), "tip", tip.round(3).tolist(), "flat", flat,
              "tube", round(tube.volume(), 3), "mm3", bodies, flush=True)
    (dst/"engines.json").write_text(json.dumps(dict(source=str(src), report=report), indent=1))


# ---------------------------------------------------------------- N3 P3: outboard pylon neck (lead ruling N3 §2 P3)
# The N3 wing (c3_gear_wing.WingN3) raises Z_bot at the outboard pylon by the W01 dihedral. The
# pylon above the nacelle top (Za = white top + 0.10) is stretched up: Z' = Z + dZ r(X) s(Z), with
# smoothsteps r over the neck from the pylon LE at Za (X0) to the published wing LE (X1) and s over
# [Za, Zb], Zb = the published wing's lower OML at the junction - 0.05. Everything above Zb at
# X >= X1 (crown and key in the wing) moves rigidly by dZ; nothing at Z <= Za moves, so the engine
# axis, nacelle, fan, core and lip are unchanged. A horizontal cut plus a prism would leave a dZ
# step in the pylon's upper leading edge (an 80-90 deg overhang inlet-down); the ramp keeps the LE a
# sloped line. Sockets in the wing are re-cut by c3_gear_wing (n3-wing-sockets) as airframe_joins.
FILES = Path("/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files")
OLD_SLICE = FILES/"A380-c2-build/run2g-topology1/slice/airframe"
P3_MOVE_MIN, P3_REFINE, NECK_ZA, NECK_ZB = .05, .08, .10, .05
P3_OVH_TOL = .01            # mm2 of added > 45 deg facets: below one bead footprint (0.42 x 0.12 = 0.05); the slice decides


def eng_T(name):
    """3x4 aircraft <- engine STL (bed) frame; engines print inlet-down, rotation [0, -90, 0]."""
    g = json.loads((OLD_SLICE/"layout.json").read_text())["groups"]["GP7270-"+name]
    if g["rotation"] != [0, -90, 0]:
        raise ValueError(("engine rotation", name, g["rotation"]))
    off = g["offset"]
    return np.array([[0., 0, 1, -off[2]], [0, 1, 0, -off[1]], [-1, 0, 0, off[0]]])


def inv3(T):
    Ri = T[:, :3].T
    return np.c_[Ri, -Ri @ T[:, 3]]


def smooth(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3-2*t)


def mesh_arrays(m):
    g = m.to_mesh64()
    return np.asarray(g.vert_properties)[:, :3].copy(), np.asarray(g.tri_verts).copy()


def wing_lines(P, xs):
    """(lowest, highest) Z of an aircraft (X, Z) wing section P on vertical lines at xs."""
    import c3_gear_wing as W
    out = []
    for x in xs:
        s = W.w_vline(P, x)
        out.append((min(min(t) for t in s), max(max(t) for t in s)) if s else (np.nan, np.nan))
    return np.array(out)


def junction(P, pub_air, oml_air, step=.05, side=.30, bb=None):
    """columns (x, y) over a pylon P (aircraft frame, above Za) with both wings: pylon top, published lower
    OML (linear across its socket from lines `side` beside the pylon), N3 lower OML (unsocketed).
    bb: a common column grid box (two pylons compared column by column)."""
    import c3_gear_wing as W
    low = lambda S, x: min((min(t) for t in W.w_vline(S, x)), default=np.nan)
    b = P.bounding_box() if bb is None else bb
    ylo, yhi = b[1]-side, b[4]+side
    A0, A1 = W.w_secy(pub_air, ylo), W.w_secy(pub_air, yhi)
    rows = []
    for y in np.arange(b[1]+.02, b[4]-.01, step):
        f = (y-ylo)/(yhi-ylo)
        Sp, So = W.w_secy(P, y), W.w_secy(oml_air, y)
        for x in np.arange(b[0]+.02, b[3], step):
            t = [max(q) for q in W.w_vline(Sp, x)]
            a0, a1, on = low(A0, x), low(A1, x), low(So, x)
            if t and not np.isnan(a0+a1+on):
                rows.append((x, y, max(t), (1-f)*a0+f*a1, on))
    return np.array(rows)


def neck_params(white, alloy, pub_bed, sgn):
    """Za, Zb, X0, X1 and the junction Y lines of one pylon, aircraft frame (white, alloy in aircraft)."""
    import c3_gear_wing as W
    za = white.bounding_box()[5]+NECK_ZA
    up = alloy.trim_by_plane((0, 0, 1), za)
    b = up.bounding_box()
    x0 = alloy.slice(za).bounds()[0]
    ylo, yhi = sorted((abs(b[1]), abs(b[4])))
    yc = (ylo+yhi)/2
    x1 = W.w_sec(pub_bed, yc).bounds[0]                     # published wing LE at the pylon
    xs = np.arange(x1, b[3]+1e-9, .05)
    # published lower OML beside the socket (sockets are pylon + 0.18 wide)
    oml = np.nanmean([wing_lines(W.w_sec(pub_bed, y), xs)[:, 0] for y in (ylo-.30, yhi+.30)], axis=0)
    zb = float(np.nanmin(oml))-NECK_ZB
    if not zb > za+.10:
        raise ValueError(("neck band", za, zb))
    return dict(za=float(za), zb=zb, x0=float(x0), x1=float(x1), y=[sgn*ylo, sgn*yhi], yc=sgn*yc, oml_min=zb+NECK_ZB,
                top=float(b[5]))


def neck_stretch(alloy, dz, p, x1=None):
    """the warp on the alloy part (aircraft frame); x1 overrides the ramp end (control: a step)."""
    # overlap the pieces by 0.02 inside the identity zone (Z < Za): no coincident cut faces in the union
    up, lo = alloy.trim_by_plane((0, 0, 1), p["za"]-.04), alloy.trim_by_plane((0, 0, -1), -(p["za"]-.02))
    up = up.refine_to_length(P3_REFINE)
    V, F = mesh_arrays(up)
    X1 = p["x1"] if x1 is None else x1
    V[:, 2] += dz*smooth((V[:, 0]-p["x0"])/(X1-p["x0"]))*smooth((V[:, 2]-p["za"])/(p["zb"]-p["za"]))
    w = md.Manifold(md.Mesh64(np.ascontiguousarray(V), np.ascontiguousarray(F, dtype=np.uint64)))
    if w.status() != md.Error.NoError:
        raise ValueError(("neck warp", w.status()))
    # the union leaves zero-volume sheets on the split plane: drop them (no material)
    return md.Manifold.compose([c for c in (lo+w).decompose() if c.volume() > 1e-6])


def same_below(a, b, z):
    """max distance between the vertices of a and b below aircraft Z = z, both ways (0 = unchanged)."""
    from scipy.spatial import cKDTree
    va, vb = mesh_arrays(a)[0], mesh_arrays(b)[0]
    va, vb = va[va[:, 2] < z], vb[vb[:, 2] < z]
    return float(max(cKDTree(va).query(vb)[0].max(), cKDTree(vb).query(va)[0].max()))


def overhang(m_bed, region):
    """max down-facing angle from vertical (deg) of bed-frame faces whose centroid lies in region (aircraft mask fn)."""
    V, F = mesh_arrays(m_bed)
    t = V[F]
    n = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    a = np.linalg.norm(n, axis=1)
    k = a > 1e-12
    n, c, a = n[k]/a[k, None], t[k].mean(1), a[k]/2
    sel = region(c) & (n[:, 2] < -1e-6)
    if not sel.any():
        return 0., 0.
    ang = np.degrees(np.arcsin(np.clip(-n[sel, 2], 0, 1)))
    return float(ang.max()), float(a[sel][ang > 45.].sum())


N3B = "n3/step4-wing/engines-n3b"   # p3-neck output that p3-neck-c re-warps (the N3 rebuild chain)


def p3_neck(wing_run, dst):
    """measure dZ, stretch the outboard necks (and inboard if dZ > 0.05), gates with controls."""
    import hashlib
    import c3_gear_wing as W
    from c3_gear_pose import RUNS
    src = W.R/RUNS["engines_pub"]        # engines-n3b was stretched from the published engines-10
    dst.mkdir(parents=True, exist_ok=False)
    log = lambda *a: W.log(dst, *a)
    newb = W.solid(wing_run/"parts/Wing-R-3-n3.stl")
    foil = W.array_mesh(wing_run/"parts/ungrooved.npz")       # unsocketed OML
    pubb = W.solid(W.WING_PUB)
    WN = W.WingN3("w1")
    res = dict(source=str(src), wing=str(wing_run))
    dzs = {}
    pub_air, oml_air = pubb.transform(W.W_BED2AIR), foil.transform(W.W_BED2AIR)
    for lab, Y in (("Out", 70.67), ("In", 40.70)):
        zn, zp = W.w_foil_z(foil, WN, Y)["zbot"], W.w_foil_z(pubb, WN, Y)["zbot"]
        # the dZ the pylon needs: the lower-OML shift over the published junction (where the published
        # pylon reaches into the published wing); the N3 dihedral tilts it across the pylon's width.
        T = eng_T(lab+"R")
        za = load(src/f"GP7270-{lab}R-1.stl").transform(T).bounding_box()[5]+NECK_ZA
        J = junction(load(src/f"GP7270-{lab}R-3.stl").transform(T).trim_by_plane((0, 0, 1), za), pub_air, oml_air)
        J = J[J[:, 2] > J[:, 3]]
        sh_ = J[:, 4]-J[:, 3]
        dzs[lab] = float(sh_.max())
        res[f"dZ_{lab}"] = dict(station_zbot=zn-zp, junction_shift=[float(sh_.min()), float(np.median(sh_)), float(sh_.max())], columns=len(J), used=dzs[lab])
        log("P3 measured wing dZ at Y%.2f: station Z_bot %.4f; lower-OML shift over the published junction (%d columns) %.4f / median %.4f / max %.4f; "
            "used max %.4f (%s pylon %s)" % (Y, zn-zp, len(J), sh_.min(), np.median(sh_), sh_.max(), dzs[lab], lab,
                                              "stretched" if abs(dzs[lab]) > P3_MOVE_MIN else "unchanged, |dZ| <= 0.05"))
    res["dZ"] = dzs
    sha = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    shas = {}
    for name in ENGINES:
        lab, sgn = name[:-1], (1 if name.endswith("R") else -1)
        f = {s: src/f"GP7270-{name}-{s}.stl" for s in (1, 2, 3)}
        T = eng_T(name)
        white, alloy = load(f[1]).transform(T), load(f[3]).transform(T)
        for s in (1, 2):
            (dst/f[s].name).write_bytes(f[s].read_bytes())
        p = neck_params(white, alloy, pubb, sgn)
        row = dict(params=p)
        if abs(dzs[lab]) > P3_MOVE_MIN:
            new = neck_stretch(alloy, dzs[lab], p)
            ctl = neck_stretch(alloy, dzs[lab], p, x1=p["x0"]+.02)
            save(new.transform(inv3(T)), dst/f[3].name)
            nb = load(dst/f[3].name)
            if len(nb.decompose()) != len(new.decompose()):          # reload as the slicer and kit read it
                save(md.Manifold.compose([c for c in nb.decompose() if c.volume() > 1e-4]), dst/f[3].name)
                nb = load(dst/f[3].name)
            reg = lambda c, T=T, p=p: (np.c_[c, np.ones(len(c))] @ T.T)[:, 2] > p["za"]
            ov, ovc, ov0 = overhang(nb, reg), overhang(ctl.transform(inv3(T)), reg), overhang(load(f[3]), reg)
            nair = load(dst/f[3].name).transform(T)
            row.update(overhang_new=ov, overhang_published=ov0, overhang_step_control=ovc,
                       below_za_vertex_shift=same_below(alloy, nair, p["za"]-.05),
                       volume=(alloy.volume(), new.volume()), bodies=(len(alloy.decompose()), len(nair.decompose())))
            ok = ov[1] <= ov0[1]+P3_OVH_TOL and row["below_za_vertex_shift"] < 1e-5 and row["bodies"][0] == row["bodies"][1]
            log("GATE P3 neck %s: dZ %.4f over Za %.3f..Zb %.3f, X0 %.2f..X1 %.2f; down-facing (inlet-down) area > 45 deg in the pylon above Za %.4f mm2 "
                "(published %.4f = the key's front face, moved rigidly; added <= %.2f), max vertex shift below Za-0.05 (cut and refine start at Za-0.04) %.2e (0), bodies %d (published %d), "
                "volume %.3f (published %.3f) -> %s" % (
                    name, dzs[lab], p["za"], p["zb"], p["x0"], p["x1"], ov[1], ov0[1], P3_OVH_TOL, row["below_za_vertex_shift"],
                    row["bodies"][1], row["bodies"][0], new.volume(), alloy.volume(), "PASS" if ok else "FAIL"))
            log("CONTROL P3 neck %s as a step (ramp X0..X0+0.02, prism-like): max angle %.1f deg, area > 45 deg %.4f mm2 -> %s" % (
                name, ovc[0], ovc[1], "NEGATIVE CONTROL OK" if ovc[1] > ov0[1]+.05 else "CONTROL PASSED (BAD)"))
        else:
            (dst/f[3].name).write_bytes(f[3].read_bytes())
        for s in (1, 2, 3):
            shas[f[s].name] = sha(dst/f[s].name)
        row["unchanged"] = {s: sha(dst/f[s].name) == sha(f[s]) for s in (1, 2, 3)}
        res[name] = row
    # L/R: the left pylons (above Za, all a socket sees) must stay the right ones' mirror, since Wing-L
    # and its sockets are Wing-R mirrored. The whole alloy part is not a mirror: the 16 fan ribs keep
    # their hand (8.02 mm3 on the published parts too), so the gate is on the pylon.
    for lab in ("In", "Out"):
        za = res[lab+"R"]["params"]["za"]
        r_ = load(dst/f"GP7270-{lab}R-3.stl").transform(eng_T(lab+"R")).trim_by_plane((0, 0, 1), za)
        l_ = load(dst/f"GP7270-{lab}L-3.stl").transform(eng_T(lab+"L")).mirror((0, 1, 0)).trim_by_plane((0, 0, 1), za)
        d = (r_-l_).volume()+(l_-r_).volume()
        lc = l_.translate((0, 0, .05))
        dc = (r_-lc).volume()+(lc-r_).volume()
        res[f"mirror_{lab}"] = dict(symdiff=d, control_shift_0_05=dc)
        log("GATE P3 %s pylon above Za: L = mirror(R) in the aircraft frame, symmetric difference %.5f mm3 (<= 0.01) -> %s" % (lab, d, "PASS" if d <= .01 else "FAIL"))
        log("CONTROL P3 %s mirrored L pylon raised 0.05: symmetric difference %.4f mm3 -> %s" % (lab, dc, "NEGATIVE CONTROL OK" if dc > .01 else "CONTROL PASSED (BAD)"))
    res["sha256"] = shas
    (dst/"p3.json").write_text(json.dumps(res, indent=1, default=float))
    return res


# ---------------------------------------------------------------- N3 final shape critic §2: outer neck LE/TE (kit-10c)
# The n3b stretch froze the pylon below Za = 15.92 and ramped with a smoothstep from X0 94.6, so the LE kept 8.4 deg to
# X95 and then bent up to 31 deg (concave gooseneck), and the aft fairing above Z 15.9 stood at ~78 deg. Here, on the
# Out pylons only: the ramp is linear from X0 = 90.0 to the published wing LE (X1), so the LE is one straight line; the
# alloy at Z <= 15.25 (cowl interface) is frozen (a 0.05 band above it blends in); the aft fairing (X >= 101) above
# Z 15.9 is sheared aft in proportion to the height up to the wing's lower OML so the TE climbs at 45-52 deg.
NECK_C = dict(x0=90.0, zf=15.25, band=.05, xb=(98.5, 100.5), z_root=14.85, te_x=101.0, te_ramp=1.5, te_z=15.9)


def neck_c(alloy, dz, p, k):
    up, lo = alloy.trim_by_plane((0, 0, 1), NECK_C["z_root"]-.04), alloy.trim_by_plane((0, 0, -1), -(NECK_C["z_root"]-.02))
    up = up.refine_to_length(P3_REFINE)
    V, F = mesh_arrays(up)
    X, Z = V[:, 0].copy(), V[:, 2].copy()
    r = np.clip((X-NECK_C["x0"])/(p["x1"]-NECK_C["x0"]), 0., 1.)
    # vertical field: a thin band above the frozen cowl interface (Z 15.25) under the LE, blending (X 98.5..100.5, where
    # the LE is already above the band) into a uniform stretch of the aft fairing from its root (Z 14.85, aft of the
    # white cowl's end X 98.47) to the published junction (oml_min): the aft fairing's underside keeps one straight
    # slope instead of a dZ cliff.
    b = smooth((X-NECK_C["xb"][0])/(NECK_C["xb"][1]-NECK_C["xb"][0]))
    zf = NECK_C["zf"] + (NECK_C["z_root"]-NECK_C["zf"])*b
    zu = NECK_C["zf"]+NECK_C["band"] + (p["oml_min"]-NECK_C["zf"]-NECK_C["band"])*b
    V[:, 2] = Z + dz*r*np.clip((Z-zf)/(zu-zf), 0., 1.)
    zw = p["oml_min"]+dz                                    # N3 wing lower OML at the junction
    V[:, 0] = X + k*np.clip(V[:, 2]-NECK_C["te_z"], 0., zw-NECK_C["te_z"])*smooth((X-NECK_C["te_x"])/NECK_C["te_ramp"])
    w = md.Manifold(md.Mesh64(np.ascontiguousarray(V), np.ascontiguousarray(F, dtype=np.uint64)))
    if w.status() != md.Error.NoError:
        raise ValueError(("neck warp", w.status()))
    return md.Manifold.compose([c for c in (lo+w).decompose() if c.volume() > 1e-6])


def neck_shape(alloy_air, y, zw):
    """LE: alloy top Z on vertical lines X 90.5..99.5 (1 mm segments) at Y; TE: aft X on horizontal lines Z 16.0..zw-0.15."""
    import shapely as sh
    import c3_gear_wing as W
    S = W.w_secy(alloy_air, y)
    xs = np.arange(90.5, 99.51, .5)
    zt = np.array([max((max(t) for t in W.w_vline(S, x)), default=np.nan) for x in xs])
    seg = np.degrees(np.arctan(np.diff(zt[::2])/1.0))      # 1-mm segments
    kink = float(np.nanmax(np.abs(np.diff(seg))))
    zs = np.arange(16.0, zw-.15+1e-9, .1)
    xt = []
    for z in zs:
        g = sh.LineString([(80, z), (120, z)]).intersection(S)
        xt.append(max((max(np.asarray(q.coords)[:, 0]) for q in getattr(g, "geoms", [g]) if not q.is_empty), default=np.nan))
    xt = np.array(xt)
    a = np.polyfit(zs, xt, 1)[0]
    te = float(np.degrees(np.arctan2(1., a)))
    tseg = np.degrees(np.arctan2(np.diff(zs), np.diff(xt)))
    return dict(le_z=zt.tolist(), le_seg_deg=seg.tolist(), le_kink_deg=kink, le_mean_deg=float(np.nanmean(seg)),
                te_x=xt.tolist(), te_z=zs.tolist(), te_fit_deg=te, te_seg_deg=[float(np.nanmin(tseg)), float(np.nanmax(tseg))])


def p3_neck_c(wing_run, dst, k=None):
    """engines-n3c: engines-n3b with the two Out alloy parts re-warped from the published parts (neck_c); gates
    LE kink <= 3 deg, TE fit 45-52 deg, overhang, frozen cowl interface, bodies, L = mirror(R); control: n3b fails both."""
    import hashlib, shutil
    import c3_gear_wing as W
    from c3_gear_pose import RUNS
    pub, n3b = W.R/RUNS["engines_pub"], W.R/N3B   # RUNS["engines"] now names the n3c3 output itself
    dst.mkdir(parents=True, exist_ok=False)
    log = lambda *a: W.log(dst, *a)
    old = json.loads((n3b/"p3.json").read_text())
    dz = old["dZ"]["Out"]
    pubb = W.solid(W.WING_PUB)
    for f in sorted(n3b.glob("GP7270-*.stl")):
        if not f.name.startswith("GP7270-Out") or not f.name.endswith("-3.stl"):
            shutil.copyfile(f, dst/f.name)
    res = dict(source=str(pub), n3b=str(n3b), dZ=dz, neck_c=NECK_C)
    for name in ("OutR", "OutL"):
        sgn = 1 if name.endswith("R") else -1
        T = eng_T(name)
        white, alloy = load(pub/f"GP7270-{name}-1.stl").transform(T), load(pub/f"GP7270-{name}-3.stl").transform(T)
        p = neck_params(white, alloy, pubb, sgn)
        zw = p["oml_min"]+dz
        y = sgn*70.67
        base = neck_shape(load(n3b/f"GP7270-{name}-3.stl").transform(T), y, zw)
        if k is None:   # shear only if the stretched TE is outside 45-52 deg (then to 48.5, the middle)
            k0 = neck_shape(neck_c(alloy, dz, p, 0.), y, zw)
            a0 = 1/np.tan(np.radians(k0["te_fit_deg"]))
            k = 0. if 45.5 <= k0["te_fit_deg"] <= 51.5 else float(1/np.tan(np.radians(48.5)) - a0)
        new = neck_c(alloy, dz, p, k)
        save(new.transform(inv3(T)), dst/f"GP7270-{name}-3.stl")
        nb = load(dst/f"GP7270-{name}-3.stl")
        if len(nb.decompose()) != len(new.decompose()):
            save(md.Manifold.compose([c for c in nb.decompose() if c.volume() > 1e-4]), dst/f"GP7270-{name}-3.stl")
            nb = load(dst/f"GP7270-{name}-3.stl")
        nair = nb.transform(T)
        m = neck_shape(nair, y, zw)
        # the warp region (X >= X0 - 0.5, Z > 15.25); the lip ring at X 82 straddles Z 15.25 and its facet count there
        # depends only on the refinement (it does not move: see the X < X0 shift below)
        reg = lambda c, T=T: ((np.c_[c, np.ones(len(c))] @ T.T)[:, 2] > NECK_C["zf"]) & ((np.c_[c, np.ones(len(c))] @ T.T)[:, 0] >= NECK_C["x0"]-.5)
        ov, ov0 = overhang(nb, reg), overhang(load(pub/f"GP7270-{name}-3.stl"), reg)
        frz = same_below(alloy, nair, NECK_C["z_root"]-.05)
        from scipy.spatial import cKDTree
        va, vn = mesh_arrays(alloy)[0], mesh_arrays(nair)[0]
        vw = mesh_arrays(white)[0]
        near = lambda v: cKDTree(vw).query(v)[0] <= .10
        sel = (near(va) & (va[:, 2] <= NECK_C["zf"])) | (va[:, 0] < NECK_C["x0"])   # cowl interface <= 15.25, and all X < X0
        cowl_shift = float(cKDTree(vn).query(va[sel])[0].max()) if sel.any() else 0.
        frz = max(frz, cowl_shift)
        bodies = (len(alloy.decompose()), len(nair.decompose()))
        # Y width of the sheared aft fairing (>= 0.75 where the published had >= 0.75)
        res[name] = dict(params=p, k=k, shape=m, shape_n3b=base, overhang=ov, overhang_published=ov0, frozen_shift=frz, bodies=bodies,
                         volume=(alloy.volume(), new.volume()))
        ok_le, ok_te = m["le_kink_deg"] <= 3., 45. <= m["te_fit_deg"] <= 52.
        ok = ok_le and ok_te and ov[1] <= ov0[1]+P3_OVH_TOL and frz < 1e-5 and bodies[0] == bodies[1]
        log("GATE P3c neck %s LE (Y%.2f, X 90.5..99.5, 1-mm segments): %s deg, mean %.1f, max kink %.2f deg (<= 3) -> %s" % (
            name, y, [round(v, 1) for v in m["le_seg_deg"]], m["le_mean_deg"], m["le_kink_deg"], "PASS" if ok_le else "FAIL"))
        log("GATE P3c neck %s TE above Z 15.9 (Z 16.0..%.2f): fitted slope %.1f deg (45-52), segments %.1f..%.1f deg, shear %.3f mm/mm -> %s" % (
            name, zw-.15, m["te_fit_deg"], m["te_seg_deg"][0], m["te_seg_deg"][1], k, "PASS" if ok_te else "FAIL"))
        log("GATE P3c neck %s: down-facing area > 45 deg in X >= 89.5, Z > %.2f %.4f mm2 (published %.4f, added <= %.2f), max shift of alloy vertices below Z %.2f, at X < 90 or at Z <= 15.25 within 0.10 of the white cowl %.2e (0), white part unchanged, "
            "bodies %d (published %d), volume %.3f (published %.3f) -> %s" % (
                name, NECK_C["zf"], ov[1], ov0[1], P3_OVH_TOL, NECK_C["z_root"]-.05, frz, bodies[1], bodies[0], new.volume(), alloy.volume(), "PASS" if ok else "FAIL"))
        log("CONTROL P3c engines-n3b neck %s: LE max kink %.2f deg, TE fit %.1f deg -> %s" % (
            name, base["le_kink_deg"], base["te_fit_deg"],
            "NEGATIVE CONTROL OK" if base["le_kink_deg"] > 3. and not 45. <= base["te_fit_deg"] <= 52. else "CONTROL PASSED (BAD)"))
    za = res["OutR"]["params"]["za"]
    for zcut, lab in ((NECK_C["zf"], "above Z 15.25"), (za, "above Za")):
        r_ = load(dst/"GP7270-OutR-3.stl").transform(eng_T("OutR")).trim_by_plane((0, 0, 1), zcut)
        l_ = load(dst/"GP7270-OutL-3.stl").transform(eng_T("OutL")).mirror((0, 1, 0)).trim_by_plane((0, 0, 1), zcut)
        d = (r_-l_).volume()+(l_-r_).volume()
        lc = l_.translate((0, 0, .05)); dc = (r_-lc).volume()+(lc-r_).volume()
        log("GATE P3c Out pylon %s: L = mirror(R), symmetric difference %.5f mm3 (<= 0.01) -> %s" % (lab, d, "PASS" if d <= .01 else "FAIL"))
        log("CONTROL P3c Out mirrored L pylon raised 0.05 (%s): %.4f mm3 -> %s" % (lab, dc, "NEGATIVE CONTROL OK" if dc > .01 else "CONTROL PASSED (BAD)"))
    sha = lambda f: hashlib.sha256(Path(f).read_bytes()).hexdigest()
    res["sha256"] = {f.name: sha(f) for f in sorted(dst.glob("GP7270-*.stl"))}
    res["unchanged_vs_n3b"] = {f.name: sha(f) == sha(n3b/f.name) for f in sorted(dst.glob("GP7270-*.stl"))}
    (dst/"p3.json").write_text(json.dumps(dict(old, neck_c=res), indent=1, default=float))
    return res


def p3_slice(eng_dir, dst, label):
    """the P3 powerplants plate (four engines, airframe process) as in the kit; cost and strict starts."""
    import c3_gear_wing as W
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c3_kit import OLD, plate_gcode, starts, verified
    from coupon_slice import BS
    dst.mkdir(parents=True, exist_ok=False)
    old = {k: v for k, v in verified(OLD).items() if k.startswith("GP7270-")}
    entries, spec, centres = [], {}, {}
    for i, (name, (parts, settings)) in enumerate(sorted(old.items()), 1):
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        for p, s in parts:
            f = eng_dir/p.name
            entries.append(dict(path=str(f), count=1, filaments=[s], assemble_index=[i]))
            b = np.array(load(f).bounding_box()).reshape(2, 3)
            lo, hi = np.minimum(lo, b[0]), np.maximum(hi, b[1])
        spec[str(i)] = dict(name=name, extruder=parts[0][1], settings=settings)
        centres[name] = ((lo+hi)/2)[:2].tolist()
    W.write(dst/"plates.json", dict(plates=[dict(plate_name=f"P3 powerplants {label}", need_arrange=False, objects=entries)]))
    W.write(dst/"objects.json", spec)
    assemble_plates(dst)
    target = dst/"sliced.3mf"
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", target, dst/"trial.3mf"])
    cost, = plate_costs(target)[0]
    g = starts(plate_gcode(target, 1), centres)
    rows = dict(cost=cost, starts=g, centres=centres)
    W.write(dst.parent/f"p3-slice-{label}.json", json.loads(json.dumps(rows, default=lambda a: a.tolist() if hasattr(a, "tolist") else str(a))))
    return rows


if __name__ == "__main__" and sys.argv[1] == "p3-neck":
    p3_neck(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    sys.exit(0)
if __name__ == "__main__" and sys.argv[1] == "p3-neck-c":
    p3_neck_c(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    sys.exit(0)
if __name__ == "__main__" and sys.argv[1] == "p3-slice":
    p3_slice(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve(), sys.argv[4])
    sys.exit(0)
if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
