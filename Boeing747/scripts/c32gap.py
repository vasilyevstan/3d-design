"""AM21. Compare whole, width-true wing paths (including support and brim).

No deletion is implicit: all changed extrusion commands count in the XOR.
An unchanged slice is not evidence that a negative control worked.
"""
import sys,json,math,zipfile,hashlib
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
import shapely as sh
import numpy as np
import trimesh
import c30paths as P


def read(out):
    job=out/"air/p3.gcode.3mf"
    log=json.loads((out/"air/slice_c31.json").read_text())
    with zipfile.ZipFile(job) as z:
        settings=ET.fromstring(z.read("Metadata/model_settings.config"))
        overrides={}
        for o in settings.findall("object"):
            keys={e.get("key"):e.get("value") for e in o.findall("metadata")}
            if "filter_out_gap_fill" in keys: overrides[keys["name"]]=float(keys["filter_out_gap_fill"])
        digest=hashlib.sha256(z.read("Metadata/plate_3.gcode")).hexdigest()
    return P.load(job,3),log,overrides,digest


def moves(R,w):
    who=next(i for i,n in R["names"].items() if n==w)
    ids=np.flatnonzero((R["obj"]==who)&(R["E"]>0)&(R["feat"]>=0))
    def key(i):
        return (R["feats"][R["feat"][i]],*(float(R[k][i]) for k in
                ("x0","y0","x1","y1","ztop","h","E","tool")))
    return {int(i):key(i) for i in ids}


def details(R,log,w,deleted):
    d=log["layout"][w]
    wing=trimesh.load(next((Path(log["kit"])/"stl").glob(w+"_1_*")))
    # Project the actual whole panel silhouette (not a fitted trapezoid).
    # Staying inside it by .5 is conservative at both TE and LE.
    outline=sh.union_all(sh.polygons(wing.triangles[:,:,:2]),grid_size=1e-6)
    rows=[]
    walls=P.feat_mask(R,("Outer wall","Overhang wall"))
    for i in deleted:
        z=R["ztop"][i]
        xyz=np.array([[R["x"+k][i],R["y"+k][i]-2.50,z-R["h"][i]/2] for k in ("0","1")])
        p=(xyz-d["offset"])@d["rot"]
        centre=sh.LineString(xyz[:,:2]+[0,2.50])
        hw=R["w"][i]/2
        sel=walls&(R["obj"]==R["obj"][i])&(R["ztop"]==z)
        skin=centre.distance(P.capsule_union(R,sel))-hw
        plan=sh.LineString(p[:,:2])
        edge=plan.distance(outline.boundary)-hw if outline.covers(plan) else 0.
        tongue=np.min(abs(p[:,1]))-66.-hw
        vol=R["E"][i]*math.pi*.875**2
        isolated=not P._continuous(R,i-1,i) and not P._continuous(R,i,i+1)
        rows.append(dict(feature=R["feats"][R["feat"][i]],line=int(R["line"][i]),z=z,
                         xy_bed=list(centre.coords),length=centre.length,volume=vol,wall=skin,
                         edge=edge,tongue=tongue,isolated=bool(isolated)))
    return rows


def verdict(rows,added):
    return (not added and sum(r["volume"] for r in rows)<=.05 and
            all(r["feature"]=="Gap infill" and r["length"]<.20 and r["isolated"] and
                min(r["wall"],r["edge"],r["tongue"])>=.5 for r in rows))


