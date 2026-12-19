"""One WB4 operating article in native aircraft FS mm. No slicing or N1/stand edits.
wb5_kit.py NEW_DIR GEOMETRY_DIR issue|motion|locks|fixed|local|cuts|travel|native
GEOMETRY_DIR is the explicit two-handed B issue, never a 'latest' symlink.
"""
import sys, itertools
from functools import lru_cache
from pathlib import Path
import numpy as np
from option_a_four import (Kit,Four,SEL,I,MIR,SRC,FP,tf,tr,rot,frame,xyz,md,vv,bounds,vol,union,
    hull,distance,common,witness,interval,sha,read,put,verify_map,bits,source_mesh,archive,delta)
import wb5_body as body
import wb5_w_relief as wing
from option_a_installed import axes, locks, fixed
from option_a_four_travel import Bench, check_joints,record,rectangles
from wb5_body_balance import assess

ROOT=SEL.parent/"run5"
SCRIPT=Path(__file__).resolve().parent
OLDHASH="c861ccd16bc559efaa9871a3429df43d3c342aac21ce6f09598fb0e062b3ee54"

class Package(Kit):
    def __init__(self,out,bc,doors=None):
        self.out=Path(out).resolve();self.bc=Path(bc).resolve()
        if not (ROOT in self.out.parents and self.out.parent==ROOT and self.out.name.startswith("integrated")):
            raise ValueError("use fresh run5/integratedN")
        verify_map({str(SEL/"issued.json"):OLDHASH});self.parent=Four(SEL)
        p=self.parent
        for n in ("src","work","saved","oldR","oldparts","schedules","frozen","hosts","labels"):setattr(self,n,getattr(p,n))
        existing=read(self.out/"issued.json") if (self.out/"issued.json").exists() else {}
        self.dd=Path(doors or existing.get("door_geometry_dir",ROOT/"doors")).resolve()
        if existing and self.dd!=Path(existing.get("door_geometry_dir",ROOT/"doors")):raise ValueError("wrong door stock")
        self.specs=p.specs
        self.ap=dict(W=wing.load(p),B=body.Handed(p,self.bc))
        self.P={g:self.ap[g[0]].parts(g[1]) for g in p.P}
        self.R={g:self.ap[g[0]].route(g[1]) for g in self.P}
        self.doors={"door"+q["hand"]+":"+q["name"]:q for q in read(self.dd/"scene.json")["assets"]}
        assert self.doors.keys()==p.doors.keys()
        self.rows={};self.assets={}
        if (self.out/"issued.json").exists():
            idx=read(self.out/"issued.json");verify_map(idx["dependencies"])
            assert idx["B_geometry_dir"]==str(self.bc)
            self.rows,self.assets=idx["rows"],idx["assets"]

    def issue(self):
        self.out.mkdir(parents=False,exist_ok=False)
        dep={path:sha(path) for path in (SEL/"issued.json",SEL/"DECISION.json",self.dd/"scene.json",
             wing.OUT/"adapter.py",wing.base.OUT/"adapter.py",self.bc/"R/geometry.json",self.bc/"L/geometry.json",
             SCRIPT/"wb5_body.py",SCRIPT/"wb5_w_relief.py",SCRIPT/"wb5_w_adapter.py")}
        ref=self.parent;receipt={};unchanged={}
        for lab in self.labels:
            g,n=lab.split(":");h=g[1];m=self.P[g][n]
            assert len(bits(m))==1,(lab,bits(m))
            d=delta(m,ref.part(lab,0.));same=max(d["added"],d["removed"])<.000025
            lower=n not in ("drive","slave","yoke","mount")
            if same:
                z=ref.rows[lab];row={"n":z["n"],"T":z["T"]};file=ref.assets[z["n"]]
            else:
                assert not lower
                row=dict(n=lab+" | WB5 DOWN",T=I);file=archive(self.out/"cad"/(g+"-"+n+".npz"),m)
            self.rows[lab]=row;self.assets[row["n"]]=file
            frozen=tf(source_mesh(*file),np.array(row["T"]));e=delta(frozen,m)
            assert e["added"]+e["removed"]<.00004 and len(bits(frozen))==1,(lab,e)
            if lower:
                assert same and file[0].lower().endswith(".stl") and sha(file[0])==file[1]
                err=max(np.linalg.norm(xyz(vv(m),self.motion_matrix(lab,t))-xyz(vv(m),ref.motion_matrix(lab,t)),axis=1).max() for t in (0.,1.))
                assert err<1e-8
                unchanged[lab]=dict(stl=file,max_endpoint_error_mm=err)
            if n=="mount":
                released=self.ap[g[0]].mount(h,1.)
                tag=g+" | WB5 released";afile=archive(self.out/"cad"/(g+"-released.npz"),released)
                q=source_mesh(*afile);e2=delta(q,released)
                assert len(bits(q))==1 and e2["added"]+e2["removed"]<.00004,(g,e2)
                self.assets[tag]=afile;row["released"]=dict(n=tag,T=I)
            receipt[lab]=dict(source=file,one_body_mm3=bits(frozen),same_asset_as_run4=same,symmetric_roundtrip_mm3=e["added"]+e["removed"],vs_run4_mm3=d)
        for n,z in self.doors.items():
            key="B-"+z["id"];self.assets[key]=[z["path"],z["sha256"]]
            assert len(bits(source_mesh(*self.assets[key])))==1
        assert (len(self.rows),len(unchanged),len(self.doors))==(36,20,6)
        key="BR:drive";r=receipt[key]["vs_run4_mm3"];assert min(r["added"],r["removed"])>5
        put(self.out/"issued.json",dict(status="WB4 four-main diagnostic issue, HOLD",dependencies={str(k):v for k,v in dep.items()},
            B_geometry_dir=str(self.bc),door_geometry_dir=str(self.dd),W_adapter=str(wing.OUT/"adapter.py"),rows=self.rows,assets=self.assets,
            routes=self.R,doors=self.doors,source_run4=[str(SEL/"issued.json"),OLDHASH],receipt=receipt,exact_lower=unchanged,
            frozen_A_reference_only=self.frozen,units="aircraft FS mm, DOWN",release_approved=False,glue=False,
            transforms="Meshes already handed; use motion_matrix. W routes already handed. Conjugate B canonical once. Door flight matrix then local hinge; DOWN fractions fore 1 aft 0."))
        print("ISSUE 36 connected mains, 6 closure owners, 20 exact native lower STL hashes; NEGATIVE CONTROL OK old BR substitution",r,flush=True)

    @lru_cache(None)
    def cover(self,g):
        u,h=g;a=self.ap[u];f=a.features(h);e=a.features(h,1.)
        if u=="W":
            # The leaf follows a cubic shape with displacement bounded by the
            # stroke (1.34) plus transverse section rotation. A loose bounding
            # box is used only for clearance; a box hit is never called contact.
            lo,hi=bounds(f["flexure"]);guard=a.stroke+2.
            leaf=md.Manifold.cube(hi-lo+2*guard).translate(lo-guard)
            z=[f[n] for n in wing.base.STATIC]+[leaf]
            for n in ("selector","dog"):z.append(hull(f[n],e[n]))
        else:
            s=read(SEL/"B/selected.json")["hands"][h]
            d=np.asarray(s["ground_FS"])[:3,:3]@read(self.work/"B/selected.json")["hands"][h]["flex"]["stroke_vec"]
            z=[f[n] for n in ("base","down-stop","up-stop")]+[hull(f["leaf"],f["leaf"].translate(d))]
            for n in ("carrier","dog"):z.append(hull(f[n],e[n]))
        return union([*z,*[a.mount(h,k) for k in (0.,.25,.5,.75,1.)]])

