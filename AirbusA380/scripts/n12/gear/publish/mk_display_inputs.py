"""N11 PUBLISH kit list (stand-env python): PY mk_display_inputs.py [--refs]. final_run.sh (n11/gear/tools/final_run.sh): EVERY kit
object of AirbusA380.blend is built from the kit's own print STL (inputs.json kit_stl_dir), registered rigidly into the body frame by
kit_rows.py (kit-rows.json). Each part's body-frame REFERENCE (the frame the print part is registered onto) is: the kit handoff rows
(swap-kit.json from mk_swap.py: aft-body-1..4, a changed Stabilizer-L/R-3), the N10 f139c fore (n10/air/a2/b15/f139c), every other
airframe part as N10 (n10/air/a3/blend/airframe), gear d9 prod (n11/gear/d9/prod/stl/body: fixed, hang = Stand, table = Table) and the
stand b10 s3c stand-body.stl. --refs writes display-refs.json (every object with its reference; read by kit_rows.py) and stops. Without
--refs every object's source is its kit row (no exceptions: a missing row is an error). Every source STL must be in the verified input-sha
list (data/n11-input-shas.json, verify_inputs.py). Reads inputs.json, pose.json (T_air / T_stand / T_bogie at the S-AXIS pitch) and
cams.json (the b14 owner cameras); writes display-inputs.json = every kit object (scene, name, STL, sha256, facets, AMS slot, matrix,
body-frame reference, print part) and the cameras, objects-manifest.json and source-check.json. build_display.py instantiates exactly this
list; verify_display.py checks the saved blend against it."""
import hashlib, json, os, struct, sys
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
IN = json.loads((OUT / "inputs.json").read_text())
R = Path(IN["R"])
POSE = json.loads((OUT / "pose.json").read_text())
CAMS = json.loads((OUT / "cams.json").read_text())
MAN = json.loads((R / IN["manifest_b14pre"]).read_text())
SWAP = {m["name"]: m for m in json.loads((R / IN["swap_json"]).read_text())["meshes"]}
GEAR = R / IN["gear_dir"]
AIR = R / IN["f136_dir"]
STAND = R / IN["b10s2_dir"] / "stand-body.stl"
BODY = {"fore-white": "fore-body-1", "fore-charcoal": "fore-body-2", "fore-alloy": "fore-body-3",
        "aft-white": "aft-body-1", "aft-charcoal": "aft-body-2", "aft-alloy": "aft-body-3", "aft-red": "aft-body-4"}
# AMS slots = kit 3mf filament order (air/a3/kit-b15.gcode.3mf project_settings filament_colour), Bambu PLA Basic
SLOTS = {"white": (1, "#F3F1E9", 0.55), "charcoal": (2, "#383C42", 0.60), "alloy": (3, "#A9ADB2", 0.45), "red": (4, "#CF263B", 0.55)}
MATS = {c: dict(name="AMS%d %s %s" % (s, c, hx), slot=s, colour=c, hex=hx, roughness=rg) for c, (s, hx, rg) in SLOTS.items()}
I4 = np.eye(4).tolist()
_sha = {}


def sha(p):
    p = str(p)
    if p not in _sha:
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for b in iter(lambda: f.read(1 << 22), b""):
                h.update(b)
        _sha[p] = h.hexdigest()
    return _sha[p]


STLDT = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
_stl = {}


def stl_counts(p):
    """Binary STL facets, and the triangles Blender's STL importer drops: 'degenerate' = two corners at exactly the same
    position (or non-finite), 'duplicate' = same welded vertex set as an earlier triangle. tris_expected = what the mesh keeps.
    verts_expected = welded positions of ALL finite triangles: the importer welds every corner before it drops a degenerate
    triangle, so a corner used only by dropped triangles stays as a loose vertex (kit print Fuselage-fore-1: 8 such corners)."""
    p = str(p)
    if p in _stl:
        return _stl[p]
    with open(p, "rb") as f:
        head = f.read(84)
    n = struct.unpack("<I", head[80:84])[0]
    assert 84 + 50 * n == os.path.getsize(p), "not a binary STL: " + p
    v = np.fromfile(p, dtype=STLDT, offset=84, count=n)["v"].astype(np.float32) + np.float32(0)  # -0.0 -> +0.0
    ok = np.isfinite(v).all(axis=(1, 2))
    same = lambda i, j: (v[:, i] == v[:, j]).all(axis=1)
    valid = ok & ~(same(0, 1) | same(0, 2) | same(1, 2))
    pos, idx = np.unique(v[ok].reshape(-1, 3), axis=0, return_inverse=True)
    tri = np.sort(idx.reshape(-1, 3)[valid[ok]], axis=1)
    ntri = len(np.unique(tri, axis=0))
    _stl[p] = dict(stl_facets=int(n), degenerate=int(n - valid.sum()), duplicate=int(valid.sum() - ntri), tris_expected=int(ntri),
                   verts_expected=int(len(pos)))
    return _stl[p]


