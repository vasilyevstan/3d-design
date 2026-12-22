"""C30 gate G7 MOTION/STANCE on the EXPORTED installed meshes (FINAL-F FF10 C09), both hands, no procedural substitution.

Inputs are the shipped RUN/stl meshes by name: Gear_{L,R}_{Wing,Body}_1 (leg), _2 (truck), _3 (tyres); Gear_Nose_2 (nose tyres); every
other non-Stand STL within 20 mm of a unit is an installed airframe/other-gear obstacle.  Each mesh is mapped into its unit frame
(c30geo.unit_info: pivot at the origin, u fwd, v outboard, with that hand's reflection).

Match (gate, mesh-derived):
  positional - leg eye bore centre (section v 0) and truck cheek bore centres (sections v +-1.25) at the nominal pivot within 0.010;
               4 tyres: outer tread at |u| = TANDEM + TYRE_R, v centre +-MAIN_DUAL, top at axle + TYRE_R, each within 0.010;
  handed     - leg inboard flat at v = -LUG_HALF (+-0.005) with the leg body outboard (v max >= LUG_HALF + 1.0);
               L and R unit-frame meshes coincide (symmetric difference <= 0.010 mm3 per part);
               role check: leg key top > 10, truck top <= 3.0, 4 tyre components.
Sweep (per unit, both hands): truck + tyres rotated about the pivot 0 -> climb in 0.5 deg steps; sampled min gap to every NON-mating
  solid (leg above the mesh-measured oleo start z_os: oleo, torque web, leaf/tongue, shoulder, key; airframe; other gear) >= 0.185
  (G7_CLEAR in c30geo is the nominal reserve; the gate stays 0.185); continuous bound = sampled - R*rad(0.5)/2 with
  R = max(8.0, measured max truck radius) >= 0.15; no truck/neck intersection inside the travel; stops 0 +-1 and climb +-1.
  EPS = 1e-9 is float equality only (no material allowance).
Stance: the 18 exported tyre components (black STLs) within +-0.10 of the table plane, spread <= 0.12.
Controls (must FAIL): gear (all three L wing STLs) translated +1.00 in Z; a wrong-hand truck (L wing truck + tyres mirrored fore/aft
  about the pivot - same volume); stop lands removed; nose leg C29 x S (-0.883) on the exported nose tyres; a stop moved 3 deg.
CLI: c30g7.py RUN OUT_JSON [--project=PJ] [--slice-json=SJ]   (writes OUT_JSON and OUT_JSON .manifest.json)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c30geo as G  # noqa: E402
import c30manifest as MF  # noqa: E402

R8 = 8.0
STEP = 0.5
SAMPLE_MIN, CONT_MIN = 0.185, 0.15
EPS = 1e-9
POS_TOL, FLAT_TOL, SYM_TOL = 0.010, 0.005, 0.010
MAINS = ("Gear_L_Wing", "Gear_R_Wing", "Gear_L_Body", "Gear_R_Body")
SW = ((1., 0., 0., 0.), (0., 0., 1., 0.), (0., 1., 0., 0.))     # (u, v, w) -> (u, w, v): slice along v
OUT = {"gates": {}, "controls": {}}
_TM = {}


def stl(run, name):
    p = run / "stl" / name
    if p not in _TM:
        _TM[p] = trimesh.load(p, process=True)
    return _TM[p]


def find(run, prefix):
    """{1: path, 2: path, ...} for the exported parts of a gear group (by exact group name + index)."""
    out = {}
    for p in (run / "stl").glob(prefix + "_*.stl"):
        k = p.stem[len(prefix) + 1:].split("_")[0]
        if k.isdigit():
            out[int(k)] = p.name
    return out


def to_unit(tm, g, dz=0.0):
    u = G.unit_info(g)
    v = np.asarray(tm.vertices, float) + (0, 0, dz)
    v = G.from_aircraft_pts(v, u["X"], u["Y"], u["Z0"], u["o"])
    f = np.asarray(tm.faces, np.int64)
    if u["o"] > 0:
        f = f[:, ::-1]
    return G.from_arrays(v, f)


def unit_parts(run, g, dz=None):
    """Exported leg / truck / tyres of unit g in its unit frame.  dz: {index: z shift} (control only)."""
    fs = find(run, g)
    dz = dz or {}
    return {k: to_unit(stl(run, fs[k]), g, dz.get(k, 0.0)) for k in sorted(fs)}, fs


def airframe_unit(run, g, dz_parts=None):
    u = G.unit_info(g)
    parts = []
    for p in sorted((run / "stl").glob("*.stl")):
        if p.name.startswith(g + "_") or p.name.startswith("Stand"):
            continue
        tm = stl(run, p.name)
        lo, hi = tm.bounds
        if hi[0] < u["X"] - 20 or lo[0] > u["X"] + 20 or hi[1] < u["Y"] - 20 or lo[1] > u["Y"] + 20:
            continue
        m = to_unit(tm, g, (dz_parts or {}).get(p.name, 0.0))
        if not m.is_empty():
            parts.append((p.name, m))
    return parts


def bore_centre(m, v):
    cs = m.transform(SW).slice(v)
    best = None
    for ring in cs.to_polygons():
        r = np.asarray(ring)
        lo, hi = r.min(0), r.max(0)
        if lo[0] < 0 < hi[0] and lo[1] < 0 < hi[1] and (hi - lo).max() < 3.0:
            best = (float((lo[0] + hi[0]) / 2), float(lo[1] + (hi[0] - lo[0]) / 2), float((hi[0] - lo[0]) / 2))
    return best


def match(parts, ref=None):
    """Positional + handed + role match of one unit's exported parts (mesh-derived)."""
    leg, truck, tyre = parts.get(1), parts.get(2), parts.get(3)
    r, bad = {}, []
    if leg is None or truck is None or tyre is None:
        return dict(ok=False, bad=["missing part"]), None
    lb = leg.bounding_box(); tb = truck.bounding_box()
    r["roles"] = dict(leg_top=round(lb[5], 4), truck_top=round(tb[5], 4))
    if not (lb[5] > 10 and tb[5] <= 3.0):
        bad.append("roles")
    bl = bore_centre(leg, 0.0)
    bt = [bore_centre(truck, s * 1.25) for s in (-1, 1)]
    r["pivot"] = dict(leg=bl, truck=bt)
    for b in [bl] + bt:
        if b is None or abs(b[0]) > POS_TOL or abs(b[1]) > POS_TOL:
            bad.append("pivot")
            break
    v, f = G.mesh_arrays(tyre)
    tm = trimesh.Trimesh(v, f, process=True)
    comps = tm.split(only_watertight=False)
    # outer tread extreme |u| = TANDEM + TYRE_R (the inner tread faces are trimmed in the build), v centre, top w = axle + TYRE_R
    cen = sorted((round(float(c.bounds[1][0] if c.bounds[1][0] > -c.bounds[0][0] else c.bounds[0][0]), 4),
                  round(float((c.bounds[0][1] + c.bounds[1][1]) / 2), 4), round(float(c.bounds[1][2]), 4)) for c in comps)
    want = sorted((su * (G.TANDEM + G.TYRE_R), sv * G.MAIN_DUAL, -G.PIVOT_ABOVE_AXLE + G.TYRE_R) for su in (-1, 1) for sv in (-1, 1))
    r["tyres"] = cen
    if len(cen) != 4 or any(max(abs(a - b) for a, b in zip(c, w)) > POS_TOL for c, w in zip(cen, want)):
        bad.append("tyres")
    r["leg_v"] = (round(lb[1], 4), round(lb[4], 4))
    if abs(lb[1] + G.LUG_HALF) > FLAT_TOL or lb[4] < G.LUG_HALF + 1.0:
        bad.append("leg hand (inboard flat)")
    if ref is not None:
        sd = {}
        for k in (1, 2, 3):
            a, b = parts[k], ref[k]
            sd[k] = round((a - b).volume() + (b - a).volume(), 5)
        r["LR_symdiff"] = sd
        if max(sd.values()) > SYM_TOL:
            bad.append("L/R handed coincidence")
    vv, _ = G.mesh_arrays(truck + tyre)
    r["max_radius"] = round(float(np.hypot(vv[:, 0], vv[:, 2]).max()), 5)
    r["bad"] = bad
    r["ok"] = not bad
    return r, (truck + tyre)


