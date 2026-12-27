"""Compare C32 plate sources with the pack, and remeasure the CAD-only residual."""
import copy
import json
import zipfile

import numpy as np

import c31plateident as I
import c31m3f as X
from c32base import BASE, load
from c32installed import hashes


def source_in_pack_frame(source, n, k, packed):
    """Allow Studio's part-ID namespace and single-plate origins, not mesh drift."""
    files, plates = I.read(source)
    rows = plates[n]
    dst = packed[1][k]
    assert set(dst) == set(rows)
    shift = X.plate_origin(7, k) if n != k else np.zeros(3)
    for name, src in rows.items():
        assert len(src["comps"]) == len(dst[name]["comps"])
        numbers = [item[1] for item in dst[name]["settings"] if item[0] == "part"]
        assert len(set(numbers)) == len(numbers) == len(src["comps"])
        it = iter(numbers)
        src["settings"] = [("part", next(it), r[2]) if r[0] == "part" else r for r in src["settings"]]
        if n != k:
            for mesh in src["comps"]:
                mesh["world"] = (np.asarray(mesh["world"]) + shift).tolist()
    return {f"Metadata/plate_{k}."+s: files[f"Metadata/plate_{n}."+s]
            for s in ("gcode", "gcode.md5", "json")}, {k: rows}


def verify(out, refs, pins):
    job = out / "Boeing747.gcode.3mf"
    current = I.read(job)
    with zipfile.ZipFile(refs[2][0]) as old:
        key = "Metadata/layer_heights_profile.txt"
        assert current[0][key] == old.read(key)
    seen = set()
    for k, (source, n) in sorted(refs.items()):
        for path, number in ((source, n), (job, k)):
            for obj in X.plate_objects(path, number):
                ids = [p["cid"] for p in obj["comps"]]
                assert len(ids) == len(set(ids))
                if path == job:
                    assert not seen.intersection(ids + [obj["oid"]])
                    seen.update(ids + [obj["oid"]])
        prior = source_in_pack_frame(source, n, k, current)
        name = f"Metadata/plate_{k}.gcode"
        sha = I.sha(prior[0][name])
        assert sha == pins[k]
        clean, row = I.ident(current, prior, k)
        corrupt = dict(current[0])
        corrupt[name] = corrupt[name][:-1] + bytes([corrupt[name][-1] ^ 1])
        mod = dict(current[1])
        mod[k] = copy.deepcopy(mod[k])
        next(iter(mod[k].values()))["comps"][0]["world"][0][2] += .01
        assert clean and row["gcode_sha256"] == sha, row
        assert not I.ident((corrupt, current[1]), prior, k)[0]
        assert not I.ident((current[0], mod), prior, k)[0]
        print(f'GATE C32 P{k} SHA/CAD PASS / NEGATIVE CONTROL OK: {sha} max XYZ Δ {row["max_vertex_d"]:.7f}; one byte / +.01 mm')


def layout(job, bal, output):
    """The mono and colour units share names but not build-item indices."""
    info = json.loads((bal / "slice_c31.json").read_text())
    info["bed_shift_y"] = {"3": 2.5}
    info["object_ids"] = {}
    info["plates"] = {}
    info["pjs"] = json.loads((BASE / "data/slice_c31.json").read_text())["pjs"]
    idx = 0
    for k in range(1, 8):
        parts = X.bed_parts(job, k)
        info["plates"][str(k)] = {}
        for obj in X.plate_objects(job, k):
            idx += 1
            name = obj["name"]
            label = f"PJ-T32/{name}" if k == 6 else name
            row = dict(info["layout"][name], plate=k, obj=idx)
            points = np.vstack([v for v, _ in parts[name].values()])
            lo, hi = points.min(0), points.max(0)
            bounds = [*lo[:2], *hi[:2]]
            if k in (5, 6):
                row.update(bounds=bounds, top=hi[2])
            info["layout"][label] = row
            info["object_ids"][label] = idx
            info["plates"][str(k)][name] = dict(label=label, resource=obj["oid"], order=idx,
                                                bed_bounds=bounds, bed_top=hi[2])
    assert idx == len(info["layout"]) == len(info["object_ids"]) == 20
    assert info["object_ids"]["Fuselage_Aft"] == 2
    output.write_text(json.dumps(info, indent=1))


def residual(kit):
    """AM20 covers the two body pins at the measured level pose only."""
    data = json.loads((kit / "geometry.json").read_text())
    assert hashes(kit / "stl") == json.loads((kit / "sha256.json").read_text())["installed"]
    for key, unit in data["c32_gear"].items():
        leg, truck, tyres = [load(kit / "stl" / r["stl"]) for r in data["parts"][key]]
        moving = truck + tyres
        actual = abs((leg ^ moving).volume())
        stand = abs((leg ^ moving.transform(np.array(unit["stand_matrix"]))).volume())
        assert abs(actual - unit["CAD_table_mm3"]) < 1e-8 and abs(stand - unit["CAD_stand_mm3"]) < 1e-8
        if key.endswith("_Body"):
            shifted = abs((leg ^ moving.translate((0., 0., .05))).volume())
            assert round(actual, 6) == .001862 and shifted > .01
            print(f"GATE AM20 {key} R-C32-CAD reproduced PASS / NEGATIVE CONTROL OK: "
                  f"level {actual:.9f}, Stand {stand:.9f} mm³; +.05 mm gives {shifted:.9f}")
        else:
            assert max(actual, stand) < 5e-7
