"""C34 L3. Preflight before writing a model, then verify both model and stripped kit.
Run: c34pack.py B3_ROOT B0_MODEL B0_PRINT
"""
import hashlib
from pathlib import Path
import json
import re
import subprocess
import sys
import zipfile
from xml.etree import ElementTree as ET

import c34slice as S
import c31pack as P

HERE = Path(__file__).resolve().parent
FROZEN = (2,4,5,6,7)
TRIALS = {1:4,3:3}
SELECTED = {1:"530928e7da69954afc09fab56577c7687ef58c96317504377b723cfb04df8496",
            3:"ac3c73b561480d4858bec5312c0ff335c55a9df5dde4985638f379e874ef2c63"}


def read(p):
    return json.loads(p.read_text())


def settings(src,expected,k,output):
    args = [sys.executable,"-B",str(HERE/"c31settingsdiff.py"),str(src),str(expected),
            str(output),f"--plates={k}"]
    if k==1 and src.is_dir():
        args.append("--pack-shift=3=2.50")
    job = subprocess.run(args,capture_output=True,text=True)
    print(job.stdout,job.stderr,flush=True)
    return job.returncode==0


def exact_keys(model,frame,plates=(1,3)):
    def keys(src):
        with zipfile.ZipFile(src) as z:
            cfg = ET.fromstring(z.read(S.CFG))
        rows = {}
        counts = {}
        for obj in cfg.findall("object"):
            name = S.X.meta(obj,"name")
            counts[name] = counts.get(name,0)+1
            if counts[name]>1:
                name = (name,counts[name])
            for m in obj.findall("metadata"):
                if m.get("key"):
                    rows[(name,m.get("key"))] = m.get("value")
            for part in obj.findall("part"):
                key = (name,S.X.meta(part,"name"),"type")
                if key in rows:
                    key = (*key,part.get("id"))
                    assert key not in rows,key
                rows[key] = part.get("subtype")
        return rows
    orig,actual = keys(model),keys(frame)
    def valid(kv):
        delta = {key:(orig.get(key),kv.get(key)) for key in orig.keys()|kv.keys() if orig.get(key)!=kv.get(key)}
        expected = {}
        for w,n in zip(S.WINGS,S.B.MAINS):
            if 3 in plates:
                expected[w,"enable_support"] = ("0","1")
                expected[w,"raft_first_layer_expansion"] = (None,"0")
                expected[w,w+"_seat","type"] = (None,"support_enforcer")
            if 1 in plates:
                expected[S.FORE,S.FORE+"_padring_"+n,"type"] = (None,"support_enforcer")
        retained = (S.FORE,S.FORE+"-enforcer_1","type")
        return delta==expected and kv[retained]=="support_enforcer"
    assert valid(actual),{k:(orig.get(k),actual.get(k)) for k in orig.keys()|actual.keys() if orig.get(k)!=actual.get(k)}
    assert not valid({**actual,(S.FORE,"support_threshold_angle"):"40"})
    assert not valid({**actual,(S.FORE,S.FORE+"_window_Wing_L","type"):"support_enforcer"})
    print(f"GATE G-FROZEN object settings PASS L3 plates {plates}, key retained; NEGATIVE CONTROL OK extra key/window")


def mesh_bytes(path,k):
    out = {}
    with zipfile.ZipFile(path) as z:
        for obj in S.X.plate_objects(path,k):
            for p in obj["comps"]:
                if p["subtype"]!="normal_part":
                    continue
                xml, = re.findall(fr'<object id="{p["cid"]}"[^>]*>.*?</object>'.encode(),z.read(p["path"]),re.S)
                out[obj["name"],p["part"]] = S.sha(xml)
    assert out
    return out


def check_meshes(model,w,k):
    orig = mesh_bytes(model,k)
    new = mesh_bytes(w/f"input{k}.3mf",k)
    assert orig==new and {**new,next(iter(new)):"edited"}!=orig
    print(f"GATE G-FROZEN P{k} normal parts PASS {len(orig)} mesh blocks incl. stock if present; NEGATIVE CONTROL OK changed block")


