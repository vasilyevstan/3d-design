"""C33: change only the P3 support modifier in the qualified Studio project.

Usage: c33p3.py OUT AIR33 recipe. Bed coordinates include the 2.50 mm
shift. Never edit a normal-part vertex, the wing placement or G-code.
"""
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile
from xml.etree import ElementTree as ET

import numpy as np
import shapely as sh
from shapely.affinity import translate
import c30paths as P
import c30slice_lib as L
import c31m3f as X
import c31p3brim as B


OLD="82de1d71039dc0407cdcdf72a5ffdde3a0793c45c22574300fa0bca19f520438"
F1="524a33ff377b530534b3ef22cf5bf89981a8803861526a2e18f75897a69c61ee"
CHAIN={"Wing_L":37138,"Wing_R":41355}
LEVELS=(.20,.44,.68,.92)


def capsules(r,m):
    xy=np.stack([np.c_[r["x"+k][m],r["y"+k][m]] for k in "01"],1)
    width=r["w"][m]
    assert np.all(np.isfinite(width)&(width>0))
    return sh.buffer(sh.linestrings(xy),width/2,quad_segs=24)


def landing(r,wing,inset=.35):
    obj=next(i for i,n in r["names"].items() if n==wing)
    i=CHAIN[wing]
    strip=(r["line"]>=i)&(r["line"]<i+16)
    assert strip.sum()==16 and np.all(((r["obj"]==obj)&P.feat_mask(r,["Bridge"])&(r["ztop"]==1.16))[strip])
    first=(r["obj"]==obj)&(r["ztop"]==.92)&~P.feat_mask(r,P.SKIP_TEST)
    target=sh.union_all(capsules(r,strip))
    # Clip the candidate list only, not the capsules.
    near=first&(np.minimum(r["x0"],r["x1"])<=target.bounds[2]+2.)
    prev=sh.union_all(capsules(r,near))
    return target-prev.buffer(inset,quad_segs=24),prev


def add_angle(files,obj,layout,angle):
    """Face planes in the aeroplane frame except the two bed-Z caps."""
    wing=obj["name"]
    s=-1 if wing=="Wing_L" else 1
    rot=np.asarray(layout["rot"])
    off=np.asarray(layout["offset"])+[0,2.5,0]
    v,f=B._prism(sh.box(176,57,198,67),.92,1.40)
    v[:,1]*=s
    if s<0: f=f[:,::-1]
    v[:,2]=(v[:,2]-off[2]-v[:,:2]@rot[2,:2])/rot[2,2]
    bed=v@rot.T+off
    assert np.allclose(np.unique(np.round(bed[:,2],4)),[.92,1.4])
    part=obj["comps"][1]
    local=X.from_bed(bed,part["T"],obj["T"],obj["org"])
    dummy=ET.Element("object")
    ET.SubElement(dummy,X.NS3+"mesh")
    X._mesh_xml(dummy,local,f)
    mesh=ET.tostring(dummy[0],encoding="unicode").replace(f' xmlns="{X.NS3[1:-1]}"',"")
    cid=str(1000+int(part["cid"]))
    token=f'{int(cid):08x}'
    def extend(path,regex,edit):
        text=files[path].decode()
        block,=re.findall(regex,text,re.S)
        assert text.count(block)==1
        files[path]=text.replace(block,block+"\n"+edit(block)).encode()
    extend(part["path"],fr'<object id="{part["cid"]}"[^>]*>.*?</object>',
           lambda b:f'<object id="{cid}" p:UUID="{token}-81cb-4c03-9d28-80fed5dfa1dc" type="other">{mesh}</object>')
    extend("3D/3dmodel.model",fr'<component [^>]*objectid="{part["cid"]}"[^>]*/>',
           lambda b:re.sub(r'p:UUID="[^"]+"',f'p:UUID="{token}-b206-40ff-9872-83e8017abed1"',
                            b.replace(f'objectid="{part["cid"]}"',f'objectid="{cid}"')))
    def config(b):
        matrix,=re.findall('<metadata key="matrix" [^>]*/>',b)
        return (f'<part id="{cid}" subtype="modifier_part">\n'
                f'<metadata key="name" value="{wing}_bridge"/>\n{matrix}\n'
                f'<metadata key="bridge_angle" value="{angle}"/>\n'
                f'<metadata key="extruder" value="0"/>\n'
                f'<mesh_stat face_count="{len(f)}" edges_fixed="0" degenerate_facets="0" '
                'facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n</part>')
    extend("Metadata/model_settings.config",fr'<part id="{part["cid"]}" subtype="support_enforcer">.*?</part>',config)


def direction(prj,wing):
    r=P.load(prj,3)
    i=next(i for i,n in r["names"].items() if n==wing)
    mask=(r["obj"]==i)&(r["ztop"]==1.16)&P.feat_mask(r,["Bridge"])
    mask&=np.maximum(r["x0"],r["x1"])<61
    mask&=np.where(wing=="Wing_L",np.minimum(r["y0"],r["y1"])>26,np.maximum(r["y0"],r["y1"])<149)
    cols=np.stack([r[k][mask] for k in ("x0","y0","x1","y1","E")],axis=1)
    assert len(cols)
    x,y=cols[:,2:4].T-cols[:,:2].T
    length=np.hypot(x,y)
    return hashlib.sha256(cols.tobytes()).hexdigest(),float(np.degrees(np.arctan2(y,x))[length.argmax()]%180),float(length.max())


