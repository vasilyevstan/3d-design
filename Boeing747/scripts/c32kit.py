"""C32 Part A. Pack the two qualified gear slices into the 6118e3d layout.

Usage: c32kit.py INSTALLED GEAR BALANCE OUT REF OLD_P3_CONTROL
No re-slice. Old plate streams, assemblies, modifiers, profile and wipe-tower
coordinates remain the Studio archive's own. The new single-plate projects
bring all their parts, metadata, source transforms and slice information.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET
import json,os,re,subprocess,sys,zipfile
import numpy as np
import c31pack as P
import c31m3f as X
import c32verify as K
from c32split import PINS,ORIGINAL,BASE,j

MAIN="3D/3dmodel.model"
CFG="Metadata/model_settings.config"
REL="3D/_rels/3dmodel.model.rels"
CUT="Metadata/cut_information.xml"
PROJECT="Metadata/project_settings.config"


def container(base,refs,output):
    """Replace the two sets of gear objects, not just the G-code.
    Bambu UUID prefixes encode the model ordinal, component or item.
    Keep all old plate IDs; the two original PJ-S31 assemblies stay intact.
    """
    with zipfile.ZipFile(base) as z:
        files={k:z.read(k) for k in z.namelist()}
    mdl=files[MAIN].decode()
    cfg=files[CFG].decode()
    pro=json.loads(files[PROJECT])
    def blocks(text,tag,empty=False):
        return re.findall(r"<"+tag+r"\b[^>]*"+(r"/>" if empty else r">.*?</"+tag+r">"),text,re.S)
    def swap(text,old,new):
        a,b=text.index(old[0]),text.index(old[-1])+len(old[-1])
        assert "".join(text[a:b].split())=="".join("".join(old).split())
        return text[:a]+"\n  ".join(new)+text[b:]
    roots,items,settings,plates=blocks(mdl,"object"),blocks(mdl,"item",True),blocks(cfg,"object"),blocks(cfg,"plate")
    assert len(roots)==len(items)==len(settings)==31 and len(plates)==7
    oldids={int(o["oid"]) for k in (5,6) for o in X.plate_objects(base,k)}
    assert oldids=={int(re.search(r'<object id="(\d+)"',b)[1]) for b in roots[9:29]}
    added,build,meta,labels=[],[],[],[]
    ordinal,offset=9,38
    for k in (5,6):
        src,num=refs[k]
        assert num==1
        with zipfile.ZipFile(src) as z:
            model=z.read(MAIN).decode()
            config=z.read(CFG).decode()
            ps=json.loads(z.read(PROJECT))
            for key in ("wipe_tower_x","wipe_tower_y"):
                assert pro[key][k-1]==ps[key][0]
            assert pro["prime_tower_width"]==ps["prime_tower_width"]
            for prefix in ("top","pick","plate_no_light"):
                files[f"Metadata/{prefix}_{k}.png"]=z.read(f"Metadata/{prefix}_1.png")
            # IDs for mesh resources and assemblies share a namespace, not
            # the separate G-code label namespace in model_instance.
            def renumber(s):
                return re.sub(r'\b(id|objectid)="(\d+)"',
                              lambda m:f'{m[1]}="{int(m[2])+offset}"',s)
            rows=X.plate_objects(src,1)
            for i,(o,m,b,c) in enumerate(zip(rows,blocks(model,"object"),blocks(model,"item",True),
                                                blocks(config,"object"),strict=True),1):
                ordinal+=1
                oid=int(o["oid"])
                assert f'<object id="{oid}"' in m and f'<object id="{oid}"' in c
                assert f'<item objectid="{oid}"' in b and len({q["path"] for q in o["comps"]})==1
                path=o["comps"][0]["path"]
                target=f"3D/Objects/object_{ordinal}.model"
                assert path==f"3D/Objects/object_{i}.model"
                def uuids(s):
                    return s.replace(f'p:UUID="{i:04x}',f'p:UUID="{ordinal:04x}')
                # Never reserialize vertex or triangle floats.
                files[target]=uuids(renumber(z.read(path).decode())).encode()
                m=uuids(renumber(m)).replace(path,target)
                m=m.replace(f'p:UUID="{i:08x}-',f'p:UUID="{ordinal:08x}-')
                added.append(m)
                meta.append(renumber(c))
                xyz=o["T"][3]+X.plate_origin(7,k)
                assert np.array_equal(o["T"][:3],np.eye(3))
                mat="1 0 0 0 1 0 0 0 1 "+" ".join("%.12g"%x for x in xyz)
                b=re.sub(r'transform="[^"]+"',f'transform="{mat}"',renumber(b))
                build.append(b.replace(f'p:UUID="{oid:08x}-',f'p:UUID="{oid+offset:08x}-'))
            label,=blocks(config,"plate")
            label=label.replace('key="plater_id" value="1"',f'key="plater_id" value="{k}"')
            label=re.sub(r'(key="object_id" value=")(\d+)"',lambda m:m[1]+str(int(m[2])+offset)+'"',label)
            labels.append(re.sub(r'_1\.(gcode|png)',lambda m:f"_{k}."+m[1],label))
            offset+=max(int(o["oid"]) for o in rows)
    assert ordinal==18 and offset==79
    mdl=swap(swap(mdl,roots[9:29],added),items[9:29],build)
    cfg=swap(swap(cfg,settings[9:29],meta),plates[4:6],labels)
    # Only resource paths need compaction; keep the proof's original IDs.
    for i in (19,20):
        prev,dst=[f"3D/Objects/object_{q}.model" for q in (i+11,i)]
        files[dst]=files[prev]
        mdl=mdl.replace(prev,dst)
    for i in range(21,32): del files[f"3D/Objects/object_{i}.model"]
    files[MAIN],files[CFG]=mdl.encode(),cfg.encode()
    for member,tag,empty in ((REL,"Relationship",True),(CUT,"object",False)):
        txt=files[member].decode()
        rows=blocks(txt,tag,empty)
        assert len(rows)==31
        files[member]=swap(txt,rows[20:],[]).encode()
    with zipfile.ZipFile(output,"x",zipfile.ZIP_DEFLATED) as z:
        for key,data in files.items(): z.writestr(key,data)


def structure(job):
    with zipfile.ZipFile(job) as z:
        assert not z.testzip() and len(z.namelist())==len(set(z.namelist()))
        model=z.read(MAIN).decode()
        resources={q.get("Target")[1:] for q in ET.fromstring(z.read(REL))}
        paths=set(re.findall('p:path="/([^"]+)"',model))
        actual={p for p in z.namelist() if p.startswith("3D/Objects/")}
        uuids=re.findall('p:UUID="([^"]+)"',model)
        for key in actual: uuids+=re.findall('p:UUID="([^"]+)"',z.read(key).decode())
        n=len(ET.fromstring(z.read(CUT)).findall("object"))
        def ok(a,u):
            return len(a)==n==20 and a==resources==paths and len(set(u))==len(u)
        assert ok(actual,uuids) and not ok(actual-{sorted(actual)[0]},uuids) and not ok(actual,uuids+uuids[:1])
        print(f"GATE AM34 3MF references PASS / NEGATIVE CONTROL OK: {n} object files, {len(uuids)} UUIDs; deleted resource / duplicate UUID")


def pack(kit,gear,bal,out,ref,oldp3):
    os.environ.update(C31_BASE_GEO=str(kit/"geometry.json"),C31_K="1.25",C32_WING="0")
    base=BASE/"Boeing747.gcode.3mf"
    for f,count in ((gear/"p5/gates.txt",84),(gear/"pjt/gates.txt",78),(kit/"installed.txt",13),
                    (kit/"blend-check.txt",5),(kit/"matched.txt",2),(kit/"split.txt",23)):
        lines=[s for s in f.read_text().splitlines() if s.startswith("GATE")]
        assert len(lines)>=count and all("PASS / NEGATIVE CONTROL OK" in s for s in lines),f
    assert "PASS / NEGATIVE CONTROL OK" in j(bal/"cg.json")["gate"]
    assert all("GATE AM41("+k+")" in (gear/name/"gates.txt").read_text()
               for name in ("p5","pjt") for k in "abcd")
    for name in ("p5","pjt"):
        checks=(gear/name/"gates.txt").read_text()
        assert all(f"GATE C09b {test} PASS / NEGATIVE CONTROL OK" in checks for test in ("full replay","stance"))
        assert checks.count("AM45 strap PASS / NEGATIVE CONTROL OK")==4
    assert all("GATE AM42 "+key+" PASS / NEGATIVE CONTROL OK" in (kit/"split.txt").read_text()
               for key in ("installed","p5 mesh","pjt mesh","p5 roads","pjt roads"))
    import upright_travel as travel
    for name in ("p5","pjt"):
        src=gear/name
        for key in ("deposition","travel","roadcheck","c32a"):
            units=travel.bound(src,j(src/(key+".json")))
            assert len(units)==4+int(key=="roadcheck" and name=="p5")
    refs={k:(base,k) for k in ORIGINAL}
    refs.update({5:(gear/"p5/upright.gcode.3mf",1),6:(gear/"pjt/upright.gcode.3mf",1)})
    P.NAMES[6]="PJ-T32 captive mains"
    P.CAPS[5]=(9000,36,55)
    rows=P.read_plates(base)
    for k in (5,6): rows[k]=P.read_plates(refs[k][0])[1]
    man=P.manifest_of(rows)
    assert P.g_bytes(rows,PINS)[0] and P.g_plates(rows)[0] and P.g_caps(man)[0]
    assert all(j(bal/"slice_c31.json")["slices"][str(k)]["sha256"]==PINS[k] for k in PINS)
    for k in range(1,8):
        for field,cap,more in zip(("seconds","grams","seeded"),P.CAPS[k],(60,1,1)):
            fault={**man,k:{**man[k],field:cap+more}}
            assert not P.g_caps(fault)[0]
    for field in ("seconds","grams","seeded"):
        idx=("seconds","grams","seeded").index(field)
        fault={k:{**v,field:P.CAPS[k][idx]} for k,v in man.items()}
        assert not P.g_caps(fault)[0]
    print("GATE AM36 PASS / NEGATIVE CONTROL OK:",P.g_caps(man)[1],"; +1 min/g/change on each plate; kit all at individual caps")
    work=out.with_name(out.name+"-layout.3mf")
    container(base,refs,work)
    sys.argv=[__file__,str(base),str(out),"--assemble",str(work),"--prior",str(base)]
    for k,(src,n) in sorted(refs.items()): sys.argv+=["--ref",f"{k}={src}:{n}"]
    try: P.main()
    except SystemExit as e:
        if e.code: raise
    job=out/"Boeing747.gcode.3mf"
    structure(job)
    K.verify(out,refs,PINS)
    sj=out/"slice_c31.json"
    K.layout(job,bal,sj)
    log=j(sj)
    log["packed_plates"]=j(out/"pack_manifest.json")["plates"]
    sj.write_text(json.dumps(log,indent=1))
    def check(n,*args):
        proc=subprocess.run([sys.executable,"-B","-W","ignore",Path(__file__).with_name(n+".py"),*args],
                            text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (out/(n+".txt")).write_text(proc.stdout)
        return proc
    with ThreadPoolExecutor(5) as pool:
        tests=[
            pool.submit(check,"c31g1g14",job,sj,out/"bed.json","--old-p3="+str(oldp3)),
            pool.submit(check,"c31settingsdiff",job,base,out/"settings.json","--plates=1,2,3,4,7"),
            pool.submit(check,"c31g4b",job,job,sj,"--windows","--out="+str(out/"g4b.json")),
            pool.submit(check,"c31windows",kit,ref/"c28geo.json",ref/"c31b",out/"windows.json",job,sj),
            pool.submit(check,"c31standg",kit,sj,bal/"cg.json",job,out/"stand.json")]
        for t in tests: print(t.result().stdout,flush=True)
        for t in tests: t.result().check_returncode()
    assert P.sha(job.read_bytes())==j(out/"pack_manifest.json")["pack_sha256"]
    print("AM44 packing and all replays complete:",P.sha(job.read_bytes()))


if __name__=="__main__": pack(*(Path(a).resolve() for a in sys.argv[1:]))
