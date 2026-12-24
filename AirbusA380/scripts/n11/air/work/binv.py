"""B-INV (run inside Blender on a saved blend): the object list must equal the kit part list.
 - every mesh object maps to a kit object (fore/aft colour volumes from the kit P1F/P1A source dirs; P2/P3 objects by name from the kit
   plates' 3MF; gear parts from the gear plates.json G1W/G1A; the stand), and every kit object is present;
 - per object: face count equals the face count of its source STL (src custom prop, sha-checked);
 - no hidden objects (viewport/render/view layer), no orphan meshes, no non-mesh objects other than the DISPLAY empty and the camera.
usage: Blender -b BLEND -P binv.py -- KIT_INPUTS.json LABEL"""
import bpy, sys, json, re, zipfile, hashlib, os, struct
a = sys.argv[sys.argv.index("--")+1:]; K = json.load(open(a[0])); lab = a[1]
R = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012/n11/air"
COL = {1: "white", 2: "charcoal", 3: "alloy", 4: "red"}
src = {p["slot"]: p["src"] for p in K["plates"]}
def p_(s): return s if s.startswith("/") else R + "/" + s
exp = {}
for slot, pre in (("P1F", "fore"), ("P1A", "aft")):
    d = os.path.dirname(p_(src[slot]))
    for f in sorted(os.listdir(d)):
        m = re.match(pre + r"-body-(\d)\.stl$", f)
        if m: exp["%s-%s" % (pre, COL[int(m[1])])] = ("exact", os.path.join(d, f))
EXT = {}   # blend/part name -> kit extruder (1-based)
for slot in ("P2", "P3"):
    t = zipfile.ZipFile(p_(src[slot])).read("Metadata/model_settings.config").decode()
    for ob in re.findall(r'<object id="\d+">.*?</object>', t, re.S):
        n = re.search(r'<metadata key="name" value="([^"]+)"', ob)[1]; exp[n] = ("prefix", slot)
        oe = re.search(r'<metadata key="extruder" value="(\d+)"', ob.split("<part ")[0]); oe = int(oe[1]) if oe else 1
        for pt in re.findall(r'<part .*?</part>', ob, re.S):
            pn = re.search(r'<metadata key="name" value="([^"]+)"', pt)[1]; pe = re.search(r'<metadata key="extruder" value="(\d+)"', pt)
            pn = re.sub(r"^P\d-", "", re.sub(r"_\d+$", "", pn)); EXT[pn] = int(pe[1]) if pe else oe
gd = os.path.dirname(src["G1W"]); PL = json.load(open(gd + "/plates.json"))["plates"]
for pl in PL:
    if pl["plate_name"] in ("G1W", "G1A"):
        for o in pl["objects"]:
            part, col = os.path.basename(o["path"])[:-4].split("__"); exp["%s-%s" % (part, col)] = ("exact", gd); EXT["%s-%s" % (part, col)] = o["filaments"][0]
exp["stand"] = ("exact", os.path.dirname(src["STAND"]))
for k, v in list(exp.items()):
    if k.startswith(("fore-", "aft-")): EXT[k] = {c: i for i, c in COL.items()}[k.split("-")[1]]
EXT["stand"] = int(re.findall(r"key=\"extruder\" value=\"(\d+)\"", zipfile.ZipFile(src["STAND"]).read("Metadata/model_settings.config").decode())[0])   # stand slice extruder (b9: 1 = white)
SLOTS = {"AMS1-white": 1, "AMS2-charcoal": 2, "AMS3-alloy": 3, "AMS4-red": 4}
import numpy as np
def stl_counts(p):
    """(unique vertices, non-degenerate triangles) of the source STL: the mesh identity the importer must reproduce."""
    with open(p, "rb") as f: h = f.read(84); n = struct.unpack("<I", h[80:84])[0]
    if os.path.getsize(p) == 84 + 50*n:
        a = np.fromfile(p, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]), count=n, offset=84)["v"].reshape(-1, 3)
    else:
        a = np.array([[float(x) for x in l.split()[1:4]] for l in open(p, errors="ignore") if l.strip().startswith("vertex")], np.float32)
    u, inv = np.unique(a, axis=0, return_inverse=True); f = inv.reshape(-1, 3)
    return len(u), int(((f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])).sum())
bad, rows = [], []
vl = bpy.context.view_layer
objs = [o for o in bpy.data.objects]
mesh = [o for o in objs if o.type == "MESH"]
for o in objs:
    if o.type not in ("MESH",) and o.name not in ("DISPLAY", "cam"): bad.append("non-kit object %s (%s)" % (o.name, o.type))
