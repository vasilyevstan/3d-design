"""C31b D-C31b-SURR: settings identity of the re-sliced key plates against the shipped pack (replaces the INFO diff against the deleted
challenger surrogate review/challenger/run9-160/input.3mf in slice_c31).

For every plate k in --plates (P1, P2, PJ-S31 = 1, 2, 7) compare NEW against main 8caf095 Boeing747.gcode.3mf:
  (a) the G-code CONFIG_BLOCK of plate_k.gcode (every setting the slicer used on that plate);
  (b) Metadata/project_settings.config (JSON);
  (c) Metadata/model_settings.config: the plate's own metadata, and per object on the plate (by name) the object and part metadata
      except identifiers (ids, source ids/offsets, matrices - placement is not a setting);
  (d) Metadata/slice_info.config plate entry: the non-result fields (prediction / weight / filament usage are results).
NEW is a packed 3MF or a directory of per-plate CLI outputs p<k>.gcode.3mf.  --allow K1,K2 lists keys the change requires (default
none).  Gate SURR-SET: 0 differences outside --allow.  Controls (must FAIL): SS-c1 layer_height changed in NEW's config block;
SS-c2 one project setting changed; SS-c3 one object setting changed.
usage: c31settingsdiff.py NEW MAIN_PACK OUT_JSON [--plates=1,2,7] [--allow=k1,k2] [--pack-shift=3=2.50]
--c34-input=PATH: use the separately checked L3 per-plate model metadata.
The CONFIG_BLOCK, project, slice_info and all controls still use MAIN_PACK.
"""
import copy
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

NEW, MAIN, OUTJ = sys.argv[1:4]
OPT = dict(a[2:].split("=", 1) for a in sys.argv[4:] if a.startswith("--") and "=" in a)
PLATES = [int(x) for x in OPT.get("plates", "1,2,7").split(",")]
ALLOW = set(filter(None, OPT.get("allow", "").split(",")))
# --pack-shift=3=2.50: a per-plate CLI output (NEW is a directory) has not yet had c31pack's arrangement shift; apply the same
# in-place edit (wipe_tower_y[plate-1] + dy) to NEW's project_settings before comparing, so only the pack's own edit is mimicked.
PSHIFT = {int(a): float(b) for a, b in (x.split("=") for x in filter(None, OPT.get("pack-shift", "").split(",")))}
ID_KEYS = {"id", "source_object_id", "source_volume_id", "source_offset_x", "source_offset_y", "source_offset_z", "matrix",
           "source_file", "identify_id", "object_id", "instance_id", "thumbnail_file", "thumbnail_no_light_file", "top_file",
           "pick_file", "pattern_bbox_file", "gcode_file", "index", "plater_id", "plater_name", "mesh_stat"}
RESULT_KEYS = {"prediction", "weight", "outside", "support_used", "label_object_enabled", "timelapse_type", "first_layer_time"}
LINES, NFAIL = [], [0]


def line(kind, name, ok, msg):
    if kind == "GATE":
        s = f"GATE {name}: {'PASS' if ok else 'FAIL'} {msg}"
        NFAIL[0] += 0 if ok else 1
    else:
        s = f"CONTROL {name}: {'NEGATIVE CONTROL OK (gate FAILS)' if not ok else 'CONTROL DID NOT FAIL'} {msg}"
        NFAIL[0] += 0 if not ok else 1
    LINES.append(s); print(s, flush=True)


def src(path, k):
    p = Path(path)
    return p / f"p{k}.gcode.3mf" if p.is_dir() else p


def config_block(z, k):
    g = z.read(f"Metadata/plate_{k}.gcode").decode(errors="replace")
    a, b = g.find("; CONFIG_BLOCK_START"), g.find("; CONFIG_BLOCK_END")
    assert a >= 0 and b > a, k
    out = {}
    for ln in g[a:b].splitlines()[1:]:
        m = re.match(r";\s*([^=]+?)\s*=\s?(.*)$", ln)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def meta(el):
    return {m.get("key"): m.get("value") for m in el.findall("metadata")}


def model_settings(z, k):
    cfg = ET.fromstring(z.read("Metadata/model_settings.config"))
    plate = [p for p in cfg.findall("plate") if meta(p).get("plater_id") == str(k)]
    assert plate, k
    pm = {a: b for a, b in meta(plate[0]).items() if a not in ID_KEYS}
    ids = {mi.find("metadata[@key='object_id']").get("value") for mi in plate[0].findall("model_instance")}
    objs = {}
    for o in cfg.findall("object"):
        if o.get("id") not in ids:
            continue
        om = meta(o)
        nm = om.get("name", o.get("id"))
        nm = re.sub(r"^PJT_|^PJS31_", "", nm)
        parts = {}
        for p in o.findall("part"):
            q = meta(p)
            parts[q.get("name", p.get("id"))] = {a: b for a, b in q.items() if a not in ID_KEYS | {"name"}} | {"subtype": p.get("subtype")}
        objs[nm] = dict(object={a: b for a, b in om.items() if a not in ID_KEYS | {"name"}}, parts=parts)
    return dict(plate=pm, objects=objs)


