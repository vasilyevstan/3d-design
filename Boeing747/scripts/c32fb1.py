"""C32 AM7 FB1. Evaluate the changed P3 in the registered C31c frame.

The run9-160 project no longer exists. Reconstruct only the C30 underside
used to define the pylon zones, not a substitute for the sealed archive.
Run with C31_K=1.25: c32fb1.py OUT REF FROZEN_KIT
"""
from pathlib import Path
import os
import json
import subprocess
import sys
import numpy as np
import shapely as sh
from shapely import affinity
import c30d3 as D
import c30kit as K
import c31m3f as X
import c31p3brim as B
import c30slice_lib as L
from c32wing import BASE


def underside(ref):
    """Recover the original C29 lower skin, C30 (NOT C31) liner, D3 stubs,
    then scale by 1.25, using the archived C31c wing bed transforms.
    No candidate mesh enters this calculation.
    """
    def git(arg):
        return subprocess.check_output(["git","-C",Path(__file__).resolve().parents[2],
                                        "show","5cfbe2a:Boeing747/"+arg])
    src=ref/"p3base.3mf"
    old=X.bed_parts(src,3)
    layout=json.loads((BASE/"data/slice_c31.json").read_text())["layout"]
    geo=json.loads(git("data/geometry.json"))
    kit={}
    c29=ref/"c29"
    (c29/"stl").mkdir(exist_ok=True,parents=True)
    for key,parts in geo["parts"].items():
        if not key.startswith(("Engine_","Wing_")): continue
        kit[key]=[]
        for p in parts:
            file=c29/"stl"/p["stl"]
            raw=git("stl/"+p["stl"])
            if not file.exists(): file.write_bytes(raw)
            assert raw==file.read_bytes()
            kit[key].append(dict(m=K.load_m(file,1.766575)))
    saved=K.S
    try:
        K.S=1.766575
        for j in geo["joints"]:
            if j["part"].startswith("Engine_"):
                K.recut_key(kit,j,K.measure_c29_fit(c29,geo,j))
    finally:
        K.S=saved
    mesh={}
    for w in B.WINGS:
        q=layout[w]
        rot=np.asarray(geo["rotations"][w])[:3,:3]
        v,f=K.G.mesh_arrays(kit[w][0]["m"])
        v=v@rot.T
        floor=v[:,2].min()
        v[:,2]-=floor
        m=K.G.from_arrays(v,f)
        start,=D.starts(m,6.)
        assert start["z_mid"]==.5
        m+=D.M.extrude(start["cs"].offset(D.BUF,D.G.md.JoinType.Round),start["z_mid"]+D.LH/2+.10)
        assert not D.starts(m,6.)
        v,f=K.G.mesh_arrays(m)
        v[:,2]+=floor
        bed=v@rot*1.25@np.asarray(q["rot"]).T+q["offset"]
        mesh[w]={next(iter(old[w])):(bed,f)}
    target=ref/"d3.3mf"
    X.swap_meshes(src,target,3,mesh)
    return target


def masks(ref,base):
    B.MESHES=base
    B.SRC=ref/"p3base.3mf"
    target=ref/"d3.3mf"
    if not target.exists(): target=underside(ref)
    path=ref/"d3zone.json"
    if not path.exists():
        zones=B.cad_diff_zone(B.SRC,target)
        path.write_text(json.dumps({k:g.wkb_hex for k,g in zones.items()}))
    py=ref/"root.json"
    if not py.exists():
        py.write_text(json.dumps({k:g.wkb_hex for k,g in B.pylon_root_footprints().items()}))
    read=lambda p:{k:sh.from_wkb(g) for k,g in json.loads(p.read_text()).items()}
    return read(path),B.mortise_footprints(),read(py)


