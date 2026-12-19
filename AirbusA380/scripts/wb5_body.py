"""Re-seat both B purchases from the signed run4 wrench bank, not a scalar load.

Run with the coupon Python -B and a fresh output directory. World coordinates
are aircraft FS mm; all design and load calculations below are canonical RHS.
L solids are reflected once at the interchange boundary. No slicer or host edit.
"""
import sys, itertools
from pathlib import Path
from functools import lru_cache
import numpy as np

HOME = Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-OptionA-Correction.jt2deM")
SRC = HOME / "run4"
OUT = HOME / "run5"
sys.dont_write_bytecode = True
sys.path.insert(0,str(SRC/"B"))
import thrust as bt
from option_a_four import (Four, MIR, I, read, put, sha, archive, source_mesh, pure_module,
    tr, xyz, frame, tf, vv, bounds, vol, union, hull, common, distance, witness, bits, md, FP)
from option_a_installed import axes

FE = bt.ff
J = axes()[0]["B"][0]
BANK = HOME/"B/retained/actual.npz"
BANK_SHA = "74d1548c4cfbdd20ef80647ee9072905f74b5220a65b70b053de501953330ed9"
assert sha(BANK)==BANK_SHA

def spec(h):
    a,s,j,p,f=bt.spec(h)
    j["measured_carry_head"]=read(SRC/"B/F7-actual-faces"/("B"+h+".json"))["measured_faces"]
    return a,s,j,p,f

def shift_wrench(w,d):
    """Same load at the same J2; express it on a support transplanted by d."""
    w=np.array(w,copy=True)
    w[...,3:]-=np.cross(d,w[...,:3])
    return w

@lru_cache(None)
def source():
    return Four(SRC)

@lru_cache(None)
def baseline(h):
    _,_,j,p,f=spec(h); ss={}
    for face in ("DOWN-stop","DOWN-pawl"):
        E,C,labels,cols,valid,journ=FE.system(j,p,f,face)
        ss[face]=FE.Solver(E,C)
    A,B,G,H,a=FE.axes(j["route"]);tau=np.cross(a,B-A)
    prior=read(SRC/"B/F7-actual-faces"/("B"+h+".json"))
    controls=[]
    for name,row in prior["results"].items():
        for face,z in row["governing"].items():
            w=np.array(z["w"])
            v=ss[face].solve(w)
            assert abs(v-z["MPa"])<5e-6,(h,name,v,z["MPa"])
            controls.append(w)
    with np.load(BANK,allow_pickle=False) as bank:
        W=np.vstack([bank[s][:,-6:] for s in bank if s.startswith("B"+h)])
    for sg in (-1,1):
        ww=W[(W[:,:3]@tau)*sg>=0]
        for i in np.r_[ww.argmax(0),ww.argmin(0)]:controls.append(ww[i])
    samples=np.unique(np.array(controls),axis=0)
    return ss,tau,samples

def contact_screen(h,d):
    ss,tau,w=baseline(h)
    return max(ss["DOWN-stop" if a[:3]@tau<0 else "DOWN-pawl"].solve(a) for a in shift_wrench(w,d))

@lru_cache(None)
def bench(h):
    k=source();K=MIR[h];b=k.ap["B"];w=k.ap["W"]
    wf=pure_module(OUT/"W/adapter.py","wb5_body_w_ref").load(k)
    fm,fe=wf.features(h),wf.features(h,1.)
    # These are construction covers only, not pressure sources. Include the
    # rejected W add-on as an extra obstruction; never use its fake toe seat.
    W=union([fm[n] for n in ("core","guide","post","rail","passive-seat","down-stop","up-stop")]+
        [hull(fm["selector"],fe["selector"]),hull(fm["dog"],fe["dog"]),hull(fm["flexure"],fe["flexure"])])
    A=k.fixed("wall");f=b.features(h)
    old_return=f["ground-return-1"];core=f["base"]; guide=fm["guide"]
    rod=hull(wf.tool(h,0.,.5/np.cos(np.pi/96)),wf.tool(h,1.,.5/np.cos(np.pi/96)))
    oldg=w.features(h)["guide"]
    return [tf(q,K) for q in (old_return,core,guide,W,rod,A,oldg,max(k.host(h).decompose(),key=vol))]

