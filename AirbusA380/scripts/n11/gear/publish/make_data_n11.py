"""N11 gear publish data/ and d9 script copies (PY make_data_n11.py OUT), run after final_run.sh and before stage_publish_n11.py.
Writes (N10 data/ naming): data/n11-gear-gate-lines.txt (d9/gate-lines.txt byte for byte under a 3-line count header),
data/report-N11-gear.md (verbatim), data/n11-gear-masses.json (d9/prod/masses.json verbatim, as N10 did for r9e),
data/n11-gear-totals.json (kit-b18 gear, stand and P0 plate rows + d9 slice/cost outputs, 3MF and plate G-code sha256 re-hashed),
data/p0id/ (G-P0-ID gate-lines.txt and pivot-lines.txt verbatim, p0d9.txt), data/n11-gear-render-manifest.json (the render part
of OUT/manifest.json + sha256 of every published view), scripts/n11/gear/d9/** (the d9 build/gate/P0 scripts, paths below it
mirror n11/gear, + sources.tsv), and the hand-written docs from tools/final/docs (ASSEMBLY-gear.md, scripts/n11/gear/README.md).
Reads only; never writes outside OUT. Stops on any sha or count mismatch."""
import glob, hashlib, json, os, re, shutil, sys, zipfile

RR = "/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012"
G = RR + "/n11/gear"
OUT = os.path.abspath(sys.argv[1])
D = os.path.join(OUT, "data")
os.makedirs(os.path.join(D, "p0id"), exist_ok=True)
DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs")
P0_SHA = "6b9c4fadb3be6d0b4b140407ab71e82c63c7d184d9386dc3c8aef3517e399250"
KIT = RR + "/n11/air/a3/kit-b18.gcode.3mf"
KIT_SHA = "a60e8fa55dc963f287e4883f916bf557f24cd96e9632a8fe2945c749d9a23d73"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


shab = lambda b: hashlib.sha256(b).hexdigest()
rel = lambda p: p.replace(RR + "/", "")


def copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    assert sha(src) == sha(dst), dst


def gcode_info(p3, plate):
    with zipfile.ZipFile(p3) as z:
        g = z.read("Metadata/plate_%d.gcode" % plate)
    head = g[:20000].decode(errors="ignore")
    t = re.search(r"; model printing time: ([^;]+); total estimated time: ([^\n]+)", head)
    w = re.search(r"; total filament weight \[g\] : ([^\n]+)", head)
    return dict(gcode_sha256=shab(g), model_printing_time=t.group(1).strip(), total_estimated_time=t.group(2).strip(),
                filament_weight_g=w.group(1).strip())


# 1. d9 gate lines (count header) + report
src = G + "/d9/gate-lines.txt"
body = open(src, "rb").read()
txt = body.decode()
L = txt.splitlines()
counts = next(l for l in L if l.startswith("INFO COUNTS"))
n_gate = sum(l.startswith("GATE") for l in L)
n_gfail = sum(bool(re.match(r"^GATE [^:]* FAIL", l)) for l in L)
n_ctl = sum(bool(re.match(r"^(CONTROL|CTL)", l)) for l in L)
n_nco = sum(bool(re.match(r"^(CONTROL|CTL)", l)) and "NEGATIVE CONTROL OK" in l for l in L)
n_bad = sum(("CONTROL BROKEN" in l or "DID NOT FAIL" in l) for l in L)
assert n_gate == 193 and n_gfail == 0 and n_ctl == 174 and n_bad == 0 and "257 GATE (0 FAIL) and 174 CONTROL (0 not failing" in counts, \
    (n_gate, n_gfail, n_ctl, n_bad, counts[:120])
hdr = ("# N11 gear publish copy of n11/gear/d9/gate-lines.txt (sha256 %s, %d lines, %d bytes); every line below this 3-line header is that file byte for byte\n"
       "# counts, the file's own line: %s\n"
       "# re-counted at staging: grep -c '^GATE' %d, '^GATE [^:]* FAIL' %d, '^(CONTROL|CTL)' %d (%d of them 'NEGATIVE CONTROL OK'), 'CONTROL BROKEN' or 'DID NOT FAIL' %d\n"
       % (sha(src), len(L), len(body), counts, n_gate, n_gfail, n_ctl, n_nco, n_bad)).encode()
