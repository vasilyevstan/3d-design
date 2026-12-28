"""C33 current-claim gates. Run on a staged export with C32_BASE at 5a2a2c6."""
import hashlib
import json
from pathlib import Path
import re

import c31pack as pack
from c32base import BASE
from c32installed import hashes
from c33pack import PINNED


MODEL = Path(__file__).resolve().parents[1]
DATA = MODEL / "data"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def data(key):
    return json.loads((DATA / (key + ".json")).read_text())


def flat(text):
    return " ".join(text.split())


def gate(name, live, faults):
    rejected = list(faults)
    assert live and rejected and not any(rejected), (name, live, rejected)
    print(f"GATE DOCS {name} PASS / NEGATIVE CONTROL OK: faults rejected {len(rejected)}")


def costs(text, rows, archive):
    def total(end):
        subtotal = {k: sum(rows[i][k] for i in range(1, end + 1))
                    for k in ("seconds", "grams", "changes_j7", "seeded")}
        return dict(subtotal, hms=pack.L.hms(subtotal["seconds"]), sha256=archive)

    def line(row, cap):
        if cap is None:
            ceiling = "Kit and proofs capped separately"
        else:
            hours = (pack.L.hms(cap[0]) if cap[0] % 60 else
                     f"{cap[0] // 3600}:{cap[0] // 60 % 60:02}")
            ceiling = f"{hours} / {cap[1]} / {cap[2]}"
        return [row["hms"], f'{row["grams"]:.2f} g', f'{row["changes_j7"]} / {row["seeded"]}',
                ceiling, "NOT PASS", f'`{row["sha256"]}`']

    names = {6: "PJ-T32", 7: "PJ-S31"}
    expected = {names.get(k, str(k)): line(r, pack.CAPS[k]) for k, r in rows.items()}
    expected.update({"Kit P1–P5": line(total(5), pack.KIT_CAP), "All seven": line(total(7), None)})
    table = [[c.strip() for c in s.strip("|").split("|")] for s in text.splitlines()
             if s.startswith("| ") and s.count("|") == 10]
    return len(table) == 11 and {row[0]: row[3:] for row in table[2:]} == expected


def links(text, review):
    targets = re.findall(r"\]\(([^)]+)\)", text + "\n" + review)
    for link in targets:
        if link.startswith("https://"):
            if (link not in text.split("## Scale and sources")[-1] and
                    not re.fullmatch(r"https://github.com/vasilyevstan/3d-design/tree/[0-9a-f]{7,40}/Boeing747", link)):
                return False
            continue
        path, _, anchor = link.partition("#")
        p = MODEL / (path or "README.md")
        if not p.exists() or not p.resolve().is_relative_to(MODEL):
            return False
        if anchor and not any(s.lstrip("# ").lower().replace(" ", "-") == anchor
                              for s in p.read_text().splitlines() if s.startswith("#")):
            return False
    return [x for x in targets if x.endswith(".3mf")] == ["Boeing747.gcode.3mf"]


def physical(text):
    t = flat(text)
    proof = t.split("## Owner proof sheet")[-1].split("## Known deviations")[0]
    return ("Print PJ-T32 first" in t.partition("## Plates")[0] and "Physical status: NOT PASS" in t
            and all(s in proof for s in ("Print PJ-T32 first", "C03 T6", "C03 T7", "4.4 N", "25 cycles",
                                         "C04 T1/T2", "120 fps", "25/25", "145 ± 5 g", "T6-N", "T-Q",
                                         "PJ-S31", "K-6", "0.05 mm", "4.0 mm"))
            and proof.count("NOT PASS") >= 8 and "Lift each modelled stock block away" in t
            and "Dry-fit all five upright units" in t and "No wire" in t and "no wire" in t
            and not re.search(r"OD1|4\.24 mm|9\.52 mm|SIDE-DOWN|Print PJ-T31|physical (?:status: )?PASS", t, re.I))


