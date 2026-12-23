"""N9 final2 gates on packed kit-23b (N9-lead-final2 §1-2). Reuses the challenger's n9_final_probe primitives; gate rules per final2.
usage: n9f2_gates.py KIT23B KIT21 V1B_SLICE D5 PEGIDS U11B KIT23(control) OUTJSON [--only nozzle|bytes|fit]"""
import sys, json, re, hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np, shapely as sh
from shapely.geometry import LineString, box
import n9_final_probe as P
from pnoz_probe import parse
EXIT=282.45; XE=281.40; A0=281.45; A1=EXIT-.21; ER=EXIT-.05
av=sys.argv[1:]; only=None
if "--only" in av: i=av.index("--only"); only=av[i+1]; del av[i:i+2]
kit,k21,v1b,d5,peg,u11b,k23,out=av
out=Path(out); res=json.loads(out.read_text()) if out.exists() else {}
L=[]
def say(s): print(s); L.append(s)
def save(): res["lines"]=res.get("lines",[])+L; out.write_text(json.dumps(res,indent=1,default=str)); L.clear()

def creach(g,z,s):
    yi,yo=P.profile(z); p=sh.intersection(g,P.sided(XE,EXIT+.30,yi,yo,s))
    if p.is_empty: return None,None
    raw=float(p.bounds[2]); best=None
    for c in sh.get_parts(p):
        if c.area<=1e-9: continue
        x0,_,x1,_=c.bounds
        if x0<=A0+1e-9 and x1>=A1-1e-9: best=x1 if best is None else max(best,x1)
    return best,raw
def gaps(g,z,below,above):
    ret=[]
    for q in P.gap_parts(g,z,below,above,report_above=.09):
        p=q["geom"]; c=sh.maximum_inscribed_circle(p,tolerance=.00005); cx,cy=sh.get_coordinates(c)[0]
        d=q["diam"]; band=(EXIT-cx)<=.35; lim=.12 if band else .10
        q.update(cx=float(cx),cy=float(cy),band=bool(band),limit=lim,small=bool(d<=lim+1e-12))
        ret.append(q)
    return ret