def z_os_mesh(leg):
    v, _ = G.mesh_arrays(leg)
    m = (v[:, 0] < -1.001) & (v[:, 2] > 2.05)
    return float(v[m, 2].min())


def stop_angle(truck, neck, sign, start, lim=12.0, dstep=0.1):
    a = start
    while abs(a - start) <= lim:
        x = truck.rotate((0, -a, 0)) ^ neck
        if not x.is_empty() and x.volume() > 1e-4:
            return round(a, 2)
        a += sign * dstep
    return None


def sweep(g, whole, stop_body, leg, air, climb):
    z_os = z_os_mesh(leg)
    nonmating = leg ^ G.box(-10, 10, -10, 10, z_os, 60)
    neck = leg ^ G.box(-10, 10, -10, 10, -10, z_os)
    worst = (1e9, None, None)
    rows, inner = [], []
    n = int(round(climb / STEP))
    for i in range(n + 1):
        a = i * STEP
        t = whole.rotate((0, -a, 0))
        gl = t.min_gap(nonmating, 3.0)
        ga = [(t.min_gap(m, 3.0), nm) for nm, m in air]
        gmin = min(ga) if ga else (3.0, None)
        nm = min(gl, gmin[0])
        rows.append((a, round(gl, 6), round(gmin[0], 6)))
        if nm < worst[0]:
            worst = (nm, a, "leg" if gl <= gmin[0] else gmin[1])
        if 0 < a < climb:
            x = stop_body.rotate((0, -a, 0)) ^ neck
            if not x.is_empty() and x.volume() > 1e-4:
                inner.append(a)
    vv, _ = G.mesh_arrays(whole)
    R = max(R8, float(np.hypot(vv[:, 0], vv[:, 2]).max()))
    chord = R * math.radians(STEP) / 2.0
    s0 = stop_angle(stop_body, neck, -1, 0.0)
    s1 = stop_angle(stop_body, neck, +1, climb)
    ok = (worst[0] >= SAMPLE_MIN - EPS and worst[0] - chord >= CONT_MIN - EPS and not inner and s0 is not None and s1 is not None
          and abs(s0) <= 1.0 and abs(s1 - climb) <= 1.0)
    return dict(unit=g, climb=climb, z_os_mesh=round(z_os, 4), sampled_min=round(worst[0], 6), sampled_min_raw=repr(worst[0]),
                at_deg=worst[1], against=worst[2], chord_R=round(R, 4), continuous_bound=round(worst[0] - chord, 6),
                continuous_bound_actual_R=round(worst[0] - float(np.hypot(vv[:, 0], vv[:, 2]).max()) * math.radians(STEP) / 2, 6),
                inner_neck_hits=inner, stop_low_deg=s0, stop_high_deg=s1, ok=bool(ok), sweep=rows)


