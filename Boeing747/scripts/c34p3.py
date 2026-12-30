"""L3 requalification on a P3 job or the exact same packed bytes.
Usage: c34p3.py JOB_DIR C33_MODEL C31B_STL FIXTURES [PACK]
"""
from collections import Counter
import json
from pathlib import Path
import sys

import numpy as np
from shapely import affinity

import c34slice as S
import c33bridge as B
import c32seam as F
from c33bridge import P
import c32fb1 as FB
import c31p3brim as W
import c34pack as K


def moves(r,name):
    idx = next(i for i,n in r["names"].items() if n==name)
    m = (r["obj"]==idx)&~P.feat_mask(r,P.SKIP_TEST)
    return Counter(zip(*(r[k][m] for k in ("x0","y0","x1","y1","ztop","E","tool"))))


def wing_tests(raw,out,fixture,gate):
    """Replay B8 in the unshifted M1 bed. Use the saved C31c D3 masks,
    and the unshifted CAD of this FB1 wing, not that of the C31c wing.
    """
    W.DY=0.
    W.PRJ=fixture/"unshift.3mf"
    assert K.mesh_bytes(W.PRJ,3)==K.mesh_bytes(out/"input3.3mf",3)
    zones,mort,root=FB.masks(fixture,fixture/"6118e3d")
    actual=W.maps()
    reg=W.wing_set(W._shift_y(raw,2.50))
    metric,good=W.reg_metric(reg,actual)
    gate("P3B-REG",good,W.reg_metric(W.wing_set(raw),actual)[1] or
         W.reg_metric(W._shift_y(reg,2.5),actual)[1],f"{metric}; no/double shift")
    dy=W.reg_dy(raw,actual,lo=1.50,hi=3.50)
    def registered(y):
        return all(abs(v["dy"]-y)<=.05 for v in dy.values())
    gate("P3B-REG-DY",registered(2.50),registered(2.) or registered(3.),f"{dy}; claims 2 and 3")
    brim=P.feat_mask(reg,("Brim",))
    plain=W.subset(reg,~brim)
    for w in W.WINGS:
        def fix(q):
            return q.any() and set(reg["ztop"][q].round(3))=={.2} and set(reg["tool"][q])=={reg["_tool"]}
        b=brim&(reg["obj"]==reg["_wid"][w])
        gate(w+" P3B-FIX",fix(b),fix(b&~brim),f"{b.sum()} brim moves; removed")
        pts=W.sample(*W.RULED[w])
        good,ovl=W.ovl_test(actual,w,pts)
        gate(w+" P3B-OVL",good and ovl["band"]==1.,W.ovl_test(actual,w,pts+[0,8])[0],
             f"{ovl}; displaced line")
        site=W.line_backing(reg,w,*W.RULED[w])
        bare=W.line_backing(plain,w,*W.RULED[w])
        gate(w+" P3B-SITE",site[0]==1.,bare[0]==1.,f"{site}; no brim {bare}")
    v=W.verdict(reg,.44)[0]
    u=W.verdict(plain,.44)[0]
    gate("P3B-ANCHOR",v["ok"],u["ok"],f'.44 worst {v["worst_run"]} floating {v["n_floating"]}; no brim {u["worst_run"]}')
    def mark(q):
        return max(max(v["lateral"],v["vertical"]) for v in q.values())
    mk=W.mark(reg,actual)
    bad=[mark(W.mark(reg,actual,**params)) for params in (dict(widen=.60),dict(zc=.68))]
    gate("P3B-MARK",mark(mk)<=.15,min(bad)<=.15,f"{mk}; widened/raised {bad}")

    good,info=W.zone_legit(zones,mort)
    gate("ZONE geometry",good,W.zone_legit({k:g.buffer(2.) for k,g in zones.items()},mort)[0],
         f"{info}; dilation 2 per side")
    f,keep=FB.supported(reg,S.LOG)
    unbacked=W.subset(reg,~keep)
    fault=W.curl_v2(W.curl_measure(unbacked,[.92]),unbacked,zones)[.92]
    m={z:f[z] for z in W.CURL_ARCH_C31}
    cr=W.curl_v2(m,reg,zones)
    for z,b in cr.items():
        verdict,detail=W.curl_verdict(b,z,W.CURL_ARCH_C31)
        moved=W.curl_offset_worst(reg,cr,z,"Outer wall",.30)
        broken=W.curl_verdict(moved,z,W.CURL_ARCH_C31)[0]
        if z==.92:
            broken |= W.curl_verdict(fault,z,W.CURL_ARCH_C31)[0]
            detail+=f'; -stock {fault["n_floating"]} floating'
        gate(f"CURL {z}",verdict,broken,detail+"; wall moved .30")
    passed,detail=W.curl_len_verdict(cr)
    gate("CURL-LEN",passed,W.curl_len_verdict(W.curl_v2(m,reg,zones,rule="drop"))[0],detail+"; whole-run drop")
    rows=W.zone_rows(f,reg,zones)
    fl=next(row for row in rows if row["wing"]=="Wing_L" and not row["anchored"] and row["run"]>.42)
    ctr=min((g.centroid for _,g in mort["Wing_L"]),key=lambda g:g.distance(B.sh.multipoints(fl["pts"]).centroid))
    faults=dict(a=rows+[dict(fl,run=9.)],b=rows+[dict(fl,z=1.16)],
                c=rows+[dict(fl,pts=fl["pts"]-fl["pts"].mean(axis=0)+[ctr.x,ctr.y])],
                d=rows,e=rows+[dict(fl,anchored=True,le=False,run=20.,run_in=20.)])
    for k,(test,ev) in W.zone_verdict(rows,mort,root).items():
        py={w:affinity.translate(g,3.) for w,g in root.items()} if k=="d" else root
        wrong=W.zone_verdict(faults[k],mort,py)[k][0]
        if k=="d":
            ev={n:v for n,v in ev.items() if n!="rows"}
        why=dict(a="9 mm floater",b="floater at 1.16",c="mortise centre",d="root shifted 3 mm",e="20 mm non-LE wall")
        gate(f"Z-{k}",test,wrong,f'{ev}; {why[k]}')


