"""N7 kit-21 editable airframe project: the published N6 airframe project (k13 reopened, 12f5de88) with
  plate 1 (P1 body) <- default: the published plate unchanged (N6-P1-TF5 STLs = published N6 P1 STLs); with --p1 the P1
  sliced project (e.g. the held t1-r1): object_1 meshes, object 8 block, item, G-code;
  plate 4 (P6 stand) <- R/n7/r1/stand/run5/sliced.3mf: Stand mesh (+ doors), placed at run5's bed position on plate 4;
  plates 2, 3 (P2, P3) unchanged, byte for byte (objects and G-code).
usage: kit21_airframe.py OUT.3mf [--p1 P1_SLICED.3mf]
t1_3mf.py built the T1 project from the same k13 project (same object ids and settings), and run5 was sliced with the
published project settings (only the tower lists differ), so this is a member splice, not a re-layout."""
import sys, re, json, zipfile, hashlib, copy
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import kit21_spec as K

PUBPROJ = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf/AirbusA380-P2S.3mf")
PUBPROJ_SHA = "12f5de88bc218db737bbb2aae25c65a99065dc4245ab8f5f21fcedbccb0af7ae"
p1, _, rest = K.args(sys.argv[1:])
out = Path(rest[0])
H = lambda b: hashlib.sha256(b).hexdigest()
assert H(PUBPROJ.read_bytes()) == PUBPROJ_SHA
zp, z1, z5 = zipfile.ZipFile(PUBPROJ), (zipfile.ZipFile(p1) if p1 is not None else None), zipfile.ZipFile(K.P6)
SRCS = ([(1, z1)] if z1 is not None else []) + [(4, z5)]
OFF4 = (307.2, -307.2)                       # plate 4 origin of a 4-plate Bambu project (2 columns, 256 x 1.2 pitch)

top = zp.read("3D/3dmodel.model").decode()
top1 = z1.read("3D/3dmodel.model").decode() if z1 is not None else None
blk = lambda t, i: re.search(r'  <object id="%d" .*?</object>\n' % i, t, re.S).group(0)
item = lambda t, i: re.search(r'  <item objectid="%d" [^>]*/>' % i, t).group(0)
if z1 is not None:
    top = top.replace(blk(top, 8), blk(top1, 8)).replace(item(top, 8), item(top1, 8))
t5 = z5.read("3D/3dmodel.model").decode()
for pub_id, r5_id in ((40, 2), (42, 4)):
    tf = re.search(r'transform="([^"]*)"', item(t5, r5_id)).group(1).split()
    tf[9], tf[10] = repr(float(tf[9]) + OFF4[0]), repr(float(tf[10]) + OFF4[1])
    old = item(top, pub_id)
    top = top.replace(old, re.sub(r'transform="[^"]*"', 'transform="%s"' % " ".join(tf), old))

ms = zp.read("Metadata/model_settings.config").decode()
ms1 = z1.read("Metadata/model_settings.config").decode() if z1 is not None else None
ms5 = z5.read("Metadata/model_settings.config").decode()
oblk = lambda t, i: re.search(r'  <object id="%d">.*?</object>\n' % i, t, re.S).group(0)
if z1 is not None:
    ms = ms.replace(oblk(ms, 8), oblk(ms1, 8))
for pub_id, r5_id in ((40, 2), (42, 4)):
    a, b = oblk(ms, pub_id), oblk(ms5, r5_id)
    new = a
    for pat in (r'<metadata face_count="\d+"/>', r'<mesh_stat face_count="\d+"', r'key="matrix" value="[^"]*"',
                r'key="source_offset_x" value="[^"]*"', r'key="source_offset_y" value="[^"]*"', r'key="source_offset_z" value="[^"]*"'):
        new = new.replace(re.search(pat, a).group(0), re.search(pat, b).group(0))
    ms = ms.replace(a, new)

