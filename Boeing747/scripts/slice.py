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
AXLE_MOD={} if "--no-axle-mod" in sys.argv[2:] else dict(wall_loops="3",inner_wall_line_width="0.42")
# C27 D-3 fallback (1): whole gear-object Arachne fix, applied IDENTICALLY by slice.py (kit) and proof.py (proof v2).
GEAR_FIX = {0: {},
            1: dict(wall_generator="arachne", wall_loops="6", min_bead_width="25%", min_feature_size="5%",
                    wall_transition_length="50%"),
            2: dict(wall_generator="arachne", wall_loops="8", min_bead_width="15%", min_feature_size="5%",
                    wall_transition_length="50%"),
            3: dict(wall_generator="arachne", wall_loops="10", min_bead_width="15%", min_feature_size="5%",
                    wall_transition_length="50%")}
GEAR_FIX_N = next((int(a.split("=")[1]) for a in sys.argv[2:] if a.startswith("--gear-fix=")), 0)
# C27 D-3 G-R10 control only: --gear-wall-loops=N slices the kit with the gear objects' wall_loops changed (must fail G-R10).
GEAR_WALLS=next((a.split("=")[1] for a in sys.argv[2:] if a.startswith("--gear-wall-loops=")),None)


# C27 S6 (stand CG on the peg axis): the R5 aft keel/tail cone took 0.72 g per fuselage half out of the tail and moved the
# deposited CG 1.59 forward of the peg axis (qx -1.55 > 0.5). The stand socket is a ruled joint (STOP 2), so the mass goes
# back where R5 removed it: a hidden sparse-infill modifier over the aft fuselage, X0 <= x <= 188, density D (slicer only;
# walls, skins and livery unchanged). --tail-infill=X0:D (default below); --tail-infill=0 disables (S6 control).
_ti=next((a.split("=",1)[1] for a in sys.argv[2:] if a.startswith("--tail-infill=")),"130:100%")
TAIL_INFILL=None if _ti=="0" else (float(_ti.split(":")[0]),_ti.split(":")[1])


def box_tris(lo,hi):
    (x0,y0,z0),(x1,y1,z1)=lo,hi
    c=[(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]
    q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    tris=[t for a,b,c_,d in q for t in ((c[a],c[b],c[c_]),(c[a],c[c_],c[d]))]
    a=np.zeros(len(tris),dtype)
    a["v"]=np.array(tris,np.float32)
    return a


def axle_mods(g):
    # Same cylinders as proof.py axle_mods (aircraft frame; axis along aircraft y).
    res=[]
    for f in geo["gear_features"]:
        if f["group"]!=g or f.get("member")!="transverse":
            continue
        ys=[q[0] for q in f["rows"]]
        y0,y1=min(ys)-.06,max(ys)+.06
        cx,cz=f["c"]
        n=40
        ring=[(cx+.75*np.cos(a),cz+.75*np.sin(a)) for a in np.linspace(0,2*np.pi,n,endpoint=False)]
        P=lambda i,y:(ring[i%n][0],y,ring[i%n][1])
        tris=[]
        for i in range(n):
            a0,a1,b0,b1=P(i,y0),P(i+1,y0),P(i,y1),P(i+1,y1)
            tris+=[(a0,b0,a1),(a1,b0,b1),((cx,y0,cz),a0,a1),((cx,y1,cz),b1,b0)]
        a=np.zeros(len(tris),dtype)
        a["v"]=np.array(tris,np.float32)
        res.append((f["feature"],a))
    return res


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
        "Gear_Nose":(1,34,25),"Gear_L_Body":(1,52,25),"Gear_R_Body":(1,70,25),
        "Gear_L_Wing":(1,88,25),"Gear_R_Wing":(1,106,25),
        "Stand":(3,128,128)}
plates=[{"plate_name":title,"need_arrange":False,"objects":[]} for title in
        ("Classic 747 - fuselage, tail and gear","Classic 747 - wings and powerplants",
         "Classic 747 - takeoff stand")]
# C27 D-3 fallback (4): --gear-plate=proof drops the gear units from plate 1; the kit's gear plate is the published proof
# plate (D-5: proof v2, all white, OUT/proof/Boeing747-C27-gear-proof.gcode.3mf) and its time/grams count in the kit caps below.
ROUTE4=next((a.split("=",1)[1] for a in sys.argv[2:] if a.startswith("--gear-plate=")),None)
if ROUTE4:
    plates[0]["plate_name"]="Classic 747 - fuselage and tail"
