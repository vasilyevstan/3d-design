"""Measure exported world-STL source owners (NOT slice or mechanism sign-off).

python r10_audit.py NEW_RUN RUN7 SESSION_FILES  (coupon-requirements + Pillow)
Uses file hashes, triangle planes, manifold ray casts and independently stored
references. Always writes numeric results, including failed/open gates.
"""
import collections
import hashlib
import json
import math
import sys
from pathlib import Path

import manifold3d as md
import numpy as np
import trimesh
from shapely import LineString, Point, Polygon
from scipy.spatial import cKDTree

from r10_type import audit as type_audit, geometry, pieces

BODY="Pressure body | AC34 side and AC35 plan"
GLASS="Cockpit and cabin glazing | real inlays"
FIN="Vertical stabilizer"
RR=(1.5,2.,2.8,3.2,3.5,3.8)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def solid(v,f):return md.Manifold(md.Mesh64(np.array(v,dtype=float),np.array(f,dtype=np.uint64)))
def snapshot(p):
    a=np.load(p);return solid(a["v"],a["f"])
def py(v):
    if isinstance(v,np.ndarray):return v.tolist()
    if isinstance(v,np.generic):return v.item()
    raise TypeError(type(v))


class Layout:
    def __init__(self,dir):
        self.dir=dir/"layout-stls";self.index=json.loads((self.dir/"layout.json").read_text())["parts"]
        self.ms={};self.ts={}
    def get(self,name):
        if name not in self.ms:
            rec=self.index[name];p=self.dir/rec["file"];assert sha(p)==rec["sha256"]
            tm=trimesh.load(p);m=solid(tm.vertices,tm.faces);assert m.status()==md.Error.NoError and m.volume()>0,name
            self.ms[name]=m;self.ts[name]=tm
        return self.ms[name]
    def vertices(self,name):
        self.get(name);return self.ts[name].vertices


def section(mesh,axis,h):
    rot=[(0,-90,0),(90,0,0),(0,0,0)][axis]
    a=mesh.rotate(rot).slice(h).to_polygons()
    if not a:return np.empty((0,3))
    xy=np.concatenate(a)
    if axis==0:return np.c_[np.full(len(xy),h),xy[:,1],-xy[:,0]]
    if axis==1:return np.c_[xy[:,0],np.full(len(xy),h),-xy[:,1]]
    return np.c_[xy,np.full(len(xy),h)]


def first(m,a,b):
    h=m.ray_cast(a,b)
    return np.array(h[0].position) if h else None


def symmetry(m,centre):
    b=m.bounding_box();rr=[]
    for z in np.linspace(b[2]+.025,b[5]-.025,20):
        p=section(m,2,z)
        if len(p):rr.append(p[:,1].min()+p[:,1].max()-2*centre)
    return max(abs(v) for v in rr)


def pylons(layout,reg):
    out={}
    for n,g in reg["pylons"].items():
        p=layout.get("Pylon "+n);w=layout.get("Wing "+n[-1]);c=layout.get("GP7270 fan cowl "+n)
        b=p.bounding_box();values=[[],[]]
        for x in np.arange(b[0],b[3],.25):
            for y in np.arange(b[1],b[4]+.001,.25):
                a=[x,y,40];z=[x,y,-10];h=first(p,a,z);q=first(w,a,z)
                if h is not None and q is not None:
                    values[int(x>g["LE"]+.15*(g["TE"]-g["LE"]))].append(h[2]-q[2])
        cw=p^c;ww=p^w
        out[n]=dict(LE_delta=max(values[0],default=None),aft_delta=max(values[1],default=None),
                    samples=list(map(len,values)),cowl_contact_mm2=cw.project().area(),
                    wing_contact_mm2=ww.project().area(),wing_overlap_mm3=ww.volume(),
                    cowl_overlap_mm3=cw.volume(),wing_gap=p.min_gap(w,1),cowl_gap=p.min_gap(c,1),
                    symmetry=symmetry(p,g["y"]))
    return out


