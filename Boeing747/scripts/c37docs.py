"""C37 G10. Check the installed print-only pack and the current owner instructions."""
import json
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import c31pack as pack
from c33docs import MODEL, brand, data, flat, gate, hashes, links, sha
from c35kit import CFG, RELS, SEQ, stripped
from c37kit import FINAL_COUNTS, FIGURES, JOB, ORDER, PINS, accepted

PRINT = "c99a44a0db80b50381b2ff0d4c40b2ff60c88c34f2e5919bfcf30312e029f9a0"
BASE = "e847d32"
STATUS = "Physical status: NOT PASS."
PROOF = "P1L → P1U → dry-fit"
STATIONS = "10, 40, 130, 185, 250 and 263"
LIGHT = "raking light along the centreline 125–160 mm aft of the nose tip"
DATUM = "Measure X from the assembled nose tip."
HISTORY = "**Historical only.** This earlier proof order does not apply to C37."
RELEASE = "After the owner approves the P1L photos, print P1U (plate 2) from this file only."
QUANTITIES = ("seconds", "grams", "seeded", "changes")


def previous(key):
    return json.loads(subprocess.check_output(
        ["git", "--no-pager", "show", f"{BASE}:Boeing747/data/{key}.json"], cwd=MODEL))


def installed(src, log):
    files = {"Boeing747.gcode.3mf", "Boeing747.blend", *("views/"+s for s in FIGURES),
             *("data/"+s+".json" for s in ("sha256", "geometry", "pack_manifest", "c37-gates",
                                           "c37-ledger", "c37-inherited"))}
    assert src["base"] == BASE and src["base_pack_sha256"] == JOB
    live = {k: sha(MODEL/k) for k in files}
    gate("G10 files", live == src["files"], [{**live, k: "fault"} == src["files"] for k in live])
    cam = src["cameras"]
    for view in ("keel", "seam"):
        old, new = (cam[t+"-"+view] for t in ("C36", "C37"))
        gate("G10 camera "+view, old == new and not new["shadows"], [old == dict(new, width=new["width"]+1)])
    pins = data("sha256")
    old = previous("sha256")["installed"]
    actual = hashes(MODEL/"stl")
    fixed = {k: v for k, v in old.items() if actual.get(k) == v}
    assert len(fixed) == 86 and fixed == pins["frozen"]
    gate("G10 STL", len(actual) == 90 and actual == pins["installed"],
         [{**actual, k: "fault"} == pins["installed"] for k in actual])
    gate("G10 evidence", accepted(log, FINAL_COUNTS),
         [accepted({**log, k: dict(v, lines=["FAIL"]+v["lines"][1:])}, FINAL_COUNTS) for k, v in log.items()])
    packed = log["packed paths"]["measurements"]
    assert packed["sha256"] == PRINT == log["pack"]["measurements"]["sha256"]
    assert packed["top"] == log["recipe-fallback"]["measurements"]["current"]
    upper = log["G6-P1U-fallback"]["measurements"]
    assert packed["doors"] == upper["comparison"] and packed["nose"] == upper["nose"]["current"]
    assert packed["reference"] == 1104 and packed["sides"] == 1128
    assert packed["lower"] == log["G6-P1L-fallback"]["measurements"]["coverage"]
    assert packed["top"]["thin80"] == 1 and packed["top"]["thin72"] == 0
    assert packed["top"]["thin_at"][0][:2] == [142., 0.]