def signed_flanks(A,B,p,u):
    """Best plane through the extended rod axis. In its normal cross section
    find the support of conv(A, -B) nearest zero. For an outside origin the
    optimum is an edge or vertex; for an inside origin an edge. A centroid
    or disjoint bounding boxes would not give the separating half-spaces."""
    from scipy.spatial import ConvexHull
    u=np.array(u)/np.linalg.norm(u);e=np.eye(3)[np.argmin(abs(u))];e=e-u*(e@u);e/=np.linalg.norm(e);v=np.cross(u,e)
    pa=vv(A)-p;pb=vv(B)-p;M=np.stack((e,v),axis=1);cloud=np.vstack((pa@M,-pb@M))
    poly=ConvexHull(cloud);verts=cloud[poly.vertices];dirs=np.vstack((-poly.equations[:,:2],verts))
    dirs=dirs[np.linalg.norm(dirs,axis=1)>1.e-10];dirs/=np.linalg.norm(dirs,axis=1)[:,None]
    best=(verts@dirs.T).min(0).argmax();n=M@dirs[best];a=(pa@n).min();b=-(pb@n).max();lower=min(a,b)-FP
    return dict(minimum_opposed_margin_mm=min(a,b),guide_side_min_mm=a,return_side_min_mm=b,normal=n,
                whole_solids_opposite_sides=bool(lower>0.),opposed_radius_plus_running_planes=bool(lower>=.65))