open(os.path.join(D, "n11-gear-gate-lines.txt"), "wb").write(hdr + body)
assert open(os.path.join(D, "n11-gear-gate-lines.txt"), "rb").read()[len(hdr):] == body
copy(G + "/report-N11-gear.md", os.path.join(D, "report-N11-gear.md"))

# 2. masses (verbatim) and totals
M9 = G + "/d9/prod/masses.json"
copy(M9, os.path.join(D, "n11-gear-masses.json"))
masses = json.load(open(M9))
S9 = G + "/d9/prod/sliced.3mf"
d9 = {}
for i, slot in enumerate(("G1W", "G1A", "C1"), 1):
    gi = gcode_info(S9, i)
    assert gi["gcode_sha256"] == masses["plates"][slot]["gcode_sha256"], slot
    d9["Metadata/plate_%d.gcode" % i] = dict(slot=slot, **gi, tool_changes_counted=masses["plates"][slot]["slicer"]["tool_changes_counted"])
cost = [l.strip() for l in open(G + "/d9/cost.txt") if l.strip()]
T = json.load(open(RR + "/n11/air/a3/kit-b18-totals.json"))
assert sha(KIT) == KIT_SHA and T["out_sha256"] == KIT_SHA
gear = []
for p in T["plates"]:
    if p["slot"] not in ("G1W", "G1A", "C1", "STAND", "P0"):
        continue
    p = dict(p)
    gi = gcode_info(p["src"], p["src_plate"])
    assert gi["gcode_sha256"] == p["gcode_sha256"], p["slot"]
    assert gcode_info(KIT, p["n"])["gcode_sha256"] == p["gcode_sha256"], ("kit plate", p["n"])
    p["src_3mf_sha256"] = sha(p["src"])
    p["src"] = rel(p["src"])
    p["gcode_header"] = {k: gi[k] for k in ("model_printing_time", "total_estimated_time", "filament_weight_g")}
    p["costed"] = p["slot"] != "C1"
    gear.append(p)
by = {p["slot"]: p for p in gear}
assert by["P0"]["src_3mf_sha256"] == P0_SHA and by["G1W"]["src_3mf_sha256"] == by["G1A"]["src_3mf_sha256"] == by["C1"]["src_3mf_sha256"] == sha(S9)
cst = [p for p in gear if p["costed"]]
json.dump({"kit": "kit-b18", "kit_gcode3mf": rel(KIT), "kit_sha256": KIT_SHA, "source": "n11/air/a3/kit-b18-totals.json",
           "source_sha256": sha(RR + "/n11/air/a3/kit-b18-totals.json"),
           "gear_round": "d9 prod (n11/gear/d9/prod = N10 r9e + items g2, m2, g1v2): kit P5 = d9 plate 1 G1W, kit P6 = d9 plate 2 G1A, "
                         "kit P8 = d9 plate 3 C1 (controls, same paths as r9e); P0 = p0id/p0d9 rebuilt from the d9 parts",
           "plates": gear,
           "gear_stand_p0_costed": {"time_h": round(sum(p["time_h"] for p in cst), 3), "grams": round(sum(p["grams"] for p in cst), 2),
                                    "changes": sum(p["changes"] for p in cst)},
           "c1_uncosted": dict(by["C1"], note="G1 control coupons; outside the cap totals"),
           "kit_totals": T["totals"], "kit_caps": T["caps"], "kit_left_for_pending": T["left_for_pending"],
           "changes_note": "kit rows count colour changes as in the kit totals (G1W 38, G1A 18, P0 18); the d9 slice reader counts tool "
                           "changes 39 / 19 / 0 and the P0 slicer result 19 (filament_change_times), the same offset as N10's r9e rows (38/18 vs 39/19)",
           "d9_prod_sliced": {"file": rel(S9), "sha256": sha(S9), "plates": d9, "cost_txt": {"file": "n11/gear/d9/cost.txt",
                                                                                            "sha256": sha(G + "/d9/cost.txt"), "lines": cost}}},
          open(os.path.join(D, "n11-gear-totals.json"), "w"), indent=1)

# 3. P0 (G-P0-ID)
copy(G + "/p0id/gate-lines.txt", os.path.join(D, "p0id/gate-lines.txt"))
copy(G + "/p0id/pivot-lines.txt", os.path.join(D, "p0id/pivot-lines.txt"))
P0 = G + "/p0id/p0d9/sliced.3mf"
p0 = gcode_info(P0, 1)
res = json.load(open(G + "/p0id/p0d9/result.json"))["sliced_plates"][0]
with zipfile.ZipFile(P0) as z:
    si = z.read("Metadata/slice_info.config").decode()