def screen(h,dst):
    oldret,base,guide,W,rod,wall,oldguide,host=bench(h)
    _,s,j,p,f=spec(h); ss,tau,ws=baseline(h)
    tab=[]
    for d in itertools.product((-8.,-6.,-4.,-2.,0.,2.),(-10.,-8.,-6.,-4.,-2.,0.,2.),(-4.,-2.,0.,2.,4.)):
        est=contact_screen(h,d)
        tab.append(dict(d=d,pressure_screen_MPa=est))
    # Physical interference is not in the LP. Do not rank using force alone.
    for row in tab:
        if row["pressure_screen_MPa"]>11.5:continue
        d=np.array(row["d"]);new=base.translate(d);rr=oldret.translate(d)
        row["guide_gap"]=distance(guide,rr,.65);row["old_guide_gap"]=distance(oldguide,rr,.65)
        row["rod_gap"]=distance(rod,rr,.65);row["wall_gap"]=distance(new,wall,.4)
        row["W_base_common"]=common(new,W)
        row["contact_area_host_mm3"]=[common(f["terminal-"+str(i)].translate(d),host) for i in range(2)]
        if row["wall_gap"]<.15 or row["guide_gap"]<.15:continue
        row["drive_host_0"]=common(p["drive"].translate(d),host)
        row["slave_host_0"]=common(p["slave"].translate(d),host)
    put(dst/f"screen-{h}.json",dict(bank=BANK_SHA,screen_cases=len(ws),old=contact_screen(h,[0.,0.,0.]),rows=tab))
    ok=[q for q in tab if "drive_host_0" in q and q["rod_gap"]>=.15]
    key=lambda q:(q["W_base_common"]>.000001,q["pressure_screen_MPa"]>9.9,
        np.linalg.norm(q["d"])*.05+q["pressure_screen_MPa"]*.22+q["drive_host_0"]*.015+
        q["slave_host_0"]*.015-sum(min(2.,v) for v in q["contact_area_host_mm3"])*.3)
    print("B",h,len(ok),"/",len(tab),"bounded transfer candidates; best",sorted(ok,key=key)[:6],flush=True)

def pairs(dst):
    k=source();choices={};short={}
    for h in "RL":
        rows=read(dst/("screen-"+h+".json"))["rows"]
        rows=[q for q in rows if q.get("rod_gap",0)>=.15 and q.get("wall_gap",0)>=.15 and
              q["guide_gap"]>=.15 and q["W_base_common"]<.000001 and q["pressure_screen_MPa"]<10.]
        for q in rows:
            d=MIR[h][:3,:3]@q["d"];q["fsD"]=d
        choices[h]=rows
    bv={h:k.ap["B"].mount(h,0) for h in "RL"};tab=[]
    for rr,ll in itertools.product(choices["R"],choices["L"]):
        behind=ll["fsD"]-rr["fsD"];gap=distance(bv["R"],bv["L"].translate(behind),.75)
        if gap<.15:continue
        key=lambda q:(q["drive_host_0"]+q["slave_host_0"])*.03 + q["pressure_screen_MPa"]*.30+np.linalg.norm(q["d"])*.10
        tab.append(dict(R=rr,L=ll,score=key(rr)+key(ll),cross_B_ground_gap=gap))
    for s in sorted(tab,key=lambda x:x["score"])[:14]:
        print("R/L SEAT",*( (s[h]["d"],round(s[h]["pressure_screen_MPa"],2)) for h in "RL"),"raw",s["cross_B_ground_gap"],"score",s["score"])
    put(dst/"pairs.json",dict(noncolliding_latched=len(tab),screen_only=sorted(tab,key=lambda x:x["score"])))

def block(c,size):
    size=np.array(size,float)
    return md.Manifold.cube(size,True).translate(c)

@lru_cache(None)
def wheel_guard(n):
    from option_a_four_travel import Bench
    a=Bench(source());u="B";j,xx=a.axes[u];ax=xx[n]
    cover,z=a.cover(u,n);seg=z["segments"]
    th=np.linspace(*z["pitch"],1+int(np.ceil(np.ptp(z["pitch"])/3)))
    rot=bt.rot;T=np.array([[1.,0,0,0],[0,0,1.,0],[0,-1.,0,0],[0,0,0,1.]])
    ctr=[(xyz(ax,rot(j,a.pitch,t))-ax)[[0,2]]*[1.,-1.] for t in th];slabs=[]
    rad=.162
    for lo,hi,r in z["slabs"]:
        q=md.CrossSection.circle(r+(rad+z["sagitta_mm"])/np.cos(np.pi/seg),seg)
        p=[q.translate(v) for v in ctr]
        area=md.CrossSection.batch_boolean([md.CrossSection.batch_hull([l,h]) for l,h in zip(p,p[1:])],md.OpType.Add)
        slabs.append(tf(area.extrude(hi-lo+2*rad),tr(ax+[0.,lo-rad,0.])@T))
    guard=union(slabs)
    assert vol(cover-guard)<1.e-6
    return guard,cover

