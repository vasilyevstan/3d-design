"""PUBLISH (kit-b15G: f139c airframe, r9e prod gear, b10 s2c stand; no display floor, no lights, Workbench AMS look; every source re-hashed against air/a3/SHA256SUMS-b15G, the r9e SHA256SUMS or the owner/final manifest). Was: B14-r9d AMS display blend, step 1 (stand-env python): the kit list for N10-display.blend.
Reads inputs.json (f136j dir, b10 s2c dir, gear r9/d prod), pose.json (T_air / T_stand / T_bogie at the S-AXIS pitch) and cams.json
(the b14-r9d render cameras); writes display-inputs.json = every kit object (scene, name, STL, sha256, facets, AMS slot, matrix), the
cameras, the light rig and the one non-kit 'Display floor' (the render pipeline's floor plane: 6000 mm, #17181B, roughness 0.5, at
(180, 0, zfloor - 0.01) with zfloor = 0 on the stand and the lowest charcoal gear z in the table pose, as render_b14r9d.py).
build_display.py instantiates exactly this list; verify_display.py checks the saved blend against it."""
import hashlib, json, os, struct
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent
IN = json.loads((OUT / "inputs.json").read_text())
R = Path(IN["R"])
POSE = json.loads((OUT / "pose.json").read_text())
CAMS = json.loads((OUT / "cams.json").read_text())
MAN = json.loads((R / "air/a3/blend/manifest-b14pre.json").read_text())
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
    position (or non-finite), 'duplicate' = same welded vertex set as an earlier triangle. tris_expected = what the mesh keeps."""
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
    c = v[valid].reshape(-1, 3)
    pos, idx = np.unique(c, axis=0, return_inverse=True)
    tri = np.sort(idx.reshape(-1, 3), axis=1)
    ntri = len(np.unique(tri, axis=0))
    _stl[p] = dict(stl_facets=int(n), degenerate=int(n - valid.sum()), duplicate=int(valid.sum() - ntri), tris_expected=int(ntri),
                   verts_expected=int(len(pos)))
    return _stl[p]


def rel(p):
    return os.path.relpath(p, R)


objs = []


def add(scene, name, path, colour, T, group):
    path = Path(path)
    objs.append(dict(scene=scene, object=name + " [" + scene + "]", part=name, group=group, mesh=path.stem, stl=rel(path),
                     sha256=sha(path), source_path=str(path), source_sha256=sha(path),
                     **stl_counts(path), colour=colour, material=MATS[colour]["name"], matrix_world=T))


for scene in ("Stand", "Table"):
    for p in MAN["parts"]:
        if p["group"] != "airframe":
            continue
        path = AIR / (BODY[p["name"]] + ".stl") if p["name"] in BODY else Path(p["path"])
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

VIEWS = [("side626", "Stand", "View 1 stand side (626d075 camera)"), ("gear626", "Stand", "View 2 main gear (626d075 liftoff zoom)"),
         ("gearside", "Stand", "View 2b main gear port side ortho"), ("q34low", "Stand", "View 3 stand 3-4 low front-left"),
         ("table", "Table", "View 4 table side pitch 0")]
cams = []
B14C = R / "gear/owner/b14/cams.json"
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
# source check: every kit source file hash = the b15G list (air/a3/SHA256SUMS-b15G), else the r9e SHA256SUMS (gear), else owner/final (unchanged)
EXPH = {}
for ln in (R / IN["b15g_sums"]).read_text().splitlines():
    h, f = ln.split(None, 1)
    f = f.strip().lstrip("*")
    for base in (R / "air/a3", R / "air"):
        if (base / f).exists():
            EXPH[str((base / f).resolve())] = (h, "b15G " + IN["b15g_sums"])
            break
for ln in (R / IN["gear_sums"]).read_text().splitlines():
    h, f = ln.split(None, 1)
    q = (R / IN["gear_sums"]).parent / f.strip().lstrip("*")
    EXPH.setdefault(str(q.resolve()), (h, "r9e " + IN["gear_sums"]))
for o in json.loads((R / "gear/owner/final/objects-manifest.json").read_text())["objects"]:
    if o["type"] == "MESH" and o.get("source_file") and o["source_file"].endswith(".stl"):
        EXPH.setdefault(str(Path(o["source_file"]).resolve()), (o["source_sha256"], "owner/final objects-manifest (unchanged since b14-r9d)"))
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
    src_by[s["against"].split()[0]] = src_by.get(s["against"].split()[0], 0) + 1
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
    note="every object in N10-display.blend: scene(s), name, source file + sha256 (also stored on the object as custom properties source_path / "
         "source_sha256), tri count (kit: STL facets minus the zero-area/duplicate facets Blender's STL importer drops) and material (AMS slot)",
    blend=IN["out_blend"], n_objects=len(OM), objects=OM), indent=1))
print("kit objects", D["counts"], "unique STLs", len({o["stl"] for o in objs}), "cameras", len(cams), "lights", len(lights), "floor objects", len(FLOOR["objects"]))