def fan(layout,reg,old=False):
    result={}
    for key,data in reg["pylons"].items():
        x,y,z=[data[a] for a in ("x","y","z")]
        fan=layout.get("Fan plane and spinner "+key)
        lip=layout.get("Alloy intake lip "+key).bounding_box()[3]
        mins=dict(relief=1e3,foot=1e3,width=1e3,gap=1e3,lip_setback=1e3,face_stock=1e3,face_setback=1e3)
        byradius={str(r):[] for r in RR};counts=[]
        for j in range(16):
            rib=layout.get("Fan rib "+key+str(j));nprobes=0
            for r in RR:
                # Angle is found from actual STL top-view rib boundaries;
                # determine each radial intersection by triangle-boundary
                # bisection. No credit for face or cowl material at the ray.
                a0=2*math.pi*j/16
                def ray(a,obj):
                    yy=y+r*math.cos(a);zz=z+r*math.sin(a)
                    return obj.ray_cast((x-.5,yy,zz),(x+5,yy,zz))
                angles=np.linspace(a0-.22,a0+(.8 if old else .54),55)
                idx=[i for i,a in enumerate(angles) if ray(a,rib)]
                if not idx:continue
                ls,rs=idx[0],idx[-1];ends=[]
                for off,inside,outside in ((-1,ls,ls-1),(1,rs,rs+1)):
                    h=angles[inside];v=angles[outside] if 0<=outside<len(angles) else h+off*.18
                    for _ in range(15):
                        mid=(h+v)/2
                        if ray(mid,rib):h=mid
                        else:v=mid
                    ends.append(h)
                aa=sum(ends)/2;hs=ray(aa,rib);ff=ray(aa,fan)
                if len(hs)<2 or len(ff)<2:continue
                width=2*r*math.sin((ends[1]-ends[0])/2)
                for k,v in dict(relief=ff[0].position[0]-hs[0].position[0],foot=hs[-1].position[0]-ff[0].position[0],
                        width=width,lip_setback=hs[0].position[0]-lip,face_setback=ff[0].position[0]-lip,
                        face_stock=ff[-1].position[0]-ff[0].position[0]).items():mins[k]=min(mins[k],v)
                byradius[str(r)].append((ends[0],ends[1],ff[0].position[0]-hs[0].position[0]))
                nprobes+=1
            counts.append(nprobes)
        for r in RR[1:]:
            edges=byradius[str(r)]
            if len(edges)==16:
                for i,e in enumerate(edges):
                    gap=(edges[(i+1)%16][0]-e[1])%(2*math.pi)
                    mins["gap"]=min(mins["gap"],2*r*math.sin(gap/2))
        result[key]=dict(minima=mins,rib_radius_probes=counts,
                         relief_at_radii=[min((e[2] for e in byradius[str(r)]),default=None) for r in RR])
    return result


def cap_index(own):
    a=own.to_mesh64();v=np.asarray(a.vert_properties)[:,:3]
    tri=v[np.asarray(a.tri_verts,dtype=int)]
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1.e-25)
    return tri,n,tri.min(axis=1),tri.max(axis=1)


def boundary_hit(index,p,n,eps):
    """Hit the ORIGINAL normal line on actual owner triangles, not a shifted ray.
    STL quantization gives true edge/corner ties. Take the nearest point to the
    line on each candidate triangle; admit at most two float32 ULPs. At a shared
    cap/wall edge choose the outward face among coincident foremost hits. Never
    prefilter on the correspondence gate's 30°, .05 or ±.03 thresholds.
    """
    verts,norm,lo,hi=index
    ids=np.flatnonzero(np.all((hi>=p-abs(n)-eps)&(lo<=p+abs(n)+eps),axis=1))
    if not len(ids):return None
    tri=verts[ids]-p
    axial=tri@n;proj=tri-axial[:,:,None]*n
    a,b,c=proj.transpose(1,0,2);den=np.cross(b-a,c-a)@n
    good=abs(den)>1.e-18
    w=np.stack([np.cross(b,c)@n,np.cross(c,a)@n,np.cross(a,b)@n],axis=1)
    w/=np.where(good,den,1)[:,None]
    inner=good & (w.min(axis=1)>=0)
    points=[np.einsum("ni,nij->nj",w[inner],tri[inner])];faces=[ids[inner]]
    for i in range(3):
        j=(i+1)%3;e=proj[:,j]-proj[:,i]
        t=np.clip(-np.einsum("nj,nj->n",proj[:,i],e)/np.maximum(np.einsum("nj,nj->n",e,e),1.e-30),0,1)
        points.append(tri[:,i]+t[:,None]*(tri[:,j]-tri[:,i]));faces.append(ids)
    delta=np.concatenate(points);f=np.concatenate(faces);along=delta@n
    lateral=np.linalg.norm(delta-along[:,None]*n,axis=1)
    valid=(abs(along)<=1.)&(lateral<=eps)
    if not valid.any():return None
    ties=np.flatnonzero(valid & (along>=max(along[valid])-eps))
    k=ties[np.lexsort((lateral[ties],-(norm[f[ties]]@n)))[0]]
    return p+delta[k],norm[f[k]]