class Device:
    """Translate a matched four-bar, retain the two *actual* fork feet and
    choose two new host landings independently. Replace the complete upper
    ends of both ground returns; no foreign overlap used to hold either one."""
    def __init__(self,h,d,foreign=None):
        self.h=h;self.d=d=np.array(d,float);self.K=MIR[h]
        a,s,j,p,f=spec(h);self.a,self.s,self.j,self.p,self.f=a,s,j,p,f
        self.G=tr(d)@np.array(s["pre_to_canonical"]);self.U=np.linalg.inv(self.G)
        self.r=dict(j["route"])
        for n in ("A1","B1","A2","B2"): self.r[n]=np.array(self.r[n])+d
        self.r.update(diagnostic_rigid_reseat_canonical_mm=d)
        self.j=dict(j,route=self.r,canonical_device_matrix=tr(d)@np.array(j["canonical_device_matrix"]))
        self.principal=tf(max(source().host(h).decompose(),key=vol),self.K)
        _,base,guide,W,tool,wall,*_=bench(h)
        self.obs=[tf(x,self.U) for x in (guide,W,tool,wall)]
        if foreign is not None:self.obs.append(tf(foreign,self.U))
        self.native_host=tf(self.principal,self.U)
        self.C=[np.array(j["config"]["p"+str(i)]) for i in range(2)]
        self.masks=[]
        for c,r in zip(self.C,s["returns"]):
            tail=np.array(r["native_head_center"])
            lo=np.minimum(tail[:2],c[:2])-[1.66,1.30];hi=np.maximum(tail[:2],c[:2])+[1.66,1.30]
            self.masks.append(bt.box(np.r_[lo,24.24],np.r_[hi,max(tail[2]+.65,c[2]+1.0)]))
        self.cut=union(tf(m,self.G) for m in self.masks)
        self.landings,self.tips,self.risers,self.notes=self.ground()

    def ground(self):
        pads=[];tips=[];ris=[];notes=[]
        for index,c in enumerate(self.C):
            x,y=c[:2];ankle=np.array([x,y,24.45]);root=block(ankle,[2.60,1.92,.76])
            # The square, physically separable upper neck leaves both native
            # pressure cheeks intact. Search in this hand's real host, not a
            # reflected landing, idealised skin or common registration box.
            raw=[];oldend=np.array(self.s["returns"][index]["native_head_center"])
            oldend=oldend-self.U[:3,:3]@self.d
            foot=np.array([x,y,26.50])
            xy=set(tuple(np.round(v,4)) for center in (foot,oldend) for v in
                   (center[:2]+np.array([dx,dy]) for dx,dy in itertools.product(np.arange(-7.,7.1,1.),repeat=2)))
            for dx,dy in xy:
                pt=np.array([dx,dy,0.])
                rr=self.native_host.ray_cast(pt+[0,0,20],pt+[0,0,41])
                for t in rr:
                    z=t.position[2]
                    for zz in (z-.34,z+.34):
                        if zz<26.28 or zz>38.5:continue
                        cc=np.array([dx,dy,zz]);raw.append((np.linalg.norm(cc-foot),cc))
            seen=set();cands=[]
            for order,cc in sorted(raw,key=lambda v:v[0]):
                cell=tuple(np.round(cc,1))
                if cell in seen:continue
                seen.add(cell);pad=block(cc,[3.36,2.52,1.03])
                bond=common(pad,self.native_host)
                if bond<1.:continue
                # Stepped lower stem guarantees distinct, physically testable
                # cuts at the actual purchased stations. Routes branch only
                # after these. No welding to the other terminal or release pin.
                ztap=25.58
                mid=block([x,y,ztap],[2.86,2.08,.32])
                joint=block(cc-[0,0,.32],[2.88,2.05,.44])
                neck=union([root,hull(root,mid),hull(mid,joint)])
                limb=neck+pad
                gaps=[distance(limb,obs,.65) for obs in self.obs]
                other=distance(limb,tips[0],.85) if tips else .85
                if min(*gaps,other)<.15:continue
                lost=common(neck,pad);v=order-.24*min(5.,bond)
                cands.append((v,pad,limb,neck,dict(native_head_center=cc,z_cut=24.24,
                    merit=v,principal_embed_mm3=bond,neck_pad_weld_mm3=lost,
                    clearance_to_Wguide_Wcover_Wrod_wall_raw=gaps,other_return_raw=other)))
                if len(cands)>=16:break
            if not cands:raise ValueError((self.h,self.d.tolist(),index,"no real independent landing",len(raw)))
            _,p,b,n,inf=min(cands,key=lambda q:q[0]);pads.append(p);tips.append(b);ris.append(n);notes.append(inf)
        return [tf(z,self.G) for z in pads],[tf(z,self.G) for z in tips],[tf(z,self.G) for z in ris],notes

    def edit_ground(self,old):
        return (old.translate(self.d)-self.cut)+union(self.tips)

    @lru_cache(None)
    def crown(self,mode):
        # Use the same real ring and through-crank reservations as run4,
        # building fresh straps from the shifted landings to the *unmoved* fork.
        q=bt.Physical.__new__(bt.Physical);q.r=self.r;q.a=np.array(self.r["axis"])
        q.rad=self.j["config"]["shaft"];q.off=self.j["offset"];q.f=self.f
        y,u,geom=q.yoke(mode)
        template=self.f["protected-lower"]
        g,w=wheel_guard("rotor2");up=u-g;Y=template+up
        return Y,up,dict(mode=mode,original=geom,removed_only_from_new_upper_mm3=vol(u-up),
            old_upper_rear_cover_mm3=common(u,w),actual_upper_rear_cover_raw_mm=distance(up,w,.85),
            actual_fork_positive_mm3=bits(Y),new_upper_to_lower_bond_mm3=common(up,template))

    def candidate(self):
        tab=[];best=None
        for mode in ("short","inboard","aft-throat","fore-throat","outboard","fore-high"):
            Y,U,met=self.crown(mode)
            if len(met["actual_fork_positive_mm3"])!=1 or met["new_upper_to_lower_bond_mm3"]<.1:
                tab.append(dict(met,reject="disconnected after wheel clearance"));continue
            own=[];Ha=[]
            for t in np.linspace(0,1,7):
                yz=tf(Y,frame(self.r,t,"yoke"))
                for n in ("drive","slave"):
                    tmp=tf(self.p[n].translate(self.d),frame(self.r,t,n));own.append(common(tmp,yz))
                Ha.append(common(yz,self.principal))
            mer=max(own)*16+max(Ha)*.04
            met.update(self_crank_yoke_max_mm3=max(own),host_yoke_max_mm3=max(Ha),score=mer);tab.append(met)
            if best is None or mer<best[0]:best=mer,mode
        if best is None:raise ValueError((self.h,"no connected crown",tab))
        mo=best[1];Y,U,_=self.crown(mo)
        return mo,Y,U,tab