def unit_eval(run, g, parts, ref=None, air_dz=None, label=""):
    m, whole = match(parts, ref)
    climb = G.UNITS[g]["climb"]
    air = airframe_unit(run, g, air_dz)
    s = sweep(g, whole, parts[2] + parts[3], parts[1], air, climb) if whole is not None else dict(ok=False)
    return dict(match=m, sweep=s, ok=bool(m["ok"] and s["ok"]))


def stance(run, dz=None):
    """18 exported tyre components: bottoms within +-0.10 of G.TABLE_Z, spread <= 0.12.  dz: {stl name: z shift} (controls)."""
    z = {}
    for g in ("Gear_Nose",) + MAINS:
        fs = find(run, g)
        k = max(fs)                                   # the black tyre STL is the last index of every group
        if "Blue black" not in fs[k]:
            z[g] = ["tyre STL not found"]
            continue
        tm = stl(run, fs[k])
        if dz and fs[k] in dz:
            tm = tm.copy(); tm.apply_translation((0, 0, dz[fs[k]]))
        z[g] = sorted(float(c.bounds[0][2]) for c in tm.split(only_watertight=False))
    allz = np.array([q for v in z.values() for q in v if isinstance(q, float)])
    dev = allz - G.TABLE_Z
    ok = len(allz) == 18 and float(np.abs(dev).max()) <= 0.10 and float(allz.max() - allz.min()) <= 0.12
    return dict(n=int(len(allz)), max_abs_dev=round(float(np.abs(dev).max()), 7), spread=round(float(allz.max() - allz.min()), 7),
                per_unit={k: [round(q, 7) for q in v] if all(isinstance(q, float) for q in v) else v for k, v in z.items()}, ok=bool(ok))


