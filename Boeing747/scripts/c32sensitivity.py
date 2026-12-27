"""AM39 signed central difference on exact right-body CAD, prior to slicing.

There are no bead caps in this calculation. Use the actual faceted CAD
pin and bore (constant across the eye) and transverse cuts through the
moving post at 0.001 mm. u=+.070 shifts the truck by -.070 in this frame.
"""
import json
import math
from pathlib import Path
import sys
import numpy as np
import shapely as sh
from shapely.geometry import Polygon, Point
from shapely.affinity import affine_transform
import upright as U


def trial(delta):
    args=dict(a1=1,a2=1,a3=4,a4=1,am16=True,solid=False,delta_r=delta)
    t,l,_,_,p=U.pair("body","trial",args,"R")
    origin=(0,0,-p["pz"])
    leg=l.translate(origin).rotate((-90,0,0))
    truck=t.translate(origin).rotate((-90,0,0))
    def loops(m,v):
        return [Polygon(a) for a in m.slice(float(v)).to_polygons()]
    pin,=[q for q in loops(truck,0) if q.contains(Point(0,0)) and q.area<2.]
    bore,=[q for q in loops(leg,0) if q.contains(Point(0,0)) and q.area<4.]
    assert abs(bore.convex_hull.area-bore.area)<1.e-7
    boundary=np.array(bore.exterior.coords)
    edges=np.diff(boundary,axis=0)
    normals=edges[:,[1,0]]*[1,-1]
    normals*=np.sign(np.sum(normals*boundary[:-1],axis=1))[:,None]
    limits=np.sum(normals*boundary[:-1],axis=1)
    pts=np.array(pin.exterior.coords)
    # Constant-section full post, including its connection to the crossbar.
    post,=[q for q in loops(truck,0) if q.bounds[0]>1 and q.bounds[3]>4.]
    stations=np.arange(-399,400)*.001
    profiles=[max(loops(leg,v),key=lambda q:q.area) for v in stations]
    def test(a):
        s,c=math.sin(math.radians(a)),math.cos(math.radians(a))
        placed=pts@np.array([[c,s],[-s,c]])-[.070,0.]
        gap=limits-(placed@normals.T).max(0)
        assert min(gap)>-1e-9
        mask=normals[:,1]<-1e-10
        drop=min(gap[mask]/-normals[mask,1])
        moving=affine_transform(post,[c,-s,s,c,-.070,-drop])
        areas=sh.area(sh.intersection(profiles,moving))
        return float(max(areas)),float(drop),float(stations[areas.argmax()])
    lo,hi=0.,16.
    assert test(lo)[0]==0 and test(hi)[0]>1.e-9
    while hi-lo>1.e-6:
        mid=(lo+hi)/2
        if test(mid)[0]>1.e-9: hi=mid
        else: lo=mid
    area,drop,v=test(hi)
    assert test(hi-.01)[0]==0
    return dict(edge=1.940+delta,angle=hi,clear=lo,drop=drop,v=v,area=area)


if __name__=="__main__":
    a,b=map(trial,(-.010,.010))
    k=(b["angle"]-a["angle"])/.020
    result=dict(minus=a,plus=b,k=k,delta_r=round(.075/k,3))
    print(result,flush=True)
    Path(sys.argv[1]).write_text(json.dumps(result,indent=2))
