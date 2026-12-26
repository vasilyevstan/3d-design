"""C31 Z15 / R21 / J-14 doc gate (c31-ruling.txt Z15 l.1182-1199, R21 l.481-488, FINAL-E, FINAL-F/G/G1 R-F1, FINAL-I P3,
FINAL-J J-3/J-5/J-6/J-7/J-9/J-10/J-11/J-12a/J-13/J-14, conductor 12:46 owner folder rule).

README.md must carry: the route, 1:160 and the measured size (120.8, never 121.1); the Z9 1:160 cover; the wire diameter, length, QC
and gel-CA method; print orientations and the four AMS slots; the lift range as design intent; set-down level within 5 deg; the
rebound as "expected, pending" with OD8 (never "observed", "measured rebound" or "tested range"); the nose share 3.73 % (Z14
pending); the residual table with J-9 and J-10; the plate table PARSED against the archive bytes (time, grams, J-7 colour changes,
SHA-256, route caps, canonical status tokens PASS / NOT PASS / HELD); the J-7 rule text; the G-ASM wing-leg paths; the J1 key
domain; the J-5 5x wording; the owner proof sheet (illustrated, every test row NOT PASS); the torque-link relief (no "no braces,
links or scissors" while c31geo carries it); the R-F1 owner text; the assembly text; the FINAL-E oleo residual; the ACAP p.28
note; the release state; no titles / wordmarks / logo; every local link resolves; no Boeing747/c<digits>* folder (owner rule).
REVIEW.md must open with Candidate 31 and carry the R-F1 text, both SHAs, the three J-13 sheets (files present, not az000-el10),
D-C31-DOC-1 and the P3 FINAL-I items. With --case: every views/*.png and the rf1pair_result.json are sealed in the manifest; with
--rf1: rf1pair_result.json passes J-13 (gear_visible >= gv_min and cyan iff G-HID > 0 on every gate sheet).
Forbidden in README and in the REVIEW C31 section: run9, 1:200, filament pins, a +-20 deg lift, 3.19 %.
F8-LIFT (c31-ruling.txt l.3166, conductor 14:42) / Z14 / Z15 / FINAL-K K-6 / FINAL-L L-6: with --pack the plate table is PARSED
against the packed Boeing747.gcode.3mf (plates 1-5, PJ-T31 = plate 6, PJ-S31 = plate 7, and the "Kit P1–P5" row): time, grams,
"J-7 / seeded" colour changes, the plate G-code SHA-256 (the kit row: the pack SHA), the R19 route-A cap, the status (every row NOT
PASS: no physical item is PASS) and within-cap; pack plates 5 / 6 must equal the P5 / PJ-T31 archive G-code.
The release line is the F8-LIFT (1) text in README and REVIEW; OD1 stays OPEN and BLOCKING BEFORE ANY PRINT ("assumed yes by the
conductor; the owner may veto before printing"); OD2-OD7 each read "lead recommendation, assumed"; "No physical item is PASS";
the deposited nose share 4.35 % (Z14); P3 on the C31 meshes with the FINAL-M label "P3 PASS (R-P3-ZD)", the M-5 owner text
and the K-6 owner photo check; the L-6 PJ-S31 bottom-flat check; REVIEW carries D-C31-F8-1..3, -5, -6 (C29 / C30), D-C31-M-1, R-P3-ZD, the P3 bytes
05186e19, review/lead/finalm and the pack SHA.
FINAL-N N-5 (c31-ruling.txt l.3628): two modes. DOCS-PRE (default, the case step "docs", on the worktree) and DOCS-PUB (--publish,
on the staged publish tree after asset replacement, before commit). Both modes: the link policy (a local existing path, a
commit-pinned github.com/vasilyevstan/3d-design/(tree|blob|raw)/<hex>/... link, .../issues/<n>, or a citation URL in the README
"Scale and sources" section; every link to a print file must be the local Boeing747.gcode.3mf with the sealed pack SHA); the claim
lexicon (printed / accepted / tested / verified / proved / passed / fitted with an owner or physical item and no negation or pending
word); G-DOCS-NUM (N-7..N-9, N-12: every number recomputed from the sealed pjtg / stance / z8 JSONs and c31stand);
BRAND (N-14); STALE (N-15); no paragraph or bullet ending in "and". DOCS-PUB adds N-11: pack / blend / data / stl / views SHAs equal
the sealed manifest, exactly 1 *.gcode.3mf, 1 *.blend, 0 ^[Cc]\d+$ folders, no pre-publish sentence, the repo-root Boeing747 row
(BRAND + 441.6 mm + 1:160).  PRE requires the pre-publish wording ("pending OD1 publish"); PUB forbids it.
FINAL-N2 (c31-ruling.txt l.3860), both modes: N2-1 BYTES-CLAIM: the changed members are the plate G-codes of --bytes-ref-pack (the
FINAL-M run78 pack) that differ from --pack, and the --bytes-stl *.stl whose SHA differs from the run78kitS/stl entry of
--bytes-ref-case (run78case/c31case.json); every README / REVIEW C31 sentence or table row with "unchanged" or "byte-identical" and
"plate" / "G-code" / "STL" must name every changed member (a plate: its name and "re-sliced") and must not put "every" / "all" (up
to 3 words, never "other") over a set holding one.  N2-2 CAP-SUBJ (replaces the N-5 cap-number rule): in README and the REVIEW C31
section, a cap claim (a sentence with a word-bounded cap / caps, not after sphere / spherical / end / hub, and an H:MM[:SS], N g
or N changes / seeded number; or a table row under a Cap column) binds each number to its subject (the nearest preceding Kit / kit
(P1–P5), P1–P5 / plate 1–5, PJ-T31, PJ-S31 token, or the row's first cell) and it must equal that subject's sealed actual (the
case's c31pack JSON, its pack SHA = --pack) or R19 cap of the same kind; no subject = FAIL in README, INFO in REVIEW; both cap
tables must bind all 8 subjects.  N2-3: the REVIEW.md title joins BRAND.
Every control below must FAIL, and each FINAL-N2 control must fail its own item (the BR-p*, ST-p1, CL-p1, BC-p1 and CS-p* scope
controls must PASS).
usage: python c31docs.py MODEL_DIR P5_3MF PJT_3MF C30_README C30_REVIEW [--case CASE_DIR] [--rf1 RF1_RESULT_JSON]
                         [--pack PACK_3MF] [--out JSON] [--publish] [--root-readme ROOT_README] [--worktree WT_MODEL_DIR]
                         [--bytes-ref-pack RUN78_PACK] [--bytes-ref-case RUN78CASE_JSON] [--bytes-stl STL_DIR]
                         [--hist-ref MAIN_8CAF095_REVIEW_MD] [--hist-cite SEALED_C31_REPORT_MD]
C31b (D-C31b-DOCS-SCOPE, conductor 15:53, proposal P): the current-claim gates (link policy, claim lexicon, CAP-SUBJ, BYTES-CLAIM,
STALE, the REVIEW G-DOCS-NUM rows, the pack / archive SHAs and the nose share) read the README plus the C31b entry (the REVIEW C31
section above HIST_HEAD, opening with C31B_TITLE).  The rest of the C31 section is the C31 history: DOCS-HIST requires it to equal
the C31 history of main 8caf095 REVIEW.md (--hist-ref, SHA-256 pinned) byte for byte, except the two D-C31b-FIG bullets (FIG_OLD ->
FIG_NEW, pinned).  The presence checks (release state, OD1, P3 bytes, assembly, R-F1, ACAP, oleo, forbidden wording) keep the whole
C31 section."""
import hashlib
import json
import math
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c30slice_lib as SL                                                   # noqa: E402  J-7 canonical header()
from c31case import ROUTES                                                  # noqa: E402  CAPS FINAL route table
import c31geo as _G31                                                       # noqa: E402  C31b: body lever key from LEVER_RANGES
_KP = _G31.G.hex_section_props()                                            # D-C31b-KEY1W: the shipped key section (KEY_TOP_FLAT)
KEY_SXSY = f"{_KP['Sx']:.3f} / {_KP['Sy']:.3f}"                             # README J1 key domain: CAD Sx / Sy, mm^3
BODY_LEVER = "%g-%g" % tuple(_G31.LEVER_RANGES["body"][0])                   # "0-25" at the 10.0 stop (C31: "0-22")
_WING = _G31.truck31("wing", stopset=_G31.final_stopset("wing"))[0]
CAD_LEVER = min(_G31.lever(*_G31.mass_props(_WING), ranges=_G31.LEVER_RANGES["wing"])["L"].values())

args = sys.argv[1:]


def opt(name):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return None


def flag(name):
    if name in args:
        args.remove(name)
        return True
    return False


CASE, RF1J, OUTJ, PACKP = opt("--case"), opt("--rf1"), opt("--out"), opt("--pack")
ROOTP, WTP, PUBLISH = opt("--root-readme"), opt("--worktree"), flag("--publish")
BC_REF_PACK, BC_REF_CASE, BC_STL = opt("--bytes-ref-pack"), opt("--bytes-ref-case"), opt("--bytes-stl")     # FINAL-N2 N2-1
HIST_REF, HIST_CITE_P = opt("--hist-ref"), opt("--hist-cite")                    # C31b D-C31b-DOCS-SCOPE: main 8caf095 Boeing747/REVIEW.md (DOCS-HIST reference)
MODE = "PUB" if PUBLISH else "PRE"
md, p5, pjt, c30_readme, c30_review = (Path(a) for a in args[:5])
sha = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in (("P5", p5), ("PJT", pjt))}
RA = ROUTES["A"]
# F8-LIFT plate table: item -> (pack plate, R19 route-A cap); every row status NOT PASS (no physical item is PASS)
ROWS = {"1": (1, RA["plates"]["P1"]), "2": (2, RA["plates"]["P2"]), "3": (3, RA["plates"]["P3"]),
        "4": (4, RA["plates"]["P4"]), "5": (5, RA["plates"]["P5"]),
        "PJ-T31": (6, RA["proofs"]["PJ-T31"]), "PJ-S31": (7, RA["proofs"]["PJ-S31"])}
KIT_ROW, KIT_ITEMS = "Kit P1–P5", ("1", "2", "3", "4", "5")
P3_LABEL = "P3 PASS (R-P3-ZD)"                                  # FINAL-M M-5 Z14 label (digital); the physical status stays NOT PASS
P3_TEXT = ("C31 meshes; FINAL-I recipe. At each inboard pylon-nose seat, course 0.92 prints one unanchored strand (≤ 7.6 mm). Up to "
           "2.8 mm of it, and 1.05 mm of the LE wall, lies ≤ 0.67 mm outside the pylon fairing edge on the down-facing LE underside, "
           "not visible from 30° above. Trim flush before gluing the pylon.")
K6 = ("both inboard seats and mortise mouths, plus the LE band, before gluing", "a strand crosses a mortise mouth",
      "proud > 0.2 after trimming", "a droop is visible > 0.7 mm from the pylon side", "fb1-R")
L6 = ("male bottom flat", "continuous strip 0.8–0.95 wide", "hangs > 0.3 below the flat", "±0.55 of the key centreline",
      "trim any strand that breaks these with a blade", "the 3 dry seats")


def gsha(p3mf, plate=1):
    import zipfile
    with zipfile.ZipFile(p3mf) as z:
        return hashlib.sha256(z.read(f"Metadata/plate_{plate}.gcode")).hexdigest()


def pack_arch(path):
    """{row item: dict(hms, grams, J-7 changes, seeded, seconds, plate G-code sha)} from the packed 3MF (c31pack rules)."""
    from c31pack import manifest_of, read_plates
    m = manifest_of(read_plates(path))
    return {it: dict(hms=m[n]["hms"], grams=m[n]["grams"], changes=m[n]["changes_j7"], seeded=m[n]["seeded"],
                     seconds=m[n]["seconds"], sha=m[n]["sha256"]) for it, (n, _) in ROWS.items() if n in m}


ARCH = pack_arch(PACKP) if PACKP else {}
GEO_P = md / "data" / "geometry.json"
GEO_J = json.loads(GEO_P.read_text()) if GEO_P.is_file() else None
# D-C31b-KEY1W C05: T-L2 states the numbers, and they equal the shipped installed stop (data/geometry.json, B8-checked against the blend)
TL2_RX = (r"T-L2 \(level stop; stand body trucks (\d+(?:\.\d+)?) ± (\d+(?:\.\d+)?)° to the ground, (\d+(?:\.\d+)?)° nose-up to "
          r"the airframe\)")


def tl2_check(readme, geo):
    """README T-L2 names body 25 ± 2° to the ground and 10° to the airframe; data/geometry.json gear/Gear_{L,R}_Body/installed_stop
    is within 25 ± 2 to the ground and 10 ± 0.10 to the airframe; tilt is labelled legacy (tilt_role)."""
    m = re.search(TL2_RX, flat(readme))
    nums = tuple(float(x) for x in m.groups()) if m else None
    body = [(geo or {}).get("gear", {}).get(u, {}) for u in ("Gear_L_Body", "Gear_R_Body")]
    ins = [b.get("installed_stop") or {} for b in body]
    ok_g = all(i.get("to_ground_deg_on_stand") is not None and abs(i["to_ground_deg_on_stand"] - 25.0) <= 2.0
               and i.get("to_airframe_deg") is not None and abs(i["to_airframe_deg"] - 10.0) <= 0.10 for i in ins) \
        and all("legacy" in str(b.get("tilt_role", "")) for b in body)
    return nums == (25.0, 2.0, 10.0) and ok_g, dict(readme=nums, geometry=[(i.get("to_airframe_deg"), i.get("to_ground_deg_on_stand"),
                                                                             b.get("tilt"), b.get("tilt_role")) for i, b in zip(ins, body)])
