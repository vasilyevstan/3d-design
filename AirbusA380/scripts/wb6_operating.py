"""Reopen §18.13i as ONE four-main CAD issue. Final geometry, no slicing.

python -B wb6_operating.py OUT J2_ISSUE issue|motion|fixed|changed-stand|native|tip|verify
OUT must be fresh for issue. The rig exposes the full raw J2 domain. The UI
does not enforce contact, drive a truck to a desired pitch or promise motion.
"""
import sys, copy, math
from functools import lru_cache
from pathlib import Path
import numpy as np
from wb6_index import (BASE,ISS,REL,RHASH,J,I,MIR,Y,ROOT,INPUT,FP,tf,xyz,rot,tr,common,
                       vol,source_mesh,read,sha,put,archive,bits,load,bounds,vv,md,distance)
from wb5_kit import Package,interval
from option_a_installed import fixed
from option_a_evidence import mass

SERVICE=REL.parent/"service/fittings2/world-DOWN-overlay.json"

class Article(Package):
    def __init__(self,out,trial):
        trial=Path(trial).resolve();out=Path(out).resolve()
        if out==BASE or REL.parent not in out.parents:raise ValueError("use fresh run6 output")
        super().__init__(BASE,BASE.parent/"B/build6",BASE.parent/"doors2")
        self.trial=trial;self.out=out
        self.q=read(trial/"issue.json")
        old=read(BASE/"issued.json");over=read(trial/"overlay.json")
        if sha(BASE/"issued.json")!=ISS or sha(REL/"owners.json")!=RHASH or over["base_issue_sha256"]!=ISS:
            raise ValueError("unrecognised stock")
        if (out/"issued.json").exists() and read(out/"issued.json")["source_J2"]!=[str(trial/"issue.json"),sha(trial/"issue.json")]:
            raise ValueError("wrong candidate for this integration")
        self.rows=copy.deepcopy(old["rows"]);self.assets=dict(old["assets"])
        self.hosts=copy.deepcopy(self.hosts)
        self.fits=read(REL/"owners.json");srv=read(SERVICE)["rows"]
        for h in "RL":
            g="B"+h
            for n in ("truck","yoke"):
                ref=over["rows"][g+":"+n];m=source_mesh(ref["path"],ref["sha256"])
                lab=g+":"+n;key=lab+" | WB6 J2 DOWN"
                self.rows[lab]={"n":key,"T":I.tolist()}
                self.assets[key]=[ref["path"],ref["sha256"]];self.P[g][n]=m
            for n in ("shared-support","aft-leaf","fore-leaf"):
                lab="door"+h+":"+n;oldrow=self.doors[lab]
                ref=self.q["local"][h]["support"] if n=="shared-support" else self.fits[h][n]
                self.doors[lab]=dict(oldrow,path=ref[0],sha256=ref[1])
                self.assets["B-"+oldrow["id"]]=ref
            self.hosts[h]["opened"]=srv["host"+h]
        self.overlay=dict(base_issue_sha256=ISS,rows=srv|over["rows"])

    def issue(self):
        self.out.mkdir(parents=True,exist_ok=False)
        deps={str(f):sha(f) for f in (BASE/"issued.json",self.trial/"issue.json",self.trial/"overlay.json",
                                      REL/"owners.json",REL/"poses.json",SERVICE)}
        for ref in self.assets.values():
            if sha(ref[0])!=ref[1]:raise ValueError(ref)
        for lab in self.labels:
            assert len(bits(self.part(lab,0.)))==1
        assert all(len(bits(self.door(lab,0.,1.)))==1 for lab in self.doors)
        assert len(self.q["exact_lower_STL"])==18
        put(self.out/"issued.json",dict(status="HOLD — no installed motion or print authorization",dependencies=deps,
            source_J2=[self.trial/"issue.json",sha(self.trial/"issue.json")],assets=self.assets,rows=self.rows,
            doors=self.doors,routes=self.R,host=self.hosts,fixed=self.frozen,source_integrated3=ISS,
            native_DOWN_J2=J,unchanged_lower_stl=self.q["exact_lower_STL"],physical_domain="ask reopened stop/index",
            raw_J2_input_deg=INPUT,nominal_B_top_deg=17.5,guide_variant=self.q["kind"],glue=False,slicing=False))
        put(self.out/"service-overlay.json",self.overlay)
        print("ISSUE: 36 gear + 6 closure owners, all connected; 18/20 lower STL unchanged; both complete opened hosts retained.")


def stand(k):
    fixed(k)
    changed_stand(k)