def check(out,baseline,c31b,fixture,pack=None):
    raw = P.load(pack or out/"p3.gcode.3mf",3)
    old = P.load(baseline,3)
    digest = S.sha(raw["gcode"].encode())
    assert digest==json.loads((out/"cost.json").read_text())["sha256"]
    assert S.sha(old["gcode"].encode())==B.FB1
    report = dict(sha256=digest,rows={},lines=[])
    def gate(name,good,broken,detail):
        msg = (f'GATE {name} {"PASS" if good else "FAIL"} / '
               f'{"CONTROL BROKEN" if broken else "NEGATIVE CONTROL OK"}: {detail}')
        print(msg,flush=True)
        report["lines"].append(msg)
        (out/"p3-gates.txt").write_text("\n".join(report["lines"])+"\n")

    cap = B.bed.caps(raw)
    rim = B.bed.g1_plate(cap)
    gate("P3 rim",rim["ok"],B.bed.g1_plate(cap,[(10.,4.,11.,4.,.2,.21)])["ok"],rim)
    # Only the bound normal stock is the tongue's release body. The new
    # support is under a different pocket: never include it as stock.
    stock = B.stock_mask(raw,S.LOG)
    reg=W.wing_set(W._shift_y(W.subset(raw,~stock&~P.feat_mask(raw,P.SUPPORT_FEATS)),2.50))
    def release(*args):
        passed,detail=B.release(*args)
        return passed and all(v["pull"]>=.220 for v in detail.values()),detail
    def course(d):
        return B.passes(d) and d["hang"]<=.4305
    for wing in S.WINGS:
        layout = S.LOG["layout"][wing]
        m,s,t = B.masks(raw,wing,layout,stock)
        row = report["rows"][wing] = {}
        levels,low,sections = B.geometry(raw,m,s)
        good,rel = release(levels,low,sections)
        row["release"] = rel
        top = levels[.92]
        widened = top.buffer(top.distance(low[.92])-.15,quad_segs=48)
        bad,control = release({**levels,.92:widened},low,sections)
        assert abs(control["0.92"]["pull"]-.15)<1.e-4
        narrow = top.buffer(top.distance(low[.92])-.21,quad_segs=48)
        fail,ctl = release({**levels,.92:narrow},low,sections)
        assert abs(ctl["0.92"]["pull"]-.21)<1.e-4
        zero = {**sections,(1.16,.24):top}
        clash = {**sections,(.92,.24):top}
        broken = bad or fail or release(levels,low,zero)[0] or release(levels,low,clash)[0]
        gate(wing+" release",good and set(raw["tool"][s])=={2},broken,
             f'pull {min(v["pull"] for v in rel.values()):.6f}, air '
             f'{min(v["air"] for v in rel.values() if v["air"] is not None):.6f}, '
             f'clash {sum(v["clash"] for v in rel.values())}; pull .15 and .21, air 0, collision')
        fit=B.T.fit(reg,wing,S.LOG["layout"],S.ROOT,B.UNDER,24)
        row["fit"]=fit
        gate(wing+" slot droop .92/1.16/1.40",max(fit[:2])<5e-7,fit[-1]<5e-7,f"0/.10/.25 {fit}")
        courses = {str(h):B.under(raw,m,s,t,h) for h in B.UNDER}
        row["C04b"] = courses
        removed = B.under(raw,m,s&~np.isclose(raw["ztop"],.68),t,1.16)
        row["deleted_S68"] = removed
        broken=course(removed) or any(course(dict(q,hang=h)) for h in (.4306,.44) for q in courses.values())
        gate(wing+" C04b",all(map(course,courses.values())),broken,
             f'span {max(q["max_span"] for q in courses.values()):.6f}, '
             f'straight {max(q["straight"] for q in courses.values()):.6f}, '
             f'hang {max(q["hang"] for q in courses.values()):.6f}; .4306/.44; -S68 {B.summary(removed)}')

    def solid(name,path):
        return S.G.union([F.load(path/p["stl"]) for p in S.GEO["parts"][name]])
    for joint in S.GEO["joints"]:
        name = joint["part"]
        if not name.startswith("Engine_"):
            continue
        # The C33 AM7 gate recorded exact XOR zero to air6. Use those
        # released bytes as the reference, not a B0 replay of them.
        a,b = moves(old,name),moves(raw,name)
        neg = b.copy()
        neg.subtract([next(iter(neg))])
        xor = sum((a-b).values())+sum((b-a).values())
        # L2 AM44: path identity is reported, not the acceptance predicate.
        assert neg!=b and neg!=a
        report.setdefault("xor",{})[name]=xor
        print(f'INFO {name} XOR {xor}/{sum(b.values())} vs {B.FB1[:8]}; NEGATIVE CONTROL OK deleted one move')
        host = solid(joint["host"],S.ROOT/"stl")
        ref = solid(joint["host"],c31b)
        engine = solid(name,S.ROOT/"stl")
        x,y,z = np.array(joint["center"])*S.G.S
        dx,dy = np.array(joint["opening"])*S.G.S/2
        box = S.G.box(x-dx,x+dx,y-dy,y+dy,z-6,z+6)
        good = (engine ^ host ^ box).volume()
        bad = (engine.translate((0,0,1.)) ^ host ^ box).volume()
        full,before = (engine ^ host).volume(),(engine ^ ref).volume()
        gate(name+" key",good<5e-7 and abs(full-before)<5e-7,bad<5e-7,
             f'{good:.9g} mm3; +1 {bad:.6f}; outside pad {before:.9f}/{full:.9f}')
    wing_tests(raw,out,fixture,gate)
    report["ok"] = all(" PASS / NEGATIVE CONTROL OK" in line for line in report["lines"])
    (out/"p3-regression.json").write_text(json.dumps(report,indent=1,default=float))
    return report["ok"]


if __name__=="__main__":
    sys.exit(not check(*map(Path,sys.argv[1:])))
