"""C35 G2–6: width-true deposited geometry and actual stream headers.
Run `python c35paths.py OUT {cost|seam|belly|skinR|skinL|bridgeR|bridgeL|fitR|fitL|paired}`.
Run paired after bridgeR and bridgeL on L4. A failed
module writes its witnesses and exits nonzero. L4.3 permits a separate,
explicitly flagged run 3 shave fallback, never a failed L4 stream.
"""
from pathlib import Path
import hashlib
import json
import sys
import zipfile

import numpy as np
import shapely as sh
from shapely import affinity

from c35pack import (BASE, FORE, FROZEN, HANDS, LIMITS, PLATES, TABLE, WINGS,
                     CFG, SET, PROFILE, ET, cli, old, pose, project, read, sha, grid, engine_frame)
import c30paths as P
from c35wing import frame, key_frame, XC, S0, HX, HE, DEPTH
import c35wing as W

lines=[]
results={}
HELD={"P1":"90694a13aeb1b762f60f9b21582921fb073a0a38a0abe639d6b698206fd64a72",
      "PE":"bea06dabb028c1b9f8245f40b04510609a698031426f6fe3f6faab344c1337ef",
      "PB-C35":"9fd296f0ec277d7381d8e92aeed2e671661d93825648756cf791fdacc20d0f09"}
L3_WINGS={"PW-R":"e85dea6694e30cf50e0c3f43f29295bb9756d869d66db48a6e5aeaf2b1c7348d",
          "PW-L":"6440b8cc1333fd93afc1f6669afd2a953e8fb73e52ba9536a59ed15f07de2498"}


def gate(label,ok,negative,msg):
    line=(f"GATE {label} {'PASS' if ok else 'FAIL'} / "
          f"{'CONTROL BROKEN' if negative else 'NEGATIVE CONTROL OK'}: {msg}")
    print(line,flush=True)
    lines.append(line)


def selected(out,name):
    d=project(out,name,"fallback")
    if not (d/"cost.json").exists():
        d=project(out,name,"primary")
    f=d/"sliced.3mf"
    assert sha(f)==read(d/"cost.json")["archive"]
    return f


def model(r,name=None):
    m=(~P.feat_mask(r,P.SKIP_TEST))&(r["feat"]>=0)&(np.hypot(r["x0"]-r["x1"],r["y0"]-r["y1"])>1e-5)
    if name and any(r["names"].values()):
        i,=[i for i,v in r["names"].items() if v==name]
        m&=r["obj"]==i
    return m


def costs(out):
    refs=read(BASE/"data/pack_manifest.json")["plates"]
    def digest(b):
        return hashlib.sha256(b).hexdigest()
    def row(b):
        p=cli.header(b.decode())
        assert p["sha256"]==digest(b)
        return dict(seconds=p["seconds"],grams=p["grams"],changes=p["changes"],
                    seeded=p["changes"]+int(sum(q>0 for q in p["slots"])>1),sha256=p["sha256"])
    rows={}
    with zipfile.ZipFile(FROZEN) as z:
        for i,label in [(2,"P2"),(4,"P4"),(5,"P5"),(6,"PJ-T32"),(7,"PJ-S31")]:
            b=z.read(f"Metadata/plate_{i}.gcode")
            rows[label]=row(b)
            pin=refs[str(i)]["sha256"]
            gate("G6 "+label,digest(b)==pin,digest(b[:-1]+bytes([b[-1]^1]))==pin,
                 f"{pin}; single byte changed")
    for name in PLATES:
        with zipfile.ZipFile(selected(out,name)) as z:
            b=z.read("Metadata/plate_1.gcode")
            rows[name]=row(b)
            if name in HELD:
                pin=HELD[name]
                gate("G6 held "+name,digest(b)==pin,digest(b[:-1]+bytes([b[-1]^1]))==pin,
                     f"{pin}; single byte changed")
    kit=("P1","P2",*WINGS,"PE","P4","P5")
    rows["kit"]={key:round(sum(rows[i][key] for i in kit),2) for key in ("seconds","grams","changes","seeded")}
    for name,caps in LIMITS.items():
        p=rows[name]
        a=(p["seconds"],p["grams"],p["seeded"])
        def fits(bounds):
            return all(x<=y for x,y in zip(a,bounds))
        faults=[fits(np.subtract(a,step)) for step in np.diag([1.,.01,1.])]
        gate(f"G6 {name}",fits(caps),any(faults),f"{cli.hms(a[0])} / {a[1]:.2f} g / {a[2]} seeded "
             f"({p['changes']} changes); limits {caps}; observed minus 1s/.01g/1 seed")
    results.update(costs=rows)


def lift(r):
    m=model(r)
    low=min(r["ztop"][m])
    return float(low-np.median(r["h"][m&(r["ztop"]==low)]))


def upright(r,part=FORE):
    rot,off=old.frame(part)
    for k in "01":
        a=(np.c_[r["x"+k],r["y"+k]]-off[:2])@rot[:2,:2]
        r["x"+k],r["y"+k]=a.T
    return [0.,0.,off[2]]


