"""C33 AM7, pack saved FB1 and six frozen streams. Usage: RUN AIR OUT.

The assembled, shifted project supplies a unique Studio namespace for
all 20 objects. Take each actual sliced object (mesh, transform, settings,
previews) from its qualified plate. Rebase only resource IDs and single-
plate origins. Check world coordinates, topology and settings on readback.
"""
import json
from pathlib import Path
import re
import sys
import zipfile

import numpy as np
import c31m3f as X
import c31pack as P
import c32verify as V
from c32kit import MAIN,CFG,PROJECT,structure
from c32split import PINS
from c32installed import hashes
from c32base import BASE
import upright_travel as travel
import c32live as live

FB1="fe3c80c0a44edee53830f5cf1c6c64f4575ecab9fcadd659ae87fc35991b66f5"
PINNED={2:PINS[2],4:PINS[4],7:PINS[7],
        1:"cef765f3bf4b4698403fb4399a745cdf05b799c9378d8e7063fd2bdcb3284fc7",
        3:FB1,
        5:"c706863d455030363956886fcc3c1dbb0b78a66afa25fece613f29acbbbd2ae1",
        6:"1cfe48bf9a4e80dcac54c48864d7a655aeccf24c992c327c77bb6467d47f4047"}


def j(p):
    return json.loads(p.read_text())


def frame(project,refs,out):
    def find(text,tag,oid):
        expr=fr'<{tag} id="{oid}"[^>]*>.*?</{tag}>'
        block,=re.findall(expr,text,re.S)
        return block
    def matrix(text,t):
        value=" ".join(map(str,t.ravel()))
        result,count=re.subn('transform="[^"]+"',f'transform="{value}"',text)
        assert count==1
        return result
    def one(text,old,new):
        assert text.count(old)==1
        return text.replace(old,new)
    with zipfile.ZipFile(project) as z:
        files={k:z.read(k) for k in z.namelist()}
    rel="Metadata/_rels/model_settings.config.rels"
    with zipfile.ZipFile(refs[2][0]) as baseline:
        files[rel]=baseline.read(rel)
        files[PROJECT]=baseline.read(PROJECT)
    cfg=files[CFG].decode()
    model=files[MAIN].decode()
    settings=json.loads(files[PROJECT])
    for k,(src,number) in sorted(refs.items()):
        plated={o["name"]:o for o in X.plate_objects(src,number)}
        layout=X.plate_objects(project,k)
        assert set(plated)=={o["name"] for o in layout}
        with zipfile.ZipFile(src) as z:
            source=z.read(CFG).decode()
            pro=json.loads(z.read(PROJECT))
            for field in ("wipe_tower_x","wipe_tower_y"):
                assert settings[field][k-1]==pro[field][number-1]
            assert settings["prime_tower_width"]==pro["prime_tower_width"]
            for tag in ("plate_no_light_","pick_","top_"):
                files[f"Metadata/{tag}{k}.png"]=z.read(f"Metadata/{tag}{number}.png")
            for dst in layout:
                origin=plated[dst["name"]]
                oid=dst["oid"]
                meta=find(source,"object",origin["oid"])
                meta=one(meta,f'<object id="{origin["oid"]}"',f'<object id="{oid}"')
                obj=find(model,"object",oid)
                updated=obj
                ids={}
                for a,b in zip(origin["comps"],dst["comps"],strict=True):
                    assert a["subtype"]==b["subtype"]
                    ids[a["cid"]]=b["cid"]
                    s=find(z.read(a["path"]).decode(),"object",a["cid"])
                    text=files[b["path"]].decode()
                    d=find(text,"object",b["cid"])
                    mesh=lambda t:re.search(r"<mesh>.*?</mesh>",t,re.S)[0]
                    files[b["path"]]=one(text,d,one(d,mesh(d),mesh(s))).encode()
                    comp,=re.findall(fr'<component [^>]*objectid="{b["cid"]}"[^>]*/>',obj)
                    updated=one(updated,comp,matrix(comp,a["T"]))
                meta=re.sub(r'<part id="(\d+)"',lambda m:f'<part id="{ids[m[1]]}"',meta)
                cfg=one(cfg,find(cfg,"object",oid),meta)
                model=one(model,obj,updated)
                item,=re.findall(fr'<item objectid="{oid}"[^>]*/>',model)
                t=origin["T"].copy()
                if number!=k:
                    t[3]+=X.plate_origin(7,k)
                model=one(model,item,matrix(item,t))
            # The unsliced project lacks the per-plate filament maps
            # and gcode references. Copy them from the selected job.
            def plate(txt,i):
                row,=[m for m in re.findall("<plate>.*?</plate>",txt,re.S)
                      if f'key="plater_id" value="{i}"' in m]
                return row
            target=plate(cfg,k)
            tag=plate(source,number)
            maps=re.findall(r'<metadata key="filament_(?:volume_)?maps" [^>]+/>',tag)
            assert len(maps)==2
            vals="\n    ".join(maps+[f'<metadata key="gcode_file" value="Metadata/plate_{k}.gcode"/>'])
            cfg=one(cfg,target,one(target,'<metadata key="gcode_file" value=""/>',vals))
    files[CFG]=cfg.encode()
    files[MAIN]=model.encode()
    with zipfile.ZipFile(out,"x",zipfile.ZIP_DEFLATED) as z:
        for key,value in files.items():
            z.writestr(key,value)
    structure(out)


