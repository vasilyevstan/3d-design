"""N12 publish step 0 (stand-env python): re-hash every input of the N12 display blend and check it against an independent record.
Writes OUT/data/n12-input-shas.json (path, sha256, expected, record) and exits 1 on any mismatch or unrecorded input. Generic over the kit
(final_run_n12.sh: inputs.json kit / kit_stl_dir / kit_handoff, kit_mode 'kit' or 'printset'):
  kit       the handoff's 'kit <3mf> sha256 <64>'; every '<plate> sliced: <3mf> sha256 <64> (plate_N.gcode <prefix>)' sub-kit re-hashed, its
            named plate gcode = the prefix and found among the kit plates; every kit plate gcode = <stl-dir>/parts.tsv.
  printset  the N12 pre-kit print set (mk_printset_n12.py): its SHA256SUMS = the handoff's 'printset ... sha256 <64>'; every parts.tsv row
            traced to its source: 'kit-b18 stl-b18 byte copy' rows = n11/air/a3/stl-b18/SHA256SUMS and their plate gcode = the kit-b18 kit
            plate; 'extracted from <3mf> plate_N' rows: the 3mf = the handoff's full sha, its plate_N.gcode = parts.tsv and the handoff
            prefix; the 6 kit-b18 airframe rows of the handoff = n11/air/a3/kit-b18-handoff.txt verbatim (and that handoff's own sha).
Both: <stl-dir>/SHA256SUMS re-checked (every file) and = parts.tsv; every handoff body-frame row (full sha256); the N10 f139c fore and every
unchanged N10 airframe part (body-frame references); the stand (inputs.json b10s2_dir: <stand>/gates-sock.json sha block); the gear e1
body references (e1/prod/assembly-ready.ok sha16); the hang handoff (hang.json, hung-bogies-body.npz = handoff/READY.txt); every KIT ROW
(kit-rows.json) and its print part; the N11 references for the boards (step0 N11 blend copy and the git N11 publish records)."""
import hashlib, json, re, sys, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IN = json.loads((HERE / "inputs.json").read_text())
RR = Path(IN["R"])
R10 = RR / "n10"
OUT = HERE.parents[3]


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def zsha(p, member):
    with zipfile.ZipFile(p) as z:
        return hashlib.sha256(z.read(member)).hexdigest()


def plates(p):
    with zipfile.ZipFile(p) as z:
        return {int(re.search(r"(\d+)", n).group(1)): hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()
                if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}


rows, bad = [], []


def check(role, path, got, expected, record):
    ok = expected is not None and got.startswith(expected)
    rows.append(dict(role=role, path=str(path), sha256=got, expected=expected, record=record, ok=ok))
    if not ok:
        bad.append(rows[-1])


def f(role, path, expected, record):
    check(role, path, sha(path), expected, record)


def info(role, path, record="computed (no prior full-sha record)"):
    rows.append(dict(role=role, path=str(path), sha256=sha(path), expected=None, record=record, ok=True))


def res(p):
    return next((b / p for b in (RR, RR / "n11/air") if (b / p).exists()), RR / p)


# --- N10 b15G list (P1F fore bodies) and the N10 owner/final airframe parts (body-frame references)
B15G = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in (R10 / "air/a3/SHA256SUMS-b15G").read_text().splitlines()))
for i in (1, 2, 3):
    p = R10 / ("air/a2/b15/f139c/fore-body-%d.stl" % i)
    f("P1F fore-body-%d.stl (f139c body-frame reference)" % i, p, B15G["a2/b15/f139c/fore-body-%d.stl" % i], "n10/air/a3/SHA256SUMS-b15G")
OWN = {o["source_file"]: o["source_sha256"] for o in json.loads((R10 / "gear/owner/final/objects-manifest.json").read_text())["objects"]
       if o["type"] == "MESH" and o.get("source_file", "").endswith(".stl")}