def seam(out):
    import proof_gates as Q
    Q.zshift=lift
    Q.model_mask=model
    Q.KEY_INV=(6,68)
    a=P.load(selected(out,"P1"))
    b=P.load(FROZEN,2)
    f,t=FORE,"Fuselage_Aft"
    d,e=upright(a),upright(b,t)
    receiver=Q.key_measure(b,None,t,None,e)
    k=Q.key_measure(a,f,None,d,None)
    k.update(receiver)
    inv=Q.clearance_verdict(k,lo=.10)
    def accepts(u,v):
        bins=u["support_bins"]
        return ((bins==[1]*10 or (bins==[1]*9+[0] and u["support_contact_hw"]>=.40))
                and u["support_bins_min"]==min(bins) and u["support_contact_hw"]<=.55
                and u["support_contact_area"]>0 and u["support_maxgap"]<=1.50
                and u["support_overlap_male"]==u["support_butt_area"]==u["support_above_bottom"]==0
                and v["ok"] and v["n"]==v["n_exp"]==816 and v["min"]>=.10 and v["max"]<=.15
                and round(u["engagement"],3)==18.695 and round(u["pocket_depth"]-u["male_len"],3)==1.007)
    # Isolate each fault from any unrelated failure of the candidate.
    base=P.load(FROZEN,1)
    df=upright(base)
    ref=Q.key_measure(base,f,None,df,None)
    ref.update(receiver)
    ref_inv=Q.clearance_verdict(ref,lo=.10)
    no_support=Q.support_contact(base,model(base,f),df,lift(base),drop_support=True)
    missing=dict(ref)
    missing["male_w"]=ref["male_w"].copy()
    missing["male_w"].pop((1.,min(z for x,z in ref["male_w"] if abs(z-Q.G.KEY_Z)<1.)))
    miss=Q.clearance_verdict(missing,lo=.10)
    neg=(accepts({**ref,**no_support},ref_inv) or accepts(ref,miss) or
         accepts(dict(ref,support_contact_hw=.61),ref_inv) or
         accepts(ref,dict(ref_inv,min=.09)))
    gate("G6 J1 C34 baseline",accepts(ref,ref_inv),neg,
         f"{Q.clearance_msg(ref_inv)}, {Q.sup_msg(ref)}; drop support, "
         f"missing pair {miss['n']} sides, half-width .61, clearance .09")
    l2=P.load(selected(out.parent/"run2","P1"))
    last=Q.key_measure(l2,f,None,upright(l2),None)
    last.update(receiver)
    last_inv=Q.clearance_verdict(last,lo=.10)
    assert last_inv["courses"]==67 and last_inv["n"]==804 and last_inv["min"]==.0606
    gate("G6 J1 R-C34-KEYEND",accepts(k,inv),neg or accepts(last,last_inv),
         f"{Q.sup_msg(k)}, bins {k['support_bins']}, {Q.clearance_msg(inv)}, "
         f"engagement {k['engagement']}, spare {k['pocket_depth']-k['male_len']:.4f}; "
         f"run2 {last_inv['courses']} courses, {last_inv['n']} sides min {last_inv['min']}")
    results.update(key={a:b for a,b in k.items() if a not in ("_ctx","rec","male_w","slabs")},inventory=inv,
                   control=ref_inv)


def xy(r,i):
    return np.stack([np.c_[r["x"+k][i],r["y"+k][i]] for k in "01"],axis=1)


def radii(r,i):
    w=r["w"][i]
    assert np.all(np.isfinite(w)) and np.min(w,initial=.42)>0
    return w*.5


def groups(r,mask):
    ids=np.flatnonzero(mask)
    if not len(ids):
        return {}
    z=np.round(r["ztop"][ids],5)
    order=np.argsort(z,kind="stable")
    return {float(r["ztop"][part[0]].round(5)):part
            for part in np.split(ids[order],np.flatnonzero(np.diff(z[order]))+1)}


def capsule(r,idx,quad=8):
    if not len(idx):
        return sh.Polygon()
    return sh.union_all(sh.buffer(sh.linestrings(xy(r,idx)),radii(r,idx),quad_segs=quad))


def cross_sections(r,idx):
    """Group by deposited cross-section, not the median over different
    widths/heights (a .40 bridge and a .19 wall can share nozzle Z)."""
    for h in np.unique(r["h"][idx]):
        yield float(h),idx[r["h"][idx]==h]


def touching(r,top,lower,dz):
    # Rounded-rectangle extrusions: the core is a horizontal capsule
    # of radius (w-h)/2 swept by a sphere of radius h/2. At vertical
    # centre separation D, the available lateral reach of the two
    # spherical sweeps is sqrt(((h1+h2)/2)^2-D^2), zero at shared Z.
    # Split this reach in proportion to radii to obtain the actual
    # pair contact plane, not an intersection of mid-slab silhouettes.
    parts=[]
    for a,i in cross_sections(r,top):
        for b,j in cross_sections(r,lower):
            center=dz-(a-b)/2.
            half=(a+b)/2.
            if abs(center)>half+1e-7: continue
            scale=np.sqrt(max(0.,1.-(center/half)**2))
            def section(ids,h):
                rad=np.maximum(0.,radii(r,ids)-h/2.)+scale*h/2.
                axes=sh.linestrings(xy(r,ids))
                return sh.union_all(np.where(rad>0,sh.buffer(axes,rad,quad_segs=64),axes))
            parts.append(section(i,a).intersection(section(j,b)))
    return sh.union_all(parts)


def settings(path,spacing_fault=False):
    """All process and filament bytes, plus per-object overrides.
    Object identity, meshes, face counts, modifiers and total height
    belong to the object list, not the common print recipe."""
    src=path.parent/"input.3mf"
    assert sha(src)==read(path.parent/"recipe.json")["project"]
    with zipfile.ZipFile(src) as z:
        cfg=ET.fromstring(z.read(CFG))
        obj,=cfg.findall("object")
        if spacing_fault:
            item=obj.find("metadata[@key='support_interface_spacing']")
            assert item.get("value")=="0"
            item.set("value","0.20")
        meta=[ET.tostring(e) for e in obj.findall("metadata") if e.get("key") not in (None,"name")]
        plate=[ET.tostring(e) for e in cfg.find("plate").findall("metadata")
               if e.get("key")!="plater_name"]
        profile=z.read(PROFILE).split(b";")
        return z.read(SET),meta,plate,profile[:-2],profile[-1]


