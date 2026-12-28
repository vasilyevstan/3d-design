"""AM7: evaluate actual interface, unsupported roads and AM7 cost.
All coordinates are in the C31c plate frame, removing the common +2.50.
"""
from pathlib import Path
import sys,json,hashlib
import numpy as np
import shapely as sh
import c31p3brim as B
from c31p3brim import P
import c30slice_lib as L


def local_contact(out,src,dst,job,strict=False):
    """Trace the archived contact swath course by course up the REC slope.
    Each point may use only the locally eligible interface or a real bed
    contact. Do not project higher interfaces onto the inboard patch.
    """
    B.MESHES=out
    B.SRC=B.PRJ=src
    B.DY=0.
    old=B.maps()
    r=B._shift_y(P.load(str(job),3),2.50)
    z=np.round(r["ztop"],4)
    ext=(r["E"]>0)&(r["feat"]>=0)&(np.hypot(r["x1"]-r["x0"],r["y1"]-r["y0"])>1e-5)
    ids=[k for k,v in r["names"].items() if v in B.WINGS]
    model=ext&np.isin(r["obj"],ids)&~P.feat_mask(r,P.SKIP_TEST)
    top=ext&P.feat_mask(r,("Support interface","Raft"))
    levels=np.unique(z[model])
    h=np.array([np.median(r["h"][model&(z==k)]) for k in levels])
    orig=levels[0]-h[0]
    fp={}
    rows=[]
    cad=B.Q.cad_parts(str(dst),3)
    for w in B.WINGS:
        mm=old[w]
        v,f=cad[w][0]
        Z,lo=B.height_map(v,f,zmax=6.)
        xy=mm["lo"]+np.argwhere(mm["first"])*B.RES
        pts=B.sample(*B.RULED[w])
        def course(uv):
            return np.searchsorted(levels-h/2-orig,B.zat(Z,lo,uv))
        ix=course(xy)
        ip=course(pts)
        covered=bed=sites=0
        worst=1.
        for i in np.unique(np.r_[ix,ip]):
            if i==len(levels): continue
            use=xy[ix==i]
            if i==0 and orig<1.e-5:
                bed+=len(use)
                sites+=(ip==i).sum()
                continue
            if i not in fp:
                zc=levels[i]
                valid=top&(z<zc-.0001)&(z>=zc-h[i]-P.sup_back(h[i])-1e-4)
                if strict: valid &= abs(zc-h[i]-z-.20)<=.020001
                fp[i]=P.capsule_union(r,valid)
                sh.prepare(fp[i])
            covered+=sh.contains_xy(fp[i],use[:,0],use[:,1]).sum()
            if np.any(ip==i) and not fp[i].is_empty:
                bite=.21-sh.distance(fp[i],sh.points(pts[ip==i]))
                sites+=(bite>=.03).sum()
                worst=min(worst,bite.min())
        rows.append(dict(wing=w,area=float(covered*B.RES**2),bed=float(bed*B.RES**2),sites=int(sites),
                         count=len(pts),worst=float(worst),datum=float(orig),classes=np.unique(ip).tolist()))
        print(rows[-1],flush=True)
    (out/"contact.json").write_text(json.dumps(rows,indent=1))
    return rows


