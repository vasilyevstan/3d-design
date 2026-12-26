"""kit-b15 chain v2 (final challenger item 1): the PACKED print-only kit is re-read member by member.
Section A  K-RECIPE (source side): per plate, the source 3MF's object/part override digest (model_settings <object> records)
           and the source plate gcode sha == the gated release sha. The source carries the editable recipe.
Section B  K-PACK (pack only): per kit plate k, re-derived independently from the source plate and compared with the PACKED
           members: model_settings <plate> record (plater_id, plater_name, filament_map_mode, filament_maps,
           filament_volume_maps, file refs, every key), slice_info <plate> record (index, every metadata key incl.
           filament_maps / limit_filament_maps, the <object> list, every <filament> record attribute, <nozzle>,
           layer_filament_lists), plate_k.json, plate_k.gcode.md5 (== md5 of the packed gcode), thumbnails,
           filament_sequence plate_k; plate order 1..N, no extra plate records, rels targets.
           Each per-plate record is digested and compared with the frozen release record (--freeze writes it once).
Section C  K-PLATE: packed gcode sha == source == gated release sha, kit-level release digest list.
The print-only archive carries NO editable object overrides (model_settings has 0 <object> records): asserted, and
any <object> record appearing in the pack FAILS.
Controls (must FAIL), all on an in-memory copy of the PACKED metadata with every source and every gcode byte frozen:
  (c1) P1F packed model_settings filament_maps 1 1 1 1 -> 4 4 4 4 (the challenger's mutation);
  (c2) P1A packed slice_info filament_maps -> 4 4 4 4; (c3) P2 packed slice_info <object> record removed;
  (c4) P3 packed <filament> used_g +1; (c5) STAND source pointed at superseded b10/s2 (stale slice);
  (c6) an <object> override record injected into the packed model_settings.
usage: kit_chain.py SPEC.json KIT.gcode.3mf GATED.json PACKREC.json [--freeze]"""
import sys, json, zipfile, hashlib, re, copy
import xml.etree.ElementTree as ET
from pathlib import Path
AIR = Path(__file__).resolve().parents[1]
A = [x for x in sys.argv[1:] if not x.startswith("--")]; FREEZE = "--freeze" in sys.argv
SPEC, KIT, GATED, RECF = json.load(open(A[0])), A[1], json.load(open(A[2])), Path(A[3])
sha = lambda b: hashlib.sha256(b if isinstance(b, bytes) else b.encode()).hexdigest()
IDENT = {"extruder", "identify_id", "instance_id", "locked", "matrix", "name", "object_id", "pick_file", "plater_id", "plater_name",
         "source_file", "source_object_id", "source_offset_x", "source_offset_y", "source_offset_z", "source_volume_id",
         "thumbnail_file", "thumbnail_no_light_file", "top_file", "gcode_file", "filament_map_mode", "filament_maps",
         "filament_volume_maps", "index"}
STEMS = ("plate_%d.json", "plate_%d.png", "plate_%d_small.png", "pick_%d.png", "top_%d.png", "plate_no_light_%d.png")


class Pack:
    """read-only view of the packed kit with optional in-memory member overrides (controls)."""
    def __init__(s, path, over=None): s.z = zipfile.ZipFile(path); s.over = over or {}
    def read(s, n): return s.over[n] if n in s.over else s.z.read(n)
    def names(s): return set(s.z.namelist()) | set(s.over)


def src_path(p):
    q = Path(p["src"]); return q if q.is_absolute() else AIR / q


def canon(el):
    """canonical nested tuple of an XML element: tag, sorted attrs, children in document order."""
    return [el.tag, sorted(el.attrib.items()), [canon(c) for c in el]]


def plates_of(xml_txt):
    return ET.fromstring(xml_txt).findall("./plate")


def md(pl):
    return {m.get("key"): m.get("value") for m in pl.findall("./metadata")}


def overrides(ms_txt):
    out = []
    for ob in ET.fromstring(ms_txt).findall("./object"):
        on = md(ob).get("name", "")
        for k, v in md(ob).items():
            if k not in IDENT: out.append((on, "", k, v))
        for pt in ob.findall("./part"):
            pm = md(pt)
            for k, v in pm.items():
                if k not in IDENT: out.append((on, pm.get("name", "") + "[%s]" % pt.get("subtype", ""), k, v))
    return sorted(tuple("" if x is None else x for x in t) for t in out)


