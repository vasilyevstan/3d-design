"""Reproduce the registered drawer's early collision, replace the actual guides and bound the whole stroke.

python -B n83_conjugate_path.py R56_SIDE R76_NOSE FRESH_OUT
Only the two fixed cheek tracks and hidden spring foot change. The 0.60
skin, moving fitted drawer, wave spring, frozen gear stations and OML stay.
"""
import heapq
import sys
from pathlib import Path

import numpy as np

from n66_registered_drawer import (allof,box,checked,digest,drawer,hit,law,load,read,run,
    spring_foot,tf,topo,turn,volume)

PIN="0186d810a101158ef31f6f3f9ac6ac430273f014bc60c7abd7d02670a25ee178"


def bound_gap(m,obs,course,tol=.0015):
    """Lipschitz certificate on EVERY pose of the actual piecewise rigid law.

    On each half interval the translation is linear; point rotation about
    the fixed Y axis has chord <= 2 r sin(delta/2). Distance to closed
    stationary stock is 1-Lipschitz in the displaced moving surface.
    """
    tab=np.array(course["knots"])
    p=np.asarray(course["pivot"])[[0,2]]
    radius=np.linalg.norm(np.asarray(m.to_mesh64().vert_properties)[:,[0,2]]-p,axis=1).max()
    seen={};low=[];best=(np.inf,0.)
    def measure(f):
        nonlocal best
        if f not in seen:seen[f]=tf(m,law(course,f)).min_gap(obs,.6)
        best=min(best,(seen[f],f));return seen[f]
    def insert(k,l,h):
        a,b=tab[k:k+2];u=(h-l)/(b[0]-a[0]);f=(l+h)/2
        vmax=np.linalg.norm(b[1:3]-a[1:3])*u/2+2*radius*np.sin(np.deg2rad(abs(b[3]-a[3]))*u/4)
        g=measure(f);heapq.heappush(low,(max(0.,g-vmax),k,l,h))
    for k in range(len(tab)-1):
        measure(tab[k,0]);insert(k,tab[k,0],tab[k+1,0])
    measure(tab[-1,0])
    while best[0]-low[0][0]>tol:
        if len(seen)>15000:raise ValueError("drawer clearance unresolved")
        _,k,l,h=heapq.heappop(low);f=(h+l)/2;insert(k,l,f);insert(k,f,h)
    return dict(lower_mm=low[0][0],upper_mm=best[0],witness_fraction=best[1],
                intervals=len(low),samples=len(seen),radius_mm=radius)


