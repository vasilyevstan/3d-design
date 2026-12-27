"""C31 F8-LIFT Z14: ONE packed Boeing747.gcode.3mf with all 7 plates, its manifest and the Z14 gates / controls.

usage: c31pack.py PROJECT OUT_DIR --ref N=GCODE_3MF[:PLATE] ... [--slice]
  PROJECT: the kit project (slice_c31 work/named.3mf: P1/P2/P4/P7 from the kit, P3/P5/P6 = archive objects).
  --slice: Bambu CLI `--slice 0` of PROJECT into OUT_DIR/Boeing747.gcode.3mf (every plate in one file).  Without it, the existing
           OUT_DIR/Boeing747.gcode.3mf is gated.
  --ref N=...: the gated source bytes of plate N (its own per-plate slice / archive); the pack's plate N G-code must be byte-equal.
  --assemble CONTAINER [--shift N=DY]: build the pack from a CLI container + the --ref plates; --shift moves the container's plate-N
           CAD build items and prime tower by DY in y so the Studio arrangement matches a plate re-sliced shifted (C29: P3 +2.50).
           The container-CAD <-> G-code registration is gated by c31g1g14.py G1 (object bbox inset).

Rules
  - J-7 colour changes (c30slice_lib.colour_changes); seeded = J-7 + 1 on each coloured plate (R19 convention: the first change
    on a coloured plate counts).  Coloured = more than one AMS slot deposits filament.
  - Caps R19 route A (FINAL - C31 CAPS / F8-LIFT 3): P1 9:50 / 270 / 185, P2 23:00 / 420 / 700, P3 6:15 / 128 / 125,
    P4 2:00 / 85 / 0, P5 2:10 / 33 / 50, PJ-T31 1:15 / 15 / 0, PJ-S31 1:15 / 30 / 0; kit (P1-P5) 43:30 / 930 / 1050 (binds).
Gates: PACK-PLATES (7 plates, each with G-code + md5), PACK-BYTES (each plate == its gated source bytes), PACK-SEED (the seeded counts
recomputed from the bytes == the manifest), PACK-CAPS (per plate + kit), PACK-IDS (C30: plate pointers + identify_id agreement).
Controls (Z14, must FAIL): a one-byte change; a missing plate; the prior archive (C30 v4w kit); an over-cap plate with a valid
hash; a dropped seed.  C30 (must FAIL the whole PACK gate set): plate 1 gcode_file -> plate_2.gcode; one wrong identify_id; the
prior pack (--prior-ids, its model_settings ids from the kit container).
"""
import copy
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).parent))
import c30slice_lib as L  # noqa: E402

NAMES = {1: "P1 fore fuselage", 2: "P2 aft fuselage", 3: "P3 wings + engines", 4: "P4 stand", 5: "P5 landing gear",
         6: "PJ-T31 truck proof", 7: "PJ-S31 seam proof"}
CAPS = {1: (9 * 3600 + 50 * 60, 270, 185), 2: (23 * 3600, 420, 700), 3: (6 * 3600 + 15 * 60, 128, 125), 4: (2 * 3600, 85, 0),
        5: (2 * 3600 + 10 * 60, 33, 50), 6: (75 * 60, 15, 0), 7: (75 * 60, 30, 0)}
KIT_PLATES = (1, 2, 3, 4, 5)
KIT_CAP = (43 * 3600 + 30 * 60, 930, 1050)
RES = []


def sha(b):
    return hashlib.sha256(b).hexdigest()


def line(kind, name, ok, detail):
    RES.append(dict(kind=kind, name=name, ok=bool(ok), detail=detail))
    if kind == "GATE":
        print(f"GATE {name}: {'PASS' if ok else 'FAIL'} ({detail})", flush=True)
    elif kind == "INFO":
        print(f"INFO {name}: {detail}", flush=True)
    else:
        print(f"CONTROL {name}: {'FAIL (as required) - NEGATIVE CONTROL OK' if not ok else 'PASSED - CONTROL BROKEN'} ({detail})",
              flush=True)


