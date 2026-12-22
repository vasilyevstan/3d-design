"""Build one Bambu sliced file (.gcode.3mf) holding the gated A380 plate G-code for all seven plates, byte for byte.
usage: c3_sliced.py AIRFRAME.3mf GEAR.3mf OUT.gcode.3mf
Bambu Studio restores plate G-code only from a 3MF without model objects (Plater.cpp: `if (model.objects.empty())
partplate_list.load_gcode_files()`); a project with objects is re-sliced on open, and the body plate does not always
re-slice identically. This file carries no objects. Plates in print order: P1 body, P2 flying surfaces, P3 powerplants
(airframe project plates 1-3), P4 white gear, P5 gear legs (gear project plates 1-2), P6 rotors, P7 stand (airframe
project plates 4-5). Adapted from Boeing747/C25-moving-gear/scripts/sliced25.py."""
import sys, re, json, zipfile, hashlib
from pathlib import Path

air, gear, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
SRC = [(air, [1, 2, 3, 6]), (gear, [4, 5])]   # N5 kit-12: 6 plates (no rotors plate)
N = 6
zs = [zipfile.ZipFile(f) for f, _ in SRC]
STEMS = ("plate_%d.gcode", "plate_%d.gcode.md5", "plate_%d.png", "plate_%d_small.png", "plate_no_light_%d.png",
         "top_%d.png", "pick_%d.png", "plate_%d.json")
files, plates_ms, plates_si, fseq, expect, origin = {}, {}, {}, {}, {}, {}
for (fname, newp), z in zip(SRC, zs):
    ms = z.read("Metadata/model_settings.config").decode()
    si = z.read("Metadata/slice_info.config").decode()
    seq = json.loads(z.read("Metadata/filament_sequence.json"))
    pm = re.findall(r"  <plate>.*?</plate>", ms, re.S)
    ps = re.findall(r"  <plate>.*?</plate>", si, re.S)
    assert len(pm) == len(ps) == len(newp), fname
    for k, n in enumerate(newp):
        o = k + 1
        origin[n] = (z, o)
        for s in STEMS:
            if "Metadata/" + s % o in z.namelist():
                files["Metadata/" + s % n] = z.read("Metadata/" + s % o)
        expect[n] = hashlib.sha256(z.read(f"Metadata/plate_{o}.gcode")).hexdigest()
        p = re.sub(r"\s*<model_instance>.*?</model_instance>", "", pm[k], flags=re.S)
        p = re.sub(r'key="plater_id" value="\d+"', f'key="plater_id" value="{n}"', p)
        for s in ("plate_%d.gcode", "plate_%d.png", "plate_no_light_%d.png", "top_%d.png", "pick_%d.png"):
            p = p.replace('value="Metadata/' + s % o + '"', 'value="Metadata/' + s % n + '"')
        plates_ms[n] = p
        plates_si[n] = re.sub(r'key="index" value="\d+"', f'key="index" value="{n}"', ps[k], count=1)
        fseq[f"plate_{n}"] = seq[f"plate_{o}"]

z0 = zs[0]
m0 = z0.read("3D/3dmodel.model").decode()
build_open = re.search(r"<build[^>]*>", m0).group(0)
model = m0.split("<resources>")[0] + "<resources>\n </resources>\n " + build_open + "\n </build>\n</model>\n"
proj = json.loads(z0.read("Metadata/project_settings.config"))
projs = [json.loads(z.read("Metadata/project_settings.config")) for z in zs]
for key in ("wipe_tower_x", "wipe_tower_y"):          # Bambu omits trailing plates without a tower: use the last entry
    proj[key] = [(lambda v, i: v[min(i, len(v) - 1)])(projs[zs.index(origin[n][0])][key], origin[n][1] - 1)
                 for n in range(1, N + 1)]
si_head = re.search(r"^.*?</header>\n", z0.read("Metadata/slice_info.config").decode(), re.S).group(0)
msx = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(plates_ms[n] for n in range(1, N + 1)) + "\n</config>\n"
six = si_head + "\n".join(plates_si[n] for n in range(1, N + 1)) + "\n</config>\n"
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "".join(f' <Relationship Target="/Metadata/plate_{n}.gcode" Id="rel-{n}" Type="http://schemas.bambulab.com/package/2021/gcode"/>\n'
                  for n in range(1, N + 1)) + "</Relationships>")
class Zip(zipfile.ZipFile):                       # fixed timestamps: the same inputs give the same file bytes
    def writestr(self, name, data, *a, **k):
        super().writestr(zipfile.ZipInfo(name, (2026, 12, 20, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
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
for n in range(1, N + 1):
    g = zr.read(f"Metadata/plate_{n}.gcode")
    sha = hashlib.sha256(g).hexdigest(); md5 = hashlib.md5(g).hexdigest().upper()
    stored = zr.read(f"Metadata/plate_{n}.gcode.md5").decode().strip().upper()
    t = re.search(rb"total estimated time: ([^\n]+)", g).group(1).decode()
    w = re.search(rb"total filament weight \[g\] : ([^\n]+)", g).group(1).decode()
    name = re.search(r'plater_name" value="([^"]*)"', plates_ms[n])
    print(f"plate {n} '{name.group(1) if name else ''}': sha {'MATCH' if sha == expect[n] else 'MISMATCH'} {sha[:12]}, "
          f"md5 {'OK' if md5 == stored else 'BAD'}, time {t}, filament g {w}")
    assert sha == expect[n] and md5 == stored
for f in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config",
          "Metadata/_rels/model_settings.config.rels", "_rels/.rels", "[Content_Types].xml"):
    X.parseString(zr.read(f))
json.loads(zr.read("Metadata/project_settings.config")); json.loads(zr.read("Metadata/filament_sequence.json"))
assert "<object" not in zr.read("3D/3dmodel.model").decode()
assert zr.testzip() is None
print(f"wrote {out} ({out.stat().st_size} bytes), xml/json parse OK, no model objects, zip CRC OK")
