"""A1..A6 for C32. Reconstruct the roads from the slices, not STL sections.

Arguments: HOSTS RUN4-NEGATIVE PLATE [PLATE ...]. Use upright_travel.py first.
"""
import json
import math
import os
import sys
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.affinity import translate
from shapely.geometry import Point, LineString, Polygon, box
import trimesh

kit=Path(sys.argv[1]).resolve()
lowered=json.loads((kit/"geometry.json").read_text())["c32_wing"]
assert lowered==(os.environ.get("C32_WING","0")!="0")
wing_seat=20.92533 if lowered else 24.12533
wing_compression=20.68 if lowered else 23.88
os.environ.update(C31_K="1.25",C31_BASE_GEO=str(kit/"geometry.json"))
import upright_paths as P
import c31p5g as Q
import c31hostfit as H
import c31stance as C
import c31m3f as X
import c31pack as PK
from upright_check import wall
import c32live as live

ref=Path(sys.argv[2])
frozen="e43259f3dbbd478e48789fc91057b4ae8b74f04ee89ddfb845ef13d6b35af0a9"
lines=[]


def gate(label,ok,fault_passes,evidence):
    status="PASS" if ok else "FAIL"
    neg="CONTROL BROKEN" if fault_passes else "NEGATIVE CONTROL OK"
    line=f"GATE {label} {status} / {neg}: {evidence}"
    print(line,flush=True)
    lines.append(line)


def roads(root,meta,r):
    objects={}
    for name,p in meta["objects"].items():
        ids=[i for i,n in r["names"].items() if n==name]
        assert len(ids)==1
        objects[name]=Q.Obj(name,dict(kind="truck",bed_offset=p["offset"],volumes={}),ids)
    if meta["colour"]:
        for n,p in json.loads((root/"nose.json").read_text()).items():
            objects[n]=Q.Obj(n,p,[i for i,k in r["names"].items() if k==n])
    assert set(objects)==set(v for v in r["names"].values() if v)
    cad={k:Q.Cad(v) for k,v in Q.cad_parts(root/"upright.gcode.3mf",1).items()}
    runs=Q.runs_tools(r,objects.values())
    tips,bridges,res=Q.tips_gate(r,objects,runs,str(root),frames=False,cads=cad)
    gaps=[x for name,o in objects.items() for x in Q.intgap_meas(r,o,res[name]["intgap_runs"],cad[name])]
    rr=sum(runs.values(),[])
    v=P.P.run_verdict(rr,max_run=6.)
    if r["stock"].any():
        aux=P.P.run_verdict(P.P.unbacked_runs(r,r["stock"]),max_run=6.)
        assert aux["ok"],aux
        units={name:{k:v for k,v in row.items() if k!="intgap_runs"} for name,row in res.items()}
        (root/"roadcheck.json").write_text(json.dumps(dict(live.T.binding(root),units=units),indent=1))
    return gaps,v,tips and bridges and v["ok"] and not any(x["white_free"] or x["tyre_free"] for x in res.values())


def bridge(bite,length):
    a=P.P._synthetic([(.2,.2,.42,0,0,0,1),(.2,.2,.42,length,0,length,1),
                      (.36,.16,.42,0,.5,length-.42+bite,.5)])
    a["feats"]=["Bridge"]
    r,=P.P.unbacked_runs(a,a["ztop"]>.2)
    return r["anchored_both"] and r["run"]<=6.,r["run"]


def net(poly,trim=0.):
    # Retract each OUTER face, including its rounded ends, at every
    # transverse station. The inner boundary of the bore stays fixed.
    return [poly.intersection(box(min(0,sg*3),-2,max(0,sg*3),2)).intersection(
        translate(poly,xoff=-sg*trim)).area for sg in (-1,1)]


def net_ok(q):
    return min(q)>=1. and sum(q)>=2.


def strap(l,span):
    core=box(-.65,-span,.65,span)
    n=0
    for z in sorted(l):
        if abs(z-min(l)-n*.16)>1e-6: break
        if not l[z].covers(core): break
        n+=1
    return n,round(n*.16,4)