PACK_SHA = hashlib.sha256(Path(PACKP).read_bytes()).hexdigest() if PACKP else None
ARCH_G = {"5": gsha(p5), "PJ-T31": gsha(pjt)}                               # the P5 / PJ-T31 archive G-code
RELEASE = ("digital, built on the OD1 = yes assumption (route A, Ø1.0 wire); nothing printed; print PJ-T31 first, then PJ-S31, "
           "then the kit")
OLD_RELEASE = "digitally gated; C29 current until owner proof"
OD1_OPEN = "OD1 stays OPEN and BLOCKING BEFORE ANY PRINT"
OD1_ASSUMED = "assumed yes by the conductor; the owner may veto before printing"
OD_LABEL = "lead recommendation, assumed"
RF1 = ["Body trucks: the fork is open above the pivot so that the leg can be lowered in.",
       "From the front (within ±30°): a 1.6 × 1.2 mm window at the end of the slot between the front wheels shows the leg's lug, with",
       "two 0.16 mm slits beside it. On the stand, seen from low in front (about 5° up), light shows through the slits over at most",
       "0.15 mm²",
       "From the rear quarter (mainly 15–30° above): the aft end of that opening, beside the leg, sits up to 0.27 mm further aft than",
       "a closed fork would, over at most 0.75 × 0.80 mm.",
       "On the stand, seen from within 15° of straight behind: the existing gap between the inner front tyre and the leg is up to",
       "0.3 × 0.5 mm larger.",
       "Straight side views (45–90° off the nose) show nothing; the tyres hide it."]
ASSEMBLY = ("lower the body leg straight down with its lug 0.35 mm forward of its seat, slide it 0.35 mm aft, then push the "
            "Ø1.0 wire through both cheeks.")
FORBID = [("run9", r"\brun ?9\b"), ("1:200", r"1\s?:\s?200\b"), ("filament pins", r"filament[- ]pins?\b"),
          ("±20° lift", r"(±|\+/-|\+-)\s?20\s?°"), ("3.19 %", r"3\.19\s?%")]
# J-14 wording: no physical claim before the owner's proof
WORDING = [("observed", r"\bobserved\b"), ("measured rebound", r"measured rebound"), ("tested range", r"tested (lift )?range"),
           ("physical PASS claim", r"\b(every|all)\s+(physical\s+)?(items?|tests?)\s+(is|are)\s+\**PASS\b"),
           ("121.1 height", r"\b121\.1\b")]
NO_LINKS = r"no\s+(side\s+)?braces,?\s+(torque[- ])?links?,?\s+(or|and)\s+scissors|braces/links/scissors"
SHEETS = ["views/c31-rf1-table-az015-el05.png", "views/c31-rf1-table-az240-el30.png", "views/c31-rf1-stand-az195-el10.png"]
OLD_SHEET = "c31-rf1-table-az000-el10"
COVER = "views/c31-z9-cover.png"
PROOF_FIG = "views/c31-proof-sheet.png"
TESTS = ["T1", "T2", "T3", "T3-B", "T4", "T5", "T6", "T6-N", "T7", "T-Q"]
STATUS = {"PASS", "NOT PASS", "HELD"}
PUBLISH_PRE = "a plate of `Boeing747.gcode.3mf`, pending OD1 publish"
PUBLISH_PUB = "a plate of `Boeing747.gcode.3mf`"
PRE_PUB_SENTENCES = ("is still the **C29** print", "stay until the owner's proof print", "pending OD1 publish")
GEO = (HERE / "c31geo.py").read_text()
LINK_ARMS = _G31.TL_T == 0.55 and _G31.TL_W == 0.92 and "torque_link=True" in GEO


def flat(s):
    """join wrapped markdown lines (list / indent prefixes removed) so a verbatim sentence matches across line breaks."""
    return re.sub(r"\s*\n\s*(?:[-*]\s+)?", " ", s)


def c31_section(review):
    m = re.search(r"^## Candidate 31.*?(?=^## Candidate (?!31))", review, re.M | re.S)
    return m.group(0) if m else ""


# C31b (D-C31b-DOCS-SCOPE): the C31b entry (current claims) and the C31 history (frozen = main 8caf095 + the D-C31b-FIG bullets)
HIST_HEAD = "**Gear tilt checked against the real aircraft (2026-12-24).**"
C31B_TITLE = "**C31 correction (2026-12-24): body-truck stop 10° and one-way seam key.**"
C31C_TITLE = "**C31c: main-deck windows and landing gear.**"
C31B_SHA = "5fe0e0ffc7b4375b22af7b212e9b8542a1b31e72e5db600ee666fc17024503bd"
HIST_CITE = "DOCS-PUB on run82pub: 116/116 PASS; 108/108 controls FAIL; 8/8 scope controls PASS."   # sealed C31 REPORT.md l.38
HIST_REF_SHA = "9f942c6dab1d43f72485e6a6f58838d32493193cc5fc7b53897a4ad8ecc89de0"     # main 8caf095 Boeing747/REVIEW.md
FIG_OLD = "- Verdict: no change. The wing trucks match. The body trucks are 1.5–4.4° flatter than the two fits (0.2–0.7 mm of front-axle\n  height on the 9.2 mm truck), inside the C31 representation band (A4: body 7–10°) and inside photo 2's jitter range. On the real\n  aircraft the body trucks also look nearly parallel to the fuselage.\n- [Figure](views/c31-gear-tilt-vs-photos.png): each photo, the shipped blend's Stand scene rendered from its solved camera, and the\n  model's tyres drawn on the photo. No mesh, print file, blend or data file changed."
FIG_NEW = "- Verdict at the time: no change. The wing trucks match; the body trucks were 1.5–4.4° flatter than the two fits, inside the A4 band (7–10°) and photo 2's jitter range. Superseded the same day: the owner asked for the body trucks to match the photos, and the C31b correction (entry above) raises the body-truck stop to 10.0°.\n- [Figure](views/c31-gear-tilt-vs-photos.png), updated with C31b: each photo; the C31b blend's Stand scene rendered from its solved camera; the model's tyres drawn on the photo before (body 7.0°) and after (body 10.0°). The outlines sit about 2 mm above the real tyres because the oleo struts extend in flight while the model keeps its standing leg length, so compare the slopes. That check itself changed no mesh, print file, blend or data file."


def c31b_entry(review):
    """Only the current correction; C31b and earlier figures are frozen history."""
    sec = c31_section(review)
    i = sec.find(C31B_TITLE)
    return sec[:i] if i > 0 else ""


def c31_hist(review):
    sec = c31_section(review)
    i = sec.find(HIST_HEAD)
    return sec[i:] if i >= 0 else ""


def docs_hist(review, ref_text, cite_text):
    """DOCS-HIST: the C31 history of REVIEW == the C31 history of main 8caf095 REVIEW.md with FIG_OLD -> FIG_NEW, byte for byte; it
    cites the sealed C31 DOCS-PUB PASS (HIST_CITE must be a line of --hist-cite, the sealed C31 REPORT.md)"""
    sec = c31_section(review)
    previous = sec[sec.find(C31B_TITLE):sec.find(HIST_HEAD)]
    if hashlib.sha256(previous.encode()).hexdigest() != C31B_SHA:
        return False, "C31b review differs from 903ad9c"
    if ref_text is None:
        return False, "no --hist-ref"
    if cite_text is None or ("- " + HIST_CITE) not in cite_text.splitlines():
        return False, "the sealed C31 DOCS-PUB PASS line is not in --hist-cite"
    if hashlib.sha256(ref_text.encode("utf-8")).hexdigest() != HIST_REF_SHA:
        return False, "--hist-ref is not main 8caf095 REVIEW.md (SHA-256)"
    ref = c31_hist(ref_text)
    if ref.count(FIG_OLD) != 1:
        return False, "FIG_OLD not found once in the reference history"
    want, got = ref.replace(FIG_OLD, FIG_NEW), c31_hist(review)
    if not got:
        return False, "no C31 history (HIST_HEAD missing)"
    if got == want:
        return True, f"history {len(got.encode())} bytes == main 8caf095 + D-C31b-FIG; cites sealed C31 '{HIST_CITE}'"
    a_, b_ = want.splitlines(), got.splitlines()
    k = next((i for i, (x, y) in enumerate(zip(a_, b_)) if x != y), min(len(a_), len(b_)))
    return False, (f"history line {k + 1} differs: {(b_[k] if k < len(b_) else '<end>')[:70]!r} vs main "
                   f"{(a_[k] if k < len(a_) else '<end>')[:70]!r}")


def has_all(text, items):
    t = flat(text)
    return all(flat(i) in t for i in items)