MAN = json.loads((RR / IN["manifest_b14pre"]).read_text())
SWAP = {m["name"]: m for m in json.loads((RR / IN["swap_json"]).read_text())["meshes"]}
HO = json.loads((HERE / "handoff.json").read_text())
KT, HOR, SD, MODE = IN["kit_tag"], IN["kit_handoff"], IN["kit_stl_dir"], IN["kit_mode"]
for p in MAN["parts"]:
    if p["group"] != "airframe" or p["name"].startswith(("fore-", "aft-")) or p["name"] in SWAP:
        continue
    q = Path(p["path"])
    f("N10 airframe part %s (body-frame reference, unchanged)" % p["name"], q, OWN.get(str(q)), "n10/gear/owner/final/objects-manifest.json")
# --- handoff: every body-frame row, full sha256; the N10 meshes they replace
for h in HO["rows"]:
    f("%s handoff body-frame %s (%s)" % (KT, Path(h["rel"]).name, h["label"]), Path(h["path"]), h["sha256"], HOR)
for n, m in SWAP.items():
    assert m["new_sha256"] in {h["sha256"] for h in HO["rows"]}, n
    f("N10 mesh %s replaced by the %s handoff row (old)" % (n, KT), RR / m["old_stl"], m["old_sha256"], m["old_record"])
KIT = RR / IN["kit"]
TXT = (RR / HOR).read_text()
SDP = RR / SD
PT = [l.split("\t") for l in (SDP / "parts.tsv").read_text().splitlines()[1:] if l.strip()]
SUBS = {m.group(1): dict(path=res(m.group(2)), sha=m.group(3), plate=int(m.group(4)), prefix=m.group(5)) for m in re.finditer(
    r"(\S+) sliced: (\S+\.3mf) sha256 ([0-9a-f]{64}) \(plate_(\d+)\.gcode ([0-9a-f]{8,})", TXT)}
for name, s in sorted(SUBS.items()):
    f("%s sub-kit %s" % (name, s["path"].relative_to(RR)), s["path"], s["sha"], HOR)
    check("%s sub-kit %s Metadata/plate_%d.gcode = handoff prefix" % (name, s["path"].name, s["plate"]), s["path"],
          zsha(s["path"], "Metadata/plate_%d.gcode" % s["plate"]), s["prefix"], HOR)
if MODE == "kit":
    f("%s.gcode.3mf" % KT, KIT, HO["kit_sha256"], HOR)
    KPL = plates(KIT)
    for name, s in sorted(SUBS.items()):
        h = zsha(s["path"], "Metadata/plate_%d.gcode" % s["plate"])
        kn = [k for k, v in KPL.items() if v == h]
        check("%s Metadata/plate_%s.gcode = %s sub-kit %s plate_%d" % (KT, kn[0] if kn else "?", name, s["path"].relative_to(RR), s["plate"]), KIT,
              KPL[kn[0]] if kn else "-", h if kn else None, "%s (%s plate_%d)" % (HOR, s["path"].relative_to(RR), s["plate"]))
    PLATES = {}
    for r in PT:
        PLATES.setdefault(int(r[2]), (r[1], r[4]))
    assert sorted(PLATES) == sorted(KPL), (sorted(PLATES), sorted(KPL))
    for no, (pl, h) in sorted(PLATES.items()):
        check("%s Metadata/plate_%d.gcode (%s)" % (KT, no, pl), KIT, KPL[no], h, "%s/parts.tsv" % SD)
