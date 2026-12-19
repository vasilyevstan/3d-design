"""Re-index the existing B16 leaf on its own post before changing the hinge.
Keep both bushings, common host, native sheets, independent gear envelopes
and check either sequence. No software-held open state is credited.
"""
import sys
from pathlib import Path
import numpy as np
from current_five_fit import Bench,ROOT,HOST,read,sha,put,source_mesh,bounds,vol,common,d,move,prism,outline,rot,tr,openhand,moving,tf

def fixture(root,h):
    p=root/"body16"/h/"result.json";ip=root/"rig14b"/h/"result.json";wp=root/"wing17"/h/"result.json"
    j=read(p);z=read(ip);w=read(wp);M=np.diag([1,1 if h=="R" else -1,1,1])
    wo={k:source_mesh(*f) for k,f in z["assets"].items()};wo.update({k:source_mesh(*w["assets"][k]) for k in ("fork","truck")})
    b=Bench(ROOT/"run7/two",h);reg=read(HOST)["hand"][h];fork=source_mesh(*reg["source_fork"])
    refs=read(Path(b.j["closure"][0]).parent/"gauges.json")["two"][h];mask=prism(outline(h,"two").buffer(-.188,quad_segs=12))
    H=source_mesh(*j["host"]);ng=d.air(h);skin=(ng-ng.translate([0,0,.60]))^source_mesh(*reg["modified_host"])
    _,route,parts=openhand(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB7-B-internal.jIoGY6/run8"),h)
    clip=d.md.Manifold.cube([35,32,28],True).translate([105,7,8]);WB=[];BB=[]
    for st in z["states"]:
        c=st["c"];wb=moving(h,route,parts,c);wb.pop("fork")
        W=tf(d.union([tf(wo["fork"]+wo["truck"],np.array(st["shift"])),wo["mount"],*[tf(wo[n],np.array(v)) for n,v in st["mats"].items()]]),M)
        B=d.union([*wb.values(),parts["return0"],parts["return1"],fork.translate(move(h,c,"two")),
            *[b.real(c,b.centre(c),0,k) for k in ("truck","rotor0","rotor1","rotor2")]])
        # Eagerly materialize each clipped pose, not a 50-way ever-growing
        # manifold expression. Pairwise maxima (not a union volume) keep
        # the individual obstructing poses intact, without exhausting RAM.
        for arr,obj in ((WB,W),(BB,B)):
            m=obj^clip
            mesh=m.to_mesh64()
            arr.append(d.md.Manifold(mesh))
    return (p,ip,wp),j,refs,mask,H,skin,(WB,BB)

def against(m,group):
    gap=.18;peak=0.;aa=bounds(m)
    for v in group:
        bb=bounds(v)
        if np.linalg.norm(np.maximum(0.,np.maximum(aa[0]-bb[1],bb[0]-aa[1])))>=gap and gap>0:continue
        g=m.min_gap(v,.18);gap=min(gap,g)
        if g<1e-7:peak=max(peak,common(m,v))
    return gap,peak

def build(root,h,out):
    (p,ip,wp),j,refs,mask,H,skin,obs=fixture(root,h);out.mkdir()
    flight=obs[0][-1]+obs[1][-1];rec={};options={}
    for n,r in j["panels"].items():
        leaf=source_mesh(*r["assets"]["leaf"]);S=source_mesh(*refs[n+"-sheet"])^mask;px,py,kx,ky,height,drop,old=r["params"]
        P=np.array(S.ray_cast([px,py,-3],[px,py,22])[0].position);u=np.array([kx,ky,1.]);u/=np.linalg.norm(u)
        support=source_mesh(*r["assets"]["root"])
        def at(dp,a):return tf(leaf,tr(-dp*u)@rot(P,u,a))
        prev=at(drop,old)
        rr=[]
        for dp in np.unique(np.r_[.26,.52,drop,drop+.08]):
            for a in range(-180,180,8):
                pk=at(dp,a);gaps,xs=zip(*(against(pk,g[::6]+[g[-1]]) for g in obs))
                sc=sum(xs)+sum(max(0.,.16-g) for g in gaps)+common(pk,skin)+common(pk,support)+max(0.,.40-bounds(pk)[0,2])
                rr.append((sc,dp,a,xs,gaps))
        top=[];seen=set()
        for _,dp,a,xs,gaps in sorted(rr,key=lambda v:v[0]):
            if (round(dp,2),a//12) in seen:continue
            seen.add((round(dp,2),a//12))
            for ang in (a,a-360 if a>0 else a+360):
                ms=[at(f*dp,0) for f in np.linspace(0,1,7)]+[at(dp,ang*f) for f in np.linspace(0,1,43)]
                fx=max(common(m,flight) for m in ms);sk=max(common(m,skin) for m in ms);sx=max(common(m,support) for m in ms)
                baseX=max(common(m,H) for m in ms);floor=min(bounds(m)[0,2] for m in ms)
                pg,px=zip(*(against(ms[-1],g) for g in obs));gaps=pg;xs=px
                rank=sum(xs)+sum(max(0.,.15-g) for g in gaps)+fx+sk+sx+baseX+max(0.,.4-floor)
                top.append((rank,(dp,ang),ms,dict(park_X=xs,park_gap=gaps,flight_X=fx,skin_X=sk,root_X=sx,common_host_X=baseX,floor=floor)))
            if len(seen)>=5:break
        top.sort(key=lambda t:t[0]);options[n]=top[:5]
        rec[n]=dict(original_angle=old,original_park_X=[against(prev,g)[1] for g in obs],angle_grid_best=sorted(rr,key=lambda v:v[0])[0],pivot=P,axis=u)
    pairs=[]
    for F in options["fore"]:
        for A in options["aft"]:
            f,a=F[2],A[2];order=[max(max(common(q,a[0]) for q in f),max(common(f[-1],q) for q in a)),max(max(common(q,f[0]) for q in a),max(common(a[-1],q) for q in f))]
            pairs.append((F[0]+A[0]+min(order),F,A,order))
    _,F,A,order=min(pairs,key=lambda t:t[0])
    for n,e in zip(("fore","aft"),(F,A)):
        rec[n].update(pose=e[1],measured=e[3])
        print("B same-post",h,n,"park",rec[n]["original_park_X"],"->",e[3],"draw/angle",e[1],flush=True)
    put(out/"result.json",dict(sources=[[str(v),sha(v)] for v in (p,ip,wp)],panels=rec,orders=order,
        scope="Measured as-built post and leaves, changed end pose only. No hold credit until physical seated stop; no hidden or protected skin machining."))

if __name__=="__main__":
    root,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=False,parents=True)
    for h in "RL":build(root,h,out/h)
