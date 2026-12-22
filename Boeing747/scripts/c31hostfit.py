"""C31 D07 G-HOSTFIT: the five shipped legs against the ACTUAL airframe host (defender W1 validation D07; conductor 10:35).

Legs: the shipped P5 design bytes (run42p5/design p1_leg_<g>-1.stl, p1_nose_Gear_Nose-1.stl) un-placed to the unit frame
(minus bed_offset; legs: inverse LEG_T; nose: minus unit_to_print) and placed with c31geo.place_unit; each is cross-checked
against the kit's own Gear_<g>_1 leg (volume <= 0.01 mm3, two-sided sampled distance <= 0.005).
Host: every Fuselage_* / Wing_* / Engine_* body of the kit (geometry.json parts), cropped to the leg's insertion column.

Per leg (all five must pass):
 (a) SEAT-STATIC  leg at its final seat  ^ host <= 1e-4 mm3 (float32 kernel noise);
 (b) INSERT       the leg swept straight up from fully below (Minkowski with a vertical 0.002-square segment, stroke = leg
                  height + 1.0) ^ host <= 1e-4 mm3: the complete leg, key and shoulder pass every host feature on the way in;
 (c) SEAT-PLANE   lifted +0.02 the leg meets the host ONLY in the design seat plane (overlap z within seat -0.001..+0.021) over
                  >= 0.90 of the leg's own seat-face area: the leg is seated by its shoulder top (mains: SEAT; nose: bearing face),
                  not by the key top or a wall;
 (d) RECESS-WALL  (Z3, nose; mains INFO) host solid >= 0.45 around the socket void above the mouth: air within 0.45 of the void
                  (Minkowski with a sphere of inradius >= 0.45), above mouth + 0.45, = 0 (<= 0.001 mm3).
Controls (each must FAIL): old host run4a (ruled); a 0.30 host ledge under the wing-leg shoulder (static passes, insertion fails);
the same ledge under the nose shoulder; body leg 0.25 aft (static); body leg seated 0.10 low (seat plane); an internal air slot
0.30 from the nose shoulder wall (recess wall); the pre-D07 conformal nose pocket host (insertion).
Usage: c31hostfit.py OUT --kit KIT_DIR [--old OLD_KIT_DIR] [--p5 P5_DESIGN_DIR] [--conformal CONFORMAL_POCKET_KIT_DIR]
"""
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault("C31_K", "1.25")
os.environ.setdefault("C31_BASE_GEO", "/Volumes/BigMac_Ext/copilot_tmp/boeing747_c31/build/run4base/geometry.json")  # seats (Z2)
import manifold3d as md  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

import c30geo as G  # noqa: E402
import c31geo as C  # noqa: E402

B = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_c31/build")
UNITS = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing", "Gear_Nose")
TOL_V = 1e-4
LIFT = 0.02
SEAT_FRAC = 0.90
WALL = 0.45
LINES, RES = [], {}


def out(s):
    LINES.append(s)
    print(s, flush=True)


GF, CB = [], []      # FINAL-N N-4 (c): gate fails / controls that did not fail


def gate(name, ok, msg):
    out(f"GATE {name}: {'PASS' if ok else 'FAIL'} {msg}")
    if not ok:
        GF.append(name)
    return ok


def control(name, gate_ok, msg):
    if gate_ok or "CONTROL INVALID" in msg:
        CB.append(name)
    out(f"CONTROL {name}: {'PASS' if gate_ok else 'FAIL'} {msg}  "
        f"{'NEGATIVE CONTROL BAD (control passed)' if gate_ok else 'NEGATIVE CONTROL OK'}")
    return not gate_ok


def info(name, msg):
    out(f"INFO {name}: {msg}")


def kern(v, f):
    return md.Manifold(md.Mesh(vert_properties=np.asarray(v, np.float32), tri_verts=np.asarray(f, np.uint32)))


def load(p):
    t = trimesh.load(p, process=True)
    return t


def vol(m):
    return 0.0 if m.is_empty() else float(m.volume())


def area(cs):
    return float(cs.area())