else:
    f("print set %s SHA256SUMS" % KT, KIT, HO["kit_sha256"], HOR)
    B18 = RR / IN["kitb18_stl_dir"]
    B18S = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in (B18 / "SHA256SUMS").read_text().splitlines() if ln.strip()))
    B18H = RR / IN["kitb18_handoff"]
    hb = re.search(r"kit-b18 source: (\S+) sha256 ([0-9a-f]{64})", TXT)
    assert hb and hb.group(1) == IN["kitb18_handoff"], hb
    f("kit-b18 handoff (source of the print set's airframe rows)", B18H, hb.group(2), HOR)
    B18T = B18H.read_text()
    kb = re.search(r"kit (\S+\.gcode\.3mf) sha256 ([0-9a-f]{64})", B18T)
    f("kit-b18.gcode.3mf", RR / kb.group(1), kb.group(2), IN["kitb18_handoff"])
    B18PL = plates(RR / kb.group(1))
    b18rows = set(re.findall(r"^[0-9a-f]{64}  \S+\.stl  .+$", B18T, re.M))
    for ln in re.findall(r"^[0-9a-f]{64}  \S+\.stl  .+$", TXT, re.M):
        if "stand" in ln.split("  ")[2]:
            continue
        check("print-set handoff row = kit-b18 handoff row verbatim: %s" % ln.split("  ")[2][:40], B18H, ln.split("  ")[0],
              ln.split("  ")[0] if ln in b18rows else None, IN["kitb18_handoff"])
    for r in PT:
        fn, pl, no, slot, gsha, fsha, src = r
        m = re.match(r"kit-b18 stl-b18 byte copy \((\S+)\)", src)
        if m:
            check("print set %s (%s) = kit-b18 %s byte copy" % (fn, pl, m.group(1)), SDP / fn, sha(SDP / fn), B18S.get(fn), IN["kitb18_stl_dir"] + "/SHA256SUMS")
            check("print set %s plate gcode = kit-b18 Metadata/plate_%s.gcode" % (fn, no), RR / kb.group(1), B18PL.get(int(no), "-"), gsha,
                  "%s/parts.tsv" % SD)
            continue
        m = re.match(r"extracted from (\S+\.3mf) plate_(\d+)", src)
        assert m, ("parts.tsv row without a traceable source", r)
        s = next((s for s in SUBS.values() if s["path"] == res(m.group(1)) and s["plate"] == int(m.group(2))), None)
        check("print set %s (%s) plate gcode = %s plate_%s (handoff sub-kit)" % (fn, pl, m.group(1), m.group(2)), res(m.group(1)),
              zsha(res(m.group(1)), "Metadata/plate_%s.gcode" % m.group(2)), gsha if s and s["sha"] == sha(res(m.group(1))) else None, HOR)
SUMS = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in (SDP / "SHA256SUMS").read_text().splitlines() if ln.strip()))
for fn, h in sorted(SUMS.items()):
    f("%s %s (print frame)" % (Path(SD).name, fn), SDP / fn, h, "%s/SHA256SUMS" % SD)
TSV = {r[0]: r[5] for r in PT}
for fn, h in sorted(TSV.items()):
    assert SUMS.get(fn) == h, ("parts.tsv sha != SHA256SUMS", fn)
# --- kit rows (kit_rows.py): every blend object's source = its kit print part registered into the body frame
KRJ = json.loads((HERE / "kit-rows.json").read_text())
assert KRJ["verdict"] == "PASS" and KRJ["kit_sha256"] == HO["kit_sha256"], (KRJ["verdict"], KRJ["kit_sha256"])
for r in KRJ["rows"]:
    f("kit row %s [%s] = %s %s registered into the body frame of %s (%s)" % (", ".join(r["parts"]), ",".join(sorted(set(r["scenes"]))), Path(SD).name,
      Path(r["print"]).name, r["body_ref"], r["deviation"]["class"]), RR / r["registered"], r["registered_sha256"],
      "kit-rows.json (kit_rows.py: rigid copy det +1 of the kit print part, residual %.1e mm)" % r["rigid_copy"]["max_residual_mm"])
    check("kit row print part %s = %s/SHA256SUMS" % (Path(r["print"]).name, SD), RR / r["print"], sha(RR / r["print"]), SUMS.get(Path(r["print"]).name),
          "%s/SHA256SUMS" % SD)
