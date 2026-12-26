"""C31 deposited installed CG (R7 / F8-LIFT 7): the final P1/P2 kit G-code (slice_c31), the P3 bytes (run79p3y e5171378, re-sliced +2.50 y - C29;
its CAD translation against the slice layout is read from its own 3MF and applied - D-C31-F8-5), the P5 bytes (run65p5 18276528), the J1 key (part of P1), and the 4 route-A
pins (O1.0 x 4.24 steel, 0.0261 g each) at the C31 pivots.  Raft, purge, prime tower, support, brim, skirt excluded (P.SKIP_TEST).

Body / wing / engine roads: mapped back with the slice layout (aircraft = R^T (bed - offset), offset z = 0) after removing the object's
raft lift (bottom of its first model-feature layer).  Gear objects (print frames): CAD centroid of the aircraft-frame twin in the kit
(table pose) with the deposited mass.  Nose share = (x_B - x_cg) / (x_B - x_N) from c31stance (gate >= 2.0 %).
usage: c31cg.py KIT SLICE_JSON OUT_JSON --p1 P1_3MF --p2 P2_3MF --p3 P3_3MF --p5 P5_3MF [--packed-p5]
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30paths as P  # noqa: E402
import c31geo as C  # noqa: E402

FA = math.pi * 1.75 ** 2 / 4
RHO = 1.24e-3


def arg(k):
    return Path(sys.argv[sys.argv.index(k) + 1])


def deposits(path, gplate, lay_plate, lay):
    R = P.load(path, gplate)
    m = ~P.feat_mask(R, P.SKIP_TEST) & (R["E"] > 0) & (R["feat"] >= 0)
    names = dict(R["names"])
    if not any(names.values()):
        cand = [n for n, l in lay.items() if l["plate"] == lay_plate]
        assert len(cand) == 1, (path, cand)
        names = {0: cand[0]}
    else:
        m &= R["obj"] > 0
    out = {}
    for k, nm in names.items():
        if not nm:
            continue
        assert nm in lay, (path, nm)
        s = m & (R["obj"] == k)
        if not s.any():
            continue
        mf = m & (R["obj"] == k) & ~P.feat_mask(R, ("Sparse infill", "Internal solid infill", "Bridge", "Gap infill"))
        z0 = float(R["ztop"][mf].min())
        lift = float(z0 - np.median(R["h"][mf][R["ztop"][mf] == z0]))
        mass = R["E"][s] * FA * RHO
        b = np.column_stack([(R["x0"][s] + R["x1"][s]) / 2, (R["y0"][s] + R["y1"][s]) / 2, R["ztop"][s] - R["h"][s] / 2 - lift])
        out[nm] = dict(mass=mass, b=b, lift=lift, src=str(path))
    return out


def cad_delta(path, gplate, lay_plate, lay):
    """C29 (D-C31-F8-5): per object, the bed translation of the source 3MF's own CAD against the slice layout bounds (P3 is re-sliced
    +2.50 y).  Must be a pure translation (both bbox corners move by the same vector within 1e-3); {} when the file carries no CAD."""
    import c31m3f as X
    try:
        bp = X.bed_parts(path, gplate)
    except Exception:  # noqa: BLE001 - no CAD in this file (archive G-code only)
        return {}
    out = {}
    for nm, d in bp.items():
        L = lay.get(nm)
        if not L or L.get("plate") != lay_plate or not L.get("bounds"):
            continue
        V = np.vstack([v for v, _ in d.values()])
        b = L["bounds"]
        lo = np.array([V[:, 0].min() - b[0], V[:, 1].min() - b[1]])
        hi = np.array([V[:, 0].max() - b[2], V[:, 1].max() - b[3]])
        assert np.abs(lo - hi).max() <= 1e-3, (path, nm, lo, hi)
        out[nm] = np.array([lo[0], lo[1], 0.0]).round(4)
    return out


def main():
    kit, sj, outj = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    lay = json.loads(sj.read_text())["layout"]
    geo = json.loads((kit / "geometry.json").read_text())
    D, DEL = {}, {}
    gear_plate = 5 if "--packed-p5" in sys.argv else 1
    for key, gp, lp in (("--p1", 1, 1), ("--p2", 2, 2), ("--p3", 3, 3), ("--p5", gear_plate, 5)):
        D.update(deposits(arg(key), gp, lp, lay))
        DEL.update(cad_delta(arg(key), gp, lp, lay))
    if "--no-cad-delta" in sys.argv:            # control only: the pre-C29 mapping (slice layout offsets as recorded)
        DEL = {}
    print(f"INFO CG registration: source-CAD translation vs the slice layout {({k: v[:2].tolist() for k, v in sorted(DEL.items())})}")
    rows = {}
    for nm, d in D.items():
        m_ = float(d["mass"].sum())
        if nm.startswith(("truck_", "leg_", "nose_")):
            g = nm.split("_", 1)[1]
            feats = ("Leg",) if nm.startswith("leg_") else ("Truck", "Tyres") if nm.startswith("truck_") else ("Leg", "Tyres")
            ms = [trimesh.load(kit / "stl" / p["stl"]) for p in geo["parts"][g] if p["feature"] in feats]
            c = trimesh.util.concatenate(ms).center_mass
        else:
            L = lay[nm]
            Rm, off = np.array(L["rot"]), np.array(L["offset"]) + DEL.get(nm, np.zeros(3))
            A = (d["b"] - off) @ Rm
            c = (A * d["mass"][:, None]).sum(0) / m_
        rows[nm] = (m_, np.asarray(c, float), round(d["lift"], 4))
    for g in ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing"):
        u = C.unit_info(g)
        piv = np.asarray(C.place_unit(C.G.box(-.01, .01, -.01, .01, -.01, .01), g).bounding_box()).reshape(2, 3).mean(0)
        rows["pin_" + g] = (C.PIN_MASS[C.PIN_LEN], piv, 0.0)
        assert abs(piv[0] - u["X"]) < 1e-3, (g, piv, u["X"])
    M = sum(r[0] for r in rows.values())
    cg = sum(r[0] * r[1] for r in rows.values()) / M
    res = dict(mass=round(M, 3), cg=[round(float(v), 4) for v in cg], pin=dict(d=C.PIN_D, len=C.PIN_LEN, g=C.PIN_MASS[C.PIN_LEN]),
               cad_delta={k: v.tolist() for k, v in sorted(DEL.items())},
               sources={k: str(arg(k)) for k in ("--p1", "--p2", "--p3", "--p5")},
               rows={k: dict(g=round(m_, 4), c=[round(float(v), 3) for v in c], lift=l) for k, (m_, c, l) in rows.items()})
    outj.parent.mkdir(parents=True, exist_ok=True)
    outj.write_text(json.dumps(res, indent=1))
    print(f"CG deposited (route A, O{C.PIN_D} x {C.PIN_LEN} pins): mass {M:.2f} g, x {cg[0]:.3f} y {cg[1]:.3f} z {cg[2]:.3f}")
    for nm, (m_, c, l) in sorted(rows.items()):
        print(f"  {nm:24s} {m_:8.3f} g  x {c[0]:8.2f} y {c[1]:7.2f} z {c[2]:7.2f}  lift {l}")


if __name__ == "__main__":
    main()
