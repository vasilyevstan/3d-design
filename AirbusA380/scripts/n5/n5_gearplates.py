"""N5 gear plates (step 3): legs (alloy, slot 3) and bogies + nose wheels (charcoal, slot 2), each a single-colour
0.12 plate with snug normal supports (the s1/fixed1 screen settings). Parts come from a n5_gearkit run (world frame).
Print poses (as screened in s1/fixed1): bogies and nose wheels upright, treads on the bed; legs on the outboard face
(right hand: Rx -90, left hand: Rx +90, nose leg: Rx -90).
usage: n5_gearplates.py OUT GEARKIT_RUN"""
import sys, json, zipfile
from pathlib import Path
import numpy as np, manifold3d as md
sys.path.insert(0, str(Path(__file__).parent))
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
from c2_geometry import write
from c3_detail import arr

PLATES = {
    "legs": dict(slot=3, parts={"WR-leg": ((-90, 0, 0), (70, 80)), "WL-leg": ((90, 0, 0), (130, 80)),
                                 "BR-leg": ((-90, 0, 0), (70, 150)), "BL-leg": ((90, 0, 0), (130, 150)),
                                 "N-leg": ((-90, 0, 0), (190, 115))}),
    "bogies": dict(slot=2, parts={"WR-bogie": ((0, 0, 0), (70, 80)), "WL-bogie": ((0, 0, 0), (70, 150)),
                                   "BR-bogie": ((0, 0, 0), (140, 80)), "BL-bogie": ((0, 0, 0), (140, 150)),
                                   "N-wheels": ((0, 0, 0), (200, 115))}),
}
SUP = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="1",
           support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
           support_object_xy_distance="0.22", support_interface_spacing="0.2")


def load(p):
    d = np.load(p)
    return md.Manifold(md.Mesh(d["v"].astype(np.float32), d["f"].astype(np.uint32)))


def slice_plate(dst, name, spec, src):
    from airframe_plates import assemble_plates, run
    from c2_issue import plate_costs
    from c2r_crown import encode
    from c3_slice import SET, putzip
    from coupon_slice import BS
    dst.mkdir(parents=True)
    objects, objs, layout = [], {}, {}
    for i, (pn, (rot, c)) in enumerate(spec["parts"].items()):
        m = load(src/"parts"/(pn+".npz"))
        assert len(m.decompose()) == 1, pn
        pm = m.rotate(rot)
        bb = np.asarray(pm.bounding_box()).reshape(2, 3)
        off = np.r_[np.asarray(c, float)-bb[:, :2].mean(0), -bb[0, 2]]
        stl = encode(dst/(pn+".stl"), *arr(pm.translate(tuple(off))))
        objects.append(dict(path=stl[0], count=1, filaments=[spec["slot"]], assemble_index=[i+1]))
        objs[str(i+1)] = dict(name=pn, extruder=spec["slot"],
                              settings=dict(wall_loops="3", brim_type="no_brim", enable_support="1", **SUP))
        layout[pn] = dict(rot=list(rot), offset=off.tolist(), centre=list(c), bbox=(bb+off).tolist())
    write(dst/"plates.json", dict(plates=[dict(plate_name="N5 gear "+name, need_arrange=False, objects=objects)]))
    write(dst/"objects.json", objs)
    write(dst/"layout.json", layout)
    assemble_plates(dst)
    with zipfile.ZipFile(dst/"trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", **SUP)
        putzip(dst/"registered.3mf", z, {SET: json.dumps(process).encode()})
    run(dst, "sliced", [BS, "--slice", "1", "--export-3mf", dst/"sliced.3mf", dst/"registered.3mf"])
    cost, = plate_costs(dst/"sliced.3mf")[0]
    return cost


def main(out, src):
    out.mkdir(parents=True, exist_ok=False)
    res = {}
    import os
    only = os.environ.get("N5_PLATES")
    for name, spec in PLATES.items():
        if only and name not in only.split(","):
            continue
        c = slice_plate(out/name, name, spec, src)
        res[name] = {k: c[k] for k in ("time", "seconds", "grams", "transitions", "gcode_sha256") if k in c}
        ok = c["seconds"] <= 3*3600 and c["grams"] <= 10 and c["transitions"] == 0
        res[name]["cap_ok"] = ok
        print("GATE G13 gear plate %s: %s %.2f g %d colour changes (caps 3 h / 10 g / 0) -> %s"
              % (name, c["time"], c["grams"], c["transitions"], "PASS" if ok else "FAIL"), flush=True)
    write(out/"plates-cost.json", res)
    sys.exit(0 if all(r["cap_ok"] for r in res.values()) else 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
