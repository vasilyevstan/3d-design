"""C38 G10: check the installed print-only release and mutate current instructions."""
import hashlib
from io import BytesIO
import json
import re
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import c31pack as pack
from c33docs import MODEL, brand, data, flat, gate, hashes, links, sha
from c35kit import CFG, FILES, RELS, SEQ, stripped
from c37docs import FALSE, LIGHT, RELEASE, STATIONS, cleared
from c38kit import (BED, FALLBACK, JOB, KIT, LABELS, ORDER, PG, PRIOR, REPRINT,
                    SCOPES, SOURCE, accepted)
from c38gates import CAPS, totals
import c38gates

PRINT = "d3c4094cda9cc4ff413fead8ee1730fb8b9f9ecc00c93f63ec69c4181ba9e5ad"
SUMS = {"Kit":"kit","Print set":"print_set","All twelve":"all_plates"}
HISTORY = "**Historical only.** The C37 proof order is superseded by PG first in C38."


def previous(name):
    return subprocess.check_output(["git","--no-pager","show",f"6831266:Boeing747/{name}"],cwd=MODEL)


def installed(d):
    m,log,info = data("c38-manifest"),data("c38-gates"),data("pack_manifest")
    job, = MODEL.glob("*.gcode.3mf")
    assert job.name==JOB and info["pack"]==JOB and info["selection"]=="L15a 10 s"
    assert m["pack_sha256"]==info["pack_sha256"]==log["pack"]["sha256"]==sha(job)==PRINT
    assert m["base"]=="6831266" and m["base_pack_sha256"]==SOURCE
    assert m["physical"]==info["physical"]==d["physical"]=="NOT PASS"
    assert m["kit_indices"]==[ORDER.index(n)+1 for n in KIT]
    assert m["reprint_indices"]==[4,5,9] and m["proof_indices"]==[10,11]
    assert tuple(d["reprint_only"])==REPRINT and d["proof_order"]==["PG","P1L","P1U","dry-fit"]
    assert tuple(m["plate_order"])==tuple(d["plates"])==ORDER
    files = (JOB,BED,"Boeing747.blend","data/geometry.json","data/sha256.json",
             "data/c38-ledger.json","data/c38-gates.json","data/pack_manifest.json")
    live = {n:sha(MODEL/n) for n in files}
    gate("G10 files",live==m["files"],[{**live,k:"stale"}==m["files"] for k in live])
    prior = json.loads(previous("data/c37-manifest.json"))
    assert all(live[k]==prior["files"][k] for k in ("data/geometry.json","data/sha256.json","Boeing747.blend"))
    assert live["Boeing747.blend"]==info["blend_sha256"]
    pins = data("sha256")["installed"]
    stls = hashes(MODEL/"stl")
    gate("G10 STL",len(stls)==90 and stls==pins==m["frozen_stls"],
         [{**stls,k:"stale"}==pins for k in stls])
    p = log["packed"]
    assert log["source_archive"]==FALLBACK and p["archive"]==PRINT
    assert log["pack"]["lines"][0].startswith("GATE G-PACK PASS / NEGATIVE CONTROL OK")
    gate("G10 PG evidence",accepted(p),[accepted(dict(p,lines=p["lines"][:i]+p["lines"][i+1:]))
                                       for i in range(len(p["lines"]))])
    assert cleared(data("c37-ledger"),data("c37-gates"))
    for side in "RL":
        t = p["brim"]["Tail_"+side]
        cur = t["current"]
        assert cur["contact"]>=max(.994,t["original"]["contact"]-.0001) and cur["gap"]==0.
        assert len(cur["identical"])==3 and abs(cur["brim_E_fraction"])<=.005
        assert p["speed"]["objects"]["Wing_"+side]["peak"]==1.
    assert p["brim"]["Tail_L"]["current"]["lost_mm"]>=.50
    old = previous(JOB)
    assert hashlib.sha256(old).hexdigest()==SOURCE
    with ZipFile(job) as z, ZipFile(BytesIO(old)) as src:
        assert stripped(job) and z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        cfg = ET.fromstring(z.read(CFG))
        plates = [{e.get("key"):e.get("value") for e in p.findall("metadata")} for p in cfg.findall("plate")]
        assert [(p["plater_id"],p["plater_name"],p["gcode_file"]) for p in plates]==[
            (str(i),n,f"Metadata/plate_{i}.gcode") for i,n in enumerate(LABELS,1)]
        assert [r.get("Target") for r in ET.fromstring(z.read(RELS))]==["/"+p["gcode_file"] for p in plates]
        assert set(json.loads(z.read(SEQ)))=={f"plate_{i}" for i in range(1,13)}
        for i in range(1,12):
            for f in FILES:
                key = "Metadata/"+f.format(i)
                assert z.read(key)==src.read(key)
        pg = z.read("Metadata/plate_12.gcode")
        assert b"\n; slow_down_layer_time = 10,10,10,10\n" in pg
    raw = pack.read_plates(job)
    rows = pack.manifest_of(raw)
    assert m["frozen_streams"]=={n:raw[i]["sha"] for i,n in enumerate(PRIOR,1)}
    assert raw[12]["sha"]==PG and set(rows)==set(range(1,13))
    # The L15a evidence predates the per-move gate. Replay L15b on the
    # installed bytes and their own pick image rather than trusting it.
    text,names = c38gates.data(job,12)
    moves,_,blocks = c38gates.parse(text,names)
    c38gates.labels(text,names,moves,blocks,job,12)
    for i,n in enumerate(ORDER,1):
        a,h = d["plates"][n],raw[i]["h"]
        rows[i].update(name=n,changes=h["changes"])
        assert raw[i]["md5_ok"] and a["index"]==i and a["label"]==LABELS[i-1]
        assert a["source_index"]==(i if i<=11 else 1)
        assert all(a[k]==v for k,v in rows[i].items())
        assert a["grams_by_used_slot"]==h["slots"] and a["layers"]==h["layers"] and a["max_z"]==h["max_z"]
    record = {int(k):v for k,v in info["plates"].items()}
    gate("G10 streams",record==rows,[{**rows,k:dict(v,sha256="stale")}==record for k,v in rows.items()])
    for key,scope in SCOPES.items():
        gate("G10 "+key,totals(d["plates"],scope)==d[key]==info[key]==p["totals"][key],
             [totals(d["plates"],scope[:-1])==d[key]])
    caps = {**data("c37-ledger")["caps_seconds_grams_seeded"],**{k:list(v) for k,v in CAPS.items()}}
    assert caps==d["caps_seconds_grams_seeded"]
    for key,limits in caps.items():
        row = totals(d["plates"],ORDER[:2]) if key=="pair" else d.get(key,d["plates"].get(key))
        assert all(row[k]<=v for k,v in zip(("seconds","grams","seeded"),limits,strict=True))


