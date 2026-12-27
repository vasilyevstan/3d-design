"""N14 publish staging (gear venv python; called by stage_publish_n14.sh). Mirrors the repo N12 layout into OUT from a packed kit TAG:
  AirbusA380.gcode.3mf (= R14/kit/kit-TAG), AirbusA380.blend (= R14/blend/AirbusA380.blend), stl/ (extracted from the kit's plate sources,
  KIT-SLOT: every source plate G-code == the kit plate), editable-3mf/ (the per-plate source projects, KIT-PLATES sha256 + md5), data/n14/
  (kit logs, SLOT-PLATE-MAP.md, ASSEMBLY-gear.md, PLATES.md, GATES.txt), views/n14/ (from RENDERS) and data/n14/publish-manifest.sha256.
  usage: PY stage_publish_n14.py TAG OUT RENDERS
Gates (each with a control that must FAIL): EXTRACT-CHECK (the extractor reproduces repo N12 Fuselage-fore-* from the N12 P1F source; control
N14 P1F vs repo N12 must differ), KIT-SLOT, AMS-SLOT, KIT-PLATES, COVER, KIT-GATES (every kit gate line PASS except the disclosed KIT-MATCH-SRC
STAND facet-count line), MANIFEST."""
import hashlib, json, re, shutil, sys, zipfile
from pathlib import Path
import numpy as np
sys.path.insert(0, "/Users/stanvasilyev/projects/pet/3d_design/AirbusA380/scripts/n12/gear/publish")
import mk_printset_n12 as M  # extract(), write_stl(), load(), fkey()

np.seterr(all="ignore")
TAG, OUT, RND = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
R = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012"); R14 = R / "n14"; KD = R14 / "kit"
REPO = Path("/Users/stanvasilyev/projects/pet/3d_design/AirbusA380")
BLEND, BLEND_SHA = R14 / "blend/AirbusA380.blend", "547486b4535d27628d4ca0eca06e79ce11373328d15fa0c9691ecdc9c4bd2bb6"
N12_P1F = R / "n10/air/a2/b15/f139c/fore.gcode.3mf"
KIT = KD / ("kit-%s.gcode.3mf" % TAG); SPEC = json.loads((KD / ("kit-inputs-%s.json" % TAG)).read_text())
TOT = json.loads((KD / ("kit-%s-totals.json" % TAG)).read_text())
sha = M.sha
L, FAIL = [], []


def gate(name, ok, txt):
    L.append("GATE %s %s: %s" % (name, "PASS" if ok else "FAIL", txt)); ok or FAIL.append(name)


def ctl(name, failed, txt):
    L.append("CONTROL %s %s: %s" % (name, "FAIL (as required) NEGATIVE CONTROL OK" if failed else "PASS (CONTROL BROKEN)", txt)); failed or FAIL.append("CTL " + name)


if OUT.exists():
    shutil.rmtree(OUT)
for d in ("stl", "editable-3mf", "data/n14/kit", "views/n14"):
    (OUT / d).mkdir(parents=True)
ksha = sha(KIT)
shutil.copyfile(KIT, OUT / "AirbusA380.gcode.3mf")
gate("BLEND-ID", sha(BLEND) == BLEND_SHA, "%s sha256 %s (final N14 blend, clip gates in R14/blend/run2)" % (BLEND, sha(BLEND)[:16]))
shutil.copyfile(BLEND, OUT / "AirbusA380.blend")

# ---------------------------------------------------------------- kit plates and their sources
with zipfile.ZipFile(KIT) as z:
    KG = {n: (hashlib.sha256(z.read("Metadata/plate_%d.gcode" % n)).hexdigest(), hashlib.md5(z.read("Metadata/plate_%d.gcode" % n)).hexdigest())
          for n in range(1, len(SPEC["plates"]) + 1)}
src = {}
for n, p in enumerate(SPEC["plates"], 1):
    with zipfile.ZipFile(p["src"]) as z:
        b = z.read("Metadata/plate_%d.gcode" % int(p["plate"]))
    g = (hashlib.sha256(b).hexdigest(), hashlib.md5(b).hexdigest())
    src[p["slot"]] = (Path(p["src"]), int(p["plate"]), n, g[0])
    gate("KIT-SLOT %s" % p["slot"], g == KG[n], "kit plate_%d %s == %s plate_%d %s (sha256 + md5)" % (n, KG[n][0][:16], p["src"], p["plate"], g[0][:16]))
