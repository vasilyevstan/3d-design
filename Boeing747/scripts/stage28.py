"""C28 release staging (release28.py check first): RELEASE/Boeing747 rebuilt from one run, in the flat published layout
(Boeing747.gcode.3mf, Boeing747.blend, editable-3mf/, data/, stl/, views/; no candidate subfolders).
usage: python stage28.py RUN RELEASE README_DRAFT
Views carry views/MANIFEST.json (image SHA + the staged source SHA it was rendered from); G-V28 (g_v28.py) checks it."""
import hashlib, json, re, shutil, sys, zipfile
from pathlib import Path

run, rel, readme = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
m747 = Path(__file__).resolve().parents[1]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cp(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


# FINAL item 4: release check (release28.py) must pass before anything is staged; its log goes into gates28.log.
import release28
ok, lines = release28.main(run, m747 / "Boeing747.gcode.3mf")
(run / "release28.log").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
assert ok, "RELEASE28 FAIL: not the authorised P4 / residuals != E1-E4"
K = rel / "Boeing747"
if K.exists():
    shutil.rmtree(K)
cp(run / "Boeing747-C28-all-plates.gcode.3mf", K / "Boeing747.gcode.3mf")
cp(run / "Boeing747-P2S.3mf", K / "editable-3mf" / "Boeing747-airframe-stand.3mf")
assert sha(K / "editable-3mf" / "Boeing747-airframe-stand.3mf") == sha(m747 / "editable-3mf" / "Boeing747-airframe-stand.3mf"), \
    "P1-P3 project != published"
cp(run / "Boeing747.blend", K / "Boeing747.blend")
cp(run / "proof" / "Boeing747-C28-P4-gear.3mf", K / "editable-3mf" / "Boeing747-gear.3mf")
for j in ["assembly.json", "gear27_kit.json", "gear27_mesh.json", "gear27_proof.json", "geometry.json", "mass.json",
          "paths.json", "times.json", "paint_rings.json", "before-after.json"]:
    if (run / j).exists():
        cp(run / j, K / "data" / j)
cp(run / "slice" / "gearplate.json", K / "data" / "gearplate.json")
cp(run / "proof" / "layout.json", K / "data" / "p4-layout.json")
cp(run / "proof" / "proof.json", K / "data" / "p4-proof.json")
for s in sorted((run / "stl").glob("*.stl")):
    cp(s, K / "stl" / s.name)
logs = ["build.log", "mesh.log", "assembly.log", "proof.log", "gear28_proof.log", "sliced28.log", "sliced28_flip.log",
        "paths.log", "paths_suppress.log", "gear27_kit_suppress.log", "figures.log", "g_v28.log", "release28.log"]
with open(K / "data" / "gates28.log", "w") as g:
    for lname in logs:
        p = run / lname
        if p.exists():
            keep = [l for l in p.read_text(errors="replace").splitlines() if re.search(
                r"REL|G-|H3|H4|GEAR27|ROUTE-4|NEGATIVE CONTROL|P7 |S\d|FAIL|PASS|COST|TRANSITIONS|PROOF|P4 |plate \d|SLICED28|PATHS", l)]
            g.write(f"===== {run.name}/{lname} =====\n" + "\n".join(keep) + "\n")
    g.write(f"===== second P4 slice (run21-slice2, proof.py) =====\nplate_1.gcode sha 2f44d0eab123 == run21 2f44d0eab123 (deterministic)\n")
cp(readme, K / "README.md")
V = run / "views"
VIEWS = {"cover.png": "cover.png", "front.png": "front.png", "plan.png": "plan.png", "profile.png": "profile.png",
         "tail-cone.png": "tail-cone.png", "gear-side.png": "gear-side.png", "before-after.png": "before-after.png",
         "assembly-guide.png": "assembly-guide.png", "overlay-p028-side.png": "overlay-p028-side.png",
         "reference-stations.png": "reference-stations.png", "stand.png": "stand.png", "stand-side.png": "stand-side.png",
         "takeoff-stand.png": "takeoff-stand.png", "owner.png": "owner.png", "underside.png": "underside.png",
         "front-gear.png": "front-gear.png", "nose-gear.png": "nose-gear.png",
         "units.png": "units.png", "gauge-seated.png": "gauge-seated.png", "proof-plate.png": "proof-plate.png"}
for dst, src in VIEWS.items():
    cp(V / src, K / "views" / dst)
cp(run / "proof" / "ns1c_contacts.png", K / "views" / "ns1c-contact-map.png")
blend, p13, p4 = "Boeing747.blend", "editable-3mf/Boeing747-airframe-stand.3mf", "Boeing747.gcode.3mf"
C27_BLEND_SHA = "2fc931549e2a5efa48193aa5c17016909879eaec286fa2feb0bfbe3967ba77e2"   # git show 31262d2:Boeing747/C27/Boeing747-C27-kit.blend
with zipfile.ZipFile(K / p4) as z:
    p4_plate = hashlib.sha256(z.read("Metadata/plate_4.gcode")).hexdigest()
man = {"run": run.name, "views": {}}
for v in list(VIEWS) + ["ns1c-contact-map.png"]:
    if v in ("units.png", "gauge-seated.png", "proof-plate.png"):
        src = {"rendered_by": "render27.py (C28 black tyres)", "from": [p4], "plate_4_gcode_sha256": p4_plate}
    elif v == "ns1c-contact-map.png":
        src = {"rendered_by": "gear27_gcode.py G-NS1c", "from": [p4], "plate_4_gcode_sha256": p4_plate}
    else:
        src = {"rendered_by": "present.py" + (" + figures.py" if v in ("before-after.png", "assembly-guide.png",
               "overlay-p028-side.png", "reference-stations.png", "gear-side.png") else ""), "from": [blend, p13]}
        if v == "before-after.png":
            src["before_from"] = {"C27 Boeing747-C27-kit.blend (0134ba8)": C27_BLEND_SHA}
    src["source_sha256"] = {r: sha(K / r) for r in src["from"]}
    src["image_sha256"] = sha(K / "views" / v)
    man["views"][v] = src
(K / "views" / "MANIFEST.json").write_text(json.dumps(man, indent=1))
files = sorted(p for p in K.rglob("*") if p.is_file() and p.name not in ("SHA256SUMS", "README.md"))
(K / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(K)}\n" for p in files))
print(f"STAGED {K}: {len(files)} files")
for f in [p4, "editable-3mf/Boeing747-gear.3mf", p13, blend]:
    print(f"SHA256 {sha(K / f)}  {f}")
