"""Reopen N dry press pair, both W index carriages, both B roots/leaves and
tracks in aircraft FS coordinates in the SAME frame. Coupled finite samples
expose strikes, not a certificate of continuous motion. N retained DOWN in
this diagnostic: it is not mislabelled as a functional UP nose module.
"""
import sys
from pathlib import Path
import numpy as np
from b_cover_pairfit import Bench,ROOT,HOST,read,sha,put,source_mesh,bounds,vol,common,d,move,prism,outline,rot,tr,openhand,moving,tf

def build(root,issued,out):
    out.mkdir(exist_ok=False,parents=True);cur=root/"drycap2/result.json";N=read(cur)
    nose=d.union([source_mesh(*f) for f in N["assets"].values()])
    assert 5<bounds(nose).mean(0)[0]<20
    records={}
    for h in "RL":
        wp=root/"wing14"/h/"result.json";bp=root/"body16"/h/"result.json";w,b=read(wp),read(bp)
        mirror=np.diag([1.,1 if h=="R" else -1,1,1]);bm=lambda m:tf(m,mirror)
        re=read(HOST)["hand"][h];BH=bm(source_mesh(*b["host"]));bf=source_mesh(*re["source_fork"])
        bench=Bench(ROOT/"run7/two",h);refs=read(Path(bench.j["closure"][0]).parent/"gauges.json")["two"][h]
        mask=prism(outline(h,"two").buffer(-.188,quad_segs=12))
        doors={};poses={}
        for n,v in b["panels"].items():
            leaf=source_mesh(*v["assets"]["leaf"]);S=source_mesh(*refs[n+"-sheet"])^mask
            px,py,kx,ky,height,drop,ang=v["params"];P=np.array(S.ray_cast([px,py,-3],[px,py,22])[0].position)
            u=np.array([kx,ky,1.]);u/=np.linalg.norm(u)
            poses[n]=[bm(leaf),bm(tf(leaf,tr(-drop*u)@rot(P,u,ang)))];doors[n]=bm(source_mesh(*v["assets"]["root"]))
        _,route,parts=openhand(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB7-B-internal.jIoGY6/run8"),h)
        ip=issued/h/"result.json";frames=read(ip);assert frames["source"]==[str(wp),sha(wp)]
        wo={n:source_mesh(*f) for n,f in frames["assets"].items()}
        wo["added"]=(wo["fork"]-wo["source-yoke"])+(wo["truck"]-wo["source-truck"])
        assert abs(vol(wo["added"])-frames["added_mm3"])<1e-6
        wo["fork-and-truck"]=wo["fork"]+wo["truck"]
        minima=frames["minima"];peaks=frames["peaks"]
        def metric(name,a,b,c):
            gap=a.min_gap(b,.7);x=common(a,b) if gap<1e-6 else 0
            if name not in minima or gap<minima[name][0]:minima[name]=[gap,c]
            if name not in peaks or x>peaks[name][0]:peaks[name]=[x,c]
        for state in frames["states"]:
            c=state["c"];shift=np.array(state["shift"]);W=tf(wo["added"],shift)
            B=moving(h,route,parts,c);B.pop("fork");B.update(fork=bf.translate(move(h,c,"two")),
                **{n:bench.real(c,bench.centre(c),0,n) for n in ("truck","rotor0","rotor1","rotor2")})
            B.update(ret0=parts["return0"],ret1=parts["return1"])
            gear=bm(d.union(list(B.values())))
            # Compare added components to the respective host as well as
            # whole W/B owners to each other; no declared-adjacency erasure.
            metric("W-add/B-common-host",W,BH,c)
            WA=d.union([tf(wo["fork-and-truck"],shift),*[tf(wo[k],np.array(v)) for k,v in state["mats"].items()],wo["mount"]])
            metric("whole-W/B-gear",WA,gear,c);metric("N-down/W",nose,WA,c);metric("N-down/B",nose,gear,c)
            for n in doors:
                metric(n+"-root/B-gear",doors[n],gear,c);metric(n+"-park/B-gear",poses[n][1],gear,c)
                metric(n+"-park/whole-W",poses[n][1],WA,c)
        records[h]=dict(sources=[[str(x),sha(x)] for x in (wp,bp,cur,ip)],minima=minima,peaks=peaks)
        print("FIVE simultaneous",h,"hits",{k:round(v[0],6) for k,v in peaks.items() if v[0]>1e-7},flush=True)
    put(out/"result.json",dict(hands=records,
        scope="W14, B16, drycap2 assembled comparison. 50 paired samples; nose only DOWN, no full J2 band/independent-coordinate proof, N closure or load pass. Do not slice."))

if __name__=="__main__":build(*(Path(x).resolve() for x in sys.argv[1:]))