def streams(src, ledger, log):
    job, = MODEL.glob("*.gcode.3mf")
    blend, = MODEL.glob("*.blend")
    meta, prior = data("pack_manifest"), previous("pack_manifest")
    assert meta["pack"] == job.name and meta["selection"] == "L13 F-N1"
    assert src["files"][job.name] == meta["pack_sha256"] == src["pack_sha256"] == PRINT
    assert src["files"][blend.name] == meta["blend_sha256"] == src["blend_sha256"]
    assert src["physical"] == meta["physical"] == ledger["physical"] == "NOT PASS"
    assert tuple(src["plate_order"]) == ORDER == tuple(ledger["plates"])
    assert src["kit_indices"] == list(range(1, 10)) and src["proof_indices"] == [10, 11]
    assert ledger["proof_order"] == PROOF.split(" → ") and ledger["outstanding"] == ["PW-R", "PT"]
    assert prior["pack_sha256"] == JOB
    held = {p["name"]: int(i) for i, p in prior["plates"].items() if p["name"] in ORDER}
    assert len(held) == 9 and held == src["frozen_streams"]
    pins = {**PINS, **{n: prior["plates"][str(i)]["sha256"] for n, i in held.items()}}
    assert log["pack"]["measurements"]["pins"] == pins
    baseline = data("c37-inherited")
    def same(s):
        return {k:r["sha256"] for k,r in s.items()} == {k:pins[k] for k in held}
    gate("G10 inherited", same(baseline), [same({k:r for k,r in baseline.items() if k!=n}) for n in held])
    with ZipFile(job) as z:
        assert stripped(job) and z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        cfg = ET.fromstring(z.read(CFG))
        labels = [{m.get("key"): m.get("value") for m in p.findall("metadata")} for p in cfg.findall("plate")]
        assert [(p["plater_id"], p["plater_name"], p["gcode_file"]) for p in labels] == [
            (str(i), n, f"Metadata/plate_{i}.gcode") for i, n in enumerate(ORDER, 1)]
        assert all(v in z.namelist() for p in labels for k, v in p.items() if k.endswith("_file"))
        assert [r.get("Target") for r in ET.fromstring(z.read(RELS))] == ["/"+p["gcode_file"] for p in labels]
        assert set(json.loads(z.read(SEQ))) == {f"plate_{i}" for i in range(1, 12)}
    live = pack.read_plates(job)
    rows = pack.manifest_of(live)
    for i, n in enumerate(ORDER, 1):
        p, h = ledger["plates"][n], live[i]["h"]
        rows[i].update(name=n, changes=h["changes"])
        assert live[i]["md5_ok"] and p["index"] == i and p["source_index"] == held.get(n, 1)
        assert p["sha256"] == pins[n] and p["grams_by_used_slot"] == h["slots"]
        assert all(p[k] == h[k] for k in ("layers", "max_z"))
        assert all(p[k] == v for k, v in rows[i].items())
    record = {int(i): r for i, r in meta["plates"].items()}
    gate("G10 streams", rows == record, [{**rows, i: dict(r, sha256="stale")} == record for i, r in rows.items()])
    def total(count):
        return {k: round(sum(rows[i][k] for i in range(1, count+1)), 2) for k in QUANTITIES}
    for key, count in (("kit", 9), ("all_plates", 11)):
        gate("G10 "+key, total(count) == ledger[key] == meta[key], [total(count-1) == ledger[key]])
    assert [total(2)[k] for k in QUANTITIES[:3]] == ledger["pair"]
    caps = {k: v for k, v in previous("c36-ledger")["caps_seconds_grams_seeded"].items() if k in held}
    caps.update(P1L=[10800, 65, 0], P1U=[18900, 162, 110], pair=[37800, 275, 140], kit=[151589, 881.40, 924])
    assert ledger["caps_seconds_grams_seeded"] == caps
    for n, cap in caps.items():
        row = {"pair": total(2), "kit": total(9)}.get(n, ledger["plates"].get(n))
        assert all(row[k] <= limit for k, limit in zip(QUANTITIES, cap))


def costs(text, d, review=False):
    """Match both the plate names and their order; don't search for totals in prose."""
    table = [list(map(str.strip, line.strip("|").split("|"))) for line in text.splitlines()
             if line.startswith("| ") and line.count("|") == (4 if review else 10)]
    names = [*(ORDER[:3] if review else ORDER), "Kit", "All eleven"]
    if review:
        table = [r for r in table if r[0] in names]
    else:
        table = table[2:]
    if [r[0] for r in table] != names:
        return False
    for name, *cells in table:
        r = d["kit"] if name == "Kit" else d["all_plates"] if name == "All eleven" else d["plates"][name]
        elapsed = pack.L.hms(r["seconds"])
        grams, changes = f'{r["grams"]:.2f}', f'{r["changes"]} / {r["seeded"]}'
        pin = "`"+r.get("sha256", PRINT)+"`"
        if review:
            if cells != [f"{elapsed} / {grams} / {changes}", "Plates 1–9 of the archive below" if name == "Kit" else pin]:
                return False
            continue
        if name in ORDER and not cells[0].startswith(f'Plate {r["index"]}:'):
            return False
        cap = {"All eleven": "Kit and proofs capped separately"}.get(name)
        if not cap:
            t, g, s = d["caps_seconds_grams_seeded"]["kit" if name == "Kit" else name]
            stamp = pack.L.hms(t) if t % 60 else pack.L.hms(t)[:-3]
            cap = f"{stamp} / {g:.2f} / {s}" if name == "Kit" else f"{stamp} / {g} / {s}"
        if cells[2:] != [elapsed, grams+" g", changes, cap, "NOT PASS", pin]:
            return False
    return True