def local(k):
    D={};wneg={};bneg={};other={};ep={}
    a=Bench(k)
    for h in "RL":
        w,b="W"+h,"B"+h;wa,ba=k.ap["W"],k.ap["B"];wf,bf=wa.features(h),ba.features(h);B=bf["ground-return-1"]^ba.mount(h,0.)
        W=wf["guide"]^wa.mount(h,0.);old=k.parent;wg=old.ap["W"].features(h)["guide"];br=old.ap["B"].features(h)["ground-return-1"]
        ctrl=common(wg,br);assert ctrl>(5.12 if h=="R" else .016)
        tool=hull(wa.tool(h,0.,.5/np.cos(np.pi/96)),wa.tool(h,1.,.5/np.cos(np.pi/96)))
        btool=hull(ba.tool(h,0.,True),ba.tool(h,1.,True))
        pth=wa.tool_path(h);axis=pth["axis"];point=pth["end"]
        # Prove a clearance actually against the release device, as well as a
        # signed return-spine half-space. Separately report the whole keyed guide.
        wg5=wf["guide-base"]^wa.mount(h,0.);loss=vol(wg5-wg)
        newstem=(wg5-wg)^W
        assert vol(newstem)>3
        stat=dict(guide_return=witness(W,B,1.25),W_release_tool_B_return=witness(tool,B,1.25),W_release_tool_W_guide=witness(tool,W,1.25),
             B_release_tool_W_guide=witness(btool,W,1.25),W_guide_key_core_bond_mm3=common(wf["guide"],wf["core"]),
             source_crossed_pair_mm3=ctrl,full_guide_half_plane=signed_flanks(W,B,point,axis),
             new_folded_spine_half_plane=signed_flanks(newstem,B,point,axis),changed_spine_mm3=loss)
        live={}
        for s,t in itertools.product((0.,.25,.5,.75,1.),repeat=2):
            qm=wa.mount(h,s);bm=ba.mount(h,t)
            q=witness(qm,bm,.40);live[f"{s:g}/{t:g}"]=q
        ref4=read(SEL/"mated-journal.json")["same_handed_boolean_material"][h]
        shaft=source_mesh(*ref4["distal wrist"]);eyes=source_mesh(*ref4["journal+load strap"])
        q=k.part(w+":yoke",0.);z=k.part(w+":drive",0.)
        # Re-use only unchanged stock/wheel transforms, no claim about changed
        # stationary guide, new B cage or whole W yoke from this witness.
        dr=vol(shaft-z);e=vol(eyes-q);assert dr<.00004 and e<.00004
        olddrive=k.parent.part(w+":drive",0.);assert vol(z-olddrive)+vol(olddrive-z)<.00004
        rr=k.R[w];rr0=old.R[w]
        assert all(np.max(abs(np.asarray(rr[n])-rr0[n]))<1e-12 for n in ("A1","A2","B1","B2","axis","angle"))
        dx=max(np.max(abs(k.motion_matrix(b+":rotor0",t)-old.motion_matrix(b+":rotor0",t))) for t in np.linspace(0,1,145))
        # All crank radii, d and angle are held (not just sampled stations).
        r=k.R[b];r0=old.R[b]
        assert dx<1e-10 and r["angle"]==r0["angle"] and np.allclose(r["axis"],r0["axis"],atol=1e-14)
        assert np.max(abs(np.subtract(r["B1"],r["A1"])-np.subtract(r0["B1"],r0["A1"])))<1e-10
        wneg[h]=dict(pinned_source_wrist_and_journal=ref4,shaft_outside_mm3=dr,eye_strap_outside_mm3=e,
                 W_drive_delta_mm3=vol(z-olddrive)+vol(olddrive-z),B_crank_translation_error=dx,
                 run4_travel_sha=sha(SEL/"matched-travel.json"),run4_wrist_source_sha=sha(SEL/"journal-purchase.json"),
                 scope="Drive+named journal and unchanged wheels at identical courses only; no mount/yoke/stand or installation inheritance.")
        K=MIR[h];rp=np.array(r["axis"]);j=body.spec(h)[2];off=j["offset"];rad=j["config"]["shaft"];heads={}
        for n,nn in (("drive","B1"),("slave","B2")):
            P=tf(k.P[b][n],K);cy=tf(k.P[b]["yoke"],K);q=P^body.bt.disc(np.array(r[nn]),rp,off+2.467,off+2.97,rad+.344)
            shift=-1.05*rp;hit=witness(q.translate(shift),cy,1.)
            whole=common(P.translate(shift),cy);no=common((P-q).translate(shift),cy)
            assert abs(whole-no-hit["common_mm3"])<2e-6
            heads[n]=dict(installed=witness(q,cy,1.),straight_assembly=hit,restored_head_mm3=vol(q),
                   whole_rocker_at_probe_mm3=whole,whole_without_head_mm3=no,shift_FS=K[:3,:3]@shift,
                   removed_head_same_probe_mm3=common((P-q).translate(shift),cy^q.translate(shift)))
        bneg[h]=heads
        D[h]=dict(stationary=stat,independent_whole_mounts=live,
             worst_whole_common_mm3=max(z["common_mm3"] for z in live.values()),
             min_whole_sample_raw_mm=min(z["raw_mm"] for z in live.values()))
        for n,t in (("drive",0.),("slave",1.)):
            for otherg in (w,b):
                ob=k.part(otherg+":"+n,t);other[otherg+" "+n+" host"]=witness(ob,k.host(h),.65)
        for tag,n,leaf,t,ph,sp in (("fore FLIGHT","rotor0","fore-leaf",1.,45.,0.),("aft DOWN","rotor2","aft-leaf",0.,45.,87.)):
            wheel=a.real("B",h,n,t,ph,sp);door=k.door("door"+h+":"+leaf,0.,t);m=wheel^door
            q=dict(wheel=b+":"+n,leaf="door"+h+":"+leaf,current=witness(wheel,door,.65),command=[t,0.,ph,sp],
                   old=witness(wheel,k.parent.door("door"+h+":"+leaf,0.,t),.65),wrongly_parked=witness(wheel,k.door("door"+h+":"+leaf,1.,t),.65))
            if vol(m)>1.e-7:q["witness"]=archive(k.out/"witness"/(h+"-"+tag+".npz"),m)
            ep[h+" "+tag]=q
        for n in ("drive","slave"):
            assert heads[n]["straight_assembly"]["common_mm3"]>.1
            assert heads[n]["removed_head_same_probe_mm3"]<1.e-6
        assert ep[h+" fore FLIGHT"]["current"]["common_mm3"]>.41 and ep[h+" fore FLIGHT"]["wrongly_parked"]["common_mm3"]<1e-6
        oldup=common(k.parent.part(w+":slave",1.),k.parent.part(w+":yoke",1.))
        ep[h+" W UP slave/yoke"]=dict(now=witness(k.part(w+":slave",1.),k.part(w+":yoke",1.),1.),old_common_mm3=oldup)
        ep[h+" B DOWN drive/slave"]=dict(now=witness(k.part(b+":drive",0.),k.part(b+":slave",0.),1.),
             old_common_mm3=common(k.parent.part(b+":drive",0.),k.parent.part(b+":slave",0.)))
        print("SEPARATE",h,"old guide/return common",ctrl,"new guide/return",stat["guide_return"],"tool raw",stat["W_release_tool_B_return"]["raw_mm"],
              "both complete mounts raw at 25 states",D[h]["min_whole_sample_raw_mm"],flush=True)
    put(k.out/"local.json",dict(issue=sha(k.out/"issued.json"),stationary=D,wrist_condition=wneg,axial_insertion=bneg,
        endpoint_certificates=ep,host=other,opposite_B_roots=witness(k.part("BR:mount",0.,0.),k.part("BL:mount",0.,0.),1.25),
        scope="Attained and named material results only, not a five-unit or manufacturing clearance pass."))
    print("NEGATIVE CONTROL OK run4 stationary returns intersect, run4 head/wrist references and wrong-parked closure",flush=True)