def notch_drive(h,body,r,shaft):
    """Relieve the non-bearing rear web of the drive against the grounded
    far end of the slave spindle, over the complete operating & lock check arc.
    No material is taken off either loaded shaft, faced shoulder, or cam."""
    O=np.asarray(r["A1"]);G=np.asarray(r["A2"]);a=np.array(r["axis"]);ang=r["angle"]
    stations=np.linspace(-5.3,ang+5.3,64);rho=np.linalg.norm(np.cross(G-O,a))
    guard=.164+rho*(1.-np.cos(np.deg2rad(stations[1]-stations[0])/2))
    nodes=[bt.disc(xyz(G,bt.rot(O,a,-v)),a,1.66,2.29+guard,shaft+guard) for v in stations]
    tool=union(hull(a,b) for a,b in zip(nodes,nodes[1:]))
    return body-tool,tool

def construct(h,d,dst,foreign_dir=None):
    path=dst/h;path.mkdir(parents=True,exist_ok=False)
    other="L" if h=="R" else "R";foreign=None;K=MIR[h]
    if foreign_dir:
        j=read(Path(foreign_dir)/other/"geometry.json")
        # Full latched and released shapes; each finite sub-state is additionally
        # checked in the final integrated four-main test. Foreign stock is NOT a reaction.
        foreign=tf(union(source_mesh(*z) for key,z in j["states"].items() if key.endswith("/")),K)
    ob=Device(h,d,foreign);mo,Y,U,tab=ob.candidate();new=ob.edit_ground
    print("B",h,"real pads mm3",[q["principal_embed_mm3"] for q in ob.notes],"fork",mo,flush=True)
    assert len(bits(new(ob.p["mount"])))==1
    save=lambda name,z:archive(path/(name+".npz"),tf(z,K))
    drv=ob.p["drive"].translate(d);crk=ob.f["crank-only"].translate(d);nt={}
    if foreign_dir and h=="R":
        after,tool=notch_drive(h,drv,ob.r,ob.j["config"]["shaft"])
        sl=ob.p["slave"].translate(d);bite=common(drv,sl);lost=vol(drv-after);cam=ob.f["cam"].translate(d)
        assert bite>.34 and common(cam,tool)<1e-8 and len(bits(after))==1
        crk-=tool;drv=after
        nt=dict(removed_web_mm3=lost,cam_removed_mm3=common(cam,tool),original_seized_mm3=bite,new_down=witness(drv,sl))
    parts={"drive":save("drive",drv),"slave":save("slave",ob.p["slave"].translate(d)),
           "yoke":save("yoke",Y),"mount":save("mount",new(ob.p["mount"]))}
    feat={"core":save("core",new(ob.f["core"])),"base":save("base",new(ob.f["base"])),"new-upper":save("new-upper",U),
          "crank-only":save("crank-only",crk)}
    for i in (0,1):
        r=str(i);feat["terminal-"+r]=save("land-"+r,ob.landings[i])
        feat["ground-return-"+r]=save("branch-"+r,(ob.f["ground-return-"+r].translate(d)-ob.cut)+ob.tips[i])
        feat["riser-"+r]=save("stem-"+r,(ob.f["riser-"+r].translate(d)-ob.cut)+ob.risers[i])
    states={"0.00000000/":parts["mount"]}
    for g,om in [(g,"") for g in (.25,.5,.75,1.)]+[(0.,om) for om in ("dog","up-stop","down-stop")]:
        z=new(tf(ob.a.mount(h,g,om),K));assert len(bits(z))==1
        states[f"{g:.8f}/{om}"]=save("release-"+str(g)+"-"+om,z)
    put(path/"geometry.json",dict(hand=h,canonical_shift_mm=d,route=ob.r,parts=parts,features=feat,
          old_mask=save("return-cut",ob.cut),new_tips=save("rebuilt-tips",union(ob.tips)),states=states,
          native_to_canonical=ob.G,landings=ob.notes,crown=mo,crown_trials=tab,backface_relief=nt,
          foreign_obstacle_source=str(foreign_dir) if foreign_dir else None,
          old_selected=sha(SRC/"B/selected.json"),run4_issue=sha(SRC/"issued.json")))
    print("MATED B",h,"recorded actual separate tips & matched eyes; unchanged lower/route displacement",flush=True)