def cleared(d, log):
    """The print instruction applies to this measured archive and no other."""
    replay = log["packed paths"]
    rows = replay["measurements"]
    pack = log["pack"]["measurements"]
    upper = rows["upper"]
    def passed(name):
        return sum(s.startswith(f"GATE {name} PASS / NEGATIVE CONTROL OK") for s in replay["lines"])==1
    return (PRINT==rows["sha256"]==pack["sha256"] and
            upper==PINS["P1U"]==pack["pins"]["P1U"]==d["plates"]["P1U"]["sha256"] and
            all(passed(k) for k in ("G6 L13 stitching","G6-NOSE","G6 L11 doors","G6 stitched P1U")) and
            any(s.startswith("GATE G6 stitched P1U PASS ") and s.endswith(upper) for s in replay["lines"]) and
            len(rows["doors"])==8 and all(not r["fail"] and r["growth"]<=.05 for r in rows["doors"]) and
            rows["nose"]["anchored"] and rows["nose"]["maximum"]<=5. and
            all(all(p["landings"]) and p["run"]<=5. for p in rows["nose"]["spans"]))


def checks(d, log):
    assert cleared(d,log), "No packed L13 G6 clearance: withhold P1U"
    # P2 is byte-pinned. Recover its residuals from the prior inspection, not from the prose.
    p2 = previous("c36-gates")["P2"]
    assert p2["stream"] == d["plates"]["P2"]["sha256"]
    spans = []
    for z in (9.62, 15.14, 22.82):
        length = max(r["length"] for r in p2["inspection"]["intervals"] if r["z"] == z)
        spans.append(f"Z{z} ({length:.2f} mm)")
    top = log["packed paths"]["measurements"]["top"]
    lip = log["packed paths"]["measurements"]["nose"]
    shared = (STATUS, "Proof order: "+PROOF+".", "PW-R → PT", LIGHT, "e847d32",
              "133.24 mm aft of P1L’s own tip",
              f"Stitched G6 passed on packed P1U `{PINS['P1U'][:8]}` in archive `{PRINT[:8]}`.",
              f"{lip['maximum']:.3f} mm at Z{lip['peak']['bed']:.2f}", "1,128/1,128",
              f"{spans[0]}, {spans[1]} and {spans[2]}", f'{top["minimum"]:.4f} mm',
              f'{top["samples"]-top["thin80"]:,}/{top["samples"]:,}', "X142, Y0")
    t, g, s = d["pair"]
    proof = ("Print the white belly first", "Wait for the owner's P1L photos before starting P1U.",
             RELEASE, "Photograph the radome lip", "Dry-fit only after both parts pass inspection",
             "Photograph the keel from below", "pillowing, pinhole", "raised lip", "Zone 2",
             "wing-root crease", "Zone 3", "≤ 3.05 mm thick", "slide on without force",
             "lower part of the J1 key is intact", "Seat the nose gear in unglued P1L",
             "try the stand peg without glue", "no rocking", "≤ 1 mm difference between wingtips",
             "P1L, PW-R and PT photos", "The aft belly still prints face down on P2.")
    a5 = ("Dry-fit P1U and P1L into P2 with both male pieces seated.", "Butt P1L against P2 at X263.88",
          "45° sides sit in the V-groove", "Insert the stand peg and tape across the seam",
          "Check the aft butt for a gap.", "Run a fingernail across the seam on both cheeks at X≈"+STATIONS+
          " mm, and along the nose curve.", DATUM, "Any catch means re-seat.", "≤ 0.10 mm at X40 and X250",
          "≤ 0.15 mm along the whole seam", "Glue the fore faces only.", "2 mm dry band inside the skin",
          "2 mm around the stand socket, opening, pocket and tapered relief",
          "no glue aft of X258.88 or on the male key", "Reassemble in P2 as a dry jig.",
          "Repeat the peg and fingernail checks", "Allow a full cure (24 h for CA;",
          "Only then glue J1.", "Glue both transverse seam faces and the male key",
          "Allow the second joint to cure fully (24 h for CA).", "Only after full cure",
          "lift by the crown off the stand.", "Stop if the joint opens or creaks.")
    recipe = ("Do not re-slice.", "eleven plates", "0.24 mm nominal air", "does not prove fusion",
              "tailcone underside X ≥ 360", "3.21251 mm swept clearance", "1.05748 mm minimum extraction",
              "1,104/1,104", "0.88 mm, ironing off", "two interface layers at zero spacing",
              "0.20 mm first, 3 × 0.08, then 0.24",
              f"P1L + P1U: {pack.L.hms(t)} / {g:.2f} g / {s} seeded", "cap 10:30 / 275 g / 140",
              *(f'{n}: {d["plates"][n]["layers"]} layers' for n in ("P1L", "P1U", "PW-R", "PT")))
    return shared, proof, a5, recipe


