"""L2'(c') deposited controls on packed N7 (kit-21) BR receiver, seated-gap metric (N9-lead-final2 §2):
 BR +X binding control: 0.420x0.070 capsule at (148.949589,10.785143), L15 -> truly unpaired rays must FAIL;
 BR -X metric check: capsule at (146.975847,11.299428) must FAIL on seated gap (axis metric false-passes)."""
import sys, json, numpy as np, shapely as sh
from shapely.geometry import LineString
import n9_final_probe as P, l2_probe as ll
from pathlib import Path
K21,U11B,OUT=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
A,ls,na,_=ll.read(K21); p4=ll.p4stock(K21,U11B); maps,D,lp,_=p4
site="BR"; cx,cy,land,depth,xc=ll.SITES[site]
ii=np.flatnonzero((ls[:,0]>=land-.55)&(ls[:,0]-ls[:,1]<=land+depth+.48))
ha={j:ll.solid(A,site,j) for j in ii}
meta,lay,gj=maps[site]; wx,wy=gj["tenon"]; m=np.asarray(meta["print_M"]); R=m[:3,:3]
off=m[:3,3]+lay["offset"]-R@np.r_[gj["recentre"],gj["seat"]["dz"]]
pm={j:ll.geom(D.get((site,j,0),[])) for j in range(len(lp)) if D.get((site,j,0))}
recs=[]
for j in ii:
    top,h=ls[j]; z=top-h/2
    if not land+.28<=z<=land+depth-.22: continue
    for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
        w=(wy if dx else wx)/2-.2; v=np.array([dx,dy,0.])
        for q in np.linspace(-w,w,15):
            o=np.array([xc-q*dy,cy+q*dx,z]); a=ll.lookup_wall(ha[j],z,o[:2],v[:2])
            origin=R@o+off; mv=R@v; z1=(origin+mv*3)[2]; lo,hi=sorted((origin[2],z1))
            js=np.flatnonzero((lp[:,0]>=lo)&(lp[:,0]-lp[:,1]<=hi))
            hits=P.run_intervals({k:pm[k] for k in js if k in pm},lp,origin,mv,3.)
            male=next((bb for aa,bb in hits if aa<.03),None)
            recs.append(dict(layer=int(j),origin=o.tolist(),dir=[dx,dy],n7=float(a) if np.isfinite(a) else None,male=male))
base=P.directional([dict(r,candidate=r["n7"]) for r in recs])
res={}; lines=[]
def run(name,c,dirv,zt):
    j=min(ii,key=lambda k:abs(ls[k][0]-ls[k][1]/2-zt)); z=ls[j][0]-ls[j][1]/2
    t=np.array([-dirv[1],dirv[0]]); c=np.array(c)
    patch=sh.buffer(LineString([c-.035*t,c+.035*t]),.21,quad_segs=48); mut=sh.union(ha[j],patch)
    new=[]
    for r in recs:
        cand=r["n7"]
        if r["layer"]==j:
            f=ll.lookup_wall(mut,r["origin"][2],r["origin"][:2],r["dir"]); cand=float(f) if np.isfinite(f) else None
        new.append(dict(r,candidate=cand))
    d=P.directional(new)[str(tuple(dirv))]
    unp=[x for x in d["new"]]
    gmin=min((x["gap"] for x in unp),default=None); lim=d["N7_ref"]-.02
    empty=all(r["n7"] is None for r in recs if r["layer"]==j and r["dir"]==list(dirv) and any(abs(x["origin"][1]-r["origin"][1])<1e-9 for x in unp))
    drift=max(abs(a-b) for a,b in [d["paired_host_min"]]) if None not in d["paired_host_min"] else None
    axis=min((x["candidate"] for x in unp),default=None); axislim=min(r["n7"] for r in recs if r["n7"] is not None and r["dir"]==list(dirv))-.02
    ok=(gmin is not None and gmin<lim-1e-9)
    lines.append(f"{'NEGATIVE CONTROL OK' if ok else 'NEGATIVE CONTROL FAILED'} L2'(c') {name}: layer z {z:.6f}, capsule 0.420x0.070 at {tuple(c)} on packed N7; {len(unp)} truly unpaired rays (N7 baseline empty: {empty}), min seated gap {gmin:.6f} < limit {lim:.6f} (N7_ref {d['N7_ref']:.6f} - 0.020) -> FAIL by {lim-gmin:.6f}; paired minima drift {drift}; host-axis reading {axis:.6f} vs axis limit {axislim:.6f} (axis metric {'passes' if axis>=axislim else 'fails'})")
    res[name]=dict(z=z,unpaired=unp,limit=lim,gap=gmin,axis=axis,axislim=axislim,drift=drift)
run("BR +X binding control",(148.949589,10.785143),(1,0),8.560165)
run("BR -X metric check",(146.975847,11.299428),(-1,0),8.560165)
for l in lines: print(l)
json.dump(dict(lines=lines,res=res),open(OUT,"w"),indent=1,default=str)
