"""C36 L8b: one corrected profile per coupon. No new PT, P1 or P2 slice."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree as ET
import zipfile

import numpy as np
import shapely as sh
from c35pack import (X, NS, MAIN, CFG, SET, PROFILE, old, cli, meta, xml,
                     model_text, read, sha, HANDS)
from c36tail import AFT, read_mesh, gate, STATUS
from c36stock import body_stock, load, basin
from c35pack import FORE, fore_blocker
from c35wing import mesh, union, box

PINSRC = "cfea2a735cc6c0ff878bcfe93e23f0f4c31b3f0697bde3de0ec18eb86f747af4"
JOBS = ("P2", "PB-C36", "PC-T")
PT_RELEASE = "b4fa2410457ef89ce8cfd687d79c4d175db9a9bca8cd03003513957fadf63b65"
LIMITS = {"PT": (3600,15,0), "P1": (30900,220,106), "P2": (73800,365,592),
          "PB-C36": (2700,None,0), "PC-T": (3000,6,0), "kit": (156600,930,1050)}


def coupon_profile(plate):
    """Studio dropped the two-knot constant profiles. Serialize four
    collinear knots (as many as the retained P2 profile) instead.
    Both interior knots fall on full course boundaries in object Z.
    """
    step,n = {"PB-C36":(.10,43),"PC-T":(.24,97)}[plate]
    knots = (0,n//3,2*n//3,n)
    values = [v for i in knots for v in (round(i*step,5),step)]
    def valid(profile):
        return (len(profile)>=8 and len(profile)%2==0 and profile[0]==0. and
                abs(profile[-2]-n*step)<1.e-6 and min(np.diff(profile[::2]))>0.
                and all(x==step for x in profile[1::2]))
    assert gate("G3 "+plate+" profile encoding",valid(values),
                [valid(values[:2]+values[-2:]),valid(values[:-1]+[.28])],
                f"{n} × {step}, heights {values[::2]}; dropped two-knot profile, .28")
    return values


def retained_profile(w,profile):
    with zipfile.ZipFile(w/"sliced.3mf") as z:
        if PROFILE not in z.namelist():
            return False
        obj,values = z.read(PROFILE).decode().strip().split("|")
    actual = [float(x) for x in values.split(";")]
    return (obj=="object_id=1" and len(actual)==len(profile) and
            np.max(np.abs(np.array(actual)-profile))<1.e-5 and
            b"invalid layer heights profile" not in (w/"slice.log").read_bytes())


def tails(out, g, fallback):
    width = 12 if fallback else 8
    settings = dict(brim_type="outer_only", brim_width=str(width), brim_object_gap="0",
                    elefant_foot_compensation="0", wall_loops="3", sparse_infill_density="15%",
                    enable_support="0", raft_layers="0", extruder="3")
    rows,log,hulls = {},{},[]
    for side, hand in HANDS.items():
        r = np.array(g["c36"]["hands"][side]["basis"])
        r[1] *= -hand
        assert abs(np.linalg.det(r)-1.) < 1.e-9
        t = read_mesh(out/"stl"/f"Tail_{side}_1_Alloy.stl")
        v = t.vertices @ r.T
        # M4 uses lower left of the *brimmed* footprint. Keep anchors
        # fixed even if a wider brim is called for.
        target = np.array([8. if side=="R" else 88., 8., 0.])
        offset = target + [width,width,0.] - v.min(0)
        v += offset
        root = sh.MultiPoint(v[v[:,2] < .20,:2]).convex_hull.buffer(width)
        hull = root.union(sh.MultiPoint(v[:,:2]).convex_hull)
        assert hull.within(sh.box(0.,0.,256.,256.)) and all(hull.disjoint(p) for p in hulls)
        hulls.append(hull)
        log[side] = dict(offset=offset.tolist(),rot=r.tolist(),bounds=hull.bounds,
                         height=float(v[:,2].max()),settings=settings)
        rows["Wing_"+side] = ("Tail_"+side, settings, {0:(v,t.faces)})
    return 3, rows, None, log


def aft(out, g, plate):
    """Keep all original P2 project resources except the Alloy shell.
    Explicit layer profile in object Z (.74 below commanded course tops).
    """
    # C35's object retains all its own settings, including the two
    # interface layers, auto pattern and the original .2 raft contact.
    settings = {"support_interface_spacing":"0"}
    with zipfile.ZipFile(out.parent/"c33-project.3mf") as z:
        profile = list(map(float,z.read(PROFILE).decode().strip().split("|")[1].split(";")))
    assert profile==[0.,.24,44.3875,.24,44.40,.28,107.856960,.28]
    rot,off = old.frame(AFT)
    slots,_ = X.kit_slots(out,AFT)
    shell = load(out/"stl/Fuselage_Aft_9_Porcelain.stl")
    v,f = slots[3]
    if plate=="P2":
        parts = dict.fromkeys(range(6))
        parts[2] = (v@rot.T+off,f)
        extra,strips = basin(out,shell,off)
        rows,logs = body_stock(out,("S2",),shell,off)
        extra.extend(rows)
        strips.extend(logs)
    else:
        assert plate=="PC-T"
        # Keep the same Z origin using the S2 column. Do not drop a
        # cropped suspended shell onto the plate. Its cut ends are new
        # surfaces and must not inherit the old receiver/fin blocker.
        # L7 §6/8: trim only the proof's top closure, never the
        # 23.06 witness or its supports. Keep four upper .24 courses.
        top = 24.02
        crop = box([360,-11,0],[381,11,top-.74-off[2]])
        solids = [load(out/"stl"/q["stl"])^crop for q in g["parts"][AFT]]
        part = union([p for p in solids if p.volume()>1.e-7])
        coupon = mesh(part)
        ax = sh.LineString(read(out/"P2/primary/recipe.json")["layout"]["strips"][1]["path"])
        proj = part.project().area()
        assert len(part.decompose())==1 and coupon.is_volume
        def covers(x):
            return sh.box(x,-11,381,11).covers(ax) and proj>=300
        assert gate("PC-T crop",covers(360.),[covers(369.)],
                    f"{proj:.4f} mm² projected, whole S2; omitted tip X369")
        parts = {0:(coupon.vertices@rot.T+off,coupon.faces)}
        extra,strips = body_stock(out,("S2",),part,off)
    log = dict(rot=rot.tolist(),offset=off.tolist(),settings=settings,strips=strips)
    if plate=="PC-T":
        profile = coupon_profile(plate)
        log.update(crop=[360.,381.,top],projection=proj)
    return 2,{AFT:(AFT if plate=="P2" else plate,settings,parts)},profile,log,extra


def fore(out,g,plate):
    orig = read(out.parents[1]/"evidence/build/run4/P1/primary/recipe.json")
    settings,profile = orig["settings"],orig["profile"]
    rot,off = old.frame(FORE)
    log = dict(rot=rot.tolist(),offset=off.tolist(),settings=settings,strips=[])
    if plate=="PB-C36":
        crop = box([176,-40,0],[218,40,5.04-.74-off[2]])
        solids = [load(out/"stl"/p["stl"])^crop for p in g["parts"][FORE]]
        part = union([p for p in solids if p.volume()>1.e-7])
        coupon = mesh(part)
        assert coupon.is_volume and len(part.decompose())==1
        assert np.allclose(coupon.bounds[:,0],[176.,218.])
        parts = {0:(coupon.vertices@rot.T+off,coupon.faces)}
        profile = coupon_profile(plate)
        log.update(crop=[176.,218.,5.04])
    else:
        assert plate=="P1"
        slots,_ = X.kit_slots(out,FORE)
        vertices = np.vstack([v for v,_ in slots.values()])
        block = mesh(fore_blocker(g,vertices,False))
        slots[7] = (block.vertices,block.faces)
        parts = dict.fromkeys(range(8))
        for cid,(v,f) in slots.items():
            bed = v@rot.T+off
            if cid==7:
                bed[:,2] = np.maximum(0.,bed[:,2])
            parts[cid-1] = (bed,f)
    return 1,{FORE:(FORE if plate=="P1" else plate,settings,parts)},profile,log,[]


def authorized(out,plate,trial):
    assert plate in JOBS and trial==("primary" if plate=="P2" else "corrected")
    if plate=="P2":
        return
    g = read(out/"P2/primary/gates.json")
    assert g["lines"] and all(" PASS / NEGATIVE CONTROL OK:" in s for s in g["lines"])
    assert g["stream"]==read(out/"P2/primary/cost.json")["sha256"]
    assert g["stream"]=="829b8f40d51ca7d142dbd474ad7c2b50ad3f4ccfafb196155d1fe6565a9e8d99"
    w = out/plate/"primary"
    assert sha(w/"input.3mf")==read(w/"recipe.json")["project"]
    assert sha(w/"sliced.3mf")==read(w/"cost.json")["archive"]
    assert not retained_profile(w,read(w/"recipe.json")["profile"])
    assert any("grid FAIL" in x for x in read(w/"gates.json")["lines"])


def corrected(out,plate):
    first = out/plate/"primary"
    w = out/plate/"corrected"
    source = read(first/"recipe.json")
    profile = coupon_profile(plate)
    assert source["profile"]==profile[:2]+profile[-2:]
    w.mkdir(exist_ok=False)
    target = w/"input.3mf"
    with zipfile.ZipFile(first/"input.3mf") as src,zipfile.ZipFile(target,"x") as dst:
        for name in src.namelist():
            raw = src.read(name)
            if name==PROFILE:
                raw = ("object_id=1|"+";".join(f"{v:.8f}" for v in profile)+"\n").encode()
            dst.writestr(name,raw,compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(first/"input.3mf") as a,zipfile.ZipFile(target) as b:
        assert a.namelist()==b.namelist()
        changed = {n for n in a.namelist() if a.read(n)!=b.read(n)}
    assert gate("G3 "+plate+" profile only",changed=={PROFILE},
                [changed|{CFG}=={PROFILE},set()=={PROFILE}],
                "only layer_heights_profile.txt; changed settings, unchanged file")
    rec = dict(source,project=sha(target),trial="corrected",profile=profile,
               lines=source["lines"]+STATUS,primary=source["project"])
    (w/"recipe.json").write_text(json.dumps(rec,indent=1))
    print(plate,profile,rec["project"],flush=True)


def prepare(out, plate, trial):
    authorized(out,plate,trial)
    w = out/plate/trial
    g = read(out/"geometry.json")
    for name,pin in read(out/"sha256.json")["installed"].items():
        assert sha(out/"stl"/name)==pin
    lines = read(out/"tail-gates.json")["lines"]
    assert len(lines)>=19 and all("PASS / NEGATIVE CONTROL OK" in s for s in lines[-18:])
    source = out.parent/"c33-project.3mf"
    assert sha(source)==PINSRC
    if trial=="corrected":
        return corrected(out,plate)
    release = read(out/"PT/primary/gates.json")
    assert release["stream"]==PT_RELEASE and all(" PASS " in s for s in release["lines"])
    if plate in ("P2","PC-T"):
        k,rows,profile,log,extra = aft(out,g,plate)
    else:
        k,rows,profile,log,extra = fore(out,g,plate)
    write_project(w,source,plate,trial,k,rows,profile,log,extra)


def write_project(w,source,plate,trial,k,rows,profile,log,extra,*,paint=None,process=None,label=None):
    """Shared single-plate writer. Optional paint follows original triangle order."""
    objects = [o for o in X.plate_objects(source,k) if o["name"] in rows]
    ids = {o["oid"] for o in objects}
    assert len(ids)==len(rows)
    rels = ("_rels/.rels","3D/_rels/3dmodel.model.rels")
    with zipfile.ZipFile(source) as z:
        names = ["[Content_Types].xml",*rels,MAIN,CFG,SET]
        files = {p:z.read(p) for p in names}
        for o in objects:
            for c in o["comps"]:
                if c["path"] not in files:
                    files[c["path"]] = z.read(c["path"])
    for j,(key,kind,v,f) in enumerate(extra):
        cid = 3601+j
        old.add_enforcer(files,objects[0],v,f,cid,"C36_"+key+"_"+kind)
        if kind=="normal_part":
            before = f'<part id="{cid}" subtype="support_enforcer">'.encode()
            assert files[CFG].count(before)==1
            files[CFG] = files[CFG].replace(before,
                          f'<part id="{cid}" subtype="normal_part"><metadata key="extruder" value="1"/>'.encode())
    cfg, main = ET.fromstring(files[CFG]), ET.fromstring(files[MAIN])
    res, build = main.find(NS+"resources"), main.find(NS+"build")
    for parent,tag,key in ((res,NS+"object","id"),(build,NS+"item","objectid"),(cfg,"object","id")):
        for e in parent.findall(tag):
            if e.get(key) not in ids:
                parent.remove(e)
    for o in objects:
        oid = o["oid"]
        name,settings,parts = rows[o["name"]]
        item = build.find(f"{NS}item[@objectid='{oid}']")
        t = o["T"].copy()
        t[3] -= o["org"]
        item.set("transform"," ".join(map(str,t.ravel())))
        obj = cfg.find(f"object[@id='{oid}']")
        comps = res.find(f"{NS}object[@id='{oid}']/{NS}components")
        for key,value in dict(settings,name=name).items():
            meta(obj,key,value)
        total = 0
        for j,c in enumerate(o["comps"]):
            cid, path = c["cid"], c["path"]
            part = obj.find(f"part[@id='{cid}']")
            el = comps.find(f"{NS}component[@objectid='{cid}']")
            pattern = fr'<object id="{cid}"[^>]*>.*?</object>'
            if j not in parts:
                obj.remove(part)
                comps.remove(el)
                old.replace(files,path,pattern,lambda _: "")
                continue
            if parts[j] is not None:
                v,f = parts[j]
                local = X.from_bed(v,c["T"],o["T"],o["org"])
                assert np.max(abs(X.to_bed(local,c["T"],o["T"],o["org"])-v)) < 1.e-6
                raw = model_text(local, f, None if paint is None else paint[j])
                old.replace(files,path,pattern,lambda match:re.sub("<mesh>.*?</mesh>",raw,match,flags=re.S))
                part.find("mesh_stat").set("face_count",str(len(f)))
            if plate=="PT":
                meta(part,"name",name+"-Alloy")
                meta(part,"extruder",3)
                for e in list(part.findall("metadata")):
                    if e.get("key") not in ("name","extruder","matrix"):
                        part.remove(e)
            total += int(part.find("mesh_stat").get("face_count"))
        obj.find("metadata[@face_count]").set("face_count",str(total+sum(len(e[3]) for e in extra)))
    for i,p in enumerate(cfg.findall("plate"),1):
        if i!=k:
            cfg.remove(p)
            continue
        for e in list(p):
            if e.tag=="model_instance":
                oid = X.meta(e,"object_id")
                if oid not in ids:
                    p.remove(e)
                elif label is not None:
                    meta(e,"identify_id",label)
                elif plate in ("PB-C36","PC-T"):
                    meta(e,"identify_id","3835" if plate=="PB-C36" else "3946")
                elif plate=="PT":
                    meta(e,"identify_id",int(oid)+3600)
            elif e.get("key","").endswith("_file"):
                p.remove(e)
        meta(p,"plater_id",1)
        meta(p,"plater_name",plate)
    for a in cfg.findall("assemble"):
        cfg.remove(a)
    files[MAIN],files[CFG] = xml(main),xml(cfg)
    if b"xmlns:BambuStudio=" not in files[MAIN]:
        files[MAIN] = files[MAIN].replace(b"<model ",b'<model xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" ',1)
    for rel in rels:
        files[rel] = re.sub(rb'<Relationship Target="/([^"]+)"[^>]*/>',
                            lambda m:m[0] if m[1].decode() in files else b"",files[rel])
    proc = json.loads(files[SET])
    for key in ("wipe_tower_x","wipe_tower_y"):
        proc[key] = [proc[key][k-1]]
    if process is not None:
        proc.update(process)
    elif plate=="PB-C36":
        proc.update(independent_support_layer_height="0",enable_prime_tower="1")
    else:
        assert proc["independent_support_layer_height"]=="1"
        with zipfile.ZipFile(source) as z:
            base = ET.fromstring(z.read(CFG)).find(f"object[@id='{oid}']")
        def support(node):
            return {n.get("key"):n.get("value") for n in node.findall("metadata")
                    if n.get("key","").startswith(("support_","raft_","enable_support"))}
        before = support(base)
        want = dict(before,support_interface_spacing="0")
        assert gate("G3 C35 support",support(obj)==want,
                    [before==want,dict(want,support_interface_top_layers="3")==want],
                    f"C35 {len(before)} object keys, spacing only; old pitch, 3 courses")
        log["effective_support"] = want
    if profile:
        files[PROFILE] = ("object_id=1|"+";".join(f"{v:.8f}" for v in profile)+"\n").encode()
    files[SET] = json.dumps(proc,indent=2).encode()
    w.mkdir(parents=True,exist_ok=False)
    target = w/"input.3mf"
    with zipfile.ZipFile(target,"x",zipfile.ZIP_DEFLATED) as z:
        for p,b in files.items():
            z.writestr(p,b)
    copies = X.plate_objects(target,1)
    assert len(copies)==len(rows)
    with zipfile.ZipFile(target) as z:
        for o in copies:
            name,_,parts = next(r for r in rows.values() if r[0]==o["name"])
            assert len(o["comps"])==len(parts)+len(extra)
            for c,j in zip(o["comps"][:len(parts)],sorted(parts),strict=True):
                if parts[j] is None:
                    orig = objects[0]["comps"][j]
                    with zipfile.ZipFile(source) as src:
                        v,f = X.read_part(z,c["path"],c["cid"])
                        v0,f0 = X.read_part(src,orig["path"],orig["cid"])
                        assert np.array_equal(v,v0) and np.array_equal(f,f0)
                    continue
                v,f = X.read_part(z,c["path"],c["cid"])
                bed = X.to_bed(v,c["T"],o["T"],o["org"])
                assert np.array_equal(f,parts[j][1]) and abs(bed-parts[j][0]).max()<.0001
            for c,(key,kind,v0,f0) in zip(o["comps"][len(parts):],extra,strict=True):
                v,f = X.read_part(z,c["path"],c["cid"])
                bed = X.to_bed(v,c["T"],o["T"],o["org"])
                assert np.array_equal(f,f0) and c["subtype"]==kind
                def error(shift):
                    return abs(bed+shift-v0).max()
                assert gate("G3 project "+key+" "+kind,error(0)<.0001,[error(.5)<.0001],
                            f"registered {error(0):.8f}, shifted {error(.5):.5f} mm")
    rec = dict(plate=plate,trial=trial,source=PINSRC,project=sha(target),layout=log,profile=profile,lines=STATUS)
    (w/"recipe.json").write_text(json.dumps(rec,indent=1))
    print(plate,trial,profile,sha(target),flush=True)


def slice_one(out,plate,trial):
    w = out/plate/trial
    authorized(out,plate,trial)
    assert set(w.parent.glob("*/slice.pid"))==({w.parent/"primary/slice.pid"} if trial=="corrected" else set())
    assert sha(w/"input.3mf")==read(w/"recipe.json")["project"]
    dest = w/"sliced.3mf"
    assert not dest.exists()
    tmp = out.parent/"tmp"
    cli.TMP = tmp
    env = dict(os.environ,TMPDIR=str(tmp)+"/",TEMP=str(tmp),TMP=str(tmp))
    args = [cli.BS,"--slice","1","--export-3mf",str(dest),str(w/"input.3mf")]
    with (w/"slice.pid").open("x") as pid:
        p = subprocess.Popen(args,cwd=w,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
        print(p.pid,file=pid,flush=True)
        try:
            data = p.communicate(timeout=2700)[0]
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            cli.clean_tmp(p.pid)
    (w/"slice.log").write_bytes(data)
    if p.returncode or not dest.exists():
        raise RuntimeError(data[-2000:].decode(errors="replace"))
    row = cli.plate_costs(dest)[1]
    row["seeded"] = row["changes"]+int(sum(v>0 for v in row["slots"])>1)
    row["archive"] = sha(dest)
    (w/"cost.json").write_text(json.dumps(row,indent=1))
    print(plate,row,flush=True)
    if not retained_profile(w,read(w/"recipe.json")["profile"]):
        raise SystemExit(f"{plate} STOP: Studio omitted or changed the layer profile")


if __name__=="__main__":
    cmd,out,plate,*opt = sys.argv[1:]
    {"prepare":prepare,"slice":slice_one}[cmd](Path(out).resolve(),plate,*(opt or ["primary"]))
