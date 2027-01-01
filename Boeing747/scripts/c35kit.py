"""Assemble the C35 print-only kit, without a combined-project re-slice.

python c35kit.py OUT [--shave]
--shave is *only* for L4.3 after the L4-out test fails. Both wings, the
blend and installed inventory then belong to run 3, never to run 4.
"""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import zipfile
from xml.etree import ElementTree as ET

import c31pack as pack
from c35pack import CFG, MAIN, SET, FROZEN, LIMITS, PLATES, WINGS, cli, read, sha
from c35paths import HELD, L3_WINGS, selected
import gcode_only

ORDER=("P1","P2","PW-R","PW-L","PE","P4","P5","PB-C35","PJ-T32","PJ-S31")
FROZEN_INDEX={"P2":2,"P4":4,"P5":5,"PJ-T32":6,"PJ-S31":7}
SI="Metadata/slice_info.config"
SEQ="Metadata/filament_sequence.json"
RELS="Metadata/_rels/model_settings.config.rels"
FILES=("plate_{}.gcode","plate_{}.gcode.md5","plate_{}.json","plate_{}.png",
       "plate_{}_small.png","plate_no_light_{}.png","top_{}.png","pick_{}.png")
GATES=("cad","belly","seam","skinR","skinL","fitR","fitL","bridgeR","bridgeL","cost")


def inventory(root):
    pins=read(root/"sha256.json")["installed"]
    return len(pins)==87 and all(sha(root/"stl"/k)==v for k,v in pins.items())


def evidence(root):
    lines=[]
    for job in GATES:
        rec=read(root/(job+"-gates.json"))
        group=rec["gates" if job=="cad" else "lines"]
        assert group
        lines.extend(group)
    return lines


def approved(lines,shave,l3=False):
    if not lines or not all(" / NEGATIVE CONTROL OK:" in s for s in lines):
        return False
    failed=[s.split(" FAIL ")[0] for s in lines if " FAIL " in s]
    if not shave:
        return all(" PASS " in s for s in lines)
    # L4.3 is not a general-purpose bypass. Only the two named gates on
    # the same outboard roof may fail, and the reference is pinned below.
    if l3:
        return set(failed)=={f"GATE G5 {s} out roof" for s in "RL"} and len(failed)==2
    bad={s for s in "RL" if f"GATE G5 {s} out L4" in failed}
    return bool(bad) and set(failed)==({"GATE G5 paired L4"}|
                                      {f"GATE G5 {s} out {k}" for s in bad for k in ("L4","roof")})


def sources(out,shave):
    old=out.parent/"run3"
    root=old if shave else out
    pair=read(out/"paired-gates.json")
    assert pair["negative"]==[False]*3 and len(pair["lines"])==1
    lines=evidence(out)+pair["lines"]
    assert approved(lines,shave) and not approved(lines,not shave)
    assert not approved(lines+["GATE G6 kit FAIL / NEGATIVE CONTROL OK: synthetic"],shave)
    assert not approved([lines[0].replace("NEGATIVE CONTROL OK","CONTROL BROKEN"),*lines[1:]],shave)
    if shave:
        assert approved(evidence(old),True,True)
    for side in "RL":
        r=read(out/f"bridge{side}-gates.json")
        assert r["out_l4"]["faults"]==[False]*3
        assert any(f"G5 {side} out L4 " in s for s in r["lines"])
    assert inventory(root)
    verify=(root/"blend-check.txt").read_text().splitlines()
    assert len(verify)==5 and all("PASS / NEGATIVE CONTROL OK" in s for s in verify)
    assert all((root/"views"/n).is_file() for n in
               ("01-PW-R.jpg","02-underside.jpg","03-root-joint.jpg","04-PE.jpg"))
    pins=read(old/"cost-gates.json")["costs"]
    costs=read(root/"cost-gates.json")["costs"]
    refs={}
    for k,name in enumerate(ORDER,1):
        if name in PLATES:
            path=selected(root,name)
            src=1
            assert sha(path.parent/"input.3mf")==read(path.parent/"recipe.json")["project"]
            if name in HELD:
                assert costs[name]["sha256"]==HELD[name] and sha(path)==sha(selected(old,name))
            if name in WINGS:
                assert (costs[name]["sha256"]==L3_WINGS[name])==shave
        else:
            path,src=FROZEN,FROZEN_INDEX[name]
        if shave or name not in WINGS:
            assert costs[name]==pins[name]
        with zipfile.ZipFile(path) as z:
            data=z.read(f"Metadata/plate_{src}.gcode")
            assert pack.sha(data)==costs[name]["sha256"]
            assert hashlib.md5(data).hexdigest()==z.read(f"Metadata/plate_{src}.gcode.md5").decode().strip().lower()
        refs[k]=(path,src)
    print("GATE PACK preflight PASS / NEGATIVE CONTROL OK: opposite selection, unrelated failure, broken control")
    return refs,costs,root


