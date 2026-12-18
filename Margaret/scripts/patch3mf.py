"""Give every object in a Bambu Studio CLI-assembled 3MF its real name, an object-level filament and per-object
print settings, then drop the stale G-code so the patched project can be re-sliced.

usage: python3 patch3mf.py in.3mf out.3mf objects.json
objects.json: {"<assemble_index>": {"name": "Fin_cap", "extruder": 2, "settings": {"wall_loops": "3", ...}}, ...}

Why: the assemble list puts the filament on each part (volume) only. Single-part objects (Fin_cap, Ballast_cup)
then keep the object default, filament 1 (white), and show and re-slice white in the GUI. The assemble list's
print_params also land on the part, where object settings such as supports are ignored.
"""
import json, re, sys, zipfile

src, dst, spec = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
zin = zipfile.ZipFile(src)
cfg = zin.read("Metadata/model_settings.config").decode()
done = set()


def fix(m):
    head, idx, rest = m.group(1), m.group(2), m.group(3)
    o = spec[idx]
    meta = ['    <metadata key="name" value="%s"/>' % o["name"],
            '    <metadata key="extruder" value="%d"/>' % o["extruder"]]
    meta += ['    <metadata key="%s" value="%s"/>' % kv for kv in sorted(o.get("settings", {}).items())]
    done.add(idx)
    return head + "\n".join(meta) + rest


cfg = re.sub(r'(<object id="\d+">\n)    <metadata key="name" value="assemble_(\d+)"/>(\n)', fix, cfg)
# rev 29: part-level settings (e.g. a modifier volume's infill), keyed by the part's source STL file name
part_cfg = {f: kv for o in spec.values() for f, kv in o.get("parts", {}).items()}


def fix_part(m):
    kv = part_cfg[m.group(2)]
    done.add("part:" + m.group(2))
    return m.group(1) + "".join('\n      <metadata key="%s" value="%s"/>' % x for x in sorted(kv.items()))


if part_cfg:
    cfg = re.sub(r'(<metadata key="source_file" value="([^"]+)"/>(?:\n      <metadata key="source_(?:object_id|volume_id|offset_[xyz])" value="[^"]*"/>)*)',
                 lambda m: fix_part(m) if m.group(2) in part_cfg else m.group(0), cfg)
    missing_p = set(part_cfg) - {d[5:] for d in done if d.startswith("part:")}
    if missing_p:
        sys.exit("parts not found: %s" % sorted(missing_p))
missing = set(spec) - {d for d in done if not d.startswith("part:")}
if missing:
    sys.exit("objects not found: %s" % sorted(missing))
zout = zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED)
for it in zin.infolist():
    if re.match(r"Metadata/plate_\d+\.gcode(\.md5)?$", it.filename):
        continue
    data = cfg.encode() if it.filename == "Metadata/model_settings.config" else zin.read(it.filename)
    zout.writestr(it, data)
zout.close()
print("PATCHED", len([d for d in done if not d.startswith("part:")]), "objects,", len(part_cfg), "parts ->", dst)