def table(text,d,review=False):
    names = ["PG",*SUMS] if review else [*ORDER,*SUMS]
    rows = [list(map(str.strip,s.strip("|").split("|"))) for s in text.splitlines()
            if s.startswith("| ") and s.count("|")==(4 if review else 10)]
    rows = [r for r in rows if r[0] in names] if review else rows[2:]
    if [r[0] for r in rows]!=names:
        return False
    for n,*cells in rows:
        key = SUMS.get(n,n)
        q = d[key] if n in SUMS else d["plates"][n]
        tm,g,ch = q["hms"],f"{q['grams']:.2f}",f"{q['changes']} / {q['seeded']}"
        pin = "`"+q.get("sha256",PRINT)+"`"
        if review:
            if cells[0]!=f"{tm} / {g} / {ch}" or (n in ("PG","All twelve") and cells[1]!=pin):
                return False
            continue
        if n in ORDER and (not cells[0].startswith(f"Plate {q['index']}:") or
                           ("reprint-only" in cells[0])!=(n in REPRINT)):
            return False
        if n=="All twelve":
            cap = "Information only"
        else:
            t,w,c = d["caps_seconds_grams_seeded"][key]
            stamp = pack.L.hms(t) if t%60 else pack.L.hms(t)[:-3]
            mass = f"{w:.2f}" if n=="Kit" else f"{w:g}"
            cap = f"{stamp} / {mass} / {c}"
        if cells[2:]!=[tm,g+" g",ch,cap,"NOT PASS",pin]:
            return False
    return True


# An appended instruction can contradict otherwise correct checks and table cells.
WRONG = re.compile(
    r"\b(?:print|start|run)\s+(?:with\s+)?(?:PW-[RL]|PT|plate [459]|P1L)\s+(?:first|before PG)\b|"
    r"\b(?:print|run)\s+(?:PG|plate 12)\s+(?:and|then|plus|with)\s+(?:plates? [459]|PW-[LR]|PT)\b|"
    r"\b(?:glue|fit|attach)\s+(?:the )?(?:PT|tailplanes?)\s+(?:to|onto|on)\s+(?:the )?C35\b|"
    r"\b(?:wing )?brims?\s+(?:stead(?:y|ies)|stabili[sz]es?|holds?|is bonded|are bonded|is better|are better)\b|"
    r"\bskip(?: object)? (?:stops|halts) all motion (?:at once|immediately)\b|"
    r"\b(?:PG|plate 12)\b[^.!?\n]{0,35}\b8 s minimum\b",re.I)


