"""N7 gear plates: P4 = stand set (5 units), P5 = table set (5 units). Each unit is ONE object with three
colour parts (white slot 1, charcoal slot 2, alloy slot 3) in its print frame (beam on the bed, treads z 0).
usage: python n7_plates.py UNITS_DIR STATE(stand|table) OUT [--nosupport]
Writes OUT/{plates.json,objects.json,layout.json,<unit>-<colour>.stl,registered.3mf,sliced.3mf,cost.json}."""
import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np

from airframe_plates import assemble_plates, run
from c2_issue import plate_costs
from c2r_crown import encode
from c3_slice import SET, putzip
from coupon_slice import BS
from c2_geometry import write

UNITS = ["N", "WR", "WL", "BR", "BL"]
COL = dict(white=1, charcoal=2, alloy=3)
SUP = dict(support_type="normal(auto)", support_style="snug", support_on_build_plate_only="1",
           support_remove_small_overhang="0", support_threshold_angle="40", support_top_z_distance="0.24",
           support_object_xy_distance="0.22", support_interface_spacing="0.2", raft_first_layer_expansion="0")
# fixed plate positions (centre of each unit's print-frame xy bbox), P2S 256 x 256, well away from the prime/purge corner
POS = dict(N=(70, 175), WR=(128, 175), WL=(186, 175), BR=(100, 110), BL=(160, 110))


BLOCK = True


def write_blocker(dst, lo, hi):
    """axis box support blocker (binary STL), plate coords"""
    import itertools
    V = np.array([(x, y, z) for x, y, z in itertools.product((lo[0], hi[0]), (lo[1], hi[1]), (lo[2], hi[2]))])
    F = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
    tri = V[np.array(F)].astype(np.float32)
    nn = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None]
    # outward normals: flip faces whose normal points to the box centre
    c = (np.asarray(lo)+np.asarray(hi))/2
    flip = ((tri.mean(1)-c)*nn).sum(1) < 0
    tri[flip] = tri[flip][:, ::-1]; nn[flip] *= -1
    rec = np.zeros(len(tri), np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])); rec["v"] = tri; rec["n"] = nn
    Path(dst).write_bytes(b"N7 twin support blocker".ljust(80, b" ")+np.uint32(len(tri)).tobytes()+rec.tobytes())
    return Path(dst)


def block_parts(path):
    """set subtype support_blocker on the Blocker-*.stl parts (model_settings.config), in place"""
    from xml.etree import ElementTree as ET
    tmp = path.with_suffix(".tmp")
    found = set()
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for e in zin.infolist():
            data = zin.read(e)
            if e.filename == "Metadata/model_settings.config":
                root = ET.fromstring(data)
                for part in root.findall(".//part"):
                    src = part.find("metadata[@key='source_file']")
                    if src is not None and src.get("value", "").startswith("Blocker-"):
                        part.set("subtype", "support_blocker"); found.add(src.get("value"))
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            zout.writestr(e, data)
    assert found, "no blockers found"
    tmp.replace(path)
    print("BLOCKERS", sorted(found), flush=True)


def main(units, state, out, support=True, only=None):
    units, out = Path(units), Path(out)
    out.mkdir(parents=True, exist_ok=False)
    objects, objs, layout, blockers = [], {}, {}, {}
    names = only or UNITS
    for i, u in enumerate(names, 1):
        key = "%s-%s" % (u, state)
        parts = {c: np.load(units / "print" / ("%s-%s.npz" % (key, c))) for c in COL}
        allv = np.vstack([p["v"] for p in parts.values()])
        lo, hi = allv.min(0), allv.max(0)
        off = np.r_[np.asarray(POS[u], float) - (lo[:2] + hi[:2]) / 2, -lo[2]]
        for c, p in parts.items():
            if len(p["f"]) == 0:
                continue
            stl = encode(out / ("%s-%s.stl" % (key, c)), p["v"] + off, p["f"])
            objects.append(dict(path=stl[0], count=1, filaments=[COL[c]], assemble_index=[i]))
        if support and BLOCK:
            ui = json.loads((units / "units.json").read_text())[key]
            M = np.asarray(ui["print_M"])
            ax = np.array([M[:3, :3] @ np.asarray(q) + M[:3, 3] for q in ui["axles"]])
            kind = "nose" if u == "N" else "main"
            R1 = {"main": 2.80, "nose": 2.54}[kind]
            hw = {"main": 1.06, "nose": .91}[kind]
            off_y = {"N": 2.10, "WR": 2.70, "WL": 2.70, "BR": 3.06, "BL": 3.06}[u]
            yc = float(ax[:, 1].mean())
            inner = off_y - hw - .05
            lo_b = np.array([ax[:, 0].min() - R1 - .3, yc - inner, -.5]) + off
            hi_b = np.array([ax[:, 0].max() + R1 + .3, yc + inner, 30.]) + off   # full height: columns from upper overhangs must not land between the twins
            bp = write_blocker(out / ("Blocker-%s.stl" % key), lo_b, hi_b)
            objects.append(dict(path=str(bp), count=1, filaments=[1], assemble_index=[i]))
            blockers[key] = [lo_b.tolist(), hi_b.tolist()]
        st = dict(wall_loops="3", brim_type="no_brim", enable_support="1" if support else "0")
        if support:
            st.update(SUP)
            st["support_threshold_angle"] = "20"   # u6 G-WIDTH: no L1 support between the twins (40 and 30 left 5 and 1 mm2)
            st.update(json.loads(os.environ.get("N7_ST_JSON", "{}")))   # u6 G-WIDTH experiments: per-object support settings
        objs[str(i)] = dict(name=key, extruder=1, settings=st)
        layout[key] = dict(offset=off.tolist(), bbox=[(lo + off).tolist(), (hi + off).tolist()])
    write(out / "plates.json", dict(plates=[dict(plate_name="N7 gear %s set" % state, need_arrange=False, objects=objects)]))
    write(out / "objects.json", objs)
    write(out / "layout.json", layout)
    write(out / "blockers.json", blockers)
    assemble_plates(out)
    if support and BLOCK:
        block_parts(out / "trial.3mf")
    with zipfile.ZipFile(out / "trial.3mf") as z:
        process = json.loads(z.read(SET))
        process.update(independent_support_layer_height="0", **SUP)
        putzip(out / "registered.3mf", z, {SET: json.dumps(process).encode()})
    run(out, "sliced", [BS, "--slice", "1", "--export-3mf", out / "sliced.3mf", out / "registered.3mf"])
    cost = plate_costs(out / "sliced.3mf")
    write(out / "cost.json", dict(cost=cost))
    print("PLATE", state, json.dumps(cost)[:600], flush=True)


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    only = None
    for x in sys.argv[1:]:
        if x.startswith("--only="):
            only = x.split("=", 1)[1].split(",")
    main(a[0], a[1], a[2], support="--nosupport" not in sys.argv, only=only)
