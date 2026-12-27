"""Swept-road check.  Rotation about v keeps all transverse strips independent.

For each v strip, project each connected XY deposit onto u. Its rectangular
u,w envelope covers the full layer. Use all four separating axes between
two rectangles to obtain the forbidden *vertical displacement intervals*
at that angle. The bearing and the rest of the truck are tested separately.
"""
import math
import sys
from pathlib import Path
import json
import numpy as np
import shapely as sh
import upright_paths as P


def rects(d,v0,v1,cz):
    z=np.array([z for z in d if z<cz+11.5])
    geom=sh.clip_by_rect([d[h] for h in z],-12,v0,12,v1)
    pieces,ids=sh.get_parts(geom,return_index=True)
    bounds=sh.bounds(pieces)
    valid=(bounds[:,2]-bounds[:,0])>1e-7
    a,_,b,_=bounds[valid].T
    top=z[ids[valid]]-cz
    h=np.where(z[ids[valid]]==.2,.10,.08)
    return np.column_stack(((a+b)/2,top-h,(b-a)/2,h))


def combine(leg,truck,cz,dv=0,step=.08):
    pairs=[]
    for v in np.arange(-.8,2.9,step):
        l=rects(leg,v,v+step,cz)
        if not len(l): continue
        t=rects(truck,v+dv,v+dv+step,cz)
        # Rectangles whose radial intervals cannot meet under any
        # rotation and <= 1 mm XY-in-plane offset can never collide.
        def radius(a):
            x,z,w,h=a.T
            return np.hypot(np.maximum(abs(x)-w,0),np.maximum(abs(z)-h,0)),np.hypot(abs(x)+w,abs(z)+h)
        l0,l1=radius(l)
        t0,t1=radius(t)
        i,j=np.where((l0[:,None]<=t1+1)&(l1[:,None]>=t0-1))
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
    idx=np.flatnonzero((abs(dx)<lw+abs(c)*w+abs(s)*h+abs(slope)-1e-8)&(abs(dz)<lh+abs(s)*w+abs(c)*h+1))
    dx,dz=dx[idx],dz[idx]
    w,h,lw,lh=w[idx],h[idx],lw[idx],lh[idx]
    r=lh+abs(s)*w+abs(c)*h
    low,high=dz-r,dz+r
    for a,b,extent in ((1.,0.,lw+abs(c)*w+abs(s)*h),(c,s,w+abs(c)*lw+abs(s)*lh),(-s,c,h+abs(s)*lw+abs(c)*lh)):
        proj=dx*a+dz*b
        b+=slope*a
        if abs(b)<1e-10:
            low[abs(proj)>=extent-1e-8]=np.inf
        else:
            low=np.maximum(low,proj/b-extent/abs(b))
            high=np.minimum(high,proj/b+extent/abs(b))
    return low,high,idx


def collision(rect,angle,drop,du=0):
    lo,hi,idx=intervals(rect,angle,du)
    if not len(idx): return None
    depth=np.minimum(drop-lo,hi-drop)
    i=depth.argmax()
    if depth[i]<1e-7: return None
    return dict(angle=angle,drop=drop,dz=float(depth[i]),rect=rect[:,idx[i]].round(4).tolist())


def limits(pin,angle,du=0,slope=0):
    lo,hi,idx=intervals(pin,angle,du,slope)
    ok=hi>lo+1.e-8
    assert not ((lo<0)&(hi>0)&ok).any(), "pin binds at zero drop"
    return max(hi[ok&(hi<=0)]),min(lo[ok&(lo>=0)])


def sweep(pair,du=0,step=.5,mode="hang",sign=1,slope=0.,until=None):
    pin,rest=pair
    check=[]
    def hit(a):
        up,down=limits(pin,a,du,slope)
        drop=down if mode=="hang" else up if mode=="load" else 0.
        check.append((a,drop))
        return collision(rest,a,drop,du+drop*slope)
    last=0.
    for a in np.arange(0,until or (66 if sign>0 else 25),step):
        bad=hit(sign*a)
        if bad is not None:
            lo,hi=last,a
            while hi-lo>.005:
                md=(lo+hi)/2.
                c=hit(sign*md)
                if c is not None: hi,bad=md,c
                else: lo=md
            bad["range"]=[float(min(v for _,v in check)),float(max(v for _,v in check))]
            bad["du"]=du+bad["drop"]*slope
            return bad
        last=a
    return None


def measure(root):
    meta,r=P.read(root)
    records={}
    for name,p in meta["objects"].items():
        (leg,truck),_,local,model=P.sections(r,name,p)
        body=p["fam"]=="body"
        _,cg,_=P.mass(truck,local,model,p)
        cz=p["hp"]+p["pz"]
        b=P.bearing(leg,truck,p)
        row=records[name]={}
        for dv in (0.,-.16,.16):
            pair=combine(leg,truck,cz,dv,step=.04)
            pin,rest=pair
            up,down=limits(pin,0)
            seated=max(up,b["target"]-b["seat"])
            assert collision(rest,0,seated) is None
            assert collision(rest,0,up) is None
            assert collision(rest,0,down) is None
            row["level"]=dict(up=up,down=down,seat=b["seat"],target=b["target"],loaded_limit=b["seat"]+up,
                              float_mm=b["target"]-b["seat"]-up,loaded_eye_ground=min(leg)-.16+seated,
                              hanging_axis_extension=b["seat"]+down-b["target"])
            for du in (0.,-.07,.07):
                for sign in (-1,1):
                    key=f"{dv:.2f},{du:.2f},{sign}"
                    s=sweep(pair,du,step=.25,sign=sign)
                    assert s is not None
                    s["extension"]=s["drop"]+b["seat"]-b["target"]
                    row[key]=s
            if dv==0:
                for sign in (-1,1):
                    row[f"stand{sign}"]=sweep(pair,step=.25,sign=sign,slope=math.tan(math.radians(15)))
                    row[f"centred{sign}"]=sweep(pair,step=.25,sign=sign,mode="centre")
                    # Local fault at the actual first contact. Keep the pin,
                    # other stop and all deposits outside this stock patch.
                    hit=row[f"0.00,0.00,{sign}"]
                    x,z=hit["rect"][4:6]
                    delete=(abs(rest[4]-x)<.58)&(abs(rest[5]-z)<.7)&(abs(rest[8])<.85)
                    at=hit["angle"]+sign*.5
                    drop=limits(pin,at)[1]
                    assert collision(rest,at,drop) and not collision(rest[:,~delete],at,drop)
                    row[f"control{sign}"]=at
                assert collision(pin,0,down+.1) and collision(pin,0,up-.1)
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
        def band(sign):
            values=[s["angle"] for k,s in row.items() if k.endswith(","+str(sign))]
            return [min(values),max(values)]
        row.update(climb=band(1),level_stop=band(-1))
        print(name,row["level"],"first contact",row["0.00,0.00,-1"],row["0.00,0.00,1"],"envelopes",row["level_stop"],row["climb"],
              "15deg gravity-ray",row["stand-1"]["angle"],row["stand1"]["angle"],"zero-drop",row["centred1"]["angle"],flush=True)
        (root/"travel.json").write_text(json.dumps(records,indent=2))


if __name__=="__main__":
    for f in sys.argv[1:]: measure(Path(f))
