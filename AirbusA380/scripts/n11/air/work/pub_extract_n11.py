"""Publish helper: extract the exact sliced meshes of one plate of a Bambu sliced/project 3MF as STLs, one per
part, in the printer-plate frame (build item transform x component transform), with the part's AMS slot.
  python pub_extract.py <src.3mf> <plate> --list
  python pub_extract.py <src.3mf> <plate> <outdir> <prefix> [name-map json]
Part slot = part 'extruder' metadata, else the object's. Prints one line per written STL: name, slot, tris, sha256."""
import sys, zipfile, re, json, hashlib, struct, numpy as np, xml.etree.ElementTree as ET
NS = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
PNS = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}"

def T(s):
    if not s: return np.eye(4)
    v = [float(x) for x in s.split()]; M = np.eye(4); M[:3, :3] = np.array(v[:9]).reshape(3, 3).T   # 3MF row-vector convention
    M[:3, 3] = v[9:12]; return M

def mesh_of(z, path, oid):
    verts, tris, cur, want = [], [], None, False
    with z.open(path.lstrip("/")) as f:
        for ev, el in ET.iterparse(f, events=("start", "end")):
            if ev == "start" and el.tag == NS + "object": want = el.get("id") == str(oid)
            elif ev == "end" and want and el.tag == NS + "vertex": verts.append((float(el.get("x")), float(el.get("y")), float(el.get("z"))))
            elif ev == "end" and want and el.tag == NS + "triangle": tris.append((int(el.get("v1")), int(el.get("v2")), int(el.get("v3"))))
            elif ev == "end" and el.tag == NS + "object" and want: break
            if ev == "end" and el.tag in (NS + "vertex", NS + "triangle"): el.clear()
    return np.array(verts, float), np.array(tris, np.int64)

def write_stl(p, V, F, name):
    tri = V[F]; n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); l = np.linalg.norm(n, axis=1); l[l == 0] = 1; n = n / l[:, None]
    rec = np.zeros(len(F), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]); rec["n"] = n; rec["v"] = tri
    with open(p, "wb") as f:
        f.write((__import__("os").environ.get("PUB_HDR","MERIDIAN 380 N10 ") + name)[:80].ljust(80).encode()); f.write(struct.pack("<I", len(F))); f.write(rec.tobytes())

def parts(src, plate):
    z = zipfile.ZipFile(src); ms = ET.fromstring(z.read("Metadata/model_settings.config"))
    objs = {}
    for o in ms.findall("object"):
        md = {m.get("key"): m.get("value") for m in o.findall("metadata")}
        pl = [dict(id=p.get("id"), subtype=p.get("subtype", "normal_part"), **{m.get("key"): m.get("value") for m in p.findall("metadata")}) for p in o.findall("part")]
        objs[o.get("id")] = (md, pl)
    on = None
    for p in ms.findall("plate"):
        md = {m.get("key"): m.get("value") for m in p.findall("metadata")}
        if md.get("plater_id") == str(plate):
            on = [ {m.get("key"): m.get("value") for m in mi.findall("metadata")}.get("object_id") for mi in p.findall("model_instance")]
    root = ET.fromstring(z.read("3D/3dmodel.model"))
    res = {o.get("id"): o for o in root.iter(NS + "object")}
    items = {i.get("objectid"): T(i.get("transform")) for i in root.iter(NS + "item")}
    out = []
    for oid in on:
        md, pl = objs[oid]; o = res[oid]; comps = o.findall(NS + "components/" + NS + "component")
        for c in comps:
            pid = c.get("objectid"); pinfo = [p for p in pl if p["id"] == pid]
            pinfo = pinfo[0] if pinfo else {}
            if pinfo.get("subtype", "normal_part") != "normal_part": continue
            slot = int(pinfo.get("extruder") or md.get("extruder") or 1)
            out.append(dict(obj=md.get("name"), part=pinfo.get("name", md.get("name")), slot=slot, path=c.get(PNS + "path"), pid=pid,
                            M=items[oid] @ T(c.get("transform"))))
    return z, out

if __name__ == "__main__":
    src, plate = sys.argv[1], int(sys.argv[2]); z, ps = parts(src, plate)
    if sys.argv[3] == "--list":
        for p in ps: print("PART", p["obj"], "|", p["part"], "| slot", p["slot"], "|", p["path"], p["pid"])
        sys.exit(0)
    outd, prefix = sys.argv[3], sys.argv[4]; nm = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else {}
    for p in ps:
        V, F = mesh_of(z, p["path"], p["pid"]); V = (np.c_[V, np.ones(len(V))] @ p["M"].T)[:, :3]
        key = "%s|%s" % (p["obj"], p["part"])
        clean = re.sub(r"-\d$", "", re.sub(r"__(white|charcoal|alloy|red)$", "", re.sub(r"_\d+$", "", re.sub(r"^P\d-", "", p["part"]))))
        base = nm.get(key, prefix + clean)
        name = "%s-%d.stl" % (base, p["slot"]); fp = outd + "/" + name; write_stl(fp, V, F, name)
        print("STL %s slot %d tris %d bbox %s..%s sha256 %s src %s" % (name, p["slot"], len(F), np.round(V.min(0), 2).tolist(), np.round(V.max(0), 2).tolist(),
              hashlib.sha256(open(fp, "rb").read()).hexdigest(), key), flush=True)
