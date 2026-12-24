"""N10 air-prep: x1.25 N9 airframe (body frame, about N9 origin), split candidates, bed fit, feature clearances, cut sections, part bounds. Measure only."""
import numpy as np, json, math, sys, trimesh, shapely
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
from scipy.spatial import ConvexHull
W=sys.argv[1]; D={k.replace("_"," "):v for k,v in np.load(W+"/n9x125.npz").items()}; BED=256.
BODY=["Fuselage-1","Fuselage-2","Fuselage-3","Fuselage-4"]; COL={"Fuselage-1":"white","Fuselage-2":"charcoal","Fuselage-3":"alloy","Fuselage-4":"red"}
CUTS={"a_challenger_C04":225.00,"b_defender_D07":263.584}
def bb(v): v=v.reshape(-1,3); return [v.min(0).round(3).tolist(),v.max(0).round(3).tolist(),np.ptp(v,0).round(3).tolist()]
def clipverts(t,x,fore):
    a=t.reshape(-1,3); keep=a[a[:,0]<=x] if fore else a[a[:,0]>=x]; cr=[]
    for k in range(3):
        l,r=t[:,k],t[:,(k+1)%3]; m=(l[:,0]<x)!=(r[:,0]<x); p,q=l[m],r[m]
        cr.append(p+((x-p[:,0])/(q[:,0]-p[:,0]))[:,None]*(q-p))
    return np.concatenate([keep,*cr])
def bedfit(v,extra_x=0.):
    xy=v[:,:2].copy()
    if extra_x: pass
    h=xy[ConvexHull(xy).vertices]; best=None
    for ang in np.arange(0,90,.025):
        c,s=math.cos(math.radians(ang)),math.sin(math.radians(ang)); r=h@np.array([[c,-s],[s,c]])
        e=np.ptp(r,0); m=max(e)
        if best is None or m<best[0]: best=(m,ang,e)
    return best
def fitrep(v,label,keyx=None):
    out={}
    for o,(perm,desc) in {"upright":((0,1,2),"belly down, crown up (N9 P1 orientation), rotated about Z"),
                          "on_side":((0,2,1),"lying on its side (Y down), rotated about the bed normal")}.items():
        p=v[:,perm]
        if keyx is not None:  # male key projection 12 mm along the cut normal, 20x20 at Y0
            xk,sign=keyx; kv=np.array([[xk+sign*12,dy,dz] for dy in (-10,10) for dz in (0,0)])
            kv=np.array([[xk+sign*12,-10,0],[xk+sign*12,10,0]])[:,perm] if o=="upright" else np.array([[xk+sign*12,0,30],[xk+sign*12,0,55]])
            p=np.concatenate([p,kv]) if o=="upright" else np.concatenate([p,kv])
        m,ang,e=bedfit(p); z=float(np.ptp(p[:,2]))
        out[o]=dict(desc=desc,rot_deg=round(float(ang),3),xy_extent=[round(float(e[0]),3),round(float(e[1]),3)],z=round(z,3),
                    fits=bool(m<=BED and z<=BED),margin_xy_per_side=round((BED-m)/2,3),margin_z=round(BED-z,3))
    return out
# --- features
body=np.concatenate([D[k] for k in BODY])
fv=D["Fuselage-1"].reshape(-1,3); xs=np.arange(0,fv[:,0].max()+1,1.)
bot=np.array([fv[(fv[:,0]>=x-1)&(fv[:,0]<x+1),2].min() if ((fv[:,0]>=x-1)&(fv[:,0]<x+1)).any() else np.inf for x in xs])
def inbody(v):  # vertices above the fuselage bottom at their station
    i=np.clip(np.round(v[:,0]).astype(int),0,len(xs)-1); return v[v[:,2]>bot[i]-0.05]
def islands(name):
    m=trimesh.Trimesh(D[name].reshape(-1,3),np.arange(len(D[name])*3).reshape(-1,3)); m.merge_vertices(digits_vertex=5)
    res=[]
    for c in m.split(only_watertight=False):
        v=c.vertices; res.append(dict(x=[float(v[:,0].min()),float(v[:,0].max())],y=[float(v[:,1].min()),float(v[:,1].max())],z=[float(v[:,2].min()),float(v[:,2].max())],faces=len(c.faces)))
    return res