def read_plates(path):
    """{plate: dict(gcode bytes, md5 ok, header)} from a .gcode.3mf"""
    out = {}
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for p in sorted(n for n in names if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)):
            k = int(re.search(r"plate_(\d+)", p)[1])
            b = z.read(p)
            md5 = z.read(p + ".md5").decode().strip().upper() if p + ".md5" in names else None
            out[k] = dict(bytes=b, sha=sha(b), md5_ok=md5 == hashlib.md5(b).hexdigest().upper(), h=L.header(b.decode()))
    return out


def seeded(h):
    coloured = sum(1 for g in h["slots"] if g > 0) > 1
    return h["changes"] + (1 if coloured else 0), coloured


def manifest_of(pl):
    m = {}
    for k, d in sorted(pl.items()):
        s, col = seeded(d["h"])
        m[k] = dict(name=NAMES.get(k), sha256=d["sha"], seconds=d["h"]["seconds"], hms=d["h"]["hms"], grams=d["h"]["grams"],
                    changes_j7=d["h"]["changes"], coloured=col, seeded=s, raw_m620=d["h"]["raw_m620"])
    return m


def g_plates(pl):
    miss = [k for k in NAMES if k not in pl]
    bad = [k for k, d in pl.items() if not d["md5_ok"]]
    return not miss and not bad and len(pl) == len(NAMES), f"plates {sorted(pl)}; missing {miss}; md5 bad {bad}"


def g_bytes(pl, refs):
    diff = {k: (pl[k]["sha"][:12] if k in pl else None, r[:12]) for k, r in refs.items() if k not in pl or pl[k]["sha"] != r}
    return not diff and set(refs) == set(NAMES), f"{len(refs)} plates vs the gated sources; differing {diff}"


def g_seed(pl, man):
    got = manifest_of(pl)
    diff = {k: (got.get(k, {}).get("seeded"), man[k]["seeded"]) for k in man if got.get(k, {}).get("seeded") != man[k]["seeded"]}
    tot = sum(v["seeded"] for k, v in got.items() if k in KIT_PLATES)
    tot_m = sum(v["seeded"] for k, v in man.items() if k in KIT_PLATES)
    return not diff and tot == tot_m, f"kit seeded {tot} (manifest {tot_m}); per plate {[got[k]['seeded'] for k in sorted(got)]}; " \
                                      f"differing {diff}"


def g_caps(man):
    over = {}
    for k, v in man.items():
        c = CAPS[k]
        if v["seconds"] > c[0] or v["grams"] > c[1] or v["seeded"] > c[2]:
            over[k] = (v["hms"], v["grams"], v["seeded"], L.hms(c[0]), c[1], c[2])
    kt = sum(man[k]["seconds"] for k in KIT_PLATES if k in man)
    kg = round(sum(man[k]["grams"] for k in KIT_PLATES if k in man), 2)
    kc = sum(man[k]["seeded"] for k in KIT_PLATES if k in man)
    kit_ok = kt <= KIT_CAP[0] and kg <= KIT_CAP[1] and kc <= KIT_CAP[2] and all(k in man for k in KIT_PLATES)
    return not over and kit_ok, f"kit P1-P5 {L.hms(kt)} / {kg} g / {kc} seeded (cap {L.hms(KIT_CAP[0])} / {KIT_CAP[1]} / " \
                                f"{KIT_CAP[2]}); over-cap plates {over}"


def _ms_plates(ms_text):
    """model_settings.config -> {plater_id: dict(gcode_file, ids={name[#instance]: identify_id})}"""
    ms = ET.fromstring(ms_text)
    names = {o.get("id"): next((m.get("value") for m in o.findall("metadata") if m.get("key") == "name"), None)
             for o in ms.findall("object")}
    out = {}
    for pl in ms.findall("plate"):
        md = {m.get("key"): m.get("value") for m in pl.findall("metadata")}
        ids = {}
        for mi in pl.findall("model_instance"):
            d = {m.get("key"): m.get("value") for m in mi.findall("metadata")}
            nm = names.get(d.get("object_id")) + ("" if d.get("instance_id") == "0" else f"#{d.get('instance_id')}")
            ids[nm] = int(d["identify_id"])
        out[int(md["plater_id"])] = dict(gcode_file=md.get("gcode_file"), ids=ids)
    return out


