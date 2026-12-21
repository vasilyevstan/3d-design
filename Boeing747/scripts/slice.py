"""C29 B12: assemble, name and slice the kit into ONE Boeing747.gcode.3mf with 4 plates (installed P2S presets).
P1 one-piece upright Fuselage (fin + tailplanes integral; raft, tree supports, blockers, fin-zone layer range) built by
slice_p1_c29.py in kit mode (identical objects/settings to the gated P1 pilot); P2 wings + engines; P3 stand; P4 the five
gear units side-down on the tyre faces with below-only support enforcers under the post (B9).
usage: slice.py OUT [wl=range|range50|off] [fin_h=0.24|0.28] [flush=0|1]"""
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
               prime_tower_width="32",wipe_tower_x=["158","209","200","200"],wipe_tower_y=["14","114","200","200"])
save("machine.json",machine)
save("process.json",process)
for i,col in enumerate(geo["colors"],1):
    f=preset("filament","Bambu PLA Basic @BBL P2S")
    f.update(filament_colour=["#"+col],default_filament_colour=["#"+col],filament_settings_id=[f["name"]])
    save(f"f{i}.json",f)

import os, runpy, hashlib
P1OPT=[a for a in sys.argv[2:] if "=" in a and not a.startswith("--")]
_argv=sys.argv[:]
os.environ["C29_KIT_WORK"]=str(work)
sys.argv=[str(Path(__file__).with_name("slice_p1_c29.py")),str(out),str(out)]+P1OPT
P1=runpy.run_path(sys.argv[0])
sys.argv=_argv
del os.environ["C29_KIT_WORK"]
plates=P1["plates"]
plates+=[{"plate_name":t,"need_arrange":False,"objects":[]} for t in
         ("Classic 747 - wings and powerplants","Classic 747 - takeoff stand","Classic 747 - landing gear (side-down)")]
spec=dict(P1["spec"])
layout=dict(P1["layout"])
places={"Wing_L":(2,59,68),"Wing_R":(2,158,68),
        "Engine_L_In":(2,36,133),"Engine_L_Out":(2,58,133),
        "Engine_R_In":(2,80,133),"Engine_R_Out":(2,102,133),
        "Stand":(3,128,128),
        "Gear_Nose":(4,92,128),"Gear_L_Body":(4,110,128),"Gear_R_Body":(4,128,128),
        "Gear_L_Wing":(4,146,128),"Gear_R_Wing":(4,164,128)}
GEO_GEAR=geo["gear"]["_c29"]["units"]
gear_xyz={g:(geo["gear"][g]["x"],geo["gear"][g]["y"]) for g in GEO_GEAR}


def write_stl(path,arr):
    with path.open("wb") as f:
        f.write(bytes(80)+len(arr).to_bytes(4,"little"))
        arr.tofile(f)


support_log={}
for idx,(group,parts) in enumerate([(g,p) for g,p in geo["parts"].items() if g!="Fuselage"],2):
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
        write_stl(path,arr)
        plates[plate-1]["objects"].append(dict(path=str(path),count=1,filaments=[slot],assemble_index=[idx]))
    settings={"wall_loops":"3"}
    if group.startswith("Gear_"):
        # B9 proof settings: 100 % infill, 3 walls, detect_overhang_wall 0; support only where enforced (below the post).
        # Support ON in manual mode: Bambu builds support only inside the enforcers (enable_support 0 ignored them: 0 support
        # roads on P4 in the first kit slice).
        settings.update(enable_support="1",sparse_infill_density="100%",detect_overhang_wall="0",
                        outer_wall_line_width="0.46",min_bead_width="50%",min_feature_size="10%",
                        support_on_build_plate_only="1",support_type="normal(manual)",support_threshold_angle="30",
                        support_filament="1",support_interface_filament="1",support_top_z_distance="0.12",
                        support_object_xy_distance="0.35")
        # Enforcer: the post column (X half-width stadium + 0.10, post foot to post top - 0.05) from the bed up to the
        # post's bed-side face + 0.05 (aircraft y), transformed with the unit; heights = outer tyre face - post half-Y.
        u=GEO_GEAR[group]; x,y=gear_xyz[group]
        o=1 if y>=0 else -1
        sx,sy=u["stadium"]
        outer=u["support_h_round"]+u["round"]/2
        z_lo=(u["round_from"]-2.60) if u["fam"]=="nose" else (geo["gear"][group]["zp"]+.75)
        z_hi=u["post_top"]-.05
        yb=y+o*(outer+1.0)
        yp=y+o*(sy/2-.05)
        c=[(xx,yy,zz) for xx in (x-sx/2-.10,x+sx/2+.10) for yy in (yb,yp) for zz in (z_lo,z_hi)]
        q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        tris=[t for a_,b_,c_,d_ in q for t in ((c[a_],c[b_],c[c_]),(c[a_],c[c_],c[d_]))]
        e=np.zeros(len(tris),dtype); e["v"]=np.einsum("...i,ji->...j",np.array(tris,np.float32),r)+offset
        e["v"][...,2]=np.maximum(e["v"][...,2],0.0)
        path=work/f"{group}-enforcer.stl"; write_stl(path,e)
        plates[plate-1]["objects"].append(dict(path=str(path),count=1,filaments=[1],assemble_index=[idx],subtype="support_enforcer"))
        support_log[group]=dict(h_round=u["support_h_round"],h_stadium=u["support_h_stadium"],x=[round(x-sx/2-.1,3),round(x+sx/2+.1,3)],
                                z=[round(z_lo,3),round(z_hi,3)])
    if group.startswith("Engine_"):
        settings.update(brim_type="outer_only",brim_width="2")
    spec[str(idx)]=dict(name=group,extruder=max(parts,key=lambda p:p["volume_mm3"])["slot"],settings=settings)
