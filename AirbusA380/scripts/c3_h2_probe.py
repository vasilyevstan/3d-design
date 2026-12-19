"""Exact conductor phase convention: seg[p::20], sum within each phase,
then median over the 20 phases. No rounded example is used as a gate."""
from pathlib import Path
import sys,subprocess
import numpy as np
from c2_geometry import read,ref,write
from c3_stage import B,FN
from c3_tracks import surf,source_hits
def runs(ok):
    I=np.flatnonzero(ok);return [i for i in np.split(I,np.flatnonzero(np.diff(I)!=1)+1) if len(i)]
def stats(x,y,ok,norm=None):
    ok=ok&np.isfinite(y);segs=runs(ok);ph=[];tv=[];qs=[]
    for p in range(20):
        pp=[];rs=0.;v=0.
        for seg in segs:
            j=seg[p::20]
            if len(j)<3:continue
            pitch=np.degrees(np.arctan2(np.diff(y[j]),np.diff(x[j]))) if norm is None else norm[j]
            z=np.diff(pitch);s=np.abs(z).sum();rs+=(s-abs(pitch[-1]-pitch[0]))/2;v+=s;pp.extend(abs(z))
        ph.append(rs);tv.append(v);qs.extend(pp)
    turns={}
    for h in (1,5):
        peaks=[]
        for seg in segs:
            if len(seg)<2*h+1:continue
            xx=x[seg];v=y[seg]
            if norm is None:
                pi=np.degrees(np.arctan2(v[h:]-v[:-h],xx[h:]-xx[:-h]));pk=pi[h:]-pi[:-h]
            else:
                # Difference of the mean displayed directions of the
                # two adjacent chords, in the same centred x gauge.
                a=np.deg2rad(norm[seg]);u=np.exp(1j*a);mid=np.angle(u[h:]+u[:-h])
                pk=np.rad2deg(np.angle(np.exp(1j*(mid[h:]-mid[:-h]))))
            peaks.extend(zip(xx[h:-h],pk))
        order=sorted(peaks,key=lambda p:-abs(p[1]));top=[]
        for X,v in order:
            if all(abs(w[0]-X)>=1.0-1e-10 for w in top):top.append([X,v])
            if len(top)==5:break
        turns[str(round(h*.05,2))]=dict(maximum=order[0] if order else None,top_five=top,p99=float(np.percentile([abs(t[1]) for t in peaks],99)) if peaks else None)
    return dict(phase_median_1mm=float(np.median(ph)),phase_excess=ph,phase_median_total_variation=float(np.median(tv)),
                p99_1mm=float(np.percentile(qs,99)) if qs else None,turns=turns,finite_clear_rays=int(ok.sum()))
def probe(o,blend,out,extra=True):
    L=read(o/"inputs.json");F=Path(L["files"])/"A380-c3"
    def run(script,d):subprocess.run([B,"-b",str(blend),"--python-exit-code","1","-P",str(script),"--",str(d)],check=True)
    run(F/"skinprobe.py",out);subprocess.run([sys.executable,str(F/"compare.py"),str(out)],check=True)
    if extra:run(Path(__file__).with_name("c3_h2_extra.py"),out/"extra")
