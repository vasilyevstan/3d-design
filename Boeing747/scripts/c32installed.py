"""Install actual upright P5 bodies into the selected host.

Use the measured first-contact pose, not the nominal 10/53 degree angles.
Do not install the removable stock under each unit (AM16).
"""
from pathlib import Path
import hashlib,json,shutil,sys,os
import numpy as np
import trimesh
import manifold3d as md
from scipy.spatial.transform import Rotation
from c32base import BASE,load


def hashes(folder):
    return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*.stl"))}


def seam_datum(d):
    import c30geo as G
    assert G.X_CUT==119.5*d["scale"]
    d["x_cut"]=G.X_CUT


def install(air,p5,dst):
    os.environ.update(C31_BASE_GEO=str(air/"geometry.json"),C31_K="1.25")
    import c31geo as C
    import c31hostfit as H
    import upright as U
    dst.mkdir()
    shutil.copytree(air/"stl",dst/"stl")
    shutil.copyfile(air/"stand31.json",dst/"stand31.json")
    d=json.loads((air/"geometry.json").read_text())
    frozen=os.environ.get("C33_FROZEN")
    if frozen:
        locked=json.loads(Path(frozen).read_text())["installed"]
        assert hashes(air/"stl")==locked and d.pop("diagnostic_only")
        d.pop("pose_reference")
        d["c33"]="F1d AM4"
        seam_datum(d)
    p5info=json.loads((p5/"trial.json").read_text())
    import upright_travel as Tsolve
    travel=Tsolve.bound(p5,json.loads((p5/"travel.json").read_text()))
    assert p5info["colour"] and p5info["sha256"]==hashlib.sha256((p5/"upright.gcode.3mf").read_bytes()).hexdigest()
    assert all("PASS / NEGATIVE CONTROL OK" in l for l in (p5/"gates.txt").read_text().splitlines() if l.startswith("GATE"))
    d["c32_gear"]={}
    d["gear_variant"]="C32 captive printed pin"
    results=[]
    def gate(name,ok,wrong,msg):
        line=f'GATE {name} {"PASS" if ok else "FAIL"} / {"CONTROL BROKEN" if wrong else "NEGATIVE CONTROL OK"}: {msg}'
        results.append(line)
        print(line,flush=True)
        (dst/"installed.txt").write_text("\n".join(results)+"\n")
    stand=load(next((air/"stl").glob("Stand_*.stl")))
    static=[]
    for k,p in p5info["objects"].items():
        key="Gear_"+p["hand"]+"_"+p["fam"].title()
        u=C.unit_info(key)
        pose=travel[k]["stand1"]
        pivot=np.array([u["X"],u["Y"],u["Z0"]+p["pz"]])
        a=pose["angle"]
        rot=Rotation.from_euler("y",a,degrees=True).as_matrix()
        shift=pivot-rot@pivot+[pose["du"],0.,-p["leg_shift"]-pose["drop"]]
        stop=dict(to_airframe_deg=a,to_ground_deg_on_stand=a+15,stand_pitch_deg=15.,
                  source="P5 deposited gravity-ray first contact, v=0")
        d["gear"][key].update(installed_stop=stop,tilt_role="legacy build pose; see installed_stop")
        d["c32_gear"][key]=dict(print_name=k,datum=p,stop=pose,stand_matrix=np.c_[rot,shift].tolist(),
                                pivot=pivot.tolist(),level=travel[k]["level"])
        # Transform the very same pre-bed triangles into aircraft coordinates.
        # Subtracting the offset after rounding to STL precision at Y=108
        # would widen the 9.52 mm truck by 4.27e-6 mm relative to C31c.
        T,L,Y,_,_=U.pair(p["fam"],p5info["mode"],p["variant"],p["hand"])
        originals={"upright":L,"truck":T-Y,"dark":Y}
        pieces=[]
        delta=[]
        for row,src in zip(d["parts"][key],("upright","truck","dark"),strict=True):
            data=trimesh.load(p5/f"{k}_{src}.stl",process=False)
            off=np.array(p["offset"])
            solid=originals[src]
            if p["hand"]=="R": solid=solid.mirror((0,1,0))
            v,f=U.G.mesh_arrays(solid)
            delta.append(np.max(abs((v+off).astype("f")[f]-data.triangles)))
            verts=v*[-1.,-1.,1.]+[u["X"],u["Y"],u["Z0"]]
            if src=="upright": verts[:,2]-=p["leg_shift"]
            path=dst/"stl"/row["stl"]
            if not frozen:
                U.SL.write_stl(path,verts,f)
            exported=trimesh.load(path,process=False)
            if frozen:
                # The inverse installation of B7 can permute triangle
                # order. Compare every oriented triangle, not just a
                # point cloud, without writing the frozen surface again.
                from scipy.spatial import cKDTree
                placed=verts[f].astype("f").astype(float)
                actual_faces=exported.triangles
                assert placed.shape==actual_faces.shape
                def index(t):
                    return cKDTree(np.concatenate([np.roll(t,h,axis=1) for h in range(3)]).reshape(-1,9))
                assert max(index(t).query(q.reshape(-1,9),p=np.inf)[0].max()
                           for t,q in ((placed,actual_faces),(actual_faces,placed)))<.00001
            else:
                assert abs(exported.triangles-verts[f]).max()<.00001
            part=load(path)
            assert part.volume()>0 and abs(part.volume()-data.volume)<.001
            row["volume_mm3"]=part.volume()
            pieces.append(part)
        fault=np.max(abs((v+off+[0,.01,0]).astype("f")[f]-data.triangles))
        gate(key+" source triangles",max(delta)==0,fault==0,
             f'P5 XYZ Δ {max(delta):.9f} in face order; +.01 Y {fault:.7f}')
        leg,truck,tyres=pieces
        moving=truck+tyres
        assert len(moving.decompose())==1 and len(leg.decompose())==1
        hanging=moving.transform(np.c_[rot,shift])
        level=(leg^moving).volume()
        touch=(leg^hanging).volume()
        d["c32_gear"][key].update(CAD_table_mm3=level,CAD_stand_mm3=touch)
        def outsider(m):
            return (stand^m).volume()
        sweep=[min(stand.min_gap(m,5) for m in (leg,moving,hanging)),sum(outsider(m) for m in (leg,moving,hanging))]
        intruder=outsider(moving.translate(np.array(d["stand31"]["pivot"])-pivot))
        gate(key+" stand clearance",sweep[0]>=(3.84 if frozen else 1.42077) and abs(sweep[1])<.0000005,
             intruder<.0000005,f'min ≥{sweep[0]:.6f}, clash {sweep[1]:.9f}; pin at neck {intruder:.3f}')
        static.append((key,leg,moving,hanging))
        results.append(f'AM20 {key} R-C32-CAD table {level:.9f}, stand {touch:.9f} mm³, angle {a:.8f}, drop {pose["drop"]:.8f}')
    (dst/"geometry.json").write_text(json.dumps(d,indent=1))
    before,now=hashes(BASE/"stl"),hashes(dst/"stl")
    actual={n:[before[n],now[n]] for n in before if before[n]!=now[n]}
    (dst/"sha256.json").write_text(json.dumps(dict(installed=now,changes=actual),indent=1))
    def allowed(n):
        return n.startswith(("Gear_L_","Gear_R_")) or (d["c32_wing"] and
               (n.startswith(("Wing_L_1_","Wing_R_1_")) or
                n.startswith("Fuselage_Fore_") and int(n.split("_")[2]) in (1,2,3,4,5,19,22)))
    changed={n for n in before if allowed(n)}
    identical=lambda v:set(before)==set(v) and {n for n in before if before[n]!=v[n]}==changed
    if frozen:
        identical=lambda v:v==locked
    gate("G-B3 final" if d["c32_wing"] else "AM34 ID installed",
         identical(now),identical(dict(now,**{next(n for n in now if n.startswith("Gear_Nose_")):"changed"})),
         f'{len(now)} STLs, {len(actual)} changed, {len(now)-len(actual)} SHA unchanged incl modifiers; changed nose')
    hosts,_=H.host_bodies(dst)
    for name,leg,truck,held in static:
        intr=sum(abs((a^b).volume()) for a in (truck,held) for _,_,b in hosts)
        dz=C.unit_info(name)["H"]
        bad=sum(abs((truck.translate((0,0,dz))^b).volume()) for _,_,b in hosts)
        gate(name+" truck vs hosts",intr<5e-7,bad<5e-7,f'table + stand {intr:.8f}; +{dz:.3f} z {bad:.5f}')
    assert all("PASS / NEGATIVE CONTROL OK" in s for s in results if s.startswith("GATE"))


if __name__=="__main__": install(*(Path(p).resolve() for p in sys.argv[1:4]))
