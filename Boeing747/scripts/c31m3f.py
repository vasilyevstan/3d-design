"""C31 F8-LIFT: Bambu 3MF helpers (no slicing).

- plate_objects(prj, plate): the build objects on a plate with their item / component transforms and normal-part names.
- c31_bed_parts(kit, name, R, bbmin): C31 kit meshes of one printed object (aircraft frame, slot groups) mapped to a bed frame by
  the rotation R and the bbox-min translation.
- swap_meshes(src, dst, plate, new): rewrite the normal-part meshes of the named objects (bed-frame (V, F) per part name) in the
  part's own local frame; every other zip entry is copied byte-for-byte.  Returns the list of changed zip entries.
D-C31-F8-1 (P3 archive): the FINAL-I primary recipe project with the run76kit (C31) wing and engine meshes at the surrogate poses.
"""
import json
import math
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import trimesh

NS3 = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
NSP = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"
BED_W, PLATE_GAP = 256.0, 1.2
for _p, _u in (("", NS3[1:-1]), ("p", NSP[1:-1]), ("BambuStudio", "http://schemas.bambulab.com/package/2021")):
    ET.register_namespace(_p, _u)


def tf3(s):
    a = np.array([float(x) for x in s.split()]) if s else np.r_[np.eye(3).ravel(), np.zeros(3)]
    return a.reshape(4, 3)


def meta(e, k):
    return next((m.get("value") for m in e.findall("metadata") if m.get("key") == k), None)


def plate_origin(n_plates, plate):
    cols = max(1, math.ceil(math.sqrt(n_plates)))
    k = plate - 1
    return np.array([(k % cols) * BED_W * PLATE_GAP, -(k // cols) * BED_W * PLATE_GAP, 0.0])


def plate_objects(prj, plate):
    with zipfile.ZipFile(prj) as z:
        cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
        root = ET.fromstring(z.read("3D/3dmodel.model"))
    plates = cfg.findall("plate")
    on = [meta(mi, "object_id") for pl in plates if int(meta(pl, "plater_id")) == plate for mi in pl.findall("model_instance")]
    org = plate_origin(len(plates), plate)
    items = {it.get("objectid"): tf3(it.get("transform")) for it in root.iter(NS3 + "item")}
    cobj = {o.get("id"): o for o in cfg.findall("object")}
    out = []
    for ob in root.iter(NS3 + "object"):
        oid = ob.get("id")
        if oid not in on:
            continue
        parts = {p.get("id"): (p.get("subtype"), meta(p, "name")) for p in cobj[oid].findall("part")}
        comps = [dict(cid=c.get("objectid"), path=c.get(NSP + "path").lstrip("/"), T=tf3(c.get("transform")),
                      subtype=parts[c.get("objectid")][0], part=parts[c.get("objectid")][1]) for c in ob.iter(NS3 + "component")]
        out.append(dict(name=meta(cobj[oid], "name"), oid=oid, T=items[oid], comps=comps, org=org))
    return out


def read_part(z, path, cid):
    mo = next(o for o in ET.fromstring(z.read(path)).iter(NS3 + "object") if o.get("id") == cid)
    V = np.array([[float(v.get(a)) for a in "xyz"] for v in mo.iter(NS3 + "vertex")])
    F = np.array([[int(t.get(a)) for a in ("v1", "v2", "v3")] for t in mo.iter(NS3 + "triangle")])
    return V, F


def to_bed(V, Tc, Ti, org):
    return (V @ Tc[:3] + Tc[3]) @ Ti[:3] + Ti[3] - org


def from_bed(V, Tc, Ti, org):
    return ((V + org - Ti[3]) @ np.linalg.inv(Ti[:3]) - Tc[3]) @ np.linalg.inv(Tc[:3])


def rz(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def kit_slots(kit, grp):
    geo = json.loads((Path(kit) / "geometry.json").read_text())
    out = {}
    for p in geo["parts"][grp]:
        m = trimesh.load(Path(kit) / "stl" / p["stl"], process=True)     # STL soup -> shared vertices (3MF needs a manifold mesh)
        assert len(trimesh.grouping.group_rows(m.edges_sorted, require_count=1)) == 0, (p["stl"], "open edges")   # closed (2 kit parts carry non-manifold shared edges, as in the STL path)
        v, f = np.asarray(m.vertices, float), np.asarray(m.faces)
        if p["slot"] in out:
            v0, f0 = out[p["slot"]]
            out[p["slot"]] = (np.vstack([v0, v]), np.vstack([f0, f + len(v0)]))
        else:
            out[p["slot"]] = (v, f)
    return out, geo


def c31_bed_parts(kit, name, R, bbmin):
    """{slot: (V_bed, F)}: aircraft-frame slot meshes rotated by R and translated so the union bbox min = bbmin (x, y, z)."""
    sl, _ = kit_slots(kit, name)
    allv = np.vstack([v for v, _ in sl.values()]) @ R.T
    t = np.asarray(bbmin, float) - allv.min(0)
    return {s: (v @ R.T + t, f) for s, (v, f) in sl.items()}, t


def _mesh_xml(mo, V, F):
    mesh = mo.find(NS3 + "mesh")
    for ch in list(mesh):
        mesh.remove(ch)
    ve = ET.SubElement(mesh, NS3 + "vertices")
    for x, y, z_ in V:
        ET.SubElement(ve, NS3 + "vertex", x=f"{x:.9g}", y=f"{y:.9g}", z=f"{z_:.9g}")
    te = ET.SubElement(mesh, NS3 + "triangles")
    for a, b, c in F:
        ET.SubElement(te, NS3 + "triangle", v1=str(int(a)), v2=str(int(b)), v3=str(int(c)))


def swap_meshes(src, dst, plate, new, cfg_patch=None):
    """new: {object name: {part name: (V_bed, F)}}.  cfg_patch(cfg_root) may edit model_settings (e.g. brim keys)."""
    objs = {o["name"]: o for o in plate_objects(src, plate)}
    edits = {}                                       # path -> {cid: (V_local, F)}
    for nm, parts in new.items():
        o = objs[nm]
        for c in o["comps"]:
            if c["part"] in parts:
                V, F = parts[c["part"]]
                edits.setdefault(c["path"], {})[c["cid"]] = (from_bed(np.asarray(V, float), c["T"], o["T"], o["org"]), F)
        want = set(parts)
        have = {c["part"] for c in o["comps"] if c["subtype"] == "normal_part"}
        assert want == have, (nm, want, have)
    changed = []
    with zipfile.ZipFile(src) as z, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as zo:
        for e in z.namelist():
            data = z.read(e)
            if e in edits:
                root = ET.fromstring(data)
                for mo in root.iter(NS3 + "object"):
                    if mo.get("id") in edits[e]:
                        _mesh_xml(mo, *edits[e][mo.get("id")])
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                changed.append(e)
            elif e == "Metadata/model_settings.config" and cfg_patch is not None:
                root = ET.fromstring(data)
                cfg_patch(root)
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
                changed.append(e)
            zo.writestr(e, data)
    return changed


def bed_parts(prj, plate, normal_only=True):
    """{object name: {part name: (V_bed, F)}} for a plate."""
    out = {}
    with zipfile.ZipFile(prj) as z:
        for o in plate_objects(prj, plate):
            d = {}
            for c in o["comps"]:
                if normal_only and c["subtype"] != "normal_part":
                    continue
                V, F = read_part(z, c["path"], c["cid"])
                d[c["part"]] = (to_bed(V, c["T"], o["T"], o["org"]), F)
            out[o["name"]] = d
    return out