def am13(out,src,dst,job,variant):
    """AM13: an ordinary .24 backing window alone is NOT the .20±.02 gate."""
    from collections import Counter
    B.MESHES=Path(json.loads((out/"air/slice_c31.json").read_text())["kit"])
    B.SRC=src
    B.DY=0.
    log=[]
    def gate(n,test,ctl,info):
        line=f'GATE AM13 {n} {"PASS" if test else "FAIL"} / {"CONTROL BROKEN" if ctl else "NEGATIVE CONTROL OK"}: {info}'
        print(line,flush=True)
        log.append(line)
        (out/"b8.txt").write_text("\n".join(log)+"\n")
    c=L.plate_costs(job)[3]
    cap=lambda d:d["seconds"]<=24600 and d["grams"]<=140 and d["changes"]<=125
    gate("cost",cap(c),cap(dict(c,seconds=24660)),f'{c}; +1 min, archive SHA {hashlib.sha256(job.read_bytes()).hexdigest()}')
    r=B._shift_y(P.load(job,3),2.5)
    ref=B._shift_y(P.load(out.parent/"air6/air/p3.gcode.3mf",3),2.5)
    z=np.round(r["ztop"],4)
    ids={v:k for k,v in r["names"].items() if v in B.WINGS}
    wing=np.isin(r["obj"],list(ids.values()))
    sup=P.feat_mask(r,P.SUPPORT_FEATS)
    model=wing&~P.feat_mask(r,P.SKIP_TEST)
    top=P.feat_mask(r,("Support interface","Raft"))&wing
    levels=np.unique(z[model])
    def gaps(shift):
        return sorted({round(h-shift-j,4) for k in levels for h in [k-np.median(r["h"][model&(z==k)])]
                        for j in np.unique(z[top]) if -.0001<=h-shift-j<.31})
    gap_ok=lambda xs:any(abs(x-.2)<=.020001 for x in xs)
    gate("interface",gap_ok(gaps(0)),gap_ok([0.]),f'possible support separations through .31: {gaps(0)}; fused 0')
    contacts=local_contact(out,src,dst,job,strict=True)
    B.MESHES=Path(json.loads((out/"air/slice_c31.json").read_text())["kit"])
    cad=B.Q.cad_parts(str(dst),3)
    data=json.loads((out/"air/slice_c31.json").read_text())["layout"]
    for entry,base in zip(contacts,(5811,5812)):
        w=entry["wing"]
        v,f=cad[w][0]
        Z,lo=B.height_map(v,f,zmax=12.)
        q=np.argwhere(np.isfinite(Z))
        xy=q*B.RES+lo
        t=data[w]
        xyz=np.c_[xy,Z[tuple(q.T)]]
        outer=abs(((xyz-np.array(t["offset"]))@np.array(t["rot"]))[:,1])>=66
        area=entry["area"]+entry["bed"]
        gate(w+" OVL",area>=base*.95,entry["bed"]>=base*.95,
             f'{area:.4f} vs {base*.95:.4f}; stripped {entry["bed"]:.4f}')
        gate(w+" SITE",entry["sites"]==entry["count"],False,f'{entry}; outer removed 0')
        mask=r["obj"]==ids[w]
        foot=P.capsule_union(r,sup&mask&(z==.2))
        sh.prepare(foot)
        cov=sh.contains_xy(foot,*xy[outer].T).mean()
        gate(w+" anchoring",cov>=.9,sh.contains_xy(sh.Polygon(),*xy[outer].T).mean()>=.9,
             f'outboard plan {outer.sum()*B.RES**2:.3f} coverage {cov:.6f}; support stripped')
        keep=sh.from_wkb((out/"air/work"/(w+".wkb")).read_bytes())
        allsup=P.capsule_union(r,sup&mask)
        leak=allsup.intersection(keep).area
        gate(w+" blocker",leak==0,allsup.union(keep).intersection(keep).area==0,f'{leak:.6f} mm² projected; filled {keep.area:.4f}')
    def moves(d,e):
        m=np.isin(d["obj"],[k for k,n in d["names"].items() if n==e])&~P.feat_mask(d,P.SUPPORT_FEATS)
        return Counter(zip(*[d[k][m] for k in ("x0","y0","x1","y1","ztop","E","tool")]))
    for i,e in r["names"].items():
        if not (e or "").startswith("Engine_"): continue
        em=(r["obj"]==i)&~P.feat_mask(r,P.SKIP_TEST)
        m0=np.unique(z[em])[:3]
        if variant=="b":
            old,new=moves(ref,e),moves(r,e)
            diff=sum((new-old).values())+sum((old-new).values())
            rim=P.capsule_union(r,(r["obj"]==i)&(z==.2))
            d=rim.distance(P.capsule_union(r,sup&(z==.2)))
            gate(e+" on bed",diff==0 and d>=1.,rim.distance(rim)>=1.,f'XOR {diff}, brim d {d:.4f}; stock added to rim')
        else:
            rim=P.capsule_union(r,em&(z==m0[0]))
            raft=P.capsule_union(r,sup&(r["obj"]==i)&(z<m0[0]))
            cover=raft.intersection(rim).area/rim.area
            loops=[len(P.capsule_union(r,em&(z==a)).interiors) if P.capsule_union(r,em&(z==a)).geom_type=="Polygon" else 0 for a in m0]
            gate(e+" raft",cover>=1-1e-9 and min(loops)>0,rim.intersection(sh.Polygon()).area==rim.area,
                 f'coverage at most {cover:.7f}, closed holes {loops}; raft removed')
    S=B.subset(r,model|sup)
    S["_wid"]=ids
    S["_tool"]=int(np.bincount(r["tool"][model]).argmax())
    ctl=P.anchor_controls()
    for a in levels[levels<=levels[0]+3.61]:
        v,_=B.verdict(S,a)
        gate(f'Z10 z{a:.4f}',v["n_long"]==v["n_floating"]==0,
             any(t["ok"]==bad for _,bad,t in ctl),
             f'long {v["n_long"]} floating {v["n_floating"]} tips {v["n_end_tip"]} worst {v["worst_run"]} free {v["worst_floating"]}; C07 anchors')
    assert not any("FAIL" in s or "BROKEN" in s for s in log)


