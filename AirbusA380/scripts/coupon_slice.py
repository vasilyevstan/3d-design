"""Rebuild one plate in a new directory. No printer connection or upload."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import trimesh
from coupon_wheels import specimens as wheels
from coupon_joints import specimens as joints

BS=Path("/Applications/BambuStudio.app/Contents/MacOS/BambuStudio")
PRO=BS.parents[1]/"Resources/profiles/BBL"
PATCH=Path(__file__).resolve().parents[2]/"Margaret/scripts/patch3mf.py"
sha=lambda b:hashlib.sha256(b).hexdigest()


def preset(kind,name):
    p=json.loads((PRO/kind/(name+".json")).read_text())
    d=preset(kind,p["inherits"]) if "inherits" in p else {}
    for template in p.get("include",[]):
        d.update({k:v for k,v in preset(kind,template).items() if k not in
                  ("type","instantiation","name","from","setting_id","description")})
    d.update(p)
    for k in ("include","inherits"): d.pop(k,None)
    return d


def main():
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path);p.add_argument("plate",choices=list("ABNRKLQPMUVJEDH"))
    p.add_argument("--h3-x",type=float,nargs=2,default=(4.8,9.0))
    p.add_argument("--h3-bore",type=float,choices=(1.16,1.20),default=1.16)
    p.add_argument("--h3-long",action="store_true")
    p.add_argument("--h3-straight",action="store_true")
    p.add_argument("--h3-v",action="store_true",help="§16.1v thicker interior boss, .28 cones and founded trunnion")
    p.add_argument("--h3-bed-tilt",action="store_true",help="orient whole PIP pair within 5 degrees to put both bodies on bed")
    p.add_argument("--h3-split",action="store_true",help="§16.1v amendment 3: sf bed and 1.01 mm hull-side internal lap")
    p.add_argument("--h3-angle",type=float,choices=(92.,125.,145.),default=92.)
    p.add_argument("--door-pin",type=float,choices=(.80,.76),default=.80)
    p.add_argument("--no-door-slots",action="store_true",help="H2 suppressed-slot interference control")
    p.add_argument("--belly-offset",type=float,choices=(0,.30),default=0.)
    p.add_argument("--main-unit",choices=("W1","B1"),default="W1")
    p.add_argument("--lock-test",choices=["intact","stop","pawl"],default="intact")
    p.add_argument("--root-gap",type=float,choices=(.30,.35),default=.30)
    p.add_argument("--root-rise",type=float,default=0.)
    p.add_argument("--je7",action="store_true",help="E: §15.7 common-stop registration set")
    p.add_argument("--je16",action="store_true",help="E: §16 lower hinge 3x3; offset aft keeper land")
    p.add_argument("--outer-cheek",choices=["109","110","extended"],help="§16.1h local outboard addition; extended = RC13")
    p.add_argument("--vertical-foot",action="store_true",help="§16.1i keeper L1–L3 vertical footprint (add-only)")
    p.add_argument("--bed-lip",type=float,choices=(1.65,1.70,1.75),help="§16.1j L1-only aft lip, 45 degree outer corners")
    p.add_argument("--lateral-bed-lip",action="store_true",help="§16.1m keeper L1-only lateral support")
    p.add_argument("--forward-lip",type=float,choices=(-2.55,-2.65),help="§16.1o square forward end of lateral lip")
    p.add_argument("--fixed-order",action="store_true",help="§16.1q test: rear seam; explicit perimeter/infill order; limit auxiliary worker libraries")
    p.add_argument("--aft-trim",action="store_true",help="U: §16 T18-A x aft ≤1.50")
    p.add_argument("--rib",choices=["nominal","tall","long","short","low","narrow","flare","flare90","flare-tall","flare-long","flare-short","flare-ramp","wedge","wedge-deep","wedge686","square-deepfork"],help="U: §16.1a–f central S2 stop rib")
    p.add_argument("--slider",action="store_true")
    p.add_argument("--mortise",choices=["nominal","removed","spaced","short","low","through","bigpin","thin","lowthick"],default="nominal")
    p.add_argument("--terrace-bore",action="store_true")
    p.add_argument("--crown-radius",type=float,choices=(0,.05,.10,.25),default=0.)
    p.add_argument("--fillet-end",type=float,choices=(3.44,3.958,6.65),default=3.44)
    p.add_argument("--slot",type=float,choices=(.05,.08),default=.08)
    p.add_argument("--roof",type=float,choices=(6.6,7.2),default=6.6)
    p.add_argument("--leg-x",type=float,choices=(2.4,3.1),default=2.4)
    p.add_argument("--zc",type=float,choices=(4.586,4.636),default=4.586)
    p.add_argument("--pin-test",choices=["nominal","shelf","round","oversize","neck"],default="nominal")
    p.add_argument("--slow-flare",action="store_true");p.add_argument("--upright-pin",action="store_true")
    p.add_argument("--tip-cartridge",action="store_true",help="Q: tip the complete integral wheel truck, not its separately laid fork/keeper")
    p.add_argument("--mouth",type=float,choices=(.90,1.20,1.25,1.30,1.35,1.40,1.45,1.55))
    p.add_argument("--depth",type=float,choices=(.20,.30),default=.30)
    p.add_argument("--host-width",type=float,choices=(.295,.38,.42,.46))
    p.add_argument("--dish-table",choices=["S1","Bd","S1-W"])
    p.add_argument("--retarget",type=float,default=0.)
    p.add_argument("--launch",action="store_true");p.add_argument("--crown",action="store_true")
    p.add_argument("--shift",type=float,choices=(-.20,0,.10,.20),default=0.)
    for flag in ("lip","chamfer","pad","ramp","d100"):p.add_argument("--"+flag,action="store_true")
    p.add_argument("--nose-control",choices=["none","low-roof","raised-floor","neck-trial"],default="none")
    p.add_argument("--exclude",action="append",default=[],help="isolate CLI-rejected specimens; retain original failed plate")
    p.add_argument("--only",action="append",default=[])
    a=p.parse_args(); assert abs(a.retarget)<=.010
    if a.forward_lip is not None:
        assert a.plate=="U" and a.lateral_bed_lip and a.bed_lip==1.70 and a.outer_cheek=="109" and a.rib=="wedge"
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    def save(n,v): (out/n).write_text(json.dumps(v,indent=2)+"\n")
    def cmd(n,args):
        with (out/(n+".log")).open("w") as f:
            env=os.environ.copy()
            if a.fixed_order:env.update(OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",LIBIGL_NUM_THREADS="1")
            rc=subprocess.run([str(x) for x in args],cwd=out,stdout=f,stderr=subprocess.STDOUT,env=env).returncode
        if rc: raise RuntimeError(f"{n} failed {rc}: "+(out/(n+".log")).read_text(errors="replace")[-2000:])
    machine=preset("machine","Bambu Lab P2S 0.4 nozzle")
    process=preset("process","0.12mm High Quality @BBL P2S")
    fil=preset("filament","Bambu PLA Basic @BBL P2S")
    settings=dict(wall_loops="3",enable_support="0",support_on_build_plate_only="1",support_type="normal(auto)",
                  detect_overhang_wall="0",outer_wall_line_width="0.45",sparse_infill_density="100%",seam_position="aligned",
                  sparse_infill_pattern="line",brim_type="no_brim")
    if a.fixed_order:
        settings.update(seam_position="back",wall_sequence="inner wall/outer wall",is_infill_first="0")
        save("determinism.json",dict(seam="back",wall_sequence=settings["wall_sequence"],is_infill_first="0",
             env={"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","LIBIGL_NUM_THREADS":"1"},
             limitation="Bambu Studio 02.09.01.70 on macOS advertises no TBB worker-limit CLI flag; auxiliary library limits are not a process-wide CPU cap."))
    process.update(settings,wall_generator="arachne",initial_layer_print_height="0.2",layer_height="0.12",independent_support_layer_height="0",
                   enable_prime_tower="0",curr_bed_type="Textured PEI Plate",print_settings_id=process["name"])
    process["sparse_infill_density"]="15%"  # 100% override on every actual object.
    machine["printer_settings_id"]=machine["name"];fil["filament_settings_id"]=[fil["name"]]
    for n,v in (("machine",machine),("process",process),("filament",fil)):save(n+".json",v)
    manifest={}; config={}; items=[];(out/"stl").mkdir()
    if a.plate=="H":
        from coupon_h3 import specimens
        jobs=specimens(a)
    elif a.plate=="D":
        from coupon_h2 import specimens
        jobs=specimens(a)
    elif a.plate=="E":
        from coupon_je_leg import specimens
        jobs=specimens(a)
    elif a.plate=="J":
        from coupon_main_pitch import specimens
        jobs=specimens(a)
    elif a.plate=="V":
        from coupon_n1_lock import specimens
        jobs=specimens(a)
    elif a.plate=="U":
        from coupon_run17 import specimens
        jobs=specimens(a)
    elif a.plate=="M":
        from coupon_run16 import specimens
        jobs=specimens(a)
    elif a.plate=="P":
        from coupon_run15 import specimens
        jobs=specimens(a)
    elif a.plate=="Q":
        from coupon_run13 import specimens
        jobs=specimens(a)
    elif a.plate=="L":
        from coupon_nose import specimens
        jobs=specimens(a.nose_control)
    elif a.plate in "RK":
        from coupon_retry import specimens
        jobs=specimens(a.plate)
    else:
        import itertools
        jobs=itertools.chain(wheels(),joints())
    for name,plate,bodies,meta in jobs:
        if plate!=a.plate or name in a.exclude or (a.only and name not in a.only): continue
        if a.tip_cartridge:
            assert plate=="Q"
            from coupon_retry import tipped
            truck={k:bodies[k] for k in ("host","rotor0")}
            turned,meta=tipped(truck,meta,"nose")
            bodies.update(turned)
        idx=len(manifest)+1; dx=35+33*((idx-1)%6); dy=35+33*((idx-1)//6)
        meta["parts"]={};meta["center"]=[dx,dy]
        frozen=meta.pop("frozen_bed_stls",{})
        if not set(frozen)<=set(bodies):raise ValueError("unplaced frozen bed part")
        for w in meta.get("wheels",[]): w["axis_origin"]=[w["axis_origin"][0]+dx,w["axis_origin"][1]+dy,w["axis_origin"][2]]
        enforce=meta.pop("support_enforcers",{})
        for group,objects in (("parts",bodies),("journal_voids",meta.pop("journal_voids",{})),("support_enforcers",enforce)):
            meta[group]={}
            for label,solid in objects.items():
                obj=solid.translate((dx,dy,0));mesh=obj.to_mesh()
                if obj.volume()<=0:raise ValueError((name,label,"empty"))
                path=Path("stl")/(name+"_"+label+".stl")
                surface=trimesh.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts,process=False)
                if (a.plate in "LQPMU" and label=="host") or (a.plate=="U" and label in ("fork","keeper")) or a.plate in "JV":
                    # Packed STL uses float32 bed coordinates. Reject only faces
                    # whose vertices become identical there (zero area); Bambu
                    # elides those on import, invalidating a facet-count audit.
                    import numpy as np
                    t=surface.triangles.astype("float32")
                    surface.update_faces(~np.any(np.all(t==np.roll(t,1,axis=1),axis=2),axis=1))
                surface.export(out/path)
                if group=="parts" and label in frozen:
                    # Preserve the issued face ordering/triangulation, not
                    # a regenerated floating-point copy of a held part.
                    from receiver_archive import equivalent
                    from stand_lift import load as solid
                    src,digest=frozen[label];payload=Path(src).read_bytes()
                    if sha(payload)!=digest:raise ValueError(("frozen STL hash",label))
                    _,moved=equivalent(solid(out/path).to_mesh64(),solid(Path(src)).to_mesh64())
                    if moved:raise ValueError(("nonidentical frozen bed material",label,moved))
                    (out/path).write_bytes(payload)
                meta[group][label]=str(path)
                if group!="journal_voids":
                    items.append(dict(path=str(out/path),count=1,filaments=[1],assemble_index=[idx]))
        manifest[name]=meta
        opts=settings.copy()
        if enforce:opts.update(enable_support="1",support_type="normal(manual)",support_top_z_distance="0.24",support_object_xy_distance="0.3")
        config[str(idx)]=dict(name=name,extruder=1,settings=opts)
    save("manifest.json",manifest);save("objects.json",config)
    save("plates.json",dict(plates=[dict(plate_name="A380 C0-"+a.plate,need_arrange=False,objects=items)]))
    cmd("assemble",[BS,"--load-settings","machine.json;process.json","--load-filaments","filament.json","--load-assemble-list",
                    "plates.json","--arrange","0","--orient","0","--export-3mf",out/"assembled.3mf"])
    cmd("name",[sys.executable,PATCH,"assembled.3mf","candidate.3mf","objects.json"])
    enames={Path(v).name for s in manifest.values() for v in s["support_enforcers"].values()}
    if enames or a.d100 or a.dish_table=="S1-W":
        with zipfile.ZipFile(out/"candidate.3mf") as zin, zipfile.ZipFile(out/"manual.3mf","w",zipfile.ZIP_DEFLATED) as zout:
            found=set()
            for entry in zin.infolist():
                data=zin.read(entry)
                if entry.filename=="Metadata/model_settings.config":
                    root=ET.fromstring(data)
                    for part in root.findall(".//part"):
                        src=part.find("metadata[@key='source_file']")
                        if src is not None and src.get("value") in enames:
                            part.set("subtype","support_enforcer");found.add(src.get("value"))
                        if a.d100 and src is not None and src.get("value","").endswith("_rotor0.stl"):
                            ET.SubElement(part,"metadata",key="sparse_infill_density",value="100%")
                        if a.dish_table=="S1-W" and src is not None and src.get("value","").endswith("_rotor0.stl"):
                            ET.SubElement(part,"metadata",key="wall_generator",value="classic")
                    data=ET.tostring(root,encoding="utf-8",xml_declaration=True)
                zout.writestr(entry,data)
            assert found==enames
        (out/"manual.3mf").replace(out/"candidate.3mf")
    hashes=[]; rec={}
    for i in (1,2):
        archive=out/f"slice{i}.3mf"
        cmd("slice"+str(i),[BS,"--slice","0","--export-3mf",archive,"candidate.3mf"])
        with zipfile.ZipFile(archive) as z:
            raw=z.read("Metadata/plate_1.gcode")
            hashes.append(sha(re.sub(rb"(?im)^;[^\n]*(?:generated on|generated at|generated by.* on |date\s*:)[^\n]*\n",b"",raw)))
            if i==1:
                for n in ("plate_1.gcode","model_settings.config","slice_info.config"):z.extract("Metadata/"+n,out)
                rec.update(slice_sha256=sha(archive.read_bytes()),gcode_sha256=sha(raw),header=raw[:3000].decode(errors="replace").splitlines()[:24])
                cfg=ET.fromstring(z.read("Metadata/model_settings.config"))
                if a.d100:
                    rot=[q for q in cfg.findall(".//part") if q.find("metadata[@key='source_file']").get("value").endswith("_rotor0.stl")]
                    assert len(rot)==1 and rot[0].find("metadata[@key='sparse_infill_density']").get("value")=="100%"
                    rec["rotor_volume_override"]="100%"
                if a.dish_table=="S1-W":
                    rot=[q for q in cfg.findall(".//part") if q.find("metadata[@key='source_file']").get("value").endswith("_rotor0.stl")]
                    assert len(rot)==1 and rot[0].find("metadata[@key='wall_generator']").get("value")=="classic"
                    rec["rotor_wall_override"]="classic"
                actual={}
                for o in cfg.findall("./object"):
                    d={el.get("key"):el.get("value") for el in o.findall("metadata")}
                    if d.get("name") in manifest:actual[d["name"]]=d
                assert set(actual)==set(manifest) and all(all(actual[o["name"]].get(k)==v for k,v in o["settings"].items()) for o in config.values())
                rec["reopened_object_settings"]=actual
                ts=re.findall(rb"(?m)^T([0-3])\s*$",raw)
                rec["logical_changes"]=sum(a!=b for a,b in zip(ts,ts[1:]))
    with zipfile.ZipFile(out/"slice2.3mf") as last:raw2=last.read("Metadata/plate_1.gcode")
    rec.update(normalized_payloads=hashes,repeat_match=hashes[0]==hashes[1],candidate_sha256=sha((out/"candidate.3mf").read_bytes()),
               exact_payload_match=sha(raw2)==rec["gcode_sha256"],repeat2_gcode_sha256=sha(raw2))
    save("slice_record.json",rec)
    print(out,"REPEAT",rec["repeat_match"],"GCODE",rec["gcode_sha256"])


if __name__=="__main__":main()
