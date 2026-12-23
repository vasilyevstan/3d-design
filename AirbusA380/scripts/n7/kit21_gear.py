"""N7 kit-21 editable gear project: plate 1 <- the N7 stand set (default kit21_spec.P4 = reopened re-slice of R/n7/r1/plates/p4-r8-fb2/sliced.3mf, kit P4), plates 2-3
<- the published N6 gear project plates 1-2 (fb4 bogies + nose wheels = kit P5, legs = kit P7), objects and G-code byte for byte.
The P4 objects are renumbered after the gear objects (ids +28, object files object_15..19, Bambu UUID scheme by object index);
the gear items move to plates 2 and 3 of a 3-plate bed grid (2 columns, 307.2 mm pitch).
usage: kit21_gear.py OUT.3mf [--p4 P4_SLICED.3mf]"""
import sys, re, json, zipfile, hashlib, copy
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import kit21_spec as K

GEAR = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf/AirbusA380-gear-P2S.3mf")
GEAR_SHA = "e57f9a2f"
a = sys.argv[1:]
p4 = Path(a[a.index("--p4") + 1]) if "--p4" in a else K.P4
out = Path(a[0])
H = lambda b: hashlib.sha256(b).hexdigest()
assert H(GEAR.read_bytes()).startswith(GEAR_SHA)
zg, z4 = zipfile.ZipFile(GEAR), zipfile.ZipFile(p4)
PITCH = 307.2
MOVE = {1: (PITCH, 0.0), 2: (-PITCH, -PITCH)}          # gear plate 1 -> grid (1,0); gear plate 2 (1,0) -> grid (0,1)

tg = zg.read("3D/3dmodel.model").decode()
t4 = z4.read("3D/3dmodel.model").decode()
gids = [int(i) for i in re.findall(r'<object id="(\d+)"', tg)]
ID = max(gids)                                          # 28
NOBJ = len(re.findall(r'<item objectid=', tg))          # 14 gear objects
nfile = len([n for n in zg.namelist() if n.startswith("3D/Objects/")])
p4_objs = re.findall(r'  <object id="(\d+)" p:UUID="[^"]*" type="model">', t4)
idx = {int(o): NOBJ + k + 1 for k, o in enumerate(p4_objs)}  # p4 top object -> new object index (15..19)

msg = zg.read("Metadata/model_settings.config").decode()
pl = re.findall(r"  <plate>.*?</plate>", msg, re.S)
plate_of = {}
for k, p in enumerate(pl, 1):
    for oid in re.findall(r'key="object_id" value="(\d+)"', p):
        plate_of[int(oid)] = k
def move_item(m):
    oid, tf = int(m.group(1)), m.group(2).split()
    dx, dy = MOVE[plate_of[oid]]
    tf[9], tf[10] = repr(round(float(tf[9]) + dx, 6)), repr(round(float(tf[10]) + dy, 6))
    return m.group(0).replace(m.group(2), " ".join(tf))
tg = re.sub(r'<item objectid="(\d+)" [^>]*transform="([^"]*)"', move_item, tg)

def renum_top(t):
    t = re.sub(r'<object id="(\d+)" p:UUID="[0-9a-f]{8}-61cb', lambda m: '<object id="%d" p:UUID="%08x-61cb' % (int(m.group(1)) + ID, idx[int(m.group(1))]), t)
    t = re.sub(r'p:path="/3D/Objects/object_(\d+)\.model" objectid="(\d+)" p:UUID="([0-9a-f]{4})([0-9a-f]{4})-b206',
               lambda m: 'p:path="/3D/Objects/object_%d.model" objectid="%d" p:UUID="%04x%s-b206' % (int(m.group(1)) + nfile, int(m.group(2)) + ID, NOBJ + int(m.group(3), 16), m.group(4)), t)
    t = re.sub(r'<item objectid="(\d+)" p:UUID="[0-9a-f]{8}-b1ec', lambda m: '<item objectid="%d" p:UUID="%08x-b1ec' % (int(m.group(1)) + ID, int(m.group(1)) + ID), t)
    return t
res4 = renum_top(re.search(r"<resources>\n(.*?)\n </resources>", t4, re.S).group(1))
items4 = renum_top("\n".join(re.findall(r"  <item objectid=[^>]*/>", t4)))
tg = tg.replace("\n </resources>", "\n" + res4 + "\n </resources>", 1)
tg = tg.replace("\n </build>", "\n" + items4 + "\n </build>", 1)

