"""C31b: regenerate deleted C31 scratch inputs from repo-tracked data (README "Files and rebuild", C31b).

usage:
  c31b_inputs.py p3input PACK OUT_3MF       P3 archive project (= C31 run78p3b/input_brim.3mf arrangement) from a packed
                                             Boeing747.gcode.3mf: its plate-3 CAD build items and prime tower moved -2.50 y (the
                                             exact inverse of c31pack.shift_cad +2.50, C29 / D-C31-F8-5), nothing else changed.
  c31b_inputs.py placement SLICE_JSON GEO OUT_JSON
                                             P3 yaw table (= the C31 challenger surrogate run9-160/placement.json entries used by
                                             slice_c31): yaw = atan2 of rz(yaw) = layout rot @ kit rotation^T, checked to be a pure
                                             z rotation (|err| <= 1e-6; yaw rounded to 1e-6 deg).
  c31b_inputs.py packids PACK CONTAINER OUT_3MF
                                             PACK-IDS F control (D-C31b-CTL-F; = the C31 "prior pack" whose model_settings carried
                                             the kit container's identify_ids): PACK byte for byte except Metadata/model_settings.config,
                                             which is the CLI CONTAINER's (the assembled pack before the C30 identify_id rewrite).
"""
import json
import math
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))


def p3input(pack, out):
    import c31pack as PK
    out = Path(out)
    with zipfile.ZipFile(pack) as z:
        mdl, ps, ms = (z.read(n).decode() for n in ("3D/3dmodel.model", "Metadata/project_settings.config",
                                                   "Metadata/model_settings.config"))
        mdl2, ps2, n_it, n_obj, old = PK.shift_cad(mdl, ps, ms, 3, -2.50)
        assert n_it == n_obj > 0, (n_it, n_obj)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
            for info in z.infolist():
                b = z.read(info.filename)
                if info.filename == "3D/3dmodel.model":
                    b = mdl2.encode()
                elif info.filename == "Metadata/project_settings.config":
                    b = ps2.encode()
                zo.writestr(info.filename, b)
    print(f"p3input: {pack} -> {out}: plate 3 {n_it} build items -2.50 y; wipe_tower_y {old} -> {float(old) - 2.5:g}")


def packids(pack, container, out):
    with zipfile.ZipFile(container) as zc:
        ms = zc.read("Metadata/model_settings.config")
    n = 0
    with zipfile.ZipFile(pack) as z, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
        for info in z.infolist():
            b = z.read(info.filename)
            if info.filename == "Metadata/model_settings.config":
                assert b != ms, "container model_settings already equal to the pack's: no control"
                b, n = ms, n + 1
            zo.writestr(info, b)
    assert n == 1
    print(f"packids: {pack} with {container} Metadata/model_settings.config -> {out}")


def placement(slice_json, geo_json, out):
    lay = json.loads(Path(slice_json).read_text())["layout"]
    rot = json.loads(Path(geo_json).read_text())["rotations"]
    res = {}
    for n, lo in lay.items():
        if lo.get("plate") != 3:
            continue
        Rz = np.array(lo["rot"]) @ np.array(rot[n])[:3, :3].T
        yaw = math.degrees(math.atan2(Rz[1, 0], Rz[0, 0]))
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        err = float(np.abs(Rz - np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])).max())
        assert err <= 1e-6, (n, err)
        res[n] = dict(yaw=round(yaw, 6), src=f"{slice_json} layout rot (C31b regeneration)", err=err)
    Path(out).write_text(json.dumps(res, indent=1))
    print(f"placement: {len(res)} P3 objects -> {out}: " + ", ".join(f"{k} {v['yaw']:.6f}" for k, v in res.items()))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "p3input":
        p3input(*sys.argv[2:4])
    elif cmd == "placement":
        placement(*sys.argv[2:5])
    elif cmd == "packids":
        packids(*sys.argv[2:5])
    else:
        raise SystemExit(__doc__)
