"""FINAL-N N-11 / N-5: stage the C31 publish tree (scratch), for DOCS-PUB before any commit.

  python3 c31pubstage.py OUT --wt WORKTREE --pack PACK --blend BLEND --kit KITDIR --slice SLICE_JSON --views-json Z9_JSON
  python3 c31pubstage.py OUT --wt WORKTREE --refresh-text     (re-derive only README.md / Boeing747/README.md / REVIEW.md of an
                                                              existing stage from the worktree text; every other staged file must be
                                                              byte-identical before and after)

OUT/README.md is the repo-root README; OUT/Boeing747 is the model folder with the C29 deliverables replaced atomically:
  Boeing747.gcode.3mf <- PACK (the sealed seven-plate pack), Boeing747.blend <- BLEND (the final C31 Z9 scene),
  data/ <- KIT geometry.json + stand31.json, SLICE_JSON, Z9_JSON;  stl/ <- KIT/stl (recursive);  views/ <- the worktree c31-*.png.
Removed (D-C31-N11-1, owner folder rule; all still at commit 5cfbe2a): editable-3mf/, SHA256SUMS, data/logs and the C29 PNGs.
The pre-publish sentences are rewritten (every anchor must exist once; nothing else in the text changes).
"""
import hashlib
import re
import shutil
import sys
from pathlib import Path

a = sys.argv[1:]


def opt(name):
    return a[a.index(name) + 1] if name in a else None


OUT = Path(a[0])
REFRESH = "--refresh-text" in a
WT = Path(opt("--wt"))
MD = OUT / "Boeing747"
SRC = WT / "Boeing747"
TEXT = {"README.md", "Boeing747/README.md", "Boeing747/REVIEW.md"}

README_SUBS = [
    ("- C29 (one-piece body, smaller) is the current print, archived at commit",
     "- C29 (one-piece body, smaller), the previous design, is archived at commit"),
    ("- The `Boeing747.gcode.3mf` file in this folder is still the **C29** print. The C31 print is one packed `Boeing747.gcode.3mf`\n"
     "  with seven plates (P1–P5, PJ-T31, PJ-S31), built and gated in scratch (SHA-256 below); it replaces the C29 file at publish\n"
     "  (pending OD1 publish).",
     "- `Boeing747.gcode.3mf` in this folder is the C31 print: one packed file with seven plates (P1–P5, PJ-T31, PJ-S31), built and\n"
     "  gated in scratch (SHA-256 below). Nothing in it is printed yet; print PJ-T31 first."),
    ("The C29 files in this folder (`Boeing747.gcode.3mf`, `Boeing747.blend`, `stl/`, `editable-3mf/`, `data/`, `SHA256SUMS`) are\n"
     "replaced by the C31 set at publish (pending OD1 publish). The C31 pipeline is in",
     "The files in this folder are the C31 set: `Boeing747.gcode.3mf` (seven plates), `Boeing747.blend` (the Z9 scene), `stl/` (the\n"
     "sealed kit meshes), `data/` (geometry, stand, slice and view JSON) and `views/`; the C29 files are at commit `5cfbe2a`. The C31\n"
     "pipeline is in"),
]
REVIEW_C31_SUBS = [
    ("C29 is the current print, at commit [`5cfbe2a`]", "C29, the previous design, is at commit [`5cfbe2a`]"),
]
PENDING = [(", pending OD1 publish)", ")"), ("; pending OD1 publish)", ")"), (" (pending OD1 publish)", ""),
           (", pending OD1 publish", "")]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sub_once(t, old, new, where):
    assert t.count(old) == 1, f"{where}: anchor found {t.count(old)}x: {old[:70]!r}"
    return t.replace(old, new)


def unpend(t, where):
    n = 0
    for old, new in PENDING:
        n += t.count(old)
        t = t.replace(old, new)
    assert "pending OD1 publish" not in t, f"{where}: 'pending OD1 publish' left"
    return t, n


