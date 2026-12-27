"""Swept-road check.  Rotation about v keeps all transverse strips independent.

For each v strip, project each connected XY deposit onto u. Its rectangular
u,w envelope covers the full layer. Use all four separating axes between
two rectangles to obtain the forbidden *vertical displacement intervals*
at that angle. The bearing and the rest of the truck are tested separately.
"""
import hashlib
import math
import zipfile
import sys
from pathlib import Path
import json
import numpy as np
import shapely as sh
import upright_paths as P

PARAMS=dict(caps=56,step=.004,refine_caps=64,refine_step=.004,pitch=.001,
            area=1.e-9,bisect=.00005,scan=.25,du=[0.,-.07,.07],dv=[0.,-.16,.16],
            tolerance=.002,witness=.01,gravity=15,solver="AM40-v1")


def blob(path):
    raw=path.read_bytes()
    return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def binding(root,params=PARAMS):
    here=Path(__file__).parent
    with zipfile.ZipFile(root/"upright.gcode.3mf") as f:
        raw=f.read("Metadata/plate_1.gcode")
    return dict(stream_sha256=hashlib.sha256(raw).hexdigest(),
                parser_blob_sha={n:blob(here/n) for n in ("upright_travel.py","c32a.py","upright_paths.py","c32live.py",
                                                          "c30paths.py","roads_c26.py","c31p5g.py")},
                params_sha=hashlib.sha256(json.dumps(params,sort_keys=True,separators=(",",":")).encode()).hexdigest(),
                input_sha256={n:hashlib.sha256((root/n).read_bytes()).hexdigest()
                              for n in ("trial.json","nose.json") if (root/n).is_file()},
                params=params)


def bound(root,record):
    expected=binding(root)
    for key,value in expected.items():
        if record.get(key)!=value:
            raise ValueError("AM41 mismatch: "+key)
    return record["units"]


def rects(d,v0,v1,cz):
    z=np.array([z for z in d if z<cz+11.5])
    if v0==v1:
        geom=sh.intersection([d[h] for h in z],sh.LineString([(-12,v0),(12,v0)]))
    else:
        geom=sh.clip_by_rect([d[h] for h in z],-12,v0,12,v1)
    pieces,ids=sh.get_parts(geom,return_index=True)
    bounds=sh.bounds(pieces)
    valid=(bounds[:,2]-bounds[:,0])>1e-7
    a,_,b,_=bounds[valid].T
    top=z[ids[valid]]-cz
    h=np.where(z[ids[valid]]==.2,.10,.08)
    return np.column_stack(((a+b)/2,top-h,(b-a)/2,h))


def point_profiles(d,cz,planes):
    """Exact odd-even crossings of every outer and hole loop on a regular
    transverse grid. The half-open edge rule counts a shared vertex once.
    """
    profiles=[[] for _ in planes]
    for z,poly in d.items():
        if z>=cz+11.5: continue
        rings=sh.get_rings(sh.get_parts(poly))
        a,b=np.concatenate([np.stack((q[:-1],q[1:]),axis=1)
                             for q in map(sh.get_coordinates,rings)]).transpose(1,0,2)
        lo,hi=np.searchsorted(planes,[np.minimum(a[:,1],b[:,1]),np.maximum(a[:,1],b[:,1])])
        counts=hi-lo
        ix=np.repeat(np.arange(len(a)),counts)
        if not len(ix): continue
        ids=np.arange(len(ix))+np.repeat(lo-(np.cumsum(counts)-counts),counts)
        x=a[ix,0]+(planes[ids]-a[ix,1])*(b[ix,0]-a[ix,0])/(b[ix,1]-a[ix,1])
        order=np.lexsort((x,ids))
        assert np.array_equal(ids[order[::2]],ids[order[1::2]])
        h=.10 if z==.2 else .08
        for i,left,right in zip(ids[order[::2]],x[order[::2]],x[order[1::2]]):
            if right>left: profiles[i].append(((left+right)*.5,z-cz-h,(right-left)*.5,h))
    return [np.asarray(q).reshape(-1,4) for q in profiles]


