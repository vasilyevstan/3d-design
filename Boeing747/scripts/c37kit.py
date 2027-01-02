"""C37 L13: assemble print-only streams, audit the packed bytes, then install."""
from pathlib import Path
import shutil
import sys
import tempfile

import c31pack as pack
from c35kit import assemble, audit, gcode_only, stripped
from c37gates import LINES, LOWER_PIN, UPPER_PIN, UPPER_TRIAL, gate, save, stream_pins
from c37split import BASE, JOB, SRC, dump, read, sha

ORDER = ("P1L","P1U","P2","PW-R","PW-L","PE","P4","P5","PT","PJ-T32","PJ-S31")
SELECT = {"P1L":"fallback","P1U":UPPER_TRIAL}
PINS = {"P1L":LOWER_PIN,"P1U":UPPER_PIN}
FIGURES = ("c37-stand.png","c37-table.png","c37-belly.png","c37-seam.png","c37-nose.png")
COUNTS = {"assembly":7,"stand-fallback":1,"recipe-fallback":13,"tenons-fallback":2,
          "G6-P1-primary":1,"G6-P1L-fallback":6,"G6-P1U-fallback":6,"J1-legacy":1,
          "J1-fallback":1,"blend":5}
FINAL_COUNTS = {**COUNTS,"pack":3,"packed paths":34}


def accepted(groups,counts=COUNTS):
    return (set(groups)==set(counts) and
            all(len(groups[k]["lines"])==n and
                all(" PASS / NEGATIVE CONTROL OK" in s for s in groups[k]["lines"])
                for k,n in counts.items()) and
            groups["recipe-fallback"]["measurements"]["current"]["sha256"]==PINS["P1L"] and
            groups["G6-P1U-fallback"]["measurements"]["nose"]["current"]["anchored"] and
            groups["G6-P1U-fallback"]["measurements"]["nose"]["current"]["maximum"]<=5.)


def prepare(out):
    assert sha(SRC)==JOB
    held = stream_pins()
    pins = {**PINS,**{k:r["sha256"] for k,r in held.items()}}
    log = read(out/"c37-gates.json")
    log["blend"] = dict(lines=(out/"blend-check.txt").read_text().splitlines())
    d = read(out/"c37-ledger-fallback.json")
    def ok(groups,streams):
        return accepted(groups) and streams==pins
    assert gate("PACK selection",ok(log,d["pins"]),{
        "omitted G7":ok({k:v for k,v in log.items() if k!="recipe-fallback"},pins),
        "failed key":ok(dict(log,**{"J1-fallback":dict(lines=["FAIL"])}),pins),
        "stale P1L":ok(log,dict(pins,P1L=read(out.parent/"run2/P1L/primary/cost.json")["sha256"])),
        "stale P1U":ok(log,dict(pins,P1U=read(out.parent/"run3/P1U/primary/cost.json")["sha256"]))},
        "G1–G9, both scenes, two fore plates, nine C36 pins")
    refs,costs,recipes = {},{},{}
    for i,name in enumerate(ORDER,1):
        if name in SELECT:
            path = out/name/SELECT[name]
            recipe = read(path/"recipe.json")
            assert sha(path/"input.3mf")==recipe["project"]
            assert sha(path/"sliced.3mf")==read(path/"cost.json")["archive"]
            refs[i] = path/"sliced.3mf",1
            recipes[name] = recipe
        else:
            refs[i] = SRC,held[name]["index"]
        seconds,grams,seeded = d["plates"][name]
        costs[name] = dict(seconds=seconds,grams=grams,seeded=seeded,sha256=pins[name])
    old = read(BASE/"data/c36-ledger.json")
    caps = {n:old["caps_seconds_grams_seeded"][n] for n in held}
    caps.update(P1L=[10800,65,0],P1U=[18900,162,110],kit=[151589,881.40,924])
    t,w,c = d["kit"]
    colours = sum(1 for n in ORDER[:9] if costs[n]["seeded"])
    costs["kit"] = dict(seconds=t,grams=w,seeded=c,changes=c-colours)
    return log,refs,costs,recipes,caps


