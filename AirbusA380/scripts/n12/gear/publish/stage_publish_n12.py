"""N12 gear display publish staging (PY stage_publish_n12.py <OUT> [--no-render]), run from scripts/n12/gear/publish after the blend,
verify, controls, kit_match, the G-BOGIE-DIR / G-TAILSTRIKE blend readers, the views, the PnP photo-pair renders and the boards. Writes
OUT/manifest.json (every input path + sha, the blend, gate verdicts, views, boards, the N11 re-render identity check, kit match, issues),
then OUT/publish-files.txt and OUT/SHA256SUMS (every listed file except SHA256SUMS itself). Not published (listed in the manifest): the N11
re-renders under views/n12/_src/n11 (reproducible from the N11 blend) and display-geo.npz."""
import glob, hashlib, json, os, re, sys, time, zipfile

import numpy as np
from PIL import Image

OUT = os.path.abspath(sys.argv[1])
NOREN = "--no-render" in sys.argv
SKIP = "skipped (--no-render dry run)"
W = os.path.dirname(os.path.abspath(__file__))
WR = os.path.relpath(W, OUT)
J = lambda f: json.load(open(os.path.join(W, f)))
inp = J("inputs.json")
R = inp["R"]
GIT11 = str(__import__("pathlib").Path(inp["n11_publish_sums"]).parents[3])
EXCLUDE_PREFIX = ("views/n12/_src/n11/",)
EXCLUDE = {WR + "/display-geo.npz", "SHA256SUMS", "publish-files.txt", ".DS_Store"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def rel(p):
    return p.replace(R.rstrip("/") + "/", "")


def line(f, pat, d=W):
    for s in open(os.path.join(d, f), errors="ignore"):
        if re.search(pat, s):
            return s.strip()
    raise SystemExit("missing evidence line %r in %s" % (pat, f))


def lines(f, pat):
    return [s.strip() for s in open(os.path.join(W, f), errors="ignore") if re.search(pat, s)]


blend = os.path.join(OUT, "AirbusA380.blend")
bsha = sha(blend)
dv, ov, pose = J("display-verify.json"), J("objects-verify.json"), J("pose.json")
assert dv["sha256"] == bsha and dv["verdict"] == "PASS" and ov["verdict"] == "PASS" and ov["controls_all_caught"], "blend evidence stale or failing"
rows = json.load(open(os.path.join(OUT, inp["input_shas"])))
assert rows["bad"] == 0


recheck = []
for r in rows["rows"]:
    if r["role"].startswith("print-set handoff row = "):
        # a handoff row, not a file: its STL sha must still head a row of that handoff (the file itself is rechecked by its own row)
        if not re.search(r"^%s  \S+\.stl  " % r["sha256"], open(r["path"]).read(), re.M):
            recheck.append(r["role"])
        continue
    got = sha(r["path"])
    if got != r["sha256"]:
        pl = set()
        if zipfile.is_zipfile(r["path"]):
            with zipfile.ZipFile(r["path"]) as z:
                pl = {hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}
        if r["sha256"] not in pl:
            recheck.append(r["role"])
assert not recheck, recheck

S = os.path.join(R, inp["b10s2_dir"])
gs = next(p for p in (os.path.join(S, "gates-sock.json"), os.path.join(S, "gates/gates-sock.json")) if os.path.exists(p))
gsh = json.load(open(gs))["sha"]
stand_obj = [o for o in J("display-inputs.json")["objects"] if o["group"] == "stand"]
assert stand_obj and all(o["body_ref_sha256"] == gsh["stand_body_stl"] for o in stand_obj), [o["body_ref_sha256"] for o in stand_obj]

# N11 re-render identity: the N11 blend copy rendered with this render_views.py equals the N11 published views (git AirbusA380/views)
S11 = os.path.join(OUT, "views/n12/_src/n11")
ident = {}
for p in ([] if NOREN else sorted(glob.glob(os.path.join(S11, "*.png")))):
    name = os.path.relpath(p, S11)
    pub = os.path.join(GIT11, "views", name)
    if os.path.exists(pub):
        a, b = (np.asarray(Image.open(x).convert("RGB"), dtype=np.int16) for x in (p, pub))
        ident[name] = int(np.abs(a - b).max()) if a.shape == b.shape else "size %s != %s" % (a.shape, b.shape)
    else:
        ident[name] = "no published N11 view (re-render only)"
compared = {k: v for k, v in ident.items() if isinstance(v, int)}
assert NOREN or (compared and all(v == 0 for v in compared.values())), compared
if NOREN:
    ident = SKIP

sh = {"n11": json.load(open(inp["n11_stand_heights"])), "n12": J("stand-heights-n12.json")}
views = sorted(os.path.relpath(p, OUT) for p in glob.glob(os.path.join(OUT, "views/*.png")))
if NOREN:
    boards, bj = [], dict(boards=[], g_vis=SKIP, pnp=SKIP)
else:
    bj = json.load(open(os.path.join(OUT, "views/n12/boards.json")))
    boards = ["views/n12/" + b for b in bj["boards"]]
    on_disk = sorted(os.path.relpath(p, OUT) for p in glob.glob(os.path.join(OUT, "views/n12/*.png")))
    assert on_disk == sorted(boards), (on_disk, boards)
    assert len(views) == 49, len(views)
km = open(os.path.join(OUT, "kit-match.txt")).read().splitlines()
kmj = json.load(open(os.path.join(OUT, "data/kit-match.json")))
assert km[0].split()[0] == kmj["overall"] and any(l.startswith("KIT-MATCH " + kmj["overall"]) for l in km), (km[0][:80], kmj["overall"])
km_fail = {r["object"].rsplit(" [", 1)[0] for r in kmj["rows"] if not r["ok"]}
assert kmj["overall"] == "PASS" and not km_fail and len(kmj["rows"]) == 115, ("kit-match must PASS on the exact kit, no exceptions", km_fail)
assert kmj["kit_sha256"] == inp["kit_sha256"], (kmj["kit_sha256"], inp["kit_sha256"])
krj = J("kit-rows.json")
assert krj["verdict"] == "PASS" and krj["kit_sha256"] == inp["kit_sha256"]
krl = [l.strip() for l in open(os.path.join(W, "kit-rows.txt")) if l.strip()]
bd = line("g_bogie_dir.log", r"^G-BOGIE-DIR ")
assert bd.endswith("-> PASS"), bd
ts = line("g_tailstrike.log", r"^G-TAILSTRIKE ")
for f in ("DISCLOSURE-kitmatch.md", "README-rebuild.md", WR + "/final_run_n12.sh"):
    assert os.path.exists(os.path.join(OUT, f)), f

man = {
    "what": "A380 1:200 N12 gear display blend + views, staged for the gear builder's publish (not committed)",
    "staged": time.strftime("%Y-%m-%d %H:%M"),
    "out": OUT,
    "blend": {"path": "AirbusA380.blend", "sha256": bsha, "size_bytes": os.path.getsize(blend), "blender": dv["blender"],
              "scenes": {"Stand": "pitch %.3f deg on stand %s, bogies at the deposited hang (handoff/hang.json seats + throw) (opens here)"
                                  % (pose["pitch_world"], os.path.basename(S)),
                         "Table": "pitch 0, bogies flat, 22 tyres down"},
              "opens_in": dv["context_scene"], "objects": ov["n_objects"], "mesh_objects": dv["n_mesh_objects"], "meshes": dv["n_meshes"],
              "materials": dv["materials"], "kit_tris": dv["total_tris"], "stl_facets": dv["total_stl_facets"], "stl_dropped_by_importer": dv["total_stl_dropped"]},
    "supersedes": inp["supersedes"],
    "candidates": {"airframe": inp["airframe_label"] + " - " + inp["ship_set"], "stand": inp["stand_label"], "gear": inp["gear_label"]},
    "kit": {"file": inp["kit"], "sha256": inp["kit_sha256"], "mode": inp["kit_mode"], "handoff": inp["kit_handoff"], "stl_dir": inp["kit_stl_dir"],
            "tag": inp["kit_tag"], "description": inp["kit_desc"]},
    "kit_rows": {"what": "every kit object of the blend = its print STL registered rigidly into the body frame (the blend and views show exactly "
                         "what prints)", "dir": inp["kitrows_dir"],
                 "evidence": [WR + "/kit_rows.py", WR + "/kit-rows.json", WR + "/kit-rows.txt"], "gate": krl[-1],
                 "controls": [l for l in krl if l.startswith("CONTROL")],
                 "same_and_differs": [l for l in krl if l.startswith(("SAME", "DIFFERS", "HANDOFF", "NOTE"))]},
    "disclosure": "DISCLOSURE-kitmatch.md",
    "rebuild": {"readme": "README-rebuild.md", "driver": WR + "/final_run_n12.sh",
                "command": "bash n12/gear/scripts/n12/gear/publish/final_run_n12.sh --stand %s --p3 <kit-b18|P3 sliced.3mf[:plate]> [--pitch P --pitch-src TXT] [--kit KIT STLDIR HANDOFF] [--out DIR]" % inp["b10s2_dir"]},
    "render": SKIP if NOREN else "rendered",
    "pitch": {"stand_deg": pose["pitch_world"], "source": inp["pitch_source"], "gates_sock": rel(gs), "gates_sock_sha256": sha(gs),
              "stand_sha_record": gsh, "stand_fit_pitch": pose["stand_fit_pitch"], "stand_fit_resid_mm": pose["stand_fit_resid_mm"]},
    "theta_w_stand": {"blend": dv["stand_theta_w"], "hang_check": line("prep_pose.log", r"^HANG CHECK"), "check": line("prep_pose.log", r"^THETA CHECK"),
                      "controls": lines("prep_pose.log", r"^CONTROL")},
    "gates": {
        "input_shas": line("verify_inputs.log", r"^INPUT SHA CHECK"),
        "verify_display": line("verify_display.log", r"^VERIFY "),
        "g_blend_clean": line("verify_display_post.log", r"^G-BLEND-CLEAN"),
        "g_blend_clean_detail": dv["g_blend_clean"],
        "table": line("verify_display_post.log", r"^TABLE tyres"),
        "stand_check": {"ok": J("stand-check.json")["ok"], "pose_T_stand_vs_fit_maxdiff": J("stand-check.json")["pose_T_stand_vs_fit_maxdiff"]},
        "blend_sha_line": line("verify_display_post.log", r"^BLEND "),
        "verify_objects": line("verify_objects.log", r"^VERIFY-OBJECTS"),
        "negative_controls_saved_blend": lines("run_controls.log", r"^CONTROL"),
        "negative_controls_in_memory": lines("verify_objects.log", r"^CONTROL"),
        "g_bogie_dir": lines("g_bogie_dir.log", r"^(GATE|CONTROL|CHECK|G-BOGIE-DIR)"),
        "g_tailstrike": lines("g_tailstrike.log", r"^(GATE|CONTROL|CHECK|REPOSE|GAP|SWEEP|INFO|G-TAILSTRIKE)"),
        "g_starter": lines("g_starter.log", r"^(CHECK|GATE|CONTROL|BOARD|G-STARTER)") if os.path.exists(os.path.join(W, "g_starter.log")) else SKIP,
        "kit_plates": lines("kit_plates.log", r"^(PLATE|BYTE-ID|CONTROL|KIT-PLATES)") if os.path.exists(os.path.join(W, "kit_plates.log")) else "not run (no conductor pack beside the kit)",
    },
    "stand_heights_mm": {"blend_design": {k: {"stand": v["stand"], "base_top": v["base_top"], "M_above_base_top": v["M_above_base_top"],
                                              "lowest_main_tyre": v["lowest_main_tyre"], "lowest_nose_tyre": v["lowest_nose_tyre"]} for k, v in sh.items()},
                         "n12_minus_n11": round(sh["n12"]["M_above_base_top"] - sh["n11"]["M_above_base_top"], 3)},
    "views": {"n": len(views), "files": views, "cameras": "views/render-cams.json (the N11 publish cameras; the owner gearside / gear626 cameras follow the aircraft: raised by M world z %.3f - 51.000 (N10 s2c) = %+.3f, M %.3f above the base top %.3f; N11 the same)" % (sh["n12"]["M_world"][2], sh["n12"]["M_world"][2] - 51.0, sh["n12"]["M_above_base_top"], sh["n12"]["base_top"]),
              "renderer": "Workbench, shadows off (grey + AMS colours)"},
    "boards": {"n": len(boards), "files": boards, "g_vis": bj.get("g_vis"), "g_tailstrike": bj.get("g_tailstrike"), "pnp": bj.get("pnp"), "checks": bj.get("checks"), "notes": bj.get("notes"), "proportions": SKIP if NOREN else {k: WR + "/proportions-%s.json" % k for k in ("n12", "n11")}},
    "n11_rerender_identity": {"what": "N11 published blend 0f02364e (n12/gear/step0 copy) rendered read-only with this render_views.py into views/n12/_src/n11 "
                                      "(not published); max per-channel pixel difference vs the N11 published view (git AirbusA380/views)", "max_diff": ident},
    "kit_match": {"file": "kit-match.txt", "json": "data/kit-match.json", "overall": kmj["overall"], "status": km[0], "checked": km[1],
                  "geometry_diffs": [l for l in km if l.startswith("GEOMETRY DIFF")], "controls": [l for l in km if l.startswith("CONTROL")],
                  "verdict": next(l for l in km if l.startswith("KIT-MATCH"))},
    "inputs": [{"role": r["role"], "path": rel(r["path"]), "sha256": r["sha256"], "record": r["record"], "ok": r["ok"]} for r in rows["rows"]],
    "staged_not_published": ["views/n12/_src/n11/** (N11 re-renders for the boards; reproducible from the N11 blend)", WR + "/display-geo.npz (verify intermediate)"],
    "issues": [
        "%s %s: %s. Supersedes: %s." % (inp["kit_tag"], inp["kit_sha256"][:8], inp["kit_desc"], inp["supersedes"]),
        "Pitch %.3f = %s." % (pose["pitch_world"], inp["pitch_source"]),
        "%s. Every blend object is its %s print STL registered rigidly into the body frame (%s; %s)." % (
            next(l for l in km if l.startswith("KIT-MATCH")), os.path.basename(inp["kit_stl_dir"]), inp["kitrows_dir"], krl[-1]),
        "G-TAILSTRIKE: " + ts,
    ],
}
json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)

files = []
for dp, dn, fn in os.walk(OUT):
    for f in fn:
        r = os.path.relpath(os.path.join(dp, f), OUT)
        if r in EXCLUDE or os.path.basename(r) == ".DS_Store" or r.startswith(EXCLUDE_PREFIX) or "/blendcheck/" in "/" + r and r.endswith(".blend"):
            continue
        files.append(r)
files = sorted(files, key=lambda s: (s.count("/") > 0, s))
open(os.path.join(OUT, "publish-files.txt"), "w").write("\n".join(files + ["publish-files.txt", "SHA256SUMS"]) + "\n")
with open(os.path.join(OUT, "SHA256SUMS"), "w") as f:
    for r in files + ["publish-files.txt"]:
        f.write("%s  %s\n" % (sha(os.path.join(OUT, r)), r))
print("STAGE blend", bsha, "| views", len(views), "| boards", len(boards), "| listed", len(files) + 2, "| SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS")))
print("N11 re-render identity:", ident if isinstance(ident, str) else {k: v for k, v in ident.items()})