def strap_section(leg):
    """AM45: full u × v rectangle on each course, plus the connected
    transverse breadth through the centre at seven u stations per course.
    A centre gap must never be counted as structural breadth.
    """
    widths=[]
    for z in sorted(leg)[:4]:
        for u in np.linspace(-.65,.65,7):
            cut=leg[z].intersection(LineString([(u,-2.),(u,2.)]))
            widths.append(next((q.length for q in sh.get_parts(cut) if q.covers(Point(u,0.))),0.))
    b=min(widths,default=0.)
    # Count continuous layers in the actual section, up to the AM12
    # working width. A narrow four-layer fault still has h=.64.
    n,h=strap(leg,min(.58,b/2)) if b else (0,0.)
    stress=6*1.08/(b*h*h) if b*h>0 else math.inf
    return dict(courses=n,h=h,b=b,stress=stress,ok=n>=4 and h>=.64 and b>=1.16 and stress<=15.)


def am45(r,name,p):
    (leg,_),_,_,_=P.sections(r,name,p,caps=64)
    actual=strap_section(leg)
    # Restrict the working rectangle for the breadth fault, without
    # changing the four physical layers used to compute the stress.
    narrow=strap_section({z:q.intersection(box(-10,-.50,10,.50)) for z,q in leg.items()})
    cad=6*1.08/(1.16*.64**2)
    # A three-layer strap ends before the first open bore layer.
    thin=strap_section({z:leg[z] for z in sorted(leg)[:3]})
    gate(name+" AM45 strap",actual["ok"] and cad<=15 and narrow["b"]==1. and narrow["h"]==.64
         and narrow["stress"]>15 and thin["h"]==.48,thin["ok"] or narrow["ok"],
         f'central u 1.30 of 2.16, v ≥ 1.16 (|v| ≤ .58); {actual["courses"]} × .16 = {actual["h"]:.2f}; '
         f'b={actual["b"]:.6f} v, σ=6M/(b·h²) {actual["stress"]:.1f} MPa ≤ 15, M=1.08 N·mm; '
         f'CAD 1.16 → {cad:.1f}; v 1.00 → {narrow["stress"]:.1f} MPa, {thin["courses"]} courses → {thin["h"]:.2f}')
    return actual


def freefaces(l,cz):
    band={z:q for z,q in l.items() if z<=cz+1.08}
    edges=[]
    tests=[]
    for sign in (-1,1):
        edge=min((q.bounds[3] if sign==1 else -q.bounds[1]) for q in band.values())
        edges.append(edge)
        if edge<.62: return edges,0.,False
        end=min(.615,edge-.02)
        for x in np.unique(np.r_[np.arange(.58,end+1e-8,.005),end]):
            # Longitudinal section of every deposited slab. A missing
            # course opens the through-hole to the exterior (wall=0).
            tests.append(wall(P.pivot(l,sign*x),cz)[0])
    return edges,min(tests),min(tests)>0.


def ring(l,t,p):
    cz=p["pz"]+p["hp"]
    span=.58 if p.get("variant",{}).get("a2")==1 else .61
    z=min(z for z in l if z>=cz-.02)
    section=l[z]
    v=np.arange(-126,127)/200
    walls=np.array([wall(P.pivot(l,x),cz)[0] for x in v])
    leg=walls[abs(v)<=span].min()
    edges,edge,closed=freefaces(l,cz)
    receded={z:q.intersection(box(-10,-10,10,.585)) for z,q in l.items()}
    opened=dict(l)
    opened[z]=l[z].difference(box(.7,.58,3,.63))
    pin={z:g.intersection(box(-.80,-.90,.80,.90)) for z,g in t.items() if abs(z-cz)<.94}
    pin={z:g for z,g in pin.items() if not g.is_empty}
    first=min(pin)
    prev=max(z for z in t if z<first)
    seat=LineString([(0,-1.55),(0,1.55)])
    # True landing on the two adjacent cheeks at the first cross-pin course.
    overlap=seat.intersection(t[prev]).intersection(t[first])
    bite=min(overlap.intersection(box(-.1,a,.1,b)).length for a,b in [(-1.55,0),(0,1.55)])
    def core(truck):
        throat=box(-.5,-1.50,.5,1.50)
        run=peak=0
        for h in sorted(pin):
            run=run+1 if truck[h].covers(throat) else 0
            peak=max(peak,run)
        return peak
    def bearing(truck):
        # A connected pin spans both cheeks; clip its projected width
        # to the measured closed working band, not the nominal 1.28.
        return min((truck[z].intersection(box(-.8,-span,.8,span)).area
                    for z in sorted(pin,key=lambda z:abs(z-.08-cz))[:2]),default=0.)
    slit={z:g.difference(box(-.15,-1,.15,1)) if z<cz else g for z,g in l.items()}
    cut={z:g.difference(box(-.8,-.38,.8,.38)) for z,g in t.items()}
    raised={round(z+.48,4):g for z,g in pin.items()}
    courses=strap(l,span)
    omit=sorted(l)[:max(0,courses[0]-3)]
    return dict(net=net(section),slit_net=net(section.difference(box(0,-2,3,2))),
                strap=courses,thin=strap({z:g for z,g in l.items() if z not in omit},span),
                bearing=bearing(t),broken=bearing(cut),bite=bite,span=span,lig=leg,edge=edge,
                at61=walls[abs(v)==.61].min(),closed=closed and leg>0,core=core(t),cut=core(cut),
                vedge=edges,shrink=freefaces(receded,cz)[0],open=freefaces(opened,cz)[2],
                slit=wall(P.pivot(slit),cz)[0],gap=P.clearance(l,t)[0],raised=P.clearance(l,raised)[0])


