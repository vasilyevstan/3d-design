#!/usr/bin/env python3
"""Independent N9 final validation; packed inputs read-only; only output JSON is written."""
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box
from pnoz_probe import parse, intervals
import l2_probe as ll

EXIT=282.45
XE=281.40
W0,W1,E1=281.45,282.24,282.40
MIN_W=.40
MINGAP=.10
MAXDRIFT=.020


def sha(b):
    return hashlib.sha256(b).hexdigest()


def profile(z,ri=.80,ro=1.30):
    return tuple(math.sqrt(max(r*r-(z-33)**2,0)) for r in (ri,ro))


def geom_one(r,w=None):
    return sh.buffer(LineString(r["path"]),(r["width"] if w is None else w)/2,quad_segs=48)


def stock(rows):
    return sh.union_all([geom_one(r) for r in rows if not r["aux"]])


def sided(x0,x1,yi,yo,s):
    return box(x0,yi,x1,yo) if s==1 else box(x0,-yo,x1,-yi)


def wmin(g,z,s,x0=W0,x1=W1):
    yi,yo=profile(z)
    # Exact for the polygonal capsules: every slice length is affine between
    # sorted vertices of the final union clipped by this measurement window.
    # "Across the CAD wall" uses the formerly ruled outer allowance of +.30;
    # report a strict CAD-only rereading too.
    def judge(y):
        clip=sided(x0,x1,yi,y,s)
        p=sh.intersection(g,clip)
        if p.is_empty: return [0.,x0]
        xx=np.unique(np.r_[x0,x1,sh.get_coordinates(p)[:,0]])
        y0,y1=(yi,y) if s>0 else (-y,-yi)
        # Include open interval midpoints: test where a disconnected vertical
        # edge terminates at the sample X, not just its filled endpoint.
        xx=np.unique(np.clip(np.r_[xx,xx-1e-8,xx+1e-8,(xx[1:]+xx[:-1])*.5],x0,x1))
        lines=sh.linestrings(np.stack([np.c_[xx,np.full(len(xx),y0)],np.c_[xx,np.full(len(xx),y1)]],axis=1))
        lengths=sh.length(sh.intersection(lines,p))
        i=int(np.argmin(lengths))
        return [float(lengths[i]),float(xx[i])]
    return judge(yo+.3),judge(yo)


def reach(g,z,s,exit_x=EXIT):
    yi,yo=profile(z)
    p=sh.intersection(g,sided(XE,exit_x+.30,yi,yo,s))
    return None if p.is_empty else float(p.bounds[2])


def shell(z,a=XE,b=EXIT):
    yi,yo=profile(z)
    return box(a,-yo,b,yo) if yi==0 else sh.union(sided(a,b,yi,yo,1),sided(a,b,yi,yo,-1))


def gap_parts(g,z,below,above,a=XE,b=EXIT,domain=None,exit_x=EXIT,report_above=MINGAP):
    yi,yo=profile(z); D=sh.difference(shell(z,a,b) if domain is None else domain,g); ret=[]
    for p in sh.get_parts(D):
        if p.area<=1e-10: continue
        circ=sh.maximum_inscribed_circle(p,tolerance=.00005)
        diam=2*circ.length
        if diam<=report_above+1e-8: continue
        x0,y0,x1,y1=p.bounds
        skin=yo-max(abs(y0),abs(y1))
        bore=min(abs(y0),abs(y1))-yi if yi>0 and y0*y1>=0 else (None if yi==0 else 0.)
        edge=exit_x-x1
        core=sh.buffer(p,-.025,quad_segs=24)
        unc=[sh.difference(core,other).area for other in (above,below)]
        # Same eroded XY footprint can continue into a neighbour only via one
        # of those uncovered polygons. Also report full-area spills to expose
        # the limit of "single layer" when core erodes an escape route away.
        max_neighbour=[]
        full_uncovered=[]
        for other in (above,below):
            full_uncovered.append(sh.difference(p,other).area)
            spill=sh.difference(core,other)
            max_neighbour.append(max((2*sh.maximum_inscribed_circle(q,tolerance=.00006).length
                                      for q in sh.get_parts(spill) if q.area>1e-10),default=0.))
        close=(min(skin,edge,bore if bore is not None else float("inf"))>=.05-1e-8)
        enclosure=bool(close and max(unc)<=.01+1e-10 and max(max_neighbour)<=MINGAP+1e-8 and not core.is_empty)
        ret.append(dict(geom=p,diam=diam,area=p.area,bounds=p.bounds,core_area=core.area,clearances=dict(skin=skin,bore=bore,exit=edge),
                        above_below_uncovered=unc,above_below_full_uncovered=full_uncovered,
                        above_below_uncovered_diameter=max_neighbour,local_enclosure=enclosure))
    return sorted(ret,key=lambda q:-q["diam"])


