"""C38 L15a. Pack the released fallback only; never slice a combined project."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import c31pack as pack
from c32installed import hashes
from c35kit import CFG, FILES, RELS, SEQ, SET, assemble, gcode_only, stripped
from c37kit import ORDER as PRIOR
from c38grey import BASE, DY, LEDGER, SOURCE, TITLE, original, read, sha, write
from c38gates import KIT, REPRINT, PROOFS, CAPS, totals

ORDER = (*PRIOR,"PG")
LABELS = tuple(n+" — reprint only" if n in REPRINT else n for n in PRIOR)+(TITLE,)
PG = "3c84221158d527bedcb1d4c343da74a20ca1c523b39ace1ff6ddfef90d2d8f36"
FALLBACK = "84d41385ad1124aeb0e32ccd43e6d44bb1825266810e3facc78c7410bf870b33"
JOB = "Boeing747.gcode.3mf"
BED = "views/c38-pg.png"
REQUIRED = ("G-SPACE","G-STR","G-LBL","G-CLR","G-CAP PG","G-CAP kit","G-CAP print_set",
            "G-ID","G-SPD","G-BRIM′")
SCOPES = {"kit":KIT,"print_set":KIT+PROOFS,"all_plates":ORDER}


def accepted(log):
    recipe = log["recipe"]
    return (log["stream"]==PG and not log["failed"] and recipe["base"]==SOURCE
            and recipe["dy"]==DY and recipe["seconds"]==10 and recipe["flush"]==1
            and recipe["preflight"]["ok"] and len(log["lines"])==len(REQUIRED)
            and all(line.startswith("GATE "+n+" PASS / NEGATIVE CONTROL OK:")
                    for line,n in zip(log["lines"],REQUIRED))
            and all(log["brim"][n]["ok"] for n in DY))


def check_pack(job,refs,envelope):
    raw = pack.read_plates(job)
    expected = {i:LEDGER[n]["sha256"] if n!="PG" else PG for i,n in enumerate(ORDER,1)}
    def valid(i,b):
        return hashlib.sha256(b).hexdigest()==expected[i]
    def complete(p):
        return set(p)==set(expected) and all(p[i]["md5_ok"] and p[i]["sha"]==h for i,h in expected.items())
    assert complete(raw) and not complete({k:v for k,v in raw.items() if k!=12})
    for i,d in raw.items():
        b = d["bytes"]
        assert valid(i,b) and not valid(i,b[:-1]+bytes([b[-1]^1]))
    assert stripped(job) and not stripped(envelope)
    ids = pack.read_ids(job)
    si = pack._si_plates(ids["si"])
    assert set(si)==set(expected)==set(ids["gc"])
    seen = set()
    for i,items in si.items():
        values = sorted(items.values())
        assert values and not seen.intersection(values) and len(set(values))==len(values)
        seen.update(values)
        labels = ids["gc"][i]
        if labels["header"] is None:
            assert len(values)==1 and not labels["starts"]
        else:
            assert values==labels["header"]==labels["starts"]
    with ZipFile(job) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        plates = ET.fromstring(z.read(CFG)).findall("plate")
        assert len(plates)==len(ORDER)
        seq = json.loads(z.read(SEQ))
        assert set(seq)=={f"plate_{i}" for i in expected}
        assert [e.get("Target") for e in ET.fromstring(z.read(RELS))]==[
            f"/Metadata/plate_{i}.gcode" for i in expected]
        towers = json.loads(z.read(SET))
        for i,p in enumerate(plates,1):
            fields = {e.get("key"):e.get("value") for e in p.findall("metadata")}
            assert fields["plater_id"]==str(i) and fields["plater_name"]==LABELS[i-1]
            assert fields["gcode_file"]==f"Metadata/plate_{i}.gcode"
            assert all(v in z.namelist() for k,v in fields.items() if k.endswith("_file"))
            path,j = refs[i]
            with ZipFile(path) as src:
                for fmt in FILES:
                    assert z.read("Metadata/"+fmt.format(i))==src.read("Metadata/"+fmt.format(j))
                assert seq[f"plate_{i}"]==json.loads(src.read(SEQ))[f"plate_{j}"]
                for key in ("wipe_tower_x","wipe_tower_y"):
                    assert towers[key][i-1]==json.loads(src.read(SET))[key][j-1]
    line = ("GATE G-PACK PASS / NEGATIVE CONTROL OK: 11 C37 SHA/MD5 and preview sets unchanged; "
            "PG 12 3c842211, labels, zero models; one byte per stream, PG missing, CAD envelope rejected")
    print(line)
    return line,raw


def build(out):
    src = original(out)
    trial = out/"sliced.3mf"
    log = read(out/"gates.json")
    assert accepted(log) and sha(trial)==log["archive"]==FALLBACK
    assert sha(out/"input.3mf")==log["recipe"]["project"]
    assert not accepted(dict(log,lines=log["lines"][:-1]))
    assert not accepted(dict(log,stream="707c4346"))
    refs = {i:(src,i) for i in range(1,12)}
    refs[12] = trial,1
    assert not (out/JOB).exists()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        env,job = Path(tmp)/"combined.3mf",Path(tmp)/JOB
        assemble(refs,env,LABELS,template=12)
        gcode_only.main(env,job)
        line,raw = check_pack(job,refs,env)
        rows = pack.manifest_of(raw)
        ledger = {}
        for i,k in enumerate(ORDER,1):
            h = raw[i]["h"]
            rows[i].update(name=k,changes=h["changes"])
            ledger[k] = dict(rows[i],index=i,source_index=refs[i][1],label=LABELS[i-1],
                             layers=h["layers"],max_z=h["max_z"],grams_by_used_slot=h["slots"],
                             source="L15a" if i==12 else "6831266")
        sums = {k:totals(ledger,scope) for k,scope in SCOPES.items()}
        assert dict(sums,PG=totals(ledger,["PG"]))==log["totals"]
        prior = read(BASE/"data/c37-ledger.json")
        caps = {**prior["caps_seconds_grams_seeded"],**CAPS}
        write(out/"c38-ledger.json",dict(plates=ledger,**sums,caps_seconds_grams_seeded=caps,
              pair=prior["pair"],proof_order=["PG","P1L","P1U","dry-fit"],reprint_only=REPRINT,
              physical="NOT PASS"))
        write(out/"pack_manifest.json",dict(pack=JOB,pack_sha256=sha(job),plates=rows,**sums,
              blend_sha256=sha(BASE/"Boeing747.blend"),selection="L15a 10 s",physical="NOT PASS"))
        write(out/"pack-check.json",dict(lines=[line],sha256=sha(job)))
        job.replace(out/JOB)
    print(sha(out/JOB),sums)


def install(out):
    meta = read(out/"pack_manifest.json")
    log,packed = [read(out/f) for f in ("gates.json","packed-gates.json")]
    check = read(out/"pack-check.json")
    assert accepted(packed) and packed==dict(log,archive=check["sha256"])
    assert sha(out/JOB)==meta["pack_sha256"]==check["sha256"]
    assert sha(BASE/JOB)==SOURCE and sha(original(out))==SOURCE
    prev = read(BASE/"data/c37-manifest.json")
    fixed = ("Boeing747.blend","data/sha256.json","data/geometry.json")
    assert all(sha(BASE/n)==prev["files"][n] for n in fixed)
    stls = read(BASE/"data/sha256.json")["installed"]
    assert len(stls)==90 and hashes(BASE/"stl")==stls
    write(out/"c38-gates.json",dict(pack=check,packed=packed,source_archive=FALLBACK))
    files = {JOB:out/JOB,BED:out/BED}
    files.update({"data/"+n:out/n for n in ("c38-gates.json","c38-ledger.json","pack_manifest.json")})
    pins = {n:sha(p) for n,p in files.items()}
    pins.update({n:sha(BASE/n) for n in fixed})
    manifest = dict(files=pins,base="6831266",base_pack_sha256=SOURCE,pack_sha256=sha(out/JOB),
                    plate_order=ORDER,kit_indices=[ORDER.index(k)+1 for k in KIT],
                    proof_indices=[10,11],reprint_indices=[4,5,9],physical="NOT PASS",
                    frozen_streams={n:LEDGER[n]["sha256"] for n in PRIOR},frozen_stls=stls)
    write(out/"c38-manifest.json",manifest)
    files["data/c38-manifest.json"] = out/"c38-manifest.json"
    for n,p in files.items():
        shutil.copyfile(p,BASE/n)
        assert sha(p)==sha(BASE/n)
    print("Installed",list(files),"90/90 STLs unchanged")


if __name__=="__main__":
    assert sys.argv[2:] in ([],["--install"])
    (install if "--install" in sys.argv else build)(Path(sys.argv[1]).resolve())