def integrated_cuts(k,fdir):
    result={}
    for h in "RL":
        name=h+"-sections.json";root=Path(fdir);q=read(root/name);assert q["source"]==sha(k.bc/h/"geometry.json")
        pf=q["proof"];saw=[source_mesh(*v) for v in pf["FS_saws"]]
        b,w=k.ap["B"],k.ap["W"];f=b.features(h);host=max(k.host(h).decompose(),key=vol)
        marks=[f["terminal-"+str(i)]^host for i in range(2)]+[f["ground-eye-marker-"+str(i)] for i in range(4)]
        S=k.door("door"+h+":shared-support",0.,1.);other="L" if h=="R" else "R";res=[]
        for wg,bg in ((0.,0.),(.375,.75),(1.,1.)):
            base=b.mount(h,bg);neighbours=union([w.mount(h,wg),b.mount(other,1.-bg),w.mount(other,1.-wg),S,
                k.door("door"+other+":shared-support",0.,1.)])
            for idx in ([],[0],[1],[0,1]):
                cutter=union(saw[i] for i in idx) if idx else saw[0].translate([45.,0,0])
                alone=base-cutter;arr=[]
                for article in (alone,alone+neighbours):
                    ids=assess(article,marks,cutter.translate([90.,0,0]));p=ids["idx"]
                    ids["expected_severance"]=bool(ids["minimum_marker"]>.997 and np.all(p[2:]==p[2]) and
                               all((p[i]!=p[2])==(i in idx) for i in (0,1)) and (len(idx)!=2 or p[0]!=p[1]))
                    arr.append(ids)
                assert arr[0]["expected_severance"]
                res.append(dict(B_release=bg,W_release=wg,removed=idx,B_only=arr[0],other_grounds_present_uncut=arr[1]))
        # Do not let metal protruding through the intended host present itself
        # as one of the two allowed ground reactions.
        tips=f["terminal-0"]+f["terminal-1"];over=common(b.mount(h,0.)-tips,host)
        result[h]=dict(cases=res,principal_lands_mm3=list(map(vol,marks[:2])),additional_B_base_in_principal_mm3=over,
            valid_with_uncut_neighbours=sum(z["other_grounds_present_uncut"]["expected_severance"] for z in res),
            hypothetical_union_only="Unite at the two designated host landings for an integral build. Other host intrusion is an installation defect, NOT a glue, clamp, bearing force or load path.")
        print("GROUND",h,len(res),"/12 isolated;",result[h]["valid_with_uncut_neighbours"],"/12 with other W/B/support;",
              "positive pads",result[h]["principal_lands_mm3"],"NEGATIVE CONTROL OK B-only neck removals",flush=True)
    put(k.out/"return-cuts.json",dict(issue=sha(k.out/"issued.json"),hands=result))