def nozzle(args):
    rows,layers,h,reg=parse(args.kit,args.registration)
    assert h.startswith("c4ae8e63")
    gs={j:stock(rows.get(j,[])) for j in layers}
    tube=[(j,zt-hh/2) for j,(zt,hh) in layers.items() if abs(zt-hh/2-33)<=1.09]
    assert len(tube)==18
    sides=[-1,1]
    W=[]; E=[]; G=[]; maxopen_clipped=0.
    gc=[]
    for j,z in tube:
        g=gs[j]
        temp=sh.difference(shell(z,W0,E1),g)
        maxopen_clipped=max(maxopen_clipped,max((d for d in
            (2*sh.maximum_inscribed_circle(q,tolerance=.00005).length for q in sh.get_parts(temp) if q.area>1e-10)
            if d<.5),default=0.))
        for s in sides:
            normal,strict=wmin(g,z,s)
            W.append(dict(z=z,side=s,min=normal,strict=strict))
            E.append(dict(z=z,side=s,reach=reach(g,z,s)))
        for q in gap_parts(g,z,gs[j-1],gs[j+1]):
            p=q.pop("geom")
            # Chase any component which touches the artificial tube start.
            # A conservative extension uses the smaller tube chord forward;
            # the underlying dome profile only gets wider ahead of XE.
            extended=[n for n in gap_parts(g,z,gs[j-1],gs[j+1],a=280.70)
                      if sh.intersection(n["geom"],p).area>1e-6]
            q["extended"]=[]
            for n in extended:
                n.pop("geom"); q["extended"].append(n)
            q["adjacent_candidates"]=[]
            for side,m in (("above",j+1),("below",j-1)):
                zz=layers[m][0]-layers[m][1]/2
                for npoly in sh.get_parts(sh.difference(shell(zz,280.70),gs[m])):
                    overlap=sh.intersection(npoly,p).area
                    if overlap<=1e-9: continue
                    q["adjacent_candidates"].append(dict(side=side,z=zz,xy_overlap=overlap,
                        core_overlap=sh.intersection(npoly,sh.buffer(p,-.025)).area,
                        diam=2*sh.maximum_inscribed_circle(npoly,tolerance=.00005).length))
            G.append(dict(z=z,**q))
    j,z=next((j,z) for j,z in tube if abs(z-33.04)<.001)
    wt=box(281.85,-3,282.05,3)
    # Only the two actual axial wall paths through the target strip narrow.
    affected=[r for r in rows[j] if not r["aux"] and geom_one(r).intersection(wt).area>1e-7]
    mw=sh.union(sh.difference(gs[j],wt),sh.intersection(stock([dict(r,width=.30) for r in affected]),wt))
    wc=[wmin(mw,z,s)[0] for s in sides]
    ec=[reach(sh.intersection(gs[j],box(279,-3,282.30,3)),z,s) for s in sides]
    # E stress fixture: preserve disconnected 0.02 x 0.02 dots at the reach
    # witness after clipping that layer back to X 282.30.
    tiny=sh.union_all([box(282.405,-1.06,282.425,-1.04),box(282.405,1.04,282.425,1.06)])
    ef=sh.union(sh.intersection(gs[j],box(279,-3,282.30,3)),tiny)
    ef_r=[reach(ef,z,s) for s in sides]
    removed_side=sh.intersection(gs[j],box(279,-3,283.5,0))
    empty_r=[reach(removed_side,z,s) for s in sides]
    # Exact effect of the builder's NaN-ignoring "if ax < worst[0]".
    legacy_min=min([e["reach"] for e in E if e["z"]!=z]+[x for x in empty_r if x is not None])
    jg,zg=next((j,z) for j,z in tube if abs(z-31.96)<.001)
    gp=sh.difference(gs[jg],box(281.60,0,281.90,3))
    for q in gap_parts(gp,zg,gs[jg-1],gs[jg+1]):
        q.pop("geom"); gc.append(q)
    okW=min(w["min"][0] for w in W)>=MIN_W-1e-9
    okE=all(e["reach"] is not None and e["reach"]>=E1-1e-9 for e in E)
    # Condition iv is independent of cover area: reject an overlapping
    # above-budget wall void in the adjacent slab within the eroded core.
    for q in G:
        q["single_layer"]=not any(n["diam"]>.10+1e-8 and n["core_overlap"]>1e-7 for n in q["adjacent_candidates"])
    okG=all(q["local_enclosure"] and q["single_layer"] and all(n["local_enclosure"] for n in q["extended"]) for q in G)
    return dict(p1_sha=h,reg=reg,W=dict(pass_gate=okW,layers=W,control=wc,control_fails=min(w[0] for w in wc)<.40),
        E=dict(pass_gate=okE,layers=E,control=ec,control_fails=all(x<E1 for x in ec),false_pass_isolated_tip=ef_r,fixture_dot_area=.0008,
               empty_side_reach=empty_r,empty_side_legacy_min=legacy_min,empty_side_legacy_pass=legacy_min>=E1),
        G=dict(pass_gate=okG,voids=G,control=gc,control_fails=any(not q["local_enclosure"] for q in gc),clipped_max_excluding_lower_cavity=maxopen_clipped))