def _si_plates(si_text):
    si = ET.fromstring(si_text)
    return {int(p.find("metadata[@key='index']").get("value")): {o.get("name"): int(o.get("identify_id")) for o in p.findall("object")}
            for p in si.findall("plate")}


def _gc_labels(b):
    g = b.decode(errors="replace")
    h = re.search(r"^; model label id: (.*)$", g, re.M)
    return dict(header=sorted(int(x) for x in h.group(1).split(",")) if h else None,
                starts=sorted(set(int(x) for x in re.findall(r"start printing object, unique label id: (\d+)", g))))


def read_ids(path):
    """the identify_id / plate-pointer view of a .gcode.3mf: model_settings, slice_info and each plate G-code's object labels"""
    with zipfile.ZipFile(path) as z:
        nm = set(z.namelist())
        gc = {int(re.search(r"plate_(\d+)", n)[1]): _gc_labels(z.read(n)) for n in nm if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}
        return dict(ms=z.read("Metadata/model_settings.config").decode(), si=z.read("Metadata/slice_info.config").decode(),
                    gc=gc, entries=nm)


def g_ids(C):
    """C30 PACK-IDS: per plate N, model_settings gcode_file == Metadata/plate_N.gcode (present); the per-name identify_id in
    model_settings == slice_info == the G-code object labels (header 'model label id' and every 'start printing object' marker; a
    single-object plate carries no labels); identify_id unique across the pack."""
    ms, si = _ms_plates(C["ms"]), _si_plates(C["si"])
    bad = {}
    for k in sorted(NAMES):
        e = []
        m = ms.get(k)
        if m is None or k not in si or k not in C["gc"]:
            bad[k] = ["plate missing in model_settings / slice_info / G-code"]
            continue
        if m["gcode_file"] != f"Metadata/plate_{k}.gcode" or m["gcode_file"] not in C["entries"]:
            e.append(f"gcode_file {m['gcode_file']}")
        if m["ids"] != si[k]:
            e.append(f"model_settings {sorted(m['ids'].items())} != slice_info {sorted(si[k].items())}")
        g = C["gc"][k]
        if g["header"] is None:
            if len(si[k]) != 1 or g["starts"]:
                e.append(f"no label header with {len(si[k])} objects / {len(g['starts'])} markers")
        elif g["header"] != sorted(si[k].values()) or g["starts"] != g["header"]:
            e.append(f"G-code labels header {g['header']} starts {g['starts']} != slice_info {sorted(si[k].values())}")
        if e:
            bad[k] = e
    allids = [i for k in ms for i in ms[k]["ids"].values()]
    dup = sorted({i for i in allids if allids.count(i) > 1})
    n = {k: len(si.get(k, {})) for k in sorted(NAMES)}
    return not bad and not dup, f"objects per plate {n}; plate pointers + ids mismatched {bad}; duplicate ids {dup}"