def slice_info(z, k):
    cfg = ET.fromstring(z.read("Metadata/slice_info.config"))
    for p in cfg.findall("plate"):
        m = meta(p)
        if m.get("index") == str(k):
            keep = {a: b for a, b in m.items() if a not in RESULT_KEYS | ID_KEYS}
            fil = sorted((f.get("id"), f.get("type"), f.get("color")) for f in p.findall("filament"))
            return dict(meta=keep, filaments=fil)
    raise KeyError(k)


def read(path, k):
    with zipfile.ZipFile(src(path, k)) as z:
        proj = json.loads(z.read("Metadata/project_settings.config"))
        if Path(path).is_dir() and PSHIFT:
            wy = list(proj["wipe_tower_y"])
            for pl, dy in PSHIFT.items():
                wy[pl - 1] = f"{float(wy[pl - 1]) + dy:g}"
            proj["wipe_tower_y"] = wy
        return dict(config=config_block(z, k), project=proj, model=model_settings(z, k), slice_info=slice_info(z, k))


def flat(d, pre=""):
    out = {}
    if isinstance(d, dict):
        for a, b in d.items():
            out.update(flat(b, f"{pre}{a}/"))
    else:
        out[pre.rstrip("/")] = d
    return out


def diff(a, b):
    fa, fb = flat(a), flat(b)
    return {k: [fa.get(k), fb.get(k)] for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k) and k.split("/")[-1] not in ALLOW}


RES = {}
for k in PLATES:
    n, m = read(NEW, k), read(MAIN, k)
    if "c34-input" in OPT:
        from c34pack import exact_keys
        assert PLATES==[k] and k in (1,3) and not ALLOW
        exact_keys(Path(MAIN),Path(OPT["c34-input"]),[k])
        with zipfile.ZipFile(OPT["c34-input"]) as z:
            model = model_settings(z,k)
        # The input is cache-free (plate-level filament maps removed).
        # Compare those fields against the shipped result, not the input.
        for hand in "LR":
            name = "Fuselage_Fore" if k==1 else "Wing_"+hand
            part = name+("_padring_Gear_"+hand+"_Wing" if k==1 else "_seat")
            obj = m["model"]["objects"][name]
            assert part not in obj["parts"]
            obj["parts"][part]={"subtype":"support_enforcer"}
            if k==3:
                obj["object"].update(enable_support="1",raft_first_layer_expansion="0")
        assert model["objects"]==m["model"]["objects"]
    d = {part: diff(n[part], m[part]) for part in ("config", "project", "model", "slice_info")}
    RES[k] = dict(diff=d, n_config=len(n["config"]), n_project=len(n["project"]), objects=sorted(n["model"]["objects"]))
    tot = sum(len(v) for v in d.values())
    line("GATE", f"SURR-SET plate {k} settings = main 8caf095 (config block {len(n['config'])} keys, project {len(n['project'])}, "
         f"model/plate/object/part metadata, slice_info; allowed {sorted(ALLOW) or 'none'})", tot == 0,
         f"{tot} differences {json.dumps({p: dict(list(v.items())[:4]) for p, v in d.items() if v})[:600]}")
    # controls on the same bytes
    c1 = copy.deepcopy(n); c1["config"]["layer_height"] = "0.2" if c1["config"].get("layer_height") != "0.2" else "0.28"
    line("CONTROL", f"SS-c1 plate {k} layer_height changed in the config block", sum(len(diff(c1[p], m[p])) for p in d) == 0,
         f"layer_height {n['config'].get('layer_height')} -> {c1['config']['layer_height']}")
    c2 = copy.deepcopy(n); key = sorted(k_ for k_ in c2["project"] if isinstance(c2["project"][k_], str))[0]
    c2["project"][key] = c2["project"][key] + "_x"
    line("CONTROL", f"SS-c2 plate {k} project setting {key} changed", sum(len(diff(c2[p], m[p])) for p in d) == 0, "")
    c3 = copy.deepcopy(n)
    o0 = sorted(c3["model"]["objects"])[0]
    c3["model"]["objects"][o0]["object"]["wall_loops"] = "9"
    line("CONTROL", f"SS-c3 plate {k} object {o0} wall_loops set", sum(len(diff(c3[p], m[p])) for p in d) == 0, "")
RES["lines"] = LINES
Path(OUTJ).parent.mkdir(parents=True, exist_ok=True)
Path(OUTJ).write_text(json.dumps(RES, indent=1, default=str))
print(f"SURR-SET SUMMARY: {'PASS' if NFAIL[0] == 0 else 'FAIL'} ({NFAIL[0]} failing lines)")
sys.exit(1 if NFAIL[0] else 0)