def inventory(base,model,ref):
    """No archive is built here. Bind all source bytes, including the seven-plate cost vector."""
    from c32installed import hashes
    from c33pack import PINNED
    expected = read(S.ROOT/"data/pack_manifest.json")
    assert S.sha(model.read_bytes())==expected["model_pack_sha256"]
    assert S.sha(ref.read_bytes())==expected["pack_sha256"]
    assert PINNED=={int(k):v["sha256"] for k,v in expected["plates"].items()}
    before=read(S.ROOT/"data/sha256.json")["installed"]
    assert before==read(S.ROOT/"data/c33-frozen.json")["installed"]
    live=hashes(S.ROOT/"stl")
    assert len(before)==87 and before==live and {**live,next(iter(live)):"changed"}!=before
    (base/"STL-SHA256.json").write_text(json.dumps(dict(e65fa0b=before,installed=live),indent=1))
    print("GATE G-FROZEN STLs PASS 87/87 per-file SHA; NEGATIVE CONTROL OK edited STL")
    src = {k:(model,k) for k in FROZEN}
    P.NAMES[6] = "PJ-T32 captive main proof"
    P.CAPS.update({1:(48600,320,186),3:(17909,99.14,105),5:(9000,36,55)})
    held,rows=P.read_plates(ref),P.read_plates(model)
    assert P.g_bytes(held,PINNED)[0] and P.g_plates(held)[0]
    for k in TRIALS:
        w = base/f"p{k}"
        check_meshes(model,w,k)
        exact_keys(model,w/f"input{k}.3mf",[k])
        assert S.sha((w/f"input{k}.3mf").read_bytes())==(w/"input.sha").read_text()
        assert not read(w/f"cli{k}.json")["remaining"] and read(w/f"cli{k}.json")["exit"]==0
        src[k] = (w/f"p{k}.gcode.3mf",k)
        rows[k]=P.read_plates(src[k][0])[k]
        assert rows[k]["h"]==read(w/"cost.json") and rows[k]["sha"]==SELECTED[k]
    pins={**PINNED,**SELECTED}
    assert P.g_bytes(rows,pins)[0] and P.g_plates(rows)[0]
    for k in FROZEN:
        b = rows[k]["bytes"]
        assert b==held[k]["bytes"]
        fault = {**rows,k:{**rows[k],"sha":P.sha(b[:-1]+bytes([b[-1]^1]))}}
        assert not P.g_bytes(fault,pins)[0]
    print("GATE G-FROZEN streams PASS P2/P4/P5/P6/P7; NEGATIVE CONTROL OK each one-byte flip")
    m = P.manifest_of(rows)
    cap,seed=P.g_caps(m),P.g_seed(rows,m)
    assert cap[0] and seed[0] and not P.g_seed(rows,{**m,1:{**m[1],"seeded":m[1]["changes_j7"]}})[0]
    for i,field in enumerate(("seconds","grams","seeded")):
        for k in rows:
            assert not P.g_caps({**m,k:{**m[k],field:P.CAPS[k][i]+1}})[0]
        more = {k:{**q,field:P.CAPS[k][i]} for k,q in m.items()}
        total = sum(more[j][field] for j in P.KIT_PLATES)
        if total<=P.KIT_CAP[i]:
            assert P.g_caps(more)[0]
            more[3][field] += P.KIT_CAP[i]+1-total
        assert not P.g_caps(more)[0]
    print("GATE G-CAPS PASS",cap[1],"/ NEGATIVE CONTROL OK all plate and kit excesses")
    print("GATE G-SEED PASS",seed[1],"/ NEGATIVE CONTROL OK dropped seed")
    (base/"costs.json").write_text(json.dumps(dict(plates=m,caps=cap,seed=seed),indent=1))
    return src,pins


