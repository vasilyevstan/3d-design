"""Independent exact axial cuts through saved Blender-world binary32
triangles. The original skinprobe/compare output is *not* replaced.
Use rational comparisons at 1/20-mm stations, then convert the winning
ordinate once for the angular gauges. No zeroing or epsilon subtraction.
"""
from pathlib import Path
import sys,math
if "--" in sys.argv and __name__=="__main__":
    import bpy,numpy as np
    dst=Path(sys.argv[sys.argv.index("--")+1]);rows={};bpy.context.view_layer.update()
    for ob in bpy.context.view_layer.objects:
        key=ob.get("owner","")
        if not key.startswith(("Fuselage-L | AMS ","Fuselage-R | AMS ")):continue
        m=ob.data;m.calc_loop_triangles();V=np.array([ob.matrix_world@v.co for v in m.vertices],"f4")
        F=np.empty(len(m.loop_triangles)*3,"i4");m.loop_triangles.foreach_get("vertices",F)
        rows[key+"|v"]=V;rows[key+"|f"]=F.reshape(-1,3)
    if len(rows)!=16:raise ValueError("unscored physical owners")
    with dst.open("xb") as h:np.savez_compressed(h,**rows)
else:
    import numpy as np
    from fractions import Fraction as Q
    from c2_geometry import ref,read,write
    from c3_h2_probe import stats
    from c3_stage import B,FN
    import subprocess
    def profile(T,k,b,lo,hi,sg):
        bound=1 if k else 2;dst=2 if k else 1;orient=k if k else sg
        b=Q(str(b))*(sg if k else 1);a0=round(lo*20);a1=round(hi*20);Y=[None]*(a1-a0+1)
        # A generous candidate inclusion margin; every decision AFTER it
        # (in/out, boundary tie, coverage, winner) is exact.
        use=(T[:,:,bound].min(1)<=float(b)+1e-10)&(T[:,:,bound].max(1)>=float(b)-1e-10)&(T[:,:,0].min(1)<=hi+1e-8)&(T[:,:,0].max(1)>=lo-1e-8)
        def segment(i,j):
            x,y=i;u,z=j
            if u<x:x,u,y,z=u,x,z,y
            first=max(a0,math.ceil(x*20));last=min(a1,math.floor(u*20))
            if last<first:return
            if x==u:
                w=max(y,z);I=first-a0
                if Y[I] is None or w>Y[I]:Y[I]=w
                return
            rate=(z-y)/(u-x);v=y+(Q(first,20)-x)*rate;inc=rate/20
            for h in range(first-a0,last-a0+1):
                if Y[h] is None or v>Y[h]:Y[h]=v
                v+=inc
        for t in T[use]:
            p=[(Q(float(row[0])),Q(float(row[bound]))-b,orient*Q(float(row[dst]))) for row in t]
            pts=[(x,z) for x,d,z in p if d==0]
            if len(pts)==3:
                for i in range(3):segment(pts[i],pts[i-1])
                continue
            for i,(x,d,z) in enumerate(p):
                X,D,Z=p[i-1]
                if (d<0<D) or (D<0<d):
                    frac=d/(d-D);pts.append((x+frac*(X-x),z+frac*(Z-z)))
            if len(pts)==1:segment(pts[0],pts[0])
            elif len(pts)==2:segment(*pts)
        return np.arange(a0,a1+1)/20,np.array([float(v) if v is not None else np.nan for v in Y]),int(use.sum())
    def door_ok(x,k,b,sg,w):
        ok=np.ones(len(x),bool)
        if not k:
            for d in w["doors"]:
                if d["side"]!=sg:continue
                (a,z),(c,t)=np.min(d["outer"],axis=0),np.max(d["outer"],axis=0)
                if z-.15<=b<=t+.15:ok&=(x<a-.15)|(x>c+.15)
        return ok
    def score(o,D,name):
        S=D/name;z=np.load(S/"world.npz");L=read(o/"inputs.json");f=read(L["frozen"][0]);w=read(f["windows_doors"][0])
        cfg=read(D/"inputs.json");G=Path(cfg["stage"]);tracks=read(G/cfg.get("probe","probe2")/"full-span.json")["tracks"];result={};curves={}
        for h,sg in (("L",-1),("R",1)):
            ts=np.vstack([z[f"Fuselage-{h} | AMS {j}|v"][z[f"Fuselage-{h} | AMS {j}|f"]] for j in (1,2,3,4)])
            for n,k,b,lo,hi in tracks:
                x,y,count=profile(ts,k,b,lo,hi,sg);ok=door_ok(x,k,b,sg,w);key=h+"-"+n;row=stats(x,y,ok);row["misses"]=int((ok&~np.isfinite(y)).sum());row["triangles_in_chart"]=count
                result[key]=row;curves[key]=np.c_[x,y]
        with (S/"curves.npz").open("xb") as h:np.savez_compressed(h,**curves)
        write(S/"measured.json",dict(world=ref(S/"world.npz"),rows=result,method="binary-rational maximum occupied ordinate, original door gaps, seg[p::20] individually in each clear interval"))
        print("EXACT PROFILE",name,[(k,result["R-"+k]["phase_median_1mm"]) for k in ("lower","mid","barrel","tail","crown","belly")],flush=True)
    def main(o,G,D):
        from concurrent.futures import ThreadPoolExecutor
        D.mkdir(exist_ok=False);L=read(o/"inputs.json");homes={"calibration":o/"H2-calibration1/AXIAL-CYLINDER-CONTROL.blend",
             "run2g":Path(L["blend"][0]),"handoff1":o/"handoff1"/FN,"handoff2":G/"stage"/FN}
        write(D/"inputs.json",dict(stage=str(G),saved={k:ref(p) for k,p in homes.items()}))
        def worker(n,p):
            q=D/n;q.mkdir(exist_ok=False)
            subprocess.run([B,"-b",str(p),"--python-exit-code","1","-P",str(Path(__file__).resolve()),"--",str(q/"world.npz")],check=True)
            subprocess.run([sys.executable,"-Bu",str(Path(__file__).resolve()),"score",str(o),str(D),n],check=True)
        with ThreadPoolExecutor(max_workers=3) as ex:list(ex.map(lambda t:worker(*t),homes.items()))
        a={n:read(D/n/"measured.json")["rows"] for n in homes};c=a["calibration"]
        tested=[k for k in c if c[k]["turns"]["0.05"]["maximum"] is not None];peak=max(abs(c[k]["turns"]["0.05"]["maximum"][1]) for k in tested);ph=max(c[k]["phase_median_1mm"] for k in tested)
        if len(tested)!=36 or any(c[k]["misses"] for k in tested) or peak!=0 or ph!=0:raise ValueError(("not a calibrated positive",len(tested),peak,ph))
        # Real triangulated tube with a corrugation, not a perturbation
        # after reading the ordinates. Reuse the exact triangle routine.
        x=np.arange(39.,63.01,.25);ang=np.arange(192)*2*np.pi/192;R=9.817+.04*np.cos(2*np.pi*x/3)
        v=np.stack(np.broadcast_arrays(x[:,None],R[:,None]*np.sin(ang),19+R[:,None]*np.cos(ang)),axis=2).reshape(-1,3).astype("f4")
        a0=np.arange(192*(len(x)-1));b=(a0//192)*192+(a0%192+1)%192
        ff=np.vstack([np.c_[a0,b,b+192],np.c_[a0,b+192,a0+192]]);x,y,_=profile(v[ff],0,19.,40.,62.,1)
        neg=stats(x,y,np.ones(len(x),bool));assert neg["phase_median_1mm"]>1 and abs(neg["turns"]["0.25"]["maximum"][1])>.30
        raw=read(G/"probe2/full-span.json")["rows"];out={}
        for k,r in a["handoff2"].items():
            good=raw[k]["H7_limit"];old=a["run2g"][k]["phase_median_1mm"];cur=r["phase_median_1mm"]
            out[k]=dict(authorised_limit=good,raw_conductor=raw[k]["handoff2"]["phase_median_1mm"],exact_parent=old,exact_handoff1=a["handoff1"][k]["phase_median_1mm"],exact_handoff2=cur,
                both_fixed_and_exact_nonregression=bool(cur<=min(good,old) and raw[k]["pass_excess"] and r["misses"]==0),misses=r["misses"])
        write(D/"calibrated.json",dict(controls=dict(cylinder_max005=peak,cylinder_max_phase=ph,physical_wavy_tube=neg),unmodified_raw=ref(G/"probe2/full-span.json"),
            all_exact={n:ref(D/n/"measured.json") for n in homes},rows=out,method="Original mandated numbers retained. Corrected instrument cross-check uses exact intersections on actual world vertices, not a baseline substitution."))
        print("EXACT cylinder all 36 physical tracks 0 / 0. NEGATIVE CONTROL OK corrugated mesh",neg["phase_median_1mm"],flush=True)
    if __name__=="__main__":
        mode=sys.argv[1]
        if mode=="score":score(Path(sys.argv[2]).resolve(),Path(sys.argv[3]).resolve(),sys.argv[4])
        else:
            o=Path(sys.argv[2]).resolve();main(o,o/sys.argv[3],o/sys.argv[4])
