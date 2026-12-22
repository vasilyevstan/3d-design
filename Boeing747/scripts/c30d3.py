"""C30 Z6/D3 wing-start backing (stage A, in place on a fresh run, before slicing).
In the P3 print frame (geometry rotations, wing min z = 0, 0.20 layers), every layer-section component of Wing_L/Wing_R whose
overlap with the previous layer's section is < 0.03 mm^2 is an unsupported start (C29 X83.05 |Y|34.45 inboard saddle at 1:200).
A backing pedestal (component offset +0.30, from the bed to its layer top +0.10, vertical walls = no overhang) is unioned into the
colour body that owns the start, so the part stays one body. The pedestal sits in the engine pylon saddle space and is a sacrificial
break-off (cut flush before fitting the engine); budget <= 15 min / 3 g.
usage: c30d3.py RUN [--control]     (--control: detect only, no change; reports the starts that the gate must flag)
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
M = G.md.Manifold
LH, MIN_OV, BUF = 0.20, 0.03, 0.30


def starts(U, zmax):
    out = []
    prev = None
    z = LH / 2
    while z < zmax:
        sec = U.slice(z)
        if prev is not None:
            for c in sec.decompose():
                ov = (c ^ prev).area()
                if ov < MIN_OV and c.area() > 1e-4:
                    out.append(dict(z_mid=round(z, 3), area=round(c.area(), 4), overlap=round(ov, 4), cs=c))
        prev = sec
        z += LH
    return out


def main():
    run = Path(sys.argv[1]); ctl = "--control" in sys.argv
    geo = json.loads((run / "geometry.json").read_text())
    log = {}
    for grp in ("Wing_L", "Wing_R"):
        R = np.array(geo["rotations"][grp])[:3, :3]
        parts = {p["stl"]: trimesh.load(run / "stl" / p["stl"], process=True) for p in geo["parts"][grp]}
        z0 = min((m.vertices @ R.T)[:, 2].min() for m in parts.values())
        T = np.eye(4); T[:3, :3] = R; T[2, 3] = -z0
        mf = {k: G.from_arrays(m.vertices, m.faces).transform(tuple(tuple(float(x) for x in T[i]) for i in range(3)))
              for k, m in parts.items()}
        U = G.union(list(mf.values()))
        st = starts(U, 6.0)
        rec = []
        for s in st:
            c = s.pop("cs")
            b = c.bounds()
            ctr = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
            # back to the wing (installed) frame for the location record
            p_inst = R.T @ np.array([ctr[0], ctr[1], s["z_mid"] + z0])
            s.update(print_xy=[round(ctr[0], 3), round(ctr[1], 3)], installed=np.round(p_inst, 3).tolist(),
                     c29=np.round(p_inst / G.S, 2).tolist())
            if not ctl:
                ztop = s["z_mid"] + LH / 2 + 0.10
                ped = M.extrude(c.offset(BUF, G.md.JoinType.Round), ztop)
                slab = G.box(b[0] - 2, b[2] + 2, b[1] - 2, b[3] + 2, s["z_mid"] - .05, s["z_mid"] + .05)
                own = max(mf, key=lambda k: (mf[k] ^ slab).volume())
                add = ped - U
                mf[own] = mf[own] + ped
                s.update(owner=own, pedestal_vol=round(add.volume(), 4), pedestal_h=round(ztop, 3),
                         pedestal_area=round(c.offset(BUF, G.md.JoinType.Round).area(), 4))
            rec.append(s)
        if not ctl and rec:
            Ti = np.linalg.inv(T)
            for k in {r["owner"] for r in rec}:
                m = mf[k].transform(tuple(tuple(float(x) for x in Ti[i]) for i in range(3)))
                assert len(m.decompose()) == 1, (grp, k, "not one body")
                v, f = G.mesh_arrays(m)
                trimesh.Trimesh(v, f).export(run / "stl" / k)
            U2 = G.union(list(mf.values()))
            left = starts(U2, 6.0)
            for s in left:
                s.pop("cs")
            log[grp + "_after"] = left
            assert not left, (grp, left)
        log[grp] = rec
        print(f"D3 {grp}: {len(rec)} unsupported start(s) " + "; ".join(
            f"z {r['z_mid']} area {r['area']} ov {r['overlap']} C29 {r['c29']}" + (f" -> pedestal {r['pedestal_area']} mm2 x {r['pedestal_h']} "
                                                                                   f"({r['pedestal_vol']} mm3) into {r['owner']}" if 'owner' in r else '')
            for r in rec) + ("" if ctl else f"; after: {len(log[grp + '_after'])} starts"))
    (run / ("d3_control.json" if ctl else "d3.json")).write_text(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
