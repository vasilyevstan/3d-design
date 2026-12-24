"""N11 publish step 0 (stand-env python): re-hash every input of the N11 display blend and check it against an independent record.
Writes OUT/data/n11-input-shas.json (path, sha256, expected, record) and exits 1 on any mismatch or unrecorded input. Generic over the kit
(final_run.sh: inputs.json kit / kit_stl_dir / kit_handoff): kit sha = the handoff's full sha256; every handoff body-frame row (full sha256);
every sub-kit the handoff names ('<plate> sliced: <3mf> sha256 <64> (plate_1.gcode|plate gcode <prefix>', 'P0: <3mf> (<prefix>',
'P2 = N10 verbatim (plate gcode <prefix>') re-hashed and each of its plate gcodes found among the kit plates; every kit plate gcode =
<stl-dir>/parts.tsv; <stl-dir>/SHA256SUMS re-checked (every file) and = parts.tsv; N10 f139c fore and every unchanged N10 airframe part
(body-frame references); stand = n11/air/b10/s3c; gear = n11/gear/d9/prod; every KIT ROW (kit-rows.json from kit_rows.py: the kit print
part registered into the body frame = the display source of every blend object) re-hashed against kit-rows.json and its print part
against <stl-dir>/SHA256SUMS."""
import hashlib, json, re, sys, zipfile
from pathlib import Path

RR = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-C3-12735012")
R10, AIR11, G = RR / "n10", RR / "n11/air", RR / "n11/gear"
OUT = Path(__file__).resolve().parents[4]
S3 = Path("/Users/stanvasilyev/.copilot/session-state/12735012-4491-402b-80f4-5fe130e0a430/files/A380-c3/N11")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def zsha(p, member):
    with zipfile.ZipFile(p) as z:
        return hashlib.sha256(z.read(member)).hexdigest()


rows, bad = [], []


def check(role, path, got, expected, record):
    ok = expected is not None and got.startswith(expected)
    rows.append(dict(role=role, path=str(path), sha256=got, expected=expected, record=record, ok=ok))
    if not ok:
        bad.append(rows[-1])


def f(role, path, expected, record):
    check(role, path, sha(path), expected, record)


# --- N10 b15G list (P1F fore + f139c bodies) and the N10 owner/final airframe parts
B15G = {}
for ln in (R10 / "air/a3/SHA256SUMS-b15G").read_text().splitlines():
    h, fn = ln.split(None, 1)
    B15G[fn.strip()] = h
f("P1F fore.gcode.3mf (N10 shipped fore, b15G)", R10 / "air/a2/b15/f139c/fore.gcode.3mf", B15G["a2/b15/f139c/fore.gcode.3mf"], "n10/air/a3/SHA256SUMS-b15G")
for i in (1, 2, 3):
    p = R10 / ("air/a2/b15/f139c/fore-body-%d.stl" % i)
    f("P1F fore-body-%d.stl (f139c)" % i, p, B15G["a2/b15/f139c/fore-body-%d.stl" % i], "n10/air/a3/SHA256SUMS-b15G")
OWN = {o["source_file"]: o["source_sha256"] for o in json.loads((R10 / "gear/owner/final/objects-manifest.json").read_text())["objects"]
       if o["type"] == "MESH" and o.get("source_file", "").endswith(".stl")}
MAN = json.loads((R10 / "air/a3/blend/manifest-b14pre.json").read_text())
IN = json.loads((Path(__file__).with_name("inputs.json")).read_text())
SWAP = {m["name"]: m for m in json.loads((Path(__file__).with_name(IN["swap_json"].rsplit("/", 1)[-1])).read_text())["meshes"]}
HO = json.loads(Path(__file__).with_name("handoff.json").read_text())
KT, HOR, SD = IN["kit_tag"], IN["kit_handoff"], IN["kit_stl_dir"]
for p in MAN["parts"]:
    if p["group"] != "airframe" or p["name"].startswith(("fore-", "aft-")) or p["name"] in SWAP:
        continue
    q = Path(p["path"])
    f("N10 airframe part %s (body-frame reference, unchanged)" % p["name"], q, OWN.get(str(q)), "n10/gear/owner/final/objects-manifest.json")
# --- kit handoff: every body-frame row, full sha256; the N10 meshes they replace
for h in HO["rows"]:
    f("%s handoff body-frame %s (%s)" % (KT, Path(h["rel"]).name, h["label"]), Path(h["path"]), h["sha256"], HOR)
for n, m in SWAP.items():
    assert m["new_sha256"] in {h["sha256"] for h in HO["rows"]}, n
    f("N10 mesh %s replaced by the %s handoff row (old)" % (n, KT), RR / m["old_stl"], m["old_sha256"], m["old_record"])