ctl("KIT-SLOT swapped", KG[1][0] != src[SPEC["plates"][1]["slot"]][3], "kit plate_1 vs the plate-2 source")

# ---------------------------------------------------------------- EXTRACT-CHECK
COL = {"white": 1, "charcoal": 2, "alloy": 3, "red": 4}
ex12 = M.extract(N12_P1F, 1)
ok = all(M.eqset(ex12["fore-%s" % c][0], M.load(REPO / ("stl/Fuselage-fore-%d.stl" % COL[c]))) for c in ("white", "charcoal", "alloy"))
gate("EXTRACT-CHECK", ok, "N12 P1F source %s plate 1 fore-white/charcoal/alloy == repo stl/Fuselage-fore-1/2/3.stl facet for facet" % N12_P1F.name)
ex14 = M.extract(src["P1F"][0], 1)
ctl("EXTRACT-CHECK N14-P1F", not M.eqset(ex14["fore-white"][0], M.load(REPO / "stl/Fuselage-fore-1.stl")), "N14 P1F fore-white vs repo N12 Fuselage-fore-1")

# ---------------------------------------------------------------- stl/
rows, ams = [], []
R12 = [l.split("\t") for l in (REPO / "stl/parts.tsv").read_text().splitlines()[1:] if l.strip()]


def put(fn, slot, T, ext, note):
    assert not (OUT / "stl" / fn).exists(), fn
    assert np.isfinite(T).all(), fn
    M.write_stl(OUT / "stl" / fn, T, "MERIDIAN 380 N14 %s" % fn)
    s, pl, n, g = src[slot]
    rows.append([fn, slot, str(n), fn.rsplit("-", 1)[1][:-4], g, sha(OUT / "stl" / fn), note])
    ams.append((fn, int(fn.rsplit("-", 1)[1][:-4]), ext))


def rel(p):
    return str(Path(p)).replace(str(R) + "/", "")


for slot in [p["slot"] for p in SPEC["plates"]]:
    s, pl, n, g = src[slot]
    if slot in ("P1A", "P3"):   # unchanged since N12: byte copies of the repo stl rows whose plate G-code is this kit plate
        rr = [r for r in R12 if r[1] == slot]
        gate("REPO-ROWS %s" % slot, rr and all(r[4] == g for r in rr), "%d repo N12 rows carry plate G-code %s == kit plate_%d" % (len(rr), g[:16], n))
        for r in rr:
            shutil.copyfile(REPO / "stl" / r[0], OUT / "stl" / r[0])
            assert sha(OUT / "stl" / r[0]) == r[5]
            rows.append([r[0], slot, str(n), r[3], g, r[5], "byte copy of repo N12 stl/%s (%s)" % (r[0], r[6][:60])])
        continue
    meta = {}
    ex = M.extract(s, pl, meta)
    for nm, (T, gs, pno) in sorted(ex.items()):
        if meta[nm]["subtype"] not in (None, "normal_part"):
            continue
        e = meta[nm]["extruder"]
        if slot == "P1F":
            fn = "Fuselage-fore-%d.stl" % COL[nm.split("-")[1]]
        elif slot == "P2":
            fn = re.fullmatch(r"P2-(.+)_1", nm).group(1) + ".stl"
        elif slot == "STAND":
            fn = "Stand-%d.stl" % e
        elif slot.startswith("P0"):
            fn = (nm if nm.startswith("P0-") else "P0-" + nm) + ".stl"
        else:
            fn = nm + ".stl"
        put(fn, slot, T, e, "extracted from %s plate_%d part %s (%d facets)" % (rel(s), pl, nm, len(T)))