def fix_ids(ms_text, si_text):
    """C30: set every model_instance identify_id in model_settings to the slice_info identify_id of the same object name on the same
    plate (text edit of the identify_id values only)."""
    si = _si_plates(si_text)
    ms = ET.fromstring(ms_text)
    names = {o.get("id"): next((m.get("value") for m in o.findall("metadata") if m.get("key") == "name"), None)
             for o in ms.findall("object")}
    n = [0]

    def _plate(mp):
        blk = mp.group(0)
        k = int(re.search(r'<metadata key="plater_id" value="(\d+)"\s*/>', blk)[1])

        def _mi(mm):
            s = mm.group(0)
            oid = re.search(r'key="object_id" value="(\d+)"', s)[1]
            inst = re.search(r'key="instance_id" value="(\d+)"', s)[1]
            assert inst == "0", "one instance per object"
            new = si[k][names[oid]]
            n[0] += int(re.search(r'key="identify_id" value="(\d+)"', s)[1]) != new
            return re.sub(r'(key="identify_id" value=")\d+(")', rf"\g<1>{new}\g<2>", s)
        return re.sub(r"<model_instance>.*?</model_instance>", _mi, blk, flags=re.S)
    out = re.sub(r"<plate>.*?</plate>", _plate, ms_text, flags=re.S)
    return out, n[0]


def shift_cad(mdl, ps, ms, plate, dy):
    """C29 (D-C31-F8-5): the container's plate-`plate` arrangement follows its re-sliced G-code: every build item of that plate
    ty + dy (3D/3dmodel.model) and its prime tower wipe_tower_y[plate-1] + dy (project_settings); in-place text edits only."""
    m = ET.fromstring(ms)
    pl = [p for p in m.findall("plate") if p.find("metadata[@key='plater_id']").get("value") == str(plate)][0]
    oids = {next(d.get("value") for d in mi.findall("metadata") if d.get("key") == "object_id") for mi in pl.findall("model_instance")}
    n = [0]

    def _item(mm):
        if mm.group(1) not in oids:
            return mm.group(0)
        t = mm.group(3).split()
        assert len(t) == 12
        t[10] = "%.12g" % (float(t[10]) + dy)
        n[0] += 1
        g, o = mm.group(0), mm.start(0)
        return g[:mm.start(3) - o] + " ".join(t) + g[mm.end(3) - o:]
    mdl = re.sub(r'<item objectid="(\d+)"([^>]*?)transform="([^"]+)"', _item, mdl)
    a = re.search(r'"wipe_tower_y": \[([^\]]*)\]', ps)
    vals = list(re.finditer(r'"([^"]*)"', a.group(1)))
    v = vals[plate - 1]
    s0, s1 = a.start(1) + v.start(1), a.start(1) + v.end(1)
    old = ps[s0:s1]
    ps = ps[:s0] + "%.12g" % (float(old) + dy) + ps[s1:]
    return mdl, ps, n[0], len(oids), old