def line(name, r):
    s, m = r["sweep"], r["match"]
    return (f"{name}: match {'OK' if m['ok'] else 'FAIL ' + str(m['bad'])} (pivot leg {tuple(round(q, 6) for q in m['pivot']['leg'][:2]) if m.get('pivot', {}).get('leg') else None}"
            f", L/R symdiff {m.get('LR_symdiff')}); sweep 0->{s.get('climb')}: sampled min {s.get('sampled_min')} @ {s.get('at_deg')} deg vs "
            f"{s.get('against')} (>= {SAMPLE_MIN}), continuous {s.get('continuous_bound')} (R {s.get('chord_R')}; actual-R "
            f"{s.get('continuous_bound_actual_R')}) (>= {CONT_MIN}), inner neck hits {s.get('inner_neck_hits')}, stops {s.get('stop_low_deg')} / "
            f"{s.get('stop_high_deg')}: {'PASS' if r['ok'] else 'FAIL'}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    run, out = Path(args[0]), Path(args[1])
    man = MF.Manifest("G7", project=opt.get("project"), slice_json=opt.get("slice-json"), run=run)
    b_ok, b_probs = man.bind()
    print(f"INPUT binding (manifest): {'OK' if b_ok else 'FAIL'} {b_probs}")
    P = {g: unit_parts(run, g)[0] for g in MAINS}
    res = {}
    for g in MAINS:
        other = g.replace("_L_", "_R_") if "_L_" in g else g.replace("_R_", "_L_")
        res[g] = unit_eval(run, g, P[g], ref=P[other])
        OUT["gates"][f"G7-{g}"] = res[g]
        print("GATE G7 " + line(g, res[g]))
    st = stance(run)
    OUT["gates"]["G7-stance"] = st
    print(f"GATE G7 stance (exported tyre STLs): {st['n']} tyre bottoms, max |dev| {st['max_abs_dev']} (<= 0.10), spread {st['spread']} "
          f"(<= 0.12): {'PASS' if st['ok'] else 'FAIL'}")
    # ---------------- controls
    ctl = {}
    g = "Gear_L_Wing"
    fs = find(run, g)
    Pz, _ = unit_parts(run, g, dz={k: 1.0 for k in fs})
    c = unit_eval(run, g, Pz, ref=P["Gear_R_Wing"])
    cs = stance(run, dz={fs[k]: 1.0 for k in fs})
    c["stance"] = {k: v for k, v in cs.items() if k != "per_unit"}
    c["ok"] = bool(c["ok"] and cs["ok"])
    ctl["gear_L_Wing_+1.00_Z"] = c
    print(f"CONTROL gear (3 Gear_L_Wing STLs) translated +1.00 Z: match bad {c['match']['bad']}, sweep {'PASS' if c['sweep']['ok'] else 'FAIL'} "
          f"(inner hits {len(c['sweep'].get('inner_neck_hits', []))}, stops {c['sweep'].get('stop_low_deg')}/{c['sweep'].get('stop_high_deg')}), "
          f"stance max|dev| {cs['max_abs_dev']} -> {'NEGATIVE CONTROL OK' if not c['ok'] else 'CONTROL DID NOT FAIL'}")
    wh = dict(P[g])
    wh[2] = P[g][2].mirror((1, 0, 0)); wh[3] = P[g][3].mirror((1, 0, 0))
    c = unit_eval(run, g, wh, ref=P["Gear_R_Wing"])
    c["volumes"] = (round(P[g][2].volume(), 4), round(wh[2].volume(), 4))
    ctl["wrong_hand_truck_L_Wing"] = c
    print(f"CONTROL wrong-hand truck (L wing truck+tyres mirrored fore/aft about the pivot, volume {c['volumes'][0]} = {c['volumes'][1]}): "
          f"match bad {c['match']['bad']} (L/R symdiff {c['match'].get('LR_symdiff')}), sweep inner hits {len(c['sweep'].get('inner_neck_hits', []))}, "
          f"stops {c['sweep'].get('stop_low_deg')}/{c['sweep'].get('stop_high_deg')} -> {'NEGATIVE CONTROL OK' if not c['ok'] else 'CONTROL DID NOT FAIL'}")
    gb = "Gear_L_Body"
    t_ns, ty_ns, _ = G.truck30("body", bore=1.78, stops=False, keep_parts=True)
    pr = dict(P[gb]); pr[2], pr[3] = t_ns, ty_ns
    s = sweep(gb, t_ns + ty_ns, t_ns + ty_ns, P[gb][1], airframe_unit(run, gb), G.UNITS[gb]["climb"])
    ctl["stop_lands_removed_L_Body"] = {k: v for k, v in s.items() if k != "sweep"}
    print(f"CONTROL stop lands removed (L body truck, exported leg): stop low {s['stop_low_deg']} -> "
          f"{'NEGATIVE CONTROL OK' if not s['ok'] else 'CONTROL DID NOT FAIL'}")
    _, _, ni = G.nose30(oleo="slim", extend=True)
    _, _, nc = G.nose30(oleo="slim", extend=False)
    dz = round(nc["H"] - ni["H"], 4)
    fn = find(run, "Gear_Nose")
    c2 = stance(run, dz={fn[max(fn)]: dz})
    ctl["nose_leg_minus_0883"] = dict(dz=dz, **c2)
    print(f"CONTROL nose leg C29 x S (exported nose tyres dz {dz:+.3f}): max |dev| {c2['max_abs_dev']}, spread {c2['spread']} -> "
          f"{'NEGATIVE CONTROL OK' if not c2['ok'] else 'CONTROL DID NOT FAIL'}")
    clim = G.UNITS[gb]["climb"]
    G.UNITS["Gear_L_Body"]["climb"] = clim + 3.0
    t3, ty3, _ = G.truck30("body", bore=1.78, keep_parts=True)
    G.UNITS["Gear_L_Body"]["climb"] = clim
    s = sweep(gb, t3 + ty3, t3 + ty3, P[gb][1], airframe_unit(run, gb), clim)
    s["ok"] = bool(s["ok"] and s["stop_high_deg"] is not None and abs(s["stop_high_deg"] - clim) <= 1.0)
    ctl["stop_moved_3deg_L_Body"] = {k: v for k, v in s.items() if k != "sweep"}
    print(f"CONTROL L body climb stop moved +3 deg: stop high {s['stop_high_deg']} vs {clim} +-1 -> "
          f"{'NEGATIVE CONTROL OK' if not s['ok'] else 'CONTROL DID NOT FAIL'}")
    OUT["controls"] = {k: ({kk: vv for kk, vv in v.items() if kk != "sweep"} if isinstance(v, dict) else v) for k, v in ctl.items()}
    for v in OUT["controls"].values():
        if isinstance(v.get("sweep"), dict):
            v["sweep"] = {kk: vv for kk, vv in v["sweep"].items() if kk != "sweep"}
    gate_ok = all(v["ok"] for v in OUT["gates"].values()) and b_ok
    ctl_ok = all(not v["ok"] for v in ctl.values())
    OUT.update(gate=bool(gate_ok), controls_fail=bool(ctl_ok), binding=dict(ok=b_ok, problems=b_probs))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(OUT, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    man.write(out.with_suffix(".manifest.json"), result=dict(gate=bool(gate_ok), controls_fail=bool(ctl_ok)))
    print(f"G7 {'PASS' if gate_ok else 'FAIL'}; controls {'all FAIL (OK)' if ctl_ok else 'NOT all failing'}")
    sys.exit(0 if gate_ok and ctl_ok else 1)


if __name__ == "__main__":
    main()