def stock(l,t,s):
    v=P.support(l,t,s)
    levels=sorted(s)
    # Count connected stock volumes from the bed up. A forked cap on
    # a single bed pedestal is not a second removable part.
    linked=bool(levels and levels[0]==.2 and len(sh.get_parts(s[.2]))==1)
    for a,b in zip(levels,levels[1:]):
        linked &= all(q.intersection(s[a]).area>0 for q in sh.get_parts(s[b]))
    v["width"]=min((sh.minimum_rotated_rectangle(a).minimum_clearance for a in s.values()),default=0.)
    ok=linked and v["width"]>=.84 and v["coverage"]>=1-1e-8 and abs(v["gap"]-.16)<1e-6 and v["withdraw"]>=.17
    return ok,v


def fit(root,name,p):
    key="Gear_"+p["hand"]+"_"+p["fam"].title()
    m=trimesh.load(root/f"{name}_upright.stl")
    v=m.vertices-np.asarray(p["offset"])
    v[:,2]-=p["leg_shift"]
    if p["hand"]=="R": v[:,1]*=-1
    leg=H.C.place_unit(H.kern(v,m.faces if p["hand"]=="L" else m.faces[:,::-1]),key)
    assert leg.volume()>0.
    good=H.measure(key,leg,hosts)
    bad=H.measure(key,leg,hosts,dz=3.24,do_wall=False)
    return good,bad


def stance(travel,meta,patches):
    # The legacy kit reader looks for drilled holes in wire trucks.
    # Use the actual four printed tyre flats and the pin datum on each
    # upright unit; only the rigid nose is read from the kit STLs.
    nose,_=C.split_black(C.load_unit(kit,"Gear_Nose")[0])
    pts={k:tuple(t.bounds.mean(axis=0)[:2]) for k,t in
         zip(("NL","NR"),sorted(nose,key=lambda t:t.centroid[1]))}
    flats=[t.bounds[0,2]-C.TABLE for t in nose]
    for name,p in meta["objects"].items():
        u=H.C.unit_info("Gear_"+p["hand"]+"_"+p["fam"].title())
        fl=sh.get_parts(patches[name])
        y=.5*(min(f.bounds[1] for f in fl)+max(f.bounds[3] for f in fl))
        pts[p["fam"][0].upper()+p["hand"]]=(u["X"],u["Y"]+u["o"]*y)
        flats.extend([u["Z0"]-p["hp"]-C.TABLE for f in fl])
    flat_ok=lambda h:len(h)==18 and max(map(abs,h))<=.02
    gate("A5 flats",flat_ok(flats),flat_ok(flats[:-1]+[.1]),
         f'{len(flats)} actual contacts; max {max(map(abs,flats)):.7f}; one +.10')
    cap={k:travel[n]["level"]["float_mm"] for k,n in zip(("BL","BR","WL","WR"),("body_1","body_3","wing_2","wing_4"))}
    travel_min=min(h["level"]["down"]-h["level"]["up"] for k,h in travel.items() if "wing" in k)
    def table(k):
        return C.table(pts,k,travel_min,.05,210.36,pts["BR"][1],pts["WR"][1],C.wing_tip_y(kit))
    rows=table(cap)
    good=C.summary(rows)
    wrong=C.summary(table(dict(cap,WL=cap["WL"]-3.24,WR=cap["WR"]-3.24)))
    mismatch=C.summary(table(dict(cap,WL=cap["WL"]-.04,WR=cap["WR"]-.04)))
    level=C.solve(pts,cap,[0.]*5,210.36)
    gate("A5 stance",not good["fails"] and good["nose_gap_max"]<=.05 and good["tip_max"]<=4 and abs(level["pitch_deg"])<=.05,
         not wrong["fails"] or not mismatch["fails"],f'{good}; pitch {level["pitch_deg"]:.6f}, wing float −3.240 fails {wrong["fails"]}/32; −.040 {mismatch["fails"]}/32')
    return rows