def to_seconds(t):
    return sum(int(a)*{"s":1,"m":60,"h":3600,"d":86400}[b] for a,b in re.findall(r"(\d+)([dhms])",t))


def plate_xml(z,name="slice_info.config",key="index"):
    data=z.read(f"Metadata/{name}")
    out={}
    for raw in re.findall(rb"<plate(?:\s[^>]*)?>.*?</plate>",data,re.S):
        p=ET.fromstring(raw); n=int(p.find(f"metadata[@key='{key}']").attrib["value"])
        out[n]=(raw,p)
    return out


def cost_bytes(args):
    checks={}; plates=[]; slots=set(); total=Decimal(0); sec=0
    with zipfile.ZipFile(args.kit) as p,zipfile.ZipFile(args.baseline) as b,zipfile.ZipFile(args.registration) as r:
        px,bx,rx=map(plate_xml,(p,b,r))
        mp,mb=(plate_xml(u,"model_settings.config","plater_id") for u in (p,b))
        ps,bs,rs=(json.loads(u.read("Metadata/filament_sequence.json")) for u in (p,b,r))
        project_equal=p.read("Metadata/project_settings.config")==b.read("Metadata/project_settings.config")
        for n in range(1,8):
            src=b if n!=1 else r
            nm=f"Metadata/plate_{n}.gcode"; dat=p.read(nm)
            raw,record=px[n]
            fil={int(x.attrib["id"]):x.attrib["color"] for x in record.findall("filament")}
            checks[n]=dict(gcode=dat==src.read(nm),gcode_sha=sha(dat),md5_match=p.read(nm+".md5").decode().strip().lower()==hashlib.md5(dat).hexdigest(),
                baseline_md5_equal=(p.read(nm+".md5")==src.read(nm+".md5")) if n!=1 else None,
                byte_flip_fails=(dat[:-1]+bytes([dat[-1]^1])!=src.read(nm)),
                json_equal=(p.read(f"Metadata/plate_{n}.json")==b.read(f"Metadata/plate_{n}.json")) if n!=1 else None,
                xml_plate_equal=(raw==bx[n][0]) if n!=1 else None,
                filament_sequence_equal=ps[f"plate_{n}"]==(bs if n!=1 else rs)[f"plate_{n}"],
                model_settings_xml_byte_equal=mp[n][0]==mb[n][0] if n!=1 else None,
                model_settings_only_name_changed=(re.sub(rb'<metadata key="plater_name" value="[^"]*"/>',b'',mp[n][0])==
                    re.sub(rb'<metadata key="plater_name" value="[^"]*"/>',b'',mb[n][0])) if n!=1 else None,
                inherited_pngs_equal=all(p.read(f"Metadata/{path}")==b.read(f"Metadata/{path}") for path in
                    (f"plate_{n}.png",f"plate_{n}_small.png",f"plate_no_light_{n}.png",f"pick_{n}.png",f"top_{n}.png")) if n!=1 else None)
            text=dat[:4000].decode(errors="ignore")
            t=to_seconds(re.search(r"total estimated time: ([^;\n]+)",text)[1])
            grams=sum(map(Decimal,re.search(r"total filament weight \[g\] : ([\d.,]+)",text)[1].split(",")))
            seq=[int(x) for x in re.findall(rb"(?m)^T([0-3])[ \t]*\r?$",dat)]
            startup=[int(x) for x in re.findall(rb"(?m)^[ \t]+T([0-3])[ \t]*\r?$",dat[:dat.index(b"; Z_HEIGHT:")])]
            countdown=[int(x) for x in re.findall(rb"(?m)^M73 E(\d+)\b",dat)]
            ch=sum(c!=d for c,d in zip(seq,seq[1:]))
            slots.update(fil); slots.update(i+1 for i in seq); sec+=t; total+=grams
            plates.append(dict(plate=n,seconds=t,grams=str(grams),changes=ch,tools_seen=sorted(set(seq)),map=fil,
                startup_tools=startup,first_counted_tool=seq[0] if seq else None,
                firmware_countdown_max=max(countdown,default=None),
                changes_with_startup=ch+int(bool(seq and startup and startup[-1]!=seq[0]))))
        b1={int(x.attrib["id"]):x.attrib["color"] for x in bx[1][1].findall("filament")}
        r1={int(x.attrib["id"]):x.attrib["color"] for x in rx[1][1].findall("filament")}
        same_map=(b1==plates[0]["map"]==r1)
    ok=all(d["gcode"] for d in checks.values()) and all(d["md5_match"] and d["baseline_md5_equal"] and
                  d["json_equal"] and d["xml_plate_equal"] for n,d in checks.items() if n!=1) and same_map
    metadata_ok=ok and project_equal and all(d["filament_sequence_equal"] and
        (n==1 or (d["model_settings_xml_byte_equal"] and d["inherited_pngs_equal"])) for n,d in checks.items())
    def policy(time,weight,ss,change): return time<=36*3600 and weight<=450 and len(ss)<=4 and change<=295
    return dict(kit_sha=sha(args.kit.read_bytes()),K_BYTES=ok,K_BYTES_with_all_plate_metadata=metadata_ok,
        project_settings_equal=project_equal,checks=checks,P1_map_same=same_map,plates=plates,seconds=sec,
        grams=str(total),slots=sorted(slots),cost_pass=policy(sec,total,slots,plates[0]["changes"]),
        changes_control_fails=not policy(sec,total,slots,296),grams_control_fails=not policy(sec,Decimal("450.01"),slots,plates[0]["changes"]))


