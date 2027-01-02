"""L15: place existing C35 wing and C36 tail project objects; slice only PG."""
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
import trimesh

import c35pack as wing
import c36slice as pt
from c35pack import BASE, CFG, MAIN, NS, SET, X, cli, meta, read, sha, xml

SOURCE = "c99a44a0db80b50381b2ff0d4c40b2ff60c88c34f2e5919bfcf30312e029f9a0"
NAMES = ("Wing_L","Tail_R","Tail_L","Wing_R")
LABELS = {k:3801+i for i,k in enumerate(NAMES)}
DY = dict(zip(NAMES,(-76.,73.,73.,8.)))
TITLE = "PG — grey set (PW-R, PW-L, PT)"
LEDGER = read(BASE/"data/c37-ledger.json")["plates"]


def write(p,data):
    p.write_text(json.dumps(data,indent=1,allow_nan=False,
                 default=lambda x:x.tolist())+"\n")


def original(out):
    path = out.parents[1]/"6831266.3mf"
    if not path.exists():
        path = BASE/"Boeing747.gcode.3mf"
    assert sha(path)==SOURCE
    return path


def settings(out):
    if out.name=="run1":
        return dict(dy=DY,seconds=8,flush=1)
    assert out.name=="run2"
    prev = out.parent/"run1"
    report = read(prev/"gates.json")
    assert report["archive"]==sha(prev/"sliced.3mf")
    failed = set(report["failed"])
    # A second, non-remediable failure grants no additional change.
    assert failed.intersection({"G-ID","G-SPD","G-SPACE"})
    assert not failed-{"G-ID","G-SPD","G-SPACE","G-BRIM"}
    if "G-ID" in failed:
        assert report["support_purge"]
    shifts = DY.copy()
    if "G-SPACE" in failed:
        for name,delta in report["space"]["corrections"].items():
            shifts[name] += delta
    return dict(dy=shifts,seconds=10 if "G-SPD" in failed else 8,flush=int("G-ID" not in failed))


def singles(out):
    """Recover the original component meshes, in their own local frames.
    No mesh generation, and no Studio invocation on these three projects.
    """
    src = out.parent/"c33-project.3mf"
    assert sha(src)==pt.PINSRC
    pins = read(BASE/"data/sha256.json")["installed"]
    assert len(pins)==90 and all(sha(BASE/"stl"/n)==h for n,h in pins.items())
    kit = out/"inputs"
    kit.mkdir(exist_ok=True)
    for name,srcfile in (("stl",BASE/"stl"),("geometry.json",BASE/"data/geometry.json")):
        if not (kit/name).exists():
            (kit/name).symlink_to(srcfile)
    g = read(kit/"geometry.json")
    proc = dict(layer_height="0.16",initial_layer_print_height="0.20")
    for side in "LR":
        key,name = "PW-"+side,"Wing_"+side
        rec = read(BASE/"data/c35-ledger.json")["plates"][key]["recipe"]
        rot,t = wing.pose(side)
        assert np.array_equal(rot,rec["rot"]) and np.array_equal(t,rec["offset"])
        slots,_ = X.kit_slots(kit,name)
        tags,paint = wing.paint(trimesh.Trimesh(*slots[3],process=False),g,side)
        assert paint==rec["paint"] and len(paint["tabs"])==4
        parts = {j:(slots[k][0]@rot.T+t,slots[k][1]) for j,k in enumerate((3,1))}
        rows = {name:(name,rec["settings"],parts)}
        if not (kit/key).exists():
            pt.write_project(kit/key,src,key,"primary",3,rows,None,rec,[],
                             paint=[tags,None],process=proc)
    k,rows,profile,layout = pt.tails(kit,g,False)
    assert json.loads(json.dumps(layout))==read(BASE/"data/c36-ledger.json")["plates"]["PT"]["recipe"]["layout"]
    if not (kit/"PT").exists():
        pt.write_project(kit/"PT",src,"PT","primary",k,rows,profile,layout,[],process=proc)
    return {n:kit/n/"input.3mf" for n in ("PW-L","PT","PW-R")}


