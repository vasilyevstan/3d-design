"""Key room in the (solid) body section: 20x20 square at Y0, best Z and at the defender's Z (34.5 as quoted, and 34.5x1.25), clearance to the outer skin and to any charcoal recess, at xc-12, xc, xc+12."""
import numpy as np, json, sys, trimesh
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
W,OUT=sys.argv[1:3]; D={k.replace("_"," "):v for k,v in np.load(W+"/n9x125.npz").items()}
BODY=["Fuselage-1","Fuselage-2","Fuselage-3","Fuselage-4"]
def sec(xc,names):
    ps=[]
    for k in names:
        m=trimesh.Trimesh(D[k].reshape(-1,3),np.arange(len(D[k])*3).reshape(-1,3)); m.merge_vertices(digits_vertex=5)
        s=m.section(plane_origin=[xc,0,0],plane_normal=[1,0,0])
        if s is None: continue
        p2,_=s.to_2D(to_2D=np.array([[0,1,0,0],[0,0,1,0],[1,0,0,-xc],[0,0,0,1]],float)); ps+= [p.buffer(0) for p in p2.polygons_full]
    return unary_union(ps) if ps else None
res=json.load(open(OUT))
for name,c in res["cuts"].items():
    xc=c["x"]; kr={}
    for dx in (-12,0,12):
        U=sec(xc+dx,BODY); outer=Polygon(max(getattr(U,"geoms",[U]),key=lambda g:g.area).exterior)
        nonwhite=sec(xc+dx,["Fuselage-2","Fuselage-3","Fuselage-4"])
        def clr(zc):
            k=box(-10,zc-10,10,zc+10)
            if not outer.contains(k): return None
            return dict(to_outer_skin=round(outer.exterior.distance(k),3),to_nonwhite=None if nonwhite is None else round(nonwhite.distance(k),3))
        zs=np.arange(outer.bounds[1]+10,outer.bounds[3]-10+1e-9,.1); best=max(((clr(z) or {"to_outer_skin":-1})["to_outer_skin"],z) for z in zs)
        mic=__import__("shapely").maximum_inscribed_circle(outer,tolerance=.001)
        kr["x%+d"%dx]=dict(x=xc+dx,section_solid=True,outer_bounds_yz=[round(b,3) for b in outer.bounds],outer_height=round(outer.bounds[3]-outer.bounds[1],3),outer_width=round(outer.bounds[2]-outer.bounds[0],3),
            max_inscribed_circle_d=round(2*mic.length,3),best_key_centre_z=round(float(best[1]),2),best=clr(best[1]),at_z34_5=clr(34.5),at_z43_125=clr(43.125))
    c["key20_room"]=kr
json.dump(res,open(OUT,"w"),indent=1)
for n,c in res["cuts"].items():
    for k,v in c["key20_room"].items(): print(n,k,v)