objs = {}
for pub_f, r5_f, ids in (("3D/Objects/object_13.model", "3D/Objects/object_1.model", ((1, 39), ("00010000", "000d0000"))),
                         ("3D/Objects/object_14.model", "3D/Objects/object_2.model", ((3, 41), ("00020000", "000e0000")))):
    t = z5.read(r5_f).decode()
    (a, b), (ua, ub) = ids
    t, n = re.subn(r'<object id="%d" p:UUID="%s-' % (a, ua), '<object id="%d" p:UUID="%s-' % (b, ub), t)
    assert n == 1, (r5_f, n)
    objs[pub_f] = t.encode()
doors_same = objs["3D/Objects/object_14.model"] == zp.read("3D/Objects/object_14.model")

pblk = lambda t: re.findall(r"  <plate>.*?</plate>", t, re.S)
si = zp.read("Metadata/slice_info.config").decode()
for k, z in SRCS:
    src = pblk(z.read("Metadata/slice_info.config").decode())[0]
    si = si.replace(pblk(si)[k-1], re.sub(r'key="index" value="\d+"', f'key="index" value="{k}"', src, count=1))
fseq = json.loads(zp.read("Metadata/filament_sequence.json")) if "Metadata/filament_sequence.json" in zp.namelist() else None
if fseq is not None:
    for k, z in SRCS:
        if "Metadata/filament_sequence.json" in z.namelist():
            fseq[f"plate_{k}"] = json.loads(z.read("Metadata/filament_sequence.json"))["plate_1"]
STEMS = ("plate_%d.gcode", "plate_%d.gcode.md5", "plate_%d.png", "plate_%d_small.png", "plate_no_light_%d.png",
         "top_%d.png", "pick_%d.png", "plate_%d.json")
plate_members = {}
for k, z in SRCS:
    for s in STEMS:
        if "Metadata/" + s % 1 in z.namelist():
            plate_members["Metadata/" + s % k] = z.read("Metadata/" + s % 1)
replace = {"3D/3dmodel.model": top.encode(), **({"3D/Objects/object_1.model": z1.read("3D/Objects/object_1.model")} if z1 is not None else {}),
           "Metadata/model_settings.config": ms.encode(), "Metadata/slice_info.config": si.encode(), **objs}
if fseq is not None:
    replace["Metadata/filament_sequence.json"] = json.dumps(fseq).encode()
drop = set(plate_members)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
    for i in zp.infolist():
        if i.filename in drop:
            continue
        zo.writestr(copy.copy(i), replace.get(i.filename, zp.read(i.filename)))
    for n in sorted(plate_members):
        zo.writestr(zipfile.ZipInfo(n, (2026, 12, 23, 0, 0, 0)), plate_members[n], zipfile.ZIP_DEFLATED)

import xml.dom.minidom as X
zr = zipfile.ZipFile(out)
assert zr.testzip() is None
for f in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config"):
    X.parseString(zr.read(f))
want = {1: H((z1 or zp).read("Metadata/plate_1.gcode")), 2: H(zp.read("Metadata/plate_2.gcode")), 3: H(zp.read("Metadata/plate_3.gcode")),
        4: H(z5.read("Metadata/plate_1.gcode"))}
for k in range(1, 5):
    g = zr.read(f"Metadata/plate_{k}.gcode")
    md5 = zr.read(f"Metadata/plate_{k}.gcode.md5").decode().strip().upper()
    print(f"airframe plate {k}: sha {H(g)[:12]} {'MATCH' if H(g) == want[k] else 'MISMATCH'}, md5 {'OK' if hashlib.md5(g).hexdigest().upper() == md5 else 'BAD'}")
    assert H(g) == want[k] and hashlib.md5(g).hexdigest().upper() == md5
print(f"doors mesh identical to published: {doors_same}; wrote {out} ({out.stat().st_size} bytes) sha256 {H(out.read_bytes())}")