def control(out):
    paths=[out.parent/k/"air/p3.gcode.3mf" for k in ("angle0","angle90")]
    shas=[L.plate_costs(p)[3]["sha256"] for p in paths]
    measured={wing:[direction(p,wing) for p in paths] for wing in CHAIN}
    # A changed timestamp, travel, or configuration comment is not a live effect.
    active=shas[0]!=shas[1] and all(a[0]!=b[0] for a,b in measured.values())
    print("F2 live modifier",active,shas,measured,flush=True)
    return active


def tower(r,wing,layout,inset=.35):
    """AM6: full underside, in the shifted bed frame of the F1 stream."""
    from c33bridge import tongue
    pick=r["obj"]==next(i for i,n in r["names"].items() if n==wing)
    m=pick&~P.feat_mask(r,P.SKIP_TEST)
    s=pick&P.feat_mask(r,P.SUPPORT_FEATS)
    t=tongue(r,layout)
    z=r["ztop"]
    def union(mask):
        return sh.union_all(capsules(r,mask))
    stair={}
    upper=sh.Polygon()
    for h in reversed(LEVELS):
        if h>=.68:
            target=union(m&t&np.isclose(z,h+.48)).buffer(.25)
        else:
            target=union(s&np.isclose(z,h))
        if h!=.92:
            target=(target|upper).buffer(.60).buffer(-.60)
        low=union(m&(z<=h+.24+1e-6))
        allowed=target-low.buffer(inset)
        upper=sh.union_all([g for g in sh.get_parts(allowed) if g.area>=.05])
        stair[h]=upper
    return stair


def bar(files,obj,material,poly):
    """F3. A single connected, grey, sacrificial stair. The .44 base
    spans the old stock and the added .68 footprint with no gap between.
    No helper/STL is added to the kit."""
    from c32tongue import prism
    stock=obj["comps"][1]
    if isinstance(poly,dict):
        lower=poly[.20]
        solid=stack(poly,False)
        material["top"]=.92
    else:
        lower=translate(sh.from_wkt(material["bar"]),yoff=2.50).union(poly).convex_hull
        solid=prism(lower,.44,.44)+prism(poly,.68,.24)
        assert len(solid.decompose())==1 and abs(solid.volume()-.44*lower.area-.24*poly.area)<1.e-5
    mesh=solid.to_mesh64()
    xyz=np.asarray(mesh.vert_properties)[:,:3]
    local=X.from_bed(xyz,stock["T"],obj["T"],obj["org"])
    part=stock["cid"]
    key="Metadata/model_settings.config"
    text=files[key].decode()
    head,=re.findall(fr'<object id="{obj["oid"]}">.*?</object>',text,re.S)
    normal=head.replace(f'<part id="{part}" subtype="support_enforcer">',
                        f'<part id="{part}" subtype="normal_part">\n      <metadata key="extruder" value="3"/>')
    assert normal!=head
    normal=normal.replace('<metadata key="enable_support" value="1"/>','<metadata key="enable_support" value="0"/>')
    normal=normal.replace('<mesh_stat face_count="12"',f'<mesh_stat face_count="{len(mesh.tri_verts)}"')
    files[key]=text.replace(head,normal).encode()
    material.update(enforcer=False,bar=translate(lower,yoff=-2.50).wkt,step_top=.92 if isinstance(poly,dict) else .68)
    print(obj["name"],"modelled stock",solid.volume(),"mm3, base",lower.area,"mm2")
    return local,np.asarray(mesh.tri_verts)


def stack(stair,enforce):
    from c32tongue import prism
    # The enforcer must intersect the model slice samples .80, 1.04
    # and 1.28 for support tops .44, .68 and .92 respectively.
    shift=.48 if enforce else 0.
    c=stair[.20].centroid
    bottom=volume=0.
    for h in LEVELS:
        top=h+shift
        slab=prism(translate(stair[h],-c.x,-c.y),top,top-bottom)
        solid=slab if not bottom else solid+slab
        volume+=stair[h].area*(top-bottom)
        bottom=top
    assert len(solid.decompose())==1 and abs(solid.volume()-volume)<1e-5
    return solid.translate((c.x,c.y,0))