def rel(p):
    return os.path.relpath(p, R)


objs = []


REFS = "--refs" in sys.argv
# kit rows (kit_rows.py): body-frame reference (resolved path) -> the kit print part registered into the body frame
KR = {} if REFS else {str((R / r["body_ref"]).resolve()): r for r in json.loads((OUT / "kit-rows.json").read_text())["rows"]}


def add(scene, name, path, colour, T, group):
    path = Path(path)
    ref = dict(body_ref=rel(path), body_ref_sha256=sha(path))
    if not REFS:
        k = KR.get(str(path.resolve()))
        assert k, ("no kit row for this body-frame reference (every object must come from the kit)", name, scene, rel(path))
        assert name in k["parts"] and k["ok"], (name, k["parts"], k["ok"])
        path = R / k["registered"]
        ref.update(print_part=k["print"], print_sha256=k["print_sha256"], kit_row=k["registered"])
    objs.append(dict(scene=scene, object=name + " [" + scene + "]", part=name, group=group, mesh=path.stem, stl=rel(path),
                     sha256=sha(path), source_path=str(path), source_sha256=sha(path),
                     **stl_counts(path), colour=colour, material=MATS[colour]["name"], matrix_world=T, **ref))


for scene in ("Stand", "Table"):
    for p in MAN["parts"]:
        if p["group"] != "airframe":
            continue
        if p["name"] in BODY:
            b = BODY[p["name"]]
            path = Path(SWAP[b]["new"]) if b in SWAP else AIR / (b + ".stl")
        elif p["name"] in SWAP:
            path = Path(SWAP[p["name"]]["new"])
        else:
            path = Path(p["path"])
        add(scene, p["name"], path, p["colour"], POSE["T_air"] if scene == "Stand" else I4, "airframe")
    for fn in sorted(os.listdir(GEAR)):
        if not fn.endswith(".stl"):
            continue
        part, ps, c = fn[:-4].split("__")
        if ps not in ("fixed", "hang" if scene == "Stand" else "table"):
            continue
        T = I4
        if scene == "Stand":
            T = POSE["T_bogie"][part[:2]] if "bogie" in part else POSE["T_air"]
        add(scene, part + "-" + c, GEAR / fn, c, T, "gear")
    if scene == "Stand":
        add(scene, IN["stand_obj"], STAND, "white", POSE["T_stand"], "stand")

if REFS:
    (OUT / "display-refs.json").write_text(json.dumps(dict(note="every kit object of the display blend with its body-frame reference (mk_display_inputs.py --refs)",
                                                           objects=[{k: o[k] for k in ("scene", "object", "part", "group", "colour", "body_ref", "body_ref_sha256")}
                                                                    for o in objs]), indent=1))
    print("REFS", len(objs), "objects,", len({o["body_ref"] for o in objs}), "body-frame references -> display-refs.json")
    sys.exit(0)
VIEWS = [("side626", "Stand", "View 1 stand side (626d075 camera)"), ("gear626", "Stand", "View 2 main gear (626d075 liftoff zoom)"),
         ("gearside", "Stand", "View 2b main gear port side ortho"), ("q34low", "Stand", "View 3 stand 3-4 low front-left"),
         ("table", "Table", "View 4 table side pitch 0")]
cams = []
B14C = R / IN["cams_b14"]
B14CAMS = json.loads(B14C.read_text())
for k, scene, nm in VIEWS:
    c = CAMS[k]
    for f in ("type", "location", "rotation_euler_deg", "lens", "ortho_scale", "shift", "res"):
        assert c[f] == B14CAMS[k][f], ("camera differs from the b14 cameras", k, f)
    cams.append(dict(key=k, scene=scene, name=nm, file=c["file"], type=c["type"], location=c["location"],
                     rotation_euler_deg=c["rotation_euler_deg"], lens=c["lens"], ortho_scale=c["ortho_scale"], shift=c["shift"], res=c["res"],
                     source_path=str(B14C), source_sha256=sha(B14C)))