if only in (None,"nozzle"):
    rows,layers,h,reg=parse(kit,v1b); assert h.startswith("c4ae8e63"),h
    gs={j:P.stock(rows.get(j,[])) for j in layers}
    tube=[(j,zt-hh/2) for j,(zt,hh) in layers.items() if abs(zt-hh/2-33)<=1.09]; assert len(tube)==18
    W=[];E=[];G=[]
    for j,z in tube:
        g=gs[j]
        for s in (-1,1):
            W.append((P.wmin(g,z,s)[0][0],z,s)); c,r=creach(g,z,s); E.append((c,r,z,s))
        for q in gaps(g,z,gs[j-1],gs[j+1]):
            p=q.pop("geom")
            if not q["small"]:
                ext=[n for n in P.gap_parts(g,z,gs[j-1],gs[j+1],a=280.70) if sh.intersection(n["geom"],p).area>1e-6]
                adj=False
                for m in (j+1,j-1):
                    zz=layers[m][0]-layers[m][1]/2
                    for npoly in sh.get_parts(sh.difference(P.shell(zz,280.70),gs[m])):
                        if sh.intersection(npoly,sh.buffer(p,-.025)).area>1e-7 and 2*sh.maximum_inscribed_circle(npoly,tolerance=.00005).length>.10+1e-8: adj=True
                q["enclosed"]=bool(q["local_enclosure"] and not adj and all(n["local_enclosure"] for n in ext))
            q["ok"]=bool(q["small"] or q.get("enclosed"))
            G.append(dict(z=z,**{k:v for k,v in q.items() if k!="geom"}))
    wmin=min(W); okW=wmin[0]>=.40-1e-9
    say(f"GATE P-NOZ-W kit-23b P1: min deposited wall {wmin[0]:.6f} (z {wmin[1]:.2f}, side {wmin[2]:+d}) over X {A0}-282.24, 36 layer-sides, >= 0.40: {'PASS' if okW else 'FAIL'}")
    fin=[e for e in E if e[0] is not None]; okE=len(fin)==36 and min(e[0] for e in fin)>=ER-1e-9
    we=min(fin) if fin else None
    say(f"GATE P-NOZ-E kit-23b P1: barrel-connected component (spans X {A0} and {A1:.2f}) reach finite {len(fin)}/36, min {we[0]:.4f} (z {we[2]:.2f}, side {we[3]:+d}) >= {ER:.2f}: {'PASS' if okE else 'FAIL'}")
    band=max([q for q in G if q["band"]],key=lambda q:q["diam"],default=None); bar=max([q for q in G if not q["band"]],key=lambda q:q["diam"],default=None)
    nv=[q for q in G if not q["small"]]; okG=all(q["ok"] for q in G)
    say(f"GATE P-NOZ-G kit-23b P1: full section X 281.40-{EXIT} unclipped, MIC tol 0.00005; exit band (centre <= 0.35 from exit) max {band['diam']:.4f} at z {band['z']:.2f} (X {band['cx']:.3f}, Y {band['cy']:.3f}) <= 0.12; barrel max non-void {max([q['diam'] for q in G if not q['band'] and q['small']],default=0):.4f} <= 0.10; over-limit gaps {len(nv)}, all enclosed (i)-(iv): {[ (round(q['z'],2),round(q['diam'],4),q['enclosed']) for q in nv]}: {'PASS' if okG else 'FAIL'}")
    # controls
    j,z=next((j,z) for j,z in tube if abs(z-33.04)<.001)
    wt=box(281.85,-3,282.05,3); aff=[r for r in rows[j] if not r["aux"] and P.geom_one(r).intersection(wt).area>1e-7]
    mw=sh.union(sh.difference(gs[j],wt),sh.intersection(P.stock([dict(r,width=.30) for r in aff]),wt))
    wc=min(P.wmin(mw,z,s)[0][0] for s in (-1,1))
    say(f"{'NEGATIVE CONTROL OK' if wc<.40 else 'NEGATIVE CONTROL FAILED'} P-NOZ-W: z 33.04 wall beads narrowed to 0.30 over X 281.85-282.05 -> {wc:.6f} < 0.40 FAIL")
    cut=sh.difference(gs[j],box(282.30,-3,282.36,3)); r1=[creach(cut,z,s) for s in (-1,1)]
    ok1=any(c is None or c<ER for c,_ in r1)
    say(f"{'NEGATIVE CONTROL OK' if ok1 else 'NEGATIVE CONTROL FAILED'} P-NOZ-E detached tip: z 33.04 stock X 282.30-282.36 removed -> connected reach {[None if c is None else round(c,4) for c,_ in r1]} (raw {[round(r,4) for _,r in r1]}) < {ER:.2f} FAIL")
    tiny=sh.union_all([box(282.405,-1.06,282.425,-1.04),box(282.405,1.04,282.425,1.06)])
    ef=sh.union(sh.intersection(gs[j],box(279,-3,282.30,3)),tiny); r2=[creach(ef,z,s) for s in (-1,1)]
    ok2=all(c is None or c<ER for c,_ in r2)
    say(f"{'NEGATIVE CONTROL OK' if ok2 else 'NEGATIVE CONTROL FAILED'} P-NOZ-E fleck fixture: clip 282.30 + two 0.02x0.02 flecks -> connected {[None if c is None else round(c,4) for c,_ in r2]} (raw {[round(r,4) for _,r in r2]}) FAIL")
    dy=sh.difference(gs[j],box(279,0,283.5,3)); c3,_=creach(dy,z,1)
    say(f"{'NEGATIVE CONTROL OK' if c3 is None else 'NEGATIVE CONTROL FAILED'} P-NOZ-E empty side: z 33.04 +Y stock deleted -> reach {c3} -> finite 35/36 FAIL (not skipped)")
    jg,zg=next((j,z) for j,z in tube if abs(z-32.32)<.001)
    import numpy as _np
    # outer -Y bead = wall segments whose centreline lies outboard of the midpoint between the two 0.356 bead centrelines (Y -0.93 / -0.60)
    outer=[r for r in rows[jg] if not r["aux"] and _np.mean([q[1] for q in r["path"]])<-.765 and max(q[0] for q in r["path"])>281.9]
    others=[r for r in rows[jg] if not any(r is o for o in outer) and not r["aux"]]
    gG=sh.union(P.stock(others),sh.intersection(P.stock(outer),box(279,-3,EXIT-.20,3)))
    outer=dict(width=max(r["width"] for r in outer))
    gq=gaps(gG,zg,gs[jg-1],gs[jg+1]); worst=max(gq,key=lambda q:q["diam"])
    wG=min(P.wmin(gG,zg,s)[0][0] for s in (-1,1)); eG=[creach(gG,zg,s)[0] for s in (-1,1)]
    okc=(not worst["small"]) and not worst["local_enclosure"]
    say(f"{'NEGATIVE CONTROL OK' if okc else 'NEGATIVE CONTROL FAILED'} P-NOZ-G control G: z 32.32 outer -Y bead (w {outer['width']:.3f}) cut at X >= {EXIT-.20:.2f} -> gap {worst['diam']:.4f} at X {worst['cx']:.3f} (band {worst['band']}) > {worst['limit']} FAIL; W {wG:.4f} (pass {wG>=.40}), E {[round(e,4) if e else None for e in eG]} (pass {all(e and e>=ER for e in eG)}) -> isolated to G")
    jv,zv=next((j,z) for j,z in tube if abs(z-31.96)<.001)
    gp=sh.difference(gs[jv],box(281.60,0,281.90,3)); gv=[q for q in gaps(gp,zv,gs[jv-1],gs[jv+1]) if not q["small"]]
    okv=any(not q["local_enclosure"] for q in gv)
    say(f"{'NEGATIVE CONTROL OK' if okv else 'NEGATIVE CONTROL FAILED'} P-NOZ-G enclosure branch (challenger skin-opening): z 31.96 stock X 281.60-281.90 +Y removed -> {[ (round(q['diam'],4),q['local_enclosure']) for q in gv]} not enclosed FAIL")
    res["nozzle"]=dict(W=W,E=E,G=G); save()

