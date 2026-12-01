"""Assemble, name and slice the registered color bodies using installed P2S presets."""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np


ROOT=Path(__file__).resolve().parents[2]
TOOLS=ROOT/"Margaret/scripts"
BS="/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROFILES=Path("/Applications/BambuStudio.app/Contents/Resources/profiles/BBL")
out=Path(sys.argv[1]).resolve()
draft="--draft" in sys.argv[2:]
work=out/"slice"
work.mkdir(exist_ok=True)
geo=json.loads((out/"geometry.json").read_text())
dtype=np.dtype([("n","<f4",3),("v","<f4",(3,3)),("attr","<u2")])


def preset(kind,name):
    p=json.loads((PROFILES/kind/(name+".json")).read_text())
    d=preset(kind,p["inherits"]) if "inherits" in p else {}
    for template in p.get("include",[]):
        d.update({k:v for k,v in preset(kind,template).items() if k not in
                  ("type","instantiation","name","from","setting_id","description")})
    d.update(p)
    d.pop("include",None)
    d.pop("inherits",None)
    return d


def save(name,d):
    (work/name).write_text(json.dumps(d,indent=1)+"\n")


def run(name,cmd):
    log=work/(name+".log")
    with log.open("w") as f:
        result=subprocess.run(cmd,cwd=work,stdout=f,stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"{name} exited {result.returncode}:\n"+log.read_text(errors="replace")[-3500:])


machine=preset("machine","Bambu Lab P2S 0.4 nozzle")
machine["printer_settings_id"]=machine["name"]
process=preset("process","0.12mm High Quality @BBL P2S")
process.update(print_settings_id=process["name"],curr_bed_type="Textured PEI Plate",
               wall_generator="arachne",wall_loops="3",sparse_infill_density="15%",
               enable_support="0",brim_type="no_brim",enable_prime_tower="1",
               prime_tower_width="32",wipe_tower_x=["158","209","200"],wipe_tower_y=["14","114","200"])
save("machine.json",machine)
save("process.json",process)
for i,col in enumerate(geo["colors"],1):
    f=preset("filament","Bambu PLA Basic @BBL P2S")
    f.update(filament_colour=["#"+col],default_filament_colour=["#"+col],filament_settings_id=[f["name"]])
    save(f"f{i}.json",f)
places={"Fuselage_L":(1,111,85),"Fuselage_R":(1,111,172),
        "Wing_L":(2,59,68),"Wing_R":(2,158,68),
        "Engine_L_In":(2,36,133),"Engine_L_Out":(2,58,133),
        "Engine_R_In":(2,80,133),"Engine_R_Out":(2,102,133),
        "Gear_Nose":(2,37,162),"Gear_L_Wing":(2,60,162),"Gear_R_Wing":(2,81,162),
        "Gear_L_Body":(2,102,162),"Gear_R_Body":(2,123,162),
        "Engine_L_In_Fan":(2,95,190),"Engine_L_Out_Fan":(2,105,190),
        "Engine_R_In_Fan":(2,115,190),"Engine_R_Out_Fan":(2,125,190),
        "Wing_L_Canoes":(2,150,200),"Wing_R_Canoes":(2,185,200),
        "Dowel_Front":(2,37,190),"Dowel_Middle":(2,55,190),"Dowel_Aft":(2,73,190),
        "Stand":(3,128,128)}
plates=[{"plate_name":title,"need_arrange":False,"objects":[]} for title in
        ("Classic 747 - fuselage and tail","Classic 747 - wings, powerplants and gear",
         "Classic 747 - takeoff stand")]
