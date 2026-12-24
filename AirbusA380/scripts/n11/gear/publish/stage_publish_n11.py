"""N11 gear display publish staging (PY stage_publish_n11.py <OUT>), run from scripts/n11/gear/publish after the blend, verify, controls,
views, boards, the critic pair (make_critic_pair.py), render_shadow.py + shadow_lum.py and kit_match.py. Writes OUT/manifest.json (every
input path + sha, the blend, gate verdicts, views, the 6 boards, the critic pair, the N10 re-render identity check, kit match, issues), then
OUT/publish-files.txt and OUT/SHA256SUMS (the N10 publish layout: every listed file except
SHA256SUMS itself). Not published (listed in the manifest): the N10 re-renders under views/n11/_src/n10 (incl. the N10 rear-ams-shadow)
and display-geo.npz."""
import glob, hashlib, json, os, re, sys, time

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
EXCLUDE_PREFIX = ("views/n11/_src/n10/",)
EXCLUDE = {WR + "/display-geo.npz", "SHA256SUMS", "publish-files.txt", ".DS_Store"}


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def rel(p):
    return p.replace(R.rstrip("/") + "/", "")


def line(f, pat):
    for i, s in enumerate(open(os.path.join(W, f), errors="ignore"), 1):
        if re.search(pat, s):
            return s.strip()
    raise SystemExit("missing evidence line %r in %s" % (pat, f))


blend = os.path.join(OUT, "AirbusA380.blend")
bsha = sha(blend)
dv, ov, pose = J("display-verify.json"), J("objects-verify.json"), J("pose.json")
assert dv["sha256"] == bsha and dv["verdict"] == "PASS" and ov["verdict"] == "PASS" and ov["controls_all_caught"], "blend evidence stale or failing"
rows = json.load(open(os.path.join(OUT, "data/n11-input-shas.json")))
assert rows["bad"] == 0
def row_sha(r):
    m = re.search(r"(plate_\d+\.gcode)", r["role"])
    if m and r["path"].endswith(".3mf"):
        import zipfile
        with zipfile.ZipFile(r["path"]) as z:
            return hashlib.sha256(z.read("Metadata/" + m.group(1))).hexdigest()
    return sha(r["path"])


recheck = [r for r in rows["rows"] if row_sha(r) != r["sha256"]]
assert not recheck, recheck

gs = os.path.join(R, "n11/air/b10/s3c/gates/gates-sock.json")
gsl = open(gs).read().splitlines()
stand_obj = [o for o in J("display-inputs.json")["objects"] if o["group"] == "stand"]
assert all(o["body_ref_sha256"] in gsl[6] for o in stand_obj) and "pitch_world" in gsl[19] and "14.88" in gsl[19], (gsl[6], gsl[19])

# N10 re-render identity: the N10 blend rendered with this render_views.py equals the published N10 views
N10V = os.path.join(R, inp["n10_publish"], "views")
S10 = os.path.join(OUT, "views/n11/_src/n10")
ident = {}
for p in ([] if NOREN else sorted(glob.glob(os.path.join(S10, "*.png")) + glob.glob(os.path.join(S10, "n11/_src/*.png")))):
    name = os.path.relpath(p, S10)
    pub = os.path.join(N10V, "n10/_src", os.path.basename(p)) if name.startswith("n11/_src/") else os.path.join(N10V, name)
    if os.path.exists(pub):
        a, b = (np.asarray(Image.open(x).convert("RGB"), dtype=np.int16) for x in (p, pub))
        ident[name] = int(np.abs(a - b).max()) if a.shape == b.shape else "size %s != %s" % (a.shape, b.shape)
    else:
        ident[name] = "no published N10 view (re-render only)"
compared = {k: v for k, v in ident.items() if isinstance(v, int)}
assert NOREN or (compared and all(v == 0 for v in compared.values())), compared
if NOREN:
    ident = SKIP

sh = {k: J("stand-heights-%s.json" % k) for k in ("n10", "n11")}
GATE = dict(n10=dict(belly_at_M=48.19, lowest_main_tyre=34.37, src="n10/air/b10/gates-s2c-r9d/gate-lines-world.txt line 18 (S-HEIGHT, s2c, deposited base top 2.960)"),
            n11=dict(belly_at_M=55.27, lowest_main_tyre=41.46, binds="G-STAND-PROP belly [54.5, 56.5], tyre >= 40.5",
                     src="n11/air/b10/s3c-gates-world.log line 18 (S-HEIGHT, s3c, deposited base top 2.960) = s3c/glift3-d9.log with the d9 gear"))