def main(out):
    log,refs,costs,recipes,caps = prepare(out)
    job = out/SRC.name
    assert not job.exists()
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        env = Path(tmp)/"combined.3mf"
        target = Path(tmp)/job.name
        assemble(refs,env,ORDER,template=2)
        gcode_only.main(env,target)
        assert gate("PACK stripped",stripped(target),{"CAD envelope":stripped(env)},"zero models/instances")
        rows,kit,total = audit(target,refs,costs,ORDER,9,caps)
        target.replace(job)
    LINES.append("GATE PACK streams PASS / NEGATIVE CONTROL OK: 11 SHA/MD5/preview sets, labels, "
                 "kit; missing plate, SHA/MD5 edits, duplicate ID, coupon in kit")
    data = dict(pack=job.name,pack_sha256=sha(job),plates=rows,kit=kit,all_plates=total,
                blend_sha256=sha(out/"Boeing747.blend"),selection="L13 F-N1",physical="NOT PASS")
    dump(out/"pack_manifest.json",data)
    raw = pack.read_plates(job)
    plates = {}
    for i,k in enumerate(ORDER,1):
        h = raw[i]["h"]
        plates[k] = dict(rows[i],index=i,source_index=refs[i][1],layers=h["layers"],
                         max_z=h["max_z"],grams_by_used_slot=h["slots"],source="C36")
        if k in SELECT:
            plates[k].update(source="C37",recipe=recipes[k],archive=sha(refs[i][0]))
    caps["pair"] = [37800,275,140]
    dump(out/"c37-ledger.json",dict(plates=plates,kit=kit,all_plates=total,
         caps_seconds_grams_seeded=caps,pair=read(out/"c37-ledger-fallback.json")["pair"],
         proof_order=["P1L","P1U","dry-fit"],outstanding=["PW-R","PT"],physical="NOT PASS"))
    dump(out/"c37-gates.json",log)
    save(out,"pack",dict(sha256=data["pack_sha256"],pins={k:v["sha256"] for k,v in plates.items()}))
    print(data["pack_sha256"],kit,total)


def paths(out,suppress):
    from c37roads import Roads,screen,differential,cut_control,g6_nose,witness
    from c37gates import (colour_paid,nose_paid,g7_recipe,g1_identity,g2_paid,g5_tenon,
                          fairing,paid_key,g9_caps)
    from c37split import body,UP,LOW,FORE,source
    job = out/SRC.name
    assert sha(job)==read(out/"pack_manifest.json")["pack_sha256"]
    l,u = [Roads(out,k,SELECT[k],job,i) for i,k in enumerate(ORDER[:2],1)]
    if suppress:
        # Live, in-memory loss of all nonwhite model paths. The packed
        # inventory and the physical file remain intact.
        u.ext &= u.r["tool"]==0
        from c37roads import inventory
        if inventory(u)!=u.independent():
            raise SystemExit("GATE PACK inventory FAIL / NEGATIVE CONTROL OK: nonwhite P1U roads suppressed")
        raise AssertionError("suppression was not detected")
    g = read(out/"geometry.json")
    lower,upper = [body(out/"stl",g["parts"][k]) for k in (LOW,UP)]
    g1_identity(out,g,upper,lower,body(BASE/"stl",source()["parts"][FORE]),job)
    stand = g2_paid(out,g,upper,lower,u,l,job)
    nose_paid(l)
    colour_paid(u,l)
    g5_tenon(l,lower)
    witness(Roads(out,"P1"))
    cut_control(l)
    result = screen(l)
    fairing(out,l,result)
    lip = g6_nose(out,u)
    diff = differential(out,u)
    # Every long gap must either match C36 or be one of the five buried
    # colour partitions. A side ray alone cannot clear a new nose or keel.
    def whole(rows):
        return all(r["run"]<=5 or
                   (r["rays"]==0 and r["bed"]==23.96 and r["family"]=="WALL") or
                   (r["rays"]>=5 and tuple(r["gap_lines"]) in matched) for r in rows)
    rows = diff["P1U"]["intervals"]
    matched = {tuple(r["gap_lines"]) for r,c in
               zip((p for p in rows if p["rays"]>=5),diff["comparison"],strict=True)
               if "growth" in c and not c["fail"]}
    old = dict(lip["control"],rays=0)
    gate("G6 stitched P1U",whole(rows) and len(matched)==8,
         {"buried by side rays":whole([*rows,old]),"unmatched":whole([*rows,dict(old,rays=9)])},
         f"{len(rows)} intervals ≥4.80; {len(matched)} C36 doors, 0 new exterior >5.00; {UPPER_PIN}")
    top = g7_recipe(out,u,l,lower,upper)
    key = paid_key(out,SELECT["P1L"],job)
    g9_caps(out,u,l,job)
    save(out,"packed paths",dict(sha256=sha(job),lower=result["coverage"],
         doors=diff["comparison"],top=top["current"],nose=lip["current"],stand=stand,
         reference=key["reference"],sides=len(key["rows"]),upper=u.cost["sha256"]))