# A correct sentence elsewhere cannot excuse an added contradictory instruction.
FALSE = re.compile(
    r"\b(?:fully fused|smooth|perfect finish|scar[- ]free|ready to print without checking|"
    r"physical (?:status: )?pass|PB-C3[67]|no remaining spans)\b|"
    r"\b(?:surface|keel|skin|belly|finish)\b[^.!?]{0,35}\b(?:proven|guaranteed|is fused|will fuse|is flawless)\b|"
    r"\b(?:guaranteed?|guarantees)\b[^.!?]{0,50}\b(?:stability|finish|adhesion|fusion)\b|"
    r"\bP1U\s*(?:→|before|then)\s*P1L\b|\bP1U first\b|"
    r"\b(?:print|start|run) P1U (?:now|first|before|immediately)\b|"
    r"\b(?:print|start|run) (?:the )?(?:upper shell|P1U)\b[^.!?]{0,100}\b(?:as soon as|not reviewed|before approval)\b|"
    r"\b(?:wick|put|add|apply)\b[^.!?]{0,25}\b(?:CA|glue|epoxy)\b[^.!?]{0,24}\b(?:in|into|inside) (?:the )?stand socket\b|"
    r"\bmeasure X from (?:the )?stand base\b|"
    r"\b(?:follow|use|reactivate|resume)\b[^.!?]{0,30}\b(?:Candidate 36|C36)\b[^.!?]{0,35}\b(?:order|sequence|proofs)\b|"
    r"\bwithout (?:the |any )?(?:proof |owner['’]s )?photos?\b", re.I)


def g10_docs(readme, review, d, required):
    a, b = flat(readme), flat(review)
    intro = a.partition("## Plates")[0]
    assembly = a.partition("## Assembly")[2].partition("## Gear")[0]
    shared, proof, a5, recipe = required
    positions = [assembly.find(s) for s in a5]
    return (a.startswith("# Boeing 747-121(A/SF) — 1:160 kit (C37)") and b.startswith("## Candidate 37 —")
            and not FALSE.search(a+" "+b) and all(s in a and s in b for s in shared)
            and all(s in intro for s in proof) and all(s in a for s in recipe)
            and positions[0] >= 0 and positions == sorted(positions)
            and costs(readme, d) and costs(review, d, True))