def bbox_box(lo, hi):
    return G.box(lo[0], hi[0], lo[1], hi[1], lo[2], hi[2])


# ------------------------------------------------------------------ inputs
def host_bodies(kit):
    geo = json.loads((kit / "geometry.json").read_text())
    hb = []
    for grp, rows in geo["parts"].items():
        if not grp.startswith(("Fuselage_", "Wing_", "Engine_")):
            continue
        for r in rows:
            t = load(kit / "stl" / r["stl"])
            hb.append((r["stl"], t.bounds, kern(t.vertices, t.faces)))
    return hb, geo


def shipped_leg(p5, g):
    """Unit-frame leg from the saved P5 bytes (independent of the kit build)."""
    infj = json.loads((p5 / "p5_info.json").read_text())["objects"]
    if g == "Gear_Nose":
        o = infj["nose_Gear_Nose"]
        t = load(p5 / "p1_nose_Gear_Nose-1.stl")
        p = t.vertices - np.asarray(o["bed_offset"]) - np.asarray(o["unit_to_print"])
    else:
        o = infj[f"leg_{g}"]
        t = load(p5 / f"p1_leg_{g}-1.stl")
        q = t.vertices - np.asarray(o["bed_offset"])
        lt = np.asarray(C.LEG_T, float)
        # print = R @ unit + T  ->  unit = R^T (print - T)
        p = (q - lt[:, 3]) @ lt[:, :3]
    return kern(p, t.faces)


def two_sided(a, b, n=20000):
    ta = trimesh.Trimesh(*G.mesh_arrays(a), process=False)
    tb = trimesh.Trimesh(*G.mesh_arrays(b), process=False)
    rng = np.random.default_rng(7)
    d = []
    for s, t in ((ta, tb), (tb, ta)):
        pts, _ = trimesh.sample.sample_surface(s, n, seed=rng.integers(1 << 30))
        d.append(float(np.abs(trimesh.proximity.ProximityQuery(t).signed_distance(pts)).max()))
    return max(d)


def seat_z(g):
    u = C.unit_info(g)
    if g == "Gear_Nose":
        ni = C.nose31()[2]
        return u["Z0"] + ni["bearing_w"]
    return u["SEAT"]


def crop_host(hb, lo, hi):
    roi = bbox_box(lo, hi)
    parts = []
    for fn, b, m in hb:
        if np.any(b[1] < lo) or np.any(b[0] > hi):
            continue
        x = m ^ roi
        if not x.is_empty():
            parts.append((fn, x))
    return parts


# ------------------------------------------------------------------ measurement
def sweep_up(leg, stroke):
    e = 0.002
    seg = md.Manifold.cube((e, e, stroke)).translate((-e / 2, -e / 2, -stroke))
    return leg.minkowski_sum(seg)


def recess_air(g, host_u, extra_cut=None):
    """Air within WALL of the socket void (outside void and host), above the mouth + WALL. Returns (vol, z_mouth, zmin_air)."""
    void = C.socket_cut(g)[0]
    r = WALL / (math.cos(math.pi / 16) ** 2) + 1e-3          # 16-seg sphere: inradius >= WALL
    ball = md.Manifold.sphere(r, 16)
    grown = void.minkowski_sum(ball)
    h = host_u if extra_cut is None else host_u - extra_cut
    air = grown - void - h
    # mouth: the lowest host level that the void's opening meets = max over the void footprint ring of the host bottom
    vb = np.asarray(void.bounding_box())
    zs = seat_z(g)
    z_mouth = zs if g != "Gear_Nose" else mouth_nose(g, h)
    keep = bbox_box((vb[0] - 2, vb[1] - 2, z_mouth + WALL), (vb[3] + 2, vb[4] + 2, vb[5] + 2))
    a = air ^ keep
    return vol(a), z_mouth, (None if a.is_empty() else float(a.bounding_box()[2]))