# --- stand (the stand builder's gates-sock.json sha block)
S = RR / IN["b10s2_dir"]
GS = next(p for p in (S / "gates-sock.json", S / "gates/gates-sock.json") if p.exists())
GSH = json.loads(GS.read_text())["sha"]
GSR = str(GS.relative_to(RR)) + " sha"
f("stand %s stand-body.stl" % S.name, S / "stand-body.stl", GSH["stand_body_stl"], GSR)
f("stand %s stand-print.stl" % S.name, S / "stand-print.stl", GSH["stand_print_stl"], GSR)
f("stand %s sliced.3mf" % S.name, S / "sliced.3mf", GSH["sliced_3mf"], GSR)
check("stand %s sliced.3mf plate_1.gcode" % S.name, S / "sliced.3mf", zsha(S / "sliced.3mf", "Metadata/plate_1.gcode"), GSH["plate1_gcode"], GSR)
info("stand %s stand-world.stl (stand-body = its rigid copy, check_stand.py)" % S.name, S / "stand-world.stl")
for k, p in IN["stand_gates"].items():
    info("stand world gate log %s (S-AXIS pitch source)" % k, RR / p)
# --- gear e1 (body-frame references) and the hang handoff
GR = RR / IN["gear_round"]
AR = (GR / "assembly-ready.ok").read_text()
for p in sorted((RR / IN["gear_dir"]).glob("*.stl")):
    m = re.search(re.escape("body/" + p.name) + r"\s+sha256 ([0-9a-f]{16})", AR)
    f("gear e1 %s" % p.name, p, m.group(1) if m else None, "%s/assembly-ready.ok (sha16)" % IN["gear_round"])
if "G1A" in SUBS:
    assert SUBS["G1A"]["path"] == GR / "sliced.3mf"
else:
    info("gear e1 sliced.3mf", GR / "sliced.3mf")
RD = (RR / "n12/gear/handoff/READY.txt").read_text()
for k in ("hang_json", "hang_npz", "plates_json"):
    p = RR / IN[k]
    m = re.search(re.escape(p.name) + r"\s+sha256 ([0-9a-f]{64})", RD)
    if m:
        f("gear handoff %s" % p.name, p, m.group(1), "n12/gear/handoff/READY.txt")
    else:
        info("gear handoff %s" % p.name, p)
# --- references for the boards and cameras
N11S = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in Path(IN["n11_publish_sums"]).read_text().splitlines() if ln.strip()))
f("N11 published blend (step0 copy for the N11 renders and controls)", RR / IN["n11_blend"], N11S["AirbusA380.blend"], IN["n11_publish_sums"])
for k, rp in (("n11_kitrows_json", "scripts/n11/gear/publish/kit-rows.json"), ("n11_objects_manifest", "scripts/n11/gear/publish/objects-manifest.json"),
              ("n11_pose", "scripts/n11/gear/publish/pose.json"), ("n11_stand_heights", "scripts/n11/gear/publish/stand-heights-n11.json")):
    f("N11 publish record %s" % rp, Path(IN[k]), N11S[rp], IN["n11_publish_sums"])
f("N11 publish record scripts/n11/gear/publish/stand-heights-n10.json (copy next to render_views.py: N10 s2c M world z, gear camera lift)",
  HERE / "stand-heights-n10.json", N11S["scripts/n11/gear/publish/stand-heights-n10.json"], IN["n11_publish_sums"])
info("owner b14 cameras", RR / IN["cams_b14"])
(OUT / "data").mkdir(exist_ok=True)
(OUT / IN["input_shas"]).write_text(json.dumps(dict(n=len(rows), bad=len(bad), rows=rows), indent=1))
for r in rows:
    print(("OK  " if r["ok"] else "BAD ") + r["sha256"][:16] + "  " + r["role"])
print("INPUT SHA CHECK", len(rows), "inputs,", len(bad), "bad ->", "PASS" if not bad else "FAIL")
sys.exit(0 if not bad else 1)