def main(o,G,out,sn=None):
    L=read(o/"inputs.json");F=Path(L["files"])/"A380-c3";w=read(read(L["frozen"][0])["windows_doors"][0])
    S=surf(o/(sn or "source8")/"spline.json");r=read(out/"probe.json");tracks=r["tracks"]+read(out/"extra/probe.json")["tracks"];result={};ret={}
    gpath=G/"tracks/all-rays.npz";av=np.load(gpath) if gpath.exists() else {}
    def dataset(p,extra):a=dict(np.load(p/"traces.npz"));a.update(dict(np.load(extra/"traces.npz")));return a
    ds=[dataset(F/"base",o/"H2-probe-baselines/base-extra"),dataset(F/"probe1",o/"H2-probe-baselines/h1-extra")]
    labels=["run2g","handoff1"]
    if sn:
        parent=o/"handoff2/probe2";ds.append(dataset(parent,parent/"extra"));labels.append("handoff2")
    current="handoff3" if sn else "handoff2";ds.append(dataset(out,out/"extra"));labels.append(current)
    for n,k,b,lo,hi in tracks:
        for tag,sg in (("L",-1),("R",1)):
            name=tag+"-"+n;vals=[z[name] for z in ds];x=vals[0][:,0];ok=np.ones(len(x),bool)
            if not all(np.array_equal(x,d[:,0]) for d in vals):raise ValueError(("probe sampling drift",name))
            if not k:
                for d in w["doors"]:
                    if d["side"]!=sg:continue
                    (a,lo0),(c,hi0)=np.min(d["outer"],axis=0),np.max(d["outer"],axis=0)
                    if lo0-.15<=b<=hi0+.15:ok&=(x<a-.15)|(x>c+.15)
            rows={key:stats(x,v[:,1],ok) for key,v in zip(labels,vals)}
            rows["physical_misses_no_new_masks"]={k:int(np.sum(ok&~np.isfinite(d[:,1]))) for k,d in zip(labels,vals)}
            rows["display_normals"]={key:stats(x,v[:,5],ok&np.isfinite(v[:,7]),v[:,7]) for key,v in zip(labels,vals)}
            maxes=[rows["run2g"]["phase_median_1mm"]]
            if n=="tail":maxes+=[6.99,7.14]
            if n=="belly":maxes.append(17.48)
            limit=min(maxes);now=rows[current]["phase_median_1mm"]
            rows["H7_limit"]=limit;rows["pass_excess"]=bool(now<=limit and rows["physical_misses_no_new_masks"][current]==0)
            if name in av:
                arr=av[name];use=arr[:,4]==0;rows["C3_chart"]=stats(arr[:,0],arr[:,2],use)
            result[name]=rows
    x=np.arange(0,40.001,.05);cy=stats(x,x*0+9.817,np.ones(len(x),bool))
    fault=stats(x,9.817+.04*np.cos(2*np.pi*x/3),np.ones(len(x),bool));assert cy["phase_median_1mm"]==0 and fault["phase_median_1mm"]>1.
    # Independent row comparator: raw lower row and the corresponding
    # 4-mm lateral section of the lower *ellipse*, before pressure blending.
    x=np.arange(47,138.001,.05);W,_,hi,z=[c(x) for c in S.rows];t=(hi+z)/2-(hi-z)/2*np.sqrt(1-np.minimum(1,(4/W)**2))
    geom=-source_hits(S,x,-1,4);ok=np.ones(len(x),bool)
    rowcmp={n:stats(x,-y,ok) for n,y in (("lower_row",z),("Y4_fairing",t),("qualified_composite",geom))}
    if not sn:
        for hand in "LR":
            rr=result[hand+"-belly"];rr["H1_row_plus_quarter"]=min(rowcmp["Y4_fairing"]["phase_median_1mm"]+.25,17.48,rr["H7_limit"])
    write(out/"full-span.json",dict(blend_sha=r["sha"],source=ref(o/(sn or "source8")/"spline.json"),tracks=tracks,rows=result,
        lower_spline_comparators=rowcmp,positive_cylinder=cy,cosine_control=fault,scope="exact original compare.py door gaps; each additional missing ray retained; display normals separate; fixed phase convention and unrounded reference"))
    print("H7 RIGHT 1mm physical before/after/limit",[(k,round(v[labels[-2]]["phase_median_1mm"],5),round(v[current]["phase_median_1mm"],5),round(v["H7_limit"],6)) for k,v in result.items() if k.startswith("R-")],flush=True)
    print("NEGATIVE CONTROL OK cylinder",cy["phase_median_1mm"],"localized finite cosine",fault["phase_median_1mm"],flush=True)
if __name__=="__main__":
    mode,o,*a=sys.argv[1:];o=Path(o).resolve()
    if mode=="probe":probe(o,Path(a[0]).resolve(),Path(a[1]).resolve())
    else:main(o,o/a[0],Path(a[1]).resolve())
