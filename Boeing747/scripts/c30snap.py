"""C30 X4 cheatline snap (stage A, in place on a fresh run): move the 4 cheatline edges per side to the nearest common 0.20 grid
boundary (installed z = fore z_min + 0.2k = aft z_min + 0.2k'), shift <= 0.10, by transferring the dz sliver between the two adjacent
colour bodies (moved = upper ∩ lower.translate(dz) ∩ edge slab for dz > 0; lower ∩ upper.translate(dz) ∩ slab for dz < 0).

usage: c30snap.py RUN
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).parent))
import c30geo as G  # noqa: E402
M = G.M

GRID0 = 9.39945          # fore z_min after the X4 trim (aft 10.59945 = +1.20000)
# (lower body, upper body, CAD edge z) per group, identified at the seam (c30band.py probe + vertex z)
PAIRS = {"Fuselage_Fore": [("22", "19", 21.72887), ("19", "20", 26.10998), ("20", "21", 27.29358), ("21", "22", 31.35671)],
         "Fuselage_Aft": [("9", "6", 21.72887), ("6", "7", 26.10998), ("7", "8", 27.29358), ("8", "9", 31.35671)]}


def target(z):
    k = round((z - GRID0) / 0.2)
    return GRID0 + 0.2 * k


def main():
    run = Path(sys.argv[1])
    geo = json.loads((run / "geometry.json").read_text())
    log = {}
    for grp, pairs in PAIRS.items():
        parts = {p["stl"].split("_")[2]: p["stl"] for p in geo["parts"][grp]}
        mf = {k: G.from_arrays(*(lambda m: (m.vertices, m.faces))(trimesh.load(run / "stl" / s))) for k, s in parts.items()}
        # run1 stage-A fix (c30kit.py now does this): J1 male root overlapped the band bodies by 0.05 inside the seam face
        big = max(mf, key=lambda k: mf[k].volume())
        others = G.union([m for k, m in mf.items() if k != big])
        ov0 = (mf[big] ^ others).volume()
        mf[big] = mf[big] - others
        log[grp + " overlap_removed"] = round(ov0, 4)
        vol0 = sum(m.volume() for m in mf.values())
        bb = np.array(G.union(list(mf.values())).bounding_box())
        for lo, hi, z in pairs:
            zt = target(z); dz = zt - z
            assert abs(dz) <= 0.10 + 1e-9, (grp, z, zt)
            slab = G.box(bb[0] - 1, bb[3] + 1, bb[1] - 1, bb[4] + 1, *((z - 0.01, zt) if dz > 0 else (zt, z + 0.01)))
            # the neighbour's footprint at the edge, dilated 0.30 outward to cover the flaring side wall, extruded over the slab
            nb, src = (lo, hi) if dz > 0 else (hi, lo)
            band = G.box(bb[0] - 1, bb[3] + 1, bb[1] - 1, bb[4] + 1, z - 0.02, z) if dz > 0 else \
                G.box(bb[0] - 1, bb[3] + 1, bb[1] - 1, bb[4] + 1, z, z + 0.02)
            fp = (mf[nb] ^ band).project().offset(0.30, G.md.JoinType.Round)
            prism = M.extrude(fp, abs(dz) + 0.02).translate((0, 0, min(z, zt) - 0.01))
            mv = mf[src] ^ prism ^ slab
            mf[src] = mf[src] - mv; mf[nb] = mf[nb] + mv
            log[f"{grp} {lo}/{hi}"] = dict(z_cad=z, z_target=round(zt, 5), dz=round(dz, 5), moved_vol=round(mv.volume(), 4))
        for k in mf:                                   # drop zero-volume boolean slivers
            mf[k] = G.union([c for c in mf[k].decompose() if c.volume() > 1e-3])
        vol1 = sum(m.volume() for m in mf.values())
        ov = max(((mf[a] ^ mf[b]).volume() for a in mf for b in mf if a < b), default=0)
        log[grp + " check"] = dict(vol_err=round(abs(vol1 - vol0) / vol0, 8), max_pair_overlap=round(ov, 6),
                                   watertight=all(trimesh.Trimesh(*G.mesh_arrays(m)).is_watertight for m in mf.values() if m.volume() > 0))
        for k, m in mf.items():
            trimesh.Trimesh(*G.mesh_arrays(m)).export(run / "stl" / parts[k])
    geo.setdefault("c30", {})["X4_snap"] = log
    (run / "geometry.json").write_text(json.dumps(geo))
    print(json.dumps(log, indent=1))


if __name__ == "__main__":
    main()
