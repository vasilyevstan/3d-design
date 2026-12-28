"""C32 re-slice P1 and P3 without re-exporting engine meshes.

c31b_inputs.py p3input from 8caf095 -> REF/p3base.3mf
c31b_inputs.py placement from 6118e3d -> REF/placement.json
Usage: c32air.py OUT KIT REF GEAR (GEAR/p5 and GEAR/pjt are the single plates).
"""
import json,os,sys,subprocess
from pathlib import Path
import numpy as np
import c31m3f as X
import c30slice_lib as L
import c31p3brim as B
from c32wing import BASE


def air(out,kit,ref,gear,variant="raft"):
    out.mkdir(exist_ok=True)
    src=ref/"p3base.3mf"
    layout=json.loads((BASE/"data/slice_c31.json").read_text())["layout"]
    old=X.bed_parts(src,3)
    new={}
    for w in B.WINGS:
        v=np.vstack([v for v,f in old[w].values()])
        R=np.array(layout[w]["rot"])
        sl,t=X.c31_bed_parts(kit,w,R,v.min(0))
        if variant in ("seam","c33"):
            # Preserve the archived P3B-SITE and engine coordinates.
            srcsl,_=X.kit_slots(kit,w)
            v0,f=srcsl[3]
            vr=v0@R.T+layout[w]["offset"]
            assert abs(vr[:,2].min())<.0001
            sl[3]=(vr,f)
        assert len(old[w])==len(sl)==1
        new[w]={next(iter(old[w])):sl[3]}
    dst=out/"p3.3mf"
    changes=X.swap_meshes(src,dst,3,new)
    assert len(changes)==2
    back=X.bed_parts(dst,3)
    for name in old:
        for part,(v,f) in new.get(name,old[name]).items():
            v1,f1=back[name][part]
            assert np.array_equal(f,f1) and abs(v-v1).max()<1e-5
    # The kit registration frame is the archived unshifted one. Shift
    # the six P3 build items and the wipe tower together before slicing.
    s=Path(__file__).parent
    env=dict(os.environ,C31_BASE_GEO=str(kit/"geometry.json"),C31_K="1.25",
             C31B_REF_PACK=str(BASE/"Boeing747.gcode.3mf"))
    select="1" if variant in ("raft","seam","c33") else ""
    recipe=["--am7=seam","--am17=enforcer"] if variant=="c33" else [f"--am7={variant}"]
    subprocess.run([sys.executable,"-B",s/"slice_c31.py",kit,out/"air",f"--slice={select}",*recipe,
                    f"--p3={dst}",f"--p3place={ref/'placement.json'}",
                    f"--p5={gear/'p5'}",f"--pjt={gear/'pjt'}"],env=env,check=True)
    B.PRJ_BRIM=out/"air/work/named.3mf"
    named=out/"p3dy.3mf"
    B._write_dy(named,2.50,2.50)
    job=out/"air/p3.gcode.3mf"
    L.run(out,"p3",[L.BS,"--slice","3","--export-3mf",str(job),str(named)])
    print("P3",L.plate_costs(job)[3])
    if variant in ("b","a"):
        from c32p3 import am13
        am13(out,src,dst,job,variant)
    elif variant not in ("seam","c33"):
        from c32p3 import measure
        measure(out,src,dst,job)


