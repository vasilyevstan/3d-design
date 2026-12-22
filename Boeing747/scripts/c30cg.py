"""C30 Z7 / B7.1: installed CG from the deposited E of the final P1/P2/P3/P5 G-code.

usage: c30cg.py RUN PROJECT [SLICE_JSON]
Raft, purge (Custom), prime tower, support, brim excluded (P.SKIP_TEST + Brim); J1 key included (part of P1); 4 pins (O1.75 x the
truck pin length) added at the pivots. Body/wing/engine roads are mapped back with the slicer layout (R, offset) and the object's
raft lift; gear objects (print frames) use the CAD centroid of their aircraft-frame twin with the deposited mass.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30paths as P  # noqa: E402

FA = math.pi * 1.75 ** 2 / 4
RHO = 1.24e-3


def deposits(project, layout, plates=(1, 2, 3, 5)):
    out = {}
    j2 = "Joiner" in layout and 4 not in plates     # J2: the joiner rides inside the body (the stand on P4 does not)
    if j2:
        plates = tuple(plates) + (4,)
    for pl in plates:
        R = P.load(project, pl)
        m = ~P.feat_mask(R, P.SKIP_TEST + ("Brim",)) & (R["E"] > 0)
        names = dict(R["names"])
        if not any(names.values()):               # single-object plate: the slicer emits no object labels
            names = {0: next(n for n, l in layout.items() if l["plate"] == pl and not n.startswith("G14"))}
        else:
            m &= R["obj"] > 0
        for k, nm in names.items():
            if not nm or nm not in layout or (j2 and pl == 4 and nm != "Joiner"):
                continue
            s = m & (R["obj"] == k)
            if not s.any():
                continue
            mass = R["E"][s] * FA * RHO
            bx = (R["x0"][s] + R["x1"][s]) / 2; by = (R["y0"][s] + R["y1"][s]) / 2; bz = R["ztop"][s] - R["h"][s] / 2
            lift = float(R["ztop"][s].min() - R["h"][s][R["ztop"][s] == R["ztop"][s].min()][0])   # raft lift
            out[nm] = dict(plate=pl, mass=mass, b=np.column_stack([bx, by, bz - lift]), lift=lift)
    return out


def cg(run, project, slice_json=None, extra=()):
    lay = json.loads(Path(slice_json or Path(run) / "slice_c30_v1.json").read_text())["layout"]
    geo = json.loads((Path(run) / "geometry.json").read_text())
    D = deposits(project, lay)
    M, Mx = 0.0, np.zeros(3)
    rows = {}
    for nm, d in D.items():
        L = lay[nm]
        if nm.startswith(("truck_", "leg_", "nose_")):
            g = nm.split("_", 1)[1]
            feat = "Leg" if nm.startswith(("leg_", "nose_")) else "Truck"
            ms = [trimesh.load(Path(run) / "stl" / p["stl"]) for p in geo["parts"][g]
                  if p["feature"] == feat or (nm.startswith("truck_") and p["feature"] == "Tyres")
                  or (nm.startswith("nose_") and p["feature"] == "Tyres")]
            mm = trimesh.util.concatenate(ms)
            c = mm.center_mass
            m_ = float(d["mass"].sum())
            rows[nm] = (m_, c)
        else:
            Rm, off = np.array(L["rot"]), np.array(L["offset"])
            A = (d["b"] - off) @ Rm                 # aircraft = R^T (b - o)
            m_ = float(d["mass"].sum())
            rows[nm] = (m_, (A * d["mass"][:, None]).sum(0) / m_)
    # pins: 4 x O1.75 x (2 x MAIN_DUAL + tyre width) at each main pivot
    for g in ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing"):
        piv = np.asarray(G.place_unit(G.box(-.01, .01, -.01, .01, -.01, .01), g).bounding_box()).reshape(2, 3).mean(0)
        ln = 2 * G.MAIN_DUAL + G.TYRE_W
        rows["pin_" + g] = (FA * ln * RHO, piv)
    for nm, m_, c in extra:
        rows[nm] = (m_, np.asarray(c, float))
    for nm, (m_, c) in rows.items():
        M += m_; Mx += m_ * np.asarray(c)
    return M, Mx / M, rows


if __name__ == "__main__":
    run, project = Path(sys.argv[1]), Path(sys.argv[2])
    M, C, rows = cg(run, project, sys.argv[3] if len(sys.argv) > 3 else None)
    if len(sys.argv) > 4:
        Path(sys.argv[4]).write_text(json.dumps(dict(mass=M, cg=C.tolist(), flush_into_infill="0 (setting off: with == without)",
                                                     rows={k: [m_, list(map(float, c))] for k, (m_, c) in rows.items()}), indent=1))
    print(f"CG deposited: mass {M:.2f} g, x {C[0]:.3f} y {C[1]:.3f} z {C[2]:.3f}")
    for nm, (m_, c) in sorted(rows.items()):
        print(f"  {nm:24s} {m_:8.3f} g  x {c[0]:8.2f} z {c[2]:7.2f}")