def supported(S,log):
    """Classify only the sacrificial beads, keeping real z/h/E/XY.
    C30 G5-WIN counts a gap of one course for support, not for model.
    """
    from c32tongue import bars
    masks=bars(S,log)
    keep=np.logical_or.reduce(list(masks.values()))
    R=dict(S)
    R["feat"]=S["feat"].copy()
    R["feat"][keep]=len(S["feats"])
    R["feats"]=S["feats"]+["Support interface"]
    f=B.curl_measure(R,B.ZONE_COURSES)
    for z,t in f.items():
        for w,m in masks.items():
            eligible=m&(R["ztop"]<z)&(R["ztop"]>=z-.24-B.P.sup_back(.24)-1e-4)
            if eligible.any():
                cap=R["ztop"][eligible].max()
                t["_prev"][w]|=B.P.capsule_union(R,eligible&(R["ztop"]==cap))
    return f,keep


def run(out,ref,base,am6=None):
    zones,mort,root=masks(ref,base)
    ok=True
    text=[]
    def gate(n,test,bad,info):
        nonlocal ok
        ok &= bool(test and not bad)
        line=f'GATE G-B8 {n} {"PASS" if test else "FAIL"} / {"CONTROL BROKEN" if bad else "NEGATIVE CONTROL OK"}: {info}'
        print(line,flush=True)
        text.append(line)
        ((am6 or out)/"fb1.txt").write_text("\n".join(text)+"\n")
    log=json.loads((out/"air/slice_c31.json").read_text())
    original=out.parent/"air9"
    am4=os.environ.get("C33_FROZEN")
    for p,t,m,c in ((1,39300 if am4 else 38400,285,199),(3,22500,128,125)):
        path=out/f"air/p{p}.gcode.3mf"
        if p==1 and not path.exists(): path=original/"air/p1.gcode.3mf"
        cost=L.plate_costs(path)[p]
        # The seeded count includes the extra initial selection on a
        # multicolour plate. Do not apply the AM7 raft caps to FB1.
        cap=lambda d:d["seconds"]<=t and d["grams"]<=m and d["changes"]+1<=c
        gate(f"P{p} cap",cap(cost),cap(dict(cost,changes=c+2)),
             f'{cost["hms"]}/{cost["grams"]}/{cost["changes"]+1} seeded (limit {c}), SHA {B.sha(path)}; over by 3')
        if p==1:
            prior=L.plate_costs(original/"air/p1.gcode.3mf")[1]
            gate("AM18 P1",cap(cost),prior["changes"]+1<=190,
                 f'{cost["changes"]+1} seeded vs 199; air9 {prior["changes"]+1} vs old 190')
        if p==3 and log.get("bar"):
            gate("AM17 P3",cost["changes"]+1<=104,cost["changes"]+3<=104,
                 f'{cost["changes"]+1} seeded vs 104; add 2')
    good,info=B.zone_legit(zones,mort)
    gate("ZONE geometry (regenerated D3)",good,B.zone_legit({k:g.buffer(2.) for k,g in zones.items()},mort)[0],
         f"{info}; dilation 2 per side")
    for tag,path in (("6118e3d",ref/"pristine.3mf"),("FB1",out/"air/p3.gcode.3mf")):
        raw=B.P.load(path,3)
        S=B.wing_set(B._shift_y(raw,2.50))
        if tag=="FB1" and log.get("bar"):
            f,keep=supported(S,log)
            faults=[]
            for U in (B.subset(S,~keep),B.wing_set(B._shift_y(B.P.load(original/"air/p3.gcode.3mf",3),2.50))):
                fault=B.curl_v2(B.curl_measure(U,[.92]),U,zones)[.92]
                faults.append((fault["n_floating"],fault["worst_floating"]))
            gate("AM17 bar removed",faults[1][0]==8 and round(faults[1][1],2)==42.33,
                 any(n==0 or r<=.5 for n,r in faults),f'floating, worst: deleted roads / re-sliced air9 {faults}')
        else:
            f=B.curl_measure(S,B.ZONE_COURSES)
        m={k:f[k] for k in B.CURL_ARCH_C31}
        cr=B.curl_v2(m,S,zones)
        for k,b in cr.items():
            if am6 and tag=="FB1" and k==.92:
                from c32gap import am24
                recipe=log.get("p3_recipe",{}).get("recipe")
                modelled_step=recipe in ("F3","FB1")
                tower=recipe in ("F1prime","FB1")
                assert faults[1][0]==8 and all(bool(v.get("enforcer"))==(bool(am4) and not modelled_step)
                    and v["top"]==(.92 if tower else .44) and (not modelled_step or v["step_top"]==(.92 if tower else .68))
                    for v in log["bar"].values())
                if am4 and b["n_floating"]==0:
                    # Do NOT require a defect. Enforce original zero-floater
                    # CURL here; exercise the exception and its controls
                    # separately on the real one-floater FB2 reference.
                    verdict,detail=B.curl_verdict(b,k,B.CURL_ARCH_C31)
                    moved=B.curl_offset_worst(S,cr,k,"Outer wall",.30)
                    gate("FB1 CURL R-C33-P3GAP unused",verdict,
                         B.curl_verdict(moved,k,B.CURL_ARCH_C31)[0] or
                         B.curl_verdict(fault,k,B.CURL_ARCH_C31)[0],detail+"; +.30 / no support")
                    from c32gap import read
                    archived,recipe,_,sha=read(out.parent/"air11")
                    previous=B.wing_set(B._shift_y(archived,2.50))
                    sample=B.curl_v2({k:supported(previous,recipe)[0][k]},previous,zones)
                    am24(archived,recipe,sample[k],B.curl_offset_worst(previous,sample,k,"Outer wall",.30),
                         fault,lambda n,*args:gate("air11 "+sha[:10]+" "+n,*args))
                else:
                    am24(raw,log,b,B.curl_offset_worst(S,cr,k,"Outer wall",.30),fault,gate)
                continue
            q,detail=B.curl_verdict(b,k,B.CURL_ARCH_C31)
            bad=B.curl_verdict(B.curl_offset_worst(S,cr,k,"Outer wall",.30),k,B.CURL_ARCH_C31)[0]
            gate(f"{tag} CURL",q,bad,detail+"; wall moved .30")
        passed,detail=B.curl_len_verdict(cr)
        gate(f"{tag} CURL-LEN",passed,B.curl_len_verdict(B.curl_v2(m,S,zones,rule="drop"))[0],detail+"; whole-run drop")
        rows=B.zone_rows(f,S,zones)
        fl=next(r for r in rows if r["wing"]=="Wing_L" and not r["anchored"] and r["run"]>.42)
        ctr=min((g.centroid for _,g in mort["Wing_L"]),key=lambda g:g.distance(sh.multipoints(fl["pts"]).centroid))
        faults=dict(a=rows+[dict(fl,run=9.)],b=rows+[dict(fl,z=1.16)],
                    c=rows+[dict(fl,pts=fl["pts"]-fl["pts"].mean(axis=0)+[ctr.x,ctr.y])],
                    d=rows,e=rows+[dict(fl,anchored=True,le=False,run=20.,run_in=20.)])
        for k,(test,ev) in B.zone_verdict(rows,mort,root).items():
            py={w:affinity.translate(g,3.) for w,g in root.items()} if k=="d" else root
            fault=B.zone_verdict(faults[k],mort,py)[k][0]
            if k=="d": ev={n:v for n,v in ev.items() if n!="rows"}
            why=dict(a="9 mm floater",b="floater at 1.16",c="mortise centre",d="root shifted 3 mm",e="20 mm non-LE wall")
            gate(f"{tag} Z-{k}",test,fault,f'{ev}; {why[k]}')
    assert ok


if __name__=="__main__":
    run(*map(Path,sys.argv[1:]))