def mouth_nose(g, host_u):
    """Nose mouth level: the highest skin-bottom z (first host hit of upward rays from the axle level) on the outline 0.60
    outside the shoulder void footprint (the belly around the recess)."""
    u = C.unit_info(g)
    sx, sy = C.nose31()[2]["shoulder"]
    hx, hy = sx + G.KEY_FIT + 0.60, sy + G.KEY_FIT + 0.60
    t = trimesh.Trimesh(*G.mesh_arrays(host_u), process=False)
    org = []
    for s_ in np.linspace(-1, 1, 25):
        org += [(u["X"] + s_ * hx, u["Y"] - hy, u["Z0"]), (u["X"] + s_ * hx, u["Y"] + hy, u["Z0"]),
                (u["X"] - hx, u["Y"] + s_ * hy, u["Z0"]), (u["X"] + hx, u["Y"] + s_ * hy, u["Z0"])]
    org = np.asarray(org)
    loc, idx, _ = t.ray.intersects_location(org, np.tile((0.0, 0.0, 1.0), (len(org), 1)), multiple_hits=False)
    return float(loc[:, 2].max())


def measure(g, leg, hb, du=0.0, dz=0.0, ledge=None, wall_cut=None, do_wall=True):
    """All four clauses for one leg (aircraft frame). du = shift in +x (aft), dz = vertical seat offset (control use)."""
    m = leg.translate((du, 0.0, dz))
    lo, hi = np.asarray(m.bounding_box()[:3]), np.asarray(m.bounding_box()[3:])
    stroke = float(hi[2] - lo[2]) + 1.0
    clo, chi = lo - np.array([1.5, 1.5, stroke + 0.5]), hi + np.array([1.5, 1.5, 1.5])
    parts = crop_host(hb, clo, chi)
    host_u = G.union([p for _, p in parts]) if parts else md.Manifold()
    if ledge is not None:
        host_u = host_u + (ledge - m)
    zs = seat_z(g) + dz
    r = dict(hosts=[fn for fn, _ in parts])
    r["static"] = vol(m ^ host_u)
    r["static_parts"] = {fn: round(vol(m ^ p), 6) for fn, p in parts if vol(m ^ p) > TOL_V}
    sw = sweep_up(m, stroke)
    xs = sw ^ host_u
    r["insert"] = vol(xs)
    r["insert_bbox"] = None if xs.is_empty() else np.round(xs.bounding_box(), 3).tolist()
    up = m.translate((0, 0, LIFT)) ^ host_u
    r["lift_vol"] = vol(up)
    if up.is_empty():
        r.update(lift_z=None, contact=0.0)
    else:
        bb = up.bounding_box()
        r["lift_z"] = [round(float(bb[2]), 4), round(float(bb[5]), 4)]
        r["contact"] = area(up.slice(zs + LIFT / 2))
    # bearable seat face: the leg's top face in the seat plane minus the socket void's footprint above it (the key + KEY_FIT
    # clearance ring never bears)
    face = m.slice(zs - 0.005) - m.slice(zs + 0.005) - C.socket_cut(g)[0].translate((du, 0.0, dz)).slice(zs + 0.005)
    r["seat_face"] = area(face)
    r["seat_z"] = zs
    r["seat_frac"] = r["contact"] / r["seat_face"] if r["seat_face"] > 0 else 0.0
    r["seat_plane_ok"] = (r["lift_z"] is not None and r["lift_z"][0] >= zs - 0.001 and r["lift_z"][1] <= zs + LIFT + 0.001)
    if do_wall:
        av, zm, za = recess_air(g, host_u, wall_cut)
        r.update(wall_air=av, mouth_z=zm, wall_air_zmin=za)
    return r


def verdict(g, r):
    ok_a = r["static"] <= TOL_V
    ok_b = r["insert"] <= TOL_V
    ok_c = r["seat_plane_ok"] and r["seat_frac"] >= SEAT_FRAC
    ok_d = (r.get("wall_air", 0.0) <= 1e-3) if g == "Gear_Nose" else True
    return ok_a and ok_b and ok_c and ok_d, dict(a=ok_a, b=ok_b, c=ok_c, d=ok_d)