bad = [a for a in ams if a[2] is not None and a[1] != a[2]]
gate("AMS-SLOT", not bad, "%d extracted volumes: file suffix -k == source extruder%s" % (len([a for a in ams if a[2] is not None]), (" BAD %s" % bad) if bad else ""))
ctl("AMS-SLOT", any(a[2] is not None and a[1] % 4 + 1 != a[2] for a in ams), "every suffix shifted by one slot")
cover = sorted({int(r[2]) for r in rows}) == list(range(1, len(SPEC["plates"]) + 1))
gate("COVER", cover, "every kit plate has STL rows (%d STL)" % len(rows))
rows.sort(key=lambda r: (int(r[2]), r[0]))
(OUT / "stl/parts.tsv").write_text("file\tplate\tkit_plate_no\tams_slot\tsource_plate_gcode_sha256\tsha256\tsource\n" + "".join("\t".join(r) + "\n" for r in rows))
(OUT / "stl/SHA256SUMS").write_text("".join("%s  %s\n" % (r[5], r[0]) for r in sorted(rows)))
(OUT / "stl/README.txt").write_text(
    "MERIDIAN 380 N14 printable parts, extracted from the meshes inside the sliced plate projects packed in kit-%s (AirbusA380.gcode.3mf sha256 %s).\n"
    "Plate frame (each STL sits where it sits on its plate). Suffix -N = AMS slot N (1 white #F3F1E9, 2 charcoal #383C42, 3 alloy #A9ADB2, 4 red #CF263B);\n"
    "one part per colour body, so print parts of one name together as a multi-colour object. parts.tsv maps every file to its kit plate, that plate's\n"
    "G-code sha256 and its source. P1A and P3 are byte copies of the N12 files (same plate G-code). Not included (not printable parts): fore-plate\n"
    "modifiers and blockers. P0-* = pre-print fit proof plates (P0W white tubes/caps, P0A alloy+charcoal WR/BR lowers). No C1 coupon plate in N14.\n"
    "N14 gear: each leg is a white tube (fixed, in the wing/body pocket) + white cap + alloy rod (sliding oleo) + alloy fork + bogie halves; the nose\n"
    "is N-tube + N-cap + N-rod + N-yoke + N-wheel-L/R. See data/n14/ASSEMBLY-gear.md.\n" % (TAG, ksha))

# ---------------------------------------------------------------- editable-3mf/
NAMES = {"P1F": "P1F-fore-body", "P1A": "P1A-aft-body-tail", "P2": "P2-wings-stabs-spars", "P3": "P3-engines-ndoors", "STAND": "STAND-c070"}
files = {}
for slot, (s, pl, n, g) in src.items():
    files.setdefault(s, []).append((n, slot, pl))
ed = []
for s, lst in sorted(files.items(), key=lambda x: min(t[0] for t in x[1])):
    slots = [t[1] for t in sorted(lst)]
    fn = (NAMES[slots[0]] if len(slots) == 1 and slots[0] in NAMES else "G1-gear-" + "-".join(slots)) + ".3mf"
    shutil.copyfile(s, OUT / "editable-3mf" / fn)
    with zipfile.ZipFile(OUT / "editable-3mf" / fn) as z:
        okp = all(hashlib.sha256(z.read("Metadata/plate_%d.gcode" % pl)).hexdigest() == KG[n][0]
                  and hashlib.md5(z.read("Metadata/plate_%d.gcode" % pl)).hexdigest() == KG[n][1] for n, sl, pl in lst)
    gate("KIT-PLATES %s" % fn, okp, "%s: kit plates %s == file plates %s (sha256 + md5)" % (rel(s), [t[0] for t in sorted(lst)], [t[2] for t in sorted(lst)]))
    ed.append((fn, slots, rel(s)))
with zipfile.ZipFile(OUT / "editable-3mf" / ed[0][0]) as z:
    ctl("KIT-PLATES wrong plate", hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest() != KG[2][0], "%s plate_1 vs kit plate_2" % ed[0][0])
(OUT / "editable-3mf/SHA256SUMS").write_text("".join("%s  %s\n" % (sha(OUT / "editable-3mf" / f), f) for f, _, _ in sorted(ed)))
(OUT / "editable-3mf/README.txt").write_text(
    "Editable sources for kit-%s (N14, AirbusA380.gcode.3mf sha256 %s).\nThere is NO single combined editable project: the kit is packed from %d per-plate "
    "Bambu Studio project files covering its %d plates. They are the exact source files the pack read (file sha256 in SHA256SUMS; KIT-PLATES checks every\n"
    "kit plate G-code against its plate in these files, sha256 + md5). Each carries the meshes, object-level extruder + per-object/modifier settings and its own G-code.\n\n"
    "  %-34s %-22s %s\n" % (TAG, ksha, len(ed), len(SPEC["plates"]), "file", "kit plate(s)", "source") +
    "".join("  %-34s %-22s %s\n" % (f, ",".join(sl), s) for f, sl, s in ed) +
    "\nCaveats: a re-slice is not byte-identical to the shipped G-code (slicer nondeterminism), so the gates hold only for the packed file; object-level\n"
    "layer-height overrides are ignored by the CLI/GUI path (print-level settings apply). The gear project's object-level extruders were not patched\n"
    "(the kit's OBJ-SINGLE patch is applied in the packed kit only).\n")

