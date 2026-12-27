"""Reconstruct the actual deposited road components of a P2S upright gear proof."""
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
import shapely as sh
from shapely.geometry import box, Point, LineString, Polygon
import upright as U
import c30paths as P
from roads_c26 import FA


def read(root):
    meta=json.loads((root/"trial.json").read_text())
    project=root/"upright.gcode.3mf"
    assert hashlib.sha256(project.read_bytes()).hexdigest()==meta["sha256"]
    r=P.load(project)
    extr=(np.hypot(r["x1"]-r["x0"],r["y1"]-r["y0"])>1e-5)&(r["feat"]>=0)
    r["sup"]=P.feat_mask(r,P.SUPPORT_FEATS)&extr
    r["extr"]=extr
    r["model"]=~P.feat_mask(r,P.SKIP_TEST)&extr
    r["zr"]=np.round(r["ztop"],4)
    return meta,r


def sections(r,name,p):
    """Full-height bead slabs; assign components from deposition connectivity only."""
    x,y,hp=p["offset"]
    hand=-1 if p.get("hand","L")=="R" else 1
    local=dict(r)
    for k in ("x0","x1"): local[k]=r[k]-x
    for k in ("y0","y1"): local[k]=(r[k]-y)*hand
    model=r["model"]&np.isin(r["obj"],[i for i,v in r["names"].items() if v==name])
    sup=r["sup"] & (abs(local["x0"])<12)
    supports={z:P.capsule_union(local,sup&(r["zr"]==z)) for z in np.unique(r["zr"][sup])}
    nodes=[]
    parent=[]
    def find(i):
        while i!=parent[i]:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    prev=[]
    for z in np.unique(r["zr"][model]):
        mask=model&(r["zr"]==z)
        f=P.capsule_union(local,mask)
        items=[]
        for poly in sh.get_parts(f):
            if poly.area<1.e-9: continue
            idx=len(nodes)
            nodes.append((z,poly))
            parent.append(idx)
            items.append(idx)
            for j in prev:
                zz,q=nodes[j]
                if z-zz<.161 and q.intersects(poly):
                    parent[find(idx)]=find(j)
        prev=items
    groups={}
    for i,(z,poly) in enumerate(nodes):
        entry=groups.setdefault(find(i),{})
        entry.setdefault(z,[]).append(poly)
    order=sorted(groups.values(),key=lambda d:-max(d))
    parts=[{z:sh.union_all(pols) for z,pols in d.items()} for d in order]
    return parts,supports,local,model


def clearance(a,b,reach=.55):
    best=(reach,0.,0.)
    for z,s in a.items():
        for zz,t in b.items():
            dz=max(abs(z-zz)-.16,0.)
            if dz<best[0]:
                best=min(best,(math.hypot(dz,s.distance(t)),z,zz))
    return best


def pivot(d,station=0.):
    """Longitudinal section of the deposited slabs at a transverse plane."""
    polys=[]
    for z,poly in d.items():
        if z>10.: continue
        lines=sh.get_parts(poly.intersection(LineString([(-12,station),(12,station)])))
        for ln in lines:
            if ln.length>1.e-6:
                polys.append(box(ln.bounds[0],round(z-.16,4),ln.bounds[2],z))
    return sh.union_all(polys)


def bearing(leg,truck,p):
    pin_z=p["pz"]+p["hp"]
    m=Point(0,pin_z)
    ts,ls=pivot(truck),pivot(leg)
    pins=[a for a in sh.get_parts(ts) if a.contains(m)]
    holes=[Polygon(q) for a in sh.get_parts(ls) for q in a.interiors if Polygon(q).contains(m)]
    if len(pins)!=1 or len(holes)!=1: return None
    pin,hole=pins[0],holes[0]
    seat=max(z for z,l in leg.items() if l.intersects(Point(3.,0.)))
    top=hole.bounds[3]-pin.bounds[3]
    bot=pin.bounds[1]-hole.bounds[1]
    target=U.C.unit_info("Gear_"+p.get("hand","L")+"_"+p["fam"].title())["SEAT"]-U.C.TABLE_Z
    # Bounds are NOT bearing travel: the slab corners can land first.
    # upright_travel measures first contact through the width on these same roads.
    return dict(pin=pin.bounds,bore=hole.bounds,top_bbox=top,bot_bbox=bot,section_gap=pin.distance(hole.exterior),
                seat=seat,target=target,ligament_at_v0=ls.boundary.difference(hole.exterior).distance(hole.exterior))


def support(leg,truck,stock):
    first=leg[min(leg)]
    base=round(min(leg)-.16,4)
    # Top-of-stock projected into the bottom outline. Check vertical
    # withdrawal by testing every support section against all lower solids.
    coverage=stock[max(stock)].intersection(first).area/first.area if stock else 0.
    # A truck slab starting exactly at the top of the stock can also touch it.
    g=min([1.]+[s.distance(a) for z,s in stock.items() for z1,a in truck.items()
                if round(z1-(.20 if z1==.20 else .16),4)<=z])
    return dict(start=base,area=first.area,gap=base-max(stock,default=0),coverage=coverage,withdraw=g,
                support_max=max(stock,default=0))


def mass(d,roads,model,p):
    u,v=(roads["x0"]+roads["x1"])*.5,(roads["y0"]+roads["y1"])*.5
    m=np.zeros_like(model)
    for z,a in d.items():
        idx=np.flatnonzero(model&(roads["zr"]==z))
        m[idx]=sh.intersects_xy(a,u[idx],v[idx])
    mass=roads["E"][m]*FA*.00124
    w=roads["ztop"][m]-roads["h"][m]*.5-p["hp"]-p["pz"]
    cg=np.average(np.array([u[m],v[m],w]),axis=1,weights=mass)
    return float(mass.sum()),cg,m


def detail(root):
    meta,r=read(root)
    results={}
    for name,p in meta["objects"].items():
        parts,sup,local,model=sections(r,name,p)
        row=results[name]=dict(parts=len(parts))
        print(name, "deposited components",[(min(d),max(d),round(sum(g.area for g in d.values()),2)) for d in parts][:10])
        if len(parts)!=2: continue
        leg,truck=parts
        row.update(clearance=clearance(leg,truck),support=support(leg,truck,sup),bearing=bearing(leg,truck,p))
        mass_g,cg,tm=mass(truck,local,model,p)
        leg_g,_,lm=mass(leg,local,model,p)
        assert not (tm&lm).any() and not (model&~(tm|lm)).any()
        angles=np.radians([0,15,25,53,68,70.27])
        row.update(mass=mass_g,leg_g=leg_g,cg=cg.tolist(),levers=(-cg[0]*np.cos(angles)+cg[2]*np.sin(angles)).tolist())
        print(name,json.dumps(row))
    (root/"deposition.json").write_text(json.dumps(results,indent=2))


if __name__=="__main__":
    for root in sys.argv[1:]: detail(Path(root))
