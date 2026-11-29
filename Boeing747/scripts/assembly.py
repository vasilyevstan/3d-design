"""Check ordered fitting paths on the exported STLs, including interference inside sockets."""
import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


out=Path(sys.argv[sys.argv.index("--")+1])
geo=json.loads((out/"geometry.json").read_text())
dt=np.dtype([("n","<f4",3),("v","<f4",(3,3)),("attr","<u2")])


class Solid:
    def __init__(self,v,f):
        self.v,self.f=v,f.tolist()
        self.lo,self.hi=v.min(axis=0),v.max(axis=0)
        self.tree=self.at(np.zeros(3))

    def at(self,d):
        return BVHTree.FromPolygons((self.v+d).tolist(),self.f,all_triangles=True)

    def inside(self,p):
        if np.any(p<=self.lo) or np.any(p>=self.hi):
            return False
        d=Vector((.779,.471,.403)).normalized()
        pos=Vector(p)
        n=0
        while True:
            hit=self.tree.ray_cast(pos,d)[0]
            if hit is None:
                return n%2==1
            n+=1
            pos=hit+d*.00015


individual={}
groups={}
for group,parts in geo["parts"].items():
    vs,fs=[],[]
    count=0
    for p in parts:
        tri=np.fromfile(out/"stl"/p["stl"],dt,offset=84)["v"].astype(float)
        if not np.isfinite(tri).all():
            raise ValueError(f"{group}: invalid STL coordinates")
        v,ind=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True)
        f=ind.reshape(-1,3)
        solid=Solid(v,f)
        individual.setdefault(group,[]).append(solid)
        vs.append(v)
        fs.append(f+count)
        count+=len(v)
    groups[group]=Solid(np.vstack(vs),np.vstack(fs))

fixed=["Fuselage_L"]
results=[]


def insert(group,axis,travel):
    a=groups[group]
    tests=0
    for dist in np.linspace(travel,.035,int(np.ceil(travel/.12))+1):
        d=np.array(axis)*dist
        nearby=[k for k in fixed if np.all(a.hi+d>=groups[k].lo) and np.all(a.lo+d<=groups[k].hi)]
        if not nearby:
            continue
        moving=a.at(d)
        for k in nearby:
            hits=moving.overlap(groups[k].tree)
            if hits:
                tri=a.v[a.f[hits[0][0]]]+d
                raise ValueError(f"{group} blocked by {k} at {dist:.3f} mm, near {tri.mean(axis=0)}")
        tests+=1
    results.append(dict(group=group,travel_mm=travel,max_step_mm=.12,last_gap_mm=.035,nearby_poses_checked=tests))
    fixed.append(group)


for n in ("Front","Middle","Aft"):
    insert("Dowel_"+n,[0,1,0],5.0)
insert("Fuselage_R",[0,1,0],8)
for category in ("Wing_","Engine_","Gear_"):
    for j in geo["joints"]:
        if j["part"].startswith(category):
            insert(j["part"],j["axis"],j["travel"])
insert("Stand",[0,0,-1],16)

# Test expanded key cross-sections *inside* the actual cavity at the seated
# position, not just contacts between surfaces. .08 mm on each partner.
fits=[]
for j in geo["joints"]:
    host=[j["host"]] if j["host"]!="Fuselage" else ["Fuselage_L","Fuselage_R"]
    center=np.array(j["center"],dtype=float)
    axis=np.array(j["axis"])
    side_axes=[i for i in range(3) if axis[i]==0]
    for level in (-.36,0,.36):
        for u in (-1,0,1):
            for v in (-1,0,1):
                p=center+axis*level*j["engage"]
                p[side_axes[0]]+=u*(j["key"][0]/2+.16)
                p[side_axes[1]]+=v*(j["key"][1]/2+.16)
                if any(s.inside(p) for g in host for s in individual[g]):
                    raise ValueError(f"{j['part']} interference at enlarged key section {p}")
    residual=[round((b-a)/2-.16,3) for a,b in zip(j["key"],j["opening"])]
    if min(residual)<=0 or j["engage"]>=j["depth"]:
        raise ValueError(j)
    fits.append(dict(part=j["part"],residual_side_allowance_mm=residual,
                     nominal_engagement_mm=j["engage"],depth_spare_mm=round(j["depth"]-j["engage"],3)))
plane=[g for g in groups if g!="Stand"]
v=np.vstack([groups[g].v for g in plane])
span=v.max(axis=0)-v.min(axis=0)
if max(abs(span[0]-200),abs(span[1]-168.802))>.1:
    raise ValueError(span)
clear={}
stand=groups["Stand"]
for group in plane:
    if group.startswith(("Engine_","Gear_","Wing_")):
        d=min(stand.tree.find_nearest(Vector(p))[3] for p in groups[group].v)
        if d<.5:
            raise ValueError(f"{group} touches stand: {d}")
        clear[group]=round(d,3)
seat_gaps=[]
for x in (73,116):
    for dx,dy in ((0,1.8),(.95,-1.8),(-.95,1.8)):
        origin=Vector((x+dx,dy,3))
        hull=min(h[0].z for s in individual["Fuselage_L"]+individual["Fuselage_R"]
                 if (h:=s.tree.ray_cast(origin,Vector((0,0,1))))[0] is not None)
        hit=stand.tree.ray_cast(Vector((x+dx,dy,10)),Vector((0,0,-1)))[0]
        if hit is None or abs(hull-hit.z)>.02:
            raise ValueError(f"No common saddle bearing at {x+dx},{dy}: {hull}, {hit}")
        seat_gaps.append(round(hull-hit.z,4))
for x in np.arange(144,157,.1):
    z=max((h[0].z for s in individual["Fuselage_R"] if
           (h:=s.tree.ray_cast(Vector((x,.035,60)),Vector((0,0,-1))))[0] is not None),default=0.)
    if z>24.95:
        break
else:
    raise ValueError("Could not locate fin rising above the crown")
print("FIN",round(x,2),round(x/2,2),"%")
if not 147<=x<=152:
    raise ValueError(f"Fin root outside reference range: {x}")
report=dict(aircraft_xyz_mm=span.round(3).tolist(),fin_crown_station_mm=round(x,2),
            assembly=results,combined_fit_sections=fits,stand_to_hardware_mm=clear,
            saddle_bearing_gaps_mm=seat_gaps)
(out/"assembly.json").write_text(json.dumps(report,indent=2)+"\n")
print("ASSEMBLY:",len(results),"paths;",len(fits),"fit sections;","nearest gear/engine/wing to stand",min(clear.values()),"mm")