def glyph_probe(mask,own,host,sgn):
    x0,z0,x1,z1=mask.bounds
    expected=[]
    for x in np.arange(math.ceil(x0*10),math.floor(x1*10)+1)/10:
        for z in np.arange(math.ceil(z0*10),math.floor(z1*10)+1)/10:
            if mask.contains(Point(x,z)):expected.append((x,z,False))
    for loop in [mask.exterior,*mask.interiors]:
        for i in range(math.ceil(loop.length/.1)):
            p=loop.interpolate(i*.1);expected.append((p.x,p.y,True))
        expected.extend((x,z,True) for x,z in list(loop.coords)[:-1])
    idx=cap_index(own);maxstep=maxang=maxlat=0.;mindep=None;found=bad=edge_hits=0
    for x,z,edge in expected:
        h=host.ray_cast((x,sgn*30,z),(x,-sgn*30,z))
        if not h:continue
        p=np.array(h[0].position);n=np.array(h[0].normal)
        eps=2*float(np.spacing(np.float32(max(abs(p)))))
        hs=own.ray_cast(p+n,p-n)
        if edge or not hs or Point(x,z).distance(mask.boundary)<=eps:
            hit=boundary_hit(idx,p,n,eps)
            if hit is None:continue
            point,normal=hit;edge_hits+=1
        else:
            point,normal=hs[0].position,hs[0].normal
        dn=np.asarray(point)-p
        step=float(n@dn);lat=np.linalg.norm(dn-step*n)
        angle=math.degrees(math.acos(np.clip(n@normal,-1,1)))
        maxstep=max(maxstep,abs(step));maxlat=max(maxlat,lat);maxang=max(maxang,angle)
        found+=1;bad+=int(abs(step)>.03 or lat>.05 or angle>30)
        if not edge and len(hs)>1:
            dep=np.linalg.norm(np.array(hs[0].position)-hs[1].position)
            mindep=dep if mindep is None else min(mindep,dep)
    return dict(expected=len(expected),found=found,missing=len(expected)-found,bad_hits=bad,max_abs_step=maxstep,
                max_angle=maxang,max_lateral=maxlat,edge_triangle_hits=edge_hits,
                inside_min_ray_stock_including_stroke_edges=mindep)


def glyphs(layout,run):
    masks=json.loads((run/"glyph-register.json").read_text())
    refs={w:snapshot(run/("uncut-pressure-body.npz" if w=="MERIDIAN" else "uncut-fin.npz")) for w in ("MERIDIAN","380")}
    out={}
    for name,v in masks.items():
        own=layout.get(name)
        out[name]=[]
        for n,loops in enumerate(v["loops"]):
            p=geometry(loops)
            # Distinct glyphs of a word are disjoint solids under the one
            # slot owner. Do not query host/other letters for a missing cap.
            bounds=p.bounds
            opts=[m for m in own.decompose() if m.volume()>0 and
                  abs((m.bounding_box()[0]+m.bounding_box()[3])/2-(bounds[0]+bounds[2])/2)<.10]
            ownletter=opts[0] if len(opts)==1 else md.Manifold()
            out[name].append(glyph_probe(p,ownletter,refs[v["word"]],v["side"]))
    return out