def expected(p, k):
    """re-derive pack plate k from its source plate (independent of the packer code)."""
    z = zipfile.ZipFile(src_path(p)); o = p["plate"]
    ms = [x for x in plates_of(z.read("Metadata/model_settings.config")) if md(x).get("plater_id") == str(o)][0]
    ms = copy.deepcopy(ms)
    for c in list(ms):
        if c.tag == "model_instance": ms.remove(c)
    for m in ms.findall("./metadata"):
        key, v = m.get("key"), m.get("value")
        if key == "plater_id": m.set("value", str(k))
        elif key == "plater_name": m.set("value", p["slot"])
        elif v and v.startswith("Metadata/") and ("_%d." % o) in v: m.set("value", v.replace("_%d." % o, "_%d." % k))
    si = copy.deepcopy([x for x in plates_of(z.read("Metadata/slice_info.config")) if md(x).get("index") == str(o)][0])
    for m in si.findall("./metadata"):
        if m.get("key") == "index": m.set("value", str(k))
    files = {s % k: z.read("Metadata/" + s % o) for s in STEMS if "Metadata/" + s % o in z.namelist()}
    seq = json.loads(z.read("Metadata/filament_sequence.json")).get("plate_%d" % o) if "Metadata/filament_sequence.json" in z.namelist() else None
    g = z.read("Metadata/plate_%d.gcode" % o)
    return dict(ms=canon(ms), si=canon(si), files={n: sha(b) for n, b in files.items()}, seq=seq, gsha=sha(g),
                recipe=overrides(z.read("Metadata/model_settings.config").decode()))


def chain(spec, kit, over=None, quiet=True):
    P = Pack(kit, over); bad, rows = [], []
    MS = ET.fromstring(P.read("Metadata/model_settings.config")); SI = ET.fromstring(P.read("Metadata/slice_info.config"))
    N = len([p for p in spec["plates"] if not p.get("pending")])
    nobj = len(MS.findall("./object"))
    if nobj: bad.append(("KIT", "K-PACK print-only archive carries %d editable <object> records" % nobj))
    pid = [md(x).get("plater_id") for x in MS.findall("./plate")]; six = [md(x).get("index") for x in SI.findall("./plate")]
    if pid != [str(i) for i in range(1, N+1)] or six != pid: bad.append(("KIT", "K-PACK plate order/index %s %s" % (pid, six)))
    rels = P.read("Metadata/_rels/model_settings.config.rels").decode()
    if sorted(re.findall(r'Target="/Metadata/plate_(\d+)\.gcode"', rels), key=int) != [str(i) for i in range(1, N+1)]: bad.append(("KIT", "K-PACK rels"))
    fseq = json.loads(P.read("Metadata/filament_sequence.json"))
    for k, p in enumerate(spec["plates"], 1):
        E = expected(p, k); g = P.read("Metadata/plate_%d.gcode" % k); gs = sha(g)
        rel = GATED.get(p["slot"])
        # Section C
        ok_c = gs == E["gsha"] and rel is not None and gs.startswith(rel)
        # Section A (source recipe)
        rdg = sha(json.dumps(E["recipe"]))[:12]; ok_a = GATED.get(p["slot"] + ":recipe") in (None, rdg) and ok_c
        # Section B (pack only)
        pms = [x for x in MS.findall("./plate") if md(x).get("plater_id") == str(k)]
        psi = [x for x in SI.findall("./plate") if md(x).get("index") == str(k)]
        fails = []
        if len(pms) != 1 or canon(pms[0]) != E["ms"]: fails.append("model_settings plate record")
        if len(psi) != 1 or canon(psi[0]) != E["si"]: fails.append("slice_info plate record")
        for n, h in E["files"].items():
            if "Metadata/" + n not in P.names() or sha(P.read("Metadata/" + n)) != h: fails.append(n)
        if P.read("Metadata/plate_%d.gcode.md5" % k).decode().strip().lower() != hashlib.md5(g).hexdigest(): fails.append("gcode.md5")
        if fseq.get("plate_%d" % k) != E["seq"]: fails.append("filament_sequence")
        pk = dict(ms=canon(pms[0]) if pms else None, si=canon(psi[0]) if psi else None,
                  files={n: sha(P.read("Metadata/" + n)) for n in E["files"] if "Metadata/" + n in P.names()},
                  md5=P.read("Metadata/plate_%d.gcode.md5" % k).decode().strip(), seq=fseq.get("plate_%d" % k))
        pdg = sha(json.dumps(pk, sort_keys=True))[:16]
        si_md = md(psi[0]) if psi else {}; ms_md = md(pms[0]) if pms else {}
        rows.append(dict(slot=p["slot"], k=k, gcode=gs[:12], rel=rel, recipe=rdg, nrecipe=len(E["recipe"]), pack=pdg,
                         maps_ms=ms_md.get("filament_maps"), maps_si=si_md.get("filament_maps"), lim=si_md.get("limit_filament_maps"),
                         objs=[o.get("name") for o in psi[0].findall("./object")] if psi else None,
                         fil=[(f.get("id"), f.get("color"), f.get("used_g")) for f in psi[0].findall("./filament")] if psi else None,
                         fails=fails))
        if not ok_c: bad.append((p["slot"], "K-PLATE"))
        if not ok_a: bad.append((p["slot"], "K-RECIPE"))
        if fails: bad.append((p["slot"], "K-PACK " + ",".join(fails)))
    return rows, bad


rows, bad = chain(SPEC, KIT)
rec = {r["slot"]: r["pack"] for r in rows}
rec_all = dict(kit_sha256=sha(Path(KIT).read_bytes()), gcode={r["slot"]: r["gcode"] for r in rows}, recipe={r["slot"]: r["recipe"] for r in rows}, pack=rec)
if FREEZE:
    assert not bad, bad
    RECF.write_text(json.dumps(rec_all, indent=1)); print("FROZE release pack record -> %s" % RECF)