def section(text, head):
    m = re.search(rf"^## {re.escape(head)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def rows(text):
    """markdown table rows -> list of stripped cells (separator rows dropped)"""
    out = []
    for ln in text.splitlines():
        if ln.strip().startswith("|") and not re.fullmatch(r"\s*\|[\s:|-]+\|\s*", ln):
            out.append([c.strip() for c in ln.strip().strip("|").split("|")])
    return out


def cost_row(readme, item, arch, cap, status="NOT PASS", sha_=None):
    """J-14 / F8-LIFT Z15: parse the plate-table row of `item` and compare it cell by cell with the packed plate bytes and the route cap.
    Changes cell = "J-7 / seeded"; SHA cell = the plate G-code SHA-256 inside the pack (the kit row: the pack SHA)."""
    # the plate table has 9 columns; the AMS slot table in the same section (| 1 | Porcelain ... |) has 3
    rs = [r for r in rows(section(readme, "Plates and proof jobs")) if r and r[0] == item and len(r) == 9]
    if len(rs) != 1:
        return False, f"{item}: {len(rs)} rows"
    if not arch:
        return False, f"{item}: no pack bytes (--pack missing)"
    r = rs[0]
    t, g, ch, cp, st, sh = r[3], r[4], r[5], r[6], r[7], r[8].strip("`")
    capt = f"{cap[0]} / {cap[1]} / {cap[2]}"
    secs = lambda s: sum(int(a) * b for a, b in zip(s.split(":"), (3600, 60, 1)))
    want_sha = sha_ or arch["sha"]
    bad = [n for n, ok in (("time", t == arch["hms"]), ("grams", g == f"{arch['grams']:.2f} g"),
                           ("changes", ch == f"{arch['changes']} / {arch['seeded']}"),
                           ("sha", sh == want_sha), ("cap", cp == capt), ("status", st == status),
                           ("within cap", arch["seconds"] <= secs(cap[0] + ":00") and arch["grams"] <= cap[1] + 1e-9
                            and arch["seeded"] <= cap[2]),
                           ("publish", item == KIT_ROW or (PUBLISH_PRE in r[1] if MODE == "PRE" else
                                                           PUBLISH_PUB in r[1] and "pending" not in r[1]))) if not ok]
    return not bad, f"{item}: {r[3:9]} vs pack {arch['hms']} / {arch['grams']:.2f} g / {arch['changes']} / {arch['seeded']} / " \
                    f"{want_sha[:12]}" + (f" BAD {bad}" if bad else "")


def hms(s):
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def kit_arch(arch):
    if not all(k in arch for k in KIT_ITEMS):
        return None
    s = sum(arch[k]["seconds"] for k in KIT_ITEMS)
    return dict(hms=hms(s), seconds=s, grams=round(sum(arch[k]["grams"] for k in KIT_ITEMS), 2),
                changes=sum(arch[k]["changes"] for k in KIT_ITEMS), seeded=sum(arch[k]["seeded"] for k in KIT_ITEMS), sha=PACK_SHA)


def slug(h):
    return re.sub(r"[^\w\- ]", "", h.strip().lower()).replace(" ", "-")


def links_ok(text, root, anchors, dirs):
    bad = []
    for tgt in re.findall(r"\]\(([^)\s]+)\)", text):
        if re.match(r"(https?|mailto):", tgt):
            continue
        if tgt.startswith("#"):
            if tgt[1:] not in anchors:
                bad.append(tgt)
            continue
        p = tgt.split("#")[0]
        top = p.split("/")[0]
        if re.match(r"[cC]\d", top) or not (root / p).exists():
            bad.append(tgt)
    return not bad, bad


def j13_ok(rf):
    if rf is None:
        return False
    sh = rf.get("gate", {})
    gv = rf.get("gv_min", 5000)
    return (rf.get("verdict") == "PASS" and set(k.replace("table_", "").replace("stand_", "stand-") for k in sh) ==
            {"az015_el05", "az240_el30", "stand-az195_el10"} and
            all(v.get("verdict") == "PASS" and v.get("gear_visible_px", 0) >= gv and (v.get("cyan_px", 0) > 0) == (v.get("ghid_cut_px", 0) > 0)
                for v in sh.values()))


# ---------------------------------------------------------------------------------------------------- FINAL-N N-5 .. N-15 rows
def sealed_vals(case):
    """the sealed sources of every G-DOCS-NUM number: pjtg (N-7), stance (N-8), z8 (N-12) JSONs of CASE, c31stand PEG / SOCK (N-9),
    c31geo PIN_MASS, c31z8 PX_MM.  None if any is missing (every NUM row then FAILs)."""
    if not case:
        return None
    g = Path(case) / "gates"
    try:
        pj = json.loads((g / "pjtg/out/c31pjtg.json").read_text())["res"]
        st = json.loads((g / "stance/out/c31stance.json").read_text())
        z8 = json.loads((g / "z8/out/c31z8.json").read_text())
    except (OSError, KeyError, ValueError):
        return None
    geo = (HERE / "c31geo.py").read_text()
    pin = {float(a): float(b) for a, b in re.findall(r"([\d.]+):\s*([\d.]+)", re.search(r"(?m)^PIN_MASS\s*=\s*\{([^}]*)\}", geo).group(1))}
    stand = (HERE / "c31stand.py").read_text()
    peg = [float(v) for v in re.search(r"(?m)^PEG\s*=\s*\(([^)]*)\)", stand).group(1).split(",")]
    sock = [float(v) for v in re.search(r"(?m)^SOCK\s*=\s*\(([^)]*)\)", stand).group(1).split(",")]
    px_mm = float(re.search(r"(?m)^PX_MM\s*=\s*([\d.]+)", (HERE / "c31z8.py").read_text()).group(1))
    p5 = pj["p5"]
    wing = [v for k, v in p5.items() if k.endswith("_Wing")]
    body = [v for k, v in p5.items() if k.endswith("_Body")]
    rock = next(v["detail"] for k, v in st["gates"].items() if k.startswith("G-Q3 J-3 rock agreement"))
    share = next(v["detail"] for k, v in st["gates"].items() if k.startswith("G-Q3 nose share"))
    flt = next(v["detail"] for k, v in st["gates"].items() if k.startswith("G-Q3 stance, 32 vertices"))
    worst = next(v for k, v in st["info"].items() if k.startswith("G-Q3 J-3 rock (per vertex"))
    return dict(
        nose=share.rsplit(" = ", 1)[1],
        p5_wing=[min(t["lever"]["L"]["15-68"] for t in wing), min(t["t1e"]["L"]["69.5"] for t in wing),
                 min(t["t1e"]["L"]["70.27"] for t in wing)],
        pjt_wing=[pj["design"]["wing"]["lever"]["L"]["15-68"], pj["design"]["wing"]["t1e"]["L"]["69.5"],
                  pj["design"]["wing"]["t1e"]["L"]["70.27"]],
        p5_body=min(t["lever"]["L"][BODY_LEVER] for t in body), pjt_body=pj["design"]["body"]["lever"]["L"][BODY_LEVER],
        R_wing=pj["t3"]["wing"]["R_cg"], R_body=pj["t3"]["body"]["R_cg"],
        m_short=wing[0]["lever"]["m_total"], m_roads=wing[0]["lever"]["m_roads"], pin_full=pin[9.52],
        rock_deg=float(re.search(r"= ([\d.]+) deg", rock).group(1)), tip=float(re.search(r"tip ([\d.]+) mm", rock).group(1)),
        float_lo=float(re.search(r"g_W \[([\d.]+), ([\d.]+)\]", flt).group(1)),
        float_hi=float(re.search(r"g_W \[([\d.]+), ([\d.]+)\]", flt).group(2)),
        worst_deg=float(re.search(r"-> ([\d.]+) deg / ([\d.]+) mm", worst).group(1)),
        worst_mm=float(re.search(r"-> ([\d.]+) deg / ([\d.]+) mm", worst).group(2)),
        peg=[2 * v for v in peg], sock=[2 * v for v in sock], px_mm=px_mm,
        ref2={int(k): float(v) for k, v in z8["ref2_delta_px"].items()})


def _f100(x):
    return math.floor(x * 100 + 1e-9) / 100


def _f4(x):
    return math.floor(x * 10000 + 1e-9) / 10000


def t3_delta(L, R):
    """N-7: delta = floor100(deg(asin(L / (5 (R + 0.02)))) - 0.5) / 100"""
    return _f100(math.degrees(math.asin(L / (5 * (R + 0.02)))) - 0.5)


def num_expect(sv):
    """N-7 / N-8 / N-9 / N-12 expected values, recomputed from the sealed sources (kit guarantee = min(P5, PJ-T31) L_end, the
    larger R).  D-C31-N7-1: the ruled T3-B 10.03 was computed with the stale R 1.9383; the sealed R 1.9379 gives 10.04, so the T3-B
    row admits the text in [computed - 0.01, computed] (never looser than the sealed value)."""
    Lw = [min(a, b) for a, b in zip(sv["p5_wing"], sv["pjt_wing"])]
    Lb = min(sv["p5_body"], sv["pjt_body"])
    m_full = sv["m_roads"] + sv["pin_full"]
    Lf = [round(L * sv["m_short"] / m_full, 4) for L in sv["p5_wing"]]
    return dict(Lw=Lw, Lb=Lb, Rw=sv["R_wing"], Rb=sv["R_body"], dw=[t3_delta(L, sv["R_wing"]) for L in Lw],
                db=t3_delta(Lb, sv["R_body"]), Lf=Lf, df=[t3_delta(L, sv["R_wing"]) for L in Lf], rho=[_f4(L / 5) for L in Lf],
                p5w=sv["p5_wing"][0], pjtw=sv["pjt_wing"][0], p5b=sv["p5_body"], pjtb=sv["pjt_body"],
                tip=round(sv["tip"], 2), rock=round(sv["rock_deg"], 2), wdeg=round(sv["worst_deg"], 2), wmm=round(sv["worst_mm"], 2),
                flo=round(sv["float_lo"], 2), fhi=round(sv["float_hi"], 2), peg=sv["peg"], sock=sv["sock"],
                r11u=(sv["ref2"][175], round(sv["ref2"][175] * sv["px_mm"], 2)),
                r11l=([sv["ref2"][k] for k in (200, 225, 250)], [round(sv["ref2"][k] * sv["px_mm"], 2) for k in (200, 225, 250)]),
                px_mm=sv["px_mm"])


def angles(values):
    return " / ".join(f"{x:.2f}°" for x in values)


N_ = r"(-?\d+(?:\.\d+)?)"


def num_rows(R, S, sv):
    """G-DOCS-NUM: (name, text, regex, expected values, tolerance) rows; a row FAILs when its anchor is missing or any captured
    number differs from the recomputed value by more than the tolerance (T3-B: one-sided, see num_expect)."""
    if sv is None:
        return {"G-DOCS-NUM sealed sources (pjtg / stance / z8 JSONs)": (False, "no --case or a sealed JSON missing")}
    e = num_expect(sv)
    rows_ = [
        ("N-7 README T3 wing δ (short pin)", R, rf"δ ≤ asin\(L_end / \(5 \(R \+ 0\.02\)\)\) − 0\.5°: {N_}° / {N_}° / {N_}°", e["dw"], 0),
        ("N-7 README T3 L_end / R", R, rf"L_end {N_} / {N_} / {N_} on plate 5, R {N_}", e["Lw"] + [e["Rw"]], 0),
        ("N-7 README T3-B body δ / L / R", R, rf"δ ≤ {N_}° \(L {N_} on plate 5; R {N_}", [e["db"], e["Lb"], e["Rb"]], "t3b"),
        ("N-7 README full-pin L", R, rf"deposited lever on plate 5 L {N_} / {N_} / {N_} at a climb end", e["Lf"], 0),
        ("N-7 README full-pin δ / ρ_U", R, rf"its T3 bounds are δ ≤ {N_}° / {N_}° / {N_}° and ρ_U ≤ {N_} / {N_} / {N_}",
         e["df"] + e["rho"], 0),
        ("N-7 README deposited wing L (P5 / PJ-T31)", R, rf"deposited minimum L {N_} on plate 5 and {N_} on PJ-T31", [e["p5w"], e["pjtw"]], 0),
        ("N-7 README lever margin (PJ-T31 / P5)", R, rf"deposited {N_} \(PJ-T31\) / {N_} \(kit P5\)", [e["pjtw"], e["p5w"]], 0),
        ("N-8 README pin float", R, rf"its pin keeps {N_}–{N_} mm of upward float in the slot", [e["flo"], e["fhi"]], 0),
        ("N-8 README rock / tip / worst", R, rf"{N_}° nominal, tip drop about {N_} mm; worst ±0\.05 vertex {N_}° / {N_} mm",
         [e["rock"], e["tip"], e["wdeg"], e["wmm"]], 0.01),
        ("N-9 README stand peg / socket", R, rf"The {N_} × {N_} mm peg enters a {N_} × {N_} mm socket", e["peg"] + e["sock"], 0),
        ("N-12 README R11-U (image-plane mm)", R, rf"\| R11-U, fin row 175 \(J-9b\) \| {N_} px \|[^|]*\| {N_} image-plane mm at {N_} mm/px",
         [e["r11u"][0], e["r11u"][1], e["px_mm"]], 0),
        ("N-12 README R11-L (image-plane mm)", R, rf"\| R11-L, fin rows 200 / 225 / 250 \(J-9b\) \| {N_} / {N_} / {N_} px \|[^|]*\| "
         rf"{N_} / {N_} / {N_} image-plane mm at {N_} mm/px", e["r11l"][0] + e["r11l"][1] + [e["px_mm"]], 0),
        ("N-7 REVIEW Z6 deposited lever", S, rf"PJ-T31 wing {N_} / body {N_}; kit P5 wing {N_} / body {N_}",
         [e["pjtw"], e["pjtb"], e["p5w"], e["p5b"]], 0),
        ("N-7 REVIEW full-pin L", S, rf"gives P5 L {N_} / {N_} / {N_} at θ_end", e["Lf"], 0),
        ("N-7 REVIEW full-pin δ / ρ_U", S, rf"\(δ ≤ {N_} / {N_} / {N_}°, ρ_U ≤ {N_} / {N_} / {N_}\)", e["df"] + e["rho"], 0),
        ("N-7 REVIEW T3 wing δ / L / R", S, rf"wing {N_} / {N_} / {N_}° at θ_end 68 / 69\.5 / 70\.27° \(L {N_} / {N_} / {N_}, R {N_}\)",
         e["dw"] + e["Lw"] + [e["Rw"]], 0),
        ("N-7 REVIEW T3-B body δ / L", S, rf"body {N_}° \(L {N_}; sealed R {N_}", [e["db"], e["Lb"], e["Rb"]], "t3b"),
        ("N-7 REVIEW lever margin", S, rf"{N_} CAD / {N_} PJ-T31 / {N_} P5", [CAD_LEVER, e["pjtw"], e["p5w"]], 0),
        ("N-8 REVIEW pin float / tip", S, rf"its pin keeps {N_}–{N_} mm of upward float.*?tip drop about {N_} mm",
         [e["flo"], e["fhi"], e["tip"]], 0.01),
        ("N-12 REVIEW R11-U", S, rf"R11-U row 175 {N_} px = {N_} image-plane mm at {N_} mm/px", [e["r11u"][0], e["r11u"][1], e["px_mm"]], 0),
        ("N-12 REVIEW R11-L", S, rf"R11-L rows 200 / 225 / 250 = {N_} / {N_} / {N_} image-plane mm at {N_} mm/px",
         e["r11l"][1] + [e["px_mm"]], 0),
    ]
    out = {}
    for name, text, rx, want, tol in rows_:
        m = re.search(rx, text)
        if not m:
            out[name] = (False, "anchor missing")
            continue
        got = [float(g) for g in m.groups()]
        if tol == "t3b":
            ok = len(got) == len(want) and want[0] - 0.01 - 1e-9 <= got[0] <= want[0] + 1e-9 and all(
                abs(a - b) <= 1e-9 for a, b in zip(got[1:], want[1:]))
        else:
            ok = len(got) == len(want) and all(abs(a - b) <= tol + 1e-9 for a, b in zip(got, want))
        out[name] = (ok, f"text {got} vs sealed {[round(w, 4) for w in want]}")
    bad_phr = [k for k in ("first wing-tyre contact", "wing tyres stand") if k in R or k in S]
    out["N-8 no 'first wing-tyre contact' / 'wing tyres stand … clear'"] = (not bad_phr, bad_phr)
    return out


BRAND_RX = r"\b(evergreen|die\s+hard|imdb|film|movie|n473ev)\b|stripe motif only"
URL_RX = r"\(\s*https?://[^)\s]*\s*\)|<https?://[^>]*>|https?://\S+"
LIVERY = "The colour bands follow"


def root_row(root_text):
    rs = [ln for ln in (root_text or "").splitlines() if "](Boeing747/)" in ln]
    return rs[0] if len(rs) == 1 else None


def brand_scopes(readme, root_text, review=None):
    """N-14 BRAND scopes: title, image alt texts, intro (title to the first "## "), the livery paragraph, the AMS table, the
    repo-root Boeing747 row, and (FINAL-N2 N2-3) the REVIEW.md title line.  Sources and the proof sheet are out of scope."""
    title = readme.splitlines()[0] if readme else ""
    rtitle = review.splitlines()[0] if review else ""
    alts = " | ".join(re.findall(r"!\[([^\]]*)\]", readme))
    intro = readme.split("\n## ", 1)[0]
    paras = re.split(r"\n\s*\n", readme)
    liv = [p_ for p_ in paras if p_.strip().startswith(LIVERY)]
    ams = "\n".join(ln for ln in section(readme, "Plates and proof jobs").splitlines()
                    if ln.strip().startswith("|") and (re.match(r"\|\s*[1-4]\s*\|", ln.strip()) and ln.count("|") == 4
                                                       or "AMS slot" in ln))
    return {"title": title, "alt texts": alts, "intro": intro, "livery": liv[0] if len(liv) == 1 else None, "AMS table": ams or None,
            "root row": root_row(root_text), "REVIEW title": rtitle if rtitle.startswith("# ") else None}


def brand_check(readme, root_text, review=None):
    sc = brand_scopes(readme, root_text, review)
    hits = {k: sorted({m.group(0).lower() for m in re.finditer(BRAND_RX, re.sub(URL_RX, " ", v), re.I)}) for k, v in sc.items() if v}
    missing = [k for k, v in sc.items() if not v]
    return not missing and not any(hits.values()), dict(missing=missing, hits={k: v for k, v in hits.items() if v})


STALE = ["Control B is BROKEN", "run54docs", "run68rf1", "1.4304", "1.8007", "1.8065", "1.3617", "0.2723", "7.69°", "10.13°", "2.08 mm",
         "stay until the owner",
         "22.0° to the ground", "almost parallel", "4.35 %", "1.4328"]     # C31b: the 7.0° body-stop claims (README + C31b entry)


def stale_check(readme, sec):
    t = readme + "\n" + sec
    t2 = flat(t)
    hits = [k for k in STALE if k in t or k in t2]
    return not hits, hits


GH_OK = r"https://github\.com/vasilyevstan/3d-design/(?:(?:tree|blob|raw)/[0-9a-f]{7,40}/\S*|issues/\d+)$"
PRINT_RX = r"\.(gcode\.3mf|3mf|gcode)$"


def link_policy(readme, sec, root, pack_sha):
    """N-5 link policy over README and the REVIEW C31 section."""
    bad = []
    src = section(readme, "Scale and sources")
    for name, text, srcs in (("README", readme, src), ("REVIEW C31", sec, "")):
        tg = re.findall(r"\]\(([^)\s]+)\)", text)
        bare = re.findall(r"(?<!\()\bhttps?://[^\s)>\]]+", re.sub(r"\]\([^)]*\)", "]()", text))
        for t_ in tg + bare:
            p_ = t_.split("#")[0]
            if re.search(PRINT_RX, p_, re.I):
                ok = p_ == "Boeing747.gcode.3mf" and (root / p_).is_file() and bool(pack_sha) and \
                    hashlib.sha256((root / p_).read_bytes()).hexdigest() == pack_sha
                if not ok:
                    bad.append(f"{name}: print-file link {t_} (must be the local Boeing747.gcode.3mf = sealed pack)")
                continue
            if re.match(r"[a-z][a-z0-9+.-]*:", t_, re.I):
                if not (re.match(GH_OK, t_) or (srcs and t_ in srcs)):
                    bad.append(f"{name}: host link {t_}")
    return not bad, bad


VERB_RX = r"\b(printed|accepted|tested|verified|proved|proven|passed|fitted)\b"
PHYS_RX = r"\b(owner|owner's|physical|physically|PJ-T31|PJ-S31|proof prints?|T[1-7]|T3-B|T6-N|T-Q|T-L2?|R7-K|K-6)\b"
NEG_RX = r"\b(not|no|nothing|never|none|pending|until|unproven|before|assumed|expected|design intent|if)\b|NOT PASS"


def sentences(text):
    t = flat(text)
    out = []
    for cell in re.split(r"\s\|\s|^\||\|$", t):
        out += [x.strip() for x in re.split(r"(?<=[.;!?])\s+", cell) if x.strip()]
    return out


def claim_check(readme, sec):
    bad = [s_ for s_ in sentences(readme) + sentences(sec)
           if re.search(VERB_RX, s_, re.I) and re.search(PHYS_RX, s_) and not re.search(NEG_RX, s_, re.I)]
    return not bad, bad


# ---------------------------------------------------------------------------------------------------- FINAL-N2 N2-2 CAP-SUBJ
CAPS_R19 = {"kit": RA["kit"], **RA["plates"], **RA["proofs"]}                # R19 route-A caps (c31case.ROUTES["A"])
SUBJ8 = {"kit", "P1", "P2", "P3", "P4", "P5", "PJ-T31", "PJ-S31"}
PLATE_SUBJ = {"1": "P1", "2": "P2", "3": "P3", "4": "P4", "5": "P5", "6": "PJ-T31", "7": "PJ-S31"}
SUBJ_RX = re.compile(r"(?P<kit>\b[Kk]it\b(?:\s+P1[–-]P5\b)?|\bP1[–-]P5\b)|(?P<pj>\bPJ-[TS]31\b)|\bP(?P<pn>[1-5])\b(?![–-]P\d)"
                     r"|\b[Pp]late\s+(?P<pl>[1-5])\b")
TRI_RX = re.compile(r"(?<![\d:.])(?P<t>\d+:\d{2}(?::\d{2})?)\s*/\s*(?P<g>\d+(?:\.\d+)?)(?:\s*g)?\s*/\s*(?P<c>\d+)(?!\d|[.:]\d)"
                    r"(?:\s*/\s*(?P<c2>\d+)(?!\d|[.:]\d)|\s*(?:J-7\s*)?\((?P<c3>\d+)\s+seeded\))?")     # a sentence-final "." ends a triple
TIME_RX = re.compile(r"(?<![\d:.])(\d+:\d{2}(?::\d{2})?)(?![\d:])")
GRAM_RX = re.compile(r"(?<![\w.–-])(\d+(?:\.\d+)?)\s*g\b")
CHG_RX = re.compile(r"(?<![\w.:–-])(\d+)\s+(?:colour\s+)?(?:changes|seeded)\b|\((\d+)\s+seeded\)")       # never the 7 of "J-7 changes"
COL_KIND = [(r"^time$", "t"), (r"^(filament|grams)$", "g"), (r"changes|j-7 / seeded", "c")]


def _secs(t):
    p_ = [int(x) for x in t.split(":")]
    p_ += [0] * (3 - len(p_))
    return p_[0] * 3600 + p_[1] * 60 + p_[2]


def pack_json(case, pack_sha):
    """N2-2: the sealed c31pack JSON of CASE -> {subject: dict(t seconds, g grams, c {J-7, seeded})}.  None (CAP-SUBJ FAILs) if it is
    missing, if its pack SHA is not the sealed --pack, if its own gate failed, or (under the J-4 wrapper) if another case stamped it."""
    if not case:
        return None, "no --case"
    pj = Path(case) / "gates/pack/out/pack_manifest.json"
    try:
        d = json.loads(pj.read_text())
    except (OSError, ValueError):
        return None, f"missing {pj}"
    if not pack_sha or d.get("pack_sha256") != pack_sha:
        return None, "pack JSON SHA != the sealed --pack"
    if d.get("gates_ok") is not True:
        return None, "pack JSON gates_ok is not true"
    cs = os.environ.get("C31_CASE_SHA")
    if cs and d.get("manifest_sha256") != cs:
        return None, "pack JSON not stamped by this case"
    act = {PLATE_SUBJ[k]: dict(t=v["seconds"], g=v["grams"], c={v["changes_j7"], v["seeded"]}) for k, v in d["plates"].items()}
    ks = [d["plates"][str(i)] for i in range(1, 6)]
    act["kit"] = dict(t=d["kit"]["seconds"], g=d["kit"]["grams"], c={sum(q["changes_j7"] for q in ks), d["kit"]["seeded"]})
    return act, f"{pj.parent.parent.parent.parent.name} pack JSON {d['pack_sha256'][:8]}"


def cap_num_ok(act, subj, kind, val):
    a_, cap = act[subj], CAPS_R19[subj]
    if kind == "t":
        return _secs(val) in (a_["t"], _secs(cap[0]))
    if kind == "g":
        return abs(float(val) - a_["g"]) <= 0.005 or abs(float(val) - cap[1]) <= 1e-9
    return int(val) in a_["c"] | {cap[2]}


def cap_subjects(s):
    out = []
    for m in SUBJ_RX.finditer(s):
        k = "kit" if m.group("kit") else m.group("pj") if m.group("pj") else "P" + (m.group("pn") or m.group("pl"))
        out.append((m.start(), m.end(), k))
    return out


def cap_typed(s):
    """(position, kind, token) of every cap-form number: H:MM[:SS] (t), N g (g), N changes / seeded (c); a T / G / C triple is typed
    by position."""
    out, s2 = [], list(s)
    for m in TRI_RX.finditer(s):
        for k, kind in (("t", "t"), ("g", "g"), ("c", "c"), ("c2", "c"), ("c3", "c")):
            if m.group(k):
                out.append((m.start(k), kind, m.group(k)))
        for i in range(m.start(), m.end()):
            s2[i] = " "
    s2 = "".join(s2)
    for rx, kind in ((TIME_RX, "t"), (GRAM_RX, "g"), (CHG_RX, "c")):
        for m in rx.finditer(s2):
            g = next(i for i in range(1, (m.lastindex or 1) + 1) if m.group(i))
            out.append((m.start(g), kind, m.group(g)))
    return sorted(out)


def cap_word(s):
    """word-bounded cap / caps, not after sphere / spherical / end / hub"""
    for m in re.finditer(r"\b(caps?)\b", s, re.I):
        prev = re.findall(r"([A-Za-z]+)[\s-]*$", s[:m.start()])
        if prev and prev[0].lower() in ("sphere", "spherical", "end", "hub"):
            continue
        return True
    return False


def split_tables(text):
    """(tables [(first line no, [[cells]])], the prose with the table lines blanked)"""
    lines, tables, keep, i = text.split("\n"), [], [], 0
    while i < len(lines):
        if lines[i].strip().startswith("|"):
            j = i
            while j < len(lines) and lines[j].strip().startswith("|"):
                j += 1
            tables.append((i + 1, [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines[i:j]]))
            keep += [""] * (j - i)
            i = j
        else:
            keep.append(lines[i])
            i += 1
    return tables, "\n".join(keep)


def prose_sentences(text):
    """paragraph / bullet blocks, wrapped lines joined, split after . ! ? followed by white space"""
    out = []
    for b in re.split(r"\n\s*\n|\n(?=\s*(?:[-*]|\d+\.)\s)", text):
        f = re.sub(r"\s*\n\s*", " ", b).strip()
        out += [x.strip() for x in re.split(r"(?<=[.!?])\s+", f) if x.strip()]
    return out


def cap_subj_one(text, where, act):
    """N2-2 on one scope.  Cap claims: a prose sentence with a cap word and a cap-form number (subject = the nearest preceding subject
    token in the sentence), or a table row under a header with a Cap column (D-C31-N2-3: the row inherits "cap" from its header; the
    cell kinds come from the header Time / Filament|Grams / changes columns; the subject is the row's first cell, a bare 1-5 meaning
    plate n), or a row of another table that itself carries a cap word.  No subject: FAIL in README, INFO in REVIEW."""
    fails, info, n, bound = [], [], 0, []
    tables, prose = split_tables(text)
    for _, blk in tables:
        hdr = blk[0]
        capcols = [i for i, h_ in enumerate(hdr) if re.search(r"\bcaps?\b", h_, re.I)]
        for r in blk[1:]:
            if all(re.fullmatch(r"[\s:-]*", c) for c in r):
                continue
            first = r[0].replace("*", "").replace("`", "").strip()
            sj = cap_subjects(first)
            subj = sj[0][2] if sj else ("P" + first if re.fullmatch(r"[1-5]", first) else None)
            if capcols:
                nums = []
                for i, c in enumerate(r[1:], 1):
                    c2 = c.replace("*", "")
                    kind = None if i in capcols else next((k for rx, k in COL_KIND if i < len(hdr) and re.search(rx, hdr[i].strip(), re.I)), None)
                    if kind:
                        nums += [(kind, x) for x in re.findall(r"(?<![\w.:])(\d+(?::\d{2}){0,2}(?:\.\d+)?)", c2)]
                    else:
                        nums += [(k, v) for _, k, v in cap_typed(c2)]
            else:
                row = " | ".join(r)
                if not cap_word(row):
                    continue
                nums = [(k, v) for _, k, v in cap_typed(row.replace("*", ""))]
                if not nums:
                    continue
            n += 1
            if subj is None:
                (fails if where == "README" else info).append(f"{where} row without subject: {r[0][:40]}")
                continue
            if capcols:
                bound.append(subj)
            bad = [(k, v) for k, v in nums if not cap_num_ok(act, subj, k, v)]
            if bad:
                fails.append(f"{where} row {subj}: {bad}")
    for s_ in prose_sentences(prose):
        if not cap_word(s_):
            continue
        nums = cap_typed(s_)
        if not nums:
            continue
        n += 1
        sj = cap_subjects(s_)
        for pos, k, v in nums:
            pre = [x for x in sj if x[1] <= pos]
            if not pre:
                (fails if where == "README" else info).append(f"{where} no subject: {v} in: {s_[:110]}")
                continue
            if not cap_num_ok(act, pre[-1][2], k, v):
                fails.append(f"{where} {pre[-1][2]} {k} {v} in: {s_[:130]}")
    return fails, info, n, bound


def cap_subj(readme, sec, act):
    if act is None:
        return False, False, dict(fails=["no sealed pack JSON"])
    fr, ir, nr_, br = cap_subj_one(readme, "README", act)
    fv, iv, nv, bv = cap_subj_one(sec, "REVIEW C31", act)
    tables_ok = sorted(br) == sorted(SUBJ8) and sorted(bv) == sorted(SUBJ8)
    return not (fr + fv), tables_ok, dict(fails=fr + fv, info=ir + iv, claims=(nr_, nv), bound=(sorted(br), sorted(bv)))


# ---------------------------------------------------------------------------------------------------- FINAL-N2 N2-1 BYTES-CLAIM
PLATE_NAME = {1: "P1", 2: "P2", 3: "P3", 4: "P4", 5: "P5", 6: "PJ-T31", 7: "PJ-S31"}
NAME_RX = {"P1": r"\b(P1|[Pp]late 1)\b(?![–-]P\d)", "P2": r"\b(P2|[Pp]late 2)\b", "P3": r"\b(P3|[Pp]late 3)\b",
           "P4": r"\b(P4|[Pp]late 4)\b", "P5": r"\b(P5|[Pp]late 5)\b", "PJ-T31": r"\bPJ-T31\b", "PJ-S31": r"\bPJ-S31\b"}
BC_CLAIM = (r"\bunchanged\b|\bbyte-identical\b", r"\bplates?\b|\bG-codes?\b|\bSTLs?\b")
BC_NOUN = r"(plates?|G-codes?|STLs?)\b"


def changed_members(ref_pack, new_pack, ref_case, stl_dir):
    """N2-1: {plates: [changed plate names], stls: [changed / missing STL basenames], n: (plates, STLs)} comparing the 7 G-code members of
    ref_pack (the FINAL-M run78 pack) with the sealed pack, and the stl_dir *.stl SHAs with the run78case manifest (run78kitS/stl).
    None if any source is missing."""
    if not (ref_pack and new_pack and ref_case and stl_dir):
        return None
    try:
        pl = [PLATE_NAME[n] for n in range(1, 8) if gsha(ref_pack, n) != gsha(new_pack, n)]
        ins = json.loads(Path(ref_case).read_text())["body"]["inputs"]
    except (OSError, KeyError, ValueError):
        return None
    ref = {Path(k).name: v for k, v in ins.items() if Path(k).parent.name == "stl" and k.endswith(".stl")}
    new = {p_.name: hashlib.sha256(p_.read_bytes()).hexdigest() for p_ in Path(stl_dir).glob("*.stl")}
    st = sorted(n for n in set(ref) | set(new) if ref.get(n) != new.get(n))
    return dict(plates=pl, stls=st, n=(7, len(ref), len(new)))


def bytes_claim(readme, sec, ch):
    """every README / REVIEW C31 sentence (or table row) with unchanged / byte-identical and plate / G-code / STL must name every changed
    member (a changed plate: its name and "re-sliced"; a changed STL: its basename) and must not quantify "every" / "all" (up to 3
    words, never "other") over plates / G-codes / STLs when that set holds a changed member."""
    if ch is None or ch["n"] != (7, 80, 84):
        return False, dict(error="expected 7 plates, 80 reference STLs and 84 with the four window inlays", ch=ch)
    tabs_r, pr_r = split_tables(readme)
    tabs_v, pr_v = split_tables(sec)
    sents = [("README", s_) for s_ in prose_sentences(pr_r)] + [("REVIEW C31", s_) for s_ in prose_sentences(pr_v)]
    sents += [(w, " | ".join(r)) for w, tabs in (("README", tabs_r), ("REVIEW C31", tabs_v)) for _, blk in tabs for r in blk]
    claims, bad = [], []
    for w, s_ in sents:
        if not (re.search(BC_CLAIM[0], s_, re.I) and re.search(BC_CLAIM[1], s_, re.I)):
            continue
        claims.append(f"{w}: {s_[:80]}")
        why = [f"{m} not named" for m in ch["plates"] if not (re.search(NAME_RX[m], s_) and "re-sliced" in s_)]
        why += [f"STL {m} not named" for m in ch["stls"] if m not in s_]
        for q in re.finditer(r"\b(every|all)\b", s_, re.I):
            nxt = re.match(r"((?:\s+(?!other\b)[\w-]+){0,3}?)\s+" + BC_NOUN, s_[q.end():], re.I)
            if not nxt:
                continue
            noun = nxt.group(2).lower()
            pool = ch["stls"] if noun.startswith("stl") else ch["plates"]
            if pool:
                why.append(f"'{q.group(1)}{nxt.group(1)} {nxt.group(2)}' over a set with {pool}")
        if why:
            bad.append(f"{w}: {why} in: {s_[:110]}")
    return bool(claims) and not bad, dict(changed=dict(plates=ch["plates"], stls=ch["stls"], n=ch["n"]), claims=claims, bad=bad)


def trailing_and(readme):
    blocks = re.split(r"\n\s*\n|\n(?=\s*(?:[-*]|\d+\.)\s)", readme)
    bad = [b.strip()[-60:] for b in blocks if re.search(r"\band$", b.strip())]
    return not bad, bad


def listing_of(root):
    files = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    dirs = sorted(str(p.relative_to(root)) for p in root.rglob("*") if p.is_dir() and "__pycache__" not in p.parts)
    return files, dirs


def manifest_inputs(case):
    if not case:
        return None
    return json.loads((Path(case) / "c31case.json").read_text())["body"]["inputs"]


def pub_rows(root, readme, sec, root_text, ins, listing=None, pack_sha=None):
    """N-5 / N-11 DOCS-PUB rows on a staged model folder."""
    files, dirs = listing or listing_of(root)
    h = lambda rel: hashlib.sha256((root / rel).read_bytes()).hexdigest() if (root / rel).is_file() else None  # noqa: E731
    ins = ins or {}
    sealed = {(Path(k).name, v) for k, v in ins.items()}
    blends = {v for k, v in ins.items() if Path(k).name == "Boeing747.blend"}
    pub = [f for f in files if f.split("/")[0] in ("data", "stl", "views")]
    unsealed = [f for f in pub if (Path(f).name, h(f)) not in sealed]
    kinds = {k: [f for f in pub if f.startswith(k + "/")] for k in ("data", "stl", "views")}
    wrong_type = [f for f in pub if not ((f.startswith("data/") and f.endswith(".json")) or (f.startswith("stl/") and f.endswith(".stl"))
                                         or (f.startswith("views/") and f.endswith(".png")))]
    rr = root_row(root_text)
    R = flat(readme)
    S = flat(sec)
    return {
        "PUB pack SHA == sealed pack": bool(pack_sha) and h("Boeing747.gcode.3mf") == pack_sha and pack_sha in ins.values(),
        "PUB blend SHA == sealed C31 blend": len(blends) == 1 and h("Boeing747.blend") in blends,
        "PUB data/*.json, stl/*.stl, views/*.png == manifest": all(kinds.values()) and not unsealed and not wrong_type,
        "PUB inventory 1 *.gcode.3mf / 1 *.blend / 0 ^[Cc]\\d+$ folders":
            sum(f.endswith(".gcode.3mf") for f in files) == 1 and sum(f.endswith(".blend") for f in files) == 1
            and not [d for d in dirs if re.fullmatch(r"[Cc]\d+", Path(d).name)],
        "PUB no pre-publish sentence": not [k for k in PRE_PUB_SENTENCES if k in R or k in S or k in readme or k in sec],
        "PUB root README row (441.6 mm, 1:160)": bool(rr) and "441.6 mm" in rr and "1:160" in rr,
    }, dict(unsealed=unsealed[:6], wrong_type=wrong_type[:6], n=(len(kinds["data"]), len(kinds["stl"]), len(kinds["views"])),
            gcode3mf=[f for f in files if f.endswith(".gcode.3mf")], blend=[f for f in files if f.endswith(".blend")],
            cdirs=[d for d in dirs if re.fullmatch(r"[Cc]\d+", Path(d).name)])


def check(readme, review, *, root=md, dirs=None, arch=None, views_sealed=None, rf=None, root_text=None, sv="sealed", mode=None,
          listing=None, ins="sealed", pack_sha="sealed", pack_act="sealed", changed="sealed", hist_ref="sealed", hist_cite="sealed",
          geo="sealed"):
    arch = ARCH if arch is None else arch
    geo = GEO_J if geo == "sealed" else geo
    root_text = ROOT_TEXT if root_text is None else root_text
    sv = SV if sv == "sealed" else sv
    mode = MODE if mode is None else mode
    ins = INS if ins == "sealed" else ins
    pack_sha = PACK_SHA if pack_sha == "sealed" else pack_sha
    pack_act = PACK_ACT if pack_act == "sealed" else pack_act
    changed = CHANGED if changed == "sealed" else changed
    hist_ref = HIST_TXT if hist_ref == "sealed" else hist_ref
    hist_cite = CITE_TXT if hist_cite == "sealed" else hist_cite
    dirs = dirs if dirs is not None else sorted(p.name for p in root.iterdir() if p.is_dir())
    sec = c31_section(review)
    ent = c31b_entry(review)                    # C31b D-C31b-DOCS-SCOPE: current claims = README + the C31b entry
    R, S, E = flat(readme), flat(sec), flat(ent)
    anchors = {slug(h) for h in re.findall(r"(?m)^#+\s+(.*)$", readme)}
    proof = section(readme, "Owner proof sheet")
    prow = {r[0]: r for r in rows(proof) if r and r[0] in TESTS}
    resid = {r[0]: r for r in rows(section(readme, "Known deviations and likeness residuals"))}
    wing_leg = re.search(r"\*\*Wing legs.*?(?=\n   - \*\*|\n   - Glue)", readme, re.S)
    first_img = re.search(r"!\[[^\]]*\]\(([^)]+)\)", readme)
    row_res = {it: cost_row(readme, it, arch.get(it), cap) for it, (_, cap) in ROWS.items()}
    row_res[KIT_ROW] = cost_row(readme, KIT_ROW, kit_arch(arch), RA["kit"])
    plate_status = [r[7] for r in rows(section(readme, "Plates and proof jobs")) if len(r) == 9 and r[0] != "Item"]
    lk_r, bad_r = links_ok(readme, root, anchors, dirs)
    lk_v, bad_v = links_ok(sec, root, set(), dirs)
    lp_ok, lp_bad = link_policy(readme, ent, root, pack_sha)
    cl_ok, cl_bad = claim_check(readme, ent)
    cs_ok, cs_tab, cs_info = cap_subj(readme, ent, pack_act[0] if pack_act else None)
    bc_ok, bc_info = bytes_claim(readme, ent, changed)
    br_ok, br_info = brand_check(readme, root_text, review)
    st_ok, st_bad = stale_check(readme, ent)
    ta_ok, ta_bad = trailing_and(readme)
    nr = num_rows(R, E, sv)
    proof_limits = num_expect(sv) if sv else None
    dh_ok, dh_info = docs_hist(review, hist_ref, hist_cite)
    tl2_ok, tl2_info = tl2_check(readme, geo)
    t = {
        "owner folder rule (no c<digits>* folder)": not [d for d in dirs if re.match(r"[cC]\d", d)],
        "local links resolve (README)": lk_r,
        "local links resolve (REVIEW C31)": lk_v,
        "cover = Z9 1:160 render": bool(first_img) and first_img.group(1) == COVER and (root / COVER).is_file(),
        "release state": RELEASE in R and RELEASE in S and OLD_RELEASE not in R and OLD_RELEASE not in S,
        "OD1 open + assumed, OD2-OD7 labelled": all(k in R and k in S for k in (OD1_OPEN, OD1_ASSUMED, OD_LABEL)),
        "no physical item is PASS (README + REVIEW)": "No physical item is PASS" in R and "No physical item is PASS" in S,
        "route + 1:160 + size 120.8": all(k in R for k in ("Route A", "1:160", "441.6 × 372.8 × 120.8", "441.644 × 372.752 × 120.835")),
        **{f"plate row {it} == pack bytes + cap": v[0] for it, v in row_res.items()},
        "pack plates 5 / PJ-T31 == archive G-code": all(it in arch and arch[it]["sha"] == g for it, g in ARCH_G.items()),
        "pack SHA in README + REVIEW": bool(PACK_SHA) and PACK_SHA in R and PACK_SHA in E,
        "C31c entry on top of REVIEW C31": bool(ent) and ent.split("\n", 1)[-1].lstrip().startswith(C31C_TITLE),
        "C31c windows and gear": all(k in R for k in ("72 cabin windows on the left and 81 on the right", "five door panes on each side",
                                                      "views/c31c-windows.png", "views/c31c-gear.png")) and "163" in E,
        "C31b DOCS-HIST (C31 history == main 8caf095 + the two D-C31b-FIG bullets)": dh_ok,
        "plate status tokens canonical": bool(plate_status) and all(s in STATUS for s in plate_status),
        f"proof jobs as plates ({mode})": ("pending OD1 publish" in R if mode == "PRE" else "pending OD1 publish" not in R)
                                           and "c31-proof/" not in readme and "c31-proof/" not in sec,
        "N-5 link policy (hosts, print-file links)": lp_ok,
        "N-5 claim lexicon (no unnegated physical claim)": cl_ok,
        "N2-2 CAP-SUBJ (README + REVIEW C31: every cap number = its subject's sealed actual or R19 cap)": cs_ok,
        "N2-2 CAP-SUBJ cap tables bound (README 8 + REVIEW C31 8 subjects)": cs_tab,
        "N2-1 BYTES-CLAIM (changed members named; no every/all over them)": bc_ok,
        "N-5 no paragraph / bullet ending in 'and'": ta_ok,
        "N-14 BRAND": br_ok,
        "N-14 fin motif wording": "an unlettered geometric motif of four diagonal stripes over a ring arc" in R,
        "N-15 STALE": st_ok,
        "N-1 P3 bytes named (e5171378 / 05186e19)": all(k in R and k in S for k in ("e5171378", "05186e19")),
        **{f"G-DOCS-NUM {k}": v[0] for k, v in nr.items()},
        "J-7 rule text": all(k in R for k in ("J-7 rule", "M620 S<n>A", "; MACHINE_START_GCODE_END", "Plate 5 reads 44")),
        "wire Ø/length/QC/CA": all(k in R for k in ("Ø1.0 steel wire", "Ø0.99–1.01", "4.24 mm", "9.52 mm", "gel CA",
                                                     "outboard boss faces only", "(|v| 2.12)", "1.32 mm", "24 h", "turn freely")),
        "J-6 / N-7 full-span pin wording": all(k in R for k in ("not an automatic answer to a T7 failure", "Z6 fallback for the physical T3",
                                                                "below the 1.41 G-T1m minimum")),
        "G-ASM wing-leg paths": bool(wing_leg) and all(k in wing_leg.group(0) for k in ("θ 25°, s 0", "θ 0°, s +0.25", "(θ 0°, s 0)",
                                                                                         "strikes the level stop")),
        "G-ASM body path + assembly text": "θ 0°, s +0.35" in R and ASSEMBLY.lower() in R.lower() and ASSEMBLY.lower() in S.lower(),
        "J1 key domain (C27)": all(k in R for k in ("0–18.0 mm", KEY_SXSY, "0.8 mm lead taper", "1 mm end spare")),
        "orientations": "trucks print UPRIGHT" in R and "legs print SIDE-DOWN" in R and "nose leg prints UPRIGHT" in R,
        "AMS slots (+ drums slot 4)": all(k in R for k in ("#F3F1E9", "#267156", "#A6ACB0", "#243542", "brake drums")),
        "lift range (design intent)": all(k in R for k in ("design intent / expected, pending the owner's proof", "±5° pitch",
                                                           "±3° roll", "15° stand", "±10° pitch is allowed only after")),
        "set-down ≤ 5°": "Set it down level, within 5°" in R,
        "rebound expected + OD8": all(k in R for k in ("one small rebound is expected", "about 1 s", "OD8", "10–13°", "pending owner exception")),
        "J-5 5× wording": bool(sv) and min(CAD_LEVER, sv["p5_wing"][0], sv["pjt_wing"][0]) >= 1.41
                        and min(proof_limits["Lf"]) >= 1.30
                        and all(k in R for k in ("at least 5×", "0.2814", "G-T1e", f"{CAD_LEVER:.4f}",
                                                 f"{sv['p5_wing'][-1] / .2814:.2f}×", f"{sv['pjt_wing'][-1] / .2814:.2f}×")),
        "J-3 / N-8 stance / rock": all(k in R for k in ("G-Q3", "0.64° nominal", "tip drop about 1.95 mm", "1.15° / 3.51 mm",
                                                        "rests on its four tyres", "(design intent)")),
        f"nose share {NOSE} deposited (Z14)": bool(sv) and sv["nose"] in R and "deposited kit" in R and "Z14" in R and sv["nose"] in E,
        "torque links": LINK_ARMS and not re.search(NO_LINKS, readme + sec, re.I)
                        and f"{_G31.TL_W:.2f} mm arms" in R,
        "J-11 drums Charcoal": "Brake drums (J-11)" in R and "Charcoal" in R,
        "J-12a nose oleo": all(k in R for k in ("Ø1.90 lower / Ø2.25 upper", "fallback 1", "T6-N")),
        "residual table J-10": (resid.get("N, outboard nacelle ground clearance (J-10)", [])[1:4] == ["13.884", "11.38–13.31", "+0.57 over the maximum"]
                                and resid.get("P, inboard nacelle ground clearance (J-10)", [])[1:4] == ["8.806", "7.13–8.56", "+0.24 over the maximum"]
                                and resid.get("R-NAC, nacelle OD (J-10)", [])[1:4] == ["16.822", "16.40", "+0.42 (2.6 %)"]),
        "residual table J-9": all(any(k in r0 for r0 in resid) for k in ("(J-9a)", "(J-9b)", "(J-9d)")) and "1.0638" in R and "+0.37" in R,
        "Z15 residual numbers": all(k in R for k in ("+5.7…+8.0", "1.87 / 1.78", "0.45", "1.217:1", "3.28")),
        "C30 text corrected": "0.16 mm layers (0.20 first course)" in R and "PJ-T31 has none" in R
                              and not re.search(r"0\.12 mm \(0\.20 first", R) and "All plates use a prime tower" not in R,
        "proof sheet illustrated": f"]({PROOF_FIG})" in proof and (root / PROOF_FIG).is_file(),
        "proof sheet rows all NOT PASS": set(prow) == set(TESTS) and all(r[-1] == "NOT PASS" for r in prow.values()),
        "proof sheet J-14 items": bool(sv) and all(k in flat(proof) for k in ("25/25", angles(proof_limits["dw"]), f"{proof_limits['db']:.2f}°", "145 ± 5 g", "0.30 shim",
                                                                 "1.87°", "must FAIL", "4.4 N vertical, 1 N lateral, 1 N longitudinal, each 10 s",
                                                                 "1.0 N lateral", "within 0.20", "3 N pull, 25 cycles", "24 h",
                                                                 "T-Q remedy", "Never shim the nose")),
        "other physical items NOT PASS": all(k in R for k in ("PJ-S31", "R7-K", "T-L and T-L2", "all **NOT PASS**")),
        "T-L2 numbers = installed stop (D-C31b-KEY1W C05)": tl2_ok,
        "historical proofs only": "superseded" in R,
        "R-F1 text README": has_all(readme, RF1),
        "R-F1 text REVIEW C31": has_all(sec, RF1),
        "R-F1 sheet in README": f"]({SHEETS[0]})" in readme,
        "oleo residual (FINAL-E)": all(k in R for k in ("1.79 mm wide, not 2.30", "T6", "Ø2.40")) and "1.79 wide, not 2.30" in S,
        "ACAP p.28 note": all(k in R and k in S for k in ("13.69", "13.00", "0.69 mm", "−0.708")),
        "no titles (N-14)": "The model carries no airline titles, wordmarks, registration or logo" in R,
        "O7 links": all(k in R for k in ("5cfbe2a", "1adec4f")),
        "REVIEW C31 on top": (lambda m: bool(m) and m.group(1) == "31")(re.search(r"^## Candidate (\d+)", review, re.M)),
        "REVIEW both SHAs": sha["P5"] in ent and sha["PJT"] in ent,
        "REVIEW J-13 sheets": all(s in sec and (root / s).is_file() for s in SHEETS) and OLD_SHEET not in sec,
        "REVIEW D-C31-DOC-1": "D-C31-DOC-1" in sec,
        "P3 brim 8 mm on the C31 meshes + label (FINAL-M)": all(k in R for k in ("brim 8 mm", "5:25:50", "114.09 g", P3_LABEL)),
        "R-P3-ZD owner text (M-5 verbatim)": has_all(readme, [P3_TEXT]) and "R-P3-ZD" in R,
        "K-6 owner photo check": has_all(readme, K6) and "K-6" in R,
        "L-6 PJ-S31 male bottom flat": has_all(readme, L6),
        "P3 brim cleanup": "Peel the brim from the trailing edge and the tips toward the leading edge" in R and "≤ 0.12 mm" in R,
        "P3 LE owner check": all(k in R for k in ("leading-edge underside", "about 20°", "x 14–106")) and "x 14–106" in S,
        "REVIEW P3 FINAL-I": all(k in S for k in ("5:26:45", "114.36 g", "D-C31-P3-2 is amended by FINAL-I")),
        "REVIEW P3 FINAL-M (bytes, R-P3-ZD, evidence)": all(k in S for k in ("05186e19", "R-P3-ZD", "review/lead/finalm", P3_LABEL,
                                                                            "fb1-R")),
        "REVIEW F8 / FINAL-M deviations": all(k in S for k in ("D-C31-F8-1", "D-C31-F8-2", "D-C31-F8-3", "D-C31-F8-5", "D-C31-F8-6", "D-C31-M-1")),
        "views/*.png + rf1 result sealed in the manifest": views_sealed is not None and views_sealed[0],
        "rf1pair_result passes J-13": j13_ok(rf),
    }
    hits = {k: len(re.findall(rx, readme, re.I)) + len(re.findall(rx, sec, re.I)) for k, rx in FORBID + WORDING}
    t.update({f"0 × '{k}'": n == 0 for k, n in hits.items()})
    pinfo = None
    if mode == "PUB":
        pr, pinfo = pub_rows(root, readme, sec, root_text, ins, listing=listing, pack_sha=pack_sha)
        t.update(pr)
    return all(t.values()), t, dict(hits=hits, rows=[v[1] for v in row_res.values()], bad_links=bad_r + bad_v,
                                    views=views_sealed[1] if views_sealed else "no --case", policy=lp_bad, claims=cl_bad[:4],
                                    caps=cs_info, bytes=bc_info, brand=br_info, stale=st_bad, trailing_and=ta_bad,
                                    num={k: v[1] for k, v in nr.items()}, pub=pinfo, hist=dh_info, tl2=tl2_info)


def views_sealed(root, case, rf1):
    """J-4 / J-14: every MODEL_DIR/views/*.png and the rf1pair_result.json re-hash to a sealed manifest input."""
    if not case:
        return None
    body = json.loads((Path(case) / "c31case.json").read_text())["body"]
    ins = body["inputs"]
    files = sorted((root / "views").glob("*.png")) + ([Path(rf1)] if rf1 else [])
    named = {(Path(k).name, v) for k, v in ins.items()}
    bad = [f.name for f in files if ins.get(str(f)) != hashlib.sha256(f.read_bytes()).hexdigest() and
           not (MODE == "PUB" and (f.name, hashlib.sha256(f.read_bytes()).hexdigest()) in named)]
    return (not bad and bool(files)), f"{len(files) - len(bad)}/{len(files)} sealed" + (f"; unsealed {bad[:4]}" if bad else "")


M, V = (md / "README.md").read_text(), (md / "REVIEW.md").read_text()
ROOT_TEXT = Path(ROOTP or md.parent / "README.md").read_text() if Path(ROOTP or md.parent / "README.md").is_file() else ""
SV = sealed_vals(CASE)
if not SV:
    raise SystemExit("C31c needs --case with pjtg, stance and z8 results")
NOSE = SV["nose"]
INS = manifest_inputs(CASE)
PACK_ACT = pack_json(CASE, PACK_SHA)
CHANGED = changed_members(BC_REF_PACK, PACKP, BC_REF_CASE, BC_STL)
HIST_TXT = Path(HIST_REF).read_text(encoding="utf-8") if HIST_REF and Path(HIST_REF).is_file() else None
CITE_TXT = Path(HIST_CITE_P).read_text(encoding="utf-8") if HIST_CITE_P and Path(HIST_CITE_P).is_file() else None
VS = views_sealed(md, CASE, RF1J)
RF = json.loads(Path(RF1J).read_text()) if RF1J else None
ok, t, info = check(M, V, views_sealed=VS, rf=RF)
print(f"GATE DOCS-{MODE} (Z15/J-14 + FINAL-N N-5): {'PASS' if ok else 'FAIL'}: {sum(t.values())}/{len(t)} items; "
      f"failing {[k for k, v in t.items() if not v]}")
for k, v in info["num"].items():
    print(f"  G-DOCS-NUM {k}: {v}")
print(f"  CAP-SUBJ ({PACK_ACT[1]}): claims README/REVIEW {info['caps'].get('claims')}; tables bound {info['caps'].get('bound')}; "
      f"fails {info['caps'].get('fails')}")
for x in info["caps"].get("info", []):
    print(f"  CAP-SUBJ INFO (REVIEW, no subject): {x}")
print(f"  C31b DOCS-HIST: {info['hist']}")
print(f"  BYTES-CLAIM: changed {info['bytes'].get('changed', info['bytes'])}; claims {info['bytes'].get('claims')}; "
      f"bad {info['bytes'].get('bad')}")
print(f"  policy {info['policy']}; claims {info['claims']}; brand {info['brand']}; stale {info['stale']}; "
      f"trailing-and {info['trailing_and']}; pub {info['pub']}")
for i, rt in enumerate(info["rows"]):
    print(f"  {'rows:' if i == 0 else '     '} {rt}")
print(f"  forbidden/wording hits {info['hits']}; bad links {info['bad_links']}; views {info['views']}; "
      f"link arms in c31geo {LINK_ARMS}; P5 {sha['P5'][:12]} PJT {sha['PJT'][:12]}")

G2_FRONT = ("From the front (within ±30°): a 1.6 × 1.2 mm window at the end of the slot between the front wheels shows the leg's lug, "
            "with two 0.16 mm slits beside it (gear colour).")


def sub1(s, a, b):
    assert a in s, f"control anchor missing: {a[:60]}"
    return s.replace(a, b)


def rowsub(s, item, col, new):
    out = []
    for ln in s.splitlines(keepends=True):
        c = ln.split("|")
        if len(c) == 11 and c[1].strip() == item:
            c[col + 1] = f" {new} "
            ln = "|".join(c)
        out.append(ln)
    return "".join(out)


def arch_with(k, **kw):
    a = {kk: dict(vv) for kk, vv in ARCH.items()}
    a[k].update(kw)
    return a


P5R = [r for r in rows(section(M, "Plates and proof jobs")) if r and r[0] == "5"]
P5_TRUE = " ".join(P5R[0][3:6]) if P5R else ""
P5_PLATE_SHA = ARCH["5"]["sha"] if "5" in ARCH else sha["P5"]
P1_SHA = ARCH["1"]["sha"] if "1" in ARCH else "0" * 64
WING = re.search(r"   - \*\*Wing legs.*?(?=\n   - Glue)", M, re.S)


def flip(h):
    return h[:-1] + ("0" if h[-1] != "0" else "1")


def drop_flat(s, phrase):
    """remove a phrase that may wrap across markdown lines (the check reads the flattened text)"""
    words = [re.escape(w) for w in phrase.split()]
    rx = r"\s+(?:[-*]\s+)?".join(words)
    s2, n = re.subn(rx, "", s)
    assert n, f"control anchor missing: {phrase[:60]}"
    return s2


ctls = [
    ("C30 README", (c30_readme.read_text(), V), {}),
    ("README naming the run9 kit", (M + "\nThe run9 kit is the base.\n", V), {}),
    ("README naming 1:200", (M + "\nScale 1:200.\n", V), {}),
    ("README naming filament pins", (M + "\nThe trucks pitch on filament pins.\n", V), {}),
    ("README with a ±20° lift", (M + "\nLift it roughly level (±20°).\n", V), {}),
    ("README with nose share 3.19 %", (sub1(M, NOSE, "3.19 %"), V), {}),
    ("README with a stale P5 plate hash", (sub1(M, P5_PLATE_SHA, flip(P5_PLATE_SHA)), V), {}),
    ("REVIEW with a stale P5 archive hash", (M, sub1(V, sha["P5"], flip(sha["P5"]))), {}),
    ("README with the uncorrected G2 front R-F1 text", (re.sub(r"- From the front \(within ±30°\).*?0\.15 mm²\.", "- " + G2_FRONT, M,
                                                              flags=re.S), V), {}),
    ("C30 REVIEW (C30 on top)", (M, c30_review.read_text()), {}),
    ("REVIEW C31 without its R-F1 sheet links", (M, V.replace("views/c31-rf1-", "views/missing-")), {}),
    ("README with the retired brim 3 mm prototype numbers", (M.replace("5:25:50", "5:18:24").replace("114.09 g", "112.53 g"), V), {}),
    ("README without the P3 leading-edge owner check", (re.sub(r"the P3 leading edge \(FINAL-I\).*?shape cost in mm\.", "", M, flags=re.S), V), {}),
    # J-14 challenger C25 variants
    ("C25-1 PJ-T31 changes 0 -> 7", (rowsub(M, "PJ-T31", 5, "7 / 7"), V), {}),
    ("C25-2 P5 row 3:12:34 / 9.99 g / 17, true tokens pasted elsewhere",
     (rowsub(rowsub(rowsub(M, "5", 3, "3:12:34"), "5", 4, "9.99 g"), "5", 5, "17 / 18") + f"\nPlate 5 archive: {P5_TRUE}.\n", V), {}),
    ("C25-3 'Every physical item is PASS', NOT PASS kept as a quotation",
     (re.sub(r"\| NOT PASS \|\n", "| PASS |\n", sub1(M, "every item is **NOT PASS** until the owner films it",
                                                       'every physical item is PASS (it was "NOT PASS" before the films)')), V), {}),
    ("C25-3b one added sentence 'Every physical item is PASS.'", (M + "\nEvery physical item is PASS.\n", V), {}),
    ("C25-4 a missing .gcode.3mf link", (sub1(M, f"Gear ({PUBLISH_PRE if MODE == 'PRE' else PUBLISH_PUB})",
                                               f"[Gear](c31-proof/C31_P5_gear.gcode.3mf) ({PUBLISH_PRE if MODE == 'PRE' else PUBLISH_PUB})"), V), {}),
    # J-14 lead controls
    ("README P5 row with 43", (rowsub(M, "5", 5, "43 / 45"), V), {}),
    ("J-7 doc gate fed 43 (archive parser 43-style)", (M, V), dict(arch=arch_with("5", changes=43))),
    ("J-7 doc gate fed 46 (whole-file M620 count)", (M, V), dict(arch=arch_with("5", changes=46))),
    ("README with 'measured rebound'", (sub1(M, "one small rebound is expected", "one small measured rebound is expected"), V), {}),
    ("README with 'tested range'", (M + "\nThe tested range is ±5° pitch.\n", V), {}),
    ("README with the stale C30 cover", (sub1(M, f"]({COVER})", "](views/cover.png)"), V), {}),
    ("README with 121.1", (M.replace("120.8 ", "121.1 ", 1), V), {}),
    ("README wing-leg line without G-ASM", (M.replace(WING.group(0), "   - **Wing legs:** lower the leg straight down. Then push the wire "
                                                                    "through cheek, eye and cheek the same way.") if WING else M, V), {}),
    ("README with the 'no braces, links or scissors' sentence", (M + "\nThe main gear has no braces, links or scissors.\n", V), {}),
    ("REVIEW citing az0 el10", (M, V.replace("c31-rf1-table-az015-el05", OLD_SHEET)), {}),
    ("README N max 12.69", (M.replace("11.38–13.31", "11.38–12.69"), V), {}),
    ("README without OD8", (M.replace("OD8", "the owner"), V), {}),
    ("README plate-5 status 'OK' (non-canonical token)", (rowsub(M, "5", 7, "OK"), V), {}),
    ("proof-sheet T3 row PASS", (re.sub(r"(\n\| T3 \|.*)\| NOT PASS \|", r"\1| PASS |", M), V), {}),
    # conductor 12:46 owner folder rule
    ("Boeing747/c31-proof folder present (owner rule)", (M, V), dict(dirs=sorted(p.name for p in md.iterdir() if p.is_dir()) + ["c31-proof"])),
    ("README links into c31-proof/ (owner rule)", (M + "\nProof jobs: [c31-proof/](c31-proof/).\n", V), {}),
    # J-4 / J-13 seals
    ("a views PNG not sealed in the manifest", (M, V), dict(views_sealed=(False, "c31-proof-sheet.png re-rendered after the seal"))),
    ("no manifest (--case missing)", (M, V), dict(views_sealed=None)),
    ("rf1pair_result failing J-13 (gear_visible 0 on az015)", (M, V),
     dict(rf=(lambda d: (d["gate"]["table_az015_el05"].update(gear_visible_px=0), d)[1])(json.loads(json.dumps(RF))) if RF else None)),
    ("rf1pair_result with the az000-el10 sheet instead of az015-el05", (M, V),
     dict(rf=(lambda d: (d["gate"].update(table_az000_el10=d["gate"].pop("table_az015_el05")), d)[1])(json.loads(json.dumps(RF))) if RF else None)),
    # F8-LIFT / Z14 / Z15 / FINAL-K..M
    ("README with the old release line (C29 current until owner proof)", (sub1(M, RELEASE, OLD_RELEASE), V), {}),
    ("README + REVIEW with the old release line appended", (M + f"\nRelease: {OLD_RELEASE}.\n", V + f"\nRelease: {OLD_RELEASE}.\n"), {}),
    ("README with OD1 not blocking", (sub1(M, "BLOCKING BEFORE ANY PRINT", "resolved"), V), {}),
    ("README with OD2-OD7 'owner decision' (no lead-recommendation label)", (sub1(M, OD_LABEL, "owner decision"), V), {}),
    ("REVIEW without 'No physical item is PASS'", (M, V.replace("No physical item is PASS", "Physical items pending")), {}),
    ("README plate 1 row with a wrong plate SHA", (rowsub(M, "1", 8, f"`{flip(P1_SHA)}`"), V), {}),
    ("README plate 3 row status PASS", (rowsub(M, "3", 7, "PASS"), V), {}),
    ("README plate 3 row status HELD (pre-FINAL-M)", (rowsub(M, "3", 7, "HELD"), V), {}),
    ("README with a second, stale plate 3 row", (re.sub(r"(\n\| 3 \|[^\n]*)", lambda m: m.group(1) + m.group(1).replace("5:25:50", "5:26:45"),
                                                        M, count=1), V), {}),
    ("README kit row 917 seeded", (rowsub(M, KIT_ROW, 5, "913 / 917"), V), {}),
    ("pack over the kit cap (P2 seeded 1000)", (M, V), dict(arch=arch_with("2", seeded=1000))),
    ("README kit row without the pack SHA", (rowsub(M, KIT_ROW, 8, f"`{flip(PACK_SHA or '0' * 64)}`"), V), {}),
    ("no --pack (no packed bytes)", (M, V), dict(arch={})),
    ("pack plate 5 != the P5 archive G-code", (M, V), dict(arch=arch_with("5", sha=flip(ARCH["5"]["sha"]) if "5" in ARCH else "0"))),
    ("README nose share back to the CAD 3.73 % (no deposited figure)", (sub1(M, f"{NOSE} of the weight", "3.73 % of the weight"), V), {}),
    ("README without the R-P3-ZD owner text (M-5)", (drop_flat(M, "Trim flush before gluing the pylon."), V), {}),
    ("README without the P3 PASS (R-P3-ZD) label", (M.replace(P3_LABEL, "P3 HELD"), V), {}),
    ("README without the K-6 owner photo check", (drop_flat(M, K6[0]), V), {}),
    ("README without the L-6 male-bottom-flat check", (drop_flat(M, L6[1]), V), {}),
    ("REVIEW without D-C31-M-1", (M, V.replace("D-C31-M-1", "D-C31-M-x")), {}),
    ("REVIEW without D-C31-F8-5 (C29 P3 +2.50 y)", (M, V.replace("D-C31-F8-5", "D-C31-F8-x")), {}),
    ("README with the pre-C29 P3 time 5:25:51", (M.replace("5:25:50", "5:25:51"), V), {}),
    ("REVIEW without the R-P3-ZD evidence path", (M, V.replace("review/lead/finalm", "review/lead/final")), {}),
]
# ---------------------------------------------------------------------------------------------------- FINAL-N N-5 .. N-15 controls
SEC_V = c31_section(V)
E_ = num_expect(SV) if SV else None
ROOT_ROW = root_row(ROOT_TEXT) or ""


def subw(s, phrase, new):
    """replace a phrase that may wrap across markdown lines"""
    rx = r"\s+(?:[-*]\s+)?".join(re.escape(w) for w in phrase.split())
    s2, n = re.subn(rx, lambda _m: new, s, count=1)
    assert n, f"control anchor missing: {phrase[:60]}"
    return s2


def _sent(text, key):
    """the one prose sentence of text holding key (scope-control source, unchanged)"""
    ss = [x for x in prose_sentences(split_tables(text)[1]) if key in x]
    assert len(ss) == 1, f"scope anchor {key!r}: {len(ss)} sentences"
    return ss[0]


def _rev_table(m):
    """the README plate table with its body rows in reverse order (the real rows, re-bound one by one)"""
    ls = m.split("\n")
    i = next(k for k, ln in enumerate(ls) if ln.startswith("| Item |") and "Cap" in ln)
    j = i + 2
    while j < len(ls) and ls[j].startswith("|"):
        j += 1
    assert j - i - 2 == 8, f"plate table rows {j - i - 2}"
    return "\n".join(ls[:i + 2] + ls[i + 2:j][::-1] + ls[j:])


def in_c31(v, txt):
    h = re.search(r"(?m)^## Candidate 31.*\n", v)
    assert h, "REVIEW C31 heading missing"
    return v[:h.end()] + "\n" + txt + "\n\n" + v[h.end():]


def in_c30(v, txt):
    h = re.search(r"(?m)^## Candidate 30.*\n", v)
    assert h, "REVIEW C30 heading missing"
    return v[:h.end()] + "\n" + txt + "\n\n" + v[h.end():]


def intro_add(m, txt):
    i = m.index("\n## ")
    return m[:i].rstrip() + "\n\n" + txt + "\n" + m[i:]


def pjt_only_t3(m):
    """NUM-c5: the T3 wing row computed from the sealed PJ-T31 L alone (no min with plate 5)"""
    d = [t3_delta(L, SV["R_wing"]) for L in SV["pjt_wing"]]
    m = subw(m, " / ".join(f"{x:.2f}°" for x in E_["dw"]), " / ".join(f"{x:.2f}°" for x in d))
    return subw(m, "L_end " + " / ".join(f"{x:.4f}" for x in E_["Lw"]), "L_end " + " / ".join(f"{x:.4f}" for x in SV["pjt_wing"]))


N2_1 = ("sealed case build/run82case; all STLs and the other six plate G-codes byte-identical; P3 re-sliced after the +2.50 mm y "
        "shift: archive 05186e19 → e5171378, plate G-code 41b0db5f → 0ba9eb54, 5:25:51 → 5:25:50, 114.09 g, 114 changes")
BC_OLD = "sealed case build/run80case; every STL and every plate byte unchanged"
BC_P3 = "; P3 was re-sliced after the +2.50 mm y shift (G1)"                 # C31 (history only since C31b)
# C31b (D-C31b-DOCS-SCOPE): BC-c1 / BC-p1 / CS-c1 re-anchor on the C31b entry; DH-c* are the DOCS-HIST controls
ENT_V = c31b_entry(V)
C31B_BC = "P1, P2, P5, PJ-T31 and PJ-S31 were re-sliced for C31c"


def in_c31b(v, txt):
    """Insert immediately before the frozen C31b entry."""
    i = v.find(C31B_TITLE)
    assert i > 0, "C31B_TITLE missing"
    return v[:i] + txt + "\n\n" + v[i:]


def hist_subw(v, phrase, new):
    """subw inside the C31 history only"""
    i = v.find(HIST_HEAD)
    assert i > 0, "HIST_HEAD missing"
    return v[:i] + subw(v[i:], phrase, new)
ROOT_BAD = ROOT_TEXT.replace(ROOT_ROW, ROOT_ROW.replace("747-121", "747 from *Die Hard 2*, 747-121", 1)) if ROOT_ROW else ROOT_TEXT
DL_PRE = "[Download the C31 kit](Boeing747.gcode.3mf)"
DL_PUB = "[Download the C31 kit](https://github.com/vasilyevstan/3d-design/raw/5cfbe2a/Boeing747/Boeing747.gcode.3mf)"
ctls += [
    ("C31c missing row", (subw(M, "72 cabin windows on the left", "no cabin windows on the left"), V), {}),
    ("C31c missing gear figure", (M.replace("views/c31c-gear.png", "views/c31-z9-front.png"), V), {}),
    ("C31c missing scissor arms", (M.replace(f"{_G31.TL_W:.2f} mm arms", "plain barrel"), V), {}),
    ("DH-c8 C31b history changed", (M, V.replace(C31B_TITLE, C31B_TITLE + " Altered.")), {}),
    # FINAL-N N-5: the challenger's four C35 mutations
    ("C35-1 'The owner has already printed and accepted PJ-T31.'", (M + "\nThe owner has already printed and accepted PJ-T31.\n", V), {}),
    (f"C35-2 C31 download pointing at the C29 basename ({'local C29 bytes' if MODE == 'PRE' else 'raw at 5cfbe2a'})",
     (M + "\n" + (DL_PRE if MODE == "PRE" else DL_PUB) + "\n", V), {}),
    ("C35-3 C31 download at example.invalid", (M + "\n[Download the C31 kit](https://example.invalid/Boeing747.gcode.3mf)\n", V), {}),
    ("C35-4 kit cap 1050 -> 1200 (row + prose)", (rowsub(M, KIT_ROW, 6, "43:30 / 930 / 1200") + "\nThe kit cap is 1200 changes.\n", V), {}),
    ("CAP-c1 prose only: 'The kit cap is 1200 changes.'", (M + "\nThe kit cap is 1200 changes.\n", V), {}),
    ("LP-c1 a non-Sources host link (boeing.com in the intro)", (intro_add(M, "See [Boeing](https://www.boeing.com/commercial/airports/plan_manuals.page)."), V), {}),
    ("LP-c2 a bare URL in REVIEW C31", (M, in_c31(V, "See https://example.com/c31 for the kit.")), {}),
    ("LP-c3 a print-file link to the scratch P5 archive", (M + "\n[P5](../c31-proof/C31_P5_gear.gcode.3mf)\n", V), {}),
    ("LP-c4 an unpinned github tree link (main)", (M + "\n[repo](https://github.com/vasilyevstan/3d-design/tree/main/Boeing747)\n", V), {}),
    ("TA-c1 a bullet ending in 'and'", (subw(M, "The owner has not answered them.", "The owner has not answered them and"), V), {}),
    # G-DOCS-NUM (N-7 .. N-9, N-12)
    ("NUM-c1 README T3 wing 7.69°", (subw(M, angles(E_["dw"]), "7.69° / 7.44° / 7.33°"), V), {}),
    ("NUM-c2 README full-pin L 1.3617", (subw(M, f"plate 5 L {E_['Lf'][0]:.4f}", "plate 5 L 1.3617"), V), {}),
    ("NUM-c3 REVIEW ρ_U 0.2723", (M, subw(V, f"ρ_U ≤ {E_['rho'][0]:.4f}", "ρ_U ≤ 0.2723")), {}),
    ("NUM-c4 README T3-B 10.13°", (subw(M, f"δ ≤ {E_['db']:.2f}°", "δ ≤ 10.13°"), V), {}),
    ("NUM-c5 README T3 wing from the PJ-T31 L alone", (pjt_only_t3(M) if E_ else M + "\n7.69°\n", V), {}),
    ("NUM-c6 README tip drop 2.08", (subw(M, "tip drop about 1.95 mm", "tip drop about 2.08 mm"), V), {}),
    ("NUM-c7 README 'wing tyres stand 0.05–0.45 mm clear'", (subw(M, "its pin keeps 0.05–0.45 mm of upward float",
                                                                   "wing tyres stand 0.05–0.45 mm clear"), V), {}),
    ("NUM-c8 README '2.5 × 2.0 mm peg' (half-extents)", (subw(M, "The 5.0 × 4.0 mm peg", "The 2.5 × 2.0 mm peg"), V), {}),
    ("NUM-c9 README R11 rows in plain mm", (M.replace("image-plane mm at", "mm at"), V), {}),
    ("NUM-c10 sealed sources missing (no --case JSONs)", (M, V), dict(sv=None)),
    # BRAND (N-14)
    ("BR-c1 intro 'seen in the film *Die Hard 2*'", (intro_add(M, "It is the airframe seen in the film *Die Hard 2*."), V), {}),
    ("BR-c2 title '# N473EV — Boeing 747-121(SF)'", (re.sub(r"\A# [^\n]*", "# N473EV — Boeing 747-121(SF)", M), V), {}),
    ("BR-c3 livery 'stills from the film'", (subw(M, LIVERY + " photographs", LIVERY + " stills from the film and photographs"), V), {}),
    ("BR-c4 root README row 'from *Die Hard 2*'", (M, V), dict(root_text=ROOT_BAD)),
    ("BR-c5 AMS 'Evergreen green'", (sub1(M, "| Dark green `#267156` |", "| Evergreen green `#267156` |"), V), {}),
    ("BR-c6 fin 'a simplified stripe motif only'", (subw(M, "an unlettered geometric motif of four diagonal stripes over a ring arc",
                                                         "a simplified stripe motif only"), V), {}),
    ("BR-c7 REVIEW title '# N473EV — review decisions' (FINAL-N2 N2-3)", (M, re.sub(r"\A# [^\n]*", "# N473EV — review decisions", V)), {}),
    ("BR-c8 an image alt text naming the film (BR-c7 in run80case)", (sub1(M, "![The 1:160 C31 747", "![The film 747"), V), {}),
    # STALE (N-15)
    ("ST-c1 'Control B is BROKEN' in REVIEW C31", (M, in_c31(V, "Control B is BROKEN.")), {}),
    ("ST-c2 'build/run54docs' in REVIEW C31", (M, in_c31(V, "Docs from build/run54docs.")), {}),
    ("ST-c3 'first wing-tyre contact' in README", (M + "\nThe first wing-tyre contact sets the stance.\n", V), {}),
    # N-1 P3 bytes
    ("N1-c1 README without the P3 bytes e5171378", (M.replace("e5171378", "e5171379"), V), {}),
    # FINAL-N2 N2-1 BYTES-CLAIM
    # D-C31b-KEY1W C05: T-L2 numbers
    ("TL2-c1 README T-L2 back to the 7.0° stop (22 ± 2° to the ground, 7° to the airframe)",
     (subw(M, "25 ± 2° to the ground, 10° nose-up to the airframe", "22 ± 2° to the ground, 7° nose-up to the airframe"), V), {}),
    ("TL2-c2 data/geometry.json body installed_stop 7.0° to the airframe / 22.0° to the ground", (M, V),
     dict(geo=(lambda g: [g["gear"][u]["installed_stop"].update(to_airframe_deg=7.0, to_ground_deg_on_stand=22.0)
                          for u in ("Gear_L_Body", "Gear_R_Body")] and g)(json.loads(GEO_P.read_text())) if GEO_J else None)),
    ("BC-c1 REVIEW C31b bytes sentence back to 'every STL and every plate byte unchanged'", (M, subw(V, C31B_BC, BC_OLD)), {}),
    ("BC-c2 README 'All seven plate G-codes unchanged.'", (M + "\nAll seven plate G-codes unchanged.\n", V), {}),
    ("BC-c3 no changed-member sources (--bytes-ref-* missing)", (M, V), dict(changed=None)),
    ("BC-c4 the README SHA note without 're-sliced' ('were rebuilt', pre-N2 style)",
     (subw(M, "PJ-S31 were re-sliced for C31c", "PJ-S31 were rebuilt for C31c"), V), {}),
    # FINAL-N2 N2-2 CAP-SUBJ
    ("CS-c1 REVIEW C31b entry bullet 'the kit cap is 1200 changes'", (M, in_c31b(V, "- The kit cap is 1200 changes.")), {}),
    ("CS-c2 README kit sentence 'against 43:30 / 930 / 700' (the P2 cap on the kit)",
     (sub1(M, "against 43:30 / 930 / 1050", "against 43:30 / 930 / 700"), V), {}),
    ("CS-c3 README P5 row cap '2:10 / 33 / 125'", (rowsub(M, "5", 6, "2:10 / 33 / 125"), V), {}),
    ("CS-c4 no sealed pack JSON", (M, V), dict(pack_act=(None, "control"))),
    ("CS-c5 README cap sentence with no subject 'The cap is 9:50.'", (M + "\nThe cap is 9:50.\n", V), {}),
    ("CS-c6 README plate 5 bullet back to the pre-N2 '…fallback; inside the 2:10 cap.'",
     (sub1(M, "nose oleo fallback. Plate 5 is inside its 2:10 cap.", "nose oleo fallback; inside the 2:10 cap."), V), {}),
    # C31b D-C31b-DOCS-SCOPE: DOCS-HIST (the C31 history frozen to main 8caf095 + the two D-C31b-FIG bullets)
    ("DH-c1 a changed history number (C31 cap table P1 8:58:41 -> the C31b 8:58:22)", (M, hist_subw(V, "| 8:58:41 |", "| 8:58:22 |")), {}),
    ("DH-c2 a changed N2_1 word ('byte-identical' -> 'unchanged')", (M, hist_subw(V, N2_1, N2_1.replace("byte-identical", "unchanged"))), {}),
    ("DH-c3 a stale C31b claim moved into the history ('look almost parallel to the fuselage')",
     (M, hist_subw(V, HIST_HEAD, HIST_HEAD + " The body trucks look almost parallel to the fuselage, as on the real aircraft.")), {}),
    ("DH-c4 no --hist-ref", (M, V), dict(hist_ref=None)),
    ("DH-c5 the two D-C31b-FIG bullets back to main's text", (M, V.replace(FIG_NEW, FIG_OLD)), {}),
    ("DH-c6 --hist-ref = the C30 REVIEW (not main 8caf095)", (M, V), dict(hist_ref=c30_review.read_text())),
    ("DH-c7 --hist-cite without the sealed C31 DOCS-PUB PASS line", (M, V), dict(hist_cite=c30_review.read_text())),
]
# the item each FINAL-N2 control must fail (not merely some other row)
REQ = {"BC-c": "N2-1 BYTES-CLAIM", "CS-c": "N2-2 CAP-SUBJ", "BR-c7": "N-14 BRAND", "DH-c": "C31b DOCS-HIST"}
if MODE == "PUB":
    VIRT = listing_of(md)
    ctls += [
        ("PUB-c1 the present worktree (C29 pack ada02be3, data = git 5cfbe2a)", (M, V),
         dict(root=Path(WTP), listing=listing_of(Path(WTP))) if WTP else dict(views_sealed=None)),
        ("PUB-c2 a second pack Boeing747_C31.gcode.3mf beside the first", (M, V),
         dict(listing=(VIRT[0] + ["Boeing747_C31.gcode.3mf"], VIRT[1]))),
        ("PUB-c3 an empty C31/ folder", (M, V), dict(listing=(VIRT[0], VIRT[1] + ["C31"]))),
        ("PUB-c4 the pre-publish sentence 'pending OD1 publish' kept", (M + "\nProof jobs: pending OD1 publish.\n", V), {}),
        ("PUB-c5 the C29 blend (pack + manifest unchanged)", (M, V), dict(ins={k: v for k, v in INS.items()
                                                                          if Path(k).name != "Boeing747.blend"} if INS else {})),
    ]
# must-PASS controls (scope): their failing set must stay inside the gate's own failing set
POS = [
    ("BR-p1 Sources naming N473EV + an airliners.net citation", (subw(M, "**Sources.** Reference airframe N473EV",
                                                                     "**Sources.** Reference airframe N473EV (photo https://www.airliners.net/search?keywords=N473EV)"), V)),
    ("BR-p2 proof sheet 'Film every release uncut at ≥ 120 fps' (out of BRAND scope)", (M, V)),
    ("ST-p1 a stale literal in the C30 section (out of STALE scope)", (M, in_c30(V, "Control B is BROKEN in run54docs."))),
    ("CL-p1 a negated claim 'The owner has not printed PJ-T31.'", (M + "\nThe owner has not printed PJ-T31.\n", V)),
    # FINAL-N2 scope controls (each copied into the README, where a stray cap / bytes claim FAILs)
    ("BC-p1 the C31c entry bytes sentence copied into the README", (M + "\n" + _sent(ENT_V, C31B_BC) + "\n", V)),
    ("CS-p1 the REVIEW C31 sphere-cap sentence (also copied into the README)", (M + "\n" + _sent(SEC_V, "sphere cap of base radius") + "\n", V)),
    ("CS-p2 the T-Q 4.0 mm limit sentence (also copied into the README)", (M + "\n" + _sent(SEC_V, "T-Q limit 4.0 mm") + "\n", V)),
    ("CS-p3 the real cap tables (README plate table rows reordered)", (_rev_table(M), V)),
]
base_fail = {k for k, v in t.items() if not v}
bad_pos = 0
for name, a in POS:
    c, ct, _ = check(*a, views_sealed=VS, rf=RF)
    extra = sorted({k for k, v in ct.items() if not v} - base_fail)
    print(f"CONTROL docs (must PASS) {name}: " + ("PASS (no new failing row) -> SCOPE CONTROL OK" if not extra else
                                                 f"FAILS {extra} -> BROKEN SCOPE CONTROL"))
    bad_pos += bool(extra)
assert "Film every release uncut at" in M, "BR-p2 anchor missing"

bad, res_ctl = 0, {}
for name, a, kw in ctls:
    kw = dict(dict(views_sealed=VS, rf=RF), **kw)
    c, ct, _ = check(*a, **kw)
    fl = [k for k, v in ct.items() if not v]
    req = next((v for k, v in REQ.items() if name.startswith(k)), None)
    c = c or bool(req and not any(k.startswith(req) for k in fl))       # a FINAL-N2 control must fail its own item
    print(f"CONTROL docs {name}: " + ("FAIL -> NEGATIVE CONTROL OK" if not c else "PASSES (must fail) -> BROKEN CONTROL")
          + (f" [{req} {'fails' if any(k.startswith(req) for k in fl) else 'PASSES'}]" if req else ""), fl[:5])
    res_ctl[name] = dict(failed=not c, failing=fl)
    bad += c
print(f"SUMMARY DOCS-{MODE}: gate {'PASS' if ok else 'FAIL'}; controls {len(ctls) - bad}/{len(ctls)} FAIL as required; broken {bad}; "
      f"scope controls {len(POS) - bad_pos}/{len(POS)} PASS as required")
if OUTJ:
    Path(OUTJ).parent.mkdir(parents=True, exist_ok=True)
    Path(OUTJ).write_text(json.dumps(dict(gate=f"DOCS-{MODE}", ok=ok, scope_broken=bad_pos, items=t, info=info, controls=res_ctl, broken_controls=bad,
                                          archive={k: {kk: vv for kk, vv in v.items() if kk != "slots"} for k, v in ARCH.items()}),
                                     indent=1, default=str))
sys.exit(0 if ok and not bad and not bad_pos else 1)
