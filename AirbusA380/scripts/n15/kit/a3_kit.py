"""N10 A3: kit layout + packer. One Bambu sliced file (.gcode.3mf) holding every ready kit plate's G-code byte for byte (no model objects),
adapted from N7 kit21_sliced.py. Base members (content types, rels, project settings, slice_info header) from the repo N9 published
AirbusA380.gcode.3mf (read only). Fails if a source's filament slots differ from the base.
usage: a3_kit.py SPEC.json OUT.gcode.3mf [--fore FORE.gcode.3mf]   -> also writes OUT-totals.json (per plate + kit vs caps, pending slots)"""
import sys, re, json, zipfile, hashlib
from pathlib import Path
PUB = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/AirbusA380.gcode.3mf")
a = sys.argv[1:]; fore = None
if "--fore" in a: i = a.index("--fore"); fore = a[i+1]; del a[i:i+2]
spec = json.load(open(a[0])); out = Path(a[1])
plates, pending = [], []
for p in spec["plates"]:
    if p.get("role") == "FORE" and fore: p = dict(p, src=fore)
    (pending if p.get("pending") or not p.get("src") else plates).append(p)
STEMS = ("plate_%d.gcode", "plate_%d.gcode.md5", "plate_%d.png", "plate_%d_small.png", "plate_no_light_%d.png", "top_%d.png", "pick_%d.png", "plate_%d.json")
pub = zipfile.ZipFile(PUB); base = json.loads(pub.read("Metadata/project_settings.config"))
SLOT = ("filament_colour", "filament_type", "nozzle_diameter")
files, pms, psi, fseq, expect, rows, slotnote = {}, {}, {}, {}, {}, [], []
towers = {"wipe_tower_x": [], "wipe_tower_y": []}
for n, P in enumerate(plates, 1):
    src, o = Path(P["src"]), P["plate"]; z = zipfile.ZipFile(src)
    ms = z.read("Metadata/model_settings.config").decode(); si = z.read("Metadata/slice_info.config").decode()
    seq = json.loads(z.read("Metadata/filament_sequence.json")) if "Metadata/filament_sequence.json" in z.namelist() else {}
    ps_ = json.loads(z.read("Metadata/project_settings.config"))
    for k in SLOT:
        sv, bv = ps_.get(k), base.get(k)
        if isinstance(sv, list) and isinstance(bv, list) and len(sv) < len(bv) and sv == bv[:len(sv)] and k != "nozzle_diameter":
            slotnote.append((P["slot"], k, len(sv), len(bv))); continue    # fewer slots, same prefix: the plate's T-indices all exist in the base
        if sv != bv and not (k == "nozzle_diameter" and set(sv) == set(bv)): raise ValueError(("slot settings differ from base", P["slot"], k, ps_.get(k), base.get(k)))
    pm = re.findall(r"  <plate>.*?</plate>", ms, re.S); ps = re.findall(r"  <plate>.*?</plate>", si, re.S)
    for s in STEMS:
        if "Metadata/" + s % o in z.namelist(): files["Metadata/" + s % n] = z.read("Metadata/" + s % o)
    g = z.read(f"Metadata/plate_{o}.gcode"); expect[n] = hashlib.sha256(g).hexdigest()
    q = re.sub(r"\s*<model_instance>.*?</model_instance>", "", pm[o-1], flags=re.S)
    q = re.sub(r'key="plater_id" value="\d+"', f'key="plater_id" value="{n}"', q)
    q = re.sub(r'key="plater_name" value="[^"]*"', f'key="plater_name" value="{P.get("plater_name", P["slot"])}"', q) if "plater_name" in q else q
    for s in ("plate_%d.gcode", "plate_%d.png", "plate_no_light_%d.png", "top_%d.png", "pick_%d.png"):
        q = q.replace('value="Metadata/' + s % o + '"', 'value="Metadata/' + s % n + '"')
    pms[n] = q; psi[n] = re.sub(r'key="index" value="\d+"', f'key="index" value="{n}"', ps[o-1], count=1)
    if f"plate_{o}" in seq: fseq[f"plate_{n}"] = seq[f"plate_{o}"]
    for k in towers: v = ps_[k]; towers[k].append(v[min(o-1, len(v)-1)])
    gs = g.decode(errors="ignore"); tc = len(re.findall(r"^M620 S(\d+)A", gs, re.M))
    t = int(re.search(r'key="prediction" value="(\d+)"', ps[o-1]).group(1)); w = float(re.search(r'key="weight" value="([\d.]+)"', ps[o-1]).group(1))
    rows.append(dict(n=n, slot=P["slot"], title=P["title"], src=str(src), src_plate=o, gcode_sha256=expect[n], time_h=round(t/3600, 3), grams=w, changes=max(tc-1, 0)))