def identity(root,meta):
    from manifold3d import Manifold,Mesh64,Error
    def normal(path):
        return Q.cad_parts(path/"upright.gcode.3mf",1)
    def solid(part):
        v,f=part
        m=Manifold(Mesh64(np.asarray(v,dtype="d"),np.asarray(f,dtype=np.uint64)))
        assert m.status()==Error.NoError and m.volume()>0
        return m
    mono=normal(root.parent/"pjt")
    col=normal(root)
    assert set(mono)==set(meta["objects"]) and set(col)-set(mono)=={"nose_Gear_Nose"}
    # Compare installed XYZ, not local coordinates or a possibly stale
    # trial offset. The old loose-leg row determines the C31c nose y.
    from scipy.spatial import cKDTree
    from c32base import BASE
    old=X.bed_parts(BASE/"Boeing747.gcode.3mf",5)["nose_Gear_Nose"]
    new=X.bed_parts(root/"upright.gcode.3mf",1)["nose_Gear_Nose"]
    assert len(old)==len(new)==2
    def err(dy):
        delta=[]
        for (v,f),(w,g) in zip(sorted(old.values(),key=lambda p:len(p[0])),sorted(new.values(),key=lambda p:len(p[0]))):
            assert v.shape==w.shape and f.shape==g.shape
            moved=w+[0,dy,0]
            delta.extend([cKDTree(v).query(moved)[0].max(),cKDTree(moved).query(v)[0].max()])
        return max(delta)
    gate("A5 nose P5 XY",err(0)<.00002,err(-3.24)<.00002,
         f'6118e3d P5 placed mesh worst {err(0):.8f}; a12 Y−3.24 {err(-3.24):.6f}')
    for name in mono:
        a,b,*su=map(solid,mono[name])
        w,c,d,*sc=map(solid,col[name])
        assert len(sc)==len(su)
        def measure(u):
            diffs=[a-u,u-a,b-c,c-b]
            assert all(m.status()==Error.NoError for m in diffs)
            return sum(abs(m.volume()) for m in diffs),abs((a.volume()+b.volume())/(u.volume()+c.volume())-1)
        diff,vol=measure(w+d)
        for qa,qb in zip(su,sc):
            diff+=abs((qa-qb).volume())+abs((qb-qa).volume())
        wrong=measure(w)[0]
        gate(name+" A6 meshes",diff<=.001 and vol<=.001,wrong<=.001,
             f'XOR {diff:.8f} mm³ ΔV {vol*100:.8f}%; insert deleted {wrong:.4f}')


def shoulder(root):
    def sizes(path):
        m=trimesh.load(path/"body_1_upright.stl")
        return np.array([np.ptp(trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,z]).reshape(-1,3)[:,:2],axis=0)
                         for z in (9.64,12.98,13.20)])
    lines.append("A1 side/front width Δ at z9.64/12.98/13.20 (mm): "+str((sizes(root)-sizes(ref)).round(5).tolist()))


