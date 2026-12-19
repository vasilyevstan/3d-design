"""Reopened R2–R6 attribution. python -B wb6_range.py OUT ISSUE R|L

The ledger queries BOTH physical exclusions at every angle, even +95. The
stock that supplies those reactions cannot depend on tyre spin, independent
door position, or release. A separate conservative continuous certificate
never prunes a pitch/crank cell unless a positive volume is proved throughout.
In particular, failing a cover is NOT called an attained collision.
"""
import sys,math,itertools
from functools import lru_cache
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon
from wb6_index import *
from wb6_index_outboard import points,S2
from wb6_operating import Article
from wb5_door_gauge import spinning
from option_a_four import witness,interval

E=1.e-9
# Uniform half-degree resolution below the old airborne end; include both
# sides of design/stop boundaries plus checkpoints over the rest of the input.
Q=np.unique(np.r_[INPUT,np.arange(-3.,20.1,.5),np.arange(22.5,95.01,2.5),-2.44,-1.01,-1.,-.7,-.44,0.,
                     .44,.7,1.,1.01,3.,5.,10.,16.5,17.7000,17.705,17.99,18.001,18.5])
CD=np.unique(np.r_[np.linspace(0,1,33),np.arange(0.,.15626,1/128),.10,.109375,.1119,.11375,.115,.85,.86,.87,.88])
COMMANDS=[s["command"] for s in read(BASE/"states.json")["poses"]]
CRANK=np.unique(np.r_[CD,[cmd[1] for cmd in COMMANDS]])
def qpose(m,p,c,h):
    return tf(m,tr(dmove(h,c))@rot(J,-Y,p))

def ledgercheck(a,qs,cs):
    """Audit the observations, not the domain label in the file header."""
    for c in cs:
        rows=a.get(float(c),[])
        if len(rows)!=len(qs) or not np.array_equal([v[0] for v in rows],qs):
            return False
        if any((r[4]!=(int(r[1]>E)+2*int(max(r[2:4])>E))) for r in rows):return False
    return bool(qs[0]==-3.44 and qs[-1]==95 and max(np.diff(cs))<=1/16 and len(COMMANDS)==147 and
                set(row[1] for row in COMMANDS)<=set(cs))

def exposure(h,g):
    # Measure true active flank extremes on the reopened truck, not recipe
    # constants. Nominal plane error is the float32 donor STL's, in mm.
    dog=g["stopdog"]^g["truck"];pad=g["stoppad"]^g["yoke"]
    m=qpose(dog,17.7,0.,h);u=polar(1.,12.5);n=np.cross(-Y,u)
    def face(mesh,normal):
        z=mesh.to_mesh64(); tri=vv(mesh)[z.tri_verts]-J
        v=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        a=v@normal;ok=(a>1.e-11)&(abs(tri@normal).max(1)<2e-6)&(a>=np.linalg.norm(v,axis=1)*.999999)
        from shapely.ops import unary_union
        return unary_union([Polygon(np.column_stack((q@u,q@Y))) for q in tri[ok]])
    ca,cb=face(m,n),face(pad,-n)
    patch=ca&cb;r0,y0,r1,y1=patch.bounds
    moment=patch.area*patch.centroid.x
    # Contained circular-sector material cores. Mid-cell radius is separated
    # from both polygonal boundaries by more than worst chord sagitta.
    mc=sector(4.44,4.87,-6.,-5.205,-.29,.29)
    fc=sector(4.445,4.865,12.501,90.01,-.285,.285)
    miss=[vol(mc-dog),vol(fc-pad)]
    assert max(miss)<1e-8 and patch.area>1.12
    qa=read(ROOT/"run5/integrated3/issued.json")["rows"]["B"+h+":truck"]
    stages={str(p):witness(qpose(dog,p,0.,h),pad,.3) for p in (16.5,17.5,17.699,17.7,17.701,17.71,18.,18.5,45.,95.)}
    narrow=stop(h,.24)["stoppad"]
    cut=face(narrow,-n)&ca
    nc=dict(width_mm=cut.bounds[3]-cut.bounds[1],area_mm2=cut.area,SAr_mm3=cut.area*cut.centroid.x)
    assert nc["width_mm"]<.241 and stages["17.701"]["common_mm3"]>1e-6
    # At every q in [18,95] the intervals [-6,-5.205]+q and
    # [12.501,90.01] share >=.294°. Cone capacities are lower bounds.
    overlap=min(min(q-5.205,90.01)-max(q-6.,12.501) for q in (18.,95.))
    radius=(4.45,4.85);lower=math.radians(overlap)*(radius[1]**2-radius[0]**2)/2*.56
    assert lower>0
    others={}
    for p in np.linspace(-3.44,18.71,60):
        t=qpose(g["truck"],p,0.,h);joint=orig(h,"yoke")+g["stoparm"]
        others[float(p)]=[common(t,joint),distance(t,joint,.50)]
    post=interval(lambda t,cap:distance(qpose(g["truck"],17.7+t,0.,h),orig(h,"yoke")+g["stoparm"],cap),
                  np.deg2rad(1.)*np.linalg.norm((vv(g["truck"])-J)[:,[0,2]],axis=1).max(),goal=.0001,cap=.6)
    return dict(cad_face=dict(r_mm=[r0,r1],width_mm=y1-y0,span_mm=r1-r0,area_mm2=patch.area,SAr_mm3=moment,
                bearing_MPa=9.172/moment,normal=n,plane_through_J=J,candidate_bed_normal=Y,
                degrees_off_vertical_on_Y_bed=abs(np.rad2deg(np.arcsin(n@Y))),native_donor=qa),
                stages=stages,exclusion_proof=dict(crank="identical translation",all_spin=True,
                interval_deg=[18.,95.],containment_loss_mm3=miss,minimum_sector_width_deg=overlap,
                worst_1deg_polygon_outer_sag_mm=4.865*(1-np.cos(np.pi/360)),
                inscribed_radii=radius,every_pose_common_lower_mm3=lower),non_stop_probes=others,
                one_degree_after_physical_face_against_nonstop_yoke=post,NC6=nc,
                deposition="NOT measured: no new slicing. CAD axial/radial dimensions and contact timing only.")