spec,layout={},{}
for idx,(group,parts) in enumerate([(g,p) for g,p in geo["parts"].items() if not (ROUTE4 and g.startswith("Gear_"))],1):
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
    parts_cfg={}
    if group.startswith("Gear_") and AXLE_MOD:
        # C27 D-1(b): the proof plate's D-1(a) axle-root modifiers on the kit gear (r 0.75 about each axle over the
        # transverse feature rows +-0.06; wall_loops 3, inner wall 0.42). No extruder override (the tyres stay black).
        for k,(_,a) in enumerate(axle_mods(group),1):
            a["v"]=np.einsum("...i,ji->...j",a["v"],r)+offset
            path=work/f"{group}-axlemod{k}.stl"
            with path.open("wb") as f:
                f.write(bytes(80)+len(a).to_bytes(4,"little"))
                a.tofile(f)
            plates[plate-1]["objects"].append(dict(path=str(path),count=1,filaments=[1],assemble_index=[idx],
                                                   subtype="modifier_part"))
            parts_cfg[path.name]=dict(AXLE_MOD)
    if group.startswith("Fuselage_") and TAIL_INFILL:
        sg=-1 if group.endswith("_L") else 1
        a=box_tris((TAIL_INFILL[0],min(0,sg*40)-.5,-20),(188,max(0,sg*40)+.5,70))  # aft end 188: clear of the APU/tail-end gates
        a["v"]=np.einsum("...i,ji->...j",a["v"],r)+offset
        path=work/f"{group}-tailinfill.stl"
        with path.open("wb") as f:
            f.write(bytes(80)+len(a).to_bytes(4,"little"))
            a.tofile(f)
        plates[plate-1]["objects"].append(dict(path=str(path),count=1,filaments=[1],assemble_index=[idx],
                                               subtype="modifier_part"))
        parts_cfg[path.name]=dict(sparse_infill_density=TAIL_INFILL[1])
    settings={"wall_loops":"3"}
    # Stand: 3 walls, 15% infill. The c19 cost ruling allows the third wall only
    # with headroom (<= 17:42 at 2 walls, <= 17:44 at 3); else set wall_loops "2".
    if group.startswith("Gear_"):
        # Arachne overhang-wall detection in this BambuStudio build emits a
        # 0.026 mm bead on the gear frames and aborts with "negative spacing"
        # (bisected to detect_overhang_wall). Gears are supported, so plain walls do.
        # C27 (R1f): fixed one-piece units print supportless on the outboard face.
        # C27 run4: Arachne min_bead_width 50 % / min_feature_size 10 % close the axle-root centre pinholes
        # (G-R3 slab void 0.38-0.55 -> <=0.15 on the proof slice).
        settings.update(enable_support="0",sparse_infill_density="100%",detect_overhang_wall="0",
                        outer_wall_line_width="0.46",min_bead_width="50%",min_feature_size="10%")
        settings.update(GEAR_FIX[GEAR_FIX_N])
        if GEAR_WALLS:
            settings.update(wall_loops=GEAR_WALLS)
    if group.startswith("Engine_"):
        settings.update(brim_type="outer_only",brim_width="2")
    spec[str(idx)]=dict(name=group,extruder=max(parts,key=lambda p:p["volume_mm3"])["slot"],settings=settings,
                        **({"parts":parts_cfg} if parts_cfg else {}))
save("plates.json",dict(plates=plates))
save("objects.json",spec)
save("layout.json",layout)
run("assemble",[BS,"--load-settings","machine.json;process.json","--load-filaments","f1.json;f2.json;f3.json;f4.json",
                "--load-assemble-list","plates.json","--arrange","0","--orient","0","--export-3mf",str(work/"assembled.3mf")])
run("name",[sys.executable,str(TOOLS/"patch3mf.py"),"assembled.3mf","named.3mf","objects.json"])
if TAIL_INFILL:
    # The assembler gives every modifier part extruder 1, which would repaint the livery inside the box porcelain.
    # Extruder 0 = "default": the tail-infill modifier changes infill density only.
    _src=work/"named.3mf"
    _tmp=work/"named-ti.3mf"
    with zipfile.ZipFile(_src) as zi, zipfile.ZipFile(_tmp,"w",zipfile.ZIP_DEFLATED) as zo:
        for it in zi.infolist():
            data=zi.read(it.filename)
            if it.filename=="Metadata/model_settings.config":
                cfg_,n_=re.subn(r'(<metadata key="source_file" value="Fuselage_[LR]-tailinfill\.stl"/>(?:\n\s*<metadata key="[^"]*" value="[^"]*"/>)*?\n\s*<metadata key="extruder" value=")1("/>)',
                                r"\g<1>0\2",data.decode())
                if n_!=2:
                    raise ValueError(f"tail-infill extruder patch: {n_} parts")
                data=cfg_.encode()
            zo.writestr(it,data)
    _tmp.replace(_src)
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
if ROUTE4:
    import zipfile
    with zipfile.ZipFile(ROUTE4) as z:
        g4=z.read("Metadata/plate_1.gcode").decode()
    T4=re.findall(r"(?m)^\s*T([0-3])\s*$",g4)
    n4=sum(a!=b for a,b in zip(T4,T4[1:]))
    t4=sum(int(v)*{"d":86400,"h":3600,"m":60,"s":1}[u] for v,u in re.findall(r"(\d+)([dhms])",re.search(r"total estimated time: ([^;\n]+)",g4).group(1)))
    w4=sum(float(v) for v in re.search(r"total filament weight \[g\] : ([\d.,]+)",g4).group(1).split(","))
    import hashlib
    (out/"slice"/"gearplate.json").write_text(json.dumps(dict(path=str(Path(ROUTE4).resolve()),
        sha256=hashlib.sha256(Path(ROUTE4).read_bytes()).hexdigest(),seconds=t4,grams=round(w4,2),transitions=n4)))
    print(f"GEAR PLATE (route 4, proof v2 file) {t4}s {w4:.2f} g transitions {n4}")
    if n4>0:
        raise ValueError(f"gear plate transitions {n4} > 0")
    total,grams=total+t4,grams+w4
    print(f"COST kit+gear plate {total}s {grams:.2f} g")
if total>17*3600+45*60 or grams>251.05:
    raise ValueError(f"print cost {total}s / {grams:.2f} g exceeds the c17 allowance")