def measure(out,src,dst,job):
    out=Path(out)
    log=[]
    def line(s):
        print(s,flush=True)
        log.append(s)
        (out/"b8.txt").write_text("\n".join(log)+"\n")
    def gate(n,test,ctl,info):
        line(f'GATE {n} {"PASS" if test else "FAIL"} / {"CONTROL BROKEN" if ctl else "NEGATIVE CONTROL OK"}: {info}')
    def cap(c):
        return c["seconds"]<=24600 and c["grams"]<=140 and c["changes"]<=125
    c=L.plate_costs(job)[3]
    gate("AM7 cost",cap(c),cap(dict(c,seconds=24660)),f"{c}; +1 min over cap, archive SHA {hashlib.sha256(job.read_bytes()).hexdigest()}")
    layout=json.loads((out/"air/slice_c31.json").read_text())
    B.MESHES=Path(layout["kit"])
    B.SRC=src
    B.PRJ=src
    B.DY=0.
    maps=B.maps()
    r=B._shift_y(P.load(str(job),3),2.50)
    extr=(r["E"]>0)&(r["feat"]>=0)&(np.hypot(r["x1"]-r["x0"],r["y1"]-r["y0"])>1.e-5)
    ids={v:k for k,v in r["names"].items() if v in B.WINGS}
    assert len(ids)==2
    sel=np.isin(r["obj"],list(ids.values()))
    model=extr&sel&~P.feat_mask(r,P.SKIP_TEST)
    support=P.feat_mask(r,P.SUPPORT_FEATS)&extr
    top=P.feat_mask(r,("Support interface","Raft"))&extr
    z=np.round(r["ztop"],4)
    levels=np.unique(z[model])
    line(f'wing model {levels[:20]}, support {np.unique(z[support])[:25]}, interface {np.unique(z[top])[:25]}')
    mort=B.mortise_footprints()
    courses=[]
    for w in B.WINGS:
        # Register the C31c contact swath to the first model course
        # across the broad, planar outboard panel, not the low stub.
        v,f=B.Q.cad_parts(str(dst),3)[w][0]
        Z,lo=B.height_map(v,f,zmax=6.)
        pts=B.sample(*B.RULED[w])
        height=B.zat(Z,lo,pts)
        mm=maps[w]
        xy=mm["lo"]+np.argwhere(mm["first"])*B.RES
        dz=np.median(B.zat(Z,lo,xy))
        zc=levels[np.argmin(abs(levels-levels[0]-dz))]
        courses.append(zc)
        h=np.median(r["h"][model&(z==zc)])
        backed=top&(z<zc-.0001)&(z>=zc-h-P.sup_back(h)-1e-4)
        line(f'{w} outer datum {dz:.5f}, sites z {height.min():.4f}..{height.max():.4f}, course {zc:.4f}, allowed top {np.unique(z[backed])}')
        fp=P.capsule_union(r,backed)
        if fp.is_empty:
            cov=sites=0
            reach=-99.
        else:
            sh.prepare(fp)
            cov=sh.contains_xy(fp,xy[:,0],xy[:,1]).sum()*B.RES**2
            bite=.21-sh.distance(fp,sh.points(pts))
            sites=(bite>=.03).sum()
            reach=bite.min()
        rot=np.array(layout["layout"][w]["rot"])
        shift=np.array(layout["layout"][w]["offset"])
        ya=((np.column_stack([xy,np.full(len(xy),dz)])-shift)@rot)[:,1]
        yp=((np.column_stack([pts,height])-shift)@rot)[:,1]
        ctlarea=(abs(ya)<66).sum()*B.RES**2
        ctlpts=(abs(yp)<66).sum()
        gate(w+" P3B-OVL",cov>=5811*.95,ctlarea>=5811*.95,
             f'projected interface {cov:.3f} / 5811; removed beyond |Y| 66 ≤{ctlarea:.3f}')
        gate(w+" P3B-SITE",sites==len(pts),ctlpts==len(pts),
             f'{sites}/{len(pts)} min bite {reach:.4f}; outer removed ≤{ctlpts}')
        for engine,poly in mort[w]:
            def inside(a):
                return not a.is_empty and a.distance(poly)<.35
            gate(engine+" key keep-out",not inside(fp),inside(fp.union(poly)) is False,
                 f'interface z {zc} d {fp.distance(poly):.4f}, injected seat footprint')
    assert len(set(courses))==1
    zi=levels.tolist().index(courses[0])
    S=B.subset(r,model|support)
    S["_wid"]=ids
    S["_tool"]=int(np.bincount(r["tool"][model]).argmax())
    for a in sorted(set([*levels[:zi+5]])):
        v,rr=B.verdict(S,a)
        line(f'Z10 {a:.4f} long {v["n_long"]} floating {v["n_floating"]} tips {v["n_end_tip"]} worst {v["worst_run"]} free {v["worst_floating"]}')
    assert not any("FAIL" in s or "BROKEN" in s for s in log)


if __name__=="__main__":
    out,ref=map(lambda a:Path(a).resolve(),sys.argv[1:3])
    if "--am13" in sys.argv:
        am13(out,ref/"p3base.3mf",out/"p3.3mf",out/"air/p3.gcode.3mf",sys.argv[-1])
    else:
        check=local_contact if "--local" in sys.argv else measure
        check(out,ref/"p3base.3mf",out/"p3.3mf",out/"air/p3.gcode.3mf")