def measure(out,trial,h):
    k=Article(out,trial);g=load(trial,h);kind=read(trial/"issue.json")["kind"]
    a=g["runner"]^g["truck"];dog=g["stopdog"]^g["truck"]
    low=g["indexlow"]^g["support"];hi=g["indexhigh"]^g["support"];pad=g["stoppad"]^g["yoke"]
    assert max(vol(g[n]-b) for n,b in [("runner",a),("stopdog",dog),("indexlow",low),("indexhigh",hi),("stoppad",pad)])<.000001
    sta=exposure(h,g);ords={};grid={};edges={}
    sp0={float(q):common(qpose(dog,q,0.,h),pad) for q in Q}
    window=(-3.44,-2.44) if kind=="low" else (-2.,2.) if kind=="wide" else (-1.,1.)
    for c in CRANK:
        rr=[]
        for p in Q:
            p=float(p);part=qpose(a,p,c,h)
            lc,uc=common(part,low),common(part,hi)
            s=sp0[p];flag=int(s>E)+2*int(max(lc,uc)>E)
            rr.append([p,s,lc,uc,flag])
        grid[float(c)]=rr;qq=[r[0] for r in rr if r[4]==0]
        ords[float(c)]=[min(qq),max(qq)] if qq else None
        # Refine every actual named-stock sign change, no imposed hold angle.
        e=[]
        for prev,cur in zip(rr,rr[1:]):
            if bool(prev[4])==bool(cur[4]):continue
            x,y=prev[0],cur[0]
            for _ in range(13):
                p=(x+y)/2;m=qpose(a,p,c,h)
                state=max(common(qpose(dog,p,0.,h),pad),common(m,low),common(m,hi))>E
                if state==bool(prev[4]):x=p
                else:y=p
            e.append([x,y,bool(prev[4]),bool(cur[4])])
        edges[float(c)]=e
    assert ledgercheck(grid,Q,CRANK)
    first=next((c for c in CRANK if any(z[2]>E or z[3]>E for z in grid[c] if z[0]<=18.5)),None)
    bad=[c for c in CRANK if not ords[c] or min(ords[c])<window[0] or max(ords[c])>window[1]]
    good_after=[float(c) for c in CRANK if all(ords[t] and ords[t][0]>=window[0] and ords[t][1]<=window[1] for t in CRANK if t>=c)]
    put(out/("range-"+h+".json"),dict(source=sha(trial/"issue.json"),observations=grid,refined_boundaries=edges,
        columns=["J2_deg","stopdog_vs_pad_mm3","runner_vs_lower_jaw_mm3","runner_vs_upper_jaw_mm3",
                 "bits: 0 requires clearance; 1 physical stop; 2 physical index; 3 both"],eps_mm3=E,
        all_360_spin_reason="stopdog/runner are on the truck, not rotors. Neither jaw nor fixed stop receives any tyre-spin, door, W or root-stroke transform.",
        commanded_cases=[[i,w,c,f,s,str(float(c))] for i,(w,c,f,s) in enumerate(COMMANDS)],cranks=CRANK,
        grid_pass=True,sample_admission_extents=ords,first_measured_index_overlap=first,
        last_bad_grid_crank=max(bad,default=None),first_grid_crank_all_subsequent_grid_angular_limits=min(good_after,default=None),
        all_pose_certificate_in="bounds-"+h+".json",notes="Never credit web, skin, rubber, pin, door, lock collision or assumed unreachable phase as index/stop. A fouled admitted state is a failure, not a physical exclusion."))
    fitted=read(REL/("travel-"+h+".json"))["c_fail"]["selected"]["closed"]
    before=[r for r in grid[0.] if -3.44<=r[0]<=18.5]
    @lru_cache(None)
    def dis(p,shift):
        j=(low+hi+g["indexweb"]).translate(-shift*S2)
        t=qpose(a,p,0.,h);return distance(t,j,1.)
    # Continuum in pitch, not just vertices at the loaded or airborne poses.
    rate=np.deg2rad(18.5+3.44)*np.linalg.norm((vv(a)-J)[:,[0,2]],axis=1).max()+FP
    ctl5=interval(lambda t,cap:dis(-3.44+(18.5+3.44)*t,0.),rate,goal=.15,cap=1.)
    after=min((dis(q,.20),q) for q in np.linspace(-3.44,18.5,90))
    def real(n,c,p,s):return tf(orig(h,n),tr(dmove(h,c))@rot(J,-Y,p)@rot(AXLES[n],Y,s))
    # Subtract ONLY test features. Native fore stays seated; the stop can
    # still exclude +45 when the index is removed. Never conflate those two.
    tests={}
    bareY=orig(h,"yoke");bareF=relief(h,"shared-support")
    key=lambda p:min(Q,key=lambda v:abs(v-p))
    dwn=qpose(dog,45.,0.,h)
    tests["NC1"]=dict(stop_before_mm3=common(dwn,pad),after_named_face_mm3=common(dwn,pad-pad),
        suppressed_owner_delta_mm3=vol(g["yoke"]-bareY),index_only_mm3=max(grid[0.][list(Q).index(45.)][2:4]),
        other_incidental_yoke_mm3=common(dwn,bareY),returned_rotor2_host_mm3=common(real("rotor2",0,45,0),relief(h,"host")))
    tests["NC2"]=dict(whole_removed_from_support_mm3=vol(g["support"]-bareF),remaining_owned_jaws_mm3=vol((low+hi)-(low+hi)),
        forced_45_fore_mm3=common(real("rotor0",1,45,0),relief(h,"fore-leaf")),remaining_physical_stop_at45_mm3=sp0[45.],
        forced_10_rotor2_host_mm3=common(real("rotor2",1,10,0),relief(h,"host")),remaining_stop_at10_mm3=sp0[10.],
        removed_named_stock_at10_mm3=max(grid[1.][list(Q).index(10.)][2:4]))
    stow=-3.44 if kind=="low" else 0.
    # Test from R5's first failing free-tyre crank as well as every later
    # commanded crank. Failure is reported even when there is no capture.
    cc=np.unique(np.r_[fitted["bracket"],[t for t in CRANK if t>=fitted["bracket"][0]]])
    av=[[c,common(qpose(a,stow+3,c,h),low),common(qpose(a,stow+3,c,h),hi)] for c in cc]
    tests["NC3"]=dict(j2=stow+3,from_c=cc[0],per_crank=av,
                     weakest_common_mm3=min(max(z[1:]) for z in av))
    cropped={c:[[v[0],v[1],0.,0.,int(v[1]>E)] for v in r if window[0]<=v[0]<=window[1]] for c,r in grid.items()}
    tests["NC4"]=dict(stock_delta_mm3=vol(g["support"]-bareF),range_after_deg=list(window),accepted=ledgercheck(cropped,Q,CRANK),
                     dropped=sum(len(grid[c])-len(r) for c,r in cropped.items()),full=ledgercheck(grid,Q,CRANK))
    tests["NC5"]=dict(down_continuous=ctl5,displaced_worst_attained_gap_mm_and_pitch=after,shift_mm=-.20*S2)
    tests["NC6"]=sta["NC6"]
    ok={"NC1":tests["NC1"]["stop_before_mm3"]>.1 and abs(tests["NC1"]["returned_rotor2_host_mm3"]-.4558)<.001,
        "NC2":abs(tests["NC2"]["forced_45_fore_mm3"]-.418701)<1.e-4 and abs(tests["NC2"]["forced_10_rotor2_host_mm3"]-.1673)<.001 and tests["NC2"]["removed_named_stock_at10_mm3"]>1e-6,
        "NC3":tests["NC3"]["weakest_common_mm3"]>E,"NC4":not tests["NC4"]["accepted"],
        "NC5":ctl5["pass_bound"] and after[0]<.15,"NC6":sta["cad_face"]["width_mm"]>=.7 and tests["NC6"]["width_mm"]<.241}
    for n,r in ok.items():print(h,("NEGATIVE CONTROL OK" if r else "NEGATIVE CONTROL FAIL"),n,flush=True)
    put(out/("controls-"+h+".json"),dict(issue=sha(trial/"issue.json"),stop=sta,tests=tests,expected_failures_observed=ok))
    print("R4",h,len(CRANK),"cranks ×",len(Q),"raw J2 × 360°; 147 commands; first jaw",first,
          "all-later sampled capture",min(good_after,default=None),"controls",sum(ok.values()),"/6",flush=True)


if __name__=="__main__":
    measure(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3])