def live_gear(src,record):
    """Re-solve from the actual selected stream. The old log is not proof."""
    def gate(label,ok,fault,detail):
        if not ok or fault:
            raise ValueError(f"C09 {src.name} {label}: {detail}")
        print(f"GATE PREFLIGHT {src.name} {label} PASS / NEGATIVE CONTROL OK: {detail}",flush=True)
    meta,roads=live.P.read(src)
    measured=live.validate(src,meta,roads,gate)
    # Compare the exact preflight snapshot as well as validate's readback.
    # Neither a stale in-memory record nor a swapped file may pass.
    if not live.same_payload(travel.bound(src,record),measured):
        raise ValueError("C09: preflight travel differs from live replay: "+src.name)


def preflight(root,air,kit,proof):
    for group,path,n in (("native",root/"native/stl",78),("installed",kit/"stl",87)):
        expected=j(root/"frozen.json")[group]
        assert len(expected)==n and hashes(path)==expected
        key=next(iter(expected))
        raw=(path/key).read_bytes()
        assert P.sha(raw[:-1]+bytes([raw[-1]^1]))!=expected[key]
        print(f"GATE PREFLIGHT {group} SHA PASS / NEGATIVE CONTROL OK: {n}, one byte on {key}")
    checks=[root/"junction.txt",root/"carry.txt",root/"installed/chin.txt",root/"installed/under.txt",
            air/"b8.txt",proof/"fb1.txt",
            kit/"installed.txt",kit/"blend-check.txt",proof/"drift-all.txt",proof/"balance.txt"]
    for name in ("p5","pjt"):
        src=root/name
        checks.append(src/"gates.txt")
        text=checks[-1].read_text()
        assert all(f"GATE AM41({x})" in text for x in "abcd")
        assert all(f"GATE C09b {x} PASS / NEGATIVE CONTROL OK" in text for x in ("full replay","stance"))
        assert text.count("AM45 strap PASS / NEGATIVE CONTROL OK")==4
        for key in ("deposition","travel","roadcheck","c32a"):
            record=j(src/(key+".json"))
            units=travel.bound(src,record)
            assert len(units)==4+int(key=="roadcheck" and name=="p5")
            if key=="travel":
                live_gear(src,record)
    am7=j(air/"am7.json")
    assert am7["sha"]==P.read_plates(air/"air/p3.gcode.3mf")[3]["sha"]==FB1
    assert len(am7["gates"])==9 and all(" PASS / NEGATIVE CONTROL OK" in s for s in am7["gates"])
    counts=(11,98,2,4,18,33,13,5,4,1,84,78)
    for path,n in zip(checks,counts,strict=True):
        lines=[s for s in path.read_text().splitlines() if s.startswith("GATE")]
        assert len(lines)==n and all(" PASS / NEGATIVE CONTROL OK" in s for s in lines),path
    assert j(proof/"g4b.json")["gate"]["ok"]
    assert "SURR-SET SUMMARY: PASS" in (proof/"settings.txt").read_text()
    assert "G-KEY-1WAY SUMMARY: PASS (0 failing gate/control lines)" in (proof/"oneway.txt").read_text()
    assert re.search(r"^KITSEAM SUMMARY: \d+ gates, \d+ controls, bad 0$",(proof/"live.txt").read_text(),re.M)
    lines=j(proof/"seam.json")["lines"]
    for token in ("GATE KIT G5-sup AM25","CONTROL C04(a) predecessor KIT","CONTROL C04(a) predecessor PJS31",
                  "GATE PJS31 G5-sup","GATE KIT G5-RELIEF-BRIDGE"):
        assert any(s.startswith(token) for s in lines),token
    assert all(": PASS" in s for s in lines if s.startswith("GATE"))
    assert all("NEGATIVE CONTROL OK" in s for s in lines if s.startswith("CONTROL"))
    for dy in (1.05,-1.05):
        assert any(s.startswith("CONTROL KIT L-c3'") and f"{dy:+.2f} in y" in s for s in lines)
    assert any(j(air/"air/slice_c31.json")["slices"]["1"]["sha256"] in s and
               s.startswith("GATE KIT G5-sup AM25") for s in lines)
    V.residual(kit)


