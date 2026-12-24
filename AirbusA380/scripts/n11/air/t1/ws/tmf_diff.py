"""Transform-keyed 3MF staging diff (C02 style): object id/name/order, composed build x component transforms, per-object mesh sha,
plate/model/project settings. usage: tmf_diff.py A.3mf B.3mf  -> prints NON-MESH differences count."""
import sys, zipfile, re, hashlib, json
import xml.etree.ElementTree as ET
NS = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02", "p": "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"}
def load(f):
    z = zipfile.ZipFile(f); names = z.namelist(); R = {}
    root = ET.fromstring(z.read("3D/3dmodel.model"))
    objs = {}
    for o in root.iter("{%s}object" % NS["m"]):
        comps = [(c.get("{%s}path" % NS["p"]), c.get("objectid"), c.get("transform")) for c in o.iter("{%s}component" % NS["m"])]
        mesh = o.find("m:mesh", NS)
        objs[o.get("id")] = dict(name=o.get("name"), comps=comps, mesh=hashlib.sha256(ET.tostring(mesh)).hexdigest()[:12] if mesh is not None else None)
    build = [(i.get("objectid"), i.get("transform"), i.get("printable")) for i in root.iter("{%s}item" % NS["m"])]
    sub = {}
    for n in names:
        if n.startswith("3D/Objects/"):
            r = ET.fromstring(z.read(n))
            for o in r.iter("{%s}object" % NS["m"]):
                m = o.find("m:mesh", NS); v = m.find("m:vertices", NS); t = m.find("m:triangles", NS)
                sub[(n, o.get("id"))] = dict(nv=len(v), nt=len(t), sha=hashlib.sha256(z.read(n)).hexdigest()[:12])
    meta = root.findall("m:metadata", NS)
    ms = z.read("Metadata/model_settings.config").decode() if "Metadata/model_settings.config" in names else ""
    ps = json.loads(z.read("Metadata/project_settings.config")) if "Metadata/project_settings.config" in names else {}
    fs = z.read("Metadata/filament_sequence.json").decode() if "Metadata/filament_sequence.json" in names else ""
    return dict(objs=objs, build=build, sub=sub, ms=ms, ps=ps, fs=fs, meta=[(m.get("name"), m.text) for m in meta], names=sorted(n for n in names if not n.endswith(".png")))
A, B = load(sys.argv[1]), load(sys.argv[2]); nd = []
if [x[0] for x in A["build"]] != [x[0] for x in B["build"]]: nd.append(("build order/ids", [x[0] for x in A["build"]], [x[0] for x in B["build"]]))
for a, b in zip(A["build"], B["build"]):
    if a[1:] != b[1:]: nd.append(("build transform", a, b))
for k in sorted(set(A["objs"]) | set(B["objs"])):
    a, b = A["objs"].get(k), B["objs"].get(k)
    if a is None or b is None: nd.append(("object missing", k, a, b)); continue
    if a["name"] != b["name"]: nd.append(("name", k, a["name"], b["name"]))
    ca = [(p, i, t) for p, i, t in a["comps"]]; cb = [(p, i, t) for p, i, t in b["comps"]]
    if [(p, i) for p, i, t in ca] != [(p, i) for p, i, t in cb]: nd.append(("component refs", k, ca, cb))
    for x, y in zip(ca, cb):
        if x[2] != y[2]: nd.append(("component transform", k, x, y))
def norm_ms(s): s = re.sub(r"<mesh_stat face_count=\"\d+\"", "<mesh_stat face_count=\"\"", s); return re.sub(r'(key="(source_file|source_volume_id|source_object_id|source_offset_[xyz])" value=")[^"]*', r"\1", s)
if norm_ms(A["ms"]) != norm_ms(B["ms"]):
    la, lb = norm_ms(A["ms"]).splitlines(), norm_ms(B["ms"]).splitlines()
    import difflib; d = [l for l in difflib.unified_diff(la, lb, lineterm="", n=0) if l[:1] in "+-" and not l.startswith(("+++", "---"))]
    nd.append(("model_settings", d[:40]))
pk = sorted(set(A["ps"]) | set(B["ps"])); pd = [(k, A["ps"].get(k), B["ps"].get(k)) for k in pk if A["ps"].get(k) != B["ps"].get(k)]
if pd: nd.append(("project_settings", pd))
if A["fs"] != B["fs"]: nd.append(("filament_sequence", A["fs"][:200], B["fs"][:200]))
if [n for n in A["names"] if not n.startswith("3D/Objects/")] != [n for n in B["names"] if not n.startswith("3D/Objects/")]: nd.append(("package parts", A["names"], B["names"]))
md = [(k, A["sub"].get(k), B["sub"].get(k)) for k in sorted(set(A["sub"]) | set(B["sub"])) if A["sub"].get(k) != B["sub"].get(k)]
for x in nd: print("NONMESH", json.dumps(x, default=str)[:1500])
for x in md: print("MESH", x)
print("TMF-DIFF %s vs %s: non-mesh differences %d, mesh differences %d" % (sys.argv[1], sys.argv[2], len(nd), len(md)))