def changed_stand(k):
    general=read(k.out/"fixed.json")
    assert len(general["nominal_or_release_cover"])==126 and len(general["extraction"])==84
    # A full circle enclosing the exact X/Z radius per 0.12 mm Y slab: MORE
    # than all old/new B pitch angles including diagnosed forbidden positions.
    # The unchanged 18 inherited lower rows transfer by STL and route.
    from wb5_door_gauge import slabs
    tab={};withdraw={};controls={}
    ds=np.asarray(read(k.src/"tip.json")["display"]);di=np.linalg.inv(ds)[:3,:3]@[0,0,-1.]
    for h in "RL":
        name="B"+h+":truck";M=MIR[h];m=tf(k.part(name,0.),M)
        rings=[]
        for v in slabs(m,.12):
            rad=np.linalg.norm((v-J)[:,[0,2]],axis=1).max()+.00002
            lo,hi=v[:,1].min()-.00002,v[:,1].max()+.00002
            mat=tr([J[0],lo,J[2]]);mat[:3,:3]=np.column_stack(([1,0,0],[0,0,-1],[0,1,0]))
            rings.append(tf(md.Manifold.cylinder(hi-lo,rad/np.cos(np.pi/64),rad/np.cos(np.pi/64),64),mat))
        env=tf(md.Manifold.batch_boolean(rings,md.OpType.Add),M)
        @lru_cache(None)
        def place(c):return tf(env,k.motion_matrix(name,c))
        ctl=[vol(tf(m,rot(J,-Y,p))-tf(env,M)) for p in (-3.44,17.7,66.,95.,133.)]
        bad=vol(m-tf(env,M).translate([0,.66,0]));assert max(ctl)<1e-6 and bad>.2
        controls[h]=dict(lost_mm3=ctl,displaced_cover_lost_mm3=bad)
        for n in k.frozen:
            fixed0=k.fixed(n);tab[h+"/"+n]=interval(lambda t,c:distance(place(t),fixed0,c),k.rate(name))
        for t in (0.,1.):
            x=place(t);beyond=np.max(xyz(vv(k.fixed("stand")),ds)[:,2])-25-np.min(xyz(vv(x),ds)[:,2])
            withdraw[f"{h}/{t:g}"]=dict(interval(lambda s,c:distance(x.translate(-25*s*di),k.fixed("stand"),c),25.),beyond=beyond)
    put(k.out/"changed-lower-stand.json",dict(inherited_exact=k.q["exact_lower_STL"],all_360=tab,extraction=withdraw,
        controls=controls,reopened_issue=sha(k.out/"issued.json"),baseline_fixed=sha(BASE/"fixed.json")))
    print("CHANGED LOWER 360",sum(z["pass_bound"] for z in tab.values()),"/6; withdrawal",
          sum(z["pass_bound"] and z["beyond"]<0 for z in withdraw.values()),"/4; NEGATIVE CONTROL OK displaced lower cover.")


