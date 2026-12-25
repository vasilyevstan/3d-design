"""C31b (C) / D-C31b-SURR (2): P3 and P4 are byte-identical to main 8caf095 inside the repacked Boeing747.gcode.3mf.

Usage: PY c31plateident.py NEW_PACK MAIN_PACK [--plates 3,4] [--stl CUR_STL_DIR,MAIN_STL_DIR] [--json OUT]

Gate PLATE-IDENT, per listed plate, the new pack vs main's pack:
  - Metadata/plate_N.gcode, plate_N.gcode.md5 and plate_N.json bytes equal (the printed bytes + Studio's plate record);
  - the plate's identify_id per name equal (the slice_info / G-code labels of an unchanged plate);
  - every object on the plate (matched by its model_settings name), in world space (component x build-item transforms):
    the same parts, the same triangle index lists, and every vertex within MESH_TOL = 1e-4 mm of main's; the model_settings
    <object> block equal in every setting (extruders, wall loops, modifiers, part subtypes), part matrices within MESH_TOL.
    D-C31b-IDENT: the CLI container re-serialises the P3/P4 CAD (Studio's 9-digit xml floats, new part uuids, provenance names
    P3_P3_*-1_1 / source_file / source_offset_*), so the CAD is identity-checked geometrically at 1e-4 mm (measured max 1.18e-5)
    and the printed bytes strictly; the kit STLs of the plate (Wing_*, Engine_*, Stand) are byte-checked by --stl.
The gated object is then unchanged, so the sealed C31 P3 verdicts (Z-dR, CURL v2, ZONE, EVID, P3B, archive) are carried by identity.
Controls (must FAIL): plate 1 (changed by C31b) against main; plate 3 with one G-code byte flipped; plate 3 with one object's
build item moved +0.50 mm in y (registration); plate 3 with one vertex moved 0.01 mm (100 x MESH_TOL); a changed kit STL
(Gear_L_Body_2, changed by C31b) under the P3 STL check.
"""
import copy
import hashlib
import json
import numpy as np
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02",
      "p": "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"}
PP = "{%s}path" % NS["p"]
MESH_TOL = 1e-4
PROV = {"name", "source_file", "source_object_id", "source_volume_id", "source_offset_x", "source_offset_y", "source_offset_z",
        "matrix"}


def _mesh(files, cache, path, oid):
    if path not in cache:
        cache[path] = ET.fromstring(files[path])
    ob = [o for o in cache[path].find("m:resources", NS).findall("m:object", NS) if o.get("id") == oid][0]
    m = ob.find("m:mesh", NS)
    v = np.array([[float(x.get(k)) for k in "xyz"] for x in m.find("m:vertices", NS)])
    t = np.array([[int(x.get(k)) for k in ("v1", "v2", "v3")] for x in m.find("m:triangles", NS)])
    return v, t


def _settings(mo):
    """model_settings object block: every setting kept; provenance labels dropped; part matrices returned separately."""
    keep, mats = [], []
    for e in mo.iter():
        if e.tag == "part":
            keep.append(("part", e.get("id"), e.get("subtype")))
        if e.tag == "metadata":
            k = e.get("key")
            if k == "matrix":
                mats.append([float(x) for x in e.get("value").split()])
            elif k not in PROV or e is mo.find("metadata[@key='name']"):
                keep.append((k, e.get("value"), tuple(sorted((a, b) for a, b in e.attrib.items() if a not in ("key", "value")))))
    return keep, mats


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(pack):
    z = zipfile.ZipFile(pack)
    files = {n: z.read(n) for n in z.namelist()}
    model = ET.fromstring(files["3D/3dmodel.model"])
    ms = ET.fromstring(files["Metadata/model_settings.config"])
    objs = {o.get("id"): o for o in model.find("m:resources", NS).findall("m:object", NS)}
    items = {i.get("objectid"): i.get("transform") for i in model.find("m:build", NS).findall("m:item", NS)}
    msobj = {o.get("id"): o for o in ms.findall("object")}
    plates, cache = {}, {}
    for p in ms.findall("plate"):
        pid = int(p.find("metadata[@key='plater_id']").get("value"))
        rows = {}
        for mi in p.findall("model_instance"):
            oid = mi.find("metadata[@key='object_id']").get("value")
            iid = mi.find("metadata[@key='identify_id']").get("value")
            mo = msobj[oid]
            name = mo.find("metadata[@key='name']").get("value")
            it = np.array([float(v) for v in items[oid].split()]).reshape(4, 3)
            comps = []
            for c in objs[oid].find("m:components", NS).findall("m:component", NS):
                path = c.get(PP).lstrip("/")
                v, t = _mesh(files, cache, path, c.get("objectid"))
                ct = np.array([float(x) for x in c.get("transform").split()]).reshape(4, 3)
                w = (v @ ct[:3] + ct[3]) @ it[:3] + it[3]
                comps.append(dict(world=w.tolist(), tri=sha(t.tobytes()), mesh_file_sha=sha(files[path])))
            keep, mats = _settings(mo)
            rows[name] = dict(oid=oid, identify_id=iid, comps=comps, item=items.get(oid), settings=keep, mats=mats)
        plates[pid] = rows
    return files, plates


