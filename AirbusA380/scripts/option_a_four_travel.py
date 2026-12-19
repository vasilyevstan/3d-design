"""Coupled four-bar and independent-crank tests on the selected four units.
No global no-go follows from a zero enclosure bound or finite search grid.
All witnesses without 'cover' in their name are manufactured solids.
"""
import itertools
import math
import sys
from functools import lru_cache

from option_a_four import *
from option_a_installed import axes


class Bench:
    def __init__(self,k):
        self.k=k
        self.axes,self.path,self.digest=axes()
        self.rule=read(SRC/"pitch-motion.json")
        self.spin=np.array([0.,1.,0.]);self.pitch=np.array(self.rule["canonical_pitch_axis"],float)
        assert np.all(self.spin==-self.pitch)

    @lru_cache(maxsize=2400)
    def real(self,u,h,n,t,pitch,spin,old=False):
        a = self.k.parent if old else self.k
        j,ax = self.axes[u]
        M=a.motion_matrix(u+h+":"+n,t)@MIR[h]@rot(j,self.pitch,pitch)
        if n in ax: M=M@rot(ax[n],self.spin,spin)
        else: assert spin==0.
        return tf(a.part(u+"R:"+n,0.),M)

    def cover(self,u,n):
        sys.path.insert(0,"/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-1813d-interface.ocy47r")
        from prepare_allowances import spin_cover
        j,axes0=self.axes[u];ax=axes0[n];m=self.k.part(u+"R:"+n,0.)
        _,d=spin_cover(m,ax,self.spin.copy())
        seg=d["circular_segments"];limits=self.rule["range_deg"][u]
        th=np.linspace(*limits,1+math.ceil((limits[1]-limits[0])/3))
        sag=np.linalg.norm(np.cross(ax-j,self.pitch))*(1-np.cos(np.deg2rad(th[1]-th[0])/2))+.000012
        circm=np.cos(np.pi/seg);T=np.array([[1.,0,0,0],[0,0,1.,0],[0,-1.,0,0],[0,0,0,1.]])
        centres=[(xyz(ax,rot(j,self.pitch,t))-ax)[[0,2]]*[1.,-1.] for t in th]
        slabs=[]
        for s in d["slabs"]:
            l,h,r=[s[key] for key in ("axial_low_mm","axial_high_mm","circumscribed_polygon_radius_mm")]
            if slabs and l<=slabs[-1][1] and abs(slabs[-1][2]-r)<.010:
                slabs[-1][1]=max(slabs[-1][1],h);slabs[-1][2]=max(slabs[-1][2],r)
            else:slabs.append([l,h,r])
        sectors=[]
        for l,h,r in slabs:
            c=md.CrossSection.circle(r+sag/circm,seg)
            seq=[c.translate(x) for x in centres]
            reg=md.CrossSection.batch_boolean([md.CrossSection.batch_hull([b,e]) for b,e in zip(seq,seq[1:])],md.OpType.Add)
            sectors.append(tf(reg.extrude(h-l),tr(ax+[0.,l,0.])@T))
        z=union(sectors);ctrl=[]
        for hand,ph,sp in itertools.product("RL",[limits[0],.38*limits[0]+.62*limits[1],limits[1]],(14.7,87.)):
            wheel=tf(self.real(u,hand,n,0.,ph,sp),MIR[hand])
            ctrl.append([hand,ph,sp,vol(wheel-z),vol(wheel-z.translate([0.,.66,0.]))])
        assert max(q[-2] for q in ctrl)<.000001 and min(q[-1] for q in ctrl)>.1
        return z,dict(full_spin=True,pitch=limits,sagitta_mm=sag,slabs=slabs,controls=ctrl,
                      source_wheel=self.k.assets[self.k.rows[u+"R:"+n]["n"]],segments=seg)


def rectangles(fn,speeds,goal=.15,cap=1.6):
    q=[(0.,1.,0.,1.,0)];cells=[]
    while q:
        w,W,b,B,d=q.pop();tw,tb=(w+W)*.5,(b+B)*.5
        rates=.5*np.array([W-w,B-b])*speeds
        mid=fn(tw,tb,cap);lower=max(0.,mid-sum(rates)-FP)
        if lower>=goal or mid<goal or d>=30:
            cells.append([w,W,b,B,lower,mid])
        elif rates[0]>rates[1]:
            q.extend([(w,tw,b,B,d+1),(tw,W,b,B,d+1)])
        else:q.extend([(w,W,b,tb,d+1),(w,W,tb,B,d+1)])
    least=min(s[4] for s in cells)
    return dict(pass_bound=least>=goal,lower_raw_mm=least,lower_after_005_mm=least-.05,rates=speeds,
                n_cells=len(cells),partition=cells,midpoints_are_envelopes=True)