FR = json.loads(RECF.read_text())
for r in rows:
    if FR["pack"].get(r["slot"]) != r["pack"]: bad.append((r["slot"], "K-PACK frozen release digest"))
if FR["kit_sha256"] != rec_all["kit_sha256"]: bad.append(("KIT", "kit sha256 != frozen release"))
for r in rows:
    print("ROW %(slot)-5s p%(k)d gcode %(gcode)s rel %(rel)s | recipe %(nrecipe)d src overrides digest %(recipe)s | PACK digest %(pack)s "
          "maps ms[%(maps_ms)s] si[%(maps_si)s] limit[%(lim)s] objects %(objs)s filaments %(fil)s fails %(fails)s" % r)
print("INFO print-only archive: packed model_settings.config carries 0 <object> records (no editable object overrides); the editable recipe lives in each source 3MF (Section A digests)")
print("GATE K-PLATE: %d packed gcodes == source == gated release sha: %s" % (len(rows), "FAIL" if any(b[1] == "K-PLATE" for b in bad) else "PASS"))
print("GATE K-RECIPE: source override digests %s: %s" % ({r["slot"]: r["recipe"] for r in rows}, "FAIL" if any(b[1] == "K-RECIPE" for b in bad) else "PASS"))
print("GATE K-PACK: every plate's packed model_settings/slice_info records, plate json, md5, thumbnails, filament_sequence == re-derived from source AND == frozen release digest (%s): %s" % (
    RECF.name, "FAIL " + str([b for b in bad if "K-PACK" in b[1] or b[0] == "KIT"]) if any("K-PACK" in b[1] or b[0] == "KIT" for b in bad) else "PASS"))
G0 = {"Metadata/plate_%d.gcode" % r["k"]: r["gcode"] for r in rows}


def ctl(name, slot, over=None, spec=None):
    rr, bb = chain(spec or SPEC, KIT, over)
    frozen = all(r["gcode"] == G0["Metadata/plate_%d.gcode" % r["k"]] for r in rr)   # every gcode byte unchanged
    bb += [(r["slot"], "K-PACK frozen release digest") for r in rr if FR["pack"].get(r["slot"]) != r["pack"]]
    hit = [b for b in bb if b[0] in (slot, "KIT")]
    print("CONTROL %s: gcode frozen %s -> %s %s" % (name, frozen, hit[:3], "FAIL (as required) NEGATIVE CONTROL OK" if hit and frozen else "MISSED"))
    return bool(hit and frozen)


P0 = Pack(KIT); MS0 = P0.read("Metadata/model_settings.config").decode(); SI0 = P0.read("Metadata/slice_info.config").decode()
def sub_plate(txt, key, k, f):
    parts = re.split(r"(<plate>.*?</plate>)", txt, flags=re.S); hit = 0
    for i, s in enumerate(parts):
        if s.startswith("<plate>") and re.search(r'key="%s" value="%d"' % (key, k), s): parts[i] = f(s); hit += 1
    assert hit == 1; return "".join(parts).encode()
okc = []
okc.append(ctl("K-PACK-P1F-ms-maps4444", "P1F", {"Metadata/model_settings.config": sub_plate(MS0, "plater_id", 1, lambda s: s.replace('key="filament_maps" value="1 1 1 1"', 'key="filament_maps" value="4 4 4 4"'))}))
okc.append(ctl("K-PACK-P1A-si-maps4444", "P1A", {"Metadata/slice_info.config": sub_plate(SI0, "index", 2, lambda s: re.sub(r'key="filament_maps" value="[^"]*"', 'key="filament_maps" value="4 4 4 4"', s))}))
okc.append(ctl("K-PACK-P2-object-removed", "P2", {"Metadata/slice_info.config": sub_plate(SI0, "index", 3, lambda s: re.sub(r'\s*<object [^>]*/>', "", s, count=1))}))
okc.append(ctl("K-PACK-P3-used_g+1", "P3", {"Metadata/slice_info.config": sub_plate(SI0, "index", 4, lambda s: re.sub(r'used_g="([\d.]+)"', lambda m: 'used_g="%.2f"' % (float(m.group(1)) + 1), s, count=1))}))
s5 = copy.deepcopy(SPEC)
for p in s5["plates"]:
    if p["slot"] == "STAND": p["src"] = __import__("os").environ.get("KC_STALE_STAND", "b10/s2/sliced.3mf")
okc.append(ctl("K-PLATE-staleStand", "STAND", spec=s5))
okc.append(ctl("K-PACK-object-injected", "KIT", {"Metadata/model_settings.config": MS0.replace("</config>", '  <object id="9"><metadata key="name" value="X"/><metadata key="sparse_infill_density" value="99%"/></object>\n</config>').encode()}))
print("KIT-CHAIN-DONE bad=%s controls_ok=%d/%d" % (bad, sum(okc), len(okc)))
sys.exit(1 if bad or not all(okc) else 0)