def pane_data(layout,reg):
    glass=layout.get(GLASS);body=layout.get(BODY)
    fp=layout.dir.parent/"uncut-pressure-body.npz"
    uncut=snapshot(fp) if fp.exists() else None
    cells=[m for m in glass.decompose() if m.volume()>1.e-6]
    r={}
    for s in (-1,1):
        allp=[c for c in cells if c.bounding_box()[0]<13 and (c.bounding_box()[1]+c.bounding_box()[4])*s>0]
        parts=sorted(allp,key=lambda m:m.bounding_box()[0])
        if len(parts)!=3:r[str(s)]={"count":len(parts)};continue
        p=parts[0];b=p.bounding_box()
        pts=[];dist=[];relief=[];nref=np.array([-1,reg["pane1_plane"][0]*s,reg["pane1_plane"][1]])
        nref/=np.linalg.norm(nref)
        mask=Polygon(reg["pane1_yz"]);A,B,C=reg["pane1_plane"]
        for y in np.arange(.24,2.50,.075):
            for z in np.arange(18,21,.075):
                if not mask.contains(Point(y,z)):continue
                h=first(p,(0,s*y,z),(12,s*y,z))
                if h is None:continue
                pts.append(h);dist.append((h[0]-(A*y+B*z+C))/np.linalg.norm([1,A,B]))
                if uncut is not None:
                    u=first(uncut,h+1.5*nref,h-1.5*nref)
                    if u is not None:relief.append((u-h)@nref)
        pts=np.array(pts)
        if len(pts):
            cc=pts-pts.mean(axis=0);n=np.linalg.svd(cc,full_matrices=False)[2][-1]
            residual=max(abs(cc@n))
        else:residual=None
        side_errors=[]
        for m,expected in zip(parts[1:],[reg["trace"]["pane2_xz"],reg["trace"]["pane3_xz"]]):
            shape=m.rotate((-90,0,0)).project().to_polygons()
            if len(shape):side_errors.append(Polygon(shape[0]).hausdorff_distance(Polygon(expected)))
        # Witness the photographed No.1 sill (stroke 232), not the four white
        # masking paths. Upper edge of No.1 is occluded in the side drawing.
        side_line=np.array(reg["trace"]["pane1_side_line"]);sill=LineString(side_line)
        # Evaluate the *visible* cap/sill, not the projection of its buried
        # foot. A ray that reaches the white host first is not a visible pane.
        ys=np.linspace(b[1]+.0005,b[4]-.0005,91);vis=[]
        for yy in ys:
            row=[]
            for zz in np.arange(b[2]+.0002,b[5],.0125):
                q=first(p,(0,yy,zz),(12,yy,zz))
                if q is None:continue
                h=first(body,(0,yy,zz),(12,yy,zz))
                if h is None or q[0]<=h[0]+.0001:row.append(q)
            if row:vis.append([abs(yy),row[0][2],row[0][0]])
        vis.sort()
        # The upturn at a rounded corner is not the lower sill. Use the same
        # fractional 0..95% span of the visible pane for both old and new.
        vis=[v for v in vis if v[0]<=vis[0][0]+.95*(vis[-1][0]-vis[0][0])] if vis else []
        sidemodel=LineString([(v[2],v[1]) for v in vis]) if len(vis)>1 else None
        # Exposed mullion widths: actual cap faces (triangle normals outward)
        # sampled along both boundary loops. Buried feet are not mullions.
        border=[]
        for cell in parts:
            obj=cell.to_mesh64();vv=np.asarray(obj.vert_properties)[:,:3];ff=np.asarray(obj.tri_verts)
            pts0=vv[ff];nn=np.cross(pts0[:,1]-pts0[:,0],pts0[:,2]-pts0[:,0])
            nn/=np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-20)
            # A glazing cap is either the No.1 plane or the original swept
            # exterior; a +/-Y projection tool's walls have zero Y normal.
            if cell is p and "run7" not in layout.dir.parent.name:
                exposed=(nn@nref)>.999
            else:
                exposed=nn[:,1]*s>.015
                # Exclude sides of front X cutter and backs of Y cutters.
                if cell is p:exposed&=nn[:,0]<-.08
            ids=ff[exposed];es=collections.Counter(tuple(sorted((int(i),int(j)))) for row in ids for i,j in zip(row,np.roll(row,-1)))
            points=[]
            for (i,j),n in es.items():
                if n!=1:continue
                a,b0=vv[i],vv[j];points.extend(np.linspace(a,b0,1+max(1,math.ceil(np.linalg.norm(b0-a)/.015))))
            border.append(np.asarray(points))
        mull=[float(min(cKDTree(b0).query(a)[0])) if len(a) and len(b0) else None for a,b0 in zip(border,border[1:])]
        r[str(s)]=dict(count=len(parts),pillar_half=min(abs(b[1]),abs(b[4])),
                       sill_delta=np.ptp([v[1] for v in vis]) if vis else None,
                       facet_plane_residual=residual,normal_recess_range=[min(dist),max(dist)] if dist else [],
                       uncut_normal_recess=[min(relief),max(relief)] if relief else [],uncut_recess_probes=len(relief),
                       exposed_pane_widths=[np.ptp(e[:,1 if j==0 else 0]) if len(e) else None for j,e in enumerate(border)],
                       face_probes=len(pts),side_2_3_trace_error=side_errors,
                       side_1_visible_sill_error=sidemodel.hausdorff_distance(sill) if sidemodel is not None else None,
                       exposed_mullions=mull,buried_cell_clearances=[parts[i].min_gap(parts[i+1],2) for i in range(2)],
                       body_contact=[body.min_gap(m,.2) for m in parts])
    return r


