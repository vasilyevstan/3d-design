"""AM44 on unchanged objects; the two shortened uprights are not frozen.

Compare the two bodies and nose to the actual C32 jobs. For the C33 §4
drift report include all groups on each changed wing unit: direct pairing
below the post, the edited band, and corresponding courses above it.
"""
from collections import Counter
from pathlib import Path
import json,sys,zipfile
import numpy as np

import c32freeze as F
import upright_paths as P


def check(old,new,job,plate,archive):
    before,after=old/job,new/job
    with zipfile.ZipFile(archive) as src,zipfile.ZipFile(before/"upright.gcode.3mf") as z:
        assert src.read(f"Metadata/plate_{plate}.gcode")==z.read("Metadata/plate_1.gcode")
    def stls(folder):
        return {p.name:F.digest(p.read_bytes()) for p in folder.glob("*.stl")}
    prior,current=stls(before),stls(after)
    def unchanged(m):
        return m.keys()==prior.keys() and {k for k in prior if m[k]!=prior[k]}=={
            "wing_2_upright.stl","wing_4_upright.stl"}
    assert unchanged(current) and not unchanged({**current,"body_3_truck.stl":"fault"})
    print(f"GATE ΔU {job} source meshes PASS / NEGATIVE CONTROL OK: only wing posts changed; body_3 fault")
    def read(path):
        _,r=P.read(path)
        # Both bodies are now frozen. Include the post corrected in AM39.
        labels=r["names"].copy()
        for i,name in labels.items():
            if name=="body_3": labels[i]="body_R"
        return r,F.groups(dict(r,names=labels))
    r,a=read(before)
    s,b=read(after)
    assert {k for k in a if not k[0].startswith("wing_")}=={k for k in b if not k[0].startswith("wing_")}
    names={k[0] for k in a}
    assert names=={"wing_2","wing_4","body_R","body_1"}|({"nose_Gear_Nose"} if plate==5 else set())
    results={}
    for n in sorted(names):
        wing=n.startswith("wing_")
        groups=sorted(k for k in b if k[0]==n)
        unmatched={k for k in a if k[0]==n}
        delta=[]
        for k in groups:
            band="unchanged"
            origin=k
            if wing:
                band="base" if k[1]<=14.04375 else "edited"
                if k[1]-.16>=21.94375-3.200:
                    band="upper"
                    origin=(n,round(k[1]+3.2,4),k[2])
            unmatched.remove(origin)
            i,j=a[origin],b[k]
            if Counter(F.segments(r,i))!=Counter(F.segments(s,j)):
                try:
                    change=F.difference(r,i,s,j)
                except ValueError:
                    change=dict(hausdorff=F.footprint(r,i).hausdorff_distance(F.footprint(s,j)),
                                delta_e=None,unpaired=True)
                delta.append(dict(z=k[1],old_z=origin[1],tool=k[2],band=band,**change))
        assert len(unmatched)==(20 if wing else 0)
        assert all(14.04375<z<=21.94375+.16 for _,z,_ in unmatched)
        results[n]=dict(groups=len(groups),removed=sorted(unmatched),changes=delta)
        print(job,n,len(delta),"/",len(groups),"groups changed; max H",max([v["hausdorff"] for v in delta] or [0]),
              "max |ΔE|",max([v["delta_e"] or 0 for v in delta] or [0]),
              "unpaired",sum(v["delta_e"] is None for v in delta))
        if wing:
            for zone in ("base","edited","upper"):
                rows=[v for v in delta if v["band"]==zone]
                print(job,n,zone,len(rows),"changed; H",max([v["hausdorff"] for v in rows] or [0]),
                      "|ΔE|",max([v["delta_e"] or 0 for v in rows] or [0]),
                      "unpaired",sum(v["delta_e"] is None for v in rows))
    k=next(k for k in a if k[:2]==("wing_2",.2))
    i=b[k]
    bad=dict(s,x0=s["x0"].copy(),x1=s["x1"].copy())
    bad["x0"][i]+=.10
    bad["x1"][i]+=.10
    shift=F.difference(s,i,bad,i)
    bad=dict(s,E=s["E"].copy())
    bad["E"][i[0]]+=.01
    excess=F.difference(s,i,bad,i)
    neg=abs(shift["hausdorff"]-.10)<1.e-7 and not F.within(shift) and not F.within(excess)
    good=all(n!="nose_Gear_Nose" and row["delta_e"] is not None and F.within(row)
             for n,t in results.items() if not n.startswith("wing_") for row in t["changes"])
    print(f'GATE AM44 {job} unchanged objects {"PASS" if good else "FAIL"} / '
          f'{"NEGATIVE CONTROL OK" if neg else "CONTROL BROKEN"}: wing shift H {shift["hausdorff"]:.6f}, '
          f'excess E {excess["delta_e"]:.6f}; shortened units reported separately, 20 removed courses each')
    return good and neg,results


if __name__=="__main__":
    old,new,archive=map(Path,sys.argv[1:])
    report={j:check(old,new,j,k,archive) for j,k in (("p5",5),("pjt",6))}
    (new/"drift.json").write_text(json.dumps(report,indent=1))
    assert all(v[0] for v in report.values())
