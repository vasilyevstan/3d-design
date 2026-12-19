"""C27 D-5.4 release staging (proof v2 folder + opt-in C27 kit folder + drafts), all from one run.
usage: python stage27.py RUN RELEASE [--drafts=DIR] [--c21-blend=PATH]
  RUN      final candidate run (build, proof, slice, sliced27, present/render27/figures done)
  RELEASE  output root; RELEASE/Boeing747/{C27-gear-proof,C27} are rebuilt from scratch.
Doc sources: Boeing747/C27/README.md and Boeing747/C27-gear-proof/README.md in this checkout; v1 files from the
checkout's published Boeing747/C27-gear-proof (835e148). Tokens @@SHA:<path under RELEASE/Boeing747>@@ in staged md files
are replaced by the staged file's SHA-256. Writes views/MANIFEST.json (G-V1 input) and SHA256SUMS per folder.
"""
import hashlib, json, shutil, sys, re
from pathlib import Path

run = Path(sys.argv[1]).resolve()
rel = Path(sys.argv[2]).resolve()
opt = dict(a.split("=", 1) for a in sys.argv[3:] if a.startswith("--") and "=" in a)
repo = Path(__file__).resolve().parents[2]
m747 = repo / "Boeing747"
drafts = Path(opt.get("--drafts", rel.parent / "drafts"))
c21_blend = Path(opt.get("--c21-blend", m747 / "Boeing747.blend"))


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cp(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return dst


root = rel / "Boeing747"
P, K = root / "C27-gear-proof", root / "C27"
for d in (P, K):
    if d.exists():
        shutil.rmtree(d)
for f in rel.glob("*.md"):
    f.unlink()

# ---------------- proof v2 folder ----------------
pv = run / "proof"
cp(pv / "Boeing747-C27-gear-proof.gcode.3mf", P / "proof-gear-v2.gcode.3mf")
cp(pv / "Boeing747-C27-gear-proof.3mf", P / "proof-gear-v2.3mf")
pub = m747 / "C27-gear-proof"
v1g = pub / "Boeing747-C27-gear-proof.gcode.3mf"
assert sha(v1g).startswith("925353e6"), "published v1 gcode.3mf not found in checkout"
cp(v1g, P / "v1-superseded" / v1g.name)
cp(pub / "Boeing747-C27-gear-proof.3mf", P / "v1-superseded" / "Boeing747-C27-gear-proof.3mf")
(P / "v1-superseded" / "SUPERSEDED.txt").write_text(
    "SUPERSEDED: key/shoulder bed faces print over air (D-5). Do not print.\n"
    "Kept only for traceability (published 835e148, gcode.3mf SHA-256 %s). Print ../proof-gear-v2.gcode.3mf.\n" % sha(v1g))
cp(m747 / "C27-gear-proof" / "README.md", P / "README.md")
PROOF_VIEWS = ["units.png", "gauge-seated.png", "proof-plate.png"]
for v in PROOF_VIEWS:
    cp(run / "views" / v, P / "views" / v)

# ---------------- C27 kit folder ----------------
cp(run / "Boeing747-C27-all-plates.gcode.3mf", K / "Boeing747-C27-all-plates.gcode.3mf")
cp(run / "Boeing747-P2S.3mf", K / "C27-P1-P3-airframe-stand.3mf")
cp(run / "Boeing747.blend", K / "Boeing747-C27-kit.blend")
cp(P / "proof-gear-v2.gcode.3mf", K / "proof" / "proof-gear-v2.gcode.3mf")
cp(P / "proof-gear-v2.3mf", K / "proof" / "proof-gear-v2.3mf")
for j in ["assembly.json", "gear27_kit.json", "gear27_mesh.json", "gear27_proof.json", "g_k.json", "g_l1.json",
          "geometry.json", "mass.json", "paths.json", "times.json", "s01.json"]:
    if (run / j).exists():
        cp(run / j, K / "data" / j)
for j in ["layout.json", "gearplate.json"]:
    cp(run / "slice" / j, K / "data" / j)
for s in sorted((run / "stl").glob("*.stl")):
    if not s.name.startswith("Gear_"):
        cp(s, K / "stl" / s.name)
logs = ["build.log", "gear27_mesh.log", "proof.log", "g_k.log", "gear27_proof.log", "g_r4_v1_control.log", "g_l1.log",
        "assembly.log", "slice.log", "paths.log", "paths_suppress.log", "gear27_kit_suppress.log", "figures.log", "g_v1.log", "g_d1.log"]
with open(K / "gates27.log", "w") as g:
    for lname in logs:
        p = run / lname
        if not p.exists():
            continue
        lines = [l for l in p.read_text(errors="replace").splitlines()
                 if re.search(r"G-|GEAR27|ROUTE-4|NEGATIVE CONTROL|P7 |PN-|D1-|S0?\d|S6|FAIL|PASS|COST|TRANSITIONS|PROOF|G-K|G-L1|SLICED27", l)]
        g.write(f"===== {run.name}/{lname} =====\n" + "\n".join(lines) + "\n")
    sec = run.parent / "run30"
    for lname in ["proof.log", "slice.log", "gear27_proof.log", "paths.log"]:
        p = sec / lname
        if p.exists():
            lines = [l for l in p.read_text(errors="replace").splitlines()
                     if re.search(r"GEAR27|NEGATIVE CONTROL|COST|PROOF|TRANSITIONS|STAND|FAIL", l)]
            g.write(f"===== second slice {sec.name}/{lname} =====\n" + "\n".join(lines) + "\n")
cp(m747 / "C27" / "README.md", K / "README.md")

KIT_VIEWS = ["cover.png", "front.png", "plan.png", "profile.png", "tail-cone.png", "gear-side.png", "before-after.png",
             "assembly-guide.png", "overlay-p028-side.png", "reference-stations.png", "stand.png", "stand-side.png",
             "takeoff-stand.png"]
for v in KIT_VIEWS + PROOF_VIEWS:
    cp(run / "views" / v, K / "views" / v)

# manifest: each view -> the release file it was rendered from (SHA must equal the staged release file)
blend_rel = "C27/Boeing747-C27-kit.blend"
proof_rel = "C27/proof/proof-gear-v2.gcode.3mf"
kit3mf_rel = "C27/C27-P1-P3-airframe-stand.3mf"
man = {"run": run.name, "views": {}}
for v in KIT_VIEWS + PROOF_VIEWS:
    if v in PROOF_VIEWS:
        src = {"rendered_by": "render27.py", "from": [proof_rel]}
    elif v == "before-after.png":
        src = {"rendered_by": "present.py + figures.py", "from": [blend_rel, kit3mf_rel],
               "before_from": {"C21 Boeing747.blend (default kit, git checkout)": sha(c21_blend)}}
    elif v in ("assembly-guide.png", "overlay-p028-side.png", "reference-stations.png"):
        src = {"rendered_by": "present.py + figures.py", "from": [blend_rel, kit3mf_rel]}
    else:
        src = {"rendered_by": "present.py", "from": [blend_rel, kit3mf_rel]}
    src["source_sha256"] = {r: sha(root / r) for r in src["from"]}
    src["image_sha256"] = sha(K / "views" / v)
    man["views"][v] = src
(K / "views" / "MANIFEST.json").write_text(json.dumps(man, indent=1))
pm = {"run": run.name, "views": {v: {"rendered_by": "render27.py", "from": ["proof-gear-v2.gcode.3mf"],
                                     "source_sha256": {"proof-gear-v2.gcode.3mf": sha(P / "proof-gear-v2.gcode.3mf")},
                                     "image_sha256": sha(P / "views" / v)} for v in PROOF_VIEWS}}
(P / "views" / "MANIFEST.json").write_text(json.dumps(pm, indent=1))

# drafts + token substitution
for f in drafts.glob("*.md"):
    cp(f, rel / f.name)
for md in list(rel.glob("*.md")) + [P / "README.md", K / "README.md"]:
    t = md.read_text()
    t2 = re.sub(r"@@SHA:([^@]+)@@", lambda m: sha(root / m.group(1)), t)
    md.write_text(t2)

for d in (P, K):
    files = sorted(p for p in d.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (d / "SHA256SUMS").write_text("".join(f"{sha(p)}  {p.relative_to(d)}\n" for p in files))
    print(f"STAGED {d}: {len(files)} files")
for f in [P / "proof-gear-v2.gcode.3mf", P / "proof-gear-v2.3mf", K / "Boeing747-C27-all-plates.gcode.3mf",
          K / "C27-P1-P3-airframe-stand.3mf", K / "Boeing747-C27-kit.blend"]:
    print(f"SHA256 {sha(f)}  {f.relative_to(rel)}")