def keyend(seam,strict):
    """Re-score the AM25 terms from the live measurement; reject missing inventory."""
    def valid(row,allow=True):
        k=row["key"]
        bins=k["support_bins"]
        partial=bins==[1]*9+[0] and k["support_contact_hw"]>=.40
        inventory=row["clearance_inventory"]
        sides=[side for station,z,l,r in row["clearance"] for side in (l,r)]
        return ((bins==[1]*10 or (allow and partial)) and min(bins)==k["support_bins_min"] and
                k["support_contact_hw"]<=.55 and k["support_contact_area"]>0 and
                k["support_overlap_male"]==k["support_butt_area"]==k["support_above_bottom"]==0 and
                k["support_maxgap"]<=1.50 and inventory["missing"]==inventory["rec_gaps"]==0 and
                len(sides)==inventory["n"]==inventory["n_exp"]==816 and min(sides)>=.10 and max(sides)<=.15 and
                round(k["engagement"],3)==18.695 and round(k["pocket_depth"]-k["male_len"],3)==1.007)
    row=seam["KIT"]
    assert valid(row) and valid(strict["KIT"]) and not valid(strict["KIT"],False)
    for rec in (row,strict["KIT"]):
        key=rec["key"]
        def rejected(**edits):
            return not valid({**rec,"key":{**key,**edits}})
        for i in range(9):
            bins=key["support_bins"].copy()
            bins[i]=0
            assert rejected(support_bins=bins,support_bins_min=0)
        if key["support_bins"][-1]==0:
            assert rejected(support_contact_hw=.30)
        for name,value in (("contact_hw",.61),("contact_area",0.),("maxgap",1.60),
                           ("overlap_male",.05),("butt_area",.05),("above_bottom",1)):
            assert rejected(**{"support_"+name:value})
        assert rejected(engagement=18.) and rejected(pocket_depth=key["male_len"]+.70)
        assert not valid({**rec,"clearance":rec["clearance"][:-1]})
        bad=rec["clearance"][0][:2]+[.095,.11]
        assert not valid({**rec,"clearance":[bad,*rec["clearance"][1:]]})
    k=row["key"]
    print(f'GATE J1 {"strict" if valid(row,False) else "R-C34-KEYEND"} PASS bins {k["support_bins"]} '
          f'hw {k["support_contact_hw"]}, area {k["support_contact_area"]}, gap {k["support_maxgap"]}, '
          '816 clearances, engagement 18.695 / spare 1.007; NEGATIVE CONTROL OK B2 strict, bins 0–8, '
          'hw .30/.61, zero area, gap 1.60, overlap/butt .05, above-bottom, missing/low clearance, engagement/spare')


def preflight(base):
    import c34c03
    assert c34c03.screen(base,base/"bed")
    for k in TRIALS:
        w=base/f"p{k}"
        settings_log=read(w/"settings.json")
        assert not any(settings_log[str(k)]["diff"].values())
        assert sum("NEGATIVE CONTROL OK" in q for q in settings_log["lines"])==3
        v=read(w/"excl.json")
        assert v["sha256"]==SELECTED[k] and v["ok"] and v["colour"]["ok"]
        if k==1:
            assert len(v["voids"])==8 and not any(x["count"] for x in v["voids"].values())
            neg=read(base/"neg-inpart.json")
            assert not neg["ok"] and neg["sha256"].startswith("92d870d6")
            assert [neg["voids"][n]["broad"] for n in S.B.MAINS]==[437,521]
            assert [neg["voids"][n]["count"] for n in (*S.B.MAINS,"Mortise_L","Mortise_R")]==[373,443,1444,1608]
            g4=read(w/"g4b.json")
            assert g4["gate"]["ok"] and not g4["ctl_shift"]["ok"]
            assert "GATE G-RING PASS" in (w/"prepare.log").read_text()
        else:
            assert not v["other"] and all(v[n]["tests"]==dict.fromkeys("abcde",True) for n in S.WINGS)
            for trial,clause in ((1,"b"),(2,"c")):
                neg=read(base/f"neg-p3f{trial}.json")
                assert not neg["ok"] and not any(neg[n]["tests"][clause] for n in S.WINGS)
            report=read(w/"p3-regression.json")
            assert report["sha256"]==SELECTED[k] and report["ok"] and len(report["lines"])==30
            assert all(" PASS / NEGATIVE CONTROL OK" in s for s in report["lines"])
    w=base/"p1"
    assert "G-KEY-1WAY SUMMARY: PASS (0 failing gate/control lines)" in (w/"key.log").read_text()
    def evidence(lines,gates,controls):
        gs=[q for q in lines if q.startswith("GATE")]
        cs=[q for q in lines if q.startswith("CONTROL")]
        return (len(gs)>=gates and len(cs)>=controls and all(": PASS" in q for q in gs)
                and all("NEGATIVE CONTROL OK" in q for q in cs))
    assert evidence(read(w/"key.json")["lines"],11,23)
    seam=read(w/"seam.json")
    assert evidence(seam["lines"],15,92)
    assert any("G5-sup AM25" in q and SELECTED[1] in q and ": PASS" in q for q in seam["lines"])
    strict=read(base/"b2-strict/seam.json")
    assert not evidence(strict["lines"],15,92)
    assert any("G5-sup AM25 full" in q and ": FAIL 305e7c6f" in q for q in strict["lines"])
    keyend(seam,strict)
    print("GATE B3 preflight PASS / NEGATIVE CONTROL OK strict-only B2, F1/F2 exclusion failures")


