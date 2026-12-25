"""C31 FINAL-H H4 matched render pair (stage 1, meshes): the wing truck without / with the stub gussets (and INFO: without / with
the hub keels), same camera, same crop.

Usage: PY c31hpair.py OUT [--airframe RUN/stl]       then Blender -b --factory-startup --python-exit-code 1 -P c31hpair_render.py -- OUT
Writes OUT/hpair/*.stl (aircraft frame, table pose: trucks level, pin centred, GS.DW_FINAL) and OUT/hpair/hpair.json.
Variants of Gear_L_Wing's truck: design (shipped: cup fill + gussets + keels), nogus (gussets off = the H4 'before'),
nokeel (keels off; INFO pair for the keel area). Every other unit is the shipped design.
"""
import c31paths as CP  # noqa: E402  (C31b: configurable scratch roots)
import json
import sys
from pathlib import Path

import c31geo as C  # noqa: E402
import c31gstop as GS  # noqa: E402
from c31ghidb import unit_pose, write  # noqa: E402

UNITS = ("Gear_L_Body", "Gear_R_Body", "Gear_L_Wing", "Gear_R_Wing")


def main():
    out = Path(sys.argv[1])
    af = Path(sys.argv[sys.argv.index("--airframe") + 1]) if "--airframe" in sys.argv else \
        CP.c31("build/run4a/stl")
    hd = out / "hpair"
    hd.mkdir(parents=True, exist_ok=True)
    meta = {"airframe": str(af), "files": {}, "centre": {}}
    for fam in ("wing", "body"):
        ss = C.final_stopset(fam)
        tr = {"design": C.truck31(fam, stopset=ss)[0]}
        if fam == "wing":
            tr["nogus"] = C.truck31(fam, stopset=ss, stub_gusset=False)[0]
            tr["nokeel"] = C.truck31(fam, stopset=ss, hub_keel=False)[0]
        leg = C.leg31(GS.G_UNIT[fam], truck=tr["design"], stopset=ss)[0]
        st = (0.0, 0.0, GS.DW_FINAL[fam])
        for g in UNITS:
            if (fam == "wing") != ("Wing" in g):
                continue
            items = {"leg": leg}
            for k, m in tr.items():
                if k == "design" or g == "Gear_L_Wing":
                    items[k] = unit_pose(m, 0.0, st)
            for k, m in items.items():
                mm = C.place_unit(m, g)
                fn = hd / f"{g}_{k}.stl"
                write(mm, fn)
                meta["files"][f"{g}_{k}"] = str(fn)
                if k == "design":
                    bb = mm.bounding_box()
                    meta["centre"][g] = [(bb[i] + bb[i + 3]) / 2 for i in range(3)]
            # the front-axle centre (camera target for the pair), aircraft frame
            if g == "Gear_L_Wing":
                import numpy as np
                from c30geo import box
                ax = unit_pose(box(C.A - C.U_P - 0.01, C.A - C.U_P + 0.01, -0.01, 0.01, C.V_FAM[fam] - 0.01,
                                   C.V_FAM[fam] + 0.01), 0.0, st)
                bb = C.place_unit(ax, g).bounding_box()
                meta["front_axle"] = [float(np.mean([bb[i], bb[i + 3]])) for i in range(3)]
    (hd / "hpair.json").write_text(json.dumps(meta, indent=1))
    print(f"c31hpair meshes -> {hd}; L wing truck centre {[round(x, 3) for x in meta['centre']['Gear_L_Wing']]}, "
          f"front axle {[round(x, 3) for x in meta['front_axle']]}")


if __name__ == "__main__":
    main()