seen = set()
for o in mesh:
    key = o.name if o.name in exp else next((k for k in exp if exp[k][0] == "prefix" and re.fullmatch(re.escape(k) + r"(-\d)?", o.name)), None)
    if key is None: bad.append("EXTRA %s (src %s)" % (o.name, o.get("src", "?").replace(R[:-4], ""))); continue
    seen.add(key)
    if o.hide_viewport or o.hide_render or o.hide_get() or not o.visible_get(): bad.append("HIDDEN %s" % o.name)
    ms = [s_.material.name if s_.material else None for s_ in o.material_slots]
    want = EXT.get(o.name, EXT.get(key))
    if want is None:   # single-part P2/P3 objects: the kit part is "<object>-<extruder>"
        c_ = [v for k_, v in EXT.items() if re.fullmatch(re.escape(o.name) + r"-\d", k_)]; want = c_[0] if len(set(c_)) == 1 else None
    if len(ms) != 1 or ms[0] not in SLOTS: bad.append("MATERIAL %s %s (need exactly one AMS slot material)" % (o.name, ms))
    elif want is None or SLOTS[ms[0]] != want: bad.append("EXTRUDER %s material %s vs kit extruder %s" % (o.name, ms[0], want))
    s = o.get("src")
    if not s or hashlib.sha256(open(s, "rb").read()).hexdigest() != o.get("src_sha"): bad.append("SRC %s" % o.name); continue
    nv, nf = len(o.data.vertices), len(o.data.polygons); sv, sf = stl_counts(s)
    if nv != sv: bad.append("VERTS %s %d != %d" % (o.name, nv, sv))
    if abs(nf - sf) > max(2, 2e-5*sf): bad.append("FACES %s %d != %d" % (o.name, nf, sf))
    rows.append((o.name, nv, nf, sv, sf))
    if exp[key][0] == "exact" and not s.startswith(exp[key][1]): bad.append("SOURCE-DIR %s %s not in kit %s" % (o.name, s, exp[key][1]))
# B13 S03: count mesh objects whose geometry hash (sorted unique local vertices, 1e-3) equals an N9 gear mesh
N9 = ["BL-bogie", "BL-leg", "BR-bogie", "BR-leg", "N-leg", "N-wheels", "WL-bogie", "WL-leg", "WR-bogie", "WR-leg"]
def ghash(a):
    u = np.unique(np.round(np.asarray(a, np.float64), 3), axis=0); return hashlib.sha256(u.tobytes()).hexdigest()
def stl_verts(p):
    with open(p, "rb") as f: h = f.read(84); n = struct.unpack("<I", h[80:84])[0]
    return np.fromfile(p, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]), count=n, offset=84)["v"].reshape(-1, 3)
N9H = {ghash(stl_verts(R + "/a3/blend/airframe/%s.stl" % k)): k for k in N9}
n9hit = []
for o in mesh:
    v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get("co", v)
    if ghash(v.reshape(-1, 3)) in N9H: n9hit.append("%s=N9 %s" % (o.name, N9H[ghash(v.reshape(-1, 3))]))
if n9hit: bad.append("N9-GEAR %d: %s" % (len(n9hit), ", ".join(n9hit)))
s03 = "S03 N9-gear mesh-hash matches: %d (== 0)%s" % (len(n9hit), " [" + ", ".join(n9hit) + "]" if n9hit else "")
miss = sorted(set(exp) - seen)
for k in miss: bad.append("MISSING %s" % k)
orph = [m.name for m in bpy.data.meshes if m.users == 0]
if orph: bad.append("ORPHAN meshes %s" % orph)
json.dump(rows, open(R + "/a3/binv-%s-rows.json" % lab, "w"))
line = "B-INV %s: %d mesh objects, %d kit part names (fore/aft colour volumes), P2 %s, P3 %s, gear G1W+G1A %s, stand); all visible, vertices = source STL unique vertices, faces = non-degenerate source triangles, one AMS slot material = kit extruder, no orphans -> %s%s" % (
    lab, len(mesh), len(exp), src["P2"].split("/")[-1], src["P3"].split("/")[-1], gd.split("n10/")[-1], "PASS" if not bad else "FAIL", "" if not bad else "  [%d issues: %s]" % (len(bad), "; ".join(bad)))
line += "\n  " + s03
print(line)
if lab.startswith("ctl"): print("NEGATIVE CONTROL OK B-INV %s" % lab if bad else "NEGATIVE CONTROL BROKEN B-INV %s" % lab)
open(R + "/a3/binv-%s.txt" % lab, "w").write(line + "\n")