objfiles = {}
for n in z4.namelist():
    m = re.fullmatch(r"3D/Objects/object_(\d+)\.model", n)
    if m:
        t = z4.read(n).decode()
        t, c = re.subn(r'<object id="(\d+)" p:UUID="([0-9a-f]{4})([0-9a-f]{4})-81cb',
                       lambda q: '<object id="%d" p:UUID="%04x%s-81cb' % (int(q.group(1)) + ID, NOBJ + int(q.group(2), 16), q.group(3)), t)
        assert c >= 1
        objfiles["3D/Objects/object_%d.model" % (int(m.group(1)) + nfile)] = t.encode()

ms4 = z4.read("Metadata/model_settings.config").decode()
obj4 = re.findall(r"  <object id=\"\d+\">.*?</object>\n", ms4, re.S)
obj4 = [re.sub(r'<part id="(\d+)"', lambda m: '<part id="%d"' % (int(m.group(1)) + ID),
               re.sub(r'<object id="(\d+)">', lambda m: '<object id="%d">' % (int(m.group(1)) + ID), o)) for o in obj4]
pl4 = re.findall(r"  <plate>.*?</plate>", ms4, re.S)[0]
pl4 = re.sub(r'key="object_id" value="(\d+)"', lambda m: 'key="object_id" value="%d"' % (int(m.group(1)) + ID), pl4)
def renplate(p, o, n):
    p = re.sub(r'key="plater_id" value="\d+"', f'key="plater_id" value="{n}"', p)
    for s in ("plate_%d.gcode", "plate_%d.png", "plate_no_light_%d.png", "top_%d.png", "pick_%d.png"):
        p = p.replace('value="Metadata/' + s % o + '"', 'value="Metadata/' + s % n + '"')
    return p
newpl = [renplate(pl4, 1, 1), renplate(pl[0], 1, 2), renplate(pl[1], 2, 3)]
head, tail = msg.split("  <plate>", 1)[0], msg.rsplit("</plate>", 1)[1]
asm4 = re.findall(r"    <assemble_item [^>]*/>", ms4)
asm4 = [re.sub(r'object_id="(\d+)"', lambda m: 'object_id="%d"' % (int(m.group(1)) + ID), x) for x in asm4]
if asm4 and "<assemble>" in tail:
    tail = tail.replace("  </assemble>", "\n".join(asm4) + "\n  </assemble>", 1)
msx = head + "".join(obj4) + "\n".join(newpl) + tail

sig = zg.read("Metadata/slice_info.config").decode()
sp = re.findall(r"  <plate>.*?</plate>", sig, re.S)
sp4 = re.findall(r"  <plate>.*?</plate>", z4.read("Metadata/slice_info.config").decode(), re.S)[0]
six_ = sig.split("  <plate>", 1)[0] + "\n".join(re.sub(r'key="index" value="\d+"', f'key="index" value="{n}"', p, count=1)
                                               for n, p in ((1, sp4), (2, sp[0]), (3, sp[1]))) + sig.rsplit("</plate>", 1)[1]
fg, f4 = json.loads(zg.read("Metadata/filament_sequence.json")), json.loads(z4.read("Metadata/filament_sequence.json"))
fseq = {"plate_1": f4["plate_1"], "plate_2": fg["plate_1"], "plate_3": fg["plate_2"]}
proj = json.loads(zg.read("Metadata/project_settings.config"))
p4s = json.loads(z4.read("Metadata/project_settings.config"))
for key in ("wipe_tower_x", "wipe_tower_y"):
    proj[key] = [p4s[key][0], proj[key][0], proj[key][min(1, len(proj[key]) - 1)]]
diff = sorted(k for k in set(proj) | set(p4s) if k not in ("wipe_tower_x", "wipe_tower_y") and proj.get(k) != p4s.get(k))

STEMS = ("plate_%d.gcode", "plate_%d.gcode.md5", "plate_%d.png", "plate_%d_small.png", "plate_no_light_%d.png",
         "top_%d.png", "pick_%d.png", "plate_%d.json")
pm = {}
for z, o, n in ((z4, 1, 1), (zg, 1, 2), (zg, 2, 3)):
    for s in STEMS:
        if "Metadata/" + s % o in z.namelist():
            pm["Metadata/" + s % n] = z.read("Metadata/" + s % o)