def combine(leg,truck,cz,dv=0,step=.004,points=False,near=None):
    pairs=[]
    low=min(q.bounds[1] for z,q in leg.items() if z<cz+11.5)
    high=max(q.bounds[3] for z,q in leg.items() if z<cz+11.5)
    indices=range(math.floor(low/step),math.ceil(high/step)+int(points))
    if points:
        planes=np.array(indices)*step
        ls=point_profiles(leg,cz,planes)
        ts=point_profiles(truck,cz,planes+dv)
    for ii,i0 in enumerate(indices):
        v=i0*step
        end=v if points else (i0+1)*step
        l=ls[ii] if points else rects(leg,v,end,cz)
        if not len(l): continue
        t=ts[ii] if points else rects(truck,v+dv,end+dv,cz)
        # Rectangles whose radial intervals cannot meet under any
        # rotation and <= 1 mm XY-in-plane offset can never collide.
        def radius(a):
            x,z,w,h=a.T
            return np.hypot(np.maximum(abs(x)-w,0),np.maximum(abs(z)-h,0)),np.hypot(abs(x)+w,abs(z)+h)
        l0,l1=radius(l)
        t0,t1=radius(t)
        i,j=np.where((l0[:,None]<=t1+1)&(l1[:,None]>=t0-1))
        if near is not None:
            # Witness only: prune pairs unable to overlap anywhere within
            # +/- 0.1 degree of this angle and <=1 mm shift in either axis.
            rad=math.radians(near)
            x,z,w,h=t[j].T
            u,b,r,d=l[i].T
            s,c=math.sin(rad),math.cos(rad)
            guard=1.+np.hypot(x,z)*math.radians(.1)+np.hypot(w,h)
            keep=(abs(c*x-s*z-u)<=r+guard)&(abs(s*x+c*z-b)<=d+guard)
            i,j=i[keep],j[keep]
        pairs.append(np.column_stack((l[i],t[j],np.full(len(i),v))))
    a=np.vstack(pairs)
    # Separate bridges in the bearing from the fork/stop contacts.
    pin=(abs(a[:,4])+a[:,6] < .87)&(abs(a[:,5])<.86)
    return [np.ascontiguousarray(a[k].T) for k in (pin,~pin)]


def intervals(rect,angle,du=0,slope=0):
    """Leg fixed, rotating truck displaced (-du, -drop); positive drop is hanging."""
    s,c=math.sin(math.radians(angle)),math.cos(math.radians(angle))
    lx,lz,lw,lh,x,z,w,h,v=rect
    dx=c*x-s*z-du-lx
    dz=s*x+c*z-lz
    idx=np.flatnonzero((abs(dx)<lw+abs(c)*w+abs(s)*h+abs(slope))&(abs(dz)<lh+abs(s)*w+abs(c)*h+1))
    dx,dz=dx[idx],dz[idx]
    w,h,lw,lh=w[idx],h[idx],lw[idx],lh[idx]
    r=lh+abs(s)*w+abs(c)*h
    low,high=dz-r,dz+r
    for a,b,extent in ((1.,0.,lw+abs(c)*w+abs(s)*h),(c,s,w+abs(c)*lw+abs(s)*lh),(-s,c,h+abs(s)*lw+abs(c)*lh)):
        proj=dx*a+dz*b
        b+=slope*a
        if abs(b)<1e-10:
            low[abs(proj)>=extent]=np.inf
        else:
            low=np.maximum(low,proj/b-extent/abs(b))
            high=np.minimum(high,proj/b+extent/abs(b))
    return low,high,idx


def collision(rect,angle,drop,du=0,threshold=PARAMS["area"]):
    lo,hi,idx=intervals(rect,angle,du)
    if not len(idx): return None
    depth=np.minimum(drop-lo,hi-drop)
    hits=np.flatnonzero(depth>0.)
    if not len(hits): return None
    # A positive SAT overlap is only a broad phase. Clip the actual
    # rotated rectangles and use area, including for contact at a corner.
    s,c=math.sin(math.radians(angle)),math.cos(math.radians(angle))
    corners=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])
    best=hits[depth[hits].argmax()]
    for group in ([best],hits):
        lx,lz,lw,lh,x,z,w,h,v=rect[:,idx[group]]
        fixed=sh.box(lx-lw,lz-lh,lx+lw,lz+lh)
        pts=np.c_[x,z][:,None,:]+np.c_[w,h][:,None,:]*corners
        moving=sh.polygons(pts@np.array([[c,s],[-s,c]])-[du,drop])
        area=sh.area(sh.intersection(fixed,moving))
        if max(area)>threshold:
            i=group[area.argmax()]
            return dict(angle=angle,drop=drop,dz=float(depth[i]),rect=rect[:,idx[i]].tolist(),
                        area=float(max(area)))
    return None


def limits(pin,angle,du=0,slope=0):
    lo,hi,idx=intervals(pin,angle,du,slope)
    ok=hi>lo
    assert not ((lo<0)&(hi>0)&ok).any(), "pin binds at zero drop"
    return max(hi[ok&(hi<=0)]),min(lo[ok&(lo>=0)])


