"""Verify the installed C35 print file, evidence and current claims, without slicing."""
import json
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import c31pack as pack
from c33docs import MODEL, brand, data, flat, gate, hashes, links, sha
from c35kit import CFG, FROZEN_INDEX, HELD, LIMITS, ORDER, stripped

BASE = "e6381b47fd21ca4d7c1295960235d6f5b5067a89"
PRINT = "2d65d3d2103c495b38821e2edadf0bbf7987e868c4cb6e478cc3d66eb6bb2319"
FIGURES = {f"views/c35-{s}.png" for s in ("pw-r", "underside", "root-joint", "pe")}


def previous(path):
    return subprocess.check_output(["git", "show", BASE + ":Boeing747/" + path], cwd=MODEL).decode()


def claims(name, text, terms):
    text = flat(text)
    missing = [s for s in terms if s not in text]
    assert not missing, (name, missing)
    gate(name, not missing, [all(s in text.replace(fault, "?") for s in terms) for fault in terms])


def inventory(src):
    pins = src["files"]
    assert set(pins) == FIGURES | {"Boeing747.gcode.3mf", "Boeing747.blend", "data/geometry.json",
                                   "data/sha256.json", "data/pack_manifest.json", "data/c35-ledger.json",
                                   "data/c35-gates.json"}
    live = {k: sha(MODEL / k) for k in pins}
    gate("file hashes", live == pins, [{**live, k: "fault"} == pins for k in pins])
    meshes, old = data("sha256"), json.loads(previous("data/sha256.json"))["installed"]
    installed = meshes["installed"]
    moved = data("geometry")["c35"]["lights"]
    assert len(moved) == 4 and all(old[k] == installed[v] for k, v in moved.items())
    assert len(meshes["frozen"]) == 80 and len(installed) == src["stl_count"] == 87
    assert meshes["frozen"] == {k: v for k, v in old.items() if installed.get(k) == v}
    actual = hashes(MODEL / "stl")
    gate("STLs", actual == installed, [{**actual, k: "fault"} == installed for k in installed])
    log = data("c35-gates")

    def valid(groups):
        lines = [s for k, v in groups.items() for s in v["gates" if k == "cad" else "lines"]]
        return (len(lines) == src["gate_lines"] == 100 and
                all(" PASS / NEGATIVE CONTROL OK:" in s for s in lines) and
                groups["paired"]["negative"] == [False] * 3)

    gate("evidence", valid(log), [valid({k: v for k, v in log.items() if k != drop}) for drop in log] +
         [valid({**log, "paired": {**log["paired"], "negative": [False, True, False]}})])


def streams(src, ledger):
    job, = MODEL.glob("*.gcode.3mf")
    blend, = MODEL.glob("*.blend")
    meta, old = data("pack_manifest"), json.loads(previous("data/pack_manifest.json"))
    assert meta["pack"] == job.name and meta["gates_ok"] and not meta["controls_broken"]
    assert meta["pack_sha256"] == src["pack_sha256"] == src["files"][job.name] == PRINT
    assert meta["blend_sha256"] == src["blend_sha256"] == src["files"][blend.name]
    assert src["base_pack_sha256"] == old["pack_sha256"] and src["gear"] == data("c34-sources")["gear"]
    assert meta["physical"] == src["physical"] == ledger["physical"] == "NOT PASS"
    assert meta["selection"] == "L4 chamfer" and src["plate_order"] == list(ORDER)
    assert src["kit_indices"] == list(range(1, 8)) and src["proof_indices"] == [8, 9, 10]
    with ZipFile(job) as z:
        assert stripped(job) and z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        labels = [{m.get("key"): m.get("value") for m in p.findall("metadata")}
                  for p in ET.fromstring(z.read(CFG)).findall("plate")]
        assert [(p["plater_id"], p["plater_name"], p["gcode_file"]) for p in labels] == [
            (str(i), name, f"Metadata/plate_{i}.gcode") for i, name in enumerate(ORDER, 1)]
    live = pack.read_plates(job)
    rows = pack.manifest_of(live)
    assert set(live) == set(range(1, 11)) and set(ledger["plates"]) == set(ORDER)
    for i, name in enumerate(ORDER, 1):
        h, r = live[i]["h"], ledger["plates"][name]
        rows[i].update(name=name, changes=h["changes"])
        assert r["index"] == i and live[i]["md5_ok"] and r["grams_by_used_slot"] == h["slots"]
        assert all(r[k] == h[k] for k in ("layers", "max_z", "seconds", "grams", "changes", "sha256"))
        assert r["seeded"] == rows[i]["seeded"]
    reference = {int(k): v for k, v in meta["plates"].items()}
    gate("streams", rows == reference,
         [{**rows, i: {**r, "sha256": "fault"}} == reference for i, r in rows.items()])
    pins = {**HELD, **{n: old["plates"][str(i)]["sha256"] for n, i in FROZEN_INDEX.items()}}
    expected = {k: v["sha256"] for k, v in src["frozen_streams"].items()}
    frozen = {k: ledger["plates"][k]["sha256"] for k in pins}
    gate("held streams", frozen == expected == pins, [{**frozen, k: "fault"} == pins for k in pins])
    for key, count in (("kit", 7), ("all_plates", 10)):
        total = {k: round(sum(rows[i][k] for i in range(1, count + 1)), 2)
                 for k in ("seconds", "grams", "changes", "seeded")}
        assert total == ledger[key] == meta[key], key