views = sorted(os.path.relpath(p, OUT) for p in glob.glob(os.path.join(OUT, "views/*.png")))
BOARDS = ["626d075-vs-N10-vs-N11-side.png", "N10-vs-N11-tail.png", "N10-vs-N11-gear.png", "stand-vs-table.png", "stand-height-N10-vs-N11.png",
          "rear-low-bogie-closeup.png"]
boards = ["views/n11/" + b for b in BOARDS]
if NOREN:
    boards, cp, critic_boards, critic_frames = [], dict(pairs=[]), [], []
else:
    cp = J("critic-pair.json")
    critic_boards = [p["board"] for p in cp["pairs"]]
    critic_frames = [f for p in cp["pairs"] for f in p["frames"]]
    assert cp["ok"] and all(p["paste_diff"] == [0, 0] for p in cp["pairs"]), cp
    on_disk = sorted(os.path.relpath(p, OUT) for p in glob.glob(os.path.join(OUT, "views/n11/*.png")) + glob.glob(os.path.join(OUT, "views/n11/critic/*.png")))
    assert on_disk == sorted(boards + critic_boards + critic_frames), on_disk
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
assert os.path.exists(os.path.join(OUT, "DISCLOSURE-kitmatch.md"))
assert os.path.exists(os.path.join(OUT, "README-rebuild.md")) and os.path.exists(os.path.join(OUT, "scripts/n11/gear/tools/final_run.sh"))
if NOREN:
    shl = ""
    shj = dict(render=SKIP, t7_bore_n11=SKIP, mean_luma=SKIP, n10_same_pixels=SKIP, shadows_off_identity_max_diff=SKIP, negative_control=SKIP)
else:
    shl = open(os.path.join(W, "shadow_lum.log")).read()
    assert re.search(r"^SHADOWS-OFF IDENTITY .* -> PASS$", shl, re.M) and re.search(r"^CONTROL N10 mesh bore finder: .*NEGATIVE CONTROL OK\)$", shl, re.M), shl
    shj = J("rear-ams-shadow.json")
    assert shj["shadows_off_identity_max_diff"] == {"N11": 0, "N10": 0} and shj["negative_control"]["ok"]
    assert os.path.exists(os.path.join(OUT, "views/rear-ams-shadow.png")) and os.path.exists(os.path.join(OUT, "views/n11/_src/n10/rear-ams-shadow.png"))