def assemble(base, refs_src, pack, shifts=None):
    """D-C31-F8-2: the container = one CLI `--slice 0` of the kit project (Studio-consistent model_settings / rels / 7 plates);
    every plate's G-code, md5, plate_N.json, plate_N(.png|_small.png), its slice_info <plate> and filament_sequence entry are
    replaced by the gated per-plate source (renumbered to plate N).  C30 (D-C31-F8-6): each model_instance identify_id in
    model_settings.config is rewritten to the source slice_info / G-code label id of the same object.  Nothing else is changed."""
    src = {}
    for k, (p, pn) in refs_src.items():
        with zipfile.ZipFile(p) as z:
            nm = set(z.namelist())
            d = {f"Metadata/plate_{k}.gcode": z.read(f"Metadata/plate_{pn}.gcode")}
            d[f"Metadata/plate_{k}.gcode.md5"] = z.read(f"Metadata/plate_{pn}.gcode.md5")
            for a, b in ((f"plate_{pn}.json", f"plate_{k}.json"), (f"plate_{pn}.png", f"plate_{k}.png"),
                         (f"plate_{pn}_small.png", f"plate_{k}_small.png")) + \
                    (((f"plate_no_light_{pn}.png", f"plate_no_light_{k}.png"), (f"top_{pn}.png", f"top_{k}.png"),
                      (f"pick_{pn}.png", f"pick_{k}.png")) if k in (shifts or {}) else ()):
                if "Metadata/" + a in nm:
                    d["Metadata/" + b] = z.read("Metadata/" + a)
            si = ET.fromstring(z.read("Metadata/slice_info.config"))
            el = [e for e in si.findall("plate") if e.find("metadata[@key='index']").get("value") == str(pn)][0]
            el.find("metadata[@key='index']").set("value", str(k))
            fs = json.loads(z.read("Metadata/filament_sequence.json")).get(f"plate_{pn}")
            src[k] = dict(files=d, plate=el, fseq=fs)
    with zipfile.ZipFile(base) as zb:
        si = ET.fromstring(zb.read("Metadata/slice_info.config"))
        for e in list(si.findall("plate")):
            si.remove(e)
        for k in sorted(src):
            si.append(src[k]["plate"])
        fseq = json.loads(zb.read("Metadata/filament_sequence.json"))
        for k in sorted(src):
            if src[k]["fseq"] is not None:
                fseq[f"plate_{k}"] = src[k]["fseq"]
        repl = {n: b for k in src for n, b in src[k]["files"].items()}
        repl["Metadata/slice_info.config"] = b'<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(si)
        repl["Metadata/filament_sequence.json"] = json.dumps(fseq, separators=(",", ":")).encode()
        ms_new, n_fix = fix_ids(zb.read("Metadata/model_settings.config").decode(), repl["Metadata/slice_info.config"].decode())
        repl["Metadata/model_settings.config"] = ms_new.encode()
        print(f"assemble: {n_fix} model_settings identify_id values rewritten to the source slice_info ids", flush=True)
        if shifts:
            mdl, ps = zb.read("3D/3dmodel.model").decode(), zb.read("Metadata/project_settings.config").decode()
            for k, dy in sorted(shifts.items()):
                mdl, ps, n_it, n_obj, old = shift_cad(mdl, ps, ms_new, k, dy)
                assert n_it == n_obj > 0, (k, n_it, n_obj)
                print(f"assemble: plate {k} CAD arrangement +{dy:.2f} y ({n_it} build items; wipe_tower_y {old} -> "
                      f"{float(old) + dy:g}) to match its re-sliced G-code (C29, D-C31-F8-5)", flush=True)
            repl["3D/3dmodel.model"], repl["Metadata/project_settings.config"] = mdl.encode(), ps.encode()
        tmp = pack.with_suffix(".tmp")
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
            for info in zb.infolist():
                zo.writestr(info.filename, repl.pop(info.filename) if info.filename in repl else zb.read(info.filename))
            for n, b in repl.items():
                zo.writestr(n, b)
    tmp.replace(pack)