def run_intervals(gs,ls,o,v,tmax):
    ans=[]
    v=np.asarray(v); o=np.asarray(o); vz=v[2]; vv=v[:2]@v[:2]
    for j,g in gs.items():
        if g.is_empty: continue
        top,h=ls[j]
        if abs(vz)<1e-12:
            if not top-h+1e-9<o[2]<=top+1e-9: continue
            a,b=0.,tmax
        else:
            a,b=sorted(((top-h-o[2])/vz,(top-o[2])/vz))
            a=max(a,0.); b=min(b,tmax)
            if b-a<=1e-10: continue
        if vv<1e-12:
            if sh.covers(g,Point(o[:2])): ans.append((a,b))
        else:
            line=LineString(o[:2]+np.array([a,b])[:,None]*v[:2])
            if not sh.intersects(g,line): continue
            for q in sh.get_parts(sh.intersection(g,line)):
                if q.geom_type!="LineString" or q.length<1e-10: continue
                ts=(sh.get_coordinates(q)-o[:2])@v[:2]/vv
                ans.append((float(ts.min()),float(ts.max())))
    merged=[]
    for a,b in sorted(ans):
        if merged and a<=merged[-1][1]+1e-7: merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
        else: merged.append((a,b))
    return merged


def fast_gear_foot(site,ls,ha,hb,p4,xc,cy,land):
    maps,d,lp,sha0=p4
    meta,lay,gj=maps[site]
    m=np.asarray(meta["print_M"]); R=m[:3,:3]
    shift=np.r_[gj["recentre"],0.]
    off=m[:3,3]+lay["offset"]-R@shift
    xy=np.array([(xc+x,cy+y) for x in np.arange(-2.2,2.201,.025) for y in np.arange(-2.2,2.201,.025)])
    cx=ll.SITES[site][0]
    xy=xy[(np.linalg.norm(xy-[cx,cy],axis=1)>=.6)&(np.linalg.norm(xy-[cx,cy],axis=1)<=2.2)]
    zp=land+.42; o=np.c_[xy,np.full(len(xy),zp)]@R.T+off; v=-R[:,2]
    sel=np.flatnonzero((lp[:,0]>=np.min(o[:,2])+v[2]*1.09)&(lp[:,0]-lp[:,1]<=np.max(o[:,2])))
    male={j:ll.geom(d.get((site,j,0),[])) for j in sel}
    for g in male.values(): sh.prepare(g)
    zh=np.array([zp-ll.ray(male,lp,p,v,1.09) for p in o])
    mask=np.isfinite(zh)&(zh<zp-.002)&(zh>land-.66)
    def foot(gs):
        z=np.full(len(xy),np.nan)
        for j,g in gs.items():
            low=ls[j,0]-ls[j,1]
            if land-.55<=low<=land+.47:
                sel=np.isnan(z)&sh.contains_xy(g,*xy.T)
                z[sel]=low
        return z
    a,b=foot(ha),foot(hb)
    fa,fb=mask&np.isfinite(a),mask&np.isfinite(b)
    gap=np.c_[a,b]-zh[:,None]-gj["seat"]["dz"]
    ref=float(gap[fa,0].min())
    new=[dict(xy=xy[i].tolist(),host_z=float(b[i]),male_z=float(zh[i]+gj["seat"]["dz"]),
              distance=float(gap[i,1]),difference=float(gap[i,1]-ref)) for i in np.flatnonzero(fb&~fa)]
    lost=[dict(xy=xy[i].tolist(),host_z=float(a[i]),distance=float(gap[i,0])) for i in np.flatnonzero(fa&~fb)]
    indices=[np.flatnonzero(fa),np.flatnonzero(fb)]
    stops=[]
    for col,ind in enumerate(indices):
        t=np.sort(gap[ind,col]+gj["seat"]["dz"])
        stops.append([float(t[0]),float(t[int(math.ceil(.02/.025**2))-1])])
    return dict(paired=int((fa&fb).sum()),ref_min=ref,only_new=new,only_lost=lost,stops=stops,
                passes=all(r["difference"]>=-MAXDRIFT-1e-9 for r in new)) 


