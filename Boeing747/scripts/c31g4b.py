"""C31 gate G4b (Z10 / Z11 rebind of c30g4b from 0.20 to the common 0.24 grid; P1 printed at yaw -45, P2 at 0): cheatline phase
across the X seam on the per-plate kit G-code (slice_c31 p1/p2.gcode.3mf or the packed project).
Rebind (C31): stations, TOL 0.05 and the phase tolerance +/-0.005 unchanged; the cheatline zone is the C30 zone x K (23.75 - 42.50);
installed xy = R^T (bed xy - offset xy) with R = the slice_c31 layout rotation (roads rotated into the aircraft frame); the terrace
check covers every P2 layer top at or below the R14 band top (crown + 1.0) on the measured P1 0.24 grid.
C30 text follows.

For each side (y > 0 / y < 0) and station X = seam -/+ {0.45, 0.65, 1.00, 2.00}: the outermost Outer-wall road crossing the station in
each layer gives that layer's surface tool; colour edges = installed z of the boundary between consecutive layers whose tool differs,
within the cheatline zone z 19-34.  Fore stations come from P1, aft from P2 (installed z = bed z - raft lift - layout z offset).
PASS: 4 edges per station on both parts and |fore - aft| <= 0.05 for each pair; plus crown terraces within 2.0 of the seam: every P2 layer
top whose installed z <= crown + 0.20 lies on the MEASURED P1 0.20 grid (phase from P1 layer tops) (|r| <= 0.005).
Controls: aft shifted +0.10 (synthetic, on the parsed aft edges and terraces) -> FAIL; E3 phase (aft shifted by the untrimmed 0.03641 is
NOT a reproduction; the E3 control is the re-sliced untrimmed fore, --e3 PROJECT_E3) -> FAIL.

usage: c31g4b.py P1_3MF P2_3MF SLICE_JSON [--e3=P1_3MF_E3:SLICE_JSON_E3] [--out=JSON]
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
import c30paths as P  # noqa: E402

STA = (0.45, 0.65, 1.00, 2.00)
ZONE = (19.0 * G.K, 34.0 * G.K)
GRID = 0.24
BAND = 1.0
TOL = 0.05


def part_edges(project, sj, plate, name):
    lay = json.loads(Path(sj).read_text())["layout"][name]
    R = P.load(project, plate)
    m = P.feat_mask(R, ("Outer wall",)) & (R["E"] > 0)
    ztop, h = R["ztop"], R["h"]
    mm = ~P.feat_mask(R, P.SKIP_TEST + ("Brim",)) & (R["E"] > 0)
    z0 = ztop[mm].min(); lift = z0 - h[mm][ztop[mm] == z0][0]
    off = np.array(lay["offset"]); Rm = np.array(lay["rot"])
    x0, y0, x1, y1 = R["x0"][m], R["y0"][m], R["x1"][m], R["y1"][m]
    # C31: bed = Rm a + off (Rm = yaw about z only); installed xy = Rm^T (bed xy - off xy)
    assert np.allclose(Rm[2], [0, 0, 1]) and np.allclose(Rm[:, 2], [0, 0, 1]), "body layout rotation must be a yaw"
    Ri = np.array(Rm)[:2, :2].T
    X0, Y0 = Ri @ np.vstack([x0 - off[0], y0 - off[1]])
    X1, Y1 = Ri @ np.vstack([x1 - off[0], y1 - off[1]])
    Z = ztop[m] - lift - off[2]
    tool = R["tool"][m]
    out = {}
    for side in (1, -1):
        for s in STA:
            xs = G.X_CUT + (-s if name.endswith("Fore") else s)
            cr = ((X0 - xs) * (X1 - xs) <= 0) & (np.abs(X1 - X0) > 1e-6)
            t = (xs - X0[cr]) / (X1[cr] - X0[cr]); yy = Y0[cr] + t * (Y1[cr] - Y0[cr])
            zz, tt = Z[cr], tool[cr]
            sel = side * yy > 0
            layers = {}
            for z, y, k in zip(zz[sel], yy[sel], tt[sel]):
                zk = round(float(z), 4)
                if zk not in layers or abs(y) > abs(layers[zk][0]):
                    layers[zk] = (y, int(k))
            zs = sorted(z for z in layers if ZONE[0] <= z <= ZONE[1])
            edges = [z0_ for z0_, z1 in zip(zs[:-1], zs[1:]) if layers[z0_][1] != layers[z1][1]]   # top of the lower layer
            out[(side, s)] = edges
    # terraces: layer tops (installed) of the part
    tops = np.unique(np.round(ztop[mm] - lift - off[2], 4))
    return out, tops


def phase(tops):
    """0.24-grid phase of a part's measured layer tops (median residue)."""
    return float(np.median(np.mod(tops, GRID)))