def claims(readme,review,d):
    a,b = [flat(t.replace("**","").replace("`","")) for t in (readme,review)]
    intro = a.partition("## Plates")[0]
    if WRONG.search(a+" "+b) or FALSE.search(a+" "+b):
        return False
    shared = ("Print PG first (plate 12).","Plates 4, 5 and 9 are reprint-only.","Physical status: NOT PASS.",
              "G-BRIM′","99.40%","0.010 percentage points","0.0019 percentage points","2 µm",
              "68/48/32 mm/s","1.000×","not bonded","X89–97, Y90–95","93d91c7e","829b8f40",BED)
    proof = ("one failure can cost the whole plate","2:33 / 43.7 g","mark the other parts or end the job",
             "skip starts on the next layer. some travel and purge/tower moves still run; cancel immediately "
             "if the part is loose or moving, or if the skip thumbnail is unavailable.",
             "skip object","cancel the job","all four brims down","0.22 mm gap","light underneath or rocking",
             "40, 80 and 120 mm","z67.72","top 30 mm","straight tip","root pocket","pylon slots",
             "outboard land","both skins, the straight edges and the cleaned groove","fit any c35 or later fore body",
             "ribbed c36 or later p2","already has integral tailplanes","do not glue them there",
             "brim_object_gap to 0.00","15 mm brim","50% outer-wall speed","modelled breakaway prop",
             "two failures = stop","pg → p1l → p1u → dry-fit","wait for the owner's pg photos")
    required = ("1:160 kit (C38)","twelve plates","PG: 991 layers","slow_down_layer_time is 10 s",
                "±0.5%","Plates 1–3, 6–8 and 12","P1U 279604ed",PRINT[:8],LIGHT,RELEASE,STATIONS,
                "2 mm dry band inside the skin","Skip this step on C35 P2","Do not re-slice.")
    report = ("## Candidate 38","L15 / L15a","10 s fallback","24 segments per quadrant","99.449615%",
              "before the main inter-object traverse; local lift circles and chute-to-tower staging are not traverses.",
              "Challenger V4 ACCEPT","Lead L15b FINAL ACCEPT (digital)","688 wrong",
              "99.456418%","6831266","G-PACK","0.7572 mm","0.222 mm gaps")
    return (all(q in a and q in b for q in shared) and all(q in intro.lower() for q in proof)
            and all(q in a for q in required) and all(q in b for q in report)
            and table(readme,d) and table(review,d,True))


def main():
    d = data("c38-ledger")
    installed(d)
    a = (MODEL/"README.md").read_text()
    head,marker,past = (MODEL/"REVIEW.md").read_text().partition("## Candidate 37 —")
    assert marker and past.partition("\n")[2].lstrip().startswith(HISTORY)
    b = head.split("\n",2)[2]
    gate("G10 links",links(a,b) and brand(a,b),[links(a.replace(BED,"absent.png"),b)])
    assert claims(a,b,d),"current C38 instructions or table disagree with the measured release"
    for fault in ("print PW-R first, then PG","print PG and plates 4, 5 and 9",
                  "glue PT onto the C35 aft body","the wing brim steadies the wing",
                  "Skip stops all motion at once"):
        assert not claims(a+"\n"+fault,b,d) and not claims(a,b+"\n"+fault,d)
        print(f"G10 NEGATIVE CONTROL OK: {fault} → FAIL")
    faults = (("10 s.","8 s."),("0.010 percentage points","0.11 percentage points"),
              ("99.40%","99.45%"),("X89–97, Y90–95","X1–9, Y1–6"),
              ("reprint-only","required"),("90.83 g","90.82 g"),("807.16 g","817.67 g"),
              (PRINT,"stale"),("2 mm dry band","no dry band"))
    for before,after in faults:
        assert before in a and not claims(a.replace(before,after),b,d),before
    assert not claims(a,b.replace("L15 / L15a","unknown"),d)
    assert not claims(a,b.replace("before the main inter-object traverse","before leaving the source footprint"),d)
    print(f"G10 PASS / NEGATIVE CONTROL OK: C38 L15b, PG first, 12 streams, 90 STLs, "
          f"kit/print set/all twelve, {PRINT}; physical NOT PASS")


if __name__=="__main__":
    main()
