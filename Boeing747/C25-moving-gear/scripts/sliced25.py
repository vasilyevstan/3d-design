"""Build one Bambu sliced file (.gcode.3mf) holding the accepted C25 kit G-code for all five plates, byte for byte.
usage: sliced25.py KITDIR OUT.gcode.3mf
Bambu Studio restores plate G-code only from a 3MF without model objects (Plater.cpp: `if (model.objects.empty())
partplate_list.load_gcode_files()`); a project with objects is re-sliced on open. This file therefore carries no
objects: plates 1-3 airframe and stand, plate 4 legs, plate 5 trucks, each with its accepted G-code."""
import sys, re, json, zipfile, hashlib
from pathlib import Path

kit, out = Path(sys.argv[1]), Path(sys.argv[2])
SRC = [("C25-P1-P3-airframe-stand.3mf", [1, 2, 3]), ("C25-P4-legs.3mf", [4]), ("C25-P5-trucks.3mf", [5])]
zs = [zipfile.ZipFile(kit / f) for f, _ in SRC]
STEMS = ("plate_%d.gcode", "plate_%d.gcode.md5", "plate_%d.png", "plate_%d_small.png", "plate_no_light_%d.png",
         "top_%d.png", "pick_%d.png", "plate_%d.json")
files, plates_ms, plates_si, fseq, expect = {}, {}, {}, {}, {}
for (fname, newp), z in zip(SRC, zs):
    ms = z.read("Metadata/model_settings.config").decode()
    si = z.read("Metadata/slice_info.config").decode()
    seq = json.loads(z.read("Metadata/filament_sequence.json"))
    pm = re.findall(r"  <plate>.*?</plate>", ms, re.S)
    ps = re.findall(r"  <plate>.*?</plate>", si, re.S)
    assert len(pm) == len(ps) == len(newp), fname
    for k, n in enumerate(newp):
        o = k + 1
        for s in STEMS:
            files["Metadata/" + s % n] = z.read("Metadata/" + s % o)
        expect[n] = hashlib.sha256(z.read(f"Metadata/plate_{o}.gcode")).hexdigest()
        p = re.sub(r"\s*<model_instance>.*?</model_instance>", "", pm[k], flags=re.S)
        p = re.sub(r'key="plater_id" value="\d+"', f'key="plater_id" value="{n}"', p)
        for s in ("plate_%d.gcode", "plate_%d.png", "plate_no_light_%d.png", "top_%d.png", "pick_%d.png"):
            p = p.replace('value="Metadata/' + s % o + '"', 'value="Metadata/' + s % n + '"')
        plates_ms[n] = p
        plates_si[n] = re.sub(r'key="index" value="\d+"', f'key="index" value="{n}"', ps[k], count=1)
        fseq[f"plate_{n}"] = seq[f"plate_{o}"]

# --thumb N big.png small.png: replace a plate's display thumbnails (the accepted P5 ones are fully transparent)
if "--thumb" in sys.argv:
    i = sys.argv.index("--thumb"); n, big, small = int(sys.argv[i + 1]), Path(sys.argv[i + 2]), Path(sys.argv[i + 3])
    files[f"Metadata/plate_{n}.png"] = files[f"Metadata/plate_no_light_{n}.png"] = big.read_bytes()
    files[f"Metadata/plate_{n}_small.png"] = small.read_bytes()

z0 = zs[0]
m0 = z0.read("3D/3dmodel.model").decode()
build_open = re.search(r"<build[^>]*>", m0).group(0)
model = m0.split("<resources>")[0] + "<resources>\n </resources>\n " + build_open + "\n </build>\n</model>\n"
proj = json.loads(z0.read("Metadata/project_settings.config"))
for k, src in (("wipe_tower_x", 0), ("wipe_tower_y", 0)):
    proj[k] = proj[k][:3] + [json.loads(zs[1].read("Metadata/project_settings.config"))[k][0],
                             json.loads(zs[2].read("Metadata/project_settings.config"))[k][0]]
si_head = re.search(r"^.*?</header>\n", z0.read("Metadata/slice_info.config").decode(), re.S).group(0)
msx = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(plates_ms[n] for n in range(1, 6)) + "\n</config>\n"
six = si_head + "\n".join(plates_si[n] for n in range(1, 6)) + "\n</config>\n"
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "".join(f' <Relationship Target="/Metadata/plate_{n}.gcode" Id="rel-{n}" Type="http://schemas.bambulab.com/package/2021/gcode"/>\n'
                  for n in range(1, 6)) + "</Relationships>")
class Zip(zipfile.ZipFile):                       # fixed timestamps: the same inputs give the same file bytes
    def writestr(self, name, data, *a, **k):
        super().writestr(zipfile.ZipInfo(name, (2026, 12, 18, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
with Zip(out, "w", zipfile.ZIP_DEFLATED) as zo:
    zo.writestr("[Content_Types].xml", z0.read("[Content_Types].xml"))
    zo.writestr("_rels/.rels", z0.read("_rels/.rels"))
    zo.writestr("3D/3dmodel.model", model)
    for k in sorted(files): zo.writestr(k, files[k])
    zo.writestr("Metadata/project_settings.config", json.dumps(proj, indent=4))
    zo.writestr("Metadata/model_settings.config", msx)
    zo.writestr("Metadata/_rels/model_settings.config.rels", rels)
    zo.writestr("Metadata/slice_info.config", six)
    zo.writestr("Metadata/filament_sequence.json", json.dumps(fseq))

# verification of the written file
import xml.dom.minidom as X
zr = zipfile.ZipFile(out)
for n in range(1, 6):
    g = zr.read(f"Metadata/plate_{n}.gcode")
    sha = hashlib.sha256(g).hexdigest(); md5 = hashlib.md5(g).hexdigest().upper()
    stored = zr.read(f"Metadata/plate_{n}.gcode.md5").decode().strip().upper()
    t = re.search(rb"total estimated time: ([^\n]+)", g).group(1).decode()
    w = re.search(rb"total filament weight \[g\] : ([^\n]+)", g).group(1).decode()
    name = re.search(r'plater_name" value="([^"]+)"', plates_ms[n]).group(1)
    print(f"plate {n} '{name}': sha {'MATCH' if sha == expect[n] else 'MISMATCH'} {sha[:12]}, md5 {'OK' if md5 == stored else 'BAD'}, "
          f"time {t}, filament g {w}")
for f in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config",
          "Metadata/_rels/model_settings.config.rels", "_rels/.rels", "[Content_Types].xml"):
    X.parseString(zr.read(f))
json.loads(zr.read("Metadata/project_settings.config")); json.loads(zr.read("Metadata/filament_sequence.json"))
assert "<object" not in zr.read("3D/3dmodel.model").decode()
assert zr.testzip() is None
print(f"wrote {out} ({out.stat().st_size} bytes), xml/json parse OK, no model objects, zip CRC OK")