def prepare(out,src,recipe,first=None):
    out.mkdir(exist_ok=True)
    assert not any(out.iterdir())
    (out/"air").mkdir()
    prj=src/"p3dy.3mf"
    target=out/"p3dy.3mf"
    log=json.loads((src/"air/slice_c31.json").read_text())
    baseline=src/"air/p3.gcode.3mf"
    assert L.plate_costs(baseline)[3]["sha256"]==OLD
    r=P.load(baseline,3)
    if recipe in ("F1prime","FB1"):
        f1=first/"air/p3.gcode.3mf"
        assert L.plate_costs(f1)[3]["sha256"]==F1
        r=P.load(f1,3)
    shutil.copyfile(src/"air/p1.gcode.3mf",out/"air/p1.gcode.3mf")
    parts=X.bed_parts(prj,3)
    with zipfile.ZipFile(prj) as z:
        files={k:z.read(k) for k in z.namelist()}
    if recipe=="F2": assert control(out)
    for obj in X.plate_objects(prj,3):
        wing=obj["name"]
        if wing not in B.WINGS: continue
        model,stock=obj["comps"]
        assert model["subtype"]=="normal_part" and stock["subtype"]=="support_enforcer"
        (v,f),=parts[wing].values()
        if recipe in ("F2","angle0","angle90"):
            if recipe=="F2":
                # Use the long axis of the failing stroke in delivered bed XY.
                k,=np.where(r["line"]==(37153 if wing=="Wing_L" else 41355))[0]
                angle=round(float((np.degrees(np.arctan2(r["y1"][k]-r["y0"][k],r["x1"][k]-r["x0"][k]))+90)%180),6)
            else:
                angle=int(recipe[5:])
            add_angle(files,obj,log["layout"][wing],angle)
            log["bar"][wing].update(recipe=recipe,bridge_angle=angle)
            print(wing,"bridge_angle",angle,flush=True)
            continue
        if recipe in ("F1prime","FB1"):
            stair=tower(r,wing,log["layout"][wing])
            record=log["bar"][wing]
            record.update(recipe=recipe,top=.92,inset=.35,tower={str(h):g.wkt for h,g in stair.items()})
            print(wing,"tower",[(h,g.area,g.geom_type) for h,g in stair.items()],flush=True)
            if recipe=="F1prime":
                mesh=stack(stair,True).to_mesh64()
                local=X.from_bed(mesh.vert_properties[:,:3],stock["T"],obj["T"],obj["org"])
                f2=np.asarray(mesh.tri_verts)
            else:
                local,f2=bar(files,obj,record,stair)
        elif recipe=="F1":
            poly,prev=landing(r,wing)
            # Retain the original modifier as-is. The added slab includes
            # the slicer's 1.04 sample plane but neither .80 nor 1.28.
            with zipfile.ZipFile(prj) as z:
                start,tri=X.read_part(z,stock["path"],stock["cid"])
            v2,f2=B._prism(poly,.92,1.16)
            local=X.from_bed(v2,stock["T"],obj["T"],obj["org"])
            f2=np.vstack([tri,f2+len(start)])
            local=np.vstack([start,local])
        elif recipe=="F3":
            poly,prev=landing(r,wing)
            local,f2=bar(files,obj,log["bar"][wing],poly)
        else:
            raise ValueError(recipe)
        name=stock["path"]
        text=files[name].decode()
        block,=re.findall(fr'<object id="{stock["cid"]}"[^>]*>.*?</object>',text,re.S)
        dummy=ET.Element("object")
        ET.SubElement(dummy,X.NS3+"mesh")
        X._mesh_xml(dummy,local,f2)
        mesh=ET.tostring(dummy[0],encoding="unicode").replace(f' xmlns="{X.NS3[1:-1]}"',"")
        revised=re.sub("<mesh>.*?</mesh>",lambda m:mesh,block,flags=re.S)
        if recipe in ("F3","FB1"):
            revised=revised.replace('type="other"','type="model"')
        assert revised!=block and text.count(block)==1
        files[name]=text.replace(block,revised).encode()
        if recipe in ("F1","F3"):
            log["bar"][wing].update(recipe=recipe,landing_bed=poly.wkt,inset=.35)
            print(wing,"landing area",poly.area,"distance",poly.distance(prev),"bounds",poly.bounds,flush=True)
    with zipfile.ZipFile(target,"x",zipfile.ZIP_DEFLATED) as z:
        for name,data in files.items(): z.writestr(name,data)
    updated=X.bed_parts(target,3)
    assert updated.keys()==parts.keys()
    for obj,group in parts.items():
        for name,(v,f) in group.items():
            a,b=updated[obj][name]
            assert np.array_equal(v,a) and np.array_equal(f,b)
    if recipe in ("F3","FB1"):
        assert all(len(updated[n])==2 for n in CHAIN)
        B.PRJ_BRIM=target
        (out/"air/work").mkdir()
        B._write_dy(out/"air/work/named.3mf",-2.5,-2.5)
    job=out/"air/p3.gcode.3mf"
    L.run(out,"p3",[L.BS,"--slice","3","--export-3mf",str(job),str(target)])
    cost=L.plate_costs(job)[3]
    log["slices"]["3"]=cost
    log["p3_recipe"]=dict(recipe=recipe,source=hashlib.sha256(prj.read_bytes()).hexdigest())
    if first: log["p3_recipe"]["tower_stream"]=F1
    (out/"air/slice_c31.json").write_text(json.dumps(log,indent=1))
    print(cost)


if __name__=="__main__":
    prepare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],
            Path(sys.argv[4]).resolve() if len(sys.argv)>4 else None)
