"""Check the C34 print file, proof ledger and current claims; requires e65fa0b in git."""
from io import BytesIO
import json
import subprocess
from zipfile import ZipFile

from c33docs import DATA, MODEL, PINNED, brand, costs, data, flat, gate, hashes, links, physical, sha
import c31pack as pack
from c34pack import FROZEN, SELECTED, bindings


BASE = "e65fa0b70fc583a12534fccd9116ab25c9df382a"
PRINT = "b173334c9f4a0136fcdeada8ce2c15aaec0fbf96a81b48853a236a77463b5795"
CAD = "761a8b2b2618dcad2f4e7e4128d0047380026f9d022980c3cf8545b4fd1b5ee7"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=MODEL)


def claims(label, text, terms):
    text = flat(text)
    missing = [s for s in terms if s not in text]
    assert not missing, (label, missing)
    gate(label, not missing, [all(s in text.replace(fault, "?") for s in terms) for fault in terms])


def evidence(log):
    def suite(key, n, m):
        lines = log[key]
        gs = [s for s in lines if s.startswith("GATE ")]
        cs = [s for s in lines if s.startswith("CONTROL ")]
        return (len(gs) == n and len(cs) == m and all(": PASS" in s for s in gs)
                and all("NEGATIVE CONTROL OK" in s for s in cs))

    p3 = log["p3/p3-gates.txt"]
    strict = log["b2-strict/seam.log"]
    return (suite("p1/seam.log", 15, 92) and suite("p1/key.log", 11, 23)
            and any(SELECTED[1] in s and "R-C33-KEYEND" in s for s in log["p1/seam.log"])
            and len(strict) == 2 and all(": FAIL" in s for s in strict)
            and len(p3) == 30 and all(" PASS / NEGATIVE CONTROL OK" in s for s in p3)
            and any("G-RING PASS" in s and "NEGATIVE CONTROL OK" in s for s in log["p1/prepare.log"])
            and any("G-FROZEN P3 normal parts PASS" in s for s in log["p3/prepare.log"])
            and any("GATE G4b" in s and ": PASS" in s for s in log["p1/g4b.log"])
            and sum("NEGATIVE CONTROL OK" in s for s in log["p1/g4b.log"]) == 4
            and sum("inner-wing" in s and "PASS" in s for s in log["C03.txt"]) == 2
            and any("delete B3 left support: 10 left / 0 right" in s for s in log["C03.txt"])
            and sum(s.startswith("GATE G-EXCL") and "PASS" in s for s in log["result.txt"]) == 2
            and any("PACK SUMMARY: gates PASS; controls 8/8 FAIL" in s for s in log["pack.log"])
            and any(PRINT in s and CAD in s for s in log["pack.log"]))