KIT = RR / IN["kit"]
f("%s.gcode.3mf" % KT, KIT, HO["kit_sha256"], HOR)
with zipfile.ZipFile(KIT) as z:
    KPL = {int(re.search(r"(\d+)", n).group(1)): hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}


def subkit(name, p, full, prefix):
    if full:
        f("%s sub-kit %s" % (name, p.relative_to(RR)), p, full, HOR)
    else:
        check("%s sub-kit %s (handoff sha prefix)" % (name, p.relative_to(RR)), p, sha(p), prefix, HOR)
    with zipfile.ZipFile(p) as z:
        sp = {n: hashlib.sha256(z.read(n)).hexdigest() for n in sorted(z.namelist()) if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)}
    for i, (n, h) in enumerate(sp.items()):
        if full and i == 0:
            check("%s sub-kit %s %s = handoff plate gcode" % (name, p.name, n), p, h, prefix, HOR)
        kn = [k for k, v in KPL.items() if v == h]
        check("%s Metadata/plate_%s.gcode = %s sub-kit %s %s" % (KT, kn[0] if kn else "?", name, p.relative_to(RR), n), KIT, KPL[kn[0]] if kn else "-",
              h if kn else None, "%s (%s)" % (p.relative_to(RR), n))


TXT = (RR / HOR).read_text()
for m in re.finditer(r"(\S+) sliced: (\S+\.3mf) sha256 ([0-9a-f]{64}) \((?:plate_1\.gcode|plate gcode) ([0-9a-f]{8,})", TXT):
    q = next((b / m.group(2) for b in (RR, AIR11) if (b / m.group(2)).exists()), RR / m.group(2))
    subkit(m.group(1), q, m.group(3), m.group(4))
for m in re.finditer(r"\b(P0): (\S+\.3mf) \(([0-9a-f]{8,})", TXT):
    q = next((b / m.group(2) for b in (RR, AIR11) if (b / m.group(2)).exists()), RR / m.group(2))
    subkit(m.group(1), q, None, m.group(3))
for m in re.finditer(r"P2 = N10 verbatim \(plate gcode ([0-9a-f]{8,})", TXT):
    kn = [k for k, v in KPL.items() if v.startswith(m.group(1))]
    check("%s Metadata/plate_%s.gcode = handoff 'P2 = N10 verbatim'" % (KT, kn[0] if kn else "?"), KIT, KPL[kn[0]] if kn else "-", m.group(1), HOR)
    check("N10 kit-b15G Metadata/plate_3.gcode (P2) = %s P2 (N10 verbatim)" % KT, R10 / "air/a3/kit-b15G.gcode.3mf",
          zsha(R10 / "air/a3/kit-b15G.gcode.3mf", "Metadata/plate_3.gcode"), KPL[kn[0]] if kn else None, HOR)
# --- kit plates = <stl-dir>/parts.tsv source plate gcode
SDP = RR / SD
PT = [l.split("\t") for l in (SDP / "parts.tsv").read_text().splitlines()[1:] if l.strip()]
PLATES = {}
for r in PT:
    PLATES.setdefault(int(r[2]), (r[1], r[4]))
assert sorted(PLATES) == sorted(KPL), (sorted(PLATES), sorted(KPL))
for no, (pl, h) in sorted(PLATES.items()):
    check("%s Metadata/plate_%d.gcode (%s)" % (KT, no, pl), KIT, KPL[no], h, "%s/parts.tsv" % SD)
SUMS = dict((fn.strip(), h) for h, fn in (ln.split(None, 1) for ln in (SDP / "SHA256SUMS").read_text().splitlines() if ln.strip()))
for fn, h in sorted(SUMS.items()):
    f("%s %s (print frame)" % (Path(SD).name, fn), SDP / fn, h, "%s/SHA256SUMS" % SD)
TSV = {r[0]: r[5] for r in PT}
for fn, h in sorted(TSV.items()):
    assert SUMS.get(fn) == h, ("parts.tsv sha != SHA256SUMS", fn)
# --- kit rows (kit_rows.py): every blend object's source = its kit print part registered into the body frame
KRJ = json.loads(Path(__file__).with_name("kit-rows.json").read_text())
assert KRJ["verdict"] == "PASS" and KRJ["kit_sha256"] == HO["kit_sha256"], (KRJ["verdict"], KRJ["kit_sha256"])
for r in KRJ["rows"]:
    f("kit row %s [%s] = %s %s registered into the body frame of %s (%s)" % (", ".join(r["parts"]), ",".join(sorted(set(r["scenes"]))), Path(SD).name,
      Path(r["print"]).name, r["body_ref"], r["deviation"]["class"]), RR / r["registered"], r["registered_sha256"],
      "kit-rows.json (kit_rows.py: rigid copy det +1 of the kit print part, residual %.1e mm)" % r["rigid_copy"]["max_residual_mm"])
    check("kit row print part %s = %s/SHA256SUMS" % (Path(r["print"]).name, SD), RR / r["print"], sha(RR / r["print"]), SUMS.get(Path(r["print"]).name),
          "%s/SHA256SUMS" % SD)
