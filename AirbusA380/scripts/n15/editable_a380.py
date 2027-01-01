#!/usr/bin/env python3
"""N15 F10: editable projects.
write_project(): regenerates `different_settings_to_system` in Studio's serialized form (2 + N groups: process, one per
filament, printer) for ALL keys whose intended value differs from the inherited system preset, keeps every per-object
override and the material-slot map from the passed slice, and strips cached G-code (the project must be re-sliced).
G-OPEN: a modelled replay of Bambu Studio 02.09.01.70 PresetBundle::load_config_file_config ->
PresetCollection::load_external_preset -> update_non_diff_values_to_base_config: per group, every option of that preset
type (Preset.cpp s_Preset_*_options, vendored from tag v02.09.01.70 = 56a57d00) that is not in the group's dirty set
(+ ignore_settings_list) is replaced by the system preset value. System value = the BBL JSON inherits chain; keys outside
the chain take the CLI default fill (m4/sysref, disclosed proxy for FullPrintConfig defaults).
usage: editable_a380.py OUTDIR [--controls]"""
import json, re, sys, zipfile, hashlib, copy
from pathlib import Path

BBL = Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
BUILD = Path(__file__).resolve().parents[2]
SRC = BUILD / "m4/src/Preset.cpp"
SYSREF = BUILD / "m4/sysref/sys-cfg.json"
REPO = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/editable-3mf")
IGNORE = {"inherits", "print_settings_id", "filament_settings_id", "printer_settings_id"}
LOG = []


def emit(s): LOG.append(s); print(s, flush=True)
def gate(n, ok, t): emit("GATE %s %s: %s" % (n, "PASS" if ok else "FAIL", t)); return ok
def ctl(n, passed, t): emit("CONTROL %s %s: %s" % (n, "fails the gate as required: NEGATIVE CONTROL OK" if not passed else "PASSES -> CONTROL BROKEN", t)); return not passed
def sha(b): return hashlib.sha256(b).hexdigest()


def keysets():
    s = SRC.read_text()
    out = {}
    for name in ("s_Preset_print_options", "s_Preset_filament_options", "s_Preset_machine_limits_options", "s_Preset_printer_options"):
        i = s.index("static std::vector<std::string> " + name); j = s.index("};", i)
        body = re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", s[i:j], flags=re.S))
        out[name] = re.findall(r'"([^"]+)"', body)
    return dict(process=set(out["s_Preset_print_options"]), filament=set(out["s_Preset_filament_options"]),
                printer=set(out["s_Preset_printer_options"]) | set(out["s_Preset_machine_limits_options"]))


KS = keysets()
DEF = json.loads(SYSREF.read_text())
_cache = {}


def preset(kind, name):
    key = (kind, name)
    if key in _cache: return _cache[key]
    sub = dict(process="process", filament="filament", printer="machine")[kind]
    p = BBL / sub / (name + ".json")
    if not p.exists():
        _cache[key] = None; return None
    d = json.loads(p.read_text())
    base = preset(kind, d["inherits"]) if d.get("inherits") else {}
    _cache[key] = dict(base or {}, **d)
    return _cache[key]


def sysval(kind, name, k):
    p = preset(kind, name)
    if p is not None and k in p: return p[k]
    return DEF.get(k)


def groups(cfg):
    n = len(cfg["filament_colour"])
    inh = list(cfg.get("inherits_group") or []) + [""] * (n + 2)
    names = [cfg["print_settings_id"]] + list(cfg["filament_settings_id"])[:n] + [cfg["printer_settings_id"]]
    kinds = ["process"] + ["filament"] * n + ["printer"]
    return n, [(kinds[g], inh[g] or names[g]) for g in range(n + 2)]


def slot(v, i, n):
    per = len(v) // n
    return v[i * per:(i + 1) * per], per


def fit(sv, per):
    if not isinstance(sv, list): sv = [sv]
    if len(sv) == per: return list(sv)
    if len(sv) == 1: return list(sv) * per
    return list(sv[:per]) if len(sv) >= per else (list(sv) + [sv[-1]] * (per - len(sv)))