feat={}
isl={k:islands(k) for k in ("Fuselage-2","Fuselage-3","Fuselage-4")}
for k,lst in isl.items():
    for i,q in enumerate(lst): feat[f"{COL[k]} island {i} (y {q['y'][0]:.1f}..{q['y'][1]:.1f}, z {q['z'][0]:.1f}..{q['z'][1]:.1f}, {q['faces']} f)"]=dict(kind=COL[k],x=q["x"])
def add(n,v,kind):
    if len(v): feat[n]=dict(kind=kind,x=[float(v[:,0].min()),float(v[:,0].max())])
for w in ("Wing-L","Wing-R"):
    v=D[w].reshape(-1,3); add(f"{w} root (|y|<=22.5, wing slot)",v[np.abs(v[:,1])<=22.5],"wing slot")
for s in ("Forward-spar-3","Aft-spar-3","Tail-spar-3"): add(f"{s} (key/slot through body)",D[s].reshape(-1,3),"spar slot")
for s in ("Stabilizer-L-3","Stabilizer-R-3"):
    v=D[s].reshape(-1,3); add(f"{s} root (|y|<=12.5)",v[np.abs(v[:,1])<=12.5],"stabiliser root")
add("Stand peg inside body (stand socket)",inbody(D["Stand"].reshape(-1,3)),"stand socket")
for g in ("N-leg","WL-leg","WR-leg","BL-leg","BR-leg","N7 N-stand white","N7 WL-stand white","N7 WR-stand white","N7 BL-stand white","N7 BR-stand white"):
    add(f"{g} inside body (gear bay/socket)",inbody(D[g].reshape(-1,3)),"gear bay")
add("N-doors",D["N-doors"].reshape(-1,3),"gear bay")
r=D["Fuselage-4"].reshape(-1,3); bigred=max(isl["Fuselage-4"],key=lambda q:q["z"][1]-q["z"][0])
feat["fin root (largest red island, leading edge)"]=dict(kind="fin root",x=bigred["x"])
def dist(xr,xc): a,b=xr; return 0.0 if a<=xc<=b else (a-xc if a>xc else xc-b)
# --- section
def section(xc):
    polys=[]
    for k in BODY:
        m=trimesh.Trimesh(D[k].reshape(-1,3),np.arange(len(D[k])*3).reshape(-1,3)); m.merge_vertices(digits_vertex=5)
        s=m.section(plane_origin=[xc,0,0],plane_normal=[1,0,0])
        if s is None: continue
        p2,_=s.to_2D(to_2D=np.array([[0,1,0,0],[0,0,1,0],[1,0,0,-xc],[0,0,0,1]],float))
        for pg in p2.polygons_full: polys.append((k,pg))
    U=unary_union([p.buffer(0) for _,p in polys]); parts=sorted(getattr(U,"geoms",[U]),key=lambda g:-g.area)
    main=parts[0]; ext=Polygon(main.exterior)
    rep=dict(colours=sorted(set(COL[k] for k,_ in polys)),pieces=len(parts),outer_perimeter=round(ext.length,3),outer_area=round(ext.area,3),
             material_area=round(U.area,3),outer_bounds_yz=[round(b,3) for b in ext.bounds],holes=len(main.interiors))
    if main.interiors:
        hole=max((Polygon(i) for i in main.interiors),key=lambda h:h.area)
        pts=[hole.exterior.interpolate(t,normalized=True) for t in np.linspace(0,1,720,endpoint=False)]
        th=np.array([ext.exterior.distance(p) for p in pts])
        rep.update(wall_min=round(float(th.min()),3),wall_median=round(float(np.median(th)),3),wall_max=round(float(th.max()),3),
                   cavity_bounds_yz=[round(b,3) for b in hole.bounds],cavity_area=round(hole.area,3))
        mic=shapely.maximum_inscribed_circle(hole,tolerance=.001); c=shapely.get_coordinates(mic)[0]
        rep["cavity_max_inscribed_circle"]=dict(d=round(2*mic.length,3),centre_yz=[round(float(c[0]),3),round(float(c[1]),3)])
        best=None
        for zc in np.arange(hole.bounds[1]+10,hole.bounds[3]-10+1e-9,.25):
            k=box(-10,zc-10,10,zc+10)
            if hole.contains(k):
                cl=hole.exterior.distance(k)
                if best is None or cl>best[0]: best=(cl,zc)
        rep["key20_fits"]=best is not None
        if best: rep["key20_best"]=dict(centre_yz=[0,round(float(best[1]),3)],clearance_to_skin=round(float(best[0]),3))
        rep["_hole"]=hole
    else:
        rep.update(solid=True)
    return rep