def tables(ledger):
    caps = ledger["caps_seconds_grams_seeded"]
    assert all(list(v) == caps[k] for k, v in LIMITS.items())
    owner, review = {}, {}
    for name, r in {**ledger["plates"], "Kit": ledger["kit"], "All ten": ledger["all_plates"]}.items():
        cost = [pack.L.hms(r["seconds"]), f'{r["grams"]:.2f} g', f'{r["changes"]} / {r["seeded"]}']
        pin = f'`{r.get("sha256", PRINT)}`'
        ceiling = "Kit and proofs capped separately"
        if name != "All ten":
            t, g, n = caps["kit" if name == "Kit" else name]
            assert r["seconds"] <= t and r["grams"] <= g and r["seeded"] <= n, name
            time = pack.L.hms(t) if t % 60 else pack.L.hms(t)[:-3]
            ceiling = f"{time} / {g} / {n}"
        owner[name] = [*cost, ceiling, ledger["physical"], pin]
        if name not in FROZEN_INDEX:
            review[name] = [" / ".join(cost), "See ten-plate archive below" if name == "Kit" else pin]
    return owner, review


def matches(text, expected, ledger=None):
    rows = [[s.strip() for s in line.strip("|").split("|")] for line in text.splitlines()
            if line.startswith("| ") and line.count("|") == (10 if ledger else 4)]
    if not ledger:
        rows = [r for r in rows if r[0] in expected]
    else:
        rows = rows[2:]
        if [r[0] for r in rows[:2]] != ledger["proof_order"]:
            return False
        for name, desc, *_ in rows:
            if name in ledger["plates"] and not desc.startswith(f'Plate {ledger["plates"][name]["index"]}:'):
                return False
    return len(rows) == len(expected) and {r[0]: r[3 if ledger else 1:] for r in rows} == expected


def cell(doc, label, column, expected):
    rows = [line.split("|") for line in doc.splitlines() if line.startswith(f"| {label} |")]
    return len(rows) == 1 and len(rows[0]) > column and rows[0][column].strip() == expected


def fit_result(log):
    # Use the deposited bounds from both hands, not the nominal pocket depth.
    fits = [log["fit" + hand] for hand in "RL"]
    gaps = [(a - b) * sign for r in fits for a, b, sign in
            zip(r["aperture"], r["body"], (-1, 1, -1, 1), strict=True)]
    spare = min(min(row[1] for row in r["roof"]) - r["tip"] for r in fits)
    wall = min(log["cad"]["wall"][hand + "_wall"] for hand in "RL")
    assert wall >= 1.60 and .05 <= min(gaps) <= max(gaps) <= .30 and spare >= .30
    # The second method is the independent V1b replay, not another Run 4 measurement.
    return (f"CAD wall ≥ {wall:.4f} mm; no modeled sweep clash. Run 4 path gate: "
            f"{min(gaps):.5f}–{max(gaps):.5f} mm per side and ≥{spare:.5f} mm roof spare. "
            "Independent conservative capsule replay: 0.12304–0.14900 mm per side and ≥0.35125 mm roof spare; "
            "both methods pass the 0.05–0.30 mm side and ≥0.30 mm roof limits.")