def am24(R,log,course,shifted,unbacked,gate):
    """Only the single measured, covered Wing_R gap infill can be excepted.
    Keep all other terms, including the worst run and hang, unchanged.
    Match the free samples to the actual deposited segment in bed space.
    """
    import c31p3brim as B
    def floating(c):
        return [r for r in c["runs"] if not r["anchored_both"] and not r["end_tip"] and r["run"]>0]
    road,=floating(course)
    target=np.array([[150.600,128.577],[150.737,128.660]])
    wing=next(k for k,n in R["names"].items() if n=="Wing_R")
    mask=(R["obj"]==wing)&(R["ztop"]==.92)&P.feat_mask(R,("Gap infill",))
    for j in (0,1):
        mask&=abs(R["x"+str(j)]-target[j,0])<=.05
        mask&=abs(R["y"+str(j)]-2.50-target[j,1])<=.05
    i,=map(int,np.flatnonzero(mask))
    row,=details(R,log,"Wing_R",[i])
    above=(R["obj"]==wing)&(R["ztop"]==1.16)&~P.feat_mask(R,P.SKIP_TEST)
    cover=P.capsule_union(R,above)
    gap=P.capsule_union(R,mask)
    row.update(obj=wing,E=R["E"][i],covered=cover.covers(gap),
               xy=(np.array(row["xy_bed"])-[0,2.50]).tolist())
    def accepts(c,t):
        free=floating(c)
        if len(free)!=1 or c["n_floating"]!=1: return False
        r=free[0]
        line=sh.LineString(t["xy"])
        samples=sh.points(np.array(r["pts"]))
        return (r["obj"]==t["obj"]==wing and r["z"]==t["z"]==.92 and
                r["feat"]==t["feature"]=="Gap infill" and t["isolated"] and t["covered"] and
                np.max(abs(np.asarray(t["xy"])-target))<=.05 and
                sh.distance(line,samples).max()<.001 and line.length<=.17 and
                0<t["E"]<=.00081 and t["volume"]<=.002 and r["run"]<=.10 and
                t["wall"]>=.70 and t["edge"]>=1. and t["tongue"]>=50.)
    def qualified(c):
        # Only count is exceptional. The rule for the individual free
        # length here is .10, even though C31's blanket ceiling was .50.
        arch=dict(B.CURL_ARCH_C31)
        nl,wr,_,wf,tips,hg=arch[.92]
        arch[.92]=(nl,wr,1,wf,tips,hg)
        ok,ev=B.curl_verdict(c,.92,arch)
        return ok and accepts(c,row),ev
    valid,ev=qualified(course)
    gate("AM24 R-C32-P3GAP",valid,qualified(shifted)[0],
         f"{ev}; {row}; 1.16 cover margin {gap.distance(cover.boundary):.6f}; wall +.30")
    faults={"second":(dict(course,n_floating=2,runs=course["runs"]+[dict(road,obj=-1)]),row),
            "volume .012":(course,dict(row,E=.005,volume=.005*math.pi*.875**2)),
            "free .14":(dict(course,runs=[dict(road,run=.14)]),row),
            "XY +1":(course,dict(row,xy=np.asarray(row["xy"])+[1.,0.])),
            "course 1.16":(dict(course,runs=[dict(road,z=1.16)]),dict(row,z=1.16)),
            "air9":(unbacked,row),"no cover":(course,dict(row,covered=False)),
            "wall .50":(course,dict(row,wall=.50)),"edge .8":(course,dict(row,edge=.8)),
            "tongue 40":(course,dict(row,tongue=40.))}
    for label,(c,t) in faults.items():
        gate("AM24 "+label,valid,accepts(c,t),f'{label}: n={c["n_floating"]}, E={t["E"]:.5f}, z={t["z"]}')


def compare(old,new):
    R,log,_,_=old
    out={}
    for w in ("Wing_L","Wing_R"):
        src=moves(R,w)
        dst=Counter(moves(new[0],w).values())
        deleted=[]
        for i,key in src.items():
            if dst[key]: dst[key]-=1
            else: deleted.append(i)
        rows=details(R,log,w,deleted) if deleted else []
        n=sum(dst.values())
        out[w]=dict(added=n,removed=rows,pass_xor=bool(verdict(rows,n)),volume=sum(r["volume"] for r in rows))
    return all(v["pass_xor"] for v in out.values()),out


def run(ref,out,neg):
    old,new,fault=map(read,(ref,out,neg))
    for case,amt in zip((old,new,fault),(0.,.2,1.)):
        assert case[2]==({w:amt for w in ("Wing_L","Wing_R")} if amt else {})
    good,delta=compare(old,new)
    bad,control=compare(old,fault)
    curl=lambda p: next(s for s in (p/"fb1.txt").read_text().splitlines()
                       if "FB1 CURL " in s and "course 0.92" in s)
    original="n_floating 1 <= 0 OVER" in curl(ref)
    ok=good and "n_floating 0 <= 0 ok" in curl(out)
    line=(f'GATE AM21 {"PASS" if ok else "FAIL"} / {"NEGATIVE CONTROL OK" if original and not bad else "CONTROL BROKEN"}: '
          f'0/.20/1.00 SHA {[e[3] for e in (old,new,fault)]}, 0 floats=1 {original}, .20 XOR {delta}, 1.00 XOR {control}')
    print(line,flush=True)
    (out/"xor.txt").write_text(line+"\n")
    assert ok and original and not bad


if __name__=="__main__": run(*map(Path,sys.argv[1:4]))