def sweep(pair,du=0,step=.25,mode="hang",sign=1,slope=0.,until=None,cache=None):
    pin,rest=pair
    check=[]
    def hit(a):
        up,down=limits(pin,a,du,slope)
        drop=down if mode=="hang" else up if mode=="load" else 0.
        check.append((a,drop))
        assert abs(drop)<=1 and abs(du+drop*slope)<=.4
        slab=rest
        if cache is not None:
            bucket=math.floor(a/5)
            if bucket not in cache:
                # Conservative broad phase: centre motion bounded by
                # radius * half-angle; include the entire rectangle.
                rad=math.radians(bucket*5+2.5)
                s,c=math.sin(rad),math.cos(rad)
                lx,lz,lw,lh,x,z,w,h,v=rest
                margin=np.hypot(w,h)+np.hypot(x,z)*math.radians(2.5)
                keep=(abs(c*x-s*z-lx)<=lw+.4+margin)&(abs(s*x+c*z-lz)<=lh+1.+margin)
                cache[bucket]=np.ascontiguousarray(rest[:,keep])
            slab=cache[bucket]
        return collision(slab,a,drop,du+drop*slope)
    last=0.
    for a in np.arange(0,until or (66 if sign>0 else 25),step):
        bad=hit(sign*a)
        if bad is not None:
            lo,hi=last,a
            while hi-lo>PARAMS["bisect"]:
                md=(lo+hi)/2.
                c=hit(sign*md)
                if c is not None: hi,bad=md,c
                else: lo=md
            bad["range"]=[float(min(v for _,v in check)),float(max(v for _,v in check))]
            bad["du"]=du+bad["drop"]*slope
            bad["clear"]=float(sign*lo)
            return bad
        last=a
    return None


def combos():
    for dv in PARAMS["dv"]:
        for du in PARAMS["du"]:
            for sign in (-1,1):
                yield f"{dv:.2f},{du:.2f},{sign}",dv,du,sign,0.
        for sign in (-1,1):
            yield f"ray{dv:.2f}/{sign}",dv,0.,sign,math.tan(math.radians(PARAMS["gravity"]))


def governing(row):
    selected=set()
    for sign in (-1,1):
        for ray in (False,True):
            keys=[k for k,v,u,s,g in combos() if s==sign and bool(g)==ray]
            for pick in (min,max):
                selected.add(pick(keys,key=lambda k:row[k]["angle"]))
    return selected|{"0.00,0.07,1","0.00,0.00,1","0.00,0.00,-1","ray0.00/1","ray0.00/-1"}


def replay(r,name,p,keys,caps,step):
    (l,t),_,_,_=P.sections(r,name,p,caps=caps)
    cz=p["hp"]+p["pz"]
    values={}
    for dv in PARAMS["dv"]:
        samples=[x for x in combos() if x[0] in keys and x[1]==dv]
        if not samples: continue
        pair=combine(l,t,cz,dv,step)
        cache={}
        for key,_,du,sign,slope in samples:
            values[key]=sweep(pair,du,sign=sign,slope=slope,cache=cache)
        del cache,pair
    assert set(values)==set(keys)
    return values


def witness(l,t,cz,dv,du,angle):
    pin,rest=combine(l,t,cz,dv,PARAMS["pitch"],True,angle)
    a=angle-math.copysign(PARAMS["witness"],angle)
    drop=limits(pin,a,du)[1]
    hit=collision(rest,a,drop,du,threshold=0.)
    assert hit is None,(a,hit)
    return dict(theta=a,drop=drop,pitch=PARAMS["pitch"],du=du,dv=dv,
                contact=False,threshold=0.)