save("plates.json",dict(plates=plates))
save("objects.json",spec)
save("layout.json",layout)
save("support_p4.json",support_log)
run("assemble",[BS,"--load-settings","machine.json;process.json","--load-filaments","f1.json;f2.json;f3.json;f4.json",
                "--load-assemble-list","plates.json","--arrange","0","--orient","0","--export-3mf",str(work/"assembled.3mf")])
run("name",[sys.executable,str(TOOLS/"patch3mf.py"),"assembled.3mf","named.3mf","objects.json"])
P1["patch_named"](work/"named.3mf",work/"named_prof.3mf",1)
(work/"p1_log.json").write_text(json.dumps(P1["log"],indent=1,default=float))
project=out/"Boeing747.gcode.3mf"
run("slice",[BS,"--slice","0","--export-3mf",str(project),str(work/"named.3mf")])
with zipfile.ZipFile(project) as z:
    if z.testzip():
        raise ValueError("Invalid 3MF archive")
    paths=sorted(s for s in z.namelist() if re.fullmatch(r"Metadata/plate_\d+\.gcode",s))
    if len(paths)!=len(plates):
        raise ValueError(f"Incomplete plate output: {paths}")
    for p in paths+["Metadata/slice_info.config","Metadata/model_settings.config"]:
        z.extract(p,work)
    hashes={p:hashlib.sha256(z.read(p)).hexdigest() for p in paths}
for script,filename in (("plate_times.py","times.json"),("gcode_mass.py","mass.json")):
    with (out/filename).open("w") as f:
        subprocess.run([sys.executable,str(TOOLS/script),str(work)],check=True,stdout=f)
print("SLICED",project,"sha256",hashlib.sha256(project.read_bytes()).hexdigest())
print((out/"times.json").read_text())
(out/"slice"/"plate_sha256.json").write_text(json.dumps(hashes,indent=1))
# FINAL-C caps (H4: P1 changes 480). Changes = adjacent differing T lines (C09 convention).
sec=lambda s:sum(int(v)*{"d":86400,"h":3600,"m":60,"s":1}[u] for v,u in re.findall(r"(\d+)([dhms])",s))
CAPS={1:(16*3600+45*60,240.0,480),2:(4*3600+30*60,None,300),3:(None,18.0,0),4:(3600+15*60,None,None)}
t=json.loads((out/"times.json").read_text())
bad=[]
for p in paths:
    k=int(re.search(r"plate_(\d+)",p).group(1))
    T=re.findall(r"(?m)^T([0-3])\s*$",(work/p).read_text())
    n=sum(a!=b for a,b in zip(T,T[1:]))
    s_,g_=sec(t[str(k)]["total"]),sum(t[str(k)]["grams"])
    cs,cg,cn=CAPS[k]
    over=[w for w,ok in (("time",cs is None or s_<=cs),("grams",cg is None or g_<=cg),("changes",cn is None or n<=cn)) if not ok]
    print(f"PLATE {k}: {t[str(k)]['total']} {g_:.2f} g changes {n} sha256 {hashes[p][:16]} caps {'OK' if not over else 'EXCEEDED '+','.join(over)}")
    bad+=[(k,w) for w in over]
total,grams=sum(sec(p["total"]) for p in t.values()),sum(sum(p["grams"]) for p in t.values())
print(f"COST kit {total//3600}:{total%3600//60:02d}:{total%60:02d} {grams:.2f} g (caps 22:45:00 / 320 g)")
if total>22*3600+45*60 or grams>320:
    bad.append(("kit","time/grams"))
if bad:
    raise ValueError(f"FINAL-C caps exceeded: {bad}")