out=dict(scale=1.25,origin="N9 body frame origin (nose X0, Y0 centreline, Z as published body)",source="AirbusA380/AirbusA380.blend sha256 c33b70ed (repo 8599c18), scratch copy",cuts={})
whole=body.reshape(-1,3); out["body_whole_bounds"]=bb(whole); out["body_whole_fit"]=fitrep(whole,"whole")
for name,xc in CUTS.items():
    c=dict(x=xc,x_n9=round(xc/1.25,4))
    fore=clipverts(body,xc,True); aft=clipverts(body,xc,False)
    c["fore_bounds"]=bb(fore); c["aft_bounds"]=bb(aft)
    c["fore_fit_bare"]=fitrep(fore,"fore"); c["aft_fit_bare"]=fitrep(aft,"aft")
    c["fore_fit_with_12mm_male"]=fitrep(fore,"fore",(xc,1)); c["aft_fit_with_12mm_male"]=fitrep(aft,"aft",(xc,-1))
    fd=sorted(((round(dist(f["x"],xc),3),n,f["kind"],[round(a,3) for a in f["x"]],"fore" if f["x"][1]<xc else ("aft" if f["x"][0]>xc else "CUT THROUGH")) for n,f in feat.items()))
    c["feature_clearances_sorted"]=[dict(d=a,feature=n,kind=k,x=x,side=s) for a,n,k,x,s in fd]
    bykind={}
    for a,n,k,x,s in fd:
        bykind.setdefault(k,{}); 
        if s not in bykind[k]: bykind[k][s]=dict(d=a,feature=n,x=x)
    c["nearest_by_kind"]=bykind
    secs={}
    for dx in (-12,0,12):
        s=section(xc+dx); h=s.pop("_hole",None); secs["x%+d"%dx]=s
    c["sections"]=secs
    out["cuts"][name]=c
parts={}
groups={"Wing-L":["Wing-L"],"Wing-R":["Wing-R"],"Stabilizer-L":["Stabilizer-L-3"],"Stabilizer-R":["Stabilizer-R-3"],
 "Forward-spar":["Forward-spar-3"],"Aft-spar":["Aft-spar-3"],"Tail-spar":["Tail-spar-3"],"Stand (N7 D5 run5)":["Stand"],"N-doors":["N-doors"]}
for e in ("InL","InR","OutL","OutR"): groups[f"GP7270-{e} engine+pylon unit"]=[f"GP7270-{e}-{i}" for i in (1,2,3)]
for g in ("N","WL","WR","BL","BR"): groups[f"N7 stand gear {g} (white+alloy+charcoal)"]=[f"N7 {g}-stand {c}" for c in ("white","alloy","charcoal")]
for g in ("N","WL","WR","BL","BR"): groups[f"N6 table gear leg {g}"]=[f"{g}-leg"]
for g in ("WL","WR","BL","BR"): groups[f"N6 table bogie {g}"]=[f"{g}-bogie"]
groups["N6 table nose wheels"]=["N-wheels"]
for k,v in groups.items():
    vv=np.concatenate([D[n.replace(" ","_")] if n.replace(" ","_") in D else D[n] for n in v]).reshape(-1,3)
    b=bb(vv); parts[k]=dict(objects=v,body_frame_bounds_min=b[0],max=b[1],size=b[2],min_bed_square=round(float(bedfit(vv)[0]),3))
out["parts_1to200"]=parts
json.dump(out,open(sys.argv[2],"w"),indent=1); print("OK")
