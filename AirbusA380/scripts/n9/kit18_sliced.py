"""N7 kit-18: one Bambu sliced file (.gcode.3mf) holding every kit plate's gated G-code byte for byte, no model objects.
usage: kit18_sliced.py OUT.gcode.3mf [--p1 P1_SLICED.3mf] [--six]
Adapted from n5_sliced.py (N6 k16): plates come from per-plate sources (kit18_spec.plates) instead of two projects.
Base members (content types, rels, empty 3dmodel, project settings, slice_info header) come from the published
c50f00ab file; per plate the wipe-tower entry comes from its source. Fails if a source's filament slots differ."""
import sys, re, json, zipfile, hashlib
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
import kit18_spec as K

p1, six, rest = K.args(sys.argv[1:])
out = Path(rest[0])
SPEC = K.plates(p1, six)
N = len(SPEC)
STEMS = ("plate_%d.gcode", "plate_%d.gcode.md5", "plate_%d.png", "plate_%d_small.png", "plate_no_light_%d.png",
         "top_%d.png", "pick_%d.png", "plate_%d.json")
pub = zipfile.ZipFile(K.PUB)
assert hashlib.sha256(K.PUB.read_bytes()).hexdigest() == K.PUB_SHA, "published file is not c50f00ab"
base = json.loads(pub.read("Metadata/project_settings.config"))
SLOTKEYS = ("filament_colour", "filament_type", "nozzle_diameter")
files, plates_ms, plates_si, fseq, expect, towers = {}, {}, {}, {}, {}, {"wipe_tower_x": [], "wipe_tower_y": []}
for n in range(1, N+1):
    src, o, title = SPEC[n]
    z = zipfile.ZipFile(src)
    ms = z.read("Metadata/model_settings.config").decode()
    si = z.read("Metadata/slice_info.config").decode()
    seq = json.loads(z.read("Metadata/filament_sequence.json")) if "Metadata/filament_sequence.json" in z.namelist() else {}
    ps_ = json.loads(z.read("Metadata/project_settings.config"))
    for k in SLOTKEYS:
        if ps_.get(k) != base.get(k):
            raise ValueError(("slot settings differ from published", n, src, k, ps_.get(k), base.get(k)))
    pm = re.findall(r"  <plate>.*?</plate>", ms, re.S)
    ps = re.findall(r"  <plate>.*?</plate>", si, re.S)
    assert len(pm) >= o and len(ps) >= o, (src, len(pm), len(ps))
    for s in STEMS:
        if "Metadata/" + s % o in z.namelist():
            files["Metadata/" + s % n] = z.read("Metadata/" + s % o)
    expect[n] = hashlib.sha256(z.read(f"Metadata/plate_{o}.gcode")).hexdigest()
    p = re.sub(r"\s*<model_instance>.*?</model_instance>", "", pm[o-1], flags=re.S)
    p = re.sub(r'key="plater_id" value="\d+"', f'key="plater_id" value="{n}"', p)
    p = re.sub(r'key="plater_name" value="[^"]*"', f'key="plater_name" value="{title}"', p)
    for s in ("plate_%d.gcode", "plate_%d.png", "plate_no_light_%d.png", "top_%d.png", "pick_%d.png"):
        p = p.replace('value="Metadata/' + s % o + '"', 'value="Metadata/' + s % n + '"')
    plates_ms[n] = p
    plates_si[n] = re.sub(r'key="index" value="\d+"', f'key="index" value="{n}"', ps[o-1], count=1)
    if f"plate_{o}" in seq:
        fseq[f"plate_{n}"] = seq[f"plate_{o}"]
    for key in towers:
        v = ps_[key]
        towers[key].append(v[min(o-1, len(v)-1)])

model = pub.read("3D/3dmodel.model").decode()
assert "<object" not in model and "<item" not in model
proj = dict(base, **towers)
si_head = re.search(r"^.*?</header>\n", pub.read("Metadata/slice_info.config").decode(), re.S).group(0)
msx = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(plates_ms[n] for n in range(1, N+1)) + "\n</config>\n"
six_ = si_head + "\n".join(plates_si[n] for n in range(1, N+1)) + "\n</config>\n"
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "".join(f' <Relationship Target="/Metadata/plate_{n}.gcode" Id="rel-{n}" Type="http://schemas.bambulab.com/package/2021/gcode"/>\n'
                  for n in range(1, N+1)) + "</Relationships>")


class Zip(zipfile.ZipFile):                       # fixed timestamps: the same inputs give the same file bytes
    def writestr(self, name, data, *a, **k):
        super().writestr(zipfile.ZipInfo(name, (2026, 12, 23, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)


with Zip(out, "w", zipfile.ZIP_DEFLATED) as zo:
    zo.writestr("[Content_Types].xml", pub.read("[Content_Types].xml"))
    zo.writestr("_rels/.rels", pub.read("_rels/.rels"))
    zo.writestr("3D/3dmodel.model", model)
    for k in sorted(files):
        zo.writestr(k, files[k])
    zo.writestr("Metadata/project_settings.config", json.dumps(proj, indent=4))
    zo.writestr("Metadata/model_settings.config", msx)
    zo.writestr("Metadata/_rels/model_settings.config.rels", rels)
    zo.writestr("Metadata/slice_info.config", six_)
    zo.writestr("Metadata/filament_sequence.json", json.dumps(fseq))

import xml.dom.minidom as X
zr = zipfile.ZipFile(out)
for n in range(1, N+1):
    g = zr.read(f"Metadata/plate_{n}.gcode")
    sha = hashlib.sha256(g).hexdigest(); md5 = hashlib.md5(g).hexdigest().upper()
    stored = zr.read(f"Metadata/plate_{n}.gcode.md5").decode().strip().upper()
    t = re.search(rb"total estimated time: ([^\n]+)", g).group(1).decode()
    w = re.search(rb"total filament weight \[g\] : ([^\n]+)", g).group(1).decode()
    print(f"plate {n} '{SPEC[n][2]}' <- {SPEC[n][0].name} plate {SPEC[n][1]}: sha {'MATCH' if sha == expect[n] else 'MISMATCH'} "
          f"{sha[:12]}, md5 {'OK' if md5 == stored else 'BAD'}, time {t}, filament g {w}")
    assert sha == expect[n] and md5 == stored
for f in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config",
          "Metadata/_rels/model_settings.config.rels", "_rels/.rels", "[Content_Types].xml"):
    X.parseString(zr.read(f))
json.loads(zr.read("Metadata/project_settings.config")); json.loads(zr.read("Metadata/filament_sequence.json"))
assert "<object" not in zr.read("3D/3dmodel.model").decode()
assert zr.testzip() is None
print(f"wrote {out} ({out.stat().st_size} bytes, {N} plates, P1 = {p1 or "published N6 P1"}), xml/json parse OK, no model objects, zip CRC OK")