def evaluate(fe, ae, atops, crown, shift=0.0, ftops=None):
    det, ok = {}, True
    for k in fe:
        f, a = fe[k], [z + shift for z in ae[k]]
        good = len(f) == 4 and len(a) == 4 and all(abs(x - y) <= TOL for x, y in zip(f, a))
        det[f"{k[0]:+d} {k[1]:.2f}"] = dict(fore=f, aft=a, ok=bool(good))
        ok &= good
    grid0 = phase(ftops) if ftops is not None else 9.39945        # measured fore grid (not a constant)
    t = atops[(atops + shift) <= crown + BAND] + shift
    r = np.abs(((t - grid0) / GRID) - np.round((t - grid0) / GRID)) * GRID
    terr = float(r.max()) if len(r) else 0.0
    ok &= terr <= 0.005
    return ok, det, terr


def main():
    p1, p2, sj = sys.argv[1], sys.argv[2], sys.argv[3]
    opt = dict(a[2:].split("=", 1) for a in sys.argv[4:] if a.startswith("--"))
    log = json.loads(Path(sj).read_text())
    crown = log["p2_profile"]["crown_aircraft_z"]
    fe, ftops = part_edges(p1, sj, 1, "Fuselage_Fore")
    ae, atops = part_edges(p2, sj, 2, "Fuselage_Aft")
    ok, det, terr = evaluate(fe, ae, atops, crown, ftops=ftops)
    worst = max(abs(x - y) for k in fe for x, y in zip(fe[k], ae[k])) if all(len(fe[k]) == len(ae[k]) for k in fe) else None
    print(f"GATE G4b cheatline phase: {'PASS' if ok else 'FAIL'} (worst |fore-aft| {worst}, terrace residual {terr:.4f}; "
          f"edges +0.45 {det['+1 0.45']['fore']} / {det['+1 0.45']['aft']})")
    c_ok, cdet, cterr = evaluate(fe, ae, atops, crown, shift=0.10, ftops=ftops)
    print(f"CONTROL G4b aft shifted +0.10: {'FAIL (as required) - NEGATIVE CONTROL OK' if not c_ok else 'PASSED - CONTROL BROKEN'} "
          f"(terrace residual {cterr:.4f})")
    res = dict(gate=dict(ok=ok, det=det, terrace=terr, worst=worst), ctl_shift=dict(ok=c_ok, terrace=cterr))
    allc = not c_ok
    if "e3" in opt:
        p3, s3 = opt["e3"].split(":")
        fe3, ftops3 = part_edges(p3, s3, 1, "Fuselage_Fore")
        e_ok, edet, eterr = evaluate(fe3, ae, atops, crown, ftops=ftops3)
        w3 = max(abs(x - y) for k in fe3 for x, y in zip(fe3[k], ae[k]) if len(fe3[k]) == len(ae[k]))
        print(f"CONTROL G4b E3 phase (untrimmed fore, keel -0.03641): {'FAIL (as required) - NEGATIVE CONTROL OK' if not e_ok else 'PASSED - CONTROL BROKEN'} "
              f"(worst |fore-aft| {w3:.4f}, terrace residual vs fore grid {eterr:.4f}; +0.45 {edet['+1 0.45']['fore']})")
        res["ctl_e3"] = dict(ok=e_ok, worst=w3)
        allc &= not e_ok
    res.update(zone=ZONE, grid=GRID, band=BAND, fore_phase=phase(ftops), aft_phase=phase(atops))
    outp = Path(opt.get("out", Path(sj).with_name(Path(sj).stem + "_g4b.json")))
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    sys.exit(0 if ok and allc else 1)


if __name__ == "__main__":
    main()