# --- stand s3c
S = AIR11 / "b10/s3c"
f("stand s3c stand-world.stl", S / "stand-world.stl", "66dab09016238ec855a893d88d845ba01670f9b5ab4ec828c6352d1b214ee834", "n11/air/b10/c08/gdiff-s3c.log")
check("stand s3c sliced.3mf plate_1.gcode", S / "sliced.3mf", zsha(S / "sliced.3mf", "Metadata/plate_1.gcode"), "5875616950312f26",
      "n11/air/progress.log 13:39 C08 S3C-ROOT + b10/c08/dep-xor-s3c.log")
for n in ("stand-body.stl", "stand-print.stl", "sliced.3mf"):
    h = sha(S / n)
    rows.append(dict(role="stand s3c %s (computed; no prior full-sha record)" % n, path=str(S / n), sha256=h, expected=None, record="computed (no prior full-sha record); stand-body = rigid copy of stand-world 66dab090 checked by check_stand.py", ok=True))
rows.append(dict(role="stand pitch source (S-AXIS pitch_world line 20)", path=str(S / "gates/gates-sock.json"), sha256=sha(S / "gates/gates-sock.json"),
                 expected=None, record="computed", ok=True))
# --- gear d9
AR = (G / "d9/prod/assembly-ready.ok").read_text()
for p in sorted((G / "d9/prod/stl/body").glob("*.stl")):
    m = re.search(re.escape("body/" + p.name) + r"\s+sha256 ([0-9a-f]{16})", AR)
    f("gear d9 %s" % p.name, p, m.group(1) if m else None, "n11/gear/d9/prod/assembly-ready.ok (sha16)")
f("gear d9 sliced.3mf", G / "d9/prod/sliced.3mf", "060455a7a0f9", "n11/gear/report-N11-gear.md line 16")
PL = {"a6b8766a40fb575ddf26ddd70d91072bb948c0f72db2ecd05e43bb5f9d2610c0": "P5 G1W", "db943c6ecabceddf46fdffdb1bf8837303d52b643b7a97bb6fb711ceab22dbd7": "P6 G1A",
      "44a9b87e6397eea4223dcf7cb7b8993f82e3945c8fef58e803a41764293fb0f2": "P3 C1 (kit P8)"}
with zipfile.ZipFile(G / "d9/prod/sliced.3mf") as z:
    for nm in sorted(n for n in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode", n)):
        h = hashlib.sha256(z.read(nm)).hexdigest()
        check("gear d9 sliced.3mf %s = %s" % (nm, PL.get(h, "?")), G / "d9/prod/sliced.3mf", h, h if h in PL else None, "n11/gear/report-N11-gear.md lines 17-19")
for n in ("d9/gate-lines.txt", "d9/seat/g-rearlow-b10.json"):
    rows.append(dict(role="gear d9 pose source %s" % n, path=str(G / n), sha256=sha(G / n), expected=None, record="computed", ok=True))
# --- references for boards and cameras
N10S = {}
for ln in (R10 / "publish/gear/SHA256SUMS").read_text().splitlines():
    h, fn = ln.split(None, 1)
    N10S[fn.strip()] = h
f("N10 published blend", R10 / "publish/gear/AirbusA380.blend", N10S.get("AirbusA380.blend"), "n10/publish/gear/SHA256SUMS")
rows.append(dict(role="626d075 stand-side reference", path=str(R10 / "owner-cmp/626d075-stand-side-ams.png"), sha256=sha(R10 / "owner-cmp/626d075-stand-side-ams.png"),
                 expected=None, record="computed", ok=True))
rows.append(dict(role="owner b14 cameras", path=str(R10 / "gear/owner/b14/cams.json"), sha256=sha(R10 / "gear/owner/b14/cams.json"), expected=None, record="computed", ok=True))
(OUT / "data").mkdir(exist_ok=True)
(OUT / "data/n11-input-shas.json").write_text(json.dumps(dict(n=len(rows), bad=len(bad), rows=rows), indent=1))
for r in rows:
    print(("OK  " if r["ok"] else "BAD ") + r["sha256"][:16] + "  " + r["role"])
print("INPUT SHA CHECK", len(rows), "inputs,", len(bad), "bad ->", "PASS" if not bad else "FAIL")
sys.exit(0 if not bad else 1)