# ---------------------------------------------------------------- kit gate lines (from the pack logs)
logs = ["kit-%s-chain.log" % TAG, "kitid-%s.log" % TAG, "byteid-%s.log" % TAG, "byteid13-%s.log" % TAG, "gates-%s.log" % TAG, "kitmatch-%s.log" % TAG, "reslice-%s.log" % TAG]
kl = []
for f in logs:
    kl += [l.rstrip() for l in (KD / f).read_text().splitlines() if re.search(r"\b(GATE|CONTROL|CAP|PASS|FAIL)\b", l)]
def unexplained(kl, km):
    """FAIL lines not covered by the one disclosure: KIT-MATCH-SRC FAIL 1 whose only BAD plate is STAND ['stand-print.stl'] (slicer facet count)."""
    bads = [l.strip() for l in km if " BAD " in l]
    out = []
    for l in kl:
        if not re.search(r"\bFAIL\b", l) or "NEGATIVE CONTROL OK" in l or "as required" in l or re.match(r"\s*CONTROL", l):
            continue
        if l.startswith("GATE KIT-MATCH-SRC") and l.rstrip().endswith("FAIL 1") and bads == ["STAND 1 parts matched 0, BAD ['stand-print.stl']"]:
            continue
        out.append(l)
    return out + [b for b in bads if not b.startswith("STAND 1 parts matched 0, BAD ['stand-print.stl']")]


km = (KD / ("kitmatch-%s.log" % TAG)).read_text().splitlines()
other = unexplained(kl, km)
gate("KIT-GATES", not other, "%d gate/control lines from %d logs; only FAIL = the disclosed KIT-MATCH-SRC STAND facet-count line; other FAIL lines %d%s" % (
    len(kl), len(logs), len(other), (": " + " | ".join(o.strip()[:120] for o in other[:4])) if other else ""))
ctl("KIT-GATES planted G1A BAD", bool(unexplained(kl, km + ["  G1A   42 parts matched 41, BAD ['WR-rod-3']"])), "a second BAD plate in the KIT-MATCH log")
broken = [l for l in kl if "CONTROL BROKEN" in l]
gate("KIT-CONTROLS", not broken, "%d broken controls" % len(broken))
for f in list(logs) + ["kit-inputs-%s.json" % TAG, "kit-%s-packrec.json" % TAG, "kit-%s-totals.json" % TAG, "kit-%s-gated.json" % TAG,
                       "kit-%s-kitid.json" % TAG, "kit-%s.sha256" % TAG, "pack-%s.log" % TAG, "kit-%s-chain-freeze.log" % TAG]:
    shutil.copyfile(KD / f, OUT / "data/n14/kit" / f)
(OUT / "data/n14/kit/README.txt").write_text("kit-%s pack records (pack_n14.sh): inputs, packrec, totals, KIT-ID hashes and every gate log. "
                                             "KIT-MATCH-SRC STAND FAIL = slicer import facet count (57284 vs 57758 STL; area/volume/inertia equal to 1e-7; N12 s4a reads the same way), disclosed.\n" % TAG)

# ---------------------------------------------------------------- plate tables
pn = {}
for r in rows:
    pn.setdefault(r[1], set()).add(r[0].rsplit("-", 1)[0])
th = tg = tc = 0
T = ["| # | Plate | Time h | Time | Grams | Colour changes | Plate G-code sha256 |", "|---|---|---|---|---|---|---|"]
for p in TOT["plates"]:
    h = p["time_h"]; th += h; tg += p["grams"]; tc += p["changes"]
    T.append("| %d | %s | %.3f | %d:%02d | %.2f | %d | `%s` |" % (p["n"], p["slot"], h, int(h), round(h % 1 * 60), p["grams"], p["changes"], p["gcode_sha256"][:16]))