def main():
    readme = (MODEL / "README.md").read_text()
    review = (MODEL / "REVIEW.md").read_text()
    current, split, old = review.partition("## Candidate 33 — ")
    previous = git("show", BASE + ":Boeing747/REVIEW.md").decode()
    assert split and current.count("## Candidate 34 — ") == 1
    gate("history", previous.endswith(split + old), [previous.endswith(split + old + "edit")])
    # The figure is new. Before staging Git omits it; afterwards it must be
    # the only addition. No C33 view, script or ledger may change.
    figure = "views/c34-p1-support.png"
    changes = git("diff", "--relative", "--no-renames", "--name-status", BASE, "--",
                  "data/c33*", "views", "scripts/c33*").decode().splitlines()
    digest = sha(MODEL / figure)

    def reviewed(files, png):
        return (files in ([], ["A\t" + figure]) and
                png == "e64bab01764debff5ab47c3452c62d380272b63fd081814de1f6d9f2613667ab")

    gate("support figure / frozen history", reviewed(changes, digest),
         [reviewed(changes, "fault"), reviewed(["A\t" + figure, "M\tviews/c33-stand.png"], digest),
          reviewed(["D\tdata/c33-gates.json"], digest), reviewed(["A\tviews/other.png"], digest)])
    job, = MODEL.glob("*.gcode.3mf")
    blend, = MODEL.glob("*.blend")
    src, meta = data("c34-sources"), data("pack_manifest")
    prior = json.loads(git("show", BASE + ":Boeing747/data/pack_manifest.json"))
    assert src["base"] == BASE and src["physical"] == "NOT PASS"
    assert src["held_pack_sha256"] == prior["pack_sha256"]
    assert src["base_model_pack_sha256"] == prior["model_pack_sha256"]
    assert src["blend_sha256"] == sha(blend) and src["gear"] == data("c33-sources")["gear"]
    assert src["manifest_sha256"] == sha(DATA / "pack_manifest.json")
    assert src["gates_sha256"] == sha(DATA / "c34-gates.json")
    assert src["model_pack_sha256"] == meta["model_pack_sha256"] == CAD
    assert src["pack_sha256"] == meta["pack_sha256"] == sha(job) == PRINT
    assert meta["pack"] == job.name and meta["gates_ok"] and not meta["controls_broken"]
    assert [r["ok"] for r in meta["results"] if r["kind"] == "GATE"] == [True] * 5
    assert [r["ok"] for r in meta["results"] if r["kind"] == "CONTROL"] == [False] * 8
    archive = git("show", BASE + ":Boeing747/" + job.name)
    assert pack.sha(archive) == src["held_pack_sha256"]
    with ZipFile(job) as z:
        assert z.testzip() is None and not any(n.startswith("3D/Objects/") for n in z.namelist())
        assert not any(tag in z.read("3D/3dmodel.model") for tag in (b"<object", b"<item"))
        cfg = z.read("Metadata/model_settings.config")
        assert not any(tag in cfg for tag in (b"<object", b"<model_instance", b"<assemble"))
        assert all(f'Metadata/plate_{k}.gcode"'.encode() in cfg for k in PINNED)
    pack.CAPS.update({1: (48600, 320, 186), 3: (17909, 99.14, 105), 5: (9000, 36, 55)})
    pack.NAMES[6] = "PJ-T32 captive main proof"
    before, live = pack.read_plates(BytesIO(archive)), pack.read_plates(job)
    pins = {**PINNED, **SELECTED}
    rows = pack.manifest_of(live)
    assert pack.g_plates(live)[0] and pack.g_seed(live, rows)[0] and pack.g_caps(rows)[0]
    assert pack.g_bytes(before, PINNED)[0]
    assert {k for k in live if live[k]["bytes"] == before[k]["bytes"]} == set(FROZEN)
    assert src["frozen_streams"] == {str(k): pins[k] for k in FROZEN}
    assert all(src[f"p{k}_stream_sha256"] == pins[k] for k in SELECTED)
    assert meta["plates"] == {str(k): v for k, v in rows.items()}
    assert all(meta["refs"][str(k)]["sha256"] == pins[k] for k in rows)
    assert meta["kit"] == {key: round(sum(rows[k][key] for k in pack.KIT_PLATES), 2)
                           for key in ("grams", "seconds", "seeded")}
    gate("streams", pack.g_bytes(live, pins)[0],
         [pack.g_bytes(live, {**pins, k: "fault"})[0] for k in rows])
    gate("held proofs", bindings(rows),
         [bindings({**rows, k: {**rows[k], "sha256": "fault"}}) for k in (5, 6)])
    mesh = hashes(MODEL / "stl")
    ref = data("sha256")["installed"]
    assert len(ref) == 87 and ref == src["base_stl_sha256"] == data("c33-frozen")["installed"]
    gate("STLs", mesh == ref, [{**mesh, next(iter(mesh)): "fault"} == ref])
    log = data("c34-gates")
    gate("evidence", evidence(log), [evidence({**log, k: []}) for k in log])
    faults = [PRINT, *pins.values(), "13:30 / 320 / 186", "4:58:29 / 99.14 / 105", "11:32:04",
              "278.02 g", "4:44:24", "96.48 g", "40:04:46", "841.94 g", "41:35:53", "871.07 g",
              "930 / 934", "182 / 183", "103 / 104", "NOT PASS"]
    gate("plates / caps / SHA", costs(readme, rows, PRINT),
         [costs(readme.replace(s, "?"), rows, PRINT) for s in faults])
    common = ["R-C34-P1LIP", "R-C34-KEYEND", "0.430228 mm", "0.4305", "0.220324/0.220516 mm",
              "1.4399 mm", "0.1041–0.1132 mm", "Physical status: NOT PASS", "data/c34-gates.json",
              "data/c34-sources.json", "data/pack_manifest.json", f"]({figure})"]
    claims("README", readme, common + ["1:160 kit (C34)", "printed P1 inner-wing undersides sagged",
           "P1 and P3 changed. P2, P4, P5, PJ-T32 and PJ-S31 are byte-identical", "P1 wing supports",
           "P3 seat pads", "clip the white tree trunks", "Grip the exposed pad", "flap-track tabs",
           "4.3375 mm", f'P1: 11h 32m, {live[1]["h"]["layers"]} layers',
           f'P3: 4h 44m, {live[3]["h"]["layers"]} layers', "13.38 mm", "Do not re-slice"])
    claims("REVIEW", current, common + [PRINT, CAD, *SELECTED.values(), "L1:", "L2:", "L3 (B3)",
           "G-C03", "G-EXCL-P3′", "G-RING", "4.189 mm", "0.161468/0.162301", "0.198682/0.210498",
           "5.486498", "7.376564", "9/9 full bins", "15 gates / 92 controls", "11 / 23",
           "11:32:04 / 278.02 g / 182 / 183", "4:44:24 / 96.48 g / 103 / 104",
           "40:04:46 / 841.94 g / 930 / 934", "41:35:53 / 871.07 g / 930 / 934"])
    gate("physical", physical(readme), [physical(readme + " Physical PASS"),
          physical(readme.replace("4.4 N", "?")), physical(readme.replace("C04 T1/T2", "?"))])
    gate("links", links(readme, current), [links(readme + " [bad](missing.3mf)", current),
          links(readme, current.replace("c34-sources.json", "broken.json"))])
    gate("brand", brand(readme, review), [brand("Evergreen " + readme, review)])
    print(f"C34 DOCS PASS: {PRINT}; 87 STLs, 7 plates; physical NOT PASS")


if __name__ == "__main__":
    main()