def fmt(g, r):
    return (f"{g}: static {r['static']:.6f} insert {r['insert']:.6f} (bbox {r['insert_bbox']}) lift+{LIFT} z {r['lift_z']} "
            f"contact {r['contact']:.4f}/{r['seat_face']:.4f} = {r['seat_frac']:.3f} @ seat z {r['seat_z']:.4f} "
            f"wall-air {r.get('wall_air', float('nan')):.4f} (mouth {r.get('mouth_z', float('nan')):.3f}, "
            f"air zmin {r.get('wall_air_zmin')})")


def ledge_under_shoulder(g, leg):
    """0.30-thick host ledge across the shoulder's front strip, 0.20..0.50 below the shoulder bottom (static-clear by
    construction: the leg is subtracted)."""
    u = C.unit_info(g)
    zs = seat_z(g)
    if g == "Gear_Nose":
        ni = C.nose31()[2]
        sx, sy = ni["shoulder"]
        zb = u["Z0"] + ni["shoulder_bottom_w"]
    else:
        sx, sy = G.SHOULDER
        zb = zs - G.SHOULDER_H
    xf = u["X"] - sx                                  # aircraft x of the shoulder front face (u fwd = -x)
    return G.box(xf + 0.02, xf + 0.32, u["Y"] - sy + 0.3, u["Y"] + sy - 0.3, zb - 0.50, zb - 0.20)


def wall_slot_nose():
    """Internal air slot 0.30 thick, 0.30 outside the nose shoulder void's forward face (x min), over the shoulder band."""
    u = C.unit_info("Gear_Nose")
    ni = C.nose31()[2]
    sx, sy = ni["shoulder"]
    F = G.KEY_FIT
    xf = u["X"] - sx - F                               # void forward face (aircraft x)
    z0, z1 = u["Z0"] + ni["shoulder_bottom_w"], u["Z0"] + ni["bearing_w"]
    return G.box(xf - 0.60, xf - 0.30, u["Y"] - sy, u["Y"] + sy, z0, z1)