rels = zg.read("3D/_rels/3dmodel.model.rels").decode()
rels = rels.replace("</Relationships>", "".join(
    f' <Relationship Target="/{n}" Id="rel-{int(re.search(r"_(\d+)", n).group(1))}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n'
    for n in sorted(objfiles, key=lambda s: int(re.search(r"_(\d+)", s).group(1)))) + "</Relationships>")
mrels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
         + "".join(f' <Relationship Target="/Metadata/plate_{n}.gcode" Id="rel-{n}" Type="http://schemas.bambulab.com/package/2021/gcode"/>\n'
                   for n in (1, 2, 3)) + "</Relationships>")
cut = zg.read("Metadata/cut_information.xml").decode()
cut = cut.replace("</objects>", "".join(f' <object id="{i}">\n  <cut_id id="0" check_sum="1" connectors_cnt="0"/>\n </object>\n'
                                        for i in sorted(idx.values())) + "</objects>")
replace = {"3D/3dmodel.model": tg.encode(), "Metadata/model_settings.config": msx.encode(), "Metadata/slice_info.config": six_.encode(),
           "Metadata/filament_sequence.json": json.dumps(fseq).encode(), "Metadata/project_settings.config": json.dumps(proj, indent=4).encode(),
           "3D/_rels/3dmodel.model.rels": rels.encode(), "Metadata/_rels/model_settings.config.rels": mrels.encode(),
           "Metadata/cut_information.xml": cut.encode()}
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
    for i in zg.infolist():
        if i.filename.startswith("Metadata/") and re.search(r"(plate|top|pick)(_no_light)?_\d", i.filename):
            continue
        zo.writestr(copy.copy(i), replace.get(i.filename, zg.read(i.filename)))
    for n in sorted(objfiles) + sorted(pm):
        zo.writestr(zipfile.ZipInfo(n, (2026, 12, 23, 0, 0, 0)), {**objfiles, **pm}[n], zipfile.ZIP_DEFLATED)

import xml.dom.minidom as X
zr = zipfile.ZipFile(out)
assert zr.testzip() is None
for f in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config", "Metadata/cut_information.xml",
          "3D/_rels/3dmodel.model.rels"):
    X.parseString(zr.read(f))
top = zr.read("3D/3dmodel.model").decode()
ids = [int(i) for i in re.findall(r'<object id="(\d+)"', top)]
for n in [n for n in zr.namelist() if n.startswith("3D/Objects/")]:
    ids += [int(i) for i in re.findall(r'<object id="(\d+)"', zr.read(n).decode())]
uu = re.findall(r'p:UUID="([^"]+)"', top)
assert len(ids) == len(set(ids)) and len(uu) == len(set(uu)), "duplicate object ids or UUIDs"
for p in re.findall(r'p:path="(/3D/Objects/[^"]+)"', top):
    assert p[1:] in zr.namelist(), p
want = {1: H(z4.read("Metadata/plate_1.gcode")), 2: H(zg.read("Metadata/plate_1.gcode")), 3: H(zg.read("Metadata/plate_2.gcode"))}
for k in (1, 2, 3):
    g = zr.read(f"Metadata/plate_{k}.gcode")
    md5 = zr.read(f"Metadata/plate_{k}.gcode.md5").decode().strip().upper()
    print(f"gear plate {k}: sha {H(g)[:12]} {'MATCH' if H(g) == want[k] else 'MISMATCH'}, md5 {'OK' if hashlib.md5(g).hexdigest().upper() == md5 else 'BAD'}")
    assert H(g) == want[k] and hashlib.md5(g).hexdigest().upper() == md5
msz = zr.read("Metadata/model_settings.config").decode()
for k, p in enumerate(re.findall(r"  <plate>.*?</plate>", msz, re.S), 1):
    print(f"gear plate {k} objects: {re.findall(r'key=.object_id. value=.(\d+).', p)}")
print(f"objects {len(re.findall(r'<item objectid=', top))} (gear {NOBJ} + P4 {len(idx)}), unique ids/UUIDs, all component paths present")
print(f"project settings: gear project's; P4 source differs (besides towers) in {diff}")
print(f"wrote {out} ({out.stat().st_size} bytes) sha256 {H(out.read_bytes())}")