def main():
    src, d, log = data("c37-manifest"), data("c37-ledger"), data("c37-gates")
    installed(src, log)
    streams(src, d, log)
    readme = (MODEL/"README.md").read_text()
    intro,marker,history = (MODEL/"REVIEW.md").read_text().partition("## Candidate 36 —")
    review = intro.split("\n", 2)[2]
    def past(s):
        return bool(marker) and s.partition("\n")[2].lstrip().startswith(HISTORY)
    gate("G10 historical C36",past(history),[past(history.replace(HISTORY,"",1))])
    paths = log["packed paths"]
    rows = paths["measurements"]
    def replay(**edits):
        return cleared(d,{**log,"packed paths":{**paths,**edits}})
    gate("G10 stitched clearance",cleared(d,log),[
        replay(measurements=dict(rows,sha256=JOB)),
        replay(measurements=dict(rows,upper="1d3e4128")),
        replay(measurements=dict(rows,nose=dict(rows["nose"],maximum=7.99735))),
        replay(measurements=dict(rows,nose=dict(rows["nose"],anchored=False))),
        *[replay(lines=[s.replace(" PASS ", " FAIL ") if s.startswith("GATE "+k+" ") else s
                        for s in paths["lines"]])
          for k in ("G6 L13 stitching","G6-NOSE","G6 L11 doors","G6 stitched P1U")]])
    gate("G10 links", links(readme, review) and brand(readme, review),
         [links(readme.replace(f, "absent.png"), review) for f in FIGURES])
    # Flatten wrapped lines inside paragraphs only; keep Markdown table rows separate.
    def unwrap(s):
        return "\n".join(flat(p) if not p.startswith("|") else p for p in s.split("\n\n"))
    a, b = unwrap(readme), unwrap(review)
    required = checks(d, log)
    def valid(x, y):
        return g10_docs(x, y, d, required)
    positive = valid(readme, review) and valid(a, b)
    assert positive, "G10: current owner instructions or plate data do not match the kit"
    assert valid(a, b+'\nThe owner said “the C36 print was rough and unfused”.')
    def mutate(label, old, new="", both=False):
        assert old in a and (not both or old in b), (label, old)
        faults = [valid(a.replace(old, new, 1), b)]
        if both:
            faults.append(valid(a, b.replace(old, new, 1)))
        gate("G10 "+label, positive, faults)
    mutate("P1U before P1L", PROOF, "P1U → P1L → dry-fit", True)
    mutate("raking light", LIGHT, both=True)
    mutate("physical PASS", STATUS, "Physical status: PASS.", True)
    for value in ("34.26", "28.63", "22.75"):
        mutate("P2 wrong "+value, value+" mm", "0.00 mm", True)
        mutate("P2 omitted "+value, value+" mm", both=True)
    for token in ("10", "40", "130", "185", "250", "263"):
        mutate("station "+token, STATIONS, STATIONS.replace(token, ""))
    for step in required[2]:
        mutate("delete "+step, step)
    for key, pin in {**PINS, "P2": d["plates"]["P2"]["sha256"], "kit": PRINT}.items():
        mutate("stale SHA "+key, pin, JOB, True)
    mutate("changed time", "5:11:25", "5:05:27", True)
    mutate("changed mass", "817.67", "818.91", True)
    mutate("changed seed", "887 / 893", "885 / 891", True)
    mutate("wrong witness", "133.24 mm", "142 mm", True)
    mutate("hold until photos", RELEASE)
    mutate("wrong packed clearance", "Stitched G6 passed", "Stitched G6 failed", True)
    mutate("wrong datum", DATUM, "Measure X from the stand base.")
    for label,claim in (
            ("proof bypass", "Print the upper shell as soon as the lower job finishes, even if the owner has not reviewed it."),
            ("glue in socket", "Wick CA into the stand socket before seating."),
            ("conflicting datum", "Measure X from the stand base."),
            ("active historical instructions", "Follow Candidate 36’s previous sequence for all proofs."),
            ("reactivated sequence", "Reactivate C36's sequence.")):
        gate("G10 "+label,positive,[valid(a+"\n"+claim,b),valid(a,b+"\n"+claim)])
    for claim in ("belly finish proven smooth", "fully fused", "ready to print without checking",
                  "Print P1U first.", "P1U before P1L.", "Guaranteed brim stability.", "P2 has no remaining spans."):
        gate("G10 "+claim, positive, [valid(a+"\n"+claim, b), valid(a, b+"\n"+claim)])
    print(f"GATE G10 DOCS PASS / NEGATIVE CONTROL OK: {PRINT}; 90 STLs, 11 plates, 9 frozen; physical NOT PASS")


if __name__ == "__main__":
    main()