def pg_project(out):
    from c38gates import preflight
    src = original(out)
    opts = settings(out)
    singles_in = singles(out)
    assert not (out/"slice.pid").exists()
    relpath = "3D/_rels/3dmodel.model.rels"
    with ZipFile(singles_in["PW-L"]) as z:
        files = {n:z.read(n) for n in ("[Content_Types].xml","_rels/.rels",MAIN,SET,CFG,relpath)}
    main,cfg,rels = [ET.fromstring(files[n]) for n in (MAIN,CFG,relpath)]
    res,build,plate = main.find(NS+"resources"),main.find(NS+"build"),cfg.find("plate")
    for parent,tag in ((res,NS+"object"),(build,NS+"item"),(cfg,"object"),(plate,"model_instance")):
        for node in parent.findall(tag):
            parent.remove(node)
    relation = rels[0].tag
    rels.clear()
    meta(plate,"plater_name",TITLE)
    proc = json.loads(files[SET])
    assert proc["slow_down_layer_time"]==["4"]*4 and proc["wipe_tower_x"]==["200.5"]
    assert proc["wipe_tower_y"]==["186"] and proc["exclude_object"]=="1"
    proc.update(wipe_tower_y=["196"],slow_down_layer_time=[str(opts["seconds"])]*4,
                flush_into_support=str(opts["flush"]))
    refs = {}
    for job,path in singles_in.items():
        with ZipFile(path) as z:
            root,config = [ET.fromstring(z.read(n)) for n in (MAIN,CFG)]
            for o in X.plate_objects(path,1):
                name,oid = o["name"],o["oid"]
                new_id = str(int(oid)+(100 if job=="PT" else 0))
                node = root.find(f"{NS}resources/{NS}object[@id='{oid}']")
                item = root.find(f"{NS}build/{NS}item[@objectid='{oid}']")
                obj = config.find(f"object[@id='{oid}']")
                inst = next(m for m in config.findall("plate/model_instance") if X.meta(m,"object_id")==oid)
                meta(inst,"object_id",new_id)
                meta(inst,"identify_id",LABELS[name])
                item.set("objectid",new_id)
                obj.set("id",new_id)
                node.set("id",new_id)
                t = o["T"].copy()
                t[3,1] += opts["dy"][name]
                item.set("transform"," ".join(map(str,t.ravel())))
                oldpath = o["comps"][0]["path"]
                raw = z.read(oldpath)
                target = oldpath
                if job=="PT":
                    # PT used the same two resource IDs as the wings.
                    # Renumber only, including each UUID and relationship.
                    target = "3D/Objects/"+name+".model"
                    comp, = node.iter(NS+"component")
                    old = comp.get("objectid")
                    cid = str(100+int(old))
                    comp.set("objectid",cid)
                    comp.set(X.NSP+"path","/"+target)
                    obj.find("part").set("id",cid)
                    raw = raw.replace(f'<object id="{old}"'.encode(),f'<object id="{cid}"'.encode())
                    raw = raw.replace(b'p:UUID="0',b'p:UUID="a')
                    for e in (node,item,comp,obj.find("part")):
                        for key in list(e.attrib):
                            if key.lower().endswith("uuid"):
                                e.set(key,"a"+e.get(key)[1:])
                else:
                    for part,slot in zip(obj.findall("part"),(3,1),strict=True):
                        part.set("subtype","normal_part")
                        meta(part,"name",name+("-Alloy" if slot==3 else "-Lights"))
                        meta(part,"extruder",slot)
                        for m in part.findall("metadata"):
                            if m.get("key") not in ("name","extruder","matrix"):
                                part.remove(m)
                assert target not in files
                files[target] = raw
                ET.SubElement(rels,relation,Target="/"+target,Id="rel-"+new_id,
                              Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel")
                res.append(node)
                build.append(item)
                cfg.insert(len(refs),obj)
                plate.append(inst)
                refs[name] = (path,o)
    assert set(refs)==set(NAMES)
    files[MAIN] = xml(main)
    if b"xmlns:BambuStudio=" not in files[MAIN]:
        files[MAIN] = files[MAIN].replace(b"<model ",b'<model xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" ',1)
    files[CFG],files[SET] = xml(cfg),json.dumps(proc,indent=2).encode()
    with ZipFile(singles_in["PW-L"]) as z:
        template = z.read(relpath)
    files[relpath] = template[:template.index(b"<Relationship ")] + b"".join(
        ('<Relationship Target="'+n.get("Target")+'" Id="'+n.get("Id")+'" Type="'+n.get("Type")+'"/>\n').encode()
        for n in rels)+b"</Relationships>"
    project = out/"input.3mf"
    with ZipFile(project,"w",ZIP_DEFLATED) as z:
        for k,v in files.items():
            z.writestr(k,v)
    cad,errors = {},{}
    with ZipFile(project) as z:
        for o in X.plate_objects(project,1):
            n = o["name"]
            path,ref = refs[n]
            pts = []
            with ZipFile(path) as source:
                for c,r in zip(o["comps"],ref["comps"],strict=True):
                    v,f = X.read_part(z,c["path"],c["cid"])
                    before,faces = X.read_part(source,r["path"],r["cid"])
                    assert np.array_equal(f,faces) and np.array_equal(v,before)
                    after = X.to_bed(v,c["T"],o["T"],o["org"])
                    source_v = X.to_bed(before,r["T"],ref["T"],ref["org"])
                    err = np.max(np.abs(after-source_v-[0,opts["dy"][n],0]))
                    errors[n] = max(errors.get(n,0.),err)
                    pts.append(after)
            p = np.vstack(pts)
            cad[n] = np.r_[p.min(0),p.max(0)]
    recipe = dict(**opts,base=SOURCE,project=sha(project),labels=LABELS,cad=cad,errors=errors,
                  tower=[200.5,196.],template=pt.PINSRC)
    recipe["preflight"] = preflight(src,recipe)
    write(out/"recipe.json",recipe)


def cleanup(tmp,pid):
    # Only a just-reaped CLI, only matching leaf directories in our scratch.
    try:
        os.kill(pid,0)
        return
    except ProcessLookupError:
        pass
    base = tmp/"bamboo_model"
    for leaf in base.glob(f"*/*#{pid}#*"):
        if (leaf.is_symlink() or not leaf.is_dir() or leaf.resolve().parents[1]!=base or
                not re.fullmatch(rf"[\d_-]+#{pid}#\d+",leaf.name)):
            continue
        check = subprocess.run(["lsof","+D",str(leaf)],capture_output=True)
        if check.returncode==1 and not check.stdout and not check.stderr:
            shutil.rmtree(leaf)


def slice_pg(out):
    original(out)
    opts = settings(out)
    rec = read(out/"recipe.json")
    assert all(rec[k]==v for k,v in opts.items())
    assert rec["project"]==sha(out/"input.3mf") and rec["preflight"]["ok"]
    assert len(list(out.parent.glob("run*/slice.pid")))==int(out.name=="run2")
    target = out/"sliced.3mf"
    assert not target.exists()
    tmp = out.parent/"tmp"
    tmp.mkdir(exist_ok=True)
    env = dict(os.environ,TMPDIR=str(tmp)+"/",TMP=str(tmp),TEMP=str(tmp))
    args = [cli.BS,"--slice","1","--export-3mf",str(target),str(out/"input.3mf")]
    with (out/"slice.pid").open("x") as f:
        proc = subprocess.Popen(args,cwd=out,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        print(proc.pid,file=f,flush=True)
        try:
            data = proc.communicate(timeout=1800)[0]
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
            cleanup(tmp,proc.pid)
    (out/"slice.log").write_bytes(data)
    if proc.returncode or not target.exists():
        raise RuntimeError(data[-2400:])
    costs = cli.plate_costs(target)
    assert set(costs)=={1}
    row = costs[1]
    row.update(archive=sha(target),seeded=row["changes"]+1)
    write(out/"cost.json",row)
    print(row)


if __name__=="__main__":
    sys.modules["c38grey"] = sys.modules[__name__]
    {"prepare":pg_project,"slice":slice_pg}[sys.argv[1]](Path(sys.argv[2]).resolve())