T.append("| | **Kit** | **%.3f** | **%d:%02d** | **%.2f** | **%d** | caps 68 h / 920 g / 800 / 4 colours |" % (th, int(th), round(th % 1 * 60), tg, tc))
gate("TOTALS", abs(th - 53.794) < 0.6 and th <= 68 and tg <= 920 and tc <= 800, "%.3f h / %.2f g / %d changes (caps 68 / 920 / 800)" % (th, tg, tc))
(OUT / "data/n14/PLATES.md").write_text("# MERIDIAN 380 N14 — plates (kit-%s, sha256 %s)\n\nPacked XML prediction time (prep-inclusive), XML mass, net colour changes (D6).\n\n%s\n"
                                         % (TAG, ksha, "\n".join(T)))
S = ["# MERIDIAN 380 N14 — AMS slot and plate map (kit-%s, sha256 %s)" % (TAG, ksha), "", "## AMS slots", "", "| Slot | Colour |", "|---|---|",
     "| 1 | white #F3F1E9 |", "| 2 | charcoal #383C42 |", "| 3 | alloy #A9ADB2 |", "| 4 | red #CF263B (aft tail only) |", "", "## Plates", "",
     "| # | Plate | Objects | Time h | Grams | Colour changes | Plate G-code sha256 |", "|---|---|---|---|---|---|---|"]
for p in TOT["plates"]:
    S.append("| %d | %s — %s | %s | %.2f | %.2f | %d | `%s` |" % (p["n"], p["slot"], p["title"], ", ".join(sorted(pn.get(p["slot"], []))), p["time_h"], p["grams"], p["changes"], p["gcode_sha256"][:16]))
S += ["", "Kit totals: %.2f h / %.2f g / %d colour changes; caps 68 h / 920 g / 800 / 4 colours." % (th, tg, tc),
      "Changed vs N12 (kit-n12): P1F (A7/M1 nose receiver + N13 B pockets), P2 (N13 W pockets), the whole gear (G1W/G1A/P0W/P0A: telescopic oleo legs, "
      "nose leg moved from P1F-printed socket to the gear plates), STAND (c070, column +0.70). P1A and P3 are byte-identical to kit-n12. No C1 coupon plate.",
      "Part suffix -N in stl/ = AMS slot N. The stand and G1W print in white only; P2 in alloy only (0 changes)."]
(OUT / "data/n14/SLOT-PLATE-MAP.md").write_text("\n".join(S) + "\n")

# ---------------------------------------------------------------- views
VW = {"stand-ams.png": "stand-ams.png", "stand-grey.png": "stand-grey.png", "stand-side-ams.png": "stand-side-ams.png",
      "table-side-ams.png": "table-side-ams.png", "table-side-grey.png": "table-side-grey.png", "owner-gear-crop-N12-N14.png": "owner-gear-crop-N12-N14.png"}
for a, b in VW.items():
    shutil.copyfile(RND / a, OUT / "views/n14" / b)
gate("VIEWS", all((OUT / "views/n14" / b).stat().st_size > 50000 for b in VW.values()), "%d views from %s" % (len(VW), RND))

# ---------------------------------------------------------------- assembly guide
shutil.copyfile(Path(__file__).with_name("ASSEMBLY-gear-n14.md"), OUT / "data/n14/ASSEMBLY-gear.md")
(OUT / "data/n14/GATES.txt").write_text("\n".join(L) + "\n\n# kit gate lines (pack logs)\n" + "\n".join(kl) + "\n")
mf = sorted(p for p in OUT.rglob("*") if p.is_file() and p.name != "publish-manifest.sha256")
(OUT / "data/n14/publish-manifest.sha256").write_text("".join("%s  %s\n" % (sha(p), p.relative_to(OUT)) for p in mf))
L.append("INFO MANIFEST %d files in data/n14/publish-manifest.sha256 (GATES.txt is listed as written before this line)" % len(mf))
print("\n".join(L))
print("STAGE %s kit %s (%s) -> %s: %d STL, %d editable, totals %.3f h / %.2f g / %d ch -> %s" % (
    OUT, TAG, ksha, "PASS" if not FAIL else "FAIL %s" % FAIL, len(rows), len(ed), th, tg, tc, "PASS" if not FAIL else "FAIL"))
sys.exit(1 if FAIL else 0)