def main(side,prior,out):
    source=checked([prior/"fit.json",PIN]);j=read(source)
    def get(k):
        p,h=j["assets"][k];return load([prior/p,h])
    def build(b,ix):
        if j["source"]!=b.sources:raise ValueError("changed installed datum")
        hosts={h:get("bare"+h) for h in "LR"}
        old=j["law"];skin=get("skin");A=get("A");witness=.32444
        oldhit=[hit(tf(skin,law(old,witness)),hosts[h]) for h in "LR"]
        if oldhit[0]<.00065 or oldhit[1]<.000040:raise ValueError(("old between-knot collision missing",oldhit))
        # First go IN without moving the aft skin edge along the lip. No
        # 5° knee: its interpolated motion (not its endpoints) cut the skin.
        knots=np.array(old["knots"]).tolist()
        knots[1][2:]=[.875,0.]
        knots[2][2:]=[.979,0.]
        r=dict(type=old["type"],pivot=old["pivot"],knots=knots)
        dr,dm=drawer(b,r,True)
        if volume(dr["A"]-A)+volume(A-dr["A"])>1e-7:raise ValueError("running gear/real door changed")
        if min(hit(dr["rail"+h],hosts[h]) for h in "LR")<.08:raise ValueError("floating conjugate guide")
        G=turn(b.J,119.15)
        k=134;P=read(checked(j["fore_bank"]));nn=b.names.index("pawlF");mid=int(b.ids[k,nn])
        pa=P["materials"][mid]["active"];pawl=load([Path(j["fore_bank"][0]).parent/pa["path"],pa["sha256"]])
        # The same fore pose, pawl material and W=0 are used on both strokes.
        rows=[i for i,z in enumerate(b.cmd) if 0.<float(z["command"]["Afraction"])<1.]
        for i in rows:
            c=b.cmd[i]["command"]
            if (float(c["phi"])!=119.15 or float(c["O1stroke"])!=0 or int(b.ids[i,nn])!=mid or
                any(not np.array_equal(b.transforms[i,b.names.index(n)],b.transforms[k,b.names.index(n)]) for n in ("F","pawlF"))):
                raise ValueError("unknown or varying owner during drawer opening")
        root=spring_foot(hosts,-.15)
        geom={**hosts,**{"guide"+h:dr["rail"+h] for h in "LR"},"port-index":ix["port"],"star-race":ix["star"],
              "returned-key":ix["key"],"spring":get("spring0"),"spring-root":root,
              "old-cam-roots":get("cam_rootL")+get("cam_rootR"),"stowed-leg":tf(ix["leg"],G),
              "stowed-C-wheel":tf(get("wheelC"),G),"table-wheel-comparator":tf(get("wheel"),G),
              "actual-fore":tf(get("F"),b.transforms[k,b.names.index("F")]),"actual-fore-pawl":tf(pawl,b.transforms[k,nn])}
        # Use full moving material. A broad crop accelerates queries: prove
        # its boundary stays >0.6 away from the entire swept drawer first.
        roi=box([18.,0.,12.],[30.,11.,16.])
        for a,z in zip(knots,knots[1:]):
            l,h=np.array(roi.bounding_box()).reshape(2,3)
            lo,hi=np.array(tf(A,law(r,(a[0]+z[0])/2)).bounding_box()).reshape(2,3)
            rad=np.linalg.norm(np.asarray(A.to_mesh64().vert_properties)[:,[0,2]]-np.asarray(r["pivot"])[[0,2]],axis=1).max()
            delta=.5*np.linalg.norm(np.asarray(a[1:3])-z[1:3])+2*rad*np.sin(np.deg2rad(abs(a[3]-z[3]))/4)
            if min(np.min(lo-l),np.min(h-hi))<.61+delta:raise ValueError("drawer crop failed")
        solid=allof([m^roi for m in geom.values()])
        bound=bound_gap(A,solid,r)
        newhit=[hit(tf(A,law(r,witness)),hosts[h]) for h in "LR"]
        parked=tf(A,law(r,1.));footgap=[parked.min_gap(q,.6) for q in (get("spring_root"),root)]
        if (bound["lower_mm"]<=.00001 or max(newhit)>1e-7 or footgap[0]>.05001 or footgap[1]<.15):
            raise ValueError(("nominal path or local foot correction failed",bound,newhit,footgap))
        first=tf(A,law(r,bound["witness_fraction"]));who={k:first.min_gap(m,.6) for k,m in geom.items()}
        print("NEGATIVE CONTROL OK old full skin at f=.32444",oldhit,"new full drawer",newhit,flush=True)
        print("NEGATIVE CONTROL OK restore old spring foot, parking clearance",footgap,"mm",flush=True)
        print("N83 nominal full stroke clearance",bound,"F3 required >=.15 BEFORE play; owners",who,flush=True)
        dm.update(R76=[str(source),digest(source)],old_lip_hit=oldhit,new_lip_hit=newhit,
            same_installed_skin_loss_mm3=volume(skin-dr["A"]),same_complete_drawer_mm3=volume(A-dr["A"])+volume(dr["A"]-A),
            foot_shift_Y_mm=-.15,foot_gap_old_new=footgap,bench_fixed_rows=len(rows),full_stroke_bound=bound,
            at_witness=who,unpaid_F3_before_play_mm=max(0.,.15-bound["upper_mm"]),
            scope="Bound covers full moving fitted A against all identified parked owners during A stroke only. No F3, F7, seat, process or purchase credit.")
        return [(0.,r,dict(only_ranking=True))],r,dr,dm,hosts,{k:dict(prior=j["cuts"][k],additional_native_removed=0.) for k in "LR"}
    return run(side,out,build,spring_foot_dy=-.15)


if __name__=="__main__":sys.exit(main(*(Path(a).resolve() for a in sys.argv[1:])))