pred = int(re.search(r'key="prediction" value="(\d+)"', si).group(1))
wt = re.search(r'key="weight" value="([\d.]+)"', si).group(1)
fil = [round(f["total_used_g"], 2) for f in res["filaments"]]
assert sha(P0) == P0_SHA and p0["model_printing_time"] == "46m 56s" and p0["filament_weight_g"] == "3.77,6.59" and fil == [3.77, 6.59]
assert p0["gcode_sha256"] == by["P0"]["gcode_sha256"] == "d3ce202f63b2f50f129f9fc48889125347067cd50fb332426064f51a3b0cc246"
open(os.path.join(D, "p0id/p0d9.txt"), "w").write(
    "P0 proof plate rebuilt from gear d9 (kit-b18 plate 9; n11/gear/p0id/p0_rebuild.py: d9/prod parts at the N10 P0 layout "
    "n10/air/g3/p0r9d plates.json, kit preset = d9/prod presets, sliced once)\n"
    "path: %s\n"
    "sha256: %s (re-hashed at staging: %s)\n"
    "plate_1.gcode sha256: %s (read from the 3MF; = kit-b18 P0 row)\n"
    "time: %s (G-code header 'model printing time'; total estimated time %s = slice_info prediction %d s = kit-b18 P0 %.3f h)\n"
    "grams: %.2f g + %.2f g (G-code header 'total filament weight [g] : %s'; slicer result.json filaments total_used_g %.4f / %.4f; "
    "slice_info weight %s = kit-b18 P0 %.2f g)\n"
    "colour changes: %d (slicer result.json filament_change_times); the kit-b18 P0 row counts %d\n"
    "gates: data/p0id/gate-lines.txt = G-P0-ID on the superseded kit-b16 P0 (N10 parts) vs d9: FAIL 2/10 parts, the reason for the rebuild "
    "(controls: positive OK, negative OK); data/p0id/pivot-lines.txt = the pivot gates re-read on this P0's deposits (G-FIT, G-CAP, G-R, "
    "G-STOP, G-FREE on WR and BR, PASS, every control NEGATIVE CONTROL OK) and DEPOSIT-ID of the six P0 parts against the d9 G1A deposits\n"
    % (rel(P0), P0_SHA, sha(P0), p0["gcode_sha256"], p0["model_printing_time"], p0["total_estimated_time"], pred, by["P0"]["time_h"],
       fil[0], fil[1], p0["filament_weight_g"], res["filaments"][0]["total_used_g"], res["filaments"][1]["total_used_g"], wt,
       by["P0"]["grams"], res["filament_change_times"], by["P0"]["changes"]))

# 4. render manifest (the render part of manifest.json; 'staged' and the input list are left out so a restage does not change it)
man = json.load(open(os.path.join(OUT, "manifest.json")))
KEYS = ["blend", "kit", "pitch", "theta_w_stand", "stand_heights_mm", "render", "views", "rear_ams_shadow", "boards", "critic_pair",
        "n10_rerender_identity"]
pngs = sorted(os.path.relpath(p, OUT) for p in glob.glob(os.path.join(OUT, "views/**/*.png"), recursive=True)
              if not os.path.relpath(p, OUT).startswith("views/n11/_src/n10/"))
rm = {"what": "render part of manifest.json (keys %s), with the sha256 of every published view, board and critic frame" % ", ".join(KEYS),
      "source": "manifest.json", **{k: man[k] for k in KEYS},
      "cameras": {"file": "views/render-cams.json", "sha256": sha(os.path.join(OUT, "views/render-cams.json"))},
      "files": [{"file": p, "sha256": sha(os.path.join(OUT, p))} for p in pngs]}
assert rm["blend"]["sha256"] == sha(os.path.join(OUT, "AirbusA380.blend"))
json.dump(rm, open(os.path.join(D, "n11-gear-render-manifest.json"), "w"), indent=1)

