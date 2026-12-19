"""Root and parked-cover envelopes on both hands. Stop-only registered fork
plus separately identified WB8 drives; no partial WB8 acceptance transfer.
"""
import sys,math
from pathlib import Path
import numpy as np
sys.path.insert(0,"/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB7-B-internal.jIoGY6")
from kincheck import (openhand,g,spinning,cert,interval,rotpose,excursion,ref,stocks)
from b_door_drawslide import HOST,source_mesh,read,sha,put,common,d,vol,rot,tr,tf

def build(src,h,out):
    p=src/h/"result.json";t=read(p);hd=read(HOST)["hand"][h]
    H=source_mesh(*hd["modified_host"]);fork=source_mesh(*hd["source_fork"])
    w,route,m=openhand(Path("/Volumes/BigMac_Ext/copilot_tmp/boeing747_a380/A380-WB7-B-internal.jIoGY6/run8"),h)
    bits=sorted(d.bits(H),key=vol,reverse=True)
    # Do not constrain the raw pitch to a software cam. Cover the full
    # stop-admissible band even where parts of it are physically excluded.
    ph=np.linspace(-3.44,18.,13);truck=g.source(h).o["truck"]
    radius=max(np.linalg.norm(np.cross(g.vv(truck)-g.J,g.Y),axis=1))
    envelopes={}
    for k in ("truck",*g.a.AXLES):
        if k!="truck":envelopes[k]=spinning(h,k,0.,ph[0],ph[-1])[0]
        else:
            pts=[tf(truck,rot(g.J,-g.Y,float(q))) for q in ph]
            pad=radius*(1-math.cos(math.radians(ph[1]-ph[0])/2))+.00002
            envelopes[k]=d.md.Manifold.batch_hull(pts).minkowski_sum(g.block([0,0,0],[2*pad]*3))
    result={}
    for n,r in t["panels"].items():
        root=source_mesh(*r["assets"]["rooted"])
        def proof(o,tag,target):
            s=cert(h,o,target,.15,2.4,tag)
            return s["minimum_lower_mm"]
        row={k:proof(o,"output",root) for k,o in envelopes.items()}
        row["fork"]=proof(fork,"output",root);row["WB8-input"]=proof(m["input"],"input",root)
        for i in (0,1):
            P=route[f"A{i+1}"];axis=route["axis"];o=m[f"rock{i}"]
            speed=abs(math.radians(route["angle"]))*max(np.linalg.norm(np.cross(g.vv(o)-P,axis),axis=1))
            prog=interval(lambda c:g.distance(tf(o,rotpose(route,i,c)),root,2.4),lambda a,b:speed*(b-a)/2)
            row["WB8-rock"+str(i)]=prog["min_lower"]
            row["WB8-return"+str(i)]=g.distance(root,m["return"+str(i)],2.4)
        # A true rotor through a rooted stock point rejects an empty/no-op
        # comparator. A cover approaching a bound is not a measured collision.
        center=g.bounds(root).mean(0)
        wh=g.source(h).real(0.,0.,0.,"rotor0");target=next(iter(__import__("wb7_section_block").centers(root)))
        wheelpoint=next(iter(__import__("wb7_section_block").centers(wh)))
        fault=common(root,wh.translate(target-wheelpoint))
        assert fault>.001,(n,fault)
        result[n]=dict(lower=row,host_component_bonds=[common(root,b) for b in bits],fault_true_wheel_mm3=fault,
                       rooted_components=len(d.bits(root)),source=r["assets"]["rooted"])
    out.mkdir();put(out/"result.json",dict(source=[str(p),sha(p)],host_parts=[vol(k) for k in bits],panels=result,
        note="Zero conservative lower is inconclusive rather than a collision. WB8 moving drives supplementary, not frozen accepted owners."))
    print("B root raw passage",h,result,flush=True)

if __name__=="__main__":
    src,out=map(Path,sys.argv[1:]);out.mkdir(exist_ok=False,parents=True)
    for h in "RL":build(src,h,out/h)