def envelope(ref,old,new,neg,check):
    """AM29 S04: compare both shoulders in aircraft coordinates after cutting."""
    from c32base import TABLE
    for name,side in (("body_1","L"),("body_3","R")):
        def read(folder):
            return trimesh.load(next((folder/"stl").glob("Gear_"+side+"_Body_1*")))
        def local(folder):
            t=trimesh.load(folder/(name+"_upright.stl"))
            p=json.loads((folder/"trial.json").read_text())["objects"][name]
            anchor=json.loads((neg/"geometry.json").read_text())["c32_gear"]["Gear_"+side+"_Body"]["pivot"]
            t.vertices=(t.vertices-[*p["offset"][:2],p["leg_shift"]])*[-1,-1,1]+[*anchor[:2],TABLE]
            return t
        ms=[read(old),local(new),read(neg),local(ref)]
        z=np.concatenate([m.vertices[:,2]-TABLE for m in ms])
        z=np.unique(np.r_[np.arange(960,1351)/100,z-.00001,z+.00001])
        z=z[(z>=9.60)&(z<=13.50)]
        def bounds(m):
            e=m.vertices[m.edges_unique]
            out=[]
            for h in z+TABLE:
                a,b=e[(e[:,:,2].min(1)<=h)&(e[:,:,2].max(1)>=h)&(np.ptp(e[:,:,2],axis=1)>0)].transpose(1,0,2)
                v=a+(b-a)*((h-a[:,2])/(b[:,2]-a[:,2]))[:,None]
                out.append(np.r_[-v[:,:2].min(0),v[:,:2].max(0)])
            return np.array(out)
        base,actual,control,run4=map(bounds,ms)
        diff=(actual-base).max(0)
        bad=(control-base).max(0)
        web=abs((actual-run4)[z<=9.70]).max()
        check(f"S04 {side}",diff.max()<=.30 and web<=.02,bad.max()<=.30,
              f"9.60..13.50 step .01 + vertex limits n {len(z)} outward −X/−Y/+X/+Y {diff}; "
              f"FB1 web max outline Δ {web:.6f}; installed1 {bad}")