def belly(out):
    a,b=[P.load(selected(out,k)) for k in ("P1","PB-C35")]
    c=P.load(FROZEN,1)
    def courses(r):
        heights=np.unique(np.round(r["ztop"][model(r)],5))
        z0=lift(r)
        assert abs(z0-.74)<.01
        tbl=heights-z0-old.frame(FORE)[1][2]-TABLE
        step=np.diff(np.r_[z0,heights])
        return heights,step[(tbl-step<22.)&(tbl>12.)]
    za,ha=courses(a)
    zb,hb=courses(b)
    zc,hc=courses(c)
    def fine(h):
        return len(h)>0 and max(h)<=.10+1e-6
    gate("G4 heights",fine(ha) and fine(hb),fine(hc) or fine(np.full_like(hb,.20)),
         f"max {max(ha):.5f}/{max(hb):.5f}, C34 {max(hc):.3f}, coupon .20")
    def equal(x,y):
        return len(x)==len(y)>0 and np.max(abs(x-y))<=.0005
    top=31+TABLE+old.frame(FORE)[1][2]+.74
    low=lambda z:z[z<=top+.0005]
    gate("G4 Z inventory",equal(low(za),low(zb)),equal(low(za),low(zb)+.02),
         f"coupon {len(low(zb))} model layers to Ztbl31, tolerance .0005; +.02")
    fore=selected(out,"P1")
    pb=selected(out,"PB-C35")
    s=settings(fore)
    gate("G4 recipe bytes",s==settings(pb),s==settings(pb,True),
         f"{len(s[0])} process/filament bytes, {len(s[1])} object overrides, plate map and profile; spacing 0→.20")
    btop,gstart,count,step=grid()
    finegrid=np.arange(1,101)*.1+.74
    expected=np.r_[finegrid,btop+step*np.arange(1,count+1),zc[zc>gstart+.0005]]
    last,_=courses(P.load(selected(out.parent/"run2","P1")))
    def high(z):
        return z[z>=gstart-.0005]
    gate("G6 P1 grid",equal(za,expected) and equal(high(za),high(zc)),
         equal(high(last),high(zc)),
         f"Zb {btop}, {count}×{step}, Zg {gstart}, {len(high(za))} tops on C34 grid "
         f"through {za[-1]}; L2 first {high(last)[0]}")
    # Bound the highest local tree in installed coordinates. Include
    # endpoints, width, and the lower face of each mating bevel.
    for label,r in (("P1",a),("PB",b)):
        tt=r["ztop"]-lift(r)-old.frame(FORE)[1][2]
        idx=np.flatnonzero(P.feat_mask(r,P.SUPPORT_FEATS))
        rot,off=old.frame(FORE)
        v=(xy(r,idx)-off[:2])@rot[:2,:2]
        rad=radii(r,idx)
        sel=(v[:,:,0].max(1)+rad>=130)&(v[:,:,0].min(1)-rad<=228)&(np.max(abs(v[:,:,1]),1)+rad>=21)
        top=max(tt[idx[sel]],default=0.)
        gate(f"G4 {label} face exclusion",top<17.46225,23.<17.46225,
             f"top tree Z {top:.5f} below lowest wing-root Z 17.46226; tenon support at Z23")
    results.update(za=za.tolist(),zb=zb.tolist(),zc=zc.tolist(),grid=grid())


def feature_boxes(side):
    # Installed coordinates of the post-cut key extrusions and actual
    # in-part socket, not the broad support exclusion boxes.
    rot,off=pose(side)
    features={}
    for name,x0,x1,y0,y1,z0,z1 in [
            ("gear",195.90564,200.89456,33.51534,36.71523,19.49629,23.05484),
            ("in",183.67964,192.60085,73.21791,78.03183,26.96915,29.13718),
            ("out",236.23524,245.15643,130.71771,135.53163,34.02475,36.19727)]:
        p=np.array([(x,HANDS[side]*y,z) for x in (x0,x1) for y in (y0,y1)
                    for z in (z0,z1)])@rot.T+off
        features[name]=(sh.box(*p[:,:2].min(0),*p[:,:2].max(0)),
                        p[:,2].min(),p[:,2].max(),p[[2,3,6,7],2].min())
    center=key_frame(side)[0]@rot.T+off
    features["pocket"]=(sh.box(center[0]-HX-.46,center[1]-4.,center[0]+HX+.46,center[1]+4.),
                        0.,4.46,3.11)
    return features


def skin_control():
    import zipfile
    with zipfile.ZipFile(FROZEN) as z:
        assert hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest().startswith("530928e7")
    r=P.load(FROZEN)
    upright(r)
    # All model deposits below each grey wing skin, no support counted
    # as model. Restrict the old job to the failed inboard wing field.
    t=groups(r,model(r))
    skin=P.feat_mask(r,["Outer wall","Overhang wall","Bridge","Bottom surface"])
    box=sh.union_all([sh.box(129,y,252,Y) for y,Y in ((25.1,66),(-66,-25.1))])
    area=0.
    last=None
    for z,i in t.items():
        if 6<z<20 and last is not None:
            top=i[skin[i]&(r["tool"][i]==2)]
            if len(top):
                bed=last[(np.maximum(r["x0"][last],r["x1"][last])>127)&
                         (np.minimum(r["x0"][last],r["x1"][last])<254)]
                prior=capsule(r,bed)
                area+=capsule(r,top).intersection(box).difference(prior.buffer(.45)).area
        last=i
    return area


def wing_data(out,side):
    name="PW-"+side
    if not (out/name).exists() and side=="L" and out.name=="run2":
        f=out/"PW-L+E"/"primary"/"sliced.3mf"
        assert sha(f)==read(f.parent/"cost.json")["archive"]
    else:
        f=selected(out,name)
    r=P.load(f)
    m=model(r,"Wing_"+side)
    return r,groups(r,m),read(f.parent/"recipe.json")


def contact_owner(out,side,info):
    """Attribute shared-plane contact to the actual post-cut face.
    The tab starts at te-1 in loft units, NOT at the TE. Only its exposed
    start face (including heel), never a rectangle of nearby skin, counts.
    """
    import trimesh
    tabs=read(out/"geometry.json")["canoe_tabs"]["Wing_"+side]
    wing=W.mesh(W.load(out/"stl"/f"Wing_{side}_1_Alloy.stl"))
    rt,off=pose(side)
    def locate(part,height):
        v=sh.get_coordinates(part)
        q=(np.c_[v,np.full(len(v),height)]-off)@rt
        _,dist,idx=trimesh.proximity.closest_point(wing,q)
        if np.max(dist)>.21: return None
        triangles=wing.triangles[np.unique(idx)]/W.S
        for j,(t,b) in enumerate(zip(tabs,info["paint"]["tabs"],strict=True)):
            if not b["start"]-.16<=height<=b["end"]: continue
            u=triangles-t["origin"]
            x=u[:,:,0]-t["te"]
            s=u@t["e_span"]
            n=u@t["e_n"]
            # Test each vertex against the actual profile in build.py:
            # constant heel, straight taper, then rounded .40 end.
            width=.45*t["W"]
            hw=width+(.40-width)*np.clip(x/2.6,0.,1.)
            hw=np.where(x<=2.6,hw,np.maximum(.03,np.sqrt(np.maximum(0.,.16-(x-2.6)**2))))
            if (x.min()>=-1.00002 and x.max()<=3.00002 and
                n.min()>=-.00002 and n.max()<=.60002 and np.max(abs(s)-hw)<=.00002
                and np.all(wing.face_normals[np.unique(idx)]@rt[2]<-.4)):
                return j
        return None
    return locate