def solve(meta,r,params=PARAMS,legacy=False):
    """Rebuild every contact, level and deletion witness without reading or writing a cache."""
    records={}
    for name,p in meta["objects"].items():
        (leg,truck),_,local,model=P.sections(r,name,p,caps=params["refine_caps"])
        body=p["fam"]=="body"
        _,cg,_=P.mass(truck,local,model,p)
        cz=p["hp"]+p["pz"]
        b=P.bearing(leg,truck,p)
        row=records[name]={}
        for dv in params["dv"]:
            pair=combine(leg,truck,cz,dv,step=params["refine_step"])
            cache={}
            pin,rest=pair
            up,down=limits(pin,0)
            seated=max(up,b["target"]-b["seat"])
            assert collision(rest,0,seated) is None
            assert collision(rest,0,up) is None
            assert collision(rest,0,down) is None
            level=dict(up=up,down=down,seat=b["seat"],target=b["target"],loaded_limit=b["seat"]+up,
                              float_mm=b["target"]-b["seat"]-up,loaded_eye_ground=min(leg)-.16+seated,
                              hanging_axis_extension=b["seat"]+down-b["target"])
            if dv==0: row["level"]=level
            for du in params["du"]:
                for sign in (-1,1):
                    key=f"{dv:.2f},{du:.2f},{sign}"
                    s=sweep(pair,du,step=params["scan"],sign=sign,cache=cache)
                    assert s is not None
                    s["extension"]=s["drop"]+b["seat"]-b["target"]
                    row[key]=s
            for sign in (-1,1):
                row[f"ray{dv:.2f}/{sign}"]=sweep(pair,step=params["scan"],sign=sign,slope=math.tan(math.radians(15)),cache=cache)
            if dv==0:
                for sign in (-1,1):
                    row[f"stand{sign}"]=row[f"ray0.00/{sign}"]
                    row[f"centred{sign}"]=sweep(pair,step=.25,sign=sign,mode="centre",cache=cache)
                    if p.get("variant",{}).get("delete_post") and name=="body_3":
                        continue
                    # Local fault at the actual first contact. Keep the pin,
                    # other stop and all deposits outside this stock patch.
                    hit=row[f"0.00,0.00,{sign}"]
                    x,z=hit["rect"][4:6]
                    delete=(abs(rest[4]-x)<.58)&(abs(rest[5]-z)<.7)&(abs(rest[8])<.85)
                    at=hit["angle"]+sign*.5
                    drop=limits(pin,at)[1]
                    assert collision(rest,at,drop) and not collision(rest[:,~delete],at,drop)
                    row[f"control{sign}"]=at
                if not body:
                    # AM15: use the real dropped contact on the gravity
                    # ray, not an assumed extra half degree of travel.
                    slope=math.tan(math.radians(15))
                    hit=row["stand-1"]
                    x,z=hit["rect"][4:6]
                    delete=(abs(rest[4]-x)<.58)&(abs(rest[5]-z)<.7)&(abs(rest[8])<.85)
                    at=hit["angle"]-.5
                    drop=limits(pin,at,slope=slope)[1]
                    assert collision(rest,at,drop,drop*slope) and not collision(rest[:,~delete],at,drop,drop*slope)
                    row["ray_control"]=at
                    print("NEGATIVE CONTROL OK",name,"AM15 removed down stop",at)
                assert collision(pin,0,down+.1) and collision(pin,0,up-.1)
                if "control1" in row:
                    print("NEGATIVE CONTROL OK",name,"each local stop deletion clears .50 degrees past contact; .10 overtravel hits pin at both ends")
                for tilt in (0,15):
                    beta=np.radians(tilt)
                    end=row["stand1" if tilt else "0.00,0.00,1"]["angle"]
                    angles=np.arange(0,end,.1)
                    drops=np.array([limits(pin,a,slope=np.tan(beta))[1] for a in angles])
                    q=np.radians(angles+tilt)
                    height=cg[0]*np.sin(q)+cg[2]*np.cos(q)-drops/np.cos(beta)
                    rise=height-np.minimum.accumulate(height)
                    row[f"gravity{tilt}"]=dict(net_fall=height[0]-height[-1],max_rise=max(rise),at=angles[rise.argmax()])
            del cache,pair,pin,rest
        def band(sign):
            values=[s["angle"] for k,s in row.items() if k.endswith(","+str(sign))]
            return [min(values),max(values)]
        row.update(climb=band(1),level_stop=band(-1))
        if not legacy:
            initial=replay(r,name,p,governing(row),params["caps"],params["step"])
            row["convergence"]={k:dict(first=x["angle"],refined=row[k]["angle"],
                delta=abs(x["angle"]-row[k]["angle"])) for k,x in initial.items()}
            worst=max(x["delta"] for x in row["convergence"].values())
            print("AM40",name,"max delta",worst,flush=True)
            assert worst<=params["tolerance"],row["convergence"]
            key=min((k for k,v,u,s,g in combos() if s==1 and not g),key=lambda k:row[k]["angle"])
            dv,du,_=map(float,key.split(","))
            row["witness"]=witness(leg,truck,cz,dv,du,row[key]["angle"])
            print("AM40",name,row["witness"],flush=True)
        print(name,row["level"],"first contact",row["0.00,0.00,-1"],row["0.00,0.00,1"],"envelopes",row["level_stop"],row["climb"],
              "15deg gravity-ray",row["stand-1"]["angle"],row["stand1"]["angle"],"zero-drop",row["centred1"]["angle"],flush=True)
    return records


def measure(root,legacy=False):
    params=dict(PARAMS,caps=6,step=.04,refine_caps=6,refine_step=.04) if legacy else PARAMS
    producer=binding(root,params)
    meta,r=P.read(root)
    assert meta["cost"]["sha256"]==producer["stream_sha256"]
    records=solve(meta,r,params,legacy)
    path=root/("legacy-travel.json" if legacy else "travel.json")
    assert producer==binding(root,params), "stream, parameters or parser changed during solve"
    path.write_text(json.dumps(dict(producer,units=records),indent=2))


if __name__=="__main__":
    for f in sys.argv[1:]:
        if f!="--legacy-control": measure(Path(f),"--legacy-control" in sys.argv)