def pack(root,air,out):
    kit=root/"kit2"
    bal=root/"balance"
    proof=root/"proof"
    preflight(root,air,kit,proof)
    old=BASE/"Boeing747.gcode.3mf"
    refs={k:(old,k) for k in (2,4,7)}
    refs.update({1:(air/"air/p1.gcode.3mf",1),3:(air/"air/p3.gcode.3mf",3),
                 5:(root/"p5/upright.gcode.3mf",1),6:(root/"pjt/upright.gcode.3mf",1)})
    P.NAMES[6]="PJ-T32 captive main proof"
    P.CAPS.update({1:(39300,285,199),3:(17909,99.14,105),5:(9000,36,55)})
    pins={int(k):v["sha256"] for k,v in j(bal/"slice_c31.json")["slices"].items()}
    assert pins==PINNED
    rows={k:P.read_plates(src)[n] for k,(src,n) in refs.items()}
    man=P.manifest_of(rows)
    assert P.g_bytes(rows,pins)[0] and P.g_plates(rows)[0] and P.g_caps(man)[0]
    for i,field in enumerate(("seconds","grams","seeded")):
        for k in refs:
            assert not P.g_caps({**man,k:{**man[k],field:P.CAPS[k][i]+1}})[0]
        # With AM7's P3 ceiling the sum of individual time limits is
        # 391 seconds below the kit cap. Exercise actual excess, not a
        # legal at-limit vector. c33bridge also tests kit totals alone.
        full={k:{**m,field:P.CAPS[k][i]} for k,m in man.items()}
        total=sum(full[k][field] for k in P.KIT_PLATES)
        if total<=P.KIT_CAP[i]:
            assert P.g_caps(full)[0]
            full[3][field]+=P.KIT_CAP[i]+1-total
        assert not P.g_caps(full)[0]
    print("GATE C33 caps PASS / NEGATIVE CONTROL OK:",P.g_caps(man)[1],"; all per-plate and kit excesses")
    project=air/"p3dy.3mf"
    work=out.with_name(out.name+"-frame.3mf")
    frame(project,refs,work)
    sys.argv=[__file__,str(project),str(out),"--assemble",str(work),"--prior",str(old)]
    for k,(src,n) in refs.items():
        sys.argv+=["--ref",f"{k}={src}:{n}"]
    try:
        P.main()
    except SystemExit as e:
        if e.code: raise
    job=out/"Boeing747.gcode.3mf"
    structure(job)
    V.verify(out,refs,pins)
    V.layout(job,bal,out/"slice_c31.json")
    log=j(out/"slice_c31.json")
    log["packed_plates"]=j(out/"pack_manifest.json")["plates"]
    (out/"slice_c31.json").write_text(json.dumps(log,indent=1))


if __name__=="__main__":
    pack(*(Path(p).resolve() for p in sys.argv[1:]))