def compute(run,base,files):
    reg=json.loads((run/"exterior-register.json").read_text());tr=reg["trace"];new=Layout(run);old=Layout(base)
    for name in new.index:new.get(name)
    body=new.get(BODY);wing=new.get("Wing R")
    rep=dict(stage="source CAD only; no G-code, final gear registration, print or release",gates={},controls={})
    G=rep["gates"];C=rep["controls"]
    G["S1_fin"]=symmetry(snapshot(run/"uncut-fin.npz"),0)
    G["S1_finished_fin"]=symmetry(new.get(FIN)+new.get("380-1")+new.get("3801"),0)
    C["S1_run7_fin"]=symmetry(old.get(FIN),0)
    G["S1_pylon_mirror"]={}
    for k in ("In","Out"):
        left=new.get("Pylon "+k+"L");mirror=new.get("Pylon "+k+"R").mirror((0,1,0))
        A,B=[trimesh.Trimesh(np.asarray(m.to_mesh64().vert_properties)[:,:3],np.asarray(m.to_mesh64().tri_verts),process=False)
             for m in (left,mirror)]
        G["S1_pylon_mirror"][k]=max(np.max(trimesh.proximity.closest_point_naive(a,np.vstack([b.vertices,b.triangles_center]))[1])
                                      for a,b in [(A,B),(B,A)])
    G["S2"]=pylons(new,reg);C["S2_run7"]=pylons(old,reg)
    G["S2_actual_assembled_preview"]=json.loads((run/"installed-pylon-preview.json").read_text())
    G["S3"]=[];C["S3_run7"]=[]
    for y,z,kind in tr["wing_lower"]:
        # In a canoe's axial zone lower envelope is intentionally deeper. The
        # original pre-canoe foil minimum lies ahead of all fairings.
        G["S3"].append([y,z,min(section(wing,1,y)[:,2]),kind])
        C["S3_run7"].append([y,z,min(section(old.get("Wing R"),1,y)[:,2])])
    # Actual closed wing cross sections around the fairing peak, comparing
    # to the immediately adjacent unfaired lower-skin trace.
    G["S4"]=[]
    for c in reg["canoes"]:
        s=1 if c["wing"]=="R" else -1;w=new.get("Wing "+c["wing"]);x=c["peak_x"];y=s*c["y"]
        def underside(dy):return first(w,(x,y+dy,-10),(x,y+dy,30))[2]
        f0,f1=underside(-.65),underside(.65)
        # Elliptical face is widest on its vertical midplane. A horizontal
        # ray there measures the actual finished width, not the residual depth
        # of a threshold below the lower wing.
        zz=underside(0)+.59
        hs=w.ray_cast((x,y-.62,zz),(x,y+.62,zz))
        ys=[h.position[1] for h in hs]
        G["S4"].append(dict(wing=c["wing"],y=y,depth=(f0+f1)/2-underside(0),
                    measured_y=(ys[-1]+ys[0])/2 if len(ys)>=2 else None,
                    width=ys[-1]-ys[0] if len(ys)>=2 else None,tip=c["tip"],TE=c["te"]))
    badcanoe=md.Manifold.sphere(1,96).scale((3,.30,.59))
    ys=[h.position[1] for h in badcanoe.ray_cast((0,-1,0),(0,1,0))]
    C["S4_narrow"]=dict(width=ys[-1]-ys[0],limits=[.9,1.1])
    G["S5_type"]=type_audit(run)
    G["D12"]=glyphs(new,run)
    G["S5_parity"]={};C["S5_parity_run7"]={}
    for dataset,tab in [(new,G["S5_parity"]),(old,C["S5_parity_run7"])]:
        for word in ("MERIDIAN","380"):
            l=dataset.get(word+"-1").bounding_box();r=dataset.get(word+"1").bounding_box()
            tab[word]=max(abs(l[i]-r[i]) for i in [0,3])
    G["D12_fin_core"]=None
    fl=new.get("380-1");fr=new.get("3801")
    # Minimum distance between actual buried colour stocks, including any
    # pair of projected strokes that approach on opposite sides.
    G["D12_fin_core"]=fl.min_gap(fr,2.)
    C["D12_deleted"]=glyph_probe(geometry(json.loads((run/"glyph-register.json").read_text())["3801"]["loops"][0]),
                                 md.Manifold(),snapshot(run/"uncut-fin.npz"),1)
    from shapely import box
    testhost=md.Manifold.cube((4,1,4)).translate((-2,-1,-2))
    block=md.Manifold.cube((1,.30,1)).translate((-.5,-.3,-.5))
    C["D12_mixed"]=[glyph_probe(box(-.5,-.5,.5,.5),block.translate((0,dz,0)),testhost,1) for dz in [0,.64,.81]]
    C["D12_run7"]={}
    C["D12_run7_correspondence"]={}
    for side in (-1,1):
        # Native run7 glyph positions vs native run7, not against the shifted fin.
        v=old.vertices("380"+str(side));fin=old.get(FIN)
        off=[side*(p[1]-hit[1]) for p in v if (hit:=first(fin,(p[0],side*5,p[2]),(p[0],-side*5,p[2]))) is not None]
        C["D12_run7"][str(side)]=[min(off),max(off)]
        for word,host in [("380",fin),("MERIDIAN",old.get(BODY))]:
            name=word+str(side);rr=[]
            for own in old.get(name).decompose():
                if own.volume()<=0:continue
                # Only old X/Z outlines register expected points; Y comes
                # independently from the old host and is measured on its owner.
                for poly in pieces(geometry(own.rotate((-90,0,0)).project().to_polygons())):
                    if poly.area>1.e-6:rr.append(glyph_probe(poly,own,host,side))
            C["D12_run7_correspondence"][name]=rr
    ref=snapshot(run/"uncut-pressure-body.npz")
    words=json.loads((run/"glyph-register.json").read_text())
    G["D13"]=[]
    for door in reg["doors"]:
        s=door["side"];m=Polygon(door["outer"])-Polygon(door["inner"])
        p=door["outer"];q=door["inner"]
        x=(max(v[0] for v in p)+max(v[0] for v in q))/2
        z=(max(v[1] for v in p)+min(v[1] for v in p))/2
        a=ref.ray_cast((x,30*s,z),(x,-30*s,z))[0]
        h=first(body,(x,30*s,z),(x,-30*s,z));depth=(np.array(a.position)-h)@a.normal
        # Both vertical walls at mid-height are straight in X. Locate each
        # transition on the *exported host* at half the nominal channel depth
        # (not a slicer-opening surrogate). Keep the drawing masks separate.
        def wall(inside,outside):
            for _ in range(24):
                xx=(inside+outside)/2
                u=ref.ray_cast((xx,30*s,z),(xx,-30*s,z))[0]
                k=first(body,(xx,30*s,z),(xx,-30*s,z))
                if (np.array(u.position)-k)@u.normal>.10:inside=xx
                else:outside=xx
            return (inside+outside)/2
        measured_width=wall(x,x+.42)-wall(x,x-.42)
        gaps=[m.distance(Polygon(poly)) for sign,_,poly in reg["windows"] if sign==s]
        gaps += [m.distance(geometry(loops)) for loops in words["MERIDIAN"+str(s)]["loops"]]
        G["D13"].append(dict(side=s,id=door["id"],side_edge_normal_depth=depth,
                             side_edge_width=max(v[0] for v in p)-max(v[0] for v in q),
                             actual_mid_depth_opening=measured_width,inlay_gap=min(gaps)))
    G["S6_windows"]=dict(count=len(reg["windows"]),main_xmax=max(max(p[0] for p in poly) for _,deck,poly in reg["windows"] if deck=="M"))
    def cabin(l):
        boxes=np.array([p.bounding_box() for p in l.get(GLASS).decompose() if p.volume()>1.e-6])
        m=boxes[(boxes[:,0]>13)&(boxes[:,2]<21)]
        return dict(cabin=int(sum(boxes[:,0]>13)),cockpit=int(sum(boxes[:,0]<13)),
                    main_xmax=max(m[:,3]),main=int(len(m)),upper=int(sum(boxes[:,2]>21)))
    G["S6_windows"]["export"]=cabin(new);C["S6_run7"]=cabin(old)
    G["host_glass_overlap_mm3"]=(body^new.get(GLASS)).volume()
    G["S7"]=pane_data(new,reg);C["S7_run7"]=pane_data(old,reg)
    sample_plane=md.Manifold.cube((.5,2,2)).translate((.20,-1,-1))
    C["S7_deep"]=dict(recess=first(sample_plane,(-1,0,0),(1,0,0))[0],limit=.08)
    G["S8"]=[];C["S8_run7"]=[]
    rad=4.74*200/72.73
    for x,t,b,w in tr["radome_trace"][:6]:
        for tab,layout in [(G["S8"],new),(C["S8_run7"],old)]:
            a=section(layout.get(BODY),0,x)
            tab.append(dict(x=x,error=[a[:,2].max()-rad-t,a[:,2].min()-rad-b,np.ptp(a[:,1])/2-w],
                            measured=[a[:,2].max()-rad,a[:,2].min()-rad,np.ptp(a[:,1])/2]))
    G["S8_ring2_run7_delta"]=np.subtract(G["S8"][-1]["measured"],C["S8_run7"][-1]["measured"])
    G["S8_protected"]=reg.get("S8_stop")
    if "chin_X4_X12" in tr:
        chin=[[x,min(section(body,0,x)[:,2]),ground,pole] for x,ground,pole in tr["chin_X4_X12"]]
        G["G-d_chin"]=dict(raw_ground_max_abs=max(abs(z-v) for x,z,v,_ in chin),
               pinned_RD1_max_abs=max(abs(z-v) for x,z,_,v in chin),samples=chin,
               note="State both world registration and retained forward-table RD1 datum; do not silently fit offset.")
        C["G-d_run7_cut_chin"]=[[x,min(section(old.get(BODY),0,x)[:,2])] for x,_,_ in tr["chin_X4_X12"]]
    G["S8_tip_angles"]=[]
    for lo,hi in [(0,.01),(.01,.05)]:
        a,b=[section(body,0,x) for x in (lo+.000001,hi)]
        G["S8_tip_angles"].append([math.degrees(math.atan2(abs(v-u),hi-lo)) for u,v in
                         zip([max(a[:,2]),min(a[:,2]),max(a[:,1])],[max(b[:,2]),min(b[:,2]),max(b[:,1])])])
    G["S9_fin"]=[];C["S9_fin_run7"]=[]
    for z,l,r,kind in tr["fin"]:
        if z in (25.4,66.47):continue
        for tab,layout in [(G["S9_fin"],new),(C["S9_fin_run7"],old)]:
            pts=section(layout.get(FIN),2,z);tab.append([z,l,r,pts[:,0].min(),pts[:,0].max(),kind])
    G["S9_stab"]=[]
    for y,l,r in tr["stab"][1:]:
        pts=section(new.get("Horizontal stabilizer R"),1,y-.0001)
        if len(pts):G["S9_stab"].append([y,l,r,min(pts[:,0]),max(pts[:,0])])
    G["S9_stab_joint"]={k:dict(overlap=(body^new.get("Horizontal stabilizer "+k)).volume(),
                                gap=body.min_gap(new.get("Horizontal stabilizer "+k),1)) for k in ("L","R")}
    C["S9_old_stab_root"]=min(abs(old.vertices("Horizontal stabilizer R")[:,1]))
    G["G-b_trace"]=[]
    for x,t,b,w in tr["tail"]:
        a=section(body,0,x-.00005)
        G["G-b_trace"].append(dict(x=x,W=np.ptp(a[:,1]),H=np.ptp(a[:,2]),upper=max(a[:,2]),lower=min(a[:,2]),
                                    target_W=2*w,target_H=t-b))
    end=G["G-b_trace"][-1];G["G-b_H_over_W"]=end["H"]/end["W"]
    t=np.asarray(tr["tail"]);dual=[]
    for x in np.linspace(t[-1,0]-3,t[-1,0]-.00005,61):
        pp=section(body,0,x)
        width=2*np.interp(x,t[:,0],t[:,3]);height=np.interp(x,t[:,0],t[:,1]-t[:,2])
        dual.append([x,np.ptp(pp[:,2])-height,np.ptp(pp[:,1])-width])
    G["G-b_dual"]=dict(last_3_mm=dual,height_max_abs=max(abs(v[1]) for v in dual),width_max_abs=max(abs(v[2]) for v in dual),
        note="Measured against the digitized W and crown continuation; the latter is locally occluded and does not resolve the rejected aspect.")
    oldend=section(old.get(BODY),0,old.get(BODY).bounding_box()[3]-.00001)
    ratio=np.ptp(oldend[:,2])/np.ptp(oldend[:,1])
    C["G-b_slabs"]=[ratio,1/ratio];G["G-c"]=reg["apu"]
    C["G-c_thin_rim"]=(1.6-1.35)/2;C["G-c_bead_air_gap"]=.46-.30
    G["S11"]=fan(new,reg);C["S11_run7"]=fan(old,reg,True)
    G["engine_units"]={}
    for t in reg["pylons"]:
        names=[n for n in new.index if n.endswith(t) or n.startswith("Fan rib "+t) or
               (t.startswith("In") and n=="Inboard reverser sleeve "+t[-1])]
        joined=md.Manifold.batch_boolean([new.get(n) for n in names],md.OpType.Add)
        G["engine_units"][t]=dict(positive_components=len([m for m in joined.decompose() if m.volume()>1.e-6]),
                                 owners=names,assembled_mm3=joined.volume())
    # Geometry removal of the hidden foot; NOT a deposited anchoring result.
    key="InR";rib=new.get("Fan rib "+key+"0");plane=new.get("Fan plane and spinner "+key)
    C["S11_no_foot_CAD_mm3"]=((rib-plane)^plane).volume()
    G["stand_sha_same"]=sha(run/"stl/Stand.stl")==sha(base/"stl/Stand.stl")
    mark=json.loads((run/"registration-rois.json").read_text())
    inp=Path(mark["registration_input"])
    register=json.loads((inp/"registration.json").read_text())
    G["registered_hashes"]=dict(input=str(inp),diagnostic=mark["diagnostic_run7_inputs"],
        registration_equal=sha(run/"registration.json")==sha(inp/"registration.json"),
        stls={n:sha(run/r["file"])==sha(inp/r["file"])==r["STL_sha256"] for n,r in register.items() if isinstance(r,dict) and "file" in r})
    G["source_mesh"]=dict(owners=len(new.index),not_watertight=[n for n in new.index if not new.ts[n].is_watertight],
            exact_zero_area_faces={n:int(sum(t.area_faces==0)) for n,t in new.ts.items() if np.any(t.area_faces==0)},
            added=sorted(set(new.index)-set(old.index)),removed=sorted(set(old.index)-set(new.index)))
    G["regressions"]={}
    for part in ["Fence L","Fence R","Alloy intake lip InR","GP7270 fan cowl InR","Core exhaust InR"]:
        G["regressions"][part]=np.subtract(new.get(part).bounding_box(),old.get(part).bounding_box())
    G["regressions"]["overall_xyz"]=np.array([max(new.get(n).bounding_box()[i+3] for n in new.index)-
           min(new.get(n).bounding_box()[i] for n in new.index) for i in range(3)])
    G["regressions"]["upper_body_halfbreadth_deltas"]=[
        np.max(section(body,2,z)[:,1])-np.max(section(old.get(BODY),2,z)[:,1]) for z in np.arange(20,29.1,.5)]
    G["regressions"]["outer_plan_deltas"]=[]
    for y in (55,85,93,99,104,107):
        a=section(wing,1,y);b=section(old.get("Wing R"),1,y)
        G["regressions"]["outer_plan_deltas"].append([y,min(a[:,0])-min(b[:,0]),max(a[:,0])-max(b[:,0])])
    # Actual independent layout inventory; printable joins and packed export
    # are owned by integration, not silently equated with design envelopes.
    manifest={}
    for n in new.index:
        if n.startswith(("N1_","W1_","B1_")):owner="registered:"+n
        elif n.startswith(("Wing ","Fence ")):owner="Wing-"+n[-1]
        elif n.startswith("Horizontal stabilizer"):owner="Stabilizer-"+n[-1]
        elif n.startswith(("GP7270","Alloy","Core","Fan ","Pylon","Inboard")):
            t=next((v for v in reg["pylons"] if v in n),None)
            owner="GP7270-"+(t or "In"+n[-1])
        else:owner="Fuselage seam-down stock"  # the split and keys are parent-owned
        manifest[n]=owner
    assert set(manifest)==set(new.index)
    (run/"partition-source.json").write_text(json.dumps(dict(stage="source only, not a packed partition",mapping=manifest),indent=2)+"\n")
    rep["plate_handoff"]=dict(added=G["source_mesh"]["added"],retired_layout=G["source_mesh"]["removed"],
        calibrated_colour_owners={"MERIDIAN-1":2,"MERIDIAN1":2,"380-1":1,"3801":1,GLASS:2,"APU graphite floor":2},
        warnings=["Use the exported lettering cells without prism, second depth band or +19.2402 X shift.",
                  "Pylon InL/InR/OutL/OutR each belongs only to its engine. Internal core/web is already present; do not add the run7 bridge.",
                  "Only the display scene unions pylon to wing. Physical joins and exclusive engine colour assignment stay with plate integration.",
                  "The APU graphite floor is the conditional *flush disc*, not a recess or a loose printable part."])
    C["orphan_source"] = sorted(set(new.index)-(set(manifest)-{"Pylon InL"}))
    rep["integration_open"]=["Packed part partition, keys & joins, FT-S/K16 post-install surface comparisons",
        "W1/B1 rotor/bay fit on corrected wing, all door/inlay/rim/canoe/fan deposition gates and their G-code controls, costs"]
    from r10_checks import decisions
    rep["decisions"]=decisions(rep)
    (run/"shape-gates.json").write_text(json.dumps(rep,indent=2,default=py)+"\n")
    return rep