def brand(text, review):
    intro = text.split("## Plates")[0]
    ams = text.split("| AMS slot")[1].split("**Print orientations")[0]
    alts = re.findall(r"!\[([^]]*)\]", text)
    root = [s for s in (MODEL.parent / "README.md").read_text().splitlines() if "](Boeing747/)" in s]
    livery = [p for p in text.split("\n\n") if p.startswith("The colour bands follow")]
    scope = " ".join([intro, ams, review.splitlines()[0], *alts, *root,
                      *[p.split("Reference airframe")[0] for p in livery]])
    return (len(root) == len(livery) == 1 and len(alts) >= 2 and
            not re.search(r"\b(evergreen|die\s+hard|imdb|film|movie|n473ev)\b", scope, re.I))


def main():
    assert MODEL != BASE
    readme = (MODEL / "README.md").read_text()
    review = (MODEL / "REVIEW.md").read_text()
    old = (BASE / "REVIEW.md").read_text()
    head = "## Candidate 32 — "
    current = review.split(head)[0]

    def history(t):
        return (t.count(head) == 1 and t[t.index(head):] == old[old.index(head):]
                and t.count("## Candidate 33 — ") == 1)

    gate("history", history(review), [history(review.replace("**C31c:", "**Changed:"))])
    job, = MODEL.glob("*.gcode.3mf")
    blend, = MODEL.glob("*.blend")
    assert not any(p.is_dir() and re.fullmatch("[Cc][0-9]+", p.name) for p in MODEL.iterdir())
    archive = sha(job)
    src = data("c33-sources")
    meta = data("pack_manifest")
    pack.CAPS.update({1: (39300, 285, 199), 3: (17909, 99.14, 105), 5: (9000, 36, 55)})
    pack.NAMES[6] = "PJ-T32 captive main proof"
    raw = pack.read_plates(job)
    rows = pack.manifest_of(raw)
    assert pack.g_plates(raw)[0] and pack.g_caps(rows)[0] and pack.g_seed(raw, rows)[0]
    assert pack.g_bytes(raw, PINNED)[0]
    am7 = data("c33-p3")
    assert am7["sha"] == rows[3]["sha256"] == src["p3_stream_sha256"]
    assert am7["trial"] == "FB1" and len(am7["gates"]) == 10
    assert all(" PASS / NEGATIVE CONTROL OK" in s for s in am7["gates"])
    assert meta["gates_ok"] and not meta["controls_broken"]
    assert {str(k): row for k, row in rows.items()} == meta["plates"]
    assert archive == src["pack_sha256"] == meta["pack_sha256"]
    assert sha(blend) == src["blend_sha256"]
    assert src["base"] == "5a2a2c64f438111b0a5d83b54a38385d23cfd95f"
    before = pack.read_plates(BASE / job.name)
    assert {k for k in rows if before[k]["bytes"] == raw[k]["bytes"]} == {2, 4, 7}
    for folder, k in (("p5", 5), ("pjt", 6)):
        t = data(folder + "_travel")
        binding = src["gear"][folder]
        assert sha(DATA / (folder + "_travel.json")) == binding["travel_sha256"]
        assert t["stream_sha256"] == binding["stream_sha256"] == rows[k]["sha256"]
        for field in ("parser_blob_sha", "input_sha256", "params_sha"):
            assert t[field] == binding[field]
        for file, digest in t["parser_blob_sha"].items():
            blob = (MODEL / "scripts" / file).read_bytes()
            assert hashlib.sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest() == digest
        assert all(f"{x:.5f}°" in current or f"{x:.5f}–" in current
                   for n in ("body_1", "body_3") for x in t["units"][n]["climb"])
    ref, after = hashes(BASE / "stl"), hashes(MODEL / "stl")
    assert ref == src["base_stl_sha256"]
    assert after == data("sha256")["installed"] == data("c33-frozen")["installed"]

    def identity(text, meshes):
        delta = {n for n in meshes if meshes[n] != ref.get(n)}
        return (len(meshes) == 87 and set(meshes) == set(ref) and len(delta) == 11
                and delta == set(data("sha256")["changes"])
                and "11 changed meshes and 76 unchanged files" in flat(text)
                and "P1, P3, P5 and PJ-T32 changed. P2, P4 and PJ-S31 are byte-identical" in flat(text))

    stand = next(n for n in after if n.startswith("Stand_"))
    gate("frozen plates / STLs", identity(readme, after),
         [identity(readme, {**after, stand: "fault"}), identity(readme.replace("P2, P4", "P1, P4"), after)])
    faults = ["2:04:34", "3.51 g", "44 / 45", "10:55 / 285 / 199", "NOT PASS", "40:13:04", "828.28 g",
              "4:44:03", "96.38 g", "4:58:29 / 99.14 / 105",
              "930 / 934", archive, *[r["sha256"] for r in rows.values()]]
    gate("plates / caps / SHA", costs(readme, rows, archive),
         [costs(readme.replace(s, "fault"), rows, archive) for s in faults])
    gate("physical", physical(readme), [physical(readme + " Physical PASS")] +
         [physical(readme.replace(s, "fault")) for s in ("Print PJ-T32 first", "Lift each modelled stock block away",
                                                         "4.4 N", "C04 T1/T2", "Dry-fit all five upright units")])
    geo = data("geometry")
    cg = data("cg")
    assert geo["c32_wing"] and geo["c33"] == "F1d AM4"
    numbers = [f'{geo["gear"][f"Gear_{s}_{fam}"]["installed_stop"]["to_airframe_deg"]:.2f}°'
               for s in "LR" for fam in ("Body", "Wing")]
    numbers += [f'{cg["cg"][0]:.3f} mm', f'{cg["mass"]:.2f} g']
    wings = list(am7["rows"].values())
    assert len(wings) == 2
    courses = [v for w in wings for v in w["tongue"].values()]
    s92 = [w["release"]["0.92"] for w in wings]
    common = ["Engine road XOR 0 vs the air6 recipe, key proof retained",
              "R-C33-P3STOCK", "C04b", "FB1", "38:41:57", "828.28 g", "40:13:04", "857.41 g",
              f'{max(c["max_span"] for c in courses):.3f} mm',
              f'{max(c["straight"] for c in courses):.3f} mm',
              f'{max(c["hang"] for c in courses):.3f} mm',
              "/".join(f'{v["pull"]:.3f}' for v in s92) + " mm",
              "engine STL hashes match `5a2a2c6`", "directed XOR 32683/31580/31450/31993",
              "maximum H 2.330/1.954/2.695/2.327 mm", "paired |ΔE| 0.11029/0.00717/0.01216/0.16375",
              "report-only under AM1 B8", "`air13` is the historical modelled-bar recipe",
              "R-C32-CAD", "0.001861720", "0.02625", "0/32", "R-P3-ZD", "FG1", "16.62", "13.38",
              "R-C33-FILLET", "R-C33-KEYEND", "R-C33-P3GAP", "0.202902", "0.24533", "N/A – printed pin, C32 A2",
              "1.30 mm in u", "≥ 1.16 mm in v", "1.271–1.272 mm", "12.4 MPa", "13.6 MPa", "15.8 MPa",
              "0.002902 mm", "0.029264 mm", "0.002°", "C09b", "Print PJ-T32 first", "NOT PASS"]
    for doc, terms in ((readme, numbers + ["C32_WING=1", "C33_ROOT=F1d", "c33pack.py"]),
                       (current, [archive, sha(blend), PINNED[3], "96.5/96.3%", "37.4/37.9%", "10.4/10.4%",
                                  "0.018", "0.012", "5.196", "R-C33-NATIVEAFT", "R-C33-NATIVEWING", "0.0400165",
                                  "0.00015", "9.05543°", "flipped stance row", "1.29325", "0.04541"])):
        required = set(common + terms)
        missing = required - {w for w in required if w in flat(doc)}
        assert not missing, missing
        gate("README measurements" if doc == readme else "REVIEW measurements", not missing,
             [all(w in flat(doc).replace(s, "fault") for w in required) for s in sorted(required)])
    gate("links", links(readme, current), [links(readme.replace("c33-stand.png", "broken.png"), current),
                                           links(readme + " [stale](old.3mf)", current)])
    gate("brand", brand(readme, review), [brand("Evergreen " + readme, review)])
    print(f"C33 DOCS PASS: {archive}; blend {sha(blend)}; physical NOT PASS")


if __name__ == "__main__":
    main()