man = {
    "what": "A380 1:200 N11 gear display blend + views, staged for the gear builder's publish (not committed)",
    "staged": time.strftime("%Y-%m-%d %H:%M"),
    "out": OUT,
    "blend": {"path": "AirbusA380.blend", "sha256": bsha, "size_bytes": os.path.getsize(blend), "blender": dv["blender"],
              "scenes": {"Stand": "pitch %.2f deg on stand b10 s3c, bogies rear-low on the d9 seat-solved stops (opens here)" % pose["pitch_world"],
                         "Table": "pitch 0, bogies flat, 22 tyres down"},
              "opens_in": dv["context_scene"], "objects": ov["n_objects"], "mesh_objects": dv["n_mesh_objects"], "meshes": dv["n_meshes"],
              "materials": dv["materials"], "kit_tris": dv["total_tris"], "stl_facets": dv["total_stl_facets"], "stl_dropped_by_importer": dv["total_stl_dropped"]},
    "supersedes": inp["supersedes"],
    "candidates": {"airframe": inp["airframe_label"] + " - " + inp["ship_set"], "stand": inp["stand_label"], "gear": inp["gear_label"]},
    "kit": {"file": inp["kit"], "sha256": inp["kit_sha256"], "handoff": inp["kit_handoff"], "stl_dir": inp["kit_stl_dir"], "tag": inp["kit_tag"],
            "description": inp["kit_desc"]},
    "kit_rows": {"what": "every kit object of the blend = its kit print STL registered rigidly into the body frame (conductor decision: the blend "
                         "and views show exactly what prints)", "dir": inp["kitrows_dir"],
                 "evidence": [WR + "/kit_rows.py", WR + "/kit-rows.json", WR + "/kit-rows.txt"], "gate": krl[-1],
                 "controls": [l for l in krl if l.startswith("CONTROL")],
                 "same_and_differs": [l for l in krl if l.startswith(("SAME", "DIFFERS", "HANDOFF", "NOTE"))]},
    "disclosure": "DISCLOSURE-kitmatch.md",
    "rebuild": {"readme": "README-rebuild.md", "driver": "scripts/n11/gear/tools/final_run.sh",
                "command": "bash n11/gear/tools/final_run.sh %s %s %s" % (rel(inp["kit"]), inp["kit_stl_dir"], inp["kit_handoff"])},
    "render": SKIP if NOREN else "rendered",
    "pitch": {"stand_deg": pose["pitch_world"], "source": inp["pitch_source"], "gates_sock_line_20": gsl[19].strip(),
              "stand_body_stl_record": "gates-sock.json line 7 " + gsl[6].strip(), "gates_sock_sha256": sha(gs),
              "stand_fit_pitch": pose["stand_fit_pitch"], "stand_fit_resid_mm": pose["stand_fit_resid_mm"]},
    "theta_w_stand": {"blend": dv["stand_theta_w"], "check": line("prep_pose.log", r"^THETA CHECK")},
    "gates": {
        "input_shas": line("verify_inputs.log", r"^INPUT SHA CHECK"),
        "verify_display": line("verify_display.log", r"^VERIFY "),
        "g_blend_clean": line("verify_display_post.log", r"^G-BLEND-CLEAN"),
        "g_blend_clean_detail": dv["g_blend_clean"],
        "table": line("verify_display_post.log", r"^TABLE tyres"),
        "stand_check": {"ok": J("stand-check.json")["ok"], "pose_T_stand_vs_fit_maxdiff": J("stand-check.json")["pose_T_stand_vs_fit_maxdiff"]},
        "blend_sha_line": line("verify_display_post.log", r"^BLEND "),
        "verify_objects": line("verify_objects.log", r"^VERIFY-OBJECTS"),
        "negative_controls_saved_blend": [s.strip() for s in open(os.path.join(W, "run_controls.log")) if s.startswith("CONTROL")],
        "negative_controls_in_memory": [s.strip() for s in open(os.path.join(W, "verify_objects.log")) if s.startswith("CONTROL")],
        "rear_ams_shadow": [s.strip() for s in shl.splitlines() if s.strip()],
    },
    "stand_heights_mm": {"blend_design": {k: {"stand": v["stand"], "base_top": v["base_top"], "M_above_base_top": v["M_above_base_top"],
                                              "lowest_main_tyre": v["lowest_main_tyre"], "lowest_nose_tyre": v["lowest_nose_tyre"]} for k, v in sh.items()},
                         "gate_deposited": GATE,
                         "n11_minus_n10": round(sh["n11"]["M_above_base_top"] - sh["n10"]["M_above_base_top"], 3)},
    "views": {"n": len(views), "files": views, "cameras": "views/render-cams.json (N10 cameras; owner gearside/gear626 raised by the stand-height change +7.080 for N11)",
              "renderer": "Workbench, shadows off (grey + AMS colours); views/rear-ams-shadow.png: rear camera, AMS colours, shadows ON (T7 bore)"},
    "rear_ams_shadow": {"file": "views/rear-ams-shadow.png", "ruling": "S3 N11-lead-fixes F5: one rear-ams render with cavity/shadow on, N10 against N11, measured mean luminance",
                        "render": shj["render"], "t7_bore_n11": shj["t7_bore_n11"], "mean_luma_srgb": shj["mean_luma"],
                        "n10_same_pixels": shj["n10_same_pixels"], "shadows_off_identity_max_diff": shj["shadows_off_identity_max_diff"],
                        "negative_control": shj["negative_control"],
                        "evidence": [WR + "/render_shadow.py", WR + "/shadow_lum.py", WR + "/rear-ams-shadow.json", WR + "/shadow_lum.log",
                                     WR + "/rear-ams-shadow-depth-n11.json", WR + "/rear-ams-shadow-depth-n10.json"]},
    "boards": {"n": len(boards), "files": boards, "sources": ["views/n11/_src/gearside-ams.png", "views/n11/_src/gear626-ams.png"]},
    "critic_pair": {"what": "tail before/after for the shape critic: N10 vs N11 at the owner tail camera ('tail'), the rear camera and the plan camera, AMS colours, "
                            "100% scale (both 1600x1000 frames pasted unscaled, same camera and resolution; paste diff 0)",
                    "boards": critic_boards, "frames": critic_frames,
                    "changed_px_gt8": {p["camera"]: p["changed_px_gt8"] for p in cp["pairs"]}, "evidence": [WR + "/make_critic_pair.py", WR + "/critic-pair.json"]},
    "n10_rerender_identity": {"what": "N10 published blend e1c8bb4f rendered read-only with this render_views.py into views/n11/_src/n10 (not published); "
                                      "max per-channel pixel difference vs the published N10 view", "max_diff": ident},
    "kit_match": {"file": "kit-match.txt", "json": "data/kit-match.json", "overall": kmj["overall"], "status": km[0], "checked": km[1],
                  "geometry_diffs": [l for l in km if l.startswith("GEOMETRY DIFF")], "controls": [l for l in km if l.startswith("CONTROL")],
                  "verdict": next(l for l in km if l.startswith("KIT-MATCH"))},
    "inputs": [{"role": r["role"], "path": rel(r["path"]), "sha256": r["sha256"], "record": r["record"], "ok": r["ok"]} for r in rows["rows"]],
    "staged_not_published": ["views/n11/_src/n10/** (N10 re-renders, board inputs and the N10 rear-ams-shadow; reproducible from the N10 blend)",
                             WR + "/display-geo.npz (verify intermediate)"],
    "issues": [
        "The kit has 4 AMS materials (white, charcoal, alloy, red) and no display floor; the brief said exactly 5. G-BLEND-CLEAN gates the kit set (4); the sixth-material control plants a 5th material.",
        "S3/N11-air-report.md STAND row names s3a; the blend uses s3c as briefed (n11/air progress.log 13:39 C08 S3C-ROOT). Pitch 14.88 is the measured s3c S-AXIS, not the s3a 15 deg.",
        "The owner gear cameras (gearside, gear626) are raised +7.080 with the taller s3c stand so the gear stays framed; the other cameras are N10's.",
        "prep_pose.py: the theta check tolerance needed a rounding epsilon (0.0005 + 1e-9).",
        "%s %s: %s; stand s3c and gear d9 body-frame references unchanged. Supersedes: %s." % (inp["kit_tag"], inp["kit_sha256"][:8],
                                                                                             inp["kit_desc"], inp["supersedes"]),
        "%s. Every blend object is its %s print STL registered rigidly into the body frame (%s; %s). N10's published blend/renders (and the"
        " earlier N11 stagings) used display parts that differ from the printed parts (DISCLOSURE-kitmatch.md): GP7270 nacelle -1 x4 without the"
        " printed intake plug, outer pylons OutL/OutR-3 3.44 mm lower than printed, the Wing-L/R gear-socket rim; the N11 blend and renders show"
        " the printed parts." % (next(l for l in km if l.startswith("KIT-MATCH")), os.path.basename(inp["kit_stl_dir"]), inp["kitrows_dir"], krl[-1]),
    ] + ([] if NOREN else [
        "views/rear-ams-shadow.png uses Workbench shadow intensity %.2f with the light %.1f deg off the tail axis from behind-above-port; at the Blender default"
        " 0.5 the T7 bore reads only 0.79 x the lip ring (sweep in n11/gear/pubwork-run10/shadow). Its shadows-off render equals views/rear-ams.png pixel for pixel."
        % (shj["render"]["shadow_intensity"], shj["render"]["light_off_axis_deg"])]),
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
print("STAGE blend", bsha, "| views", len(views), "(incl. rear-ams-shadow) | boards", len(boards), "| listed", len(files) + 2, "| SHA256SUMS", sha(os.path.join(OUT, "SHA256SUMS")))
print("N10 re-render identity:", ident if isinstance(ident, str) else {k: v for k, v in ident.items()})