def norm(v):
    return [str(x) for x in v] if isinstance(v, list) else str(v)


def replay(cfg):
    """the value set Studio holds after Open-as-Project; returns the resolved config"""
    n, G = groups(cfg)
    diff = list(cfg.get("different_settings_to_system") or []) + [""] * (n + 2)
    res = copy.deepcopy(cfg)
    for g, (kind, base) in enumerate(G):
        if preset(kind, base) is None: continue          # not a system preset: found false, nothing reset
        dirty = set(x for x in diff[g].split(";") if x) | IGNORE
        for k in KS[kind]:
            if k not in cfg or k in dirty: continue
            sv = sysval(kind, base, k)
            if sv is None: continue
            if kind == "filament":
                if not isinstance(cfg[k], list) or len(cfg[k]) % n: continue
                cur, per = slot(cfg[k], g - 1, n)
                res[k] = list(res[k]); res[k][(g - 1) * per:g * per] = fit(sv, per)
            else:
                res[k] = sv if isinstance(cfg[k], list) == isinstance(sv, list) else (fit(sv, len(cfg[k])) if isinstance(cfg[k], list) else (sv[0] if sv else sv))
    return res


def dirty_lists(cfg):
    """Studio serialized form: one ';'-joined sorted key list per group (process, filaments..., printer)"""
    n, G = groups(cfg)
    out = []
    for g, (kind, base) in enumerate(G):
        ks = []
        if preset(kind, base) is not None:
            for k in sorted(KS[kind]):
                if k not in cfg or k in IGNORE: continue
                sv = sysval(kind, base, k)
                if sv is None: continue
                if kind == "filament":
                    if not isinstance(cfg[k], list) or len(cfg[k]) % n: continue
                    cur, per = slot(cfg[k], g - 1, n)
                    if norm(cur) != norm(fit(sv, per)): ks.append(k)
                else:
                    want = sv if isinstance(cfg[k], list) == isinstance(sv, list) else (fit(sv, len(cfg[k])) if isinstance(cfg[k], list) else (sv[0] if sv else sv))
                    if norm(cfg[k]) != norm(want): ks.append(k)
        out.append(";".join(ks))
    return out


def compare(cfg, res):
    n, G = groups(cfg)
    bad = []
    for kind in ("process", "filament", "printer"):
        for k in sorted(KS[kind]):
            if k in cfg and norm(cfg[k]) != norm(res.get(k)):
                bad.append("%s: %s -> %s" % (k, str(cfg[k])[:40], str(res.get(k))[:40]))
    return sorted(set(bad))


GC = re.compile(r"Metadata/plate_\d+\.gcode(\.md5)?$")


def write_project(source, target, cfg=None, model_settings=None, keep_gcode=None):
    """editable project from a passed slice/project: intended cfg (default: the source's own), dirty lists regenerated,
    per-object overrides + slot map kept from the source model_settings, cached G-code stripped"""
    with zipfile.ZipFile(source) as z:
        c = cfg or json.loads(z.read("Metadata/project_settings.config"))
        c = copy.deepcopy(c); c["different_settings_to_system"] = dirty_lists(c)
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as w:
            for m in z.namelist():
                if GC.match(m) and not keep_gcode: continue
                if m == "Metadata/project_settings.config": w.writestr(m, json.dumps(c, indent=4)); continue
                if m == "Metadata/model_settings.config" and model_settings is not None: w.writestr(m, model_settings); continue
                w.writestr(m, z.read(m))
            if keep_gcode:
                for m, b in keep_gcode.items(): w.writestr(m, b)
    return c


def read(p):
    with zipfile.ZipFile(p) as z:
        return (json.loads(z.read("Metadata/project_settings.config")), z.read("Metadata/model_settings.config").decode(),
                [m for m in z.namelist() if GC.match(m)])