def object_metadata(cfg,source,frame,k):
    """Keep CLI part matrices and key order; remap IDs to C33 without replacing a single normal mesh."""
    with zipfile.ZipFile(source) as z:
        saved=z.read(S.CFG).decode()
    old={o["name"]:o for o in S.X.plate_objects(source,k)}
    def block(text,oid):
        obj,=re.findall(fr'<object id="{oid}">.*?</object>',text,re.S)
        return obj
    for dst in S.X.plate_objects(frame,k):
        origin=old.pop(dst["name"])
        meta=block(saved,origin["oid"])
        meta=meta.replace(f'<object id="{origin["oid"]}"',f'<object id="{dst["oid"]}"')
        ids={}
        for a,b in zip(origin["comps"],dst["comps"],strict=True):
            assert a["subtype"]==b["subtype"] and a["part"]==b["part"]
            ids[a["cid"]]=b["cid"]
        meta=re.sub(r'<part id="(\d+)"',lambda m:f'<part id="{ids[m[1]]}"',meta)
        cfg=cfg.replace(block(cfg,dst["oid"]),meta,1)
    assert not old
    return cfg


def bindings(rows):
    """The C33 data checks which apply to the unchanged gear, blend and installed geometry."""
    data=S.ROOT/"data"
    source=read(data/"c33-sources.json")
    if S.sha((S.ROOT/"Boeing747.blend").read_bytes())!=source["blend_sha256"]:
        return False
    if source["physical"]!="NOT PASS" or read(data/"geometry.json")["c33"]!="F1d AM4":
        return False
    for key,k in (("p5",5),("pjt",6)):
        binding=source["gear"][key]
        path=data/f"{key}_travel.json"
        proof=read(path)
        if not (S.sha(path.read_bytes())==binding["travel_sha256"] and
                proof["stream_sha256"]==binding["stream_sha256"]==rows[k]["sha256"]):
            return False
        if not all(proof[n]==binding[n] for n in ("params_sha","parser_blob_sha","input_sha256")):
            return False
        for file,digest in proof["parser_blob_sha"].items():
            blob=(HERE/file).read_bytes()
            if hashlib.sha1(f"blob {len(blob)}\0".encode()+blob).hexdigest()!=digest:
                return False
    return True


def audit(base,ref,pins):
    """c33docs-equivalent archive/manifest gates. No README/REVIEW changes."""
    job=base/"Boeing747.gcode.3mf"
    model=base/"pack"/job.name
    meta=read(base/"pack_manifest.json")
    src=read(base/"pack/pack_manifest.json")
    held=P.read_plates(ref)
    raw=P.read_plates(job)
    rows=P.manifest_of(raw)
    full=P.read_plates(model)
    assert all(raw[k]["bytes"]==full[k]["bytes"] for k in pins)
    assert {k for k in pins if raw[k]["bytes"]==held[k]["bytes"]}==set(FROZEN)
    assert P.g_plates(raw)[0] and P.g_bytes(raw,pins)[0] and P.g_seed(raw,rows)[0] and P.g_caps(rows)[0]
    assert all(not P.g_bytes(raw,{**pins,k:"fault"})[0] for k in pins)
    assert P.g_ids(P.read_ids(model))[0]
    assert bindings(rows) and all(not bindings({**rows,k:{**rows[k],"sha256":"fault"}}) for k in (5,6))
    assert read(base/"p3/p3-regression.json")["sha256"]==rows[3]["sha256"]==pins[3]
    assert read(base/"p1/excl.json")["sha256"]==rows[1]["sha256"]==pins[1]
    def stripped(path):
        with zipfile.ZipFile(path) as z:
            cfg=z.read(S.CFG)
            design=z.read(S.MAIN)
            return (z.testzip() is None and not any(n.startswith("3D/Objects/") for n in z.namelist())
                    and b"<object" not in design and b"<item" not in design and
                    not any(tag in cfg for tag in (b"<object",b"<model_instance",b"<assemble"))
                    and all(f'Metadata/plate_{k}.gcode"'.encode() in cfg for k in pins))
    assert stripped(job) and not stripped(model)
    sums=dict(seconds=sum(rows[k]["seconds"] for k in P.KIT_PLATES),
              grams=round(sum(rows[k]["grams"] for k in P.KIT_PLATES),2),
              seeded=sum(rows[k]["seeded"] for k in P.KIT_PLATES))
    sha,model_sha=P.sha(job.read_bytes()),P.sha(model.read_bytes())
    def valid(m):
        return (m["pack_sha256"]==sha and m["model_pack_sha256"]==model_sha==src["pack_sha256"]
                and m["kit"]==sums==src["kit"] and m["plates"]==src["plates"]=={str(k):v for k,v in rows.items()}
                and m["gates_ok"] and not m["controls_broken"] and m["pack"]==job.name)
    assert valid(meta)
    for key in ("pack_sha256","model_pack_sha256","kit","plates","gates_ok","controls_broken"):
        assert not valid({**meta,key:False if key=="gates_ok" else "fault"})
    print("GATE DOC-PACK PASS two archives, seven streams/MD5s, costs, controls, held gear/geometry; "
          "NEGATIVE CONTROL OK model as print, stream/gear edits, totals, manifests, SHAs",sums)