def skin(out,side):
    r,layers,info=wing_data(out,side)
    support=groups(r,P.feat_mask(r,P.SUPPORT_FEATS))
    roofs=feature_boxes(side)
    visible=P.feat_mask(r,["Outer wall","Overhang wall","Bottom surface","Bridge"])
    prev=sh.Polygon()
    tabs=info["paint"]["tabs"]
    free=[0.]*4
    areas=[]
    touches=[]
    tab_touches=[]
    intrusions=[]
    contact_count=np.zeros(4,dtype=int)
    owner=contact_owner(out,side,info)
    def hits(geom,z,h):
        return [name for name,(region,low,high,_) in roofs.items()
                if z>low and z-h<high and geom.intersects(region)]
    # Plane heights are nozzle Z values, not the bridge strand diameters.
    cache={}
    for z,idx in support.items():
        geom=capsule(r,idx)
        cache[z]=geom
        intrusions.extend((z,name) for name in hits(geom,z,float(max(r["h"][idx]))))
        for j,t in enumerate(tabs):
            if t["start"]-1<z<t["end"] and geom.intersects(
                    sh.box(t["x"]-89.25,70,t["x"]-89.25+7,180)):
                contact_count[j]+=1
    fault=hits(sh.Point(roofs["gear"][0].centroid).buffer(.21),11.,.16)
    gate(f"G5 support {side}",not intrusions,"gear" not in fault,
         f"{len(intrusions)} cavity hits, interfaces at tabs {contact_count.tolist()}; "
         f"painted socket support bead {fault}")
    first=min(layers)
    def tab_region(z):
        return [(j,sh.box(t["x"]-89.25,70,t["x"]-89.25+7.,180)) for j,t in enumerate(tabs)
                if t["start"]-.16<=z<=t["end"]+.16]
    for z,idx in layers.items():
        # Use true footprint including the complete preceding wing layer;
        # no brim, tower, engine, infill of other parts, or supports.
        actual=capsule(r,idx)
        vis=idx[visible[idx]]
        top=capsule(r,vis)
        if z>first:
            new=top.difference(prev.buffer(.45,quad_segs=12))
            if not new.is_empty:
                for region,lo,hi,start in roofs.values():
                    if lo-.16<=z<=hi+.32:
                        new=new.difference(region)
                for j,tab in tab_region(z):
                    free[j]+=new.intersection(tab).area
                    new=new.difference(tab)
                if new.area>0:
                    areas.append([z,new.area])
        # A support touches a skin only if both its horizontal footprint
        # and vertical layer slab meet the model. Check shared planes too.
        for height,shape in cache.items():
            if height>z+.40 or height<z-.40:
                continue
            if height+1e-5<z-max(r["h"][idx]) or height-max(r["h"][support[height]])>z+1e-5:
                continue
            if shape.intersects(top):
                overlap=touching(r,vis,support[height],z-height)
                for part in sh.get_parts(overlap):
                    if part.is_empty: continue
                    j=owner(part,min(z,height))
                    if j is None:
                        touches.append([z,height,part.area,part.bounds])
                    else:
                        tab_touches.append([z,height,j,part.area,part.bounds])
        prev=actual
    area=sum(v for z,v in areas)
    ref=skin_control()
    gate(f"G3 skin {side}",area<=25. and max(free)<=15.,ref<=25.,
         f"air {area:.4f} mm², tab exceptions {np.round(free,4)}; C34 530928e7 {ref:.3f} mm²")
    injected=touching(r,vis,vis,0.)
    gate(f"G3 support {side}",not touches and min(contact_count)>0,
         injected.is_empty or owner(injected,z) is not None or min(np.r_[0,contact_count[1:]])>0,
         f"{len(touches)} skin contacts, {len(tab_touches)} on allowed tab starts; "
         f"co-planar overlap {injected.area:.5f} mm², removed tab 1 support")
    results.update(skin=areas,tabs=free,support_contacts=touches,tab_contacts=tab_touches,cavity_hits=intrusions)