class Handed:
    def __init__(self,four,dst):
        self.prev=four.ap["B"];self.hand={h:read(dst/h/"geometry.json") for h in "RL"}
    def parts(self,h):
        return dict(self.prev.parts(h),**{n:source_mesh(*z) for n,z in self.hand[h]["parts"].items()})
    def route(self,h):
        import copy
        return copy.deepcopy(self.hand[h]["route"])
    @lru_cache(maxsize=80)
    def features(self,h,g=0.):
        data=self.hand[h];d=MIR[h][:3,:3]@data["canonical_shift_mm"]
        f=self.prev.features(h,g);replace=data["features"]
        return {n:source_mesh(*replace[n]) if n in replace else m if n=="protected-lower" else m.translate(d) for n,m in f.items()}
    @lru_cache(maxsize=100)
    def mount(self,h,g=0.,omit=""):
        if not 0<=g<=1 or omit not in ("","dog","up-stop","down-stop"):raise ValueError((g,omit))
        data=self.hand[h];ref=data["states"].get(f"{g:.8f}/{omit}")
        if ref and abs(g-round(g,8))<1e-14:return source_mesh(*ref)
        d=MIR[h][:3,:3]@data["canonical_shift_mm"]
        return (self.prev.mount(h,g,omit).translate(d)-source_mesh(*data["old_mask"]))+source_mesh(*data["new_tips"])
    def tool(self,h,g=1.,outer=False):
        return self.prev.tool(h,g,outer).translate(MIR[h][:3,:3]@self.hand[h]["canonical_shift_mm"])