model = pub.read("3D/3dmodel.model").decode(); assert "<object" not in model and "<item" not in model
N = len(plates); proj = dict(base, **towers)
si_head = re.search(r"^.*?</header>\n", pub.read("Metadata/slice_info.config").decode(), re.S).group(0)
msx = '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n' + "\n".join(pms[n] for n in range(1, N+1)) + "\n</config>\n"
six = si_head + "\n".join(psi[n] for n in range(1, N+1)) + "\n</config>\n"
rels = ('<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
        + "".join(f' <Relationship Target="/Metadata/plate_{n}.gcode" Id="rel-{n}" Type="http://schemas.bambulab.com/package/2021/gcode"/>\n' for n in range(1, N+1)) + "</Relationships>")
class Zip(zipfile.ZipFile):
    def writestr(self, name, data, *x, **k): super().writestr(zipfile.ZipInfo(name, (2026, 12, 23, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)
with Zip(out, "w", zipfile.ZIP_DEFLATED) as zo:
    zo.writestr("[Content_Types].xml", pub.read("[Content_Types].xml")); zo.writestr("_rels/.rels", pub.read("_rels/.rels")); zo.writestr("3D/3dmodel.model", model)
    for k in sorted(files): zo.writestr(k, files[k])
    zo.writestr("Metadata/project_settings.config", json.dumps(proj, indent=4)); zo.writestr("Metadata/model_settings.config", msx)
    zo.writestr("Metadata/_rels/model_settings.config.rels", rels); zo.writestr("Metadata/slice_info.config", six)
    zo.writestr("Metadata/filament_sequence.json", json.dumps(fseq))
import xml.dom.minidom as X
zr = zipfile.ZipFile(out)
for r in rows:
    n = r["n"]; g = zr.read(f"Metadata/plate_{n}.gcode"); ok = hashlib.sha256(g).hexdigest() == expect[n]
    md5ok = hashlib.md5(g).hexdigest().upper() == zr.read(f"Metadata/plate_{n}.gcode.md5").decode().strip().upper()
    print(f"plate {n} {r['slot']:6s} <- {Path(r['src']).parent.name}/{Path(r['src']).name} p{r['src_plate']}: sha {'MATCH' if ok else 'MISMATCH'} {expect[n][:12]} md5 {'OK' if md5ok else 'BAD'} "
          f"{r['time_h']:.3f} h {r['grams']:.2f} g {r['changes']} ch"); assert ok and md5ok
if slotnote: print("slot prefix (source has fewer AMS slots, same order/colours):", sorted(set(slotnote)))
for f in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config", "Metadata/_rels/model_settings.config.rels"): X.parseString(zr.read(f))
assert zr.testzip() is None
NOC = {p["slot"] for p in plates if p.get("cost") is False}   # packed but outside the cap totals (control coupon plates), reported apart
xr = [r for r in rows if r["slot"] in NOC]; rows_c = [r for r in rows if r["slot"] not in NOC]
if xr: print("packed, not in cap totals:", [(r["slot"], round(r["time_h"], 3), round(r["grams"], 2), r["changes"]) for r in xr])
c = spec["caps"]; T = dict(time_h=round(sum(r["time_h"] for r in rows_c), 3), grams=round(sum(r["grams"] for r in rows_c), 2), changes=sum(r["changes"] for r in rows_c))
left = dict(time_h=round(c["time_h"]-T["time_h"], 3), grams=round(c["grams"]-T["grams"], 2), changes=c["changes"]-T["changes"])
print(f"KIT (ready plates {N}, costed {len(rows_c)}): {T['time_h']:.2f} h / {T['grams']:.2f} g / {T['changes']} changes vs caps {c['time_h']} h / {c['grams']} g / {c['changes']}; "
      f"left for pending {[p['slot'] for p in pending]}: {left['time_h']:.2f} h / {left['grams']:.2f} g / {left['changes']} changes")
json.dump(dict(out=str(out), out_sha256=hashlib.sha256(out.read_bytes()).hexdigest(), base=str(PUB), base_sha256=hashlib.sha256(PUB.read_bytes()).hexdigest(),
               plates=rows, pending=pending, totals=T, caps=c, left_for_pending=left), open(str(out).replace(".gcode.3mf", "-totals.json"), "w"), indent=1)