def pack(base,model,ref):
    src,pins=inventory(base,model,ref)
    preflight(base)
    out=base/"pack"
    out.mkdir()
    frame=out/"model-frame.3mf"
    S.prepare(model,frame,TRIALS)
    exact_keys(model,frame)
    for k in TRIALS:
        assert settings(base/f"p{k}",frame,k,out/f"settings{k}.json")
    # Keep C33's plate namespace and all unmodified normal mesh XML; only
    # replace the actual CLI preview bitmaps, slices and identifying labels.
    tmp = out/"container.3mf"
    previews = {}
    with zipfile.ZipFile(frame) as z:
        cfg=z.read(S.CFG).decode()
    for k in TRIALS:
        cfg=object_metadata(cfg,src[k][0],frame,k)
        with zipfile.ZipFile(src[k][0]) as z:
            for prefix in ("plate_no_light","pick","top"):
                key = f"Metadata/{prefix}_{k}.png"
                previews[key] = z.read(key)
    previews[S.CFG]=cfg.encode()
    with zipfile.ZipFile(frame) as zi, zipfile.ZipFile(tmp,"x",zipfile.ZIP_DEFLATED) as zo:
        for n in zi.namelist():
            zo.writestr(n,previews[n] if n in previews else zi.read(n))
    job = out/"Boeing747.gcode.3mf"
    P.assemble(tmp,src,job)
    from c32kit import structure
    structure(job)
    import c32verify
    c32verify.verify(out,src,pins)
    exact_keys(model,job)
    rows = P.read_plates(job)
    for k in TRIALS:
        assert mesh_bytes(job,k)==mesh_bytes(model,k)
    sys.argv = [str(HERE/"c31pack.py"),str(tmp),str(out),"--pack",str(job),"--prior",str(model),
                "--prior-p5",str(ref)]
    for k,(f,n) in sorted(src.items()):
        sys.argv.extend(["--ref",f"{k}={f}:{n}"])
    try:
        P.main()
    except SystemExit as end:
        if end.code:
            raise
    stripped = base/"Boeing747.gcode.3mf"
    subprocess.run([sys.executable,"-B",str(HERE/"gcode_only.py"),str(job),str(stripped)],check=True)
    final = P.read_plates(stripped)
    assert P.g_plates(final)[0] and P.g_bytes(final,pins)[0] and all(final[k]["bytes"]==rows[k]["bytes"] for k in rows)
    print("model",P.sha(job.read_bytes()),"model-free",P.sha(stripped.read_bytes()))
    meta=read(out/"pack_manifest.json")
    meta.update(pack=stripped.name,model_pack_sha256=meta["pack_sha256"],pack_sha256=P.sha(stripped.read_bytes()))
    (base/"pack_manifest.json").write_text(json.dumps(meta,indent=1))
    audit(base,ref,pins)


if __name__=="__main__":
    pack(*(Path(p).resolve() for p in sys.argv[1:]))