def parts(ms):
    """[(object name, part name, subtype, extruder)] + object-level metadata"""
    objs = {}
    for ob in re.finditer(r'<object id="(\d+)">(.*?)(?=<object id=|</config>|<plate>)', ms, re.S):
        body = ob.group(2)
        head = body.split("<part", 1)[0]
        meta = dict(re.findall(r'<metadata key="([^"]+)" value="([^"]*)"/>', head))
        pl = []
        for pt in re.finditer(r'<part id="(\d+)" subtype="([^"]+)"[^>]*>(.*?)</part>', body, re.S):
            pm = dict(re.findall(r'<metadata key="([^"]+)" value="([^"]*)"/>', pt.group(3)))
            pl.append((pm.get("name"), pt.group(2), pm.get("extruder"), {k: v for k, v in pm.items() if k not in ("name", "extruder")}))
        objs[meta.get("name", ob.group(1))] = dict(meta=meta, parts=pl)
    return objs


P1F_OVR = {"support_type": "tree(auto)", "support_on_build_plate_only": "1", "support_top_z_distance": "0.24",
           "brim_width": "5", "elefant_foot_compensation": "0.05"}


def g_open(name, proj, intended_cfg, intended_ms, passed_gcode_sha=None, check_prov=True):
    cfg, ms, gcm = read(proj)
    res = replay(cfg)
    bad = compare(intended_cfg, res)
    # per-object overrides and slot map: the project's model_settings must carry the passed slice's, object by object
    want, got = parts(intended_ms), parts(ms)
    ovr_bad = [o for o in want if want[o]["meta"] != got.get(o, {}).get("meta")]
    slot_bad = [o for o in want if [(a, b, c) for a, b, c, _ in want[o]["parts"]] != [(a, b, c) for a, b, c, _ in got.get(o, {}).get("parts", [])]
                or [d for *_, d in want[o]["parts"]] != [d for *_, d in got.get(o, {}).get("parts", [])]]
    p1f = ""
    if name == "P1F":
        ob = [o for o in got if "fore" in o.lower()]
        miss = {k: (got[ob[0]]["meta"].get(k) if ob else None) for k, v in P1F_OVR.items() if not ob or got[ob[0]]["meta"].get(k) != v}
        p1f = "; P1F object overrides %s" % ("all present " + str(P1F_OVR) if not miss else "MISSING/WRONG " + str(miss))
        ovr_bad += ["P1F:" + k for k in miss]
    prov_bad = []
    with zipfile.ZipFile(proj) as z:
        for m in (gcm if check_prov else []):
            if m.endswith(".md5"): continue
            if passed_gcode_sha is None or sha(z.read(m)) != passed_gcode_sha: prov_bad.append(m)
    ok = not bad and not ovr_bad and not slot_bad and not prov_bad
    cnt = [len([x for x in d.split(";") if x]) for d in cfg["different_settings_to_system"]]
    rec = "layer %s, %s/%s/prime %s/preheat %s" % (res.get("layer_height"), res.get("wall_generator"), res.get("wall_loops"),
                                                  (res.get("filament_prime_volume") or ["?"])[0], (res.get("filament_preheat_temperature_delta") or ["?"])[0])
    return ok, "%s: %d dirty groups %s; resolved %s; keys lost to the system preset %d%s; object override diffs %s; slot-map diffs %s; cached G-code not matching the passed toolpath %s%s" % (
        Path(proj).name, len(cnt), cnt, rec, len(bad), (" e.g. " + "; ".join(bad[:5])) if bad else "", ovr_bad or 0, slot_bad or 0, prov_bad or 0, p1f)


N12 = {"P0": "P0-fit-proof.3mf", "P1A": "P1A-aft-body-tail.3mf", "P1F": "P1F-fore-body.3mf", "P2": "P2-wings-stabs-spars.3mf",
       "P3": "P3-engines-ndoors.3mf", "STAND": "STAND-s4a.3mf", "G1-old": "G1-gear-G1W-G1A-C1.3mf"}
N15_SRC = {"P1A": REPO / N12["P1A"], "P2": REPO / N12["P2"], "P3": REPO / N12["P3"], "STAND": REPO / N12["STAND"],
           "P1F": BUILD / "p1f/m-padp-slice/fore.gcode.3mf", "G1": BUILD / "gear/run6/lay_c/G1/G1.gcode.3mf"}