def spans(r,ids,lower,region):
    """Contiguous model extrusion chains. Clip unsupported intervals at
    each road's own radius minus .03 bite. Include bends between G-code
    commands, and measure continuous backed lengths at BOTH ends.
    """
    pts=xy(r,ids)
    length=np.linalg.norm(pts[:,1]-pts[:,0],axis=1)
    rad=radii(r,ids)
    rows=[]
    cuts=np.flatnonzero((np.diff(ids)!=1)|(np.linalg.norm(pts[:-1,1]-pts[1:,0],axis=1)>.01))+1
    for group in np.split(np.arange(len(ids)),cuts):
        if not len(group): continue
        coords=np.vstack([pts[group[0],0],pts[group,1]])
        path=sh.LineString(coords)
        if not path.intersects(region): continue
        s=np.r_[0,np.cumsum(length[group])]
        intervals=[]
        for j,i in enumerate(group):
            seg=sh.LineString(pts[i])
            for sub in sh.get_parts(seg.difference(lower.buffer(rad[i]-.03,quad_segs=12))):
                if sub.is_empty or sub.length<1e-6: continue
                a,b=sorted(seg.project(sh.Point(x))+s[j] for x in (sub.coords[0],sub.coords[-1]))
                if intervals and a-intervals[-1][1]<1e-5:
                    intervals[-1][1]=b
                else:
                    intervals.append([a,b,int(r["line"][ids[i]])])
        closed=np.linalg.norm(coords[0]-coords[-1])<=.01
        if not intervals: continue
        L=s[-1]
        if closed and len(intervals)>1 and intervals[0][0]<1e-5 and intervals[-1][1]>L-1e-5:
            intervals[0][0]=intervals[-1][0]-L
            intervals.pop()
        for j,(a,b,line) in enumerate(intervals):
            before=intervals[j-1][1] if j else intervals[-1][1]-L if closed else 0.
            after=intervals[j+1][0] if j+1<len(intervals) else intervals[0][0]+L if closed else L
            knots=np.r_[s[:-1]-L,s] if a<0 else s
            points=[path.interpolate(v if v>=0 else v+L) for v in np.r_[a,knots[(knots>a)&(knots<b)],b]]
            if not sh.LineString(points).intersects(region): continue
            bend=max(sh.distance(sh.LineString([points[0],points[-1]]),points))
            # Retain widths of just the unsupported portions, not the
            # maximum width of potentially distant parts of a closed loop.
            stations=np.r_[a,knots[(knots>a)&(knots<b)],b]
            segments=group[np.searchsorted(s,(.5*(stations[1:]+stations[:-1]))%L,side="right")-1]
            rows.append(dict(line=line,span=b-a,anchor=min(a-before,after-b),bend=bend,
                             axis=sh.get_coordinates(points).tolist(),radius=max(rad[group]),
                             radii=rad[segments].tolist()))
    return rows