def text_stage():
    shutil.copy2(WT / "README.md", OUT / "README.md")
    rd = (SRC / "README.md").read_text()
    for old, new in README_SUBS:
        rd = sub_once(rd, old, new, "README")
    rd, n_r = unpend(rd, "README")
    (MD / "README.md").write_text(rd)
    rv = (SRC / "REVIEW.md").read_text()
    m = re.search(r"^## Candidate 31.*?(?=^## Candidate (?!31))", rv, re.M | re.S)
    sec = m.group(0)
    for old, new in REVIEW_C31_SUBS:
        sec = sub_once(sec, old, new, "REVIEW C31")
    sec, n_v = unpend(sec, "REVIEW C31")
    (MD / "REVIEW.md").write_text(rv[:m.start()] + sec + rv[m.end():])
    return n_r, n_v


def others():
    return {str(p.relative_to(OUT)): sha(p) for p in sorted(OUT.rglob("*")) if p.is_file() and str(p.relative_to(OUT)) not in TEXT}


if REFRESH:
    assert MD.is_dir(), f"no stage at {OUT}"
    before = others()
    n_r, n_v = text_stage()
    after = others()
    assert before == after, "refresh changed a non-text file"
    print(f"REFRESH {OUT}: text re-derived (README pending {n_r}, REVIEW C31 pending {n_v}); {len(after)} other files byte-identical")
    for k in sorted(TEXT):
        print(f"  {sha(OUT / k)}  {k}")
    sys.exit(0)
PACK, BLEND, KIT = Path(opt("--pack")), Path(opt("--blend")), Path(opt("--kit"))
SLICE, Z9J = Path(opt("--slice")), Path(opt("--views-json"))
assert not OUT.exists(), f"fresh output folder required: {OUT}"
# 1. copy the tree without the C29 deliverables
OUT.mkdir(parents=True)
shutil.copy2(WT / "README.md", OUT / "README.md")
skip_top = {"Boeing747.gcode.3mf", "Boeing747.blend", "data", "stl", "views", "editable-3mf", "SHA256SUMS"}
MD.mkdir()
for p in sorted(SRC.iterdir()):
    if p.name in skip_top:
        continue
    if p.is_dir():
        shutil.copytree(p, MD / p.name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    else:
        shutil.copy2(p, MD / p.name)
# 2. the C31 deliverables
shutil.copy2(PACK, MD / "Boeing747.gcode.3mf")
shutil.copy2(BLEND, MD / "Boeing747.blend")
(MD / "data").mkdir()
for f in (KIT / "geometry.json", KIT / "stand31.json", SLICE, Z9J):
    assert not (MD / "data" / f.name).exists(), f"data name clash {f.name}"
    shutil.copy2(f, MD / "data" / f.name)
shutil.copytree(KIT / "stl", MD / "stl")
(MD / "views").mkdir()
for f in sorted((SRC / "views").glob("c31-*.png")):
    shutil.copy2(f, MD / "views" / f.name)
# 3. text
n_r, n_v = text_stage()
# 4. inventory
files = sorted(p for p in OUT.rglob("*") if p.is_file())
print(f"STAGE {OUT}: {len(files)} files; README subs {len(README_SUBS)} + {n_r} pending; REVIEW C31 subs {len(REVIEW_C31_SUBS)} + {n_v} pending")
print(f"  pack {sha(MD / 'Boeing747.gcode.3mf')}  blend {sha(MD / 'Boeing747.blend')}")
print(f"  data {sorted(p.name for p in (MD / 'data').iterdir())}; stl {sum(1 for p in (MD / 'stl').rglob('*.stl'))}; "
      f"views {sorted(p.name for p in (MD / 'views').iterdir())}")
for p in files:
    if p.suffix != ".py":
        print(f"  {sha(p)}  {p.relative_to(OUT)}")