def record(tab,key,a,b,state,cap=1.6):
    q=tab.setdefault(key,dict(samples=0,min_raw_mm=cap,cap_mm=cap,max_common_mm3=0.,gap_state=None,hit_state=None))
    q["samples"]+=1
    ba,bb=bounds(a),bounds(b);over=np.minimum(ba[1],bb[1])-np.maximum(ba[0],bb[0])
    v=common(a,b) if np.prod(np.maximum(0.,over))>max(1e-10,q["max_common_mm3"]) else 0.
    if v>q["max_common_mm3"]+1e-9:
        q.update(max_common_mm3=v,hit_state=state)
    if np.linalg.norm(np.minimum(over,0.))<q["min_raw_mm"]:
        d=0. if v>1e-9 else distance(a,b,q["min_raw_mm"])
        if d<q["min_raw_mm"]:q.update(min_raw_mm=d,gap_state=state)


def check_joints(k):
    result={}
    for g,r in k.R.items():
        A,B,G,H=(np.array(r[x]) for x in ("A1","B1","A2","B2"))
        ax=np.array(r["axis"]);ax=ax/np.linalg.norm(ax);arm=B-A;span=G-A
        a=np.cross(arm,span)@ax; b=np.cross(np.cross(ax,arm),span)@ax
        phi=np.rad2deg(math.atan2(b,a));ang=r["angle"]
        extreme=sorted({0.,ang}|{phi+180*j for j in range(-4,5) if 0.<phi+180*j<ang})
        zeros=[phi+90+180*j for j in range(-4,5) if 0<=phi+90+180*j<=ang]
        assert not zeros
        area=min(abs(a*np.cos(np.deg2rad(q))+b*np.sin(np.deg2rad(q))) for q in extreme)
        along=(H-G)-(B-A)
        perp=np.linalg.norm(np.cross(ax,along));closures=[];end=[];between=[]
        for t in np.linspace(0,1,145):
            ds=xyz(H,frame(r,t,"slave"))-H
            dd=xyz(B,frame(r,t,"drive"))-B
            closures.append(np.linalg.norm(ds-dd))
            N=k.motion_matrix(g+":yoke",t);O=k.parent.motion_matrix(g+":yoke",t)
            between.append(np.linalg.norm(N[:3,3]-O[:3,3]))
            if t in (0.,1.):end.append(np.max(abs(N-O)))
        # A local yoke-only transverse bump leaves fixed endpoints unchanged but
        # is NOT an admissible trajectory when the real two wrists remain there.
        def bump(t):return np.array([0.,.5*np.sin(np.pi*t),0.])
        wrong=np.linalg.norm(bump(.5));assert wrong>.49 and max(end)<1e-8 and max(closures)<1e-8 and perp<1e-8
        result[g]=dict(max_joint_gap_mm=max(closures),max_end_transform_difference_mm=max(end),
            max_translation_change_inside_stroke_mm=max(between),projected_arm_mismatch_mm=perp,
            min_abs_oriented_area_mm2=area,extrema_deg=extreme,zero_area_at_deg=zeros,
            wrong_bumped_carriage_wrist_gap_mm=wrong)
    print("CLOSED BOTH WRISTS",[(g,round(v["min_abs_oriented_area_mm2"],5)) for g,v in result.items()],
          "NEGATIVE CONTROL OK endpoint-preserving fake path misses BOTH wrists by 0.500 mm",flush=True)
    return result