spec,layout={},{}
for idx,(group,parts) in enumerate(geo["parts"].items(),1):
    plate,cx,cy=places[group]
    r=np.array(geo["rotations"][group])[:3,:3]
    bodies={}
    for p in parts:
        with (out/"stl"/p["stl"]).open("rb") as f:
            f.seek(84)
            arr=np.fromfile(f,dtype)
        arr["v"]=np.einsum("...i,ji->...j",arr["v"],r)
        arr["n"]=np.einsum("...i,ji->...j",arr["n"],r)
        bodies.setdefault(p["slot"],[]).append(arr)
    points=np.concatenate([a["v"].reshape(-1,3) for arr in bodies.values() for a in arr])
    lo,hi=points.min(axis=0),points.max(axis=0)
    offset=np.array([cx-(lo[0]+hi[0])/2,cy-(lo[1]+hi[1])/2,-lo[2]])
    lo,hi=lo+offset,hi+offset
    bounds=[float(lo[0]),float(lo[1]),float(hi[0]),float(hi[1])]
    if min(bounds)<4 or max(bounds)>252:
        raise ValueError(f"{group} exceeds available bed: {bounds}")
    for other in layout.values():
        a,b,c,d=other["bounds"]
        if other["plate"]==plate and lo[0]<c+4 and hi[0]>a-4 and lo[1]<d+4 and hi[1]>b-4:
            raise ValueError(f"{group} plate overlap: {other}")
    layout[group]=dict(plate=plate,bounds=bounds,rot=r.tolist(),offset=offset.tolist())
    for slot,arr in sorted(bodies.items()):
        arr=np.concatenate(arr)
        arr["v"]+=offset
        path=work/f"{group}-{slot}.stl"
        with path.open("wb") as f:
            f.write(bytes(80)+len(arr).to_bytes(4,"little"))
            arr.tofile(f)
        plates[plate-1]["objects"].append(dict(path=str(path),count=1,filaments=[slot],assemble_index=[idx]))
    settings={"wall_loops":"3"}
    if group=="Stand":
        # c18 cost ruling: the cradle's long strap perimeters cost about 9 min
        # at three walls; two walls keep the plate set inside the time cap.
        settings["wall_loops"]="2"
    if group.startswith("Gear_"):
        # Arachne overhang-wall detection in this BambuStudio build emits a
        # 0.026 mm bead on the gear frames and aborts with "negative spacing"
        # (bisected to detect_overhang_wall; classic walls also avoid it but
        # drop the thin torque links). Gears are supported, so plain walls do.
        settings.update(enable_support="1",support_type="normal(auto)",support_on_build_plate_only="1",
                        support_threshold_angle="28",sparse_infill_density="100%",detect_overhang_wall="0")
    if group.startswith("Engine_") and not group.endswith("_Fan"):
        settings.update(brim_type="outer_only",brim_width="2")
    spec[str(idx)]=dict(name=group,extruder=max(parts,key=lambda p:p["volume_mm3"])["slot"],settings=settings)
save("plates.json",dict(plates=plates))
save("objects.json",spec)
save("layout.json",layout)
run("assemble",[BS,"--load-settings","machine.json;process.json","--load-filaments","f1.json;f2.json;f3.json;f4.json",
                "--load-assemble-list","plates.json","--arrange","0","--orient","0","--export-3mf",str(work/"assembled.3mf")])
run("name",[sys.executable,str(TOOLS/"patch3mf.py"),"assembled.3mf","named.3mf","objects.json"])
project=out/"Boeing747-P2S.3mf"
run("slice",[BS,"--slice","0","--export-3mf",str(project),str(work/"named.3mf")])
with zipfile.ZipFile(project) as z:
    if z.testzip():
        raise ValueError("Invalid 3MF archive")
    paths=[s for s in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode",s)]
    if len(paths)!=len(plates):
        raise ValueError(f"Incomplete plate output: {paths}")
    for p in paths+["Metadata/slice_info.config","Metadata/model_settings.config"]:
        z.extract(p,work)
for script,filename in (("plate_times.py","times.json"),("gcode_mass.py","mass.json")):
    with (out/filename).open("w") as f:
        subprocess.run([sys.executable,str(TOOLS/script),str(work)],check=True,stdout=f)
print("SLICED",project,(out/"times.json").read_text())
# Print cost: filament transitions per plate (adjacent differing tool lines)
# and total time/filament stay within the c16 baseline (257/134/0, 17:09:59,
# 241.05 g) plus the allowance accepted for the alloy flight-deck glass (time
# cap 17:45:00 by explicit lead amendment; see REVIEW.md).
caps={1:281,2:141,3:0}
for p in sorted((work/"Metadata").glob("plate_*.gcode")):
    T=re.findall(r"(?m)^\s*T([0-3])\s*$",p.read_text())
    n=sum(a!=b for a,b in zip(T,T[1:]))
    k=int(re.search(r"plate_(\d+)",p.name).group(1))
    print("TRANSITIONS plate",k,n)
    if n>caps[k]:
        raise ValueError(f"plate {k}: {n} filament transitions > {caps[k]}")
t=json.loads((out/"times.json").read_text())
sec=lambda s:sum(int(v)*{"h":3600,"m":60,"s":1}[u] for v,u in re.findall(r"(\d+)([hms])",s))
total,grams=sum(sec(p["total"]) for p in t.values()),sum(sum(p["grams"]) for p in t.values())
print(f"COST {total}s {grams:.2f} g")
if total>17*3600+45*60 or grams>251.05:
    raise ValueError(f"print cost {total}s / {grams:.2f} g exceeds the c17 allowance")