if only in (None,"bytes"):
    def cb(k): return P.cost_bytes(SimpleNamespace(kit=Path(k),baseline=Path(k21),registration=Path(v1b)))
    b=cb(kit); c=cb(k23)
    import zipfile
    m=lambda k: zipfile.ZipFile(k).read("Metadata/model_settings.config")
    msame=m(kit)==m(k21)
    ok=b["K_BYTES_with_all_plate_metadata"] and msame
    say(f"GATE K-BYTES/B0 full plate records kit-23b {b['kit_sha'][:8]}: P1 gcode = V1b c4ae8e63; P2-P7 gcode+md5+json+slice_info plate XML+model_settings plate XML+filament_sequence+PNGs byte-equal kit-21; project_settings equal; model_settings.config byte-equal kit-21 {msame}: {'PASS' if ok else 'FAIL'}")
    bad=[n for n,d in c["checks"].items() if n!=1 and not d["model_settings_xml_byte_equal"]]
    okc=(not c["K_BYTES_with_all_plate_metadata"]) and bad==[2,3,4,5,6,7]
    say(f"{'NEGATIVE CONTROL OK' if okc else 'NEGATIVE CONTROL FAILED'} K-BYTES: current kit-23 {c['kit_sha'][:8]} -> FAIL on model_settings plater_name of plates {bad}")
    flip=all(d["byte_flip_fails"] for d in b["checks"].values())
    say(f"{'NEGATIVE CONTROL OK' if flip else 'NEGATIVE CONTROL FAILED'} K-BYTES: one byte flipped per plate -> FAIL on all 7")
    # P-COST: same counter on both files
    base=P.cost_bytes(SimpleNamespace(kit=Path(k21),baseline=Path(k21),registration=Path(v1b)))
    c1=b["plates"][0]["changes"]; c0=base["plates"][0]["changes"]; s1=b["plates"][0]["changes_with_startup"]; s0=base["plates"][0]["changes_with_startup"]
    sec=b["seconds"]; g=float(b["grams"]); sl=b["slots"]
    pol=lambda t,w,n,ch,c0: t<=36*3600 and w<=450 and n<=4 and ch<=c0+16
    okp=pol(sec,g,len(sl),c1,c0) and pol(sec,g,len(sl),s1,s0)
    say(f"GATE P-COST kit-23b: {sec//3600}:{sec%3600//60:02d}:{sec%60:02d} / {g:.2f} g / {len(sl)} slots (<= 36:00:00 / 450 / 4); P1 changes {c0}->{c1} between-T (+{c1-c0}), {s0}->{s1} with startup (+{s1-s0}), <= baseline+16: {'PASS' if okp else 'FAIL'}")
    say(f"{'NEGATIVE CONTROL OK' if not pol(sec,g,len(sl),c0+17,c0) else 'NEGATIVE CONTROL FAILED'} P-COST: +17 fixture ({c0+17}) -> FAIL; {'NEGATIVE CONTROL OK' if not pol(sec,450.01,len(sl),c1,c0) else 'NEGATIVE CONTROL FAILED'} 450.01 g fixture -> FAIL")
    res["bytes"]=dict(kit23b=b,kit23=c,kit21=base); save()

if only in (None,"fit"):
    f=P.fit(SimpleNamespace(kit=Path(kit),baseline=Path(k21),registration=Path(v1b),stand=Path(d5),pegids=Path(peg),u11b=Path(u11b)))
    say(f"GATE L2'(c') seated-gap kit-23b vs N7: lateral+shoulder+peg: {'PASS' if f['c_prime'] else 'FAIL'}")
    for s,v in f["sites"].items():
        for d,row in v["wall"].items():
            if row["new"]: say(f"  {s} {d}: new {len(row['new'])}, min seated {min(x['gap'] for x in row['new']):.6f} vs N7_ref {row['N7_ref']:.6f}-0.020, lost {len(row['lost'])} INFO")
        sh_=v.get("shoulder") or {}
        if sh_: say(f"  {s} shoulder passes {sh_.get('passes')}")
    res["fit"]=f; save()
