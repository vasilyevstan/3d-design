"""AM7: remeasure both tongues on the saved FB1 or the packed streams.
Run: c33bridge.py TRIAL OLD_PACK F1 F1PRIME_ARCHIVE [--packed=...]
The interior and outside AM6 drift tables are diagnostic, not acceptance.
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh

import c30g1g14 as bed
import c32tongue as T
from c33pack import FB1
from c33p3 import OLD, F1, LEVELS, CHAIN, B, L, P, capsules


HELD="7170fca3aec1ff68fae3e5fa4407327407409ca6f0eff7b3cbf71d79feb569af"
PRIME="3a3400dd38c78b5be4ff02f89714e8f16b3675fc533ce7e8471b16c86e8354d7"


def ends(r,idx):
    return np.stack([np.c_[r["x"+k][idx],r["y"+k][idx]] for k in "01"],1)


def scan(r,rows,below,pitch=.05):
    """Test ends by direct distance. Intersect each line against the union
    of the individually grown lower capsules (growth distributes over union).
    Merge intervals in arclength order, not by Euclidean endpoint separation.
    """
    ab=ends(r,rows)
    length=np.linalg.norm(ab[:,1]-ab[:,0],axis=1)
    limit=r["w"][rows]/2-.03
    legs=sh.linestrings(ab)
    base=capsules(r,below)
    tree=sh.STRtree(base)
    pts=sh.points(ab.reshape(-1,2))
    dist=np.full(len(pts),np.inf)
    if len(base):
        pair,ds=tree.query_nearest(pts,return_distance=True,all_matches=False)
        dist[pair[0]]=ds
    dist=dist.reshape(-1,2)
    good=dist<=limit[:,None]
    runs=[[] for i in rows]
    # The erosion is not rounded to a fixed .21 nozzle radius. The
    # secondary offset is inscribed, hence conservative between vertices.
    up,lo=tree.query(legs,predicate="dwithin",distance=np.maximum(limit,0))
    for start in range(0,len(up),8192):
        i,j=up[start:start+8192],lo[start:start+8192]
        use=limit[i]>=0
        i,j=i[use],j[use]
        clip=sh.intersection(legs[i],sh.buffer(base[j],limit[i],quad_segs=24))
        keep=~sh.is_empty(clip)
        i,clip=i[keep],clip[keep]
        left=sh.line_locate_point(legs[i],sh.get_point(clip,0))
        right=sh.line_locate_point(legs[i],sh.get_point(clip,-1))
        for k,x,y in zip(i,left,right):
            if np.isfinite(x+y):
                runs[k].append((min(x,y),max(x,y)))
    missing=[]
    for j,i in enumerate(rows):
        stop=0.
        gaps=[]
        for a,b in sorted(runs[j]):
            if a>stop+1e-8: gaps.append((stop,a))
            stop=max(stop,b)
        if stop<length[j]-1e-8: gaps.append((stop,length[j]))
        missing.append(gaps)
    # Z-b uses maximum hang sampled on free runs (≤ .05 mm pitch).
    # Also keep shorter fragments so crossing a G1 boundary cannot hide one.
    chunks=[]
    owner=[]
    for j,gaps in enumerate(missing):
        for a,b in gaps:
            samples=np.linspace(a,b,1+int(np.ceil((b-a)/pitch)))
            chunks.append(ab[j,0]+(ab[j,1]-ab[j,0])*(samples/length[j])[:,None])
            owner.append(np.full(len(samples),j))
    hang=np.zeros(len(rows))
    if chunks:
        pair,d=tree.query_nearest(sh.points(np.vstack(chunks)),return_distance=True,all_matches=False)
        np.maximum.at(hang,np.concatenate(owner)[pair[0]],d)
    for j,i in enumerate(rows):
        yield int(i),(float(length[j]),tuple(good[j]),missing[j],dist[j].tolist(),float(hang[j]))


def stats(r,meas,mask):
    free=stroke=span=tail=hang=full=0.
    bad=total=unbacked=floating=0
    prev=None
    at=where=None
    chain=[]
    def floaters():
        if not chain: return 0
        a,b=chain[0],chain[-1]
        closed=np.hypot(r["x1"][b]-r["x0"][a],r["y1"][b]-r["y0"][a])<=.01
        if closed:
            return int(all(sum(y-x for x,y in meas[q][2])>=meas[q][0]-1e-8 for q in chain))
        return int(not (meas[a][1][0] and meas[b][1][1]))
    for i in sorted(meas):
        if not mask[i]: continue
        length,ok,gaps,dist,height=meas[i]
        if prev is None or not P._continuous(r,prev,i) or np.hypot(
                r["x1"][prev]-r["x0"][i],r["y1"][prev]-r["y0"][i])>.01:
            floating+=floaters()
            tail=0.
            chain=[]
        chain.append(i)
        prev=i
        total+=1
        if not all(ok):
            bad+=1
            if at is None:
                at=(int(r["line"][i]),dist,float(r["w"][i]/2-.03))
        if not gaps:
            tail=0.
            continue
        unbacked+=1
        full=max(full,length)
        hang=max(hang,height)
        for a,b in gaps:
            free+=b-a
            stroke=max(stroke,b-a)
            reach=(tail if a<1e-8 else 0.)+b-a
            if reach>span:
                span,where=reach,int(r["line"][i])
            tail=reach if b>=length-1e-8 else 0.
    floating+=floaters()
    return dict(segments=total,partial=unbacked,bad_ends=bad,free_mm=free,
                max_span=span,straight=stroke,at=at,span_end=where,
                partial_g1=full,floating=floating,hang=hang)


def passes(d):
    # AM7 item 2: .03 bite failures remain visible, not a separate veto.
    return (d["segments"]>0 and d["hang"]<=1.667 and d["max_span"]<=5.0
            and d["straight"]<=5.0)


def tongue(r,layout):
    ab=ends(r,slice(None))
    points=np.concatenate([ab,np.repeat((r["ztop"]-r["h"]/2)[:,None,None],2,axis=1)],axis=2)
    air=(points-layout["offset"]-[0.,2.50,0.])@layout["rot"]
    return np.min(abs(air[:,:,1]),axis=1)<65.999


def stock_mask(r,record):
    ref=B._shift_y(r,2.50)
    ref["_wid"]={n:i for i,n in r["names"].items() if n in CHAIN}
    return np.logical_or.reduce(list(T.bars(ref,record).values()))


UNDER=(.92,1.16,1.40)


def masks(r,wing,layout,stock=None):
    own=r["obj"]==next(i for i,n in r["names"].items() if n==wing)
    if stock is None: stock=P.feat_mask(r,P.SUPPORT_FEATS)
    return own&~P.feat_mask(r,P.SKIP_TEST)&~stock,own&stock,tongue(r,layout)


def under(r,m,s,t,z):
    q=m&t&np.isclose(r["ztop"],z)
    prior=m&np.isclose(r["ztop"],z-.24)
    meas={}
    for h in np.unique(r["h"][q]):
        sel=np.flatnonzero(q&(r["h"]==h))
        prev=prior|(s&np.isclose(r["ztop"],z-h-.24))
        meas.update(scan(r,sel,prev,pitch=.001))
    return stats(r,meas,q)


def summary(d):
    return ("bad %d/%d, span %.6f straight %.6f hang %.6f floating %d"%
            tuple(d[k] for k in ("bad_ends","segments","max_span","straight","hang","floating")))


def release(levels,low,sections):
    """One deposited polygon per course, free throughout downward withdrawal.
    Record the tower's own overhang area without requiring exact nesting.
    """
    result={}
    good=set(levels)==set(LEVELS)
    prev=None
    for top,g in sorted(levels.items()):
        pull=g.distance(low[top])
        outside=0. if prev is None else (g-prev).area
        n=len(sh.get_parts(g))
        gaps=[h-d-top for (h,d),material in sections.items() if h>=top-1e-6 and g.intersects(material)]
        air=min(gaps,default=None)
        clash=sum((g&material).area for (h,d),material in sections.items() if h-d<top-1e-6)
        result[str(top)]=dict(parts=n,pull=pull,air=air,clash=clash,outside=outside,area=g.area)
        good &= (g.geom_type=="Polygon" and not g.is_empty and pull>=.17 and
                 clash==0 and (air is None or air>=.24-1e-6))
        prev=g
    return good,result


def geometry(r,m,s):
    z=r["ztop"]
    caps=lambda mask:sh.union_all(capsules(r,mask))
    groups={float(h):caps(s&(z==h)) for h in np.unique(z[s])}
    limits={h:caps(m&(z<=h+.24+1e-6)) for h in set(groups)|set(LEVELS)}
    sections={(float(h),float(d)):caps(m&(z==h)&(r["h"]==d))
              for h in np.unique(z[m&(z<=1.4)]) for d in np.unique(r["h"][m&(z==h)])}
    return groups,limits,sections


def release_controls(levels,low,sections,prime,wing,layout):
    m,s,_=masks(prime,wing,layout)
    bad_enforcer,first=release(*geometry(prime,m,s))
    # Move only the S92 edge. Preserve all the other release criteria so
    # the control actually exercises the pull test.
    top=levels[.92]
    wide=top.buffer(top.distance(low[.92])-.15,quad_segs=48)
    bad_pull,small=release({**levels,.92:wide},low,sections)
    fault=small["0.92"]
    assert abs(fault["pull"]-.15)<.0001 and fault["parts"]==1
    assert fault["clash"]==0 and fault["air"]>=.24-1e-6
    assert first["0.2"]["air"]==0 and first["0.68"]["pull"]<.17
    return bad_enforcer or bad_pull,{"F1prime":first,"synthetic":fault}


def comparison(d,b):
    return d["bad_ends"]<=b["bad_ends"] and all(d[k]<=b[k]+.05 for k in ("max_span","straight","hang"))


def regress(r,m,s,t):
    """Every feature and every post-bed layer, including outside the blade."""
    result={"inner":{},"outside":{}}
    levels=np.unique(r["ztop"][m])
    assert levels[0]==.20
    for z in levels[1:]:
        q=m&(r["ztop"]==z)
        if z<1.64: q=q&~t
        measured={}
        for h in np.unique(r["h"][q]):
            rows=np.flatnonzero(q&(r["h"]==h))
            prev=(m&np.isclose(r["ztop"],z-.24))|(s&np.isclose(r["ztop"],z-h-.24))
            measured.update(scan(r,rows,prev))
        for label,scope in (("inner",t),("outside",~t)):
            for f in np.unique(r["feat"][q&scope]):
                sel=q&scope&(r["feat"]==f)
                result[label][f"{z:.2f} {r['feats'][f]}"]=stats(r,measured,sel)
    return result


def differences(measured,reference):
    empty=dict(bad_ends=0,max_span=0.,straight=0.,hang=0.)
    return {k:(reference.get(k,empty),val) for k,val in measured.items()
            if not comparison(val,reference.get(k,empty))}


def verify(out,old,f1,prime,packed=None):
    record=json.loads((out/"air/slice_c31.json").read_text())
    job=packed or out/"air/p3.gcode.3mf"
    cost=L.plate_costs(job)[3]
    assert cost["sha256"]==record["slices"]["3"]["sha256"]==FB1
    assert hashlib.sha256(old.read_bytes()).hexdigest()==HELD
    costs=L.plate_costs(old)
    assert costs[3]["sha256"]==OLD
    base=P.load(old,3)
    r=P.load(job,3)
    trial=record["p3_recipe"]["recipe"]
    assert trial=="FB1"
    assert L.plate_costs(f1/"air/p3.gcode.3mf")[3]["sha256"]==F1==record["p3_recipe"]["tower_stream"]
    first=P.load(f1/"air/p3.gcode.3mf",3)
    assert L.plate_costs(prime)[3]["sha256"]==PRIME
    candidate=P.load(prime,3)
    report=dict(sha=FB1,trial=trial,rows={},gates=[],negatives=[HELD,OLD,F1,PRIME])
    def gate(label,ok,negative,detail):
        msg=f'GATE AM7 {label} {"PASS" if ok else "FAIL"} / {"NEGATIVE CONTROL OK" if not negative else "CONTROL BROKEN"}: {detail}'
        report["gates"].append(msg)
        print(msg,flush=True)
    def budget(c):
        return c["seconds"]<=17909 and c["grams"]<=99.14 and c["changes"]<=105 and c["changes"]+1<=104
    gate("cost",budget(cost),any(budget(dict(cost,**{k:x})) for k,x in
        (("seconds",17910),("grams",99.15),("changes",106))),cost)
    costs[3]=cost
    if packed:
        from c31pack import read_plates
        original=read_plates(old)
        selected=read_plates(packed)
        def frozen(plates):
            return (set(plates)==set(original)==set(range(1,8)) and
                    all(plates[k]["bytes"]==original[k]["bytes"] for k in original if k!=3) and
                    hashlib.sha256(plates[3]["bytes"]).hexdigest()==FB1)
        bad=dict(selected)
        for i in selected:
            b=selected[i]["bytes"]
            bad[i]={"bytes":b[:-1]+bytes([b[-1]^1])}
        gate("frozen",frozen(selected),frozen(original) or any(frozen({**selected,k:v}) for k,v in bad.items()),
             "six unchanged vs 7170fca3; P3 "+FB1+"; old pack and one-byte edit on each plate")
        costs=L.plate_costs(packed)
    kit=[costs[i] for i in range(1,6)]
    totals=[sum(c[k] for c in kit) for k in ("seconds","grams","changes")]
    totals[-1]+=sum(c["changes"]>0 for c in kit)
    limits=(43*3600+1800,930,1050)
    fits=lambda v:all(x<=y for x,y in zip(v,limits))
    gate("kit",fits(totals),any(fits(totals[:i]+[cap+1]+totals[i+1:]) for i,cap in enumerate(limits)),totals)
    cap=bed.caps(r)
    margin=bed.g1_plate(cap)
    gate("rim",margin["ok"],bed.g1_plate(cap,[(10.,4.,11.,4.,.2,.21)])["ok"],margin)
    stock=P.feat_mask(r,P.SUPPORT_FEATS)|stock_mask(r,record)
    reg=B.wing_set(B._shift_y(B.subset(r,~stock),2.50))
    for wing in CHAIN:
        layout=record["layout"][wing]
        m,s,t=masks(r,wing,layout,stock)
        rows=report["rows"][wing]={}
        g=geometry(r,m,s)
        good,rows["release"]=release(*g)
        broken,faults=release_controls(*g,candidate,wing,layout)
        rows["release_controls"]=faults
        levels=rows["release"].values()
        gate(wing+" G-RELEASE",good and set(r["tool"][s])=={2},broken,
             f'pull {min(v["pull"] for v in levels):.6f}, air {min(v["air"] for v in levels):.3f}, '
             f'clash {sum(v["clash"] for v in levels)}, parts {[v["parts"] for v in levels]}; '
             f'F1prime air {faults["F1prime"]["0.2"]["air"]}, S68 pull {faults["F1prime"]["0.68"]["pull"]:.6f}, '
             f'synthetic pull {faults["synthetic"]["pull"]:.6f}')
        fit=T.fit(reg,wing,record["layout"],Path(record["kit"]),UNDER,24)
        gate(wing+" droop .92 + 1.16 + 1.40",max(fit[:2])<5e-7,fit[-1]<5e-7,fit)
        controls={"7170fca3":under(base,*masks(base,wing,layout),1.16),
                  "F1":under(first,*masks(first,wing,layout),1.16)}
        rows["controls"]=controls
        rows["tongue"]={str(z):under(r,m,s,t,z) for z in UNDER}
        for z,d in rows["tongue"].items(): print(wing,z,summary(d),flush=True)
        courses=rows["tongue"].values()
        gate(wing+" C04b",all(map(passes,courses)),any(map(passes,controls.values())),
             f'max span {max(d["max_span"] for d in courses):.6f}, straight {max(d["straight"] for d in courses):.6f}, '
             f'hang {max(d["hang"] for d in courses):.6f}; '
             +"; ".join(f"{k}: {summary(v)}" for k,v in controls.items()))
    (out/"am7.json").write_text(json.dumps(report,indent=1,default=float))
    assert all(" PASS / NEGATIVE CONTROL OK" in g for g in report["gates"])


if __name__=="__main__":
    verify(*(Path(a.removeprefix("--packed=")).resolve() for a in sys.argv[1:]))