def ident(A, B, n):
    fa, pa = A
    fb, pb = B
    bad = []
    for k in (f"Metadata/plate_{n}.gcode", f"Metadata/plate_{n}.gcode.md5", f"Metadata/plate_{n}.json"):
        if fa.get(k) != fb.get(k):
            bad.append(f"{k.split('/')[-1]} {sha(fa.get(k, b''))[:8]} != {sha(fb.get(k, b''))[:8]}")
    ra, rb = pa.get(n, {}), pb.get(n, {})
    DV = [0.0]
    if sorted(ra) != sorted(rb):
        bad.append(f"objects {sorted(ra)} != {sorted(rb)}")
    for name in sorted(set(ra) & set(rb)):
        x, y = ra[name], rb[name]
        if len(x["comps"]) != len(y["comps"]) or any(c["tri"] != d["tri"] for c, d in zip(x["comps"], y["comps"])):
            bad.append(f"{name} parts / triangle lists")
        else:
            dv = max(float(np.abs(np.array(c["world"]) - np.array(d["world"])).max()) if len(c["world"]) == len(d["world"])
                     else 1e9 for c, d in zip(x["comps"], y["comps"]))
            DV.append(dv)
            if dv > MESH_TOL:
                bad.append(f"{name} world vertices max |d| {dv:.3g} > {MESH_TOL}")
        if x["settings"] != y["settings"]:
            bad.append(f"{name} model_settings settings")
        if len(x["mats"]) != len(y["mats"]) or any(np.abs(np.array(a) - np.array(b)).max() > MESH_TOL for a, b in zip(x["mats"], y["mats"])):
            bad.append(f"{name} part matrices")
        if x["identify_id"] != y["identify_id"]:
            bad.append(f"{name} identify_id {x['identify_id']} != {y['identify_id']}")
    g = fa.get(f"Metadata/plate_{n}.gcode", b"")
    return not bad, dict(plate=n, gcode_sha256=sha(g), objects=sorted(ra), max_vertex_d=max(DV),
                         mesh_file_sha256={k: [c["mesh_file_sha"] for c in v["comps"]] for k, v in ra.items()}, differing=bad)


def stl_ident(cur_dir, ref_dir, names):
    bad, rows = [], {}
    for nm in names:
        a = sha((Path(cur_dir) / nm).read_bytes())
        b = sha((Path(ref_dir) / nm).read_bytes())
        rows[nm] = a
        if a != b:
            bad.append(f"{nm} {a[:8]} != {b[:8]}")
    return not bad, rows, bad