def proof(root):
    lines.clear()
    meta,r=P.read(root)
    # C09b: validate returns the live solve, never the cached record.
    travel=live.validate(root,meta,r,gate)
    assert set(travel)==set(meta["objects"]) and len(travel)==4
    colour=meta["colour"]
    tools=sorted(map(int,set(r["tool"][r["model"]])))
    assert tools==([0,3] if colour else [0])
    costs=meta["cost"]
    limit=(9000,36,55) if colour else (4500,15,0)
    counts=(costs["seconds"],costs["grams"],PK.seeded(costs)[0])
    cap=lambda costs:all(a<=b for a,b in zip(costs,limit))
    gate("A6 costs",cap(counts),cap([limit[0]+60,*counts[1:]]),
         f'{costs["hms"]}/{counts[1]}/{costs["changes"]} J7/{counts[2]} seeded tools {tools} SHA {meta["sha256"]}; +1 min over cap')
    shoulder(root)
    if meta["objects"]["body_1"]["variant"]["a1"]:
        envelope(ref,ref.parent/"b0",root,ref.parent/"installed1",gate)
    if colour: identity(root,meta)
    g,v,roads_ok=roads(root,meta,r)
    per_unit=live.T.bound(root,live.read(root/"roadcheck.json"))
    assert len(per_unit)==4+int(colour) and P.P.BITE==.03
    for n,q in per_unit.items():
        def anchored(q):
            return (q["ok_tips"] and q["ok_bridge"] and q["span_max"]<=6. and
                    not any(q[k] for k in ("white_free","tyre_free","intgap","bridge_free")))
        gate(n+" AM44 A1/Z10",anchored(q),anchored(dict(q,span_max=6.1)) or anchored(dict(q,intgap=1)),
             f'intgap {q["intgap"]} free {q["bridge_free"]}, anchored {q["anchored"]}, span {q["span_max"]}, bite {P.P.BITE}; 6.1 / one gap')
    gate("A1 H5 BEAD-INTGAP",all(x["ok"] for x in g),all(x["ok"] for x in oldg),
         f'{[(x["width"],x["length"]) for x in g]} run4 {[(x["width"],x["length"]) for x in oldg]}')
    assert bridge(.05,5.)[0]
    gate("A5 Z10",roads_ok,bridge(.01,5.)[0] or bridge(.05,7.)[0],
         f'long {v["n_long"]}, floating {v["n_floating"]}, tips {v["n_end_tip"]}, max {v["worst_run"]}; .01 bite / {bridge(.05,7.)[1]} span')
    out={}
    patches={}
    for name,p in meta["objects"].items():
        body=p["fam"]=="body"
        (l,t),s,local,model=P.sections(r,name,p)
        h=travel[name]
        lv=h["level"]
        m=out[name]=ring(l,t,p)
        m["am45"]=am45(r,name,p)
        ok,st=stock(l,t,s)
        gate(name+" A2a",m["bearing"]>=1 and m["bite"]>=.10,m["broken"]>=1,
             f'area {m["bearing"]:.5f}, cheek bite {m["bite"]:.5f}; cut {m["broken"]:.5f}')
        gate(name+" A2b",net_ok(m["net"]),net_ok(oldtrim[name]) or net_ok(m["slit_net"]),
             f'sides {np.round(m["net"],5)} sum {sum(m["net"]):.5f}; run4 −.10 {np.round(oldtrim[name],5)} / slit {np.round(m["slit_net"],5)}')
        gate(name+" A2c",m["strap"][0]>=4 and m["strap"][1]>=.64,m["thin"][0]>=4,
             f'1.30 u x {2*m["span"]:.2f} v: {m["strap"]}; reduced to 3 {m["thin"]}')
        gate(name+" A2d",m["lig"]>=.45 and m["edge"]>=.25 and min(m["vedge"])>=.62 and m["closed"],
             old61>=.45 or min(m["shrink"])>=.62 or m["open"],
             f'±{m["span"]} {m["lig"]:.6f}, edges {m["vedge"]}, .005 stations to edge−.02 (max .615) {m["edge"]:.6f}; run4 ±.61 {old61:.6f}, shrink {m["shrink"]}, open .05 closed={m["open"]}')
        gate(name+" A2e/A5",m["closed"] and m["core"]>=6 and m["gap"]>=.20,
             m["slit"]>0 or m["cut"]>=6 or m["raised"]>=.20,
             f'gap {m["gap"]:.6f}, core courses {m["core"]}; slit {m["slit"]}, cut {m["cut"]}, +.48 gap {m["raised"]:.6f}')
        top=max(s)
        first=l[min(l)]
        thin={**s,top:s[top].intersection(box(-20,-20,.88*first.bounds[2],20))}
        fused={**s,round(top+.16,4):s[top]}
        two={**s,.2:s[.2].union(box(9,-1,10,1))}
        bad=[stock(l,t,mut)[0] for mut in ({},{**s,.2:s[.2].union(t[.2])},fused,two,thin)]
        gate(name+" A5 stock",ok,any(bad),
             f'top {top}, coverage {st["coverage"]:.9f}, gap {st["gap"]:.5f}, width {st["width"]:.4f}, withdraw {st["withdraw"]:.6f}; absent / trapped / fused / two / trimmed {stock(l,t,thin)[1]["coverage"]:.5f}')
        limit=.75 if body and p["variant"]["a3"]!=2 else .70
        gate(name+" A3",lv["loaded_eye_ground"]>=limit,oldlevel>=limit or primary>=limit,
             f'{lv["loaded_eye_ground"]:.6f} vs {limit}; run4 {oldlevel:.6f}, original primary {primary:.6f}')
        seat=lv["loaded_limit"]
        compression=14.12 if body else wing_compression
        gate(name+" A5 seat",abs(seat-compression)<=.01 and
             (body or (abs(lv["target"]-wing_seat)<.00001 and abs(lv["float_mm"]-.2453)<=.01)),
             abs(seat+3.24-compression)<=.01,
             f'target {lv["target"]:.6f}, compression {seat:.6f}, residual {lv["float_mm"]:.6f}; +3.24 seat {seat+3.24:.6f}')
        rise,fall=(9.05,10.95) if body else (51.,55.)
        climb=h["climb"]
        down=h["level_stop"]
        ray=[v["angle"] for k,v in h.items() if k.startswith("ray") and k.endswith("/1")]
        reverse=[v["angle"] for k,v in h.items() if k.startswith("ray") and k.endswith("/-1")]
        assert len(ray)==len(reverse)==3
        hit=[v["rect"] for k,v in h.items() if k.endswith(",1")]
        arm=min(math.hypot(abs(q[4])-q[6],abs(q[5])-q[7]) for q in hit)
        if body:
            widths=[]
            for z,q in t.items():
                if 5.32<=z<=7.23:
                    post=q.intersection(box(1.8,-.9,2.9,.9))
                    widths.append(post.bounds[3]-post.bounds[1])
            ok_width=lambda widths:len(widths)>0 and min(widths)>0 and max(widths)<=.80
            gate(name+" A4 positioner",ok_width(widths),ok_width([w+.20 for w in widths]),
                 f'deposited max {max(widths):.6f}, limit .80; +.20 {max(widths)+.2:.6f}')
        def sweep_ok(c,d):
            lo,hi=(-13.95,-3.05) if body else (-14.,-3.)
            return rise<=min(c) and max(c)<=fall and lo<=min(d) and max(d)<=hi
        gate(name+" A4",sweep_ok(climb,down) and (not body or arm>=4.),
             sweep_ok(oldstop["climb"],oldstop["level_stop"]) or
             any(abs(h["control"+str(k)]-h[f"0.00,0.00,{k}"]["angle"])<.49999 for k in (-1,1)),
             f'climb {climb}, down {down}, min arm {arm:.4f}; run4 body {oldstop["climb"]}/{oldstop["level_stop"]}, both stop deletions +.50')
        limit=-14 if body else -14.25
        amin,amax=(9.,11.) if body else (51.,55.)
        gate(name+" A5 stand",amin<=min(ray) and max(ray)<=amax and min(reverse)>=limit and max(reverse)<=-3,
             amin<=oldstop["stand1"]["angle"]<=amax or (not body and h["ray_control"]>=limit),
             f'+15 climb {np.round(ray,4)}, reverse report {np.round(reverse,4)}; run4 {oldstop["stand1"]["angle"]:.4f}, delete {min(reverse)-.5:.5f}')
        _,cg,tm=P.mass(t,local,model,p)
        _,_,lm=P.mass(l,local,model,p)
        angles=np.radians([0.,25.] if body else [0.,53.,68.,69.5,70.27])
        def lever(c):
            a=-c[0]*np.cos(angles)+c[2]*np.sin(angles)
            return min(a[:3])>=1.41 and min(a)>=1.30,a
        footprints=len(sh.get_parts(t[.2]))
        patches[name]=t[.2]
        gate(name+" A5 deposits",not (tm&lm).any() and not (model&~(tm|lm)).any() and footprints==4 and lever(cg)[0],
             lever([0.,0.,0.])[0] or len(sh.get_parts(t[.2])[1:])==4,
             f'2 components, {footprints} flats, levers {lever(cg)[1].round(4)}; balanced / missing flat')
        good,bad=fit(root,name,p)
        def seated(d):
            return d["static"]<5e-7 and d["insert"]<5e-7 and abs(d["contact"]/8.3983-1)<=.01 and d["seat_plane_ok"]
        gate(name+" A5 host",seated(good),seated(bad),
             f'static {good["static"]:.6f}, insert {good["insert"]:.6f}, contact {good["contact"]:.6f}; +3.24 {bad["static"]:.5f}')
    rows=stance(travel,meta,patches)
    evidence=dict(live.T.binding(root),units=out,stance=rows)
    live.stance_gate(root,evidence,rows,gate)
    lines.append("P5 drilled eye wall: N/A – printed pin, C32 A2")
    (root/"c32a.json").write_text(json.dumps(evidence,indent=2))
    (root/"gates.txt").write_text("\n".join(lines)+"\n")
    return all("PASS / NEGATIVE CONTROL OK" in x for x in lines if x.startswith("GATE"))


if __name__=="__main__":
    hosts,_=H.host_bodies(kit)
    meta,r=P.read(ref)
    assert meta["sha256"]==frozen
    oldg=roads(ref,meta,r)[0]
    oldstop=json.loads((ref/"travel.json").read_text())["body_1"]
    oldlevel=oldstop["level"]["loaded_eye_ground"]
    primary=json.loads((ref.parent/"a1/pjt/travel.json").read_text())["body_1"]["level"]["loaded_eye_ground"]
    oldtrim={}
    for name,p in meta["objects"].items():
        (l,t),s,_,_=P.sections(r,name,p)
        z=min(z for z in l if z>=p["pz"]+p["hp"]-.02)
        oldtrim[name]=net(l[z],.10)
        if name=="wing_2": old61=ring(l,t,p)["at61"]
    assert all([proof(Path(path)) for path in sys.argv[3:]])
