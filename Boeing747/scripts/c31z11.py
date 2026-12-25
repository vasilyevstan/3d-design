"""C31 Z11 / FINAL-J J-9c: J1 key centre re-centred to the C31 barrel mid at the seam (CAD gate on the built kit meshes).

Ruled (c31-ruling FINAL-J J-9c): KEY_Z (c30geo.py:25) -> 33.16 = the C31 barrel mid at the seam x 263.882, read from the mesh
((11.549 + 54.764) / 2 = 33.157).
  Gate Z11-KEY: |KEY_Z - mid| <= 0.05, where KEY_Z is read from the built male (fore shell section aft of the seam) and mid from
                the fore airframe section 0.05 ahead of the seam; Sx/Sy >= 210 on every 0.50 slab of the male (CAD, 0..18.0);
                sleeve >= 1.50 (receiver void to the aft body's outside, every 0.50 slab over the receiver depth 19.8) and
                >= 1.80 at the root (male profile to the fore body's outside, x0 - 2.0 .. x0); grooves >= 3.0 away
                (the kit G4 groove_min, quoted from kit_gates.json).
  Control (must FAIL): the old KEY_Z 34.0125 (+0.856) - the run59kit meshes (built at 34.0125) through the same reader.
  D-C31b-PRED-Z11: the centre row also holds the key's lateral centre: |key y (male section bbox centre, mesh) - barrel y mid|
                <= 0.05 and |KEY_Y const - barrel y mid| <= 0.05 (barrel y mid from the same fore section as the z mid; the
                C31b key is centred, KEY_Y 0).  Live predecessor control (c') in c31pred: the run57case kit (run28kitS, the
                offset key KEY_Y +1.5) must FAIL this row naming |d_y| 1.5 > 0.05.
  Controls (Sx/Sy, sleeve): the C30 G12 neck (1.0 neck at x0 + 15, section 12.0 x 15.2) must FAIL Sx/Sy; the receiver void grown
                by 12.0 (a sleeve wall < 1.50) must FAIL the sleeve check.
Usage: PY c31z11.py KIT_OUT OUT [--ctl KIT_OUT_OLD] [--g4-from BASE_KIT]
  --g4-from (F8-LIFT D-C31-F8-4): a post-stage kit without kit_gates.json (run78kitS = run76kit + c31stand) quotes the base kit's
            construction G4 only when the grooves and the seam-face sections equal the base's; controls: --ctl kit as the base
            (both legs, and the seam-face leg alone) must FAIL.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import Point, Polygon

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402

LIM_MID, LIM_S, LIM_SLEEVE, LIM_ROOT, LIM_GROOVE = 0.05, 210.0, 1.50, 1.80, 3.0
X0 = G.X_CUT
LINES, NBAD = [], [0, 0]


def out(s):
    print(s)
    LINES.append(s)


def gate(name, ok, d):
    out(f"GATE {name}: {'PASS' if ok else 'FAIL'} {d}")
    NBAD[0] += 0 if ok else 1
    return ok


def control(name, failed, d):
    out(f"CONTROL {name}: {'FAIL -> NEGATIVE CONTROL OK' if failed else 'PASS -> NEGATIVE CONTROL BAD'} {d}")
    NBAD[1] += 0 if failed else 1


def load_x(paths):
    """Colour bodies as Manifolds with axes cycled (x, y, z) -> (y, z, x): slice(h) is then the section at x = h in (y, z).
    Kept separate: the section is the shapely union of the per-body sections (closes float32 seams between abutting colours)."""
    ms = []
    for p in paths:
        t = trimesh.load(p, process=True)
        v = np.asarray(t.vertices)[:, [1, 2, 0]]
        ms.append(G.from_arrays(v, np.asarray(t.faces)))
    return ms


def section(ms, x, eps=2e-3, fill=None):
    """(outer polygons, hole polygons) of the union of the per-body sections at x (holes as filled polygons)."""
    from shapely.ops import unary_union
    from shapely.geometry import MultiPolygon
    parts = []
    for m in ms:
        rings = [np.asarray(r, float) for r in m.slice(x).to_polygons()]
        outer = [Polygon(r) for r in rings if len(r) > 2 and Polygon(r).exterior.is_ccw]
        holes = [Polygon(r) for r in rings if len(r) > 2 and not Polygon(r).exterior.is_ccw]
        g = unary_union(outer) if outer else None
        if g is not None and holes:
            g = g.difference(unary_union(holes))
        if g is not None:
            parts.append(g)
    if not parts:
        return [], []
    if fill is not None:
        parts.append(fill)
    u = unary_union(parts).buffer(eps, join_style=2).buffer(-eps, join_style=2)
    polys_ = list(u.geoms) if isinstance(u, MultiPolygon) else [u]
    polys_ = [q for q in polys_ if q.area > 1e-3]
    return [Polygon(q.exterior) for q in polys_], [Polygon(r) for q in polys_ for r in q.interiors]


def sec_moduli(poly):
    c = np.asarray(poly.exterior.coords)
    cx, cy = poly.centroid.x, poly.centroid.y
    y, z = c[:, 0] - cx, c[:, 1] - cy
    a = y[:-1] * z[1:] - y[1:] * z[:-1]
    iyy = abs(np.sum((z[:-1] ** 2 + z[:-1] * z[1:] + z[1:] ** 2) * a) / 12)
    izz = abs(np.sum((y[:-1] ** 2 + y[:-1] * y[1:] + y[1:] ** 2) * a) / 12)
    return iyy / np.abs(z).max(), izz / np.abs(y).max()


def measure(kit, male=None, rv=None):
    stl = Path(kit) / "stl"
    fore = load_x(sorted(stl.glob("Fuselage_Fore_*.stl")))
    aft = load_x(sorted(stl.glob("Fuselage_Aft_*.stl")))
    so, _ = section(fore, X0 - 0.05)
    big = max(so, key=lambda p: p.area)
    zmin, zmax = big.bounds[1], big.bounds[3]
    mid = (zmin + zmax) / 2
    mid_y = (big.bounds[0] + big.bounds[2]) / 2               # D-C31b-PRED-Z11: barrel lateral mid (same section)
    if male is None:
        mo, _ = section(fore, X0 + 9.0)
        male_p = max(mo, key=lambda p: p.area)
    else:
        male_p = male
    key_z = (male_p.bounds[1] + male_p.bounds[3]) / 2
    key_y = (male_p.bounds[0] + male_p.bounds[2]) / 2
    # Sx / Sy on every 0.50 slab (slab mid-planes) of the male in the built mesh
    s_rows = []
    for k in range(int(G.KEY_LEN / 0.5)):
        x = X0 + 0.25 + 0.5 * k
        mo, _ = section(fore, x) if male is None else ([male], [])
        p = max([q for q in mo if q.contains(Point(key_y, key_z))] or mo, key=lambda q: q.area)
        sx, sy = sec_moduli(p)
        s_rows.append((round(x - X0, 2), round(sx, 1), round(sy, 1)))
    # sleeve: receiver hole to the aft body's outside / other holes, every 0.50 slab over the receiver depth
    sl_rows = []
    for k in range(int(G.REC_DEPTH / 0.5)):
        x = X0 + 0.25 + 0.5 * k
        xv = X0 + G.REC_DEPTH - 0.9                  # ruled O1.2 vent (receiver floor -> belly): column filled for the sleeve
        vent = abs(x - xv) < G.VENT_D / 2 + 0.05
        vy = G.KEY_Y                                 # C31b: the vent follows the one-way key (KEY_Y)
        fill = (Polygon([(vy - G.VENT_D / 2 - .01, -50), (vy + G.VENT_D / 2 + .01, -50), (vy + G.VENT_D / 2 + .01, key_z - G.KEY_H / 2),
                         (vy - G.VENT_D / 2 - .01, key_z - G.KEY_H / 2)]) if vent else None)
        ao, ah = section(aft, x, fill=fill)
        if fill is not None:
            ao = [Polygon(q.exterior.coords) for q in ao]
        rings = [p for p in ah if p.contains(Point(G.KEY_Y, key_z))]
        if rv is not None:
            rings = [rv]
        if not rings:
            sl_rows.append((round(x - X0, 2), None))
            continue
        rec = max(rings, key=lambda p: p.area)
        others = [p.exterior for p in ao] + [p.exterior for p in ah if not p.equals(rec) and not rec.contains(p)]
        d = min(rec.exterior.distance(o) for o in others) if others else None
        sl_rows.append((round(x - X0, 2), None if d is None else round(d, 3)) + (("vent column filled",) if vent else ()))
    # root: male profile to the fore body's outside over x0 - 2.0 .. x0
    rt_rows = []
    for x in np.arange(X0 - 1.75, X0, 0.5):
        fo, fh = section(fore, x)
        body = max(fo, key=lambda p: p.area)
        d = min([body.exterior.distance(male_p.exterior)] + [h.exterior.distance(male_p.exterior) for h in fh])
        rt_rows.append((round(x - X0, 2), round(d, 3)))
    return dict(seam_x=round(X0, 4), barrel_z=[round(zmin, 4), round(zmax, 4)], mid=round(mid, 4), key_z_mesh=round(key_z, 4),
                key_y_mesh=round(key_y, 4), mid_y=round(mid_y, 4), key_y_const=G.KEY_Y, key_z_const=G.KEY_Z, walls=[round(male_p.bounds[1] - zmin, 3), round(zmax - male_p.bounds[3], 3)],
                s_rows=s_rows, min_Sx=min(r[1] for r in s_rows), min_Sy=min(r[2] for r in s_rows),
                sleeve_rows=sl_rows, min_sleeve=min([r[1] for r in sl_rows if r[1] is not None] or [None]) if any(r[1] is not None for r in sl_rows) else None,
                sleeve_missing=sum(r[1] is None for r in sl_rows), root_rows=rt_rows, min_root=min(r[1] for r in rt_rows))


def verdict(m):
    ok_mid = (abs(m["key_z_mesh"] - m["mid"]) <= LIM_MID and abs(m["key_z_const"] - m["mid"]) <= LIM_MID
              and abs(m["key_y_mesh"] - m["mid_y"]) <= LIM_MID and abs(m["key_y_const"] - m["mid_y"]) <= LIM_MID)   # D-C31b-PRED-Z11
    ok_s = m["min_Sx"] >= LIM_S and m["min_Sy"] >= LIM_S
    ok_sl = m["min_sleeve"] is not None and m["sleeve_missing"] == 0 and m["min_sleeve"] >= LIM_SLEEVE
    ok_rt = m["min_root"] >= LIM_ROOT
    return ok_mid, ok_s, ok_sl, ok_rt


def g4_from(kit, base, tol=1e-3, grooves=True):
    """F8-LIFT D-C31-F8-4: a post-stage kit (c31stand: Stand + Fore socket booleans, no kit_gates.json) quotes the construction G4
    of its base kit only if (a) the grooves (the G4 groove_min input) equal the base's and (b) the seam sections (fore X0 - 0.05,
    the male at X0 + 9.0, aft X0 + 0.05 with the receiver hole) equal the base's (symmetric difference <= 1e-3 mm2).
    Returns (G4 lines or [], reason)."""
    from shapely.ops import unary_union
    gk = json.loads((kit / "geometry.json").read_text()).get("grooves")
    gb = json.loads((base / "geometry.json").read_text()).get("grooves")
    if grooves and gk != gb:
        return [], f"--g4-from {base.name}: grooves differ from the kit's"
    sd = []
    for grp, x in (("Fore", X0 - 0.05), ("Fore", X0 + 9.0), ("Aft", X0 + 0.05)):
        rg = []
        for k in (kit, base):
            o, h = section(load_x(sorted((k / "stl").glob(f"Fuselage_{grp}_*.stl"))), x)
            rg.append(unary_union(o).difference(unary_union(h)) if h else unary_union(o))   # holes (receiver) count
        sd.append(round(rg[0].symmetric_difference(rg[1]).area, 6))
    if max(sd) > tol:
        return [], f"--g4-from {base.name}: seam-face sections differ (sym. diff fore/male/aft {sd} mm2 > {tol})"
    return (json.loads((base / "kit_gates.json").read_text()).get("lines", []),
            f"{base.name}/kit_gates.json (grooves equal; seam-face sym. diff fore/male/aft {sd} mm2)")


def g4_source(kit):
    p = kit / "kit_gates.json"
    if p.exists():
        return json.loads(p.read_text()).get("lines", []), f"{kit.name}/kit_gates.json"
    if "--g4-from" not in sys.argv:
        return [], "kit_gates.json missing and no --g4-from"
    return g4_from(kit, Path(sys.argv[sys.argv.index("--g4-from") + 1]))


def main():
    kit, od = Path(sys.argv[1]), Path(sys.argv[2])
    od.mkdir(parents=True, exist_ok=True)
    R = {"gate": "Z11-KEY", "ruling": "FINAL-J J-9c", "kit": str(kit), "manifest_sha256": os.environ.get("C31_CASE_SHA")}
    m = measure(kit)
    R["design"] = m
    ok_mid, ok_s, ok_sl, ok_rt = verdict(m)
    g4src = g4_source(kit)
    R["g4_source"] = g4src[1]
    g4 = [ln for ln in g4src[0] if "G4 split" in ln and ln.startswith("GATE")]
    import re
    mm = re.search(r'"groove_min": \[?([0-9.]+)', g4[0]) if g4 else None
    gm = float(mm.group(1)) if mm else None
    ok_gr = bool(g4) and "PASS" in g4[0] and gm is not None and gm >= LIM_GROOVE
    dz = max(abs(m["key_z_mesh"] - m["mid"]), abs(m["key_z_const"] - m["mid"]))
    dy = max(abs(m["key_y_mesh"] - m["mid_y"]), abs(m["key_y_const"] - m["mid_y"]))
    gate("Z11-KEY centre (J-9c)", ok_mid, f"seam x {m['seam_x']}: barrel z {m['barrel_z']} mid {m['mid']}; KEY_Z const {m['key_z_const']}, "
         f"male centre in mesh z {m['key_z_mesh']} (y {m['key_y_mesh']}); |d| {dz:.4f} {'<=' if dz <= LIM_MID else '>'} {LIM_MID}; "
         f"barrel y mid {m['mid_y']}, KEY_Y const {m['key_y_const']}: |d_y| {dy:.4f} {'<=' if dy <= LIM_MID else '>'} {LIM_MID}; "
         f"walls below/above {m['walls']}")
    gate("Z11-KEY Sx/Sy every 0.50 slab 0..18.0 (CAD)", ok_s, f"min Sx {m['min_Sx']} min Sy {m['min_Sy']} (>= {LIM_S}) over {len(m['s_rows'])} slabs")
    gate("Z11-KEY sleeve >= 1.50 (receiver depth) / >= 1.80 at the root", ok_sl and ok_rt,
         f"receiver-to-outside min {m['min_sleeve']} over {len(m['sleeve_rows'])} slabs (missing {m['sleeve_missing']}); root min {m['min_root']}")
    gate("Z11-KEY grooves >= 3.0 away (kit G4)", ok_gr, f"{g4[0][:200] if g4 else 'G4 line missing'}; groove_min {gm}; source {g4src[1]}")
    if "--g4-from" in sys.argv and not (kit / "kit_gates.json").exists():
        # F8-LIFT D-C31-F8-4 control: a base kit with other fuselage grooves / seam faces (run59kit, built at KEY_Z 34.0125) must FAIL
        cb = Path(sys.argv[sys.argv.index("--ctl") + 1]) if "--ctl" in sys.argv else None
        if cb is not None:
            lc, sc = g4_from(kit, cb)
            control(f"Z11-KEY-c G4 source: --g4-from {cb.name} (other grooves / seam faces)", not lc, sc)
            lc, sc = g4_from(kit, cb, grooves=False)
            control(f"Z11-KEY-c G4 source: --g4-from {cb.name}, seam-face leg alone (grooves check skipped)", not lc, sc)
    R["pass"] = dict(mid=bool(ok_mid), s=bool(ok_s), sleeve=bool(ok_sl and ok_rt), grooves=bool(ok_gr))
    # controls
    from shapely.geometry import Polygon as P_
    neck = P_(G.hex_profile(12.0, 15.2, top=G.KEY_FLAT))      # D-C31b-KEY1W: the literal C30 neck (symmetric 0.8 flats)
    sxn, syn = sec_moduli(neck)
    control("Z11-KEY-c Sx/Sy: the C30 G12 1.0 neck (12.0 x 15.2 section at x0 + 15)", not (sxn >= LIM_S and syn >= LIM_S),
            f"Sx {sxn:.1f} Sy {syn:.1f}")
    kn = (190.0 / G.hex_section_props()["Sx"]) ** (1 / 3)      # D-C31b-KEY1W: the shipped (asymmetric) section scaled to CAD Sx 190
    neck2 = P_(G.hex_profile(G.KEY_W * kn, G.KEY_H * kn))
    sxn, syn = sec_moduli(neck2)
    control(f"Z11-KEY-c Sx/Sy: the shipped key section scaled x{kn:.4f} to Sx 190 ({G.KEY_W * kn:.2f} x {G.KEY_H * kn:.2f})",
            not (sxn >= LIM_S and syn >= LIM_S), f"Sx {sxn:.1f} Sy {syn:.1f}")
    rvp = P_(np.asarray(G.hex_profile(off=G.REC_GAP + 12.0)) + [0.0, m["key_z_mesh"]])
    ms = measure(kit, rv=rvp)
    control("Z11-KEY-c sleeve: receiver void grown by 12.0", not (ms["min_sleeve"] is not None and ms["min_sleeve"] >= LIM_SLEEVE),
            f"min sleeve {ms['min_sleeve']}")
    if "--ctl" in sys.argv:
        old = Path(sys.argv[sys.argv.index("--ctl") + 1])
        mo = measure(old)
        mo["key_z_const"] = mo["key_z_mesh"]
        R["ctl_old"] = mo
        ok = abs(mo["key_z_mesh"] - mo["mid"]) <= LIM_MID
        control(f"Z11-KEY-c old KEY_Z (mesh {old.name})", not ok,
                f"male centre z {mo['key_z_mesh']} vs mid {mo['mid']}: |d| {abs(mo['key_z_mesh'] - mo['mid']):.4f} (ruled 34.0125, +0.856); walls {mo['walls']}")
    out(f"SUMMARY c31z11: gate fails {NBAD[0]}, controls passing (BAD) {NBAD[1]}")
    R["lines"] = LINES
    (od / "c31z11.json").write_text(json.dumps(R, indent=1))
    sys.exit(1 if NBAD[0] or NBAD[1] else 0)


if __name__ == "__main__":
    main()
