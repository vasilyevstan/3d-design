"""Pack the L8b selection only. Never open Studio or substitute a newer slice."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

import c31pack as pack
from c35kit import assemble, audit, stripped, gcode_only
from c35pack import BASE, read, sha
from c36slice import LIMITS, PT_RELEASE
from c36tail import STATUS, gate

BASE_ID = "c80beb61dbdb6bfdf6caf3da726cd48b9efaa55d"
BASE_JOB = "2d65d3d2103c495b38821e2edadf0bbf7987e868c4cb6e478cc3d66eb6bb2319"
ORDER = ("P1","P2","PW-R","PW-L","PE","P4","P5","PT","PB-C36","PJ-T32","PJ-S31")
PROOF = ("PW-R","PT","PB-C36")
HELD = {"P1":1,"PW-R":3,"PW-L":4,"PE":5,"P4":6,"P5":7,"PJ-T32":9,"PJ-S31":10}
OMITTED = {"PC-T":"772c64c7fc5f9888fecee4640462025e6c864d40a75a5bd39c7a1e542c029c3b"}
PINS = {
    "PT":PT_RELEASE,
    "P2":"829b8f40d51ca7d142dbd474ad7c2b50ad3f4ccfafb196155d1fe6565a9e8d99",
    "PB-C36":"06fb07e734648c8e9cfe8ecc40c12997a86ecf6fff44ecbc169b3e98fdd92e6d",
}
FIGURES = ("c36-pt.png","c36-underside.png","c36-tail-joint.png")
QUANTITIES = ("seconds","grams","seeded","changes")
COUNTS = {"tail":19,"controls":11,"blend":5,"seam":4,"inventory":3,
          "P2":17,"PT":8,"PB-C36":7}


def accepted(groups):
    return (set(groups)==set(COUNTS) and
            all(len(groups[k]["lines"])==count and
                all(" PASS / NEGATIVE CONTROL OK:" in s for s in groups[k]["lines"])
                for k,count in COUNTS.items()))


def prepare(out):
    frozen = out.parents[1]/"kit/Boeing747.gcode.3mf"
    assert sha(frozen)==BASE_JOB
    prior = read(BASE/"data/c35-ledger.json")
    ledger = read(out/"ledger.json")
    assert set(ledger["plates"])==set(ORDER)
    assert {k:v["gates"]["stream"] for k,v in ledger["omitted"].items()}==OMITTED
    caps = {k:prior["caps_seconds_grams_seeded"][k] for k in HELD}
    caps.update({k:v for k,v in LIMITS.items() if k not in OMITTED})
    pins = {**PINS, **{n:prior["plates"][n]["sha256"] for n in HELD}}
    refs,costs,recipes = {},{},{}
    groups = dict(tail=read(out/"tail-gates.json"),controls=read(out/"controls.json"),
                  seam=read(out/"P2/primary/seam.json"),inventory=dict(lines=ledger["lines"]),
                  blend=dict(lines=(out/"blend-check.txt").read_text().splitlines()))
    for i,name in enumerate(ORDER,1):
        row = ledger["plates"][name]
        costs[name] = {k:row[k] for k in (*QUANTITIES,"sha256")}
        if name in HELD:
            refs[i] = (frozen,HELD[name])
        else:
            w = out/name/("corrected" if name=="PB-C36" else "primary")
            refs[i] = (w/"sliced.3mf",1)
            rec = read(w/"recipe.json")
            assert sha(w/"input.3mf")==rec["project"] and sha(w/"sliced.3mf")==row["archive"]
            g = groups[name] = read(w/"gates.json")
            assert g["stream"]==row["sha256"]
            g["lines"] = rec.get("lines",[])+g["lines"]
            recipes[name] = rec
    costs["kit"] = {k:ledger["kit"][k] for k in QUANTITIES}
    bad = dict(groups["P2"],lines=groups["P2"]["lines"][:-1]+["FAIL"])
    gate("PACK evidence",accepted(groups),[accepted({**groups,"P2":bad}),
         accepted({**groups,"P2":read(out.parent/"run2/P2/fallback/gates.json")}),
         accepted({k:v for k,v in groups.items() if k!="seam"})],
         "current CAD, stock, A1, grid, J1, costs and verified blend; failed, stale P2, missing seam")
    current = {k:costs[k]["sha256"] for k in ORDER}
    previous = read(out.parent/"run2/c36-ledger.json")["plates"]
    wrong = [{**current,n:previous[n]["sha256"]} for n in ("P1","P2","PB-C36")]
    wrong.extend([{**current,**OMITTED},
                  {**current,"PT":read(out/"PT/fallback/cost.json")["sha256"]},
                  {**current,"PB-C36":read(out/"PB-C36/primary/cost.json")["sha256"]}])
    gate("PACK L8b pins",current==pins,[w==pins for w in wrong],
         "eleven pinned; reject run 2 bodies/coupon, PC-T, 12 mm PT and discarded PB profile")
    return refs,costs,caps,groups,recipes


def main(out):
    refs,costs,caps,groups,recipes = prepare(out)
    job = out/"Boeing747.gcode.3mf"
    assert not job.exists()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        envelope,target = Path(tmp)/"combined.3mf",Path(tmp)/job.name
        assemble(refs,envelope,ORDER,template=2)
        gcode_only.main(envelope,target)
        gate("PACK stripped",stripped(target),[stripped(envelope)],"model-bearing envelope rejected")
        rows,kit,total = audit(target,refs,costs,ORDER,8,caps)
        target.replace(job)
    result = dict(pack=job.name,pack_sha256=sha(job),plates=rows,kit=kit,all_plates=total,
                  selection="L8b",installed=out.name,blend_sha256=sha(out/"Boeing747.blend"),
                  gates_ok=True,controls_broken=False,physical="NOT PASS")
    (out/"pack_manifest.json").write_text(json.dumps(result,indent=1))
    groups["pack"] = dict(lines=STATUS)
    (out/"c36-gates.json").write_text(json.dumps(groups,indent=1))
    raw = pack.read_plates(job)
    plates = {}
    for i,n in enumerate(ORDER,1):
        h = raw[i]["h"]
        plates[n] = dict(rows[i],index=i,source_index=refs[i][1],layers=h["layers"],max_z=h["max_z"],
                         grams_by_used_slot=h["slots"],source="C35" if n in HELD else refs[i][0].parent.name)
        if n in recipes:
            plates[n].update(recipe=recipes[n],archive=sha(refs[i][0]))
    ledger = dict(plates=plates,kit=kit,all_plates=total,caps_seconds_grams_seeded=caps,
                  omitted=read(out/"ledger.json")["omitted"],
                  proof_order=PROOF,after_photos=["P1","P2","PW-L","PE"],physical="NOT PASS")
    (out/"c36-ledger.json").write_text(json.dumps(ledger,indent=1))
    print(result["pack_sha256"],kit,total)


def install(out):
    """Install the audited pack, its local inspection evidence and matched views."""
    from c36backing import inspection
    d = read(out/"pack_manifest.json")
    assert d["pack_sha256"]==sha(out/d["pack"]) and sha(out.parents[1]/"kit/Boeing747.gcode.3mf")==BASE_JOB
    assert d["blend_sha256"]==sha(out/"Boeing747.blend")
    log = read(out/"c36-gates.json")
    log["P2"]["inspection"] = inspection(out)
    (out/"c36-gates.json").write_text(json.dumps(log,indent=1))
    m = read(out/"sha256.json")
    assert len(m["frozen"])==86 and len(m["installed"])==89
    files = {name:out/name for name in (d["pack"],"Boeing747.blend")}
    files.update({"views/"+name:out/"views"/name for name in FIGURES})
    files.update({"data/"+name+".json":out/(name+".json") for name in
                  ("pack_manifest","c36-ledger","c36-gates","geometry","sha256")})
    pins = {k:sha(v) for k,v in files.items()}
    for k,v in m["installed"].items():
        assert sha(out/"stl"/k)==v
        if k not in m["frozen"]:
            shutil.copyfile(out/"stl"/k,BASE/"stl"/k)
        assert sha(BASE/"stl"/k)==v
    for name,path in files.items():
        shutil.copyfile(path,BASE/name)
        assert sha(BASE/name)==pins[name]
    data = dict(base=BASE_ID,base_pack_sha256=BASE_JOB,pack_sha256=d["pack_sha256"],
                blend_sha256=d["blend_sha256"],files=pins,physical="NOT PASS",plate_order=ORDER,
                kit_indices=list(range(1,9)),proof_indices=[9,10,11],stl_count=len(m["installed"]),
                frozen_streams=HELD,gear=read(BASE/"data/c35-manifest.json")["gear"],
                cameras=read(out/"views/c36-cameras.json"))
    (BASE/"data/c36-manifest.json").write_text(json.dumps(data,indent=1))


if __name__=="__main__":
    assert sys.argv[2:] in ([],["--install"])
    (install if "--install" in sys.argv else main)(Path(sys.argv[1]).resolve())