def proof_order(text, ledger):
    def label(name):
        plate = ledger["plates"][name]
        h, m = divmod((plate["seconds"] + 30) // 60, 60)
        return f"(plate {plate['index']}, {h}:{m:02})"

    wing, coupon = ledger["proof_order"]
    lead = (f"**Print {wing} first {label(wing)}, then {coupon} {label(coupon)}.** "
            "Do not start P1, PW-L or PE until the owner's photos of both proofs show a sound wing, "
            "a clean belly sample and a good root fit. **Physical status: NOT PASS.** "
            "A clean preview is not a finish test.")
    intro = text.partition("## Plates and proof jobs")[0]
    blocks = [flat(p) for p in intro.split("\n\n")]
    steps = re.findall(r"^\d+\. \*\*([^*]+)\*\*", intro, re.M)
    return (len(blocks) > 1 and blocks[1] == lead and text.count("**Print PW-R first") == 1 and
            steps == ["PW-R is the real right wing.", "PB-C35 is a white belly and tenon sample.",
                      "Stop on a defect."] and
            "Keep P1, PW-L and PE on hold until both proof photos pass." in flat(intro) and
            not re.search(r"\b(?:start|print) (?:P1|PW-L|PE) (?:first|before)\b", flat(text), re.I))


def stability(review):
    # C07 measured bead envelopes. The 0.10 slicer setting isn't the measured gap.
    measured = ("Each wing has a nominal 10 mm brim, but bonding and stability are unproven. "
                "The sliced wing’s centre of gravity is 9.41–9.42 mm outside the bare root footprint, "
                "and the deposited bead envelopes leave a minimum 0.222 mm brim-to-root gap. "
                "Even if fully bonded, the calculated static margin is only 0.27–0.28 mm. "
                "Only the four flap-track tab starts get tree support.")
    l1 = flat(review).partition("tongue stock and seat pads are gone. ")[2].partition(" - **L2:**")[0]
    return (l1 == measured and review.count(measured.split(". ")[0]) == 1 and
            "10 mm brim (.22 gap, not bonded; not a stability aid). Wing stability rests on root adhesion; "
            "NOT PASS until the PW-R proof." in flat(review) and
            not re.search(r"\bbrim\b[^.]*\b(?:guarantees|steadies|zero gap)\b", flat(review), re.I))


def v2_controls(text, review, ledger):
    def check(label, doc, valid, old, new):
        wrong = doc.replace(old, new, 1)
        assert wrong != doc, f"{label}: mutation did not run"
        gate("V2 " + label, valid(doc), [valid(wrong)])

    result = fit_result(data("c35-gates"))
    check("roof 9.38571", review, lambda doc: cell(doc, "G2 fit", 2, result),
          "≥0.38571 mm roof spare", "≥9.38571 mm roof spare")
    check("zero-gap guarantee", review, stability,
          "Each wing has a nominal 10 mm brim, but bonding and stability are unproven.",
          "The 10 mm brim has zero gap and guarantees a stable wing.")
    check("P1 before photos", text, lambda doc: proof_order(doc, ledger),
          "A clean preview is not a finish test.", "A clean preview is not a finish test. Start P1 before either photo.")
    recipes = {}
    for name in ("PW-R", "PW-L"):
        recipe = ledger["plates"][name]["recipe"]
        settings = recipe["settings"]
        assert settings["brim_object_gap"] == "0.10" and settings["support_type"] == "tree(manual)"
        assert len(recipe["paint"]["tabs"]) == 4
        recipes[name] = (f"Root down, 0.16 mm after 0.20 first; {settings['brim_width']} mm brim, "
                         "trees at four tab starts, lamp tower")
    check("40 mm brim", text, lambda doc: all(cell(doc, k, 3, v) for k, v in recipes.items()),
          "10 mm brim, trees at four tab starts", "40 mm brim, trees at four tab starts")


def main():
    src, ledger = data("c35-manifest"), data("c35-ledger")
    assert src["base"] == BASE and ledger["cameras"]["C34-below"] == ledger["cameras"]["C35-below"]
    inventory(src)
    streams(src, ledger)
    text = (MODEL / "README.md").read_text()
    current, sep, past = (MODEL / "REVIEW.md").read_text().partition("## Candidate 34 — ")
    old = previous("REVIEW.md")
    assert sep and current.count("## Candidate 35 — ") == 1
    gate("history", old.endswith(sep + past), [old.endswith(sep + past + "edit")])
    owner, review = tables(ledger)
    for name, doc, expected, ref in (("README", text, owner, ledger), ("REVIEW", current, review, None)):
        faults = {value for row in expected.values() for value in row}
        gate(name + " costs / caps / SHA", matches(doc, expected, ref),
             [matches(doc.replace(value, "?"), expected, ref) for value in faults])
    bad_time = pack.L.hms(ledger["plates"]["PW-R"]["seconds"] + 3600)
    gate("PW-R +1 hour", matches(text, owner, ledger),
         [matches(text.replace(owner["PW-R"][0], bad_time), owner, ledger)])
    plates = ledger["plates"]
    assert ledger["proof_order"] == ["PW-R", "PB-C35"] and ledger["after_photos"] == ["P1", "PW-L", "PE"]
    v2_controls(text, current, ledger)
    assert plates["PB-C35"]["recipe"]["settings"] == plates["P1"]["recipe"]["settings"]
    engines = plates["PE"]["objects"]
    assert len(engines) == 4 and all((r["raft_layers"], r["enable_support"], r["raft_first_layer_expansion"])
                                      == ("0", "0", "-1") for r in engines.values())
    belly, diag = ledger["belly_L5"], ledger["diagnosis_C34_M1"]
    coupon, keel = ("–".join(map(str, belly[k])) for k in ("coupon_x_mm", "unproven_keel_x_mm"))
    common = ["Physical status: NOT PASS", "Print PW-R first", "owner's photos",
              f"PB-C35 proves the X{coupon} belly only; the rear belly keel X{keel} (24 mm first road without "
              "interface underneath) is unproven until the owner's P1 print. Check it on the print.",
              f'{belly["longest_first_road_mm_C34_C35"][1]} mm', "0.25 mm beneath",
              "raft_layers 0, enable_support 0, raft_first_layer_expansion −1 (inactive, inherited); "
              "C34 engine recipe unchanged.", *FIGURES, "data/c35-manifest.json", "data/c35-ledger.json",
              "data/c35-gates.json", "data/pack_manifest.json", BASE[:7]]
    claims("README", text, common + ["1:160 kit (C35)", "then PB-C35 (plate 8, 0:43)",
           "Do not start P1, PW-L or PE until", "down and inboard at 45°", "Do not re-slice",
           "check whether the brim bonds to the root", "root lift or tip wobble", "send photos before printing PB-C35",
           "No strand should hang below the outboard land of the outer pylon slot.",
           "At about 40, 80 and 120 mm of build height", "The root must not rock", "During the top 30 mm",
           "layer shift or wobble marks", "brim lifts off cleanly without root damage", "Two failures = STOP",
           "`brim_object_gap` to `0.00`", "15 mm brim and 50% outer-wall speed above build Z 100 mm",
           "modelled breakaway prop", "PE translates all four +2.50 mm in bed Y", src["model_base_sha256"],
           "C03 T6", "C03 T7", "4.4 N", "C04 T1/T2", "120 fps", "25/25", "T6-N", "T-Q", "K-6",
           *[f'{k}: {plates[k]["layers"]} layers' for k in ledger["proof_order"]]])
    claims("REVIEW", current, common + [*(f"L{k}:" for k in range(1, 7)), *(f"G{k} " for k in range(1, 7)),
           "C07 stability: NOT PASS", "Wait for the owner's photos of both before P1, PW-L or PE.",
           "Challenger V1a/V1b/V2 **ACCEPT WITH FIXES**", "Shape critic S2 **ACCEPT**",
           "Lead L6 **FINAL ACCEPT WITH FIXES**", "one positive outer shell and two enclosed void shells",
           "physical droop was not measured", "continuously backed across the prior weak span",
           " / ".join(f"{v}%" for v in diag["near_interface_percent_L_R"]),
           " / ".join(map(str, diag["pitch_median_mm_L_R"])) + " mm",
           f'{diag["nominal_air_mm"]} mm', "0.531146 mm", "8.05467 mm", "68 courses, 816 clearances"])
    def unproven(doc):
        return not re.search(r"physical (?:status: )?PASS|Print PJ-T32 first", doc, re.I)
    gate("physical", unproven(text + current), [unproven(text + " Physical PASS"), unproven("Print PJ-T32 first")])
    gate("links", links(text, current), [links(text + " [bad](missing.3mf)", current)])
    gate("brand", brand(text, current), [brand("Evergreen " + text, current)])
    print(f"C35 DOCS PASS: {PRINT}; 87 STLs, 10 plates; physical NOT PASS")


if __name__ == "__main__":
    main()
