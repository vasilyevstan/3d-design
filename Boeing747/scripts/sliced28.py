"""C28: one object-less Bambu sliced file (.gcode.3mf) for all four plates, byte for byte.
usage: sliced28.py C27_ALL_PLATES.gcode.3mf P4.gcode.3mf OUT.gcode.3mf [--flip-control]
Plates 1-3: taken unchanged from the published C27 all-plates file (0134ba8; C28 scope: P1-P3 frozen). Plate 4: the C28 P4
gear plate (proof = kit). Gate: plate 1-3 G-code SHA-256 equal to C27's and plate 4 equal to the P4 proof file's; control:
one flipped byte in plate 2 must FAIL.
(C27 sliced27.py text follows.)
Plates 1-3: airframe, wings/powerplants, stand (kit project, sliced by slice.py). Plate 4: the gear units and socket gauge,
taken from the published C27 proof plate (D-3 route 4; G-code unchanged). Bambu Studio restores plate G-code only from a
3MF without model objects (see C25-moving-gear/scripts/sliced25.py at commit 31262d2), so this file carries no objects."""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

kit, gear, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
SRC = [(kit, {1: 1, 2: 2, 3: 3}), (gear, {1: 4})]
FLIP = "--flip-control" in sys.argv[4:]
zs = [zipfile.ZipFile(f) for f, _ in SRC]
STEMS = ("plate_%d.gcode", "plate_%d.gcode.md5", "plate_%d.png", "plate_%d_small.png", "plate_no_light_%d.png",
         "top_%d.png", "pick_%d.png", "plate_%d.json")
files, plates_ms, plates_si, fseq, expect = {}, {}, {}, {}, {}
for (fname, newp), z in zip(SRC, zs):
    names = set(z.namelist())
    ms = z.read("Metadata/model_settings.config").decode()
    si = z.read("Metadata/slice_info.config").decode()
    seq = json.loads(z.read("Metadata/filament_sequence.json"))
    pm = re.findall(r"  <plate>.*?</plate>", ms, re.S)
    ps = re.findall(r"  <plate>.*?</plate>", si, re.S)
    assert len(pm) == len(ps) >= len(newp), (fname, len(pm), len(ps))
    for o, n in newp.items():
        k = o - 1
        for s in STEMS:
            if "Metadata/" + s % o in names:
                files["Metadata/" + s % n] = z.read("Metadata/" + s % o)
        expect[n] = hashlib.sha256(z.read(f"Metadata/plate_{o}.gcode")).hexdigest()
        if FLIP and n == 2:                       # control: one flipped byte in plate 2 (md5 rewritten so only the SHA gate can catch it)
            b_ = bytearray(files["Metadata/plate_2.gcode"])
            b_[len(b_) // 2] ^= 1
            files["Metadata/plate_2.gcode"] = bytes(b_)
            files["Metadata/plate_2.gcode.md5"] = hashlib.md5(bytes(b_)).hexdigest().upper().encode()
        p = re.sub(r"\s*<model_instance>.*?</model_instance>", "", pm[k], flags=re.S)
        p = re.sub(r'key="plater_id" value="\d+"', f'key="plater_id" value="{n}"', p)
        for s in ("plate_%d.gcode", "plate_%d.png", "plate_no_light_%d.png", "top_%d.png", "pick_%d.png", "plate_%d_small.png"):
            p = p.replace('value="Metadata/' + s % o + '"', 'value="Metadata/' + s % n + '"')
        plates_ms[n] = p
        plates_si[n] = re.sub(r'key="index" value="\d+"', f'key="index" value="{n}"', ps[k], count=1)
        fseq[f"plate_{n}"] = seq[f"plate_{o}"]

z0 = zs[0]
m0 = z0.read("3D/3dmodel.model").decode()
build_open = re.search(r"<build[^>]*>", m0).group(0)
model = m0.split("<resources>")[0] + "<resources>\n </resources>\n " + build_open + "\n </build>\n</model>\n"
proj = json.loads(z0.read("Metadata/project_settings.config"))
g_proj = json.loads(zs[1].read("Metadata/project_settings.config"))
for k in ("wipe_tower_x", "wipe_tower_y"):
    proj[k] = proj[k][:3] + [g_proj[k][0]]
si_head = re.search(r"^.*?</header>\n", z0.read("Metadata/slice_info.config").decode(), re.S).group(0)
N = sorted(plates_ms)
msx = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(plates_ms[n] for n in N) + "\n</config>\n"
six = si_head + "\n".join(plates_si[n] for n in N) + "\n</config>\n"
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "".join(f' <Relationship Target="/Metadata/plate_{n}.gcode" Id="rel-{n}" Type="http://schemas.bambulab.com/package/2021/gcode"/>\n'
                  for n in N) + "</Relationships>")


class Zip(zipfile.ZipFile):                       # fixed timestamps: the same inputs give the same file bytes
    def writestr(self, name, data, *a, **k):
        super().writestr(zipfile.ZipInfo(name, (2026, 12, 19, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)


with Zip(out, "w", zipfile.ZIP_DEFLATED) as zo:
    zo.writestr("[Content_Types].xml", z0.read("[Content_Types].xml"))
    zo.writestr("_rels/.rels", z0.read("_rels/.rels"))
    zo.writestr("3D/3dmodel.model", model)
    for k in sorted(files):
        zo.writestr(k, files[k])
    zo.writestr("Metadata/project_settings.config", json.dumps(proj, indent=4))
    zo.writestr("Metadata/model_settings.config", msx)
    zo.writestr("Metadata/_rels/model_settings.config.rels", rels)
    zo.writestr("Metadata/slice_info.config", six)
    zo.writestr("Metadata/filament_sequence.json", json.dumps(fseq))

zr = zipfile.ZipFile(out)
assert not re.search(r"<object ", zr.read("3D/3dmodel.model").decode()), "objects left in the model"
bad = 0
for n in N:
    g = zr.read(f"Metadata/plate_{n}.gcode")
    sha = hashlib.sha256(g).hexdigest()
    md5 = hashlib.md5(g).hexdigest().upper()
    k_ = f"Metadata/plate_{n}.gcode.md5"
    stored = zr.read(k_).decode().strip().upper() if k_ in zr.namelist() else md5
    t = re.search(rb"total estimated time: ([^\n]+)", g)
    w = re.search(rb"total filament weight \[g\] : ([^\n]+)", g)
    name = re.search(r'plater_name" value="([^"]*)"', plates_ms[n])
    ok = sha == expect[n] and md5 == stored
    bad += not ok
    print(f"plate {n} '{name.group(1) if name else ''}': sha {'MATCH' if sha == expect[n] else 'MISMATCH'} {sha[:12]}, "
          f"md5 {'OK' if md5 == stored else 'BAD'}, time {t.group(1).decode() if t else '?'}, filament g {w.group(1).decode() if w else '?'}")
print("SLICED28", out, hashlib.sha256(out.read_bytes()).hexdigest())
sys.exit(1 if bad else 0)