def directional(records):
    ret={}
    keys=set(tuple(r["dir"]) for r in records)
    for k in sorted(keys):
        r=[x for x in records if tuple(x["dir"])==k]
        common=[x for x in r if x["n7"] is not None and x["candidate"] is not None]
        na=[x for x in r if x["n7"] is not None]
        new=[x for x in r if x["n7"] is None and x["candidate"] is not None]
        lost=[x for x in r if x["n7"] is not None and x["candidate"] is None]
        dist=lambda x,key: x[key]-(x.get("male") or 0.)
        base=min((dist(x,"n7") for x in na),default=None)
        both=[min((x[key] for x in common),default=None) for key in ("n7","candidate")]
        nd=[dict(**x,gap=dist(x,"candidate"),difference=dist(x,"candidate")-base if base is not None else None) for x in new]
        ret[str(k)]=dict(total=len(r),paired=len(common),new=nd,lost=lost,
                        N7_ref=base,no_stock_on_both=len(r)-len(common)-len(new)-len(lost),
                        with_male=sum(x.get("male") is not None for x in r),paired_host_min=both,
                        passes=all(x["difference"] is not None and x["difference"]>=-MAXDRIFT-1e-9 for x in nd))
    return ret


def fit(args):
    A,ls,na,_=ll.read(args.baseline); B,lt,nb,_=ll.read(args.kit)
    assert np.array_equal(ls,lt)
    p4=ll.p4stock(args.baseline,args.u11b)
    maps,D,lp,_=p4
    out={}; ctl_candidates=[]; nlg_rec=[]; gear_records={}
    for site,(cx,cy,land,depth,xc) in ll.SITES.items():
        ii=np.flatnonzero((ls[:,0]>=land-.55)&(ls[:,0]-ls[:,1]<=land+depth+.48))
        ha,hb=[{j:ll.solid(d,site,j) for j in ii} for d in (A,B)]
        for g in [*ha.values(),*hb.values()]: sh.prepare(g)
        meta,lay,gj=maps[site]; wx,wy=gj["tenon"]
        m=np.asarray(meta["print_M"]); R=m[:3,:3]
        off=m[:3,3]+lay["offset"]-R@np.r_[gj["recentre"],gj["seat"]["dz"]]
        pm={j:ll.geom(D.get((site,j,0),[])) for j in range(len(lp)) if D.get((site,j,0))}
        for g in pm.values(): sh.prepare(g)
        records=[]
        for j in ii:
            top,h=ls[j]; z=top-h/2
            if not land+.28<=z<=land+depth-.22: continue
            for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                w=(wy if dx else wx)/2-.2; v=np.array([dx,dy,0.])
                for q in np.linspace(-w,w,15):
                    o=np.array([xc-q*dy,cy+q*dx,z])
                    a,b=[ll.lookup_wall(g[j],z,o[:2],v[:2]) for g in (ha,hb)]
                    origin=R@o+off; mv=R@v
                    z1=(origin+mv*3)[2]; lo,hi=sorted((origin[2],z1))
                    js=np.flatnonzero((lp[:,0]>=lo)&(lp[:,0]-lp[:,1]<=hi))
                    hits=run_intervals({k:pm[k] for k in js if k in pm},lp,origin,mv,3.)
                    male=next((bb for aa,bb in hits if aa<.03),None)
                    rec=dict(layer=int(j),origin=o.tolist(),dir=[dx,dy],n7=float(a) if np.isfinite(a) else None,
                        candidate=float(b) if np.isfinite(b) else None,male=male)
                    records.append(rec)
                    if not np.isfinite(a) and male is not None: ctl_candidates.append((site,rec,ha[j]))
        if site=="NLG": nlg_rec=records
        gear_records[site]=records
        out[site]=dict(wall=directional(records),shoulder=fast_gear_foot(site,ls,ha,hb,p4,xc,cy,land))
    # Peg wall IDs are exactly the frozen N7 set; any candidate-only report
    # must not silently compare host axes instead of the male surface.
    stand=json.loads(args.stand.read_text()); M=np.linalg.inv(stand["D15"])
    zl,zh=stand["shoulder_z_head"],stand["roof_z_head"]; K=1.45460; x0=95.5*K
    expected=set(json.loads(args.pegids.read_text())["ids"])
    offsets=([(0,y*K,s,0) for y in (-.7,.3,.7) for s in (-1,1)]+
             [(x*K,0,0,s) for x in (-1.9,-1.,.5,1.9) for s in (-1,1)]+[(1.9*K,-.6*K,2**-.5,-2**-.5)])
    ii=np.flatnonzero((ls[:,0]>3.3)&(ls[:,0]-ls[:,1]<17.25))
    G=[{j:ll.solid(d,"peg",j) for j in ii} for d in (A,B)]
    for w in G:
        for g in w.values(): sh.prepare(g)
    ir=-1; recp=[]; complete_n7=0; complete_candidate=0; outside=[]
    for z in np.arange(zl+1.05,zh-.72+1e-6,.12):
        for x,y,dx,dy in offsets:
            ir+=1
            o=(M@[x+x0,y,z,1.])[:3]; v=M[:3,:3]@[dx,dy,0.]
            a,b=[ll.ray(g,ls,o,v,7*K) for g in G]
            complete_n7+=int(np.isfinite(a)); complete_candidate+=int(np.isfinite(b))
            r=dict(id=ir,dir=[dx,dy],origin=o.tolist(),n7=float(a) if np.isfinite(a) else None,
                   candidate=float(b) if np.isfinite(b) else None)
            if ir in expected: recp.append(r)
            elif bool(np.isfinite(a))!=bool(np.isfinite(b)): outside.append(r)
    out["peg"]=dict(wall=directional(recp),expected=len(expected),host_finite_all=[complete_n7,complete_candidate],
                    differing_outside_expected=outside)
    mandatory_missing=[r for r in nlg_rec if r["dir"]==[1,0] and r["n7"] is None]
    ctl=dict(exact_control_testable=bool(mandatory_missing),
        NLG_Xplus_available=len(mandatory_missing),
        NLG_Xplus_paired=sum(r["dir"]==[1,0] and r["n7"] is not None and r["candidate"] is not None for r in nlg_rec))
    plus=[r for r in nlg_rec if r["dir"]==[1,0] and r["n7"] is not None]
    changed=max(plus,key=lambda r:r["n7"])
    ctl["builder_substituted_witness"]=dict(**changed,
        min_host_read=min(r["n7"] for r in plus),actual_base_state="paired, not missing")
    def mutate(site,r,g,nearest):
        o=np.array(r["origin"]); v=np.r_[r["dir"],0.]
        # A local 0.42 mm path with its near face at the frozen target.
        center=o[:2]+v[:2]*(nearest+.21)
        tangent=np.array([-v[1],v[0]])
        patch=sh.buffer(LineString([center-.035*tangent,center+.035*tangent]),.21,quad_segs=48)
        mutant=sh.union(patch,g)
        hit=ll.lookup_wall(mutant,o[2],o[:2],v[:2])
        next_records=[]
        for u in gear_records[site]:
            delta=u["n7"]
            if u["layer"]==r["layer"]:
                uf=ll.lookup_wall(mutant,u["origin"][2],u["origin"][:2],u["dir"])
                delta=float(uf) if np.isfinite(uf) else None
            next_records.append(dict(u,candidate=delta))
        after=directional(next_records)
        pairedmax=max(abs(v-u) for u,v in (k["paired_host_min"] for k in after.values()))
        anynew=sum(len(k["new"]) for k in after.values())
        host_only_pass=True
        for d,k in after.items():
            native=[q["n7"] for q in gear_records[site] if q["n7"] is not None and str(tuple(q["dir"]))==d]
            if k["new"] and min(r["candidate"] for r in k["new"])<min(native)-.02-1e-9:
                host_only_pass=False
        return center,hit,pairedmax,anynew,host_only_pass,after
    for site,r,g in ctl_candidates:
        if site!="NLG" and mandatory_missing: continue
        d0=out[site]["wall"][str(tuple(r["dir"]))]["N7_ref"]
        if d0 is None: continue
        nearest=r["male"]+d0-.05
        if nearest<0: continue
        center,hit,pairedmax,anynew,axis_ok,after=mutate(site,r,g,nearest)
        if pairedmax>1e-9: continue
        diff=hit-r["male"]-d0
        ctl["executed"]=dict(site=site,ray=r,center=center.tolist(),ref_min=d0,new_host=hit,new_gap=hit-r["male"],difference=diff,
            expected_fails=bool(diff<-.02),replacement=bool(site!="NLG"),paired_min_max_drift=pairedmax,new_rays=anynew)
        break
    for site,r,g in ctl_candidates:
        key=str(tuple(r["dir"])); rr=out[site]["wall"][key]
        native=[q["n7"] for q in gear_records[site] if q["n7"] is not None and str(tuple(q["dir"]))==key]
        lo=min(native)-.02; hi=r["male"]+rr["N7_ref"]-.02
        if hi-lo<.001: continue
        center,hit,pairedmax,anynew,axis_ok,after=mutate(site,r,g,(lo+hi)/2)
        if not axis_ok or pairedmax>MAXDRIFT or all(q["passes"] for q in after.values()): continue
        ctl["false_pass_using_host_axis"]=dict(site=site,ray=r,center=center.tolist(),host_axis_limit=lo,
            host_reading=hit,seated_limit=rr["N7_ref"]-.02,seated_gap=hit-r["male"],paired_min_max_drift=pairedmax,new_rays=anynew)
        break
    for s in out.values():
        if any(row["new"] and any(r.get("male") is None for r in row["new"]) for row in s["wall"].values()):
            raise RuntimeError("unscored candidate-only lateral male surface")
    ok=all(all(row["passes"] for row in s["wall"].values()) and s.get("shoulder",{}).get("passes",True) for s in out.values())
    return dict(p1_sha=[na,nb],sites=out,c_prime=ok,control=ctl)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("kit","baseline","registration","stand","pegids","u11b","out"):
        p.add_argument(k,type=Path)
    p.add_argument("--only",choices=("nozzle","bytes","fit"))
    a=p.parse_args()
    result={}
    jobs={"bytes":cost_bytes,"nozzle":nozzle,"fit":fit}
    for k,f in jobs.items():
        if a.only is not None and a.only!=k: continue
        result[k]=f(a); a.out.write_text(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