def main():
    od = Path(sys.argv[1])
    od.mkdir(parents=True, exist_ok=True)
    kit = Path(sys.argv[sys.argv.index("--kit") + 1])
    old = Path(sys.argv[sys.argv.index("--old") + 1]) if "--old" in sys.argv else B / "run4a"
    p5 = Path(sys.argv[sys.argv.index("--p5") + 1]) if "--p5" in sys.argv else B / "run42p5/design"
    RES.update(kit=str(kit), old=str(old), p5=str(p5), manifest_sha256=os.environ.get("C31_CASE_SHA"))
    out(f"== C31 D07 G-HOSTFIT kit {kit} (old-host control {old}); legs from {p5}")
    hb, geo = host_bodies(kit)
    legs = {}
    for g in UNITS:
        lu = shipped_leg(p5, g)
        la = C.place_unit(lu, g)
        row = next(r for r in geo["parts"][g] if r["feature"] == "Leg")
        tk = load(kit / "stl" / row["stl"])
        kl = kern(tk.vertices, tk.faces)
        dv, hd = abs(vol(la) - vol(kl)), two_sided(la, kl)
        RES.setdefault("leg_xcheck", {})[g] = dict(p5_vol=vol(la), kit_vol=vol(kl), dvol=dv, dist=hd, kit_stl=row["stl"])
        gate(f"G-HOSTFIT leg identity {g}: shipped P5 leg (un-placed) == kit {row['stl']} (dvol <= 0.01, dist <= 0.005)",
             dv <= 0.01 and hd <= 0.005, f"vol {vol(la):.4f} vs {vol(kl):.4f}, two-sided dist {hd:.6f}")
        legs[g] = la
    # ---- the gate
    allok, per = True, {}
    for g in UNITS:
        r = measure(g, legs[g], hb)
        ok, cl = verdict(g, r)
        per[g] = dict(r, ok=ok, clauses=cl)
        allok &= ok
        out(f"  {fmt(g, r)} -> {cl}")
        if g != "Gear_Nose":
            info(f"G-HOSTFIT recess wall {g} (mains: INFO, key region above the seat)",
                 f"air within {WALL} above seat + {WALL}: {r['wall_air']:.4f} mm3 (zmin {r['wall_air_zmin']})")
    RES["design"] = per
    gate("G-HOSTFIT all five legs: (a) static <= 1e-4, (b) insertion sweep <= 1e-4, (c) seat-plane-only contact >= 0.90 of "
         "the seat face, (d) nose recess wall >= 0.45", allok,
         "; ".join(f"{g} {per[g]['clauses']}" for g in UNITS))
    # ---- controls
    hb_old, _ = host_bodies(old)
    co, cok = {}, True
    for g in UNITS:
        r = measure(g, legs[g], hb_old, do_wall=(g == "Gear_Nose"))
        ok, cl = verdict(g, r)
        co[g] = dict(static=r["static"], insert=r["insert"], parts=r["static_parts"], clauses=cl)
        cok &= ok
    RES["ctl_old_host"] = co
    control("G-HOSTFIT old host run4a (C30 sockets) with the shipped legs (defender: 3.74 / 2.03 / 62.10 mm3)", cok,
            "; ".join(f"{g} static {co[g]['static']:.4f} insert {co[g]['insert']:.4f}" for g in UNITS))
    ctl = {}
    for name, g, kw in (("ledge 0.30 under the wing-leg shoulder", "Gear_L_Wing", dict(ledge=ledge_under_shoulder("Gear_L_Wing", None))),
                        ("ledge 0.30 under the nose shoulder", "Gear_Nose", dict(ledge=ledge_under_shoulder("Gear_Nose", None))),
                        ("body leg 0.25 aft", "Gear_L_Body", dict(du=0.25)),
                        ("body leg seated 0.10 low", "Gear_L_Body", dict(dz=-0.10)),
                        ("air slot 0.30 from the nose shoulder wall", "Gear_Nose", dict(wall_cut=wall_slot_nose()))):
        r = measure(g, legs[g], hb, **kw)
        ok, cl = verdict(g, r)
        ctl[name] = dict(r, ok=ok, clauses=cl)
        extra = ""
        if "ledge" in name:
            extra = f" [validity: static {r['static']:.6f} must be ~0, insertion {r['insert']:.4f} must be > 0]"
            if r["static"] > TOL_V:
                extra += " CONTROL INVALID (static not clear)"
        control(f"G-HOSTFIT {name}", ok, f"{fmt(g, r)} -> {cl}{extra}")
    # pre-D07 conformal nose pocket (collar/chamfer-shaped, run58kit host): the shoulder cannot pass the chamfer mouth
    if "--conformal" in sys.argv:
        hb_c, _ = host_bodies(Path(sys.argv[sys.argv.index("--conformal") + 1]))
        r = measure("Gear_Nose", legs["Gear_Nose"], hb_c, do_wall=False)
        ok, cl = verdict("Gear_Nose", r)
        ctl["conformal nose pocket"] = dict(r, ok=ok, clauses=cl)
        control("G-HOSTFIT pre-D07 conformal nose pocket (host " + sys.argv[sys.argv.index("--conformal") + 1] + ")", ok,
                f"{fmt('Gear_Nose', r)} -> {cl}")
    RES["controls"] = ctl
    # FINAL-N N-4 (c): exit non-zero on any GATE FAIL, any control that does not fail, or an invalid control
    gf, cb = list(GF), list(CB)
    RES["gate_fails"], RES["controls_broken"] = gf, cb
    RES["result"] = "PASS" if not gf and not cb else "FAIL"
    out(f"SUMMARY c31hostfit: gates {sum(s.startswith('GATE') for s in LINES)} (FAIL {len(gf)}: {gf}); controls "
        f"{sum(s.startswith('CONTROL') for s in LINES)} (passing or invalid = BAD {len(cb)}: {cb}) -> {RES['result']}")
    (od / "c31hostfit.json").write_text(json.dumps(dict(lines=LINES, res=RES, result=RES["result"], controls_broken=cb),
                                                   indent=1, default=str))
    (od / "c31hostfit.txt").write_text("\n".join(LINES) + "\n")
    print(f"c31hostfit -> {od}")
    return 0 if RES["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