def travel(k):
    a=Bench(k);local=read(k.out/"local.json");cert={};att={};proof={}
    C={}
    for u,n in (("W","rotor0"),("W","rotor1"),("B","rotor0"),("B","rotor2")):
        C[u,n],proof[u+" "+n]=a.cover(u,n)
    for h in "RL":
        w,b="W"+h,"B"+h
        for lab,n in ((b+":rotor0","rotor0"),(b+":rotor2","rotor2")):
            Z=tf(C["B",n],MIR[h]);Y=k.part(b+":yoke",0.);A=k.fixed("wall")
            if n=="rotor0":
                cert[lab+" / A wall"]=interval(lambda t,c:distance(tf(Z,k.motion_matrix(lab,t)),A,c),k.rate(lab),cap=1.6)
            if n=="rotor2":
                d=distance(Z,Y,4.)-FP
                cert[lab+" / B yoke all crank"]=dict(lower_raw_mm=d,lower_after_005_mm=d-.05,pass_bound=d>=.15,identical_carriage_translation=True)
                z=a.real("B",h,n,0.,95.,0.)
                att[h+" B rear at +95"]=dict(new=witness(Y,z),old=witness(k.parent.part(b+":yoke",0.),z))
        for wh in "RL":
            drv="W"+wh+":drive";br=b+":rotor0";g0=k.ap["W"].features(wh)["guide"]
            wr=tf(C["B","rotor0"],MIR[h]);bounded=lru_cache(None)(lambda t:tf(wr,k.motion_matrix(br,t)))
            cert[drv+" / "+br]=rectangles(lambda w,t,c:distance(k.part(drv,w),bounded(t),c),[k.rate(drv),k.rate(br)])
            cert["W"+wh+" guide / "+br]=interval(lambda t,c:distance(g0,bounded(t),c),k.rate(br),cap=1.6)
        for n in ("rotor0","rotor1"):
            src=k.part(w+":drive",0.);wr=tf(C["W",n],MIR[h]);r=k.R[w]
            sp=np.deg2rad(abs(r["angle"]))*np.linalg.norm(np.cross(vv(src)-r["B1"],r["axis"]),axis=1).max()+FP
            cert[w+" drive / "+n]=interval(lambda t,c:distance(tf(src,rot(r["B1"],r["axis"],t*r["angle"])),wr,c),sp,cap=1.6)
        for u in (w,b):
            for n in ("drive","slave","yoke"):
                lab=u+":"+n
                for t in np.linspace(0,1,33):
                    ob=k.part(lab,t);record(att,lab+" / host",ob,k.host(h),[t])
                    record(att,lab+" / own released root",ob,k.part(u+":mount",0.,1.),[t])
            # Independent neighbouring crank. Don't synchronise a crossing away.
            m="B"+h if u==w else w
            for t,tt in itertools.product(np.linspace(0,1,15),repeat=2):
                record(att,u+" drive / "+m+" slave",k.part(u+":drive",t),k.part(m+":slave",tt),[t,tt])
        cert[b+" drive/slave"]=interval(lambda t,c:distance(k.part(b+":drive",t),k.part(b+":slave",t),c),k.rate(b+":drive")+k.rate(b+":slave"),cap=.60)
    assert att["R B rear at +95"]["old"]["common_mm3"]>5 and att["L B rear at +95"]["old"]["common_mm3"]>16
    out=dict(issued_sha=sha(k.out/"issued.json"),closures=check_joints(k),endpoint_certificates=local["endpoint_certificates"],continuous=cert,
             attained=att,allowance=.05,required_raw=.15,covers=proof,scope="Only named continuous bounds; complete scheduled 42-owner test in motion.json is sampled.")
    put(k.out/"matched-travel.json",out)
    print("MATCHED continuous",sum(v["pass_bound"] for v in cert.values()),"/",len(cert),
          "NEGATIVE CONTROL OK both old rear wheel/fork hits, undersized covers and wrist-bump",flush=True)

if __name__=="__main__":
    k=Package(sys.argv[1],sys.argv[2],sys.argv[sys.argv.index("--doors")+1] if "--doors" in sys.argv else None);arg=sys.argv[3]
    if arg=="cuts":integrated_cuts(k,sys.argv[4])
    elif arg=="service":
        from option_a_four_installation import service
        service(k)
    elif arg=="native":
        from option_a_four_native_data import build
        build(k,"A380-WB4-run5-HOLD.blend",SEL/"inspection/A380-OptionA-four-main-run4-HOLD.blend")
    else:{"issue":k.issue,"local":lambda:local(k),"travel":lambda:travel(k),"locks":lambda:locks(k),"motion":k.motion,"fixed":lambda:fixed(k)}[arg]()
