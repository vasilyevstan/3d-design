"""AM34–37 split qualification. KIT  GEAR  RUN4  A15  B28  SEAM9_P1.
KIT is an installed directory, GEAR holds p5/ and pjt/. No slicing here.
"""
import json,os,sys,hashlib,zipfile
from pathlib import Path
import numpy as np
from c32base import BASE,load
from c32installed import hashes

PINS={
    1:"7410bb897047b71e2163267e51b28ab845c554e33d8ca6a471ce4299b18c5fd2",
    2:"93d91c7e30738ab366e86f3901283f5543662c10abdc3d22fc81a8b3aa6f3930",
    3:"0ba9eb54800ceea9fb06cf3dbc7dd78e89b8d3df966e59b261037e3788f68131",
    4:"3a3e9b377ea04fc2142629df38b1ba9a803dc5a6b40b3af859728ada499daa46",
    7:"fa3da13b2fb490f016b0ed53888593067ea8436f0fc78e32c8fc343c9e7c944c",
    5:"b4907e67c8f51bef39a83b851f8779a29a473a1a1babe232a37f92cb0e0532c9",
    6:"9037d6d0b64ede216430dbe1919b4ceab02d0ef22b875e0650141ae604166bb8",
}
ORIGINAL=(1,2,3,4,7)


def j(p):
    return json.loads(p.read_text())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stream(path,k):
    with zipfile.ZipFile(path) as z:
        return sha(z.read(f"Metadata/plate_{k}.gcode"))