def main():
    prj, out = Path(sys.argv[1]), Path(sys.argv[2])
    refs_src = {}
    for i, a in enumerate(sys.argv):
        if a == "--ref":
            k, v = sys.argv[i + 1].split("=", 1)
            p, _, pn = v.partition(":")
            refs_src[int(k)] = (Path(p), int(pn) if pn else int(k))
    pack = Path(arg("--pack")) if arg("--pack") else out / "Boeing747.gcode.3mf"
    if not arg("--pack") and "--slice" not in sys.argv and not arg("--assemble") and not pack.exists():
        raise SystemExit(f"no pack at {pack}")
    if arg("--pack"):
        out.mkdir(parents=True, exist_ok=True)
    if "--slice" in sys.argv:
        out.mkdir(parents=True, exist_ok=False)
        work = out / "work"
        work.mkdir()
        shutil.copy(prj, work / "project.3mf")
        env = os.environ.copy()
        env.update(TMPDIR=str(L.TMP) + "/", TMP=str(L.TMP), TEMP=str(L.TMP))
        with (out / "slice.log").open("w") as lg:
            p = subprocess.Popen([L.BS, "--slice", "0", "--export-3mf", str(pack), str(work / "project.3mf")], cwd=work,
                                 stdout=lg, stderr=subprocess.STDOUT, env=env)
            code = p.wait(timeout=4 * L.TIMEOUT)
        L.clean_tmp(p.pid)
        print(f"slice --slice 0: code {code}", flush=True)
        if code != 0:
            raise SystemExit(f"slice failed {code}")
    if arg("--assemble"):
        out.mkdir(parents=True, exist_ok=False)
        shifts = {int(sys.argv[i + 1].split("=")[0]): float(sys.argv[i + 1].split("=")[1]) for i, a in enumerate(sys.argv)
                  if a == "--shift"}
        assemble(Path(arg("--assemble")), refs_src, pack, shifts)
        print(f"assembled {pack} from the CLI container {arg('--assemble')} + {len(refs_src)} gated plate sources", flush=True)
    pl = read_plates(pack)
    refs = {}
    for k, (p, pn) in refs_src.items():
        with zipfile.ZipFile(p) as z:
            refs[k] = sha(z.read(f"Metadata/plate_{pn}.gcode"))
    man = manifest_of(pl)
    for k, v in man.items():
        line("INFO", f"PACK plate {k} {v['name']}", None, f"{v['hms']} / {v['grams']} g / J-7 {v['changes_j7']} / seeded {v['seeded']}"
             f" ({'coloured' if v['coloured'] else 'mono'}) / raw M620 {v['raw_m620']}; sha {v['sha256'][:12]}")
    ok = True
    o, t = g_plates(pl); line("GATE", "PACK-PLATES 7 plates, each G-code with a matching md5", o, t); ok &= o
    o, t = g_bytes(pl, refs); line("GATE", "PACK-BYTES every plate == its gated source bytes", o, t); ok &= o
    o, t = g_seed(pl, man); line("GATE", "PACK-SEED seeded counts from the bytes == the manifest", o, t); ok &= o
    o, t = g_caps(man); line("GATE", "PACK-CAPS R19 route A per plate + kit 43:30 / 930 / 1050", o, t); ok &= o
    C = read_ids(pack)
    o, t = g_ids(C)
    line("GATE", "PACK-IDS (C30) every plate: gcode_file -> its own Metadata/plate_N.gcode; per-name identify_id model_settings == "
                 "slice_info == G-code object labels; ids unique", o, t); ok &= o
    pt = sum(man[k]["seconds"] for k in man); pg = round(sum(man[k]["grams"] for k in man), 2); pc = sum(man[k]["seeded"] for k in man)
    line("INFO", f"PACK all 7 plates incl. {NAMES[6].split()[0]} + PJ-S31", None, f"{L.hms(pt)} / {pg} g / {pc} seeded")
    # ------------------------------------------------------------------ controls
    c1 = copy.deepcopy(pl)
    b = bytearray(c1[1]["bytes"]); i = len(b) // 2; b[i] = (b[i] + 1) % 256
    c1[1] = dict(c1[1], bytes=bytes(b), sha=sha(bytes(b)), md5_ok=hashlib.md5(bytes(b)).digest() == hashlib.md5(pl[1]["bytes"]).digest())
    line("CONTROL", "Z14 one-byte change in plate 1 (md5 + bytes)", g_plates(c1)[0] and g_bytes(c1, refs)[0],
         g_plates(c1)[1] + "; " + g_bytes(c1, refs)[1])
    c2 = {k: v for k, v in pl.items() if k != 4}
    line("CONTROL", "Z14 missing plate (P4 removed)", g_plates(c2)[0] and g_bytes(c2, refs)[0], g_plates(c2)[1])
    prior = Path(arg("--prior")) if arg("--prior") else None
    if prior and prior.exists():
        pp = read_plates(prior)
        line("CONTROL", f"Z14 prior archive ({prior.name})", g_plates(pp)[0] and g_bytes(pp, refs)[0],
             g_plates(pp)[1] + "; " + g_bytes(pp, refs)[1])
    pp5 = Path(arg("--prior-p5")) if arg("--prior-p5") else None
    if pp5 and pp5.exists():
        c3 = dict(pl); q = read_plates(pp5)[1]; c3[5] = q
        line("CONTROL", f"Z14 prior archive plate with its own good md5 (P5 <- {pp5.parent.parent.name} sha {q['sha'][:12]})",
             g_plates(c3)[0] and g_bytes(c3, refs)[0], g_bytes(c3, refs)[1])
    c4 = dict(pl); c4[5] = pl[2]
    m4 = manifest_of(c4); r4 = dict(refs); r4[5] = pl[2]["sha"]
    line("CONTROL", "Z14 over-cap plate with a valid hash (P2 bytes in the P5 slot, manifest + ref rebound)",
         g_plates(c4)[0] and g_bytes(c4, r4)[0] and g_seed(c4, m4)[0] and g_caps(m4)[0], g_caps(m4)[1])
    m5 = copy.deepcopy(man)
    for k in KIT_PLATES:
        if m5[k]["coloured"]:
            m5[k]["seeded"] -= 1
    line("CONTROL", "Z14 dropped seed (seed removed on every coloured kit plate)", g_seed(pl, m5)[0],
         g_seed(pl, m5)[1])
    # C30 controls: the whole PACK gate set on a container whose metadata is altered (G-code bytes untouched)
    def pack_all(Cx):
        return g_plates(pl)[0] and g_bytes(pl, refs)[0] and g_seed(pl, man)[0] and g_caps(man)[0] and g_ids(Cx)[0]
    ms6, n6 = re.subn(r'(<metadata key="gcode_file" value=")Metadata/plate_1\.gcode(")', r"\1Metadata/plate_2.gcode\2", C["ms"])
    c6 = dict(C, ms=ms6)
    line("CONTROL", f"C30 wrong plate pointer: plate 1 gcode_file -> Metadata/plate_2.gcode ({n6} edit; whole PACK gate set)",
         n6 == 1 and pack_all(c6), g_ids(c6)[1])
    si3 = _si_plates(C["si"])[3]
    ms7, n7 = re.subn(rf'(key="identify_id" value="){si3["Wing_L"]}(")', rf"\g<1>{si3['Wing_R']}\g<2>", C["ms"])
    c7 = dict(C, ms=ms7)
    line("CONTROL", f"C30 wrong ID: P3 Wing_L identify_id {si3['Wing_L']} -> {si3['Wing_R']} in model_settings ({n7} edit; whole "
                    f"PACK gate set)", n7 == 1 and pack_all(c7), g_ids(c7)[1])
    pid = Path(arg("--prior-ids")) if arg("--prior-ids") else None
    if pid and pid.exists():
        Cp = read_ids(pid)
        line("CONTROL", f"C30 the prior pack {pid.parent.name}/{pid.name} {sha(pid.read_bytes())[:8]} (identify_id from the kit "
                        f"container): PACK-IDS", g_ids(Cp)[0], g_ids(Cp)[1])
    bad = [r["name"] for r in RES if r["kind"] == "CONTROL" and r["ok"]]
    res = dict(pack=str(pack), pack_sha256=sha(pack.read_bytes()), plates={k: dict(v) for k, v in man.items()},
               refs={k: dict(src=str(refs_src[k][0]), plate=refs_src[k][1], sha256=r) for k, r in refs.items()},
               kit=dict(seconds=sum(man[k]["seconds"] for k in KIT_PLATES), grams=round(sum(man[k]["grams"] for k in KIT_PLATES), 2),
                        seeded=sum(man[k]["seeded"] for k in KIT_PLATES)), results=RES, gates_ok=ok, controls_broken=bad,
               identify_ids={k: v for k, v in _si_plates(C["si"]).items()})
    (out / "pack_manifest.json").write_text(json.dumps(res, indent=1, default=str))
    print(f"PACK SUMMARY: gates {'PASS' if ok else 'FAIL'}; controls {sum(1 for r in RES if r['kind'] == 'CONTROL') - len(bad)}/"
          f"{sum(1 for r in RES if r['kind'] == 'CONTROL')} FAIL as required; broken {bad}; pack sha {res['pack_sha256'][:12]}")
    sys.exit(0 if ok and not bad else 1)


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


if __name__ == "__main__":
    main()
