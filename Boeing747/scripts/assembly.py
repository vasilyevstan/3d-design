"""Check ordered fitting paths on the exported STLs, including interference inside sockets."""
import json
import math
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
# Host first: canoes follow their wing, fan inserts follow their engine.
pending=[j for c in ("Wing_","Engine_","Gear_") for j in geo["joints"] if j["part"].startswith(c)]
while pending:
    j=next((j for j in pending if j["host"]=="Fuselage" or j["host"] in fixed),None)
    if j is None:
        raise ValueError(f"No host fitted for {[j['part'] for j in pending]}")
    pending.remove(j)
    insert(j["part"],j["axis"],j["travel"])
stand_joint=next((j for j in geo["joints"] if j["part"]=="Stand"),None)
if stand_joint:
    # Lowered vertically onto the one-legged stand: along the tilted post axis.
    insert("Stand",stand_joint["axis"],stand_joint["travel"])

# Test expanded key cross-sections *inside* the actual cavity at the seated
# position, not just contacts between surfaces. .08 mm on each partner.
fits=[]
for j in geo["joints"]:
    host=[j["host"]] if j["host"]!="Fuselage" else ["Fuselage_L","Fuselage_R"]
    center=np.array(j["center"],dtype=float)
    axis=np.array(j["axis"])
    if "probes" in j:
        points=[np.array(p) for p in j["probes"]]
    else:
        side_axes=[i for i in range(3) if axis[i]==0]
        points=[]
        for level in (-.36,0,.36):
            base=center+axis*level*j["engage"]
            if j.get("round"):
                # Round seat: probe a circle just inside the bore.
                for k in range(16):
                    p=base.copy()
                    p[side_axes[0]]+=(j["key"][0]/2+.16)*np.cos(k*np.pi/8)
                    p[side_axes[1]]+=(j["key"][1]/2+.16)*np.sin(k*np.pi/8)
                    points.append(p)
                continue
            for u in (-1,0,1):
                for v in (-1,0,1):
                    p=base.copy()
                    p[side_axes[0]]+=u*(j["key"][0]/2+.16)
                    p[side_axes[1]]+=v*(j["key"][1]/2+.16)
                    points.append(p)
    for p in points:
        if any(s.inside(p) for g in host for s in individual[g]):
            raise ValueError(f"{j['part']} interference at enlarged key section {p}")
    residual=[round((b-a)/2-.16,3) for a,b in zip(j["key"],j["opening"])]
    # A floor stop seats the part on the cavity floor (engagement = depth).
    if min(residual)<=0 or j["engage"]>j["depth"] or (j["engage"]==j["depth"] and not j.get("floor_stop")):
        raise ValueError(j)
    fits.append(dict(part=j["part"],residual_side_allowance_mm=residual,probes=len(points),
                     nominal_engagement_mm=j["engage"],depth_spare_mm=round(j["depth"]-j["engage"],3)))
# Every tire rests on the ground plane, so the kit also stands on its gear.
tires=[]
for group,ax,yc in geo["tire_contacts"]:
    v=np.vstack([s.v for s,p in zip(individual[group],geo["parts"][group]) if p["feature"]=="Tire"])
    near=v[(abs(v[:,0]-ax)<.3)&(abs(v[:,1]-yc)<.5)]
    z=float(near[:,2].min())
    if abs(z)>.02:
        raise ValueError(f"{group} tire at x {ax}, y {yc} clears the ground by {z:.3f} mm")
    tires.append(round(z,4))
plane=[g for g in groups if g!="Stand"]
v=np.vstack([groups[g].v for g in plane])
span=v.max(axis=0)-v.min(axis=0)
if max(abs(span[0]-200),abs(span[1]-168.802))>.1:
    raise ValueError(span)
clear={}
neck=None
if "Stand" in groups:
    stand=groups["Stand"]
    for group in plane:
        if group.startswith(("Engine_","Gear_","Wing_")):
            d=min(stand.tree.find_nearest(Vector(p))[3] for p in groups[group].v)
            if d<.5:
                raise ValueError(f"{group} touches stand: {d}")
            clear[group]=round(d,3)
    # Below the socket mouth the post must stay clear of the belly.
    th=math.radians(geo["stand"]["pitch_deg"])
    up=np.array([-math.sin(th),0,math.cos(th)])
    below=stand.v[(stand.v-np.array(geo["stand"]["pivot"]))@up<-.3]
    neck=min(groups[h].tree.find_nearest(Vector(p))[3] for h in ("Fuselage_L","Fuselage_R") for p in below)
    if neck<.3:
        raise ValueError(f"Stand post touches the belly: {neck}")
    neck=round(neck,3)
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
            stand_neck_to_belly_mm=neck,tire_ground_z_mm=tires)
(out/"assembly.json").write_text(json.dumps(report,indent=2)+"\n")
print("ASSEMBLY:",len(results),"paths;",len(fits),"fit sections;",len(tires),"tires on the ground (max",
      max(map(abs,tires)),"mm);","nearest gear/engine/wing to stand",min(clear.values(),default=None),"mm; neck to belly",neck,"mm")