def main():
    a = sys.argv[1:]
    new, old = Path(a[0]), Path(a[1])
    plates = [int(x) for x in (a[a.index("--plates") + 1] if "--plates" in a else "3,4").split(",")]
    out = Path(a[a.index("--json") + 1]) if "--json" in a else None
    A, B = read(new), read(old)
    res, ok, broken = [], True, []
    for n in plates:
        o, r = ident(A, B, n)
        ok &= o
        res.append(dict(kind="GATE", **r, ok=o))
        print(f"GATE PLATE-IDENT P{n} new pack == main {old.name} (G-code + md5 + plate json bytes; per object triangle lists, "
              f"settings, identify_id; CAD world vertices <= {MESH_TOL} mm): {'PASS' if o else 'FAIL'} (gcode {r['gcode_sha256'][:8]}; "
              f"{len(r['objects'])} objects; max vertex |d| {r['max_vertex_d']:.3g} mm; differing {r['differing']})")
    stl = a[a.index("--stl") + 1].split(",") if "--stl" in a else None
    if stl:
        cur, ref = stl[0], stl[1]
        names = sorted(p.name for p in Path(cur).glob("*.stl") if p.name.startswith(("Wing_", "Engine_", "Stand_")))
        o, rows, bad = stl_ident(cur, ref, names)
        ok &= o
        res.append(dict(kind="GATE", name="PLATE-IDENT-STL", ok=o, stl_sha256=rows, differing=bad))
        print(f"GATE PLATE-IDENT-STL P3/P4 kit STLs (Wing_*, Engine_*, Stand_*) {cur} == {ref}: {'PASS' if o else 'FAIL'} "
              f"({len(names)} STLs; differing {bad})")
        o, _, bad = stl_ident(cur, ref, names + ["Gear_L_Body_2_Porcelain.stl"])
        print(f"CONTROL PLATE-IDENT-STL with the C31b-changed Gear_L_Body_2: "
              f"{'PASS -> NEGATIVE CONTROL BROKEN' if o else 'FAIL (as required) -> NEGATIVE CONTROL OK'} ({bad})")
        broken += ["stl"] if o else []
        res.append(dict(kind="CONTROL", name="STL Gear_L_Body_2", ok=o, differing=bad))
    # controls
    o, r = ident(A, B, 1)
    print(f"CONTROL PLATE-IDENT P1 (changed by C31b) vs main: {'PASS -> NEGATIVE CONTROL BROKEN' if o else 'FAIL (as required) -> NEGATIVE CONTROL OK'} ({r['differing'][:3]})")
    broken += ["P1"] if o else []
    res.append(dict(kind="CONTROL", name="P1 vs main", ok=o, differing=r["differing"]))
    fa = dict(A[0]); g = bytearray(fa["Metadata/plate_3.gcode"]); g[len(g) // 2] ^= 1; fa["Metadata/plate_3.gcode"] = bytes(g)
    o, r = ident((fa, A[1]), B, 3)
    print(f"CONTROL PLATE-IDENT P3 one G-code byte flipped: {'PASS -> NEGATIVE CONTROL BROKEN' if o else 'FAIL (as required) -> NEGATIVE CONTROL OK'} ({r['differing']})")
    broken += ["byte"] if o else []
    res.append(dict(kind="CONTROL", name="P3 byte", ok=o, differing=r["differing"]))
    pa = copy.deepcopy(A[1])
    nm = sorted(pa[3])[0]
    for c in pa[3][nm]["comps"]:
        for v in c["world"]:
            v[1] += 0.50
    o, r = ident((A[0], pa), B, 3)
    print(f"CONTROL PLATE-IDENT P3 {nm} moved +0.50 y: {'PASS -> NEGATIVE CONTROL BROKEN' if o else 'FAIL (as required) -> NEGATIVE CONTROL OK'} ({r['differing']})")
    broken += ["shift"] if o else []
    res.append(dict(kind="CONTROL", name="P3 item +0.50 y", ok=o, differing=r["differing"]))
    pa = copy.deepcopy(A[1])
    pa[3][nm]["comps"][0]["world"][0][2] += 0.01
    o, r = ident((A[0], pa), B, 3)
    print(f"CONTROL PLATE-IDENT P3 {nm} one vertex +0.01 mm z: {'PASS -> NEGATIVE CONTROL BROKEN' if o else 'FAIL (as required) -> NEGATIVE CONTROL OK'} ({r['differing']})")
    broken += ["vertex"] if o else []
    res.append(dict(kind="CONTROL", name="P3 vertex +0.01", ok=o, differing=r["differing"]))
    if out:
        for r in res:
            r.pop("world", None)
        out.write_text(json.dumps(dict(new=str(new), new_sha256=sha(new.read_bytes()), main=str(old), main_sha256=sha(old.read_bytes()),
                                       mesh_tol=MESH_TOL, results=res, gates_ok=ok, controls_broken=broken), indent=1))
    print(f"SUMMARY PLATE-IDENT: gates {'PASS' if ok else 'FAIL'}; controls broken {broken}")
    sys.exit(0 if ok and not broken else 1)


if __name__ == "__main__":
    main()