def check(out,src,dst,job):
    from collections import Counter
    import c32seam as F
    import c30geo as G
    B.MESHES=out
    B.DY=0.
    lines=[]
    def log(msg):
        lines.append(msg)
        print(msg,flush=True)
    def maps(prj):
        B.PRJ=prj
        return B.maps()
    def gate(n,test,bad,info):
        log(f'GATE G-B8 {n} {"PASS" if test else "FAIL"} / {"CONTROL BROKEN" if bad else "NEGATIVE CONTROL OK"}: {info}')
    orig,actual=maps(src),maps(dst)
    raw=B.P.load(str(job),3)
    S=B.wing_set(B._shift_y(raw,2.50))
    reg,ok=B.reg_metric(S,actual)
    gate("P3B-REG",ok,B.reg_metric(B.wing_set(raw),actual)[1] or B.reg_metric(B._shift_y(S,2.5),actual)[1],
         f"{reg}; no shift / double shift")
    dy=B.reg_dy(raw,actual,lo=1.50,hi=3.50)
    def registered(y):
        return all(abs(v["dy"]-y)<=.05 for v in dy.values())
    gate("P3B-REG-DY",registered(2.50),registered(2.) or registered(3.),f"{dy}; claims 2 and 3")
    brim=B.P.feat_mask(S,("Brim",))
    plain=B.subset(S,~brim)
    for w in B.WINGS:
        pts=B.sample(*B.RULED[w])
        pre=B.ovl_test(orig,w,pts)
        post=B.ovl_test(actual,w,pts)
        assert pre[0]
        def fix(q):
            return q.any() and set(S["ztop"][q].round(3))=={.2} and set(S["tool"][q])=={S["_tool"]}
        b=brim&(S["obj"]==S["_wid"][w])
        gate(w+" P3B-FIX",fix(b),fix(b&~brim),f'{b.sum()} brim moves at .20 T{S["_tool"]}; removed')
        site=B.line_backing(S,w,*B.RULED[w])
        first=[round(m[w]["first"].sum()*B.RES**2,3) for m in (orig,actual)]
        gate(w+" P3B-OVL",post[0],B.ovl_test(actual,w,pts+[0,8])[0],f'first area {first}, {post[1]}; displaced line')
        bare=B.line_backing(plain,w,*B.RULED[w])
        gate(w+" P3B-SITE",site[0]==1.,bare[0]==1.,f"{site}; no brim {bare}")
    v=B.verdict(S,.44)[0]
    u=B.verdict(plain,.44)[0]
    gate("P3B-ANCHOR",v["ok"],u["ok"],f'.44 worst {v["worst_run"]} floating {v["n_floating"]}; no brim {u["worst_run"]}')
    def mark(q):
        return max(max(v["lateral"],v["vertical"]) for v in q.values())
    mk=B.mark(S,actual)
    bad=[mark(B.mark(S,actual,**params)) for params in (dict(widen=.60),dict(zc=.68))]
    gate("P3B-MARK",mark(mk)<=.15,min(bad)<=.15,f"{mk}; widened/raised {bad}")
    kit=Path(json.loads((out/"air/slice_c31.json").read_text())["kit"])
    geo=json.loads((kit/"geometry.json").read_text())
    old=B.P.load(out.parent/"air6/air/p3.gcode.3mf",3)
    def moves(a,e):
        i=next(i for i,n in a["names"].items() if n==e)
        sel=(a["obj"]==i)&~B.P.feat_mask(a,B.P.SKIP_TEST)
        return Counter(zip(*[a[k][sel] for k in ("x0","y0","x1","y1","ztop","E","tool")]))
    for j in geo["joints"]:
        e=j["part"]
        if not e.startswith("Engine_"): continue
        a,b=moves(old,e),moves(raw,e)
        delrow=b.copy()
        delrow.subtract([next(iter(b))])
        gate(e+" roads",a==b,a==delrow,f'REC XOR {sum((a-b).values())+sum((b-a).values())}/{sum(b.values())}; one move deleted')
        def solid(g,base):
            return G.union([F.load(base/r["stl"]) for r in geo["parts"][g]])
        host=solid(j["host"],kit/"stl")
        part=solid(e,kit/"stl")
        baseline=solid(j["host"],BASE/"stl")
        x,y,z=np.array(j["center"])*G.S
        # Project the FULL rectangular mortise in x and y, including
        # the clearance land. Keep the outside-pad measurement separate.
        dx,dy=np.array(j["opening"])*G.S/2
        keep=G.box(x-dx,x+dx,y-dy,y+dy,z-6,z+6)
        full=(part^host).volume()
        before=(part^baseline).volume()
        good=(part^host^keep).volume()
        wrong=(part.translate((0,0,1.))^host^keep).volume()
        gate(e+" key",good<5e-7 and abs(full-before)<5e-7,wrong<5e-7,
             f'key {good:.8f}, +1 {wrong:.5f}; full incl outside pad 6118e3d/now {before:.9f}/{full:.9f}')
    for z in (.44,.68,.92,1.16,2.6,2.84,3.08,3.32,3.56,3.80):
        v,rr=B.verdict(S,z)
        log(f'G-B8 z{z:.2f} long={v["n_long"]} floating={v["n_floating"]} worst={v["worst_run"]} worst_free={v["worst_floating"]}')
    (out/"b8.txt").write_text("\n".join(lines)+"\n")
    assert not any("FAIL" in l or "BROKEN" in l for l in lines)


if __name__=="__main__":
    if "--check" in sys.argv:
        out,ref=map(Path,sys.argv[1:3])
        record=json.loads((out/"air/slice_c31.json").read_text())
        # Modelled stock deposits are normal parts, so are tested against
        # the actual project with the stock, not the bare panel STL.
        modelled=any(not v.get("enforcer") for v in record.get("bar",{}).values())
        dst=out/"air/work/named.3mf" if modelled else Path(record["p3"])
        check(out,ref/"p3base.3mf",dst,out/"air/p3.gcode.3mf")
    else:
        air(*(Path(p).resolve() for p in sys.argv[1:5]),*sys.argv[5:])