def plate(doc,key,k):
    p,=[p for p in doc.findall("plate") if p.find(f"metadata[@key='{key}']").get("value")==str(k)]
    return p


def xml(e):
    return ET.tostring(e,encoding="utf-8",xml_declaration=True)


def assemble(refs,target,order=ORDER,template=1):
    # Use a model-bearing source (P2 when P1 is already stripped).
    # Its transient CAD/instances are removed by gcode_only.
    with zipfile.ZipFile(refs[template][0]) as z:
        files={n:z.read(n) for n in z.namelist() if not n.startswith("Metadata/")}
        cfg=ET.fromstring(z.read(CFG))
        si=ET.fromstring(z.read(SI))
        proc=json.loads(z.read(SET))
    for doc in (cfg,si):
        for p in doc.findall("plate"):
            doc.remove(p)
    for a in cfg.findall("assemble"):
        cfg.remove(a)
    towers=("wipe_tower_x","wipe_tower_y")
    for key in towers: proc[key]=[]
    seq={}
    rels=ET.Element("Relationships",xmlns="http://schemas.openxmlformats.org/package/2006/relationships")
    for k,(path,i) in refs.items():
        with zipfile.ZipFile(path) as z:
            src=plate(ET.fromstring(z.read(CFG)),"plater_id",i)
            for m in src.findall("model_instance"):
                src.remove(m)
            fields={m.get("key"):m for m in src.findall("metadata")}
            fields["plater_id"].set("value",str(k))
            fields["plater_name"].set("value",order[k-1])
            for key,m in fields.items():
                if key.endswith("_file"):
                    m.set("value",m.get("value").replace(f"_{i}.",f"_{k}."))
            cfg.append(src)
            info=plate(ET.fromstring(z.read(SI)),"index",i)
            info.find("metadata[@key='index']").set("value",str(k))
            if order[k-1]=="PB-C35":
                # P1 and its cropped coupon both inherit 835. The coupon
                # has no G-code labels, so assign a unique metadata id.
                ob,=info.findall("object")
                assert ob.get("name")=="PB-C35"
                assert pack._gc_labels(z.read("Metadata/plate_1.gcode"))==dict(header=None,starts=[])
                ob.set("identify_id","1835")
            si.append(info)
            seq[f"plate_{k}"]=json.loads(z.read(SEQ))[f"plate_{i}"]
            settings=json.loads(z.read(SET))
            for key in towers: proc[key].append(settings[key][i-1])
            for fmt in FILES:
                files["Metadata/"+fmt.format(k)]=z.read("Metadata/"+fmt.format(i))
        ET.SubElement(rels,"Relationship",Target=f"/Metadata/plate_{k}.gcode",Id=f"rel-{k}",
                      Type="http://schemas.bambulab.com/package/2021/gcode")
    files.update({CFG:xml(cfg),SI:xml(si),RELS:xml(rels),SEQ:json.dumps(seq).encode(),
                  SET:json.dumps(proc,indent=2).encode()})
    with zipfile.ZipFile(target,"x",zipfile.ZIP_DEFLATED) as z:
        for name,b in files.items():
            z.writestr(zipfile.ZipInfo(name),b,compress_type=zipfile.ZIP_DEFLATED)


def stripped(path):
    with zipfile.ZipFile(path) as z:
        main=ET.fromstring(z.read(MAIN))
        cfg=ET.fromstring(z.read(CFG))
        return (not any(n.startswith("3D/Objects/") for n in z.namelist())
                and not any(e.tag.split("}")[-1] in ("object","item") for e in main.iter())
                and not any(e.tag in ("object","model_instance","assemble") for e in cfg.iter()))