def load(four_run4):
    return Handed(four_run4,Path(read(OUT/"B/selection.json")["geometry_dir"]))

def refine(h,dst):
    a,s,j,p,f=spec(h);k=source();oldret,base,guide,W,tool,wall,_,host=bench(h)
    modes,tau,_=baseline(h);prior=read(SRC/"B/F7-actual-faces"/("B"+h+".json"))
    ww=np.unique(np.array([z["w"] for row in prior["results"].values() for z in row["governing"].values()]),axis=0)
    G=np.array(s["pre_to_canonical"]);cuts=[]
    for i,c in enumerate([j["config"]["p0"],j["config"]["p1"]]):
        b=np.array(s["returns"][i]["native_head_center"]);c=np.array(c)
        cuts.append(tf(bt.box(np.r_[np.minimum(b[:2],c[:2])-[1.67,1.31],24.24],
                              np.r_[np.maximum(b[:2],c[:2])+[1.67,1.31],max(b[2],c[2])+1.]),G))
    mount=p["mount"]-union(cuts);rr=f["ground-return-1"]-union(cuts);prot=f["protected-lower"]
    # Relative to the moving yoke, a rocker rotates about its own wrist.
    rock=[tf(p[n],bt.rot(j["route"][q],j["route"]["axis"],t*j["route"]["angle"]))
          for n,q in (("drive","B1"),("slave","B2")) for t in (0.,.33,.67,1.)]
    keep=[]
    for d in itertools.product(range(-10,7,2),range(-10,3,2),(-5.,-3.,-1.,1.,3.,5.,7.,9.)):
        if distance(mount.translate(d),W,.25)<.18 or distance(rr.translate(d),tool,.25)<.18:continue
        if distance(mount.translate(d),wall,.25)<.18:continue
        if any(distance(v.translate(d),prot,.24)<.17 for v in rock):continue
        v=max(modes["DOWN-stop" if w[:3]@tau<0 else "DOWN-pawl"].solve(w) for w in shift_wrench(ww,d))
        if v>9.9:continue
        real=[];ht=[]
        for n in ("drive","slave"):
            for t in (0.,1.):
                ob=tf(p[n],frame(j["route"],t,n)).translate(d)
                ht.append(common(ob,host));real.append(common(ob,W))
        score=.35*v+.12*np.linalg.norm(d)+.03*max(ht)+.07*max(real)
        keep.append(dict(d=d,pressure=v,score=score,host_end_max_mm3=max(ht),W_link_end_max_mm3=max(real)))
    put(dst/f"refined-{h}.json",dict(rows=sorted(keep,key=lambda q:q["score"]),bare=archive(dst/f"bare-{h}.npz",tf(mount,MIR[h]))))
    print(h,len(keep),"3-D physical cages including actual lower; refined",sorted(keep,key=lambda q:q["score"])[:5],flush=True)

def re_pair(dst):
    info={h:read(dst/("refined-"+h+".json")) for h in "RL"};m=[source_mesh(*info[h]["bare"]) for h in "RL"]
    r,l=info["R"]["rows"],info["L"]["rows"];tab=[]
    pairs=sorted(itertools.product(r,l),key=lambda p:p[0]["score"]+p[1]["score"])
    for R,L in pairs:
        dd=MIR["L"][:3,:3]@L["d"]-R["d"];gap=distance(m[0],m[1].translate(dd),1.25)
        if gap<.20:continue
        q=dict(R=R,L=L,gap_both_B_lower_mount=gap,score=R["score"]+L["score"])
        tab.append(q)
        if len(tab)>=15:break
    print("qualified R/L reseats",len(tab),tab[:5],flush=True)
    put(dst/"refined-pairs.json",dict(candidates=tab))

if __name__=="__main__":
    dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
    if sys.argv[1]=="screen":screen(sys.argv[3],dest)
    if sys.argv[1]=="pairs":pairs(dest)
    if sys.argv[1]=="make":construct(sys.argv[3],list(map(float,sys.argv[4:7])),dest,sys.argv[7] if len(sys.argv)>7 else None)
    if sys.argv[1]=="refine":refine(sys.argv[3],dest)
    if sys.argv[1]=="re-pair":re_pair(dest)