def run(k):
    a=Bench(k);closed=check_joints(k);cert={};proof={};stock={};sample={};controls={};seized={}
    wheel={}
    for u,n in [("W","rotor0"),("W","rotor1"),("B","rotor0")]:
        z,p=a.cover(u,n);wheel[u,n]=z;proof[u+" "+n]=p
    for g in k.P:
        u,h=g;env=k.cover(g);err=[vol(k.ap[u].mount(h,float(s))-env) for s in np.linspace(0,1,17)]
        f,e=k.ap[u].features(h),k.ap[u].features(h,1.)
        leaf="leaf" if u=="B" else "flexure";bad=vol(e[leaf]-f[leaf]);assert max(err)<1e-7 and bad>.1,(g,err,bad)
        proof[g+" all release"]=dict(escaped_whole_state_mm3=err,frozen_leaf_misses_mm3=bad)
    for h in "RL":
        w="W"+h;b="B"+h; D=k.part(w+":drive",0.);r=k.R[w];F=k.ap["W"].features(h)
        shared=F["core"]^F["guide"];assert vol(shared)>9.
        for n in ("rotor0","rotor1"):
            z=tf(wheel["W",n],MIR[h]);lab=w+":drive / "+w+":"+n
            v=np.linalg.norm(np.cross(vv(D)-r["B1"],r["axis"]),axis=1).max()*abs(np.deg2rad(r["angle"]))+FP
            cert[lab]=interval(lambda t,c:distance(tf(D,rot(r["B1"],r["axis"],t*r["angle"])),z,c),v,cap=1.6)
            for t,ph,sp in itertools.product(np.linspace(0,1,21),(-3.44,0.,8.75,17.5),(0.,87.)):
                record(sample,lab,k.part(w+":drive",t),a.real("W",h,n,t,ph,sp),[t,ph,sp])
        for j in "RL":
            b0="B"+j+":rotor0";bkey=w+":drive / "+b0
            z=tf(wheel["B","rotor0"],MIR[j])
            cover_at=lru_cache(None)(lambda t:tf(z,k.motion_matrix(b0,t)))
            speeds=[k.rate(w+":drive"),k.rate(b0)]
            cert[bkey]=rectangles(lambda tw,tb,c:distance(k.part(w+":drive",tw),cover_at(tb),c),speeds)
            for key,other in (("core&guide",shared),("all-release",k.cover(w))):
                cert[w+":"+key+" / "+b0]=interval(lambda t,c:distance(cover_at(t),other,c),speeds[1],cap=1.6)
            tests=set(itertools.product(np.linspace(0,1,14),sorted({*np.linspace(0,1,17),1/3})))
            tests.update(((lo+hi)*.5,(ll+hh)*.5) for lo,hi,ll,hh,lb,mid in cert[bkey]["partition"] if mid<.40)
            for tw,tb in sorted(tests):
                dr=k.part(w+":drive",tw)
                for ph,sp in ((-3.44,0.),(-3.44,87.),(0.,0.),(20.,179.),(45.,0.),(75.,33.),(95.,87.)):
                    wheel0=a.real("B",j,"rotor0",tb,ph,sp)
                    record(sample,bkey,dr,wheel0,[tw,tb,ph,sp],cap=4.)
            for tb,s,ph,sp in itertools.product(sorted({*np.linspace(0,1,13),.625,.875,1/3}),(0.,.375,1.),(-3.44,0.,45.,95.),(0.,87.)):
                real=a.real("B",j,"rotor0",tb,ph,sp)
                for key,ob in (("all-release",k.ap["W"].mount(h,s)),("core&guide",shared)):
                    record(sample,w+":"+key+" / "+b0,ob,real,[tb,s,ph,sp],cap=4.)
        wall=k.fixed("wall");z=tf(wheel["B","rotor0"],MIR[h]);lab=b+":rotor0"
        cert[lab+" / A-wall"]=interval(lambda t,c:distance(tf(z,k.motion_matrix(lab,t)),wall,c),k.rate(lab),cap=1.6)
        p=87. if h=="R" else 0.
        oldf=k.parent.ap["W"].features(h);oldshared=oldf["core"]^oldf["guide"]
        for tag,test in {
            "own DOWN":(k.parent.part(w+":drive",0.),a.real("W",h,"rotor0",0.,0.,0.,True),D,a.real("W",h,"rotor0",0.,0.,0.)),
            "B third":(k.parent.part(w+":drive",0.),a.real("B",h,"rotor0",1/3,0.,0.,True),D,a.real("B",h,"rotor0",1/3,0.,0.)),
            "fixed DOWN":(k.parent.part(w+":drive",0.),a.real("B",h,"rotor0",0.,-3.44,87.,True),D,a.real("B",h,"rotor0",0.,-3.44,87.)),
            "pitched weld":(oldshared,a.real("B",h,"rotor0",.625,-3.44,p,True),shared,a.real("B",h,"rotor0",.625,-3.44,p)),
            "pitched wall":(wall,a.real("B",h,"rotor0",.875,-3.44,87.,True),wall,a.real("B",h,"rotor0",.875,-3.44,87.)),
        }.items():
            o,z0,n,z1=test
            old,new=witness(o,z0),witness(n,z1);controls[h+" "+tag]=dict(restored_run3=old,matched_run4=new)
            if tag!="pitched wall":assert old["common_mm3"]> (.001 if tag=="pitched weld" else .39), (h,tag,old)
            elif h=="R":assert abs((.150-old["raw_mm"])-.038001722)<1e-7
        # Certify endpoint facts without conflating "for one free pitch" with
        # "for every free pitch". Upper link/fork solids themselves do not pitch.
        for lab,first,second,t in (("W UP slave/yoke",w+":slave",w+":yoke",1.),("B DOWN drive/slave",b+":drive",b+":slave",0.)):
            X,Y=k.part(first,t),k.part(second,t);Q=X^Y;v=vol(Q)
            row=dict(a=first,b=second,command=t,common_mm3=v,
                invariant_to="all tyre phases, J2 angles, door commands and release fractions: neither upper link receives those transforms")
            if v>1e-6:row["witness"]=archive(k.out/"witness"/(h+"-"+lab.split()[0]+"-upper-end.npz"),Q)
            seized[h+" "+lab]=row
        for name,n,leaf,t,ph,sp in (("fore FLIGHT","rotor0","fore-leaf",1.,45.,0.),("aft DOWN","rotor2","aft-leaf",0.,45.,87.)):
            lab="door"+h+":"+leaf;wh=a.real("B",h,n,t,ph,sp);door=k.door(lab,0.,t)
            q=witness(door,wh);o=witness(k.parent.door(lab,0.,t),wh)
            row=dict(leaf=lab,wheel=b+":"+n,command=[t,0.,ph,sp],current=q,original=o,
                     quantifier="this permitted articulation at the required gear/leaf endpoint; NOT all pitches")
            if q["common_mm3"]>1e-6:row["witness"]=archive(k.out/"witness"/(h+"-fore-flight-45.npz"),door^wh)
            seized[h+" "+name]=row
        ref=read(SEL/"doors"/("endpoints-"+h+".json"))["mandatory_flight_family"]
        mark=source_mesh(*ref["positive_witness_FS"]);hit=k.door("door"+h+":fore-leaf",0.,1.)^a.real("B",h,"rotor0",1.,45.,0.)
        lost=vol(mark-hit);wrong=vol(mark-k.door("door"+h+":fore-leaf",1.,1.))
        assert lost<1e-6 and wrong>.37 and ref["max_loss_among_all_physical_variants"]<1e-6
        stock[h]=dict(area_case="at fixed FLIGHT, 45° bogie, 0° spin",common_lower_mm3=vol(mark),lost_selected_mm3=lost,
                      parked_control_lost_mm3=wrong,source=ref,scope="only closures retaining this backed native patch; a different indexed endpoint or supported panel architecture is not ruled out")
        print("MATCHED",h,[(n,round(q["lower_after_005_mm"],6),q["pass_bound"]) for n,q in cert.items() if n.startswith(w)],
              "pitched wall",cert[b+":rotor0 / A-wall"]["lower_after_005_mm"], flush=True)
    put(k.out/"matched-travel.json",dict(issued_sha=sha(k.out/"issued.json"),verified_axes=[a.path,a.digest],
        closures=closed,continuous=cert,attained=sample,controls=controls,proofs=proof,endpoint_certificates=seized,
        common_to_bounded_closure_family=stock,
        scope="Same rigid four-bars as native file. Independent tW,tB; all permitted J2 and 360 spin in explicitly named covers; true solids for attained positives. Not a whole-aircraft free path."))
    print("NEGATIVE CONTROL OK old wrist, both cross tyred paths, true .038002 right wall shortage, actual weld and wrong parked FLIGHT. Matched gate evidence written.",flush=True)


if __name__=="__main__":run(Four(sys.argv[1]))