SELF = Path(__file__).resolve()
lights = []
FLOOR = dict(note="no display floor in the publish blend (kit meshes and cameras only)", objects=[])
# source check: every kit source file must be a verified row of data/n11-input-shas.json (re-hashed now, sha equal)
PUB = OUT.parents[3]
EXPH = {}
for r in json.loads((PUB / IN["input_shas"]).read_text())["rows"]:
    if r["ok"] and r["path"].endswith(".stl") and not r["role"].startswith("INFO"):
        EXPH[str(Path(r["path"]).resolve())] = (r["sha256"], "%s [%s]" % (r["record"], r["role"]))
SRC = {}
for o in objs:
    k = str(Path(o["source_path"]).resolve())
    if k in SRC:
        continue
    eh = EXPH.get(k)
    SRC[k] = dict(file=rel(k), sha256=o["source_sha256"], expected=eh[0] if eh else None, against=eh[1] if eh else None,
                  ok=bool(eh) and eh[0] == o["source_sha256"])
bad = [s for s in SRC.values() if not s["ok"]]
assert not bad, ("source hash check FAILED", bad)
src_by = {}
for s in SRC.values():
    k = s["against"].split(" [")[0]
    src_by[k] = src_by.get(k, 0) + 1
(OUT / "source-check.json").write_text(json.dumps(dict(n_sources=len(SRC), by_list=src_by, all_ok=not bad, sources=sorted(SRC.values(), key=lambda s: s["file"])), indent=1))
print("SOURCE CHECK", len(SRC), "unique STLs re-hashed:", src_by, "-> PASS")
COLLS = {"airframe": "airframe " + IN["airframe_label"], "gear": "gear " + IN["gear_label"], "stand": "stand " + IN["stand_obj"].replace("stand-", "")}
D = dict(R=str(R), out_blend=IN["out_blend"], pitch_world=POSE["pitch_world"], materials=list(MATS.values()),
         objects=objs, cameras=cams, lights=lights, floor=FLOOR, collections=COLLS,
         world=dict(name="Views world", color=[0.93, 0.93, 0.93]),
         render=dict(engine="BLENDER_WORKBENCH", look="repo views AMS: MATERIAL colour, studio paint.sl, cavity BOTH, shadows off, AgX, aa 16",
                     view_transform="AgX", aa="16", studio_light="paint.sl"),
         active_scene="Stand",
         counts={s: sum(1 for o in objs if o["scene"] == s) for s in ("Stand", "Table")})
(OUT / "display-inputs.json").write_text(json.dumps(D, indent=1))
# objects-manifest.json: every object the blend must hold (kit meshes + cameras), nothing else
OM = []
for o in objs:
    OM.append(dict(scene=[o["scene"]], name=o["object"], type="MESH", role="kit", source_file=o["source_path"], source_sha256=o["source_sha256"],
                   tris=o["tris_expected"], stl_facets=o["stl_facets"], stl_dropped_by_importer=o["degenerate"] + o["duplicate"],
                   material=o["material"], ams_slot=MATS[o["colour"]]["slot"]))
for c in cams:
    OM.append(dict(scene=[c["scene"]], name=c["name"], type="CAMERA", role="camera " + c["key"] + " -> " + c["file"], source_file=c["source_path"],
                   source_sha256=c["source_sha256"], tris=0, material=None, ams_slot=None))
for l in lights:
    OM.append(dict(scene=["Stand", "Table"], name=l["name"], type="LIGHT", role="sun light (render light rig)", source_file=l["source_path"],
                   source_sha256=l["source_sha256"], tris=0, material=None, ams_slot=None))
(OUT / "objects-manifest.json").write_text(json.dumps(dict(
    note="every object in AirbusA380.blend: scene(s), name, source file + sha256 (also stored on the object as custom properties source_path / "
         "source_sha256), tri count (kit: STL facets minus the zero-area/duplicate facets Blender's STL importer drops) and material (AMS slot)",
    blend=IN["out_blend"], n_objects=len(OM), objects=OM), indent=1))
print("kit objects", D["counts"], "unique STLs", len({o["stl"] for o in objs}), "cameras", len(cams), "lights", len(lights), "floor objects", len(FLOOR["objects"]))