def install(out):
    d = read(out/"pack_manifest.json")
    log = read(out/"c37-gates.json")
    assert accepted(log,FINAL_COUNTS)
    assert sha(SRC)==JOB and sha(out/SRC.name)==d["pack_sha256"]==log["packed paths"]["measurements"]["sha256"]
    assert sha(out/"Boeing747.blend")==d["blend_sha256"]
    m = read(out/"sha256.json")
    old = read(BASE/"data/sha256.json")["installed"]
    assert all(sha(BASE/"stl"/n)==v for n,v in old.items())
    stale = set(old)-set(m["installed"])
    assert stale=={"Fuselage_Fore_5_Porcelain.stl","Fuselage_Fore_22_Porcelain.stl"},stale
    assert len(m["installed"])==90 and all(sha(out/"stl"/n)==v for n,v in m["installed"].items())
    files = {k:out/k for k in (SRC.name,"Boeing747.blend")}
    files.update({"views/"+k:out/"views"/k for k in FIGURES})
    files.update({"data/"+k+".json":out/(k+".json") for k in
                  ("geometry","sha256","c37-ledger","c37-gates","c37-inherited","pack_manifest")})
    pins = {k:sha(path) for k,path in files.items()}
    manifest = dict(files=pins,base="e847d32",base_pack_sha256=JOB,pack_sha256=d["pack_sha256"],
                    blend_sha256=d["blend_sha256"],cameras=read(out/"views/c37-cameras.json"),
                    plate_order=ORDER,kit_indices=list(range(1,10)),proof_indices=[10,11],
                    frozen_streams={n:r["index"] for n,r in stream_pins().items()},physical="NOT PASS")
    dump(out/"c37-manifest.json",manifest)
    files["data/c37-manifest.json"] = out/"c37-manifest.json"
    for n,v in m["installed"].items():
        if old.get(n)!=v:
            files["stl/"+n] = out/"stl"/n
    model = Path(__file__).resolve().parents[1]
    assert all(sha(model/"stl"/n)==v for n,v in m["frozen"].items())
    for k,path in files.items():
        shutil.copyfile(path,model/k)
        assert sha(path)==sha(model/k)
    for n in stale:
        (model/"stl"/n).unlink(missing_ok=True)
    print("Installed",len(files),"files; retired",sorted(stale))


if __name__=="__main__":
    assert sys.argv[2:] in ([],["--install"])
    (install if "--install" in sys.argv else main)(Path(sys.argv[1]).resolve())