def pylon_spare(engine,side,key,row):
    """Bound the gap to the *deposited* PE key. In the PE print frame
    X is minus installed Z and nozzle height is installed X. Project
    the wing road slab to that XY plane and test the overlapping courses
    and nearest adjacent layers; add the axial gap in quadrature."""
    name="Engine_"+side+"_"+key.title()
    er,eo=engine_frame(name)
    rot,off=pose(side)
    pts=np.array(row["axis"])
    x0,x1=pts[:,0].min()-row["radius"],pts[:,0].max()+row["radius"]
    y0,y1=pts[:,1].min()-row["radius"],pts[:,1].max()+row["radius"]
    cloud=np.array([(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (row["z"]-.16,row["z"])])
    pe=(cloud-off)@rot@er.T+eo
    prism=sh.MultiPoint(pe[:,:2]).convex_hull
    lower,upper=pe[:,2].min(),pe[:,2].max()
    margins=[]
    for z,ids in groups(engine,model(engine,name)).items():
        dx=max(0.,lower-z,z-max(engine["h"][ids])-upper)
        if dx>1.: continue
        margins.append(np.hypot(dx,prism.distance(capsule(engine,ids,32))))
    return float(min(margins))


def strict(q):
    return q["span"]<=12.60 and q["anchor"]>=.40 and q["bend"]<=.15


def pe_sections(engine,side):
    """A PE course occupies a slab normal to installed X. Split its
    *deposited* cross-section at the land plane, retaining corner beads.
    Above that plane is the protruding key; below is the pylon. Do not
    substitute the nominal .22 key gap or the CAD land for either bead."""
    name=f"Engine_{side}_Out"
    er,eo=engine_frame(name)
    assert np.max(np.abs(er-[[0,0,-1],[0,1,0],[1,0,0]]))<5.e-8
    for z,idx in groups(engine,model(engine,name)).items():
        if not 235.5<z-eo[2]<246.: continue
        for height,ids in cross_sections(engine,idx):
            # Use the actual off-axis transform and the more conservative
            # section at each slab end. The tilt residual is < .000001 mm.
            p=capsule(engine,ids,64)
            cut=[eo[0]+(W.DATUM-er[2,2]*(t-eo[2]))/er[0,2] for t in (z-height,z)]
            key=p.intersection(sh.box(0,0,max(cut),256))
            land=p.intersection(sh.box(min(cut),0,256,256))
            yield z-height,z,key,land


def out_gap(row,side,pe):
    """Project each weak segment's own width × .16 into PE XY. The
    bounding rectangle contains the round ends; axial separations in
    PE Z combine orthogonally. No nearest-layer or centreline shortcuts."""
    er,eo=engine_frame(f"Engine_{side}_Out")
    rot,off=pose(side)
    axis=np.array(row["axis"])
    installed=(np.c_[axis,np.full(len(axis),row["z"]-.08)]-off)@rot
    row["axis_z"]=[float(min(installed[:,2])),float(max(installed[:,2]))]
    gap=np.full(3,np.inf)
    for a,b,r in zip(axis[:-1],axis[1:],row["radii"],strict=True):
        lo,hi=np.minimum(a,b)-r,np.maximum(a,b)+r
        corners=np.array([(x,y,z) for x in (lo[0],hi[0]) for y in (lo[1],hi[1])
                          for z in (row["z"]-.16,row["z"])])
        p=(corners-off)@rot@er.T+eo
        section=sh.MultiPoint(p[:,:2]).convex_hull
        shifted=affinity.translate(section,yoff=-HANDS[side]*.12)
        for bottom,top,key,land in pe:
            dx=max(0.,min(p[:,2])-top,bottom-max(p[:,2]))
            if dx>max(gap): continue
            for j,(solid,q) in enumerate(((key,section),(land,section),(key,shifted))):
                if not solid.is_empty:
                    gap[j]=min(gap[j],np.hypot(q.distance(solid),dx))
    assert np.isfinite(gap).all()
    row.update(key_gap=float(gap[0]),top_gap=float(gap[1]),shift_gap=float(gap[2]))


def out_verdict(rows,backed):
    weak=[q for q in rows if not strict(q)]
    if not weak: return True
    return (len({q["z"] for q in weak})<=4 and backed is not None
            and 0<round(backed-min(q["z"] for q in weak),6)<=.80
            and all(q["span"]<=8.20 and q["bend"]<=.15 and
                    q["key_gap"]>=.12 and q["top_gap"]>=.20 for q in weak))


def recovery(rows,r,layers):
    """First two-ended roof course. If there is no free piece left, prove
    actual continuously backed deposition across the previous long span."""
    weak=[q for q in rows if not strict(q)]
    if not weak: return None
    first=min(q["z"] for q in weak)
    axis=np.array(max(weak,key=lambda q:q["span"])["axis"])
    x0,x1=min(axis[:,0]),max(axis[:,0])
    mid=axis[:,1].mean()
    sparse=P.feat_mask(r,["Sparse infill"])
    last=None
    for z,ids in layers.items():
        if z>first+.800001: break
        if z>first:
            here=[q for q in rows if q["z"]==z]
            if here and all(map(strict,here)): return z
            if not here:
                strip=sh.box(x0-.4,mid-1.,x1+.4,mid+1.)
                structural=ids[~sparse[ids]]
                lower=capsule(r,last,16)
                support=capsule(r,structural,16).intersection(lower).intersection(strip)
                if any(p.bounds[0]<=x0-.4 and p.bounds[2]>=x1+.4
                       for p in sh.get_parts(support) if p.area>0) and not spans(r,structural,lower,strip):
                    return z
        last=ids
    return None


def outer(out,side,r,layers,rows,engine):
    """L4.2c only. Use the same PE sections for live and reference."""
    pe=list(pe_sections(engine,side))
    weak=[q for q in rows if not strict(q)]
    assert weak
    for q in rows:
        assert np.allclose(r["h"][layers[q["z"]]],.16,rtol=0,atol=1.e-7)
        out_gap(q,side,pe)
    backed=recovery(rows,r,layers)
    old=out.parent/"run3"
    with zipfile.ZipFile(selected(old,"PW-R")) as z:
        assert hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest()==L3_WINGS["PW-R"]
    ref,rl,_=wing_data(old,"R")
    _,control,_=next(roof_runs(ref,rl,"R","out"))
    ref_pe=pe if side=="R" else list(pe_sections(engine,"R"))
    for q in control:
        if not strict(q):
            assert np.allclose(ref["h"][rl[q["z"]]],.16,rtol=0,atol=1.e-7)
            out_gap(q,"R",ref_pe)
    prev=min(q["top_gap"] for q in control if not strict(q))
    old_backed=recovery(control,ref,rl)
    shifted=[dict(q,key_gap=q["shift_gap"]) for q in rows]
    wide=[dict(q,span=8.30) if q is weak[0] else q for q in rows]
    # Keep the L4 non-C03 test exact. Additionally test the installed
    # *wall* even if its first strand was two-ended. On R that strand
    # is C03 and the higher, weak strand alone misses the +.12 fault.
    # This only adds a check; it never exempts a weak strand.
    def key_face(seq):
        return min(q["key_gap"] for q in seq
                   if q["axis_z"][1]>=W.DATUM+.30 and q["axis_z"][0]<=35.75563)
    actual,closest=key_face(rows),key_face(shifted)
    gate(f"G5 {side} out key face",actual>=.12,closest>=.12,
         f"includes C03 strands at the vertical stop; {actual:.5f}, +.12 PE key {closest:.5f}")
    shifted_weak=out_verdict(shifted,backed)
    faults=[out_verdict(control,old_backed),shifted_weak and closest>=.12,out_verdict(wide,backed)]
    ok=out_verdict(rows,backed)
    gate(f"G5 {side} out L4",ok,any(faults) or prev>1.e-7 or closest>=.12,
         f"{len(weak)} weak, Z {sorted({q['z'] for q in weak})}, two-ended {backed}; "
         f"span {max(q['span'] for q in weak):.5f}, bend {max(q['bend'] for q in weak):.5f}, "
         f"key {min(q['key_gap'] for q in weak):.5f}, top {min(q['top_gap'] for q in weak):.5f}; "
         f"run3 R top {prev:.5f}, +.12 key face {closest:.5f} (weak only "
         f"{min(q['shift_gap'] for q in weak):.5f}), span 8.30; accepted {faults}")
    results["out_l4"]=dict(backed=backed,run3_backed=old_backed,run3_R=control,
                           faults=faults,shifted_weak=shifted_weak)
    return ok


def paired(out):
    """Each L4.2c NEG against the complete pair, weak runs only, without
    relying on the additional vertical-stop test in outer()."""
    tests=[]
    for side in "RL":
        a=read(out/f"bridge{side}-gates.json")
        rows=a["out"]
        proof=a["out_l4"]
        backed=proof["backed"]
        target=next(q for q in rows if not strict(q))
        shifted=[dict(q,key_gap=q["shift_gap"]) for q in rows]
        wide=[dict(q,span=8.30) if q is target else q for q in rows]
        tests.append([out_verdict(rows,backed),out_verdict(proof["run3_R"],proof["run3_backed"]),
                      out_verdict(shifted,backed),out_verdict(wide,backed)])
    right,left=tests
    # Replace only PW-R, shift the common PE stream, or alter ONE R span.
    neg=[right[1] and left[0],right[2] and left[2],right[3] and left[0]]
    gate("G5 paired L4",right[0] and left[0],any(neg),
         f"weak only; run3 R / both PE +.12 / R 8.30 accepted {neg}; "
         f"shifted R/L individually {right[2]}/{left[2]}")
    results.update(tests=tests,negative=neg)


def qualified(rows):
    # 'Next roof layer' is the next layer with an actual free run,
    # not the next nominal nozzle Z (gear 11.24 -> 11.56).
    weak=[q for q in rows if not strict(q)]
    if not weak: return True
    z=weak[0]["z"]
    later=[q for q in rows if q["z"]>z]
    return (all(q["z"]==z and q["anchor"]<.40 and q["span"]<=8.20 and
                q.get("clearance",-1.)>=.16 for q in weak)
            and bool(later) and all(strict(q) for q in later if q["z"]==later[0]["z"]))


def roof_runs(r,layers,side,only=None):
    sparse=P.feat_mask(r,["Sparse infill"])
    for name,(region,lo,hi,start) in feature_boxes(side).items():
        if only and name!=only: continue
        rows=[]
        last=None
        witness=None
        for z,idx in layers.items():
            if (start if name=="pocket" else lo)-.16<=z<=hi+.32:
                # Check the full stepped cavity including each first close,
                # not just the layer carrying Studio's Bridge label.
                lower=capsule(r,last,16)
                # Structural shell and bridge paths, not interior sparse
                # infill crossing its own planned gyroid voids.
                structural=idx[~sparse[idx]]
                rows.extend(dict(z=z,**u) for u in spans(r,structural,lower,region))
                if witness is None:
                    points=xy(r,structural)
                    lengths=np.linalg.norm(points[:,1]-points[:,0],axis=1)
                    choices=np.flatnonzero((lengths>=2.)&(lengths<=12.)&
                                           sh.intersects(sh.linestrings(points),region))
                    if len(choices):
                        witness=structural[choices[:1]]
            last=idx
        yield name,rows,witness


def bridge(out,side):
    r,layers,_=wing_data(out,side)
    engine=P.load(selected(out,"PE"))
    with zipfile.ZipFile(selected(out,"PE")) as z:
        assert hashlib.sha256(z.read("Metadata/plate_1.gcode")).hexdigest()==HELD["PE"]
    l4=read(out/"geometry.json")["c35"]["revision"]=="L4"
    older,old_layers,_=wing_data(out.parent/"run2",side)
    _,l2,_=next(roof_runs(older,old_layers,side,"in"))
    weak=[q for q in l2 if not strict(q)]
    assert len(weak)==2 and min(q["anchor"] for q in weak)<1.e-6
    # Even granting unlimited clearance, a terminal open run with no
    # subsequent two-ended roof cannot take the one-layer exception.
    l2_bad=qualified([dict(q,clearance=10.) for q in l2])
    results["run2_in"]=l2
    for name,rows,witness in roof_runs(r,layers,side):
        bad=[q for q in rows if not strict(q)]
        neg_l3=False
        detail=""
        if name=="gear":
            margin=leg(out,side,r,layers)
            for q in bad:
                q["clearance"]=margin.get(q["z"],-1.)
            assert len(bad)==1 and bad[0]["z"]==11.24
            nxt=min(q["z"] for q in rows if q["z"]>11.24)
            not_backed=[dict(q,anchor=.30) if q["z"]==nxt else q for q in rows]
            collision=[dict(q,clearance=.10) for q in rows]
            neg_l3=qualified(not_backed) or qualified(collision)
            detail=(f"Z11.24 span {bad[0]['span']:.5f}, shank ≥{bad[0]['clearance']:.5f}, "
                    f"next Z{nxt} anchor {min(q['anchor'] for q in rows if q['z']==nxt):.5f}; "
                    "next anchor .30 / shank .10; ")
        if name=="in" or (name=="out" and not l4):
            for q in bad:
                q["clearance"]=pylon_spare(engine,side,name,q)
            detail=f"weak (Z, gap) {[(q['z'],round(q['clearance'],4)) for q in bad]}; "
        if name=="in":
            neg_l3=l2_bad
            detail+="run2 open/2 weak; "
        # Use a real road and its deposited width. Provide a backed .50
        # at each end, then remove just the second landing. This must
        # change the measured anchor, not merely a verdict flag.
        assert witness is not None
        a,b=xy(r,witness)[0]
        pads=[sh.Point(p).buffer(.50,quad_segs=32) for p in (a,b)]
        full=sh.LineString([a,b]).buffer(.01)
        positive=spans(r,witness,sh.union_all(pads),full)
        deleted=spans(r,witness,pads[0],full)
        assert len(positive)==len(deleted)==1 and strict(positive[0])
        neg=strict(deleted[0]) or strict(dict(positive[0],span=13.)) or strict(dict(positive[0],bend=.30))
        ok=outer(out,side,r,layers,rows,engine) if name=="out" and l4 else qualified(rows)
        gate(f"G5 {side} {name} roof",ok,neg or neg_l3,
             f"{len(rows)} free runs; {len(bad)} non-C03; {detail}span {max([q['span'] for q in rows],default=0):.4f}, "
             f"anchor {min([q['anchor'] for q in rows],default=float('inf')):.4f}, "
             f"bend {max([q['bend'] for q in rows],default=0):.4f}; line {positive[0]['line']} "
             f"removed end {positive[0]['anchor']:.4f}→{deleted[0]['anchor']:.4f} / 13 span / .30 bend")
        results[name]=rows


def leg(out,side,r,layers):
    # Each P5 bead's XY footprint × its Z interval is projected into
    # the canted wing's bed frame. Clip to the simultaneous layer before
    # measuring horizontal separation from the wing capsule union.
    g=read(out/"geometry.json")
    u=g["c32_gear"]["Gear_"+side+"_Wing"]
    datum=u["datum"]
    shift=np.array(u["pivot"])-[0.,0.,datum["pz"]+datum["leg_shift"]]
    off=np.array(datum["offset"])
    a=P.load(FROZEN,5)
    m=model(a,u["print_name"])
    z=a["ztop"]+shift[2]-off[2]
    rot,origin=pose(side)
    t=rot[1]; n=rot[2]
    assert abs(t[0])+abs(n[0])<1e-8
    cap=[]
    for _,idx in groups(a,m&(z>19.49629)).items():
        poly=capsule(a,idx,24)
        xy0=affinity.affine_transform(poly,[-1.,0.,0.,-1.,shift[0]+off[0],shift[1]+off[1]])
        h=z[idx[0]]
        cap.append((xy0,max(19.49629,h-max(a["h"][idx])),h))
    margin=[]
    per_layer={}
    hit=bad=0.
    for height,idx in layers.items():
        if not 7.<height<13.: continue
        actual=capsule(r,idx,24)
        h0=height-max(r["h"][idx])
        for shape,low,high in cap:
            yy=[(h-origin[2]-n[2]*zv)/n[1] for h in (height,h0) for zv in (low,high)]
            section=shape.intersection(sh.box(190,min(yy),205,max(yy)))
            if section.is_empty: continue
            # Between consecutive endpoints the projection is affine;
            # the convex hull of the two sweeps conservatively contains
            # the swept Z interval, including the four sharp corners.
            end=[affinity.affine_transform(section,[1,0,0,t[1],origin[0],origin[1]+t[2]*zv])
                 for zv in (low,high)]
            projected=sh.union_all(end).convex_hull
            margin.append(projected.distance(actual))
            per_layer[height]=min(per_layer.get(height,np.inf),margin[-1])
            hit+=projected.intersection(actual).area
            bad+=affinity.translate(projected,xoff=.50).intersection(actual).area
    gate(f"G5 leg {side}",bool(margin) and hit==0,bad==0,
         f"deposited P5 shank {len(margin)} slab pairs min separation {min(margin):.5f} "
         f"intersection {hit:.6f}; +.50 X {bad:.5f} mm²")
    return per_layer


def tenon(out,side):
    r=P.load(selected(out,"P1"))
    z0=lift(r)
    offset=upright(r)
    p,k=key_frame(side)
    h=HANDS[side]
    # Isolate only material protruding beyond the joint. Project actual
    # swept bead edges into X/e/d. A rounded bead of height H adds
    # H/2*(1-cos(theta)) beyond the mid-height transverse projection.
    m=model(r)&(np.maximum(h*r["y0"],h*r["y1"])>21)
    m&=(np.maximum(r["x0"],r["x1"])>=XC-HX-1)&(np.minimum(r["x0"],r["x1"])<=XC+HX+1)
    sides=[]
    tips=[]
    for z,H,idx in ((z,H,i) for z,course in groups(r,m).items()
                    for H,i in cross_sections(r,course)):
        dz=z-z0-offset[2]-H/2-p[2]
        if not -2.5<dz<4.5: continue
        # From installed Y to e at this Z; d = e + sqrt(2)*dz.
        poly=affinity.affine_transform(capsule(r,idx,32),
                [1,0,0,h/np.sqrt(2),-XC,(-h*p[1]-dz)/np.sqrt(2)])
        er=H/2*(1-1/np.sqrt(2))
        core=poly.intersection(sh.box(-HX-.01,-1.6,HX+.01,1.6))
        if not core.is_empty:
            tips.append(core.bounds[3]+dz*np.sqrt(2)+er)
        # Cross-section of the parallel walls between the mouth and
        # start of tip chamfer; avoid counting the top face as a flank.
        low=max((.4-.91914503*dz*np.sqrt(2))/(.91914503+.39391930),-2.)
        high=min(DEPTH-.30-dz*np.sqrt(2),2.)
        if low>=high: continue
        q=poly.intersection(sh.box(-HX-.5,low,HX+.5,high))
        if q.is_empty: continue
        x0,e0,x1,e1=q.bounds
        sides.append([x0,x1,e0-er if e0>low+1e-5 else np.nan,
                      e1+er if e1<high-1e-5 else np.nan])
    a=np.array(sides)
    return np.array([min(a[:,0]),max(a[:,1]),np.nanmin(a[:,2]),np.nanmax(a[:,3])]),max(tips)


def pocket(r,layers,side):
    rot,off=pose(side)
    p,k=key_frame(side)
    center=p@rot.T+off
    ce,cd=rot[1]@k[1],rot[2]@k[1]
    ne=rot[1]@k[2]
    nd=rot[2]@k[2]
    sides=[]
    roofs=[]
    bridges=P.feat_mask(r,["Bridge"])
    for z,idx in layers.items():
        if z>5.2: break
        H=.20 if z==.20 else .16
        mid=z-H/2
        def projected(i):
            return affinity.affine_transform(capsule(r,i,32),
                [1,0,0,ce,-center[0],mid*cd-center[1]*ce])
        shape=projected(idx)
        if .55<=mid<=2.95:
            # Include the whole working faces approaching the corners,
            # not just two centreline samples.
            er=H/2*(1-abs(ce))
            left,right,low,high=[shape.intersection(sh.box(*box)).bounds for box in (
                (-HX-1,-HE-er,0,HE+er),(0,-HE-er,HX+1,HE+er),
                (-HX,-2.5,HX,0),(-HX,0,HX,2.5))]
            sides.append([left[2],right[0],low[3]+er,high[1]-er])
        if mid<2.9: continue
        for bridge,h,sub in ((flag,h,i) for flag in (True,False)
                             for h,i in cross_sections(r,idx[bridges[idx]==flag])):
            mid=z-h/2.
            roof=projected(sub).intersection(sh.box(-HX,-HE,HX,HE))
            if roof.is_empty: continue
            e=sh.get_coordinates(roof)[:,1]
            d=mid*nd+(e-mid*cd)*ne/ce
            # Charge a round suspended strand at least a full nozzle
            # diameter below nozzle Z; physical sag is not known in CAD.
            drop=max(.40-h,0.) if bridge else 0.
            roofs.append([z,min(d)-h/2*(1-abs(ne))-drop*nd,drop])
    a=np.array(sides)
    return np.array([max(a[:,0]),min(a[:,1]),max(a[:,2]),min(a[:,3])]),min(q[1] for q in roofs),roofs


def fit(out,side):
    r,layers,_=wing_data(out,side)
    body,tip=tenon(out,side)
    aperture,roof,rows=pocket(r,layers,side)
    gap=(aperture-body)*[-1,1,-1,1]
    def valid(v,spare):
        return min(v)>=.05 and max(v)<=.30 and spare>=.30
    gate(f"G2 deposits {side}",valid(gap,roof-tip),valid(np.zeros(4),roof-tip) or valid(gap,.20),
         f"four sides {np.round(gap,5)}, roof {roof:.5f} vs tip {tip:.5f}, "
         f"spare {roof-tip:.5f}; zero clearance, .20 roof")
    results.update(body=body.tolist(),aperture=aperture.tolist(),roof=rows,tip=tip)


if __name__=="__main__":
    output=Path(sys.argv[1]).resolve()
    job=sys.argv[2]
    if job[:-1] in ("skin","bridge","fit"):
        {"skin":skin,"bridge":bridge,"fit":fit}[job[:-1]](output,job[-1])
    else:
        {"cost":costs,"seam":seam,"belly":belly,"paired":paired}[job](output)
    (output/(job+"-gates.json")).write_text(json.dumps(dict(lines=lines,**results),indent=1,default=float))
    if not all("PASS / NEGATIVE CONTROL OK" in line for line in lines):
        raise SystemExit("C35 gate failure; no pack")