def record_repeat(base,run):
    a,b=Layout(base),Layout(run);assert set(a.index)==set(b.index)
    m={}
    for n in a.index:
        p,q=sha(a.dir/a.index[n]["file"]),sha(b.dir/b.index[n]["file"])
        assert p==a.index[n]["sha256"] and q==b.index[n]["sha256"]
        m[n]={"prior":p,"repeat":q,"exact":p==q}
    for n in ("stl/Stand.stl","registration.json","stand.json"):
        p,q=sha(base/n),sha(run/n);m[n]={"prior":p,"repeat":q,"exact":p==q}
    same=all(v["exact"] for v in m.values())
    (run/"rebuild-hashes.json").write_text(json.dumps(dict(prior=str(base),repeat=str(run),all_exact=same,records=m),indent=2)+"\n")
    print("REBUILD",sum(v["exact"] for v in m.values()),"/",len(m),"identical; changed",[n for n,v in m.items() if not v["exact"]])
    return same


if __name__=="__main__":
    if sys.argv[1]=="--compare-rebuild":
        sys.exit(0 if record_repeat(*map(Path,sys.argv[2:4])) else 1)
    rep=compute(*map(Path,sys.argv[1:4]))
    rows=[f"{v['status']} {k}: {v['evidence']}" for k,v in rep["decisions"].items()]
    print("\n".join(rows))
    (Path(sys.argv[1])/"shape-gate-lines.txt").write_text("\n".join(rows)+"\n")
    if any(v["status"]=="CONTROL FAILED" for v in rep["decisions"].values()):sys.exit(1)
    if any(v["status"] in ("FAIL","STOP","OPEN") for v in rep["decisions"].values()):sys.exit(2)
