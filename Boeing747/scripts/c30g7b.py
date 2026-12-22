"""C30 gate G7b TYRE-ONLY STANCE (FINAL-F FF5 d, first bullet) on the EXPORTED installed STLs, both hands.

Every connected component of every installed STL (Stand excluded) is classified:
  tyre = a component of a black Gear_* STL that also has the tyre signature (z extent 2*TYRE_R - TYRE_FLAT = 5.600 +-0.05,
         y extent TYRE_W = 2.030 +-0.05, x extent 5.70..5.90).  A black component without the signature is NOT a tyre.
  non-tyre = everything else (white truck, keel, cheeks, legs, nose oleo/piston, airframe, other gear).
Table = mean of the 18 tyre contacts (component min z).
Gate: 18 tyres, contact spread 0 (<= 1e-6: float32 STL resolution, disclosed); non-tyre min z >= table + 0.80 for every component of the
      main units and every non-gear solid, and >= table + 1.30 for every Gear_Nose component.  EPS 1e-6 (float32 export) on both bounds.
Also reported: non-tyre triangles lying in the table plane (|z - table| <= 1e-4) and their XY area per unit (C16: 4 x 6.858 + 2.268 mm2).
Controls (each must FAIL):
  run4 STLs (--control-run, the C16 keel lands and nose piston at the table);
  0.26 clip without the aid: the control run's non-tyre gear solids clipped 0.26 above the table (C16);
  own-run lowered: every non-tyre gear STL of RUN translated -0.10 in z (mains 0.70, nose 1.25 when RUN is at the ruled +0.80/+1.35);
  own-run tyre spread: one main tyre STL of RUN raised 0.001.
CLI: c30g7b.py RUN OUT_JSON [--control-run=RUN4] [--project=PJ] [--slice-json=SJ]
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import c30geo as G  # noqa: E402
import c30manifest as MF  # noqa: E402

MAIN_MIN, NOSE_MIN = 0.80, 1.30
SPREAD_MAX = 1e-6
EPS = 1e-6
SIG_Z = 2 * G.TYRE_R - G.TYRE_FLAT        # 5.600
_TM = {}


def load(p):
    if p not in _TM:
        _TM[p] = trimesh.load(p, process=True)
    return _TM[p]


def components(run, dz=None, clip=None):
    """[(stl name, comp index, trimesh)] over every non-Stand STL.  dz: {name: z shift}; clip: (z_floor, names) keeps z >= floor."""
    out = []
    for p in sorted((Path(run) / "stl").glob("*.stl")):
        if p.name.startswith("Stand"):
            continue
        tm = load(p)
        if dz and p.name in dz:
            tm = tm.copy(); tm.apply_translation((0, 0, dz[p.name]))
        if clip and p.name in clip[1]:
            m = G.from_arrays(np.asarray(tm.vertices, float), np.asarray(tm.faces, np.int64)) ^ G.box(-1e3, 1e3, -1e3, 1e3, clip[0], 1e3)
            v, f = G.mesh_arrays(m)
            tm = trimesh.Trimesh(v, f, process=True)
        for i, c in enumerate(tm.split(only_watertight=False)):
            out.append((p.name, i, c))
    return out


def is_tyre(name, c):
    if not (name.startswith("Gear_") and "Blue black" in name):
        return False
    e = c.bounds[1] - c.bounds[0]
    return abs(e[2] - SIG_Z) <= 0.05 and abs(e[1] - G.TYRE_W) <= 0.05 and 5.70 <= e[0] <= 5.90


def group(name):
    if name.startswith("Gear_Nose"):
        return "Gear_Nose"
    return "_".join(name.split("_")[:3]) if name.startswith("Gear_") else "airframe"


def table_area(c, zt):
    v, f = np.asarray(c.vertices), np.asarray(c.faces)
    m = np.all(np.abs(v[f][:, :, 2] - zt) <= 1e-4, axis=1)
    if not m.any():
        return 0.0
    t = v[f[m]][:, :, :2]
    a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    return float(np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2)


def evaluate(run, dz=None, clip=None):
    comps = components(run, dz, clip)
    tyres = [(n, i, float(c.bounds[0][2])) for n, i, c in comps if is_tyre(n, c)]
    zt = [z for _, _, z in tyres]
    table = float(np.mean(zt)) if zt else float("nan")
    spread = float(max(zt) - min(zt)) if zt else float("nan")
    worst, contacts = {}, {}
    for n, i, c in comps:
        if any(n == a and i == b for a, b, _ in tyres):
            continue
        g = group(n)
        h = float(c.bounds[0][2]) - table
        if g not in worst or h < worst[g][0]:
            worst[g] = (h, n, i)
        a = table_area(c, table)
        if a > 0:
            contacts.setdefault(g, []).append((n, i, round(a, 5)))
    bad = []
    for g, (h, n, i) in worst.items():
        lim = NOSE_MIN if g == "Gear_Nose" else MAIN_MIN
        if h < lim - EPS:
            bad.append(f"{g} {n}#{i} +{h:.6f} < {lim:.2f}")
    if len(tyres) != 18:
        bad.append(f"{len(tyres)} tyres (18)")
    if not spread <= SPREAD_MAX:
        bad.append(f"tyre spread {spread:.3g} > {SPREAD_MAX:g}")
    return dict(n_tyres=len(tyres), table=round(table, 7), table_vs_TABLE_Z=round(table - G.TABLE_Z, 7), spread=spread,
                min_above_table={g: dict(h=round(h, 6), stl=n, comp=i) for g, (h, n, i) in sorted(worst.items())},
                table_contacts=contacts, bad=bad, ok=not bad)


def show(lbl, r):
    gear = {g: v["h"] for g, v in r["min_above_table"].items() if g != "airframe"}
    ca = {g: [a for _, _, a in v] for g, v in r["table_contacts"].items()}
    return (f"{lbl}: {r['n_tyres']} tyres, table {r['table']} (TABLE_Z {r['table_vs_TABLE_Z']:+.1e}), spread {r['spread']:.3g}; non-tyre min z "
            f"above table {gear}, airframe {r['min_above_table'].get('airframe', {}).get('h')}; non-tyre table contacts mm2 {ca}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    run, out = Path(args[0]), Path(args[1])
    crun = Path(opt.get("control-run", run))
    man = MF.Manifest("G7b", project=opt.get("project"), slice_json=opt.get("slice-json"), run=run)
    if "control-run" in opt:
        for p in sorted((crun / "stl").glob("Gear_*.stl")):
            man.control(f"run4:{p.name}", p)
    b_ok, b_probs = man.bind()
    print(f"INPUT binding (manifest): {'OK' if b_ok else 'FAIL'} {b_probs}")
    r = evaluate(run)
    print(f"GATE G7b tyre-only stance (mains >= +{MAIN_MIN:.2f}, nose >= +{NOSE_MIN:.2f}, 18 tyres, spread <= {SPREAD_MAX:g}): "
          f"{'PASS' if r['ok'] else 'FAIL'} {r['bad']}")
    print("  " + show(str(run.name), r))
    ctl = {}
    c = evaluate(crun)
    ctl["run4_stls"] = c
    print(f"CONTROL run4 STLs ({crun}): {'NEGATIVE CONTROL OK' if not c['ok'] else 'CONTROL DID NOT FAIL'} {c['bad']}")
    gear_white = [p.name for p in (crun / "stl").glob("Gear_*.stl") if "Blue black" not in p.name]
    c = evaluate(crun, clip=(c["table"] + 0.26, set(gear_white)))
    ctl["clip_0.26_no_aid"] = c
    print(f"CONTROL 0.26 clip without the aid ({crun.name} white gear clipped at table + 0.26): "
          f"{'NEGATIVE CONTROL OK' if not c['ok'] else 'CONTROL DID NOT FAIL'} {c['bad']}")
    own_white = [p.name for p in (run / "stl").glob("Gear_*.stl") if "Blue black" not in p.name]
    c = evaluate(run, dz={n: -0.10 for n in own_white})
    ctl["own_run_nontyre_lowered_0.10"] = c
    print(f"CONTROL {run.name} non-tyre gear lowered 0.10: {'NEGATIVE CONTROL OK' if not c['ok'] else 'CONTROL DID NOT FAIL'} {c['bad']}")
    one = sorted(p.name for p in (run / "stl").glob("Gear_L_Wing_*Blue black.stl"))[0]
    c = evaluate(run, dz={one: 0.001})
    ctl["own_run_one_tyre_set_raised_0.001"] = c
    print(f"CONTROL {run.name} {one} raised 0.001: {'NEGATIVE CONTROL OK' if not c['ok'] else 'CONTROL DID NOT FAIL'} {c['bad']}")
    ctl_ok = all(not v["ok"] for v in ctl.values())
    gate_ok = r["ok"] and b_ok
    res = dict(gate=bool(gate_ok), result=r, controls={k: {kk: vv for kk, vv in v.items() if kk != "table_contacts"} | {"table_contacts": v["table_contacts"]}
                                                    for k, v in ctl.items()}, controls_fail=bool(ctl_ok), binding=dict(ok=b_ok, problems=b_probs))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=str))
    man.write(out.with_suffix(".manifest.json"), result=dict(gate=bool(gate_ok), controls_fail=bool(ctl_ok)))
    print(f"G7b {'PASS' if gate_ok else 'FAIL'}; controls {'all FAIL (OK)' if ctl_ok else 'NOT all failing'}")
    sys.exit(0 if gate_ok and ctl_ok else 1)


if __name__ == "__main__":
    main()