# 5. d9 scripts (files only), paths below scripts/n11/gear/d9 mirror n11/gear
SC = ["items/__init__.py", "items/g1v2_wheels.py", "items/g2_wdoor.py", "items/m2_brakes.py",
      "g1/r9/n11/build_n11.sh", "g1/r9/n11/chain_n11.sh", "g1/r9/n11/g_r9e.py", "g1/r9/n11/g_ridge_r9e.py", "g1/r9/n11/g_members.py",
      "g1/r9/n11/g_joint_geom.py", "g1/r9/n11/gather_lines_r9e.py", "g1/r9/n11/g_insert_reg.py", "g1/r9/n11/g_r9e_seat.py",
      "g1/r9/n11/n10_g1_asmcheck_r6.py"] + \
     ["g1/r9/n11/srcp/" + f for f in ("n10_g1_build.py", "n10_g1_geom.py", "n10_g1_gates.py", "n10_g1_slice.py", "n10_g1_centred_seat.py",
                                     "n10_g1_colour.py", "n10_g1_ltyre_main.py", "n10_g1_masses.py", "n10_g1_nlg_straight.py",
                                     "n10_g1_ready.py", "n10_g1_tyres.py", "n10_g1_b13a.json")] + \
     ["g1/r9/work/" + f for f in ("gate_brace_v3.py", "gate_c01_fit.py", "gate_c02_conceal.py", "gate_c02_v3b.py", "gate_c03_bta.py",
                                 "gate_c06_tread.py", "mouth_m.py", "nleg_dep_r8.py", "g_rearlow_r9.py", "mg_b13.py")] + \
     ["g1/r9/c/g_rearlow_b10.py", "g1/r9/c/n10_g1_asmcheck_r5.py", "g1/r9/c/t_stance_r9c.py"] + \
     sorted(os.path.relpath(p, G) for d in ("g1/r9/n11/val", "review-N10", "src") for p in glob.glob(os.path.join(G, d, "*.py"))) + \
     ["tools/cfg.py", "tools/cost.py", "tools/gcode_canon.py", "tools/n11_lines.py", "tools/plog.py", "config.json", "d9/config.json",
      "d9/make_extra.py", "d9/rerun_g_r9e.sh", "d9/rerun_ridge.sh",
      "renders/scripts/gvis.py", "renders/scripts/swap_render.py", "renders/scripts/render_views.py", "renders/scripts/render-cams.json",
      "p0id/p0_rebuild.py", "p0id/p0id_gate.py", "p0id/p0_pivot.py", "p0id/n10_g1_slice.py"]
EXT = {"air/work/g_install.py": RR + "/n11/air/work/g_install.py"}
SD = os.path.join(OUT, "scripts/n11/gear/d9")
rows = []
for r in SC:
    copy(os.path.join(G, r), os.path.join(SD, r))
    rows.append((r, "n11/gear/" + r, sha(os.path.join(G, r))))
for r, s in EXT.items():
    copy(s, os.path.join(SD, r))
    rows.append((r, rel(s), sha(s)))
open(os.path.join(SD, "sources.tsv"), "w").write("file\tsource\tsha256\n" + "".join("%s\t%s\t%s\n" % x for x in rows))

# 6. hand-written docs (masters in tools/final/docs)
copy(os.path.join(DOCS, "ASSEMBLY-gear.md"), os.path.join(OUT, "ASSEMBLY-gear.md"))
copy(os.path.join(DOCS, "README-scripts.md"), os.path.join(OUT, "scripts/n11/gear/README.md"))
copy(os.path.abspath(__file__), os.path.join(OUT, "scripts/n11/gear/publish/make_data_n11.py"))

print("DATA", sorted(os.listdir(D)), "p0id", sorted(os.listdir(os.path.join(D, "p0id"))))
print("GATE-LINES d9 %s | header counts: ^GATE %d (FAIL %d), CONTROL/CTL %d (%d NEGATIVE CONTROL OK), broken %d" % (sha(src)[:12], n_gate, n_gfail, n_ctl, n_nco, n_bad))
print("TOTALS", {p["slot"]: (p["time_h"], p["grams"], p["changes"], p["gcode_sha256"][:12], p["src_3mf_sha256"][:12]) for p in gear})
print("P0 %s plate_1 %s %s %s g changes %d" % (sha(P0)[:12], p0["gcode_sha256"][:12], p0["model_printing_time"], p0["filament_weight_g"], res["filament_change_times"]))
print("RENDER-MANIFEST keys %d files %d | SCRIPTS d9 %d files + sources.tsv" % (len(KEYS), len(pngs), len(rows)))