def native(k,service=None,loads=None):
    # Retain exact actual intermediate lock stocks and original independent
    # controls. Rebind the target matrices for the different DOWN mesh frames.
    old=read(BASE/"inspection/native-index.json");prev=read(BASE/"issued.json")
    d=copy.deepcopy(old); A={};d["main_rows"]=k.rows
    # Bind the viewport to THIS run's actual measurements. The two indices
    # are not copies of run5 certificates; name precisely what is not proved.
    service=Path(service or k.out.parent/"service/integrated-final1").resolve()
    loads=Path(loads or k.out.parent/"loads6").resolve()
    decision=read(service/"decision.json")
    assert decision["overlay_sha256"]==sha(k.out/"service-overlay.json")
    assert Path(read(loads/"inputs.json")["issue"]).resolve()==k.trial/"issue.json"
    for f,h in decision["measurement_SHA256"].items():
        if sha(service/f)!=h:raise ValueError(f)
    dep=lambda f:[str(f),sha(f)]
    put(k.out/"locks.json",dict(status="HOLD",issue=sha(k.out/"issued.json"),
         measured_B_release_and_suppressions=dep(service/"decision.json"),
         measurement_refs={s:dep(service/s) for s in decision["measurement_SHA256"]},
         B_UP_free_body={h:dep(loads/(h+"-LP.json")) for h in "RL"},
         scope=decision["tests"],undisturbed_W_actuator_shapes_only=dep(BASE/"locks.json"),
         no_installed_W_or_B_pass=True))
    for h in "RL":
        for n,key in (("range","source"),("controls","issue"),("bounds","issue")):
            assert read(k.out/(n+"-"+h+".json"))[key]==sha(k.trial/"issue.json")
    put(k.out/"matched-travel.json",dict(status="HOLD",input_deg=INPUT,issue=sha(k.out/"issued.json"),
         crank_and_door_schedules=dep(k.out/"states.json"),neutral_pose_pair_results=dep(k.out/"motion.json"),
         physical_angular_samples={h:dep(k.out/("range-"+h+".json")) for h in "RL"},
         continuous_rotor_clearance={h:dep(k.out/("bounds-"+h+".json")) for h in "RL"},
         forbidden_input_controls={h:dep(k.out/("controls-"+h+".json")) for h in "RL"},
         attained_native_skin_limits={h:dep(REL/("boundary-"+h+".json")) for h in "RL"},
         scope="No alternate crank, scripted pitch path or admission by a door. Zero lower bounds are not attained interferences."))
    for g,r in d["groups"].items():
        if g[0]=="B":assert r["pitch_limits"]==list(INPUT)
    for case in d["checks"]:
        for row in case["objects"]:
            lab=row["owner"]
            if lab in k.rows and lab.split(":")[1] in ("truck","yoke") and lab[0]=="B":
                row["M"]=np.array(row["M"])@np.linalg.inv(np.array(prev["rows"][lab]["T"]))@k.rows[lab]["T"]
                row["asset"]=k.rows[lab]["n"]
            ref=k.assets.get(row["asset"],old["assets"].get(row["asset"]))
            if not ref:raise ValueError(row)
            A[row["asset"]]=ref
    for states in d["mount_stations"].values():
        for id in states:A[id]=old["assets"][id]
    for id in d["fixed"]:A[id]=old["assets"][id]
    d["assets"]=A;d["inspection_only"]=[]
    # New true physical witness scenes, NOT the previous run's failure meshes.
    for h in "RL":
        g=load(k.trial,h);F=MIR[h]
        for title,a,b,N,ids in [
                ("Physical stop 18.5",g["stopdog"],g["stoppad"],rot(J,-Y,18.5),("truck dog","yoke stop")),
                ("UP index +3",g["runner"],g["indexhigh"]+g["indexlow"],tr(k.motion_matrix("B"+h+":truck",1.)[:3,3]@F[:3,:3])@rot(J,-Y,3.),("runner","index walls")),
                ("Native transit 0.375",tf(k.part("B"+h+":rotor0",.375),F),tf(k.host(h),F),I,("rotor0","opened host"))]:
            first=tf(a,N);hit=first^b
            if vol(hit)<1e-8:raise ValueError((h,title,"no physical contact"))
            root=k.out/"inspection"/"intersections";rows=[]
            for id,m in [(ids[0],first),(ids[1],b),("intersection",hit)]:
                key=h+" "+title+" "+id;f=archive(root/(key+".npz"),tf(m,F));A[key]=f
                rows.append(dict(owner=id,asset=key,M=I))
            d["inspection_only"].append(dict(name=title+" "+h,rows=rows,common_mm3=vol(hit)))
    base=BASE/"inspection/A380-WB4-run5-HOLD.blend";d.update(source_book=[str(base),sha(base)],filename="A380-WB6-J2-HOLD.blend",
          issued_sha=sha(k.out/"issued.json"),locks_sha=sha(k.out/"locks.json"),travel_sha=sha(k.out/"matched-travel.json"),
          scope="Full -3.44..95 user-commandable raw input; measured physical exclusions and failures in matched-travel. No driver clamp.")
    put(k.out/"inspection/native-index.json",d)


def verify(k):
    idx=read(k.out/"issued.json");n=0
    for pair in [*idx["dependencies"].items(),*idx["assets"].values(),*idx["unchanged_lower_stl"].values()]:
        if sha(pair[0])!=pair[1]:raise ValueError(pair)
        n+=1
    old=read(BASE/"issued.json")
    for g in k.R:
        assert k.R[g]==old["routes"][g]
    dep=read(k.out/"inspection/reopened.json")
    assert sha(dep["file"])==dep["sha256"] and dep["operating_mains"]+dep["doors"]==42
    assert len(read(k.out/"fixed.json")["extraction"])==84 and read(k.out/"motion.json")["poses"]==147
    print("VERIFIED",n,"source references; 42 operating owners; 147 commands; native sha256",dep["sha256"])


if __name__=="__main__":
    k=Article(sys.argv[1],sys.argv[2])
    def opt(flag):return sys.argv[sys.argv.index(flag)+1] if flag in sys.argv else None
    {"issue":k.issue,"fixed":lambda:stand(k),"changed-stand":lambda:changed_stand(k),"motion":k.motion,"tip":lambda:mass(k),"native":lambda:native(k,opt("--service"),opt("--loads")),
        "verify":lambda:verify(k)}[sys.argv[3]]()