def audit(job,refs,costs,order=ORDER,kit_count=7,limits=LIMITS):
    raw=pack.read_plates(job)
    ids=pack.read_ids(job)
    labels=pack._si_plates(ids["si"])
    ms=pack._ms_plates(ids["ms"])
    def match(rows):
        return (set(rows)==set(refs)==set(labels)==set(ms) and
                all(r["md5_ok"] and r["sha"]==costs[order[k-1]]["sha256"] and
                    ms[k]["gcode_file"]==f"Metadata/plate_{k}.gcode" for k,r in rows.items()))
    assert match(raw) and not match(dict(list(raw.items())[1:]))
    assert all(not match({**raw,k:{**raw[k],"sha":"fault"}}) and
               not match({**raw,k:{**raw[k],"md5_ok":False}}) for k in refs)
    def valid(labels):
        seen=set()
        for k,names in labels.items():
            values=sorted(names.values())
            if not values or len(set(values))!=len(values) or seen.intersection(values): return False
            seen.update(values)
            gc=ids["gc"][k]
            if gc["header"] is None:
                if len(values)!=1 or gc["starts"]: return False
            elif values!=gc["header"] or values!=gc["starts"]: return False
        return True
    assert valid(labels) and not valid({**labels,kit_count+1:labels[1]})
    with zipfile.ZipFile(job) as z:
        assert stripped(job) and z.testzip() is None and len(set(z.namelist()))==len(z.namelist())
        targets=[r.get("Target") for r in ET.fromstring(z.read(RELS))]
        assert targets==["/"+ms[k]["gcode_file"] for k in refs]
        cfg=ET.fromstring(z.read(CFG))
        sequence=json.loads(z.read(SEQ))
        assert len(sequence)==len(refs)
        for k,(path,i) in refs.items():
            pl=plate(cfg,"plater_id",k)
            assert pl.find("metadata[@key='plater_name']").get("value")==order[k-1]
            assert all(m.get("value") in z.namelist() for m in pl.findall("metadata")
                       if m.get("key").endswith("_file"))
            with zipfile.ZipFile(path) as src:
                assert all(z.read("Metadata/"+f.format(k))==src.read("Metadata/"+f.format(i)) for f in FILES)
                assert sequence[f"plate_{k}"]==json.loads(src.read(SEQ))[f"plate_{i}"]
    rows=pack.manifest_of(raw)
    for k,row in rows.items():
        name=row["name"]=order[k-1]
        row["changes"]=row["changes_j7"]
        assert all(row[key]==value for key,value in costs[name].items())
    def totals(count):
        return {key:round(sum(rows[k][key] for k in range(1,count+1)),2)
                for key in ("seconds","grams","seeded","changes")}
    kit=totals(kit_count)
    assert kit==costs["kit"] and totals(kit_count+1)!=kit
    for key,cap in limits.items():
        r=costs[key]
        assert all(r[n]<=v for n,v in zip(("seconds","grams","seeded"),cap) if v is not None)
    print(f"GATE PACK streams PASS / NEGATIVE CONTROL OK: {len(order)} SHA/MD5/preview sets, labels, kit; "
          "missing plate, SHA/MD5 edits, duplicate ID, coupon in kit")
    return rows,kit,totals(len(order))


def main(out,shave):
    refs,costs,root=sources(out,shave)
    job=out/"Boeing747.gcode.3mf"
    assert not job.exists()
    with tempfile.TemporaryDirectory(dir=out) as temp:
        envelope=Path(temp)/"transport.3mf"
        target=Path(temp)/job.name
        assemble(refs,envelope)
        gcode_only.main(envelope,target)
        assert stripped(target) and not stripped(envelope)
        print("GATE PACK model-free PASS / NEGATIVE CONTROL OK: P1 model envelope rejected")
        rows,kit,total=audit(target,refs,costs)
        target.replace(job)
    data=dict(pack=job.name,pack_sha256=sha(job),plates=rows,kit=kit,all_plates=total,
              selection="L4.3 run3 shave" if shave else "L4 chamfer",
              installed=root.name,blend_sha256=sha(root/"Boeing747.blend"),
              gates_ok=not shave,controls_broken=False,physical="NOT PASS")
    (out/"pack_manifest.json").write_text(json.dumps(data,indent=1))
    print(data["selection"],data["pack_sha256"],cli.hms(kit["seconds"]),kit,total)


if __name__=="__main__":
    assert sys.argv[2:] in ([],["--shave"])
    main(Path(sys.argv[1]).resolve(),"--shave" in sys.argv)