def certify(kit,gear,run4,a15,b28,seam9):
    os.environ.update(C31_K="1.25",C31_BASE_GEO=str(kit/"geometry.json"),C32_WING="0")
    import c31stance as C
    import c31geo as H
    import upright_paths as U
    import c32verify as K
    from contextlib import redirect_stdout
    from io import StringIO
    lines=[]
    def gate(label,ok,wrong,msg):
        text=f'GATE {label} {"PASS" if ok else "FAIL"} / {"CONTROL BROKEN" if wrong else "NEGATIVE CONTROL OK"}: {msg}'
        print(text,flush=True)
        lines.append(text)
        (kit/"split.txt").write_text("\n".join(lines)+"\n")
        assert ok and not wrong
    geo=j(kit/"geometry.json")
    assert not geo["c32_wing"]
    base=BASE/"Boeing747.gcode.3mf"
    expected={i:PINS[i] for i in ORIGINAL}
    original={i:stream(base,i) for i in ORIGINAL}
    faulty={**original,1:stream(seam9,1)}
    gate("AM34 ID streams",original==expected,faulty==expected,
         f"6118e3d {original}, seam9 P1 {faulty[1]}; seam carried by SHA")
    reference,actual=hashes(BASE/"stl"),hashes(kit/"stl")
    names={n for n in reference if not n.startswith(("Gear_L_","Gear_R_"))}
    def fixed(manifest):
        return set(manifest)==set(reference) and all(manifest[n]==reference[n] for n in names)
    f5,=[n for n in names if n.startswith("Fuselage_Fore_5_")]
    faulty=sha((b28/"stl"/f5).read_bytes())
    gate("AM34 ID mesh",fixed(actual) and len(names)==75,fixed({**actual,f5:faulty}),
         f"{len(names)} fixed files incl stand, nose & modifiers; Fore_5 {actual[f5]}, b28 {faulty}")
    assert geo["stand31"]==j(BASE/"data/geometry.json")["stand31"]
    for scene in ("Stand","Table"):
        def gap(folder,which,inward=0):
            tr=j(kit/f"poses-{which}.json")[scene]
            neck=load(next((folder/"stl").glob("Stand_*.stl")))
            inv=np.linalg.inv(tr["Fuselage_Fore_5_Alloy"])
            if scene=="Stand":
                assert np.array_equal(tr["Stand_1_Porcelain"],tr["Fuselage_Fore_5_Alloy"])
            dist=[]
            for n,m in tr.items():
                if not n.startswith("Gear_"): continue
                part=load(folder/"stl"/(n+".stl")).transform((inv@m)[:3])
                if inward and n.startswith("Gear_L_Body_"): part=part.translate((0,inward,0))
                dist.append(neck.min_gap(part,5.))
            assert len(dist)==14
            return min(dist)
        prev,now,bad=gap(BASE,"before"),gap(kit,"after"),gap(kit,"after",.5)
        gate("AM35 G-STAND "+scene,now>=prev,bad>=prev,
             f"actual nearest gear to stand in airframe coordinates {now:.12f}, C31c {prev:.12f}, .5 inward {bad:.9f}")
    record=StringIO()
    with redirect_stdout(record): K.residual(kit)
    print(record.getvalue(),end="")
    lines.extend(record.getvalue().splitlines())
    levelpose=j(kit/"poses-after.json")["Table"]
    for key,unit in geo["c32_gear"].items():
        if not key.endswith("_Body"): continue
        rows=geo["parts"][key]
        def collision(poses):
            leg,truck,tyres=[load(kit/"stl"/r["stl"]).transform(
                np.array(poses[Path(r["stl"]).stem])[:3]) for r in rows]
            return abs((leg^(truck+tyres)).volume())
        a=collision(levelpose)
        b=collision(dict.fromkeys(levelpose,np.eye(4)))
        gate("AM35 Table "+key,a<5e-7 and round(b,6)==.001862,b<5e-7,
             f"deposited contact pose {a:.9f} mm³; CAD level {b:.9f} R-C32-CAD")
    for plate in ("p5","pjt"):
        job=gear/plate
        assert stream(job/"upright.gcode.3mf",1)==PINS[5 if plate=="p5" else 6]
        import upright_travel as Tsolve
        lv=Tsolve.bound(job,j(job/"travel.json"))
        short=j(a15/plate/"travel.json")
        meta,r=U.read(job)
        nose,_=C.split_black(C.load_unit(kit,"Gear_Nose")[0])
        pts={k:tuple(t.bounds.mean(axis=0)[:2]) for k,t in
             zip(("NL","NR"),sorted(nose,key=lambda t:t.centroid[1]))}
        cap,small,lower={},{},{}
        for n,p in meta["objects"].items():
            fam,hand=p["fam"],p["hand"]
            info=H.unit_info("Gear_"+hand+"_"+fam.title())
            (_,truck),_,_,_=U.sections(r,n,p)
            k=fam[0].upper()+hand
            pts[k]=info["X"],info["Y"]+info["o"]*np.mean(truck[.2].bounds[1::2])
            target=info["SEAT"]-C.TABLE
            cap[k]=target-lv[n]["level"]["loaded_limit"]
            assert abs(cap[k]-lv[n]["level"]["float_mm"])<1e-7
            small[k]=target-short[n]["level"]["loaded_limit"]
            lower[k]=cap[k]-(3.24 if fam=="wing" else 0)
            if fam!="wing": continue
            # z=4.08 ends the tapered ring, including its two long facets.
            # Compare the complete upper solids, not discrete cross sections.
            def upper(folder):
                return load(folder/(n+"_upright.stl")).trim_by_plane((0,0,1),4.08)
            original=upper(run4)
            def compare(folder):
                new=upper(folder)
                delta=new.bounding_box()[-1]-original.bounding_box()[-1]
                sym=abs((new-original).volume())+abs((original-new).volume())
                return abs(delta)<=.005 and sym<1e-8,delta,sym
            live,control=compare(job),compare(a15/plate)
            gate("AM35 "+plate+" "+n+" above ring",live[0],control[0],
                 f"Δ length {live[1]:.8f}, whole-solid XOR {live[2]:.9f} mm³; a15 {control[1]:.6f}/{control[2]:.4f}")
        travel=min(e["level"]["down"]-e["level"]["up"] for n,e in lv.items() if n.startswith("wing"))
        def test(k):
            return C.summary(C.table(pts,k,travel,.05,210.36,pts["BR"][1],pts["WR"][1],C.wing_tip_y(kit)))
        result=test(cap)
        for fault,label in ((small,"a15 −3.200 legs in C31c"),(lower,"C31c legs in −3.240 host")):
            err=test(fault)
            gate("AM35 "+plate+" inverted stance",result["fails"]==0 and err["fails"]==32,not err["fails"],
                 f"0/32, wing {cap['WL']:.6f}; {label} float {fault['WL']:.6f} fails {err['fails']}/32 {err['g_W']}")
    import c32freeze
    c32freeze.qualify(kit,gear,Path(os.environ["C32_AONLY"]),gate)


if __name__=="__main__": certify(*(Path(a).resolve() for a in sys.argv[1:]))