# Amendment 13 order 4: the P1F project is rebuilt from the cradle slice (1R, A15) with N15_P1F=<sliced 3MF>; the cradle parts
# (Belly-cradle-1/-2, white, with their part overrides) are checked part by part with the rest of the slot map.
import os
if os.environ.get("N15_P1F"): N15_SRC["P1F"] = Path(os.environ["N15_P1F"]).resolve()
# Amendment 19: the shipped G1 is lay_v01 (run_v01, the V01 stop-land trim), passed as N15_G1=<sliced 3MF>.
if os.environ.get("N15_G1"): N15_SRC["G1"] = Path(os.environ["N15_G1"]).resolve()
# Amendment 5: PJ-A15 is withdrawn (archived white rehearsal, no editable project). Amendments 9/10: the shipped G1 is lay_c
# (gear/run6/run_c994 geometry, sliced once); it supersedes lay_a3.


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True, exist_ok=True)
    emit("INFO Preset.cpp sha %s (tag v02.09.01.70 = 56a57d00); option keysets process %d filament %d printer %d; system defaults proxy %s sha %s" % (
        sha(SRC.read_bytes())[:16], len(KS["process"]), len(KS["filament"]), len(KS["printer"]), SYSREF, sha(SYSREF.read_bytes())[:16]))
    # ---- parity: the 7 N12 projects must replay to classic/2/30/0
    par = []
    for nm, f in N12.items():
        c, ms, _ = read(REPO / f); r = replay(c)
        got = (r["wall_generator"], r["wall_loops"], r["filament_prime_volume"][0], r["filament_preheat_temperature_delta"][0])
        par.append(got == ("classic", "2", "30", "0"))
        emit("INFO parity %s: stored %s/%s/%s/%s -> replay %s/%s/%s/%s, layer %s" % (nm, c["wall_generator"], c["wall_loops"], c["filament_prime_volume"][0],
             c["filament_preheat_temperature_delta"][0], *got, r["layer_height"]))
    gate("G-OPEN-PARITY", all(par), "N12 projects replaying to classic/2/30/0: %d/7" % sum(par))
    # ---- N15 projects
    allok = True; made = {}
    for nm, src in N15_SRC.items():
        c, ms, _ = read(src)
        tgt = out / ("%s.3mf" % nm)
        write_project(src, tgt, c)
        made[nm] = (tgt, c, ms)
        ok, t = g_open(nm, tgt, c, ms)
        allok &= gate("G-OPEN[%s]" % nm, ok, t)
        emit("INFO %s source %s sha %s -> %s sha %s" % (nm, src, sha(src.read_bytes())[:16], tgt.name, sha(tgt.read_bytes())[:16]))
    gate("G-OPEN", allok, "intended recipe survives the modelled Open-as-Project on %d/%d N15 projects" % (len(made) if allok else -1, len(made)))
    if "--controls" in sys.argv:
        cd = out / "ctl"; cd.mkdir(exist_ok=True)
        # 1) the N12 projects as shipped (intended = their own stored recipe)
        nf = 0
        for nm, f in N12.items():
            c, ms, _ = read(REPO / f); ok, t = g_open(nm, REPO / f, c, ms, check_prov=False)
            nf += (not ok); emit("INFO C-N12 %s" % t[:260])
        ctl("C-N12-PROJECTS", nf != 7, "N12 projects failing G-OPEN: %d/7" % nf)
        tgt, c, ms = made["P1F"]
        # 2) dropped P1F 0.24 override
        ms2 = re.sub(r'\s*<metadata key="support_top_z_distance" value="0.24"/>', "", ms, count=1)
        p = cd / "P1F-drop024.3mf"; write_project(N15_SRC["P1F"], p, c, model_settings=ms2)
        ok, t = g_open("P1F", p, c, ms); ctl("C-P1F-DROP-0.24", ok, t[-260:])
        # 3) wrong filament dirty list: the filament keys moved into the process group
        p = cd / "P1F-wrongdirty.3mf"; write_project(N15_SRC["P1F"], p, c)
        with zipfile.ZipFile(p) as z: cc = json.loads(z.read("Metadata/project_settings.config"))
        d = cc["different_settings_to_system"]; moved = ";".join(sorted(set(";".join(d[1:-1]).split(";")) - {""}))
        cc["different_settings_to_system"] = [";".join(x for x in (d[0], moved) if x)] + [""] * (len(d) - 2) + [d[-1]]
        p2 = cd / "P1F-wrongdirty2.3mf"
        with zipfile.ZipFile(p) as z, zipfile.ZipFile(p2, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as w:
            for m in z.namelist(): w.writestr(m, json.dumps(cc) if m == "Metadata/project_settings.config" else z.read(m))
        ok, t = g_open("P1F", p2, c, ms); ctl("C-WRONG-FILAMENT-DIRTY", ok, t[:300])
        # 4) wrong material slot: G1 WR alloy part on extruder 1
        tg, cg, msg = made["G1"]
        ms3 = re.sub(r'(<metadata key="name" value="WR__alloy_1"/>(?:(?!</part>).)*?<metadata key="extruder" value=")3(")', r"\g<1>1\2", msg, count=1, flags=re.S)
        assert ms3 != msg
        p = cd / "G1-wrongslot.3mf"; write_project(N15_SRC["G1"], p, cg, model_settings=ms3)
        ok, t = g_open("G1", p, cg, msg); ctl("C-WRONG-SLOT", ok, t[-200:])
        # 5) older cached G-code member: N12 P1F plate_1.gcode injected into the N15 P1F project
        with zipfile.ZipFile(REPO / N12["P1F"]) as z: old = z.read("Metadata/plate_1.gcode")
        with zipfile.ZipFile(N15_SRC["P1F"]) as z: cur = sha(z.read("Metadata/plate_1.gcode"))
        p = cd / "P1F-oldgcode.3mf"; write_project(N15_SRC["P1F"], p, c, keep_gcode={"Metadata/plate_1.gcode": old, "Metadata/plate_1.gcode.md5": hashlib.md5(old).hexdigest().upper().encode()})
        ok, t = g_open("P1F", p, c, ms, passed_gcode_sha=cur); ctl("C-OLD-CACHED-GCODE", ok, t[-200:])
        nctl = 5
        if re.search(r'value="Belly-cradle-1"', ms):
            # 6) A13: a cradle part override lost on open (Belly-cradle-1 wall_loops 1 -> dropped; its top_shell_layers 3 -> 2)
            ms6 = re.sub(r'(<metadata key="name" value="Belly-cradle-1"/>(?:(?!</part>).)*?)\s*<metadata key="wall_loops" value="1"/>', r"\g<1>", ms, count=1, flags=re.S)
            ms6 = re.sub(r'(<metadata key="name" value="Belly-cradle-1"/>(?:(?!</part>).)*?<metadata key="top_shell_layers" value=")3(")', r"\g<1>2\2", ms6, count=1, flags=re.S)
            assert ms6 != ms
            p = cd / "P1F-cradle-override.3mf"; write_project(N15_SRC["P1F"], p, c, model_settings=ms6)
            ok, t = g_open("P1F", p, c, ms); ctl("C-CRADLE-PART-OVERRIDE", ok, t[-260:])
            # 7) A13: a cradle part moved to a livery slot (Belly-cradle-2 extruder 1 -> 2)
            ms7 = re.sub(r'(<metadata key="name" value="Belly-cradle-2"/>(?:(?!</part>).)*?<metadata key="extruder" value=")1(")', r"\g<1>2\2", ms, count=1, flags=re.S)
            assert ms7 != ms
            p = cd / "P1F-cradle-slot.3mf"; write_project(N15_SRC["P1F"], p, c, model_settings=ms7)
            ok, t = g_open("P1F", p, c, ms); ctl("C-CRADLE-PART-SLOT", ok, t[-260:])
            nctl = 7
        n_ok = sum(1 for l in LOG if l.startswith("CONTROL") and "NEGATIVE CONTROL OK" in l)
        emit("CONTROLS %d/%d NEGATIVE CONTROL OK" % (n_ok, nctl))
    (out / "editable.log").write_text("\n".join(LOG) + "\n")
