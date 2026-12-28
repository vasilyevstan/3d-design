"""AM1: triangle-interior measurements, seam, bed land, and flat roll.

Run on the already exported installed directory. The distance helper is
the C33-F1 FROZEN-DIFF offset-cover solver, not a vertex cloud comparison.
"""
import ctypes as c
import json,sys
from pathlib import Path
import numpy as np
import shapely as sh
import trimesh
from scipy.spatial import cKDTree
from c33audit import farthest,mesh,check,lines,WINGS,S,TABLE
from c33root import from_json,tab_contact
from c32base import BASE as old

TOL=1.e-6


def directed(src,dst):
    if not len(src): return (0.,[0.,0.,0.])
    a=np.ascontiguousarray(src,dtype=np.float64)
    b=np.ascontiguousarray(dst,dtype=np.float64)
    out=np.empty((len(a),7),dtype=np.float64)
    fail=solver(a,len(a),b,len(b),TOL,out)
    assert fail==-1,(fail,out[fail])
    i=out[:,0].argmax()
    point=out[i,1:4]
    near=trimesh.triangles.closest_point(b,np.broadcast_to(point,(len(b),3)))
    assert abs(np.linalg.norm(point-near,axis=1).min()-out[i,0])<TOL
    return float(out[i,0]),point.tolist()


def clip(m,planes):
    for axis,sign,x in planes:
        if not len(m.faces): break
        m=m.slice_plane(np.eye(3)[axis]*x,np.eye(3)[axis]*sign)
    return m


def fore(new):
    both=[(0.,[]),(0.,[])]
    outside=[(0.,[]),(0.,[])]
    vgap=[0.,0.]
    count=[0,0]
    breaks=[[(0,-1,95.)],[(0,1,262.)],[(1,1,-9.5),(1,-1,9.5)]]
    box=[(0,1,258.3),(0,-1,282.68)]
    names=sorted((old/"stl").glob("Fuselage_Fore_*.stl"))
    assert len(names)==24
    neg=0.
    for path in names:
        a,b=[trimesh.load(d/"stl"/path.name) for d in (old,new)]
        same=path.read_bytes()==(new/"stl"/path.name).read_bytes()
        for i,(m,n) in enumerate(((a,b),(b,a))):
            v=m.vertices[m.vertices[:,0]>=258.3]
            others=n.vertices[n.vertices[:,0]>=258.3]
            count[i]+=len(v)
            if len(v):
                gap=cKDTree(others).query(v)[0].max()
                vgap[i]=max(vgap[i],gap)
                neg=max(neg,farthest(v+[.01,0,0],n)[0])
            if same: continue
            if m.bounds[1,0]>=258.3:
                both[i]=max(both[i],directed(clip(m,box).triangles,clip(n,box).triangles))
            for region in breaks:
                if any((m.bounds[:,k]-x).max()<0 if s==1 else (m.bounds[:,k]-x).min()>0
                       for k,s,x in region): continue
                r=clip(m,region)
                if len(r.faces):
                    outside[i]=max(outside[i],directed(r.triangles,n.triangles))
    ok=count[0]==count[1]>0 and max(vgap)<=.0005 and max(both)[0]+TOL<=.001
    check("G-SEAM-AFT",ok,neg<=.001,
          f"24 parts, vertices ≥258.3 {count} gaps {vgap}, H domains 258.3–282.68 {both} +{TOL}; +.01 {neg:.6f}")
    check("Fore outside",max(outside)[0]+TOL<=.001,neg<=.001,
          f"outside X95–262, |Y|≥9.5: directed mesh {outside} +{TOL}, seam shift {neg:.6f}")


def seam(new,previous,name,skin):
    s=-1 if name[5]=="L" else 1
    def rim(t):
        # The FB1 key/mortise is a hole in the cap. Only the cap's true
        # exterior boundary is the skin-to-skin butt section.
        cap=(abs(t.triangles[:,:,1]-s*66.)<.00001).all(1)
        e=trimesh.geometry.faces_to_edges(t.faces[cap])
        edge=e[trimesh.grouping.group_rows(np.sort(e,axis=1),require_count=1).ravel()]
        outline=sh.polygonize(sh.linestrings(t.vertices[edge][:,:,[0,2]]))
        poly=max(outline.geoms,key=lambda p:p.area)
        assert poly.area>190
        return sh.LineString(poly.exterior.coords)
    panel=rim(trimesh.load(new/"stl"/name))
    body=rim(mesh(new,5))
    prev=rim(mesh(previous,5))
    arm=skin.facets[name[5]]
    _,l,t,*_=skin.row(66./S)
    def x(f): return (l+(t-l)*f)*S
    def z(f): return skin.root_skin(x(f)/S,66./S,f)*S
    cut=[]
    floors=[]
    for lo,hi,base in arm["grooves"]:
        mid=(lo+hi)/2.
        box=sh.box(x(lo)-.05,z(mid)-1.,x(hi)+.05,z(mid)+.5)
        notch=[a.intersection(box) for a in (body,panel)]
        assert all(not p.is_empty for p in notch)
        floors.append(abs(notch[0].bounds[1]-notch[1].bounds[1]))
        # Union of the two as-cut footprints (not the enlarged probe box).
        walls=np.vstack([sh.get_coordinates(a) for a in notch])
        xx=walls[walls[:,1]<z(mid)-.18,0]
        cut.append(sh.box(min(x(lo),min(xx))-.00005,z(mid)-1.,
                          max(x(hi),max(xx))+.00005,z(mid)+.5))
    union=sh.union_all(cut)
    a,b=[p.difference(union) for p in (body,panel)]
    # Split at the union of both sets of chordwise knots. Between adjacent
    # knots the off-notch curves are straight; their difference is affine.
    def directed_line(u,v):
        worst=0.
        for line in sh.get_parts(u):
            if line.geom_type!="LineString": continue
            todo=list(zip(line.coords,list(line.coords)[1:]))
            while todo:
                p,q=todo.pop()
                sub=sh.LineString((p,q))
                # Prove the entire segment is in the other profile's .001
                # neighbourhood, including in between the mesh vertices.
                if not band[id(v)].covers(sub):
                    return max(.00100001,sh.hausdorff_distance(u,v,densify=.05))
                worst=max(worst,sh.distance(sh.Point(p),v),sh.distance(sh.Point(q),v))
        return worst
    band={id(p):p.buffer(.001,quad_segs=32) for p in (a,b)}
    gaps=[directed_line(a,b),directed_line(b,a)]
    f=.079482730
    oldgap=sh.hausdorff_distance(prev.difference(union),b)
    flipped=sh.Point(x(f),z(f)-skin.phi(s*66./S,f,"upper")*S).distance(b)
    check("G-SEAM-66 "+name[:6],max(gaps)<=.001 and max(floors)<=.05,
          min(oldgap,flipped)<=.001 or max(floors)+.10<=.05,
          f"two-way .001 coverage with edge witnesses {np.round(gaps,8)}, notch floors {np.round(floors,6)}; "
          f"φ absent {oldgap:.6f}, −φ {flipped:.6f}, notch +.10 {max(floors)+.10:.6f}")


def panel(new,prev,name):
    s=-1 if name[5]=="L" else 1
    a,b,c0=[trimesh.load(d/"stl"/name) for d in (old,new,prev)]
    # The swept AM23 exemption terminates at 66.055. The entire
    # released panel beyond 66.05 is external; no physical tongue face
    # extends beyond the 66.0 cap. Compare without extending the mask.
    parts=[clip(m,[(1,s,66.05*s)]) for m in (a,b)]
    d=[directed(i.triangles,j.triangles) for i,j in (parts,parts[::-1])]
    tip=a.vertices[(s*a.vertices[:,1]).argmax()]
    neg=[farthest(np.array([tip+[0,s*h,0]]),a)[0] for h in (.01,.05,1.)]
    f1=max(farthest(i.vertices[s*i.vertices[:,1]>=66.05],j) for i,j in ((a,c0),(c0,a)))
    prev_b=trimesh.load(prev.parents[1]/"c33-f1b/installed/stl"/name)
    f1b=directed(parts[0].triangles,clip(prev_b,[(1,s,s*66.05)]).triangles)
    check("G-B3 "+name[:6],max(d)[0]+TOL<=.001,min(*neg,f1[0],f1b[0])<=.001,
          f"old→new and new→old H (+{TOL} mm) {d}; shifts {np.round(neg,6)}; F1 {f1[0]:.6f}, F1b {f1b}")
    # Only original panel faces, not the new trim cap and FB1 tongue.
    # Test ALL 3 vertices against a single parent plane. Check the full
    # panel beyond the cap, including 66..66.05 and groove side walls.
    # AM3: the STL's stored float32 normals are not the face planes.
    orig=np.asarray(a.triangles,dtype=np.float64)
    normal=np.cross(orig[:,1]-orig[:,0],orig[:,2]-orig[:,0])
    lengths=np.linalg.norm(normal,axis=1)
    valid=lengths>0.
    normal=normal[valid]/lengths[valid,None]
    offset=(normal*a.triangles[valid,0]).sum(1)
    def planes(m):
        tris=m.triangles[(s*m.triangles[:,:,1]).max(1)>66.+1.e-9]
        assert len(tris)>1000
        res=[]
        for block in np.array_split(tris,1+len(tris)//80):
            delta=block@normal.T-offset
            res.extend(abs(delta).max(1).min(1))
        i=np.argmax(res)
        return res[i],tris[i].mean(0)
    live,loc=planes(b)
    bad,_=planes(prev_b)
    shift,_=planes(b.copy().apply_translation((0.,0.,.01)))
    check("G-B3 planes "+name[:6],live<=1e-6,min(bad,shift)<=1e-6,
          f"max plane residual {live:.10g} at {loc.round(5)}, native F1b {bad:.7f}, +.01 Z {shift:.7f}")


def land(new,build,name):
    layout=json.loads((old/"data/slice_c31.json").read_text())["layout"][name[:6]]
    s=-1 if name[5]=="L" else 1
    def bed(t):
        return trimesh.Trimesh(t.vertices@np.asarray(layout["rot"]).T+layout["offset"],t.faces,process=False)
    def area(m,lift=0.):
        q=bed(clip(m,[(1,s,66.*s)]))
        # Fixed plate, not a fresh drop-to-bed on every trial.
        if q.bounds[0,2]+lift>.001: return 0.
        q=clip(q,[(2,-1,.03*S-lift)])
        return q.area_faces[q.face_normals[:,2]<=-.98].sum()/S**2
    a,b=[trimesh.load(d/"stl"/name) for d in (old,new)]
    ref,live,up=area(a),area(b),area(b,.05)
    ctl=json.loads((new.parent/"native"/f"land-{name[5]}.json").read_text())["c18"]
    target=861.4171558551 if s<0 else 861.4153312383
    check("W1' "+name[:6],abs(ref-target)<1.e-7 and abs(live-target)<=1.,min(abs(ctl-target),abs(up-target))<=1.,
          f"7° Y≥66 base mm² {live:.6f}, 5a2a2c6 {ref:.6f}, c18 {ctl:.6f}, +.05 {up:.6f}")
    # Use the actual AM17 stock footprint in the 7° panel print frame;
    # compare the intersection against the whole stock bar, not its bbox.
    tag=json.loads((build/"air13/air/slice_c31.json").read_text())["bar"][name[:6]]
    bar=sh.from_wkt(tag["bar"])
    mt=bed(b)
    down=mt.triangles[(abs(b.triangles[:,:,1]).mean(1)<65.999)&(mt.face_normals[:,2]<-.9)]
    assert len(down)==2
    polys=[]
    for tri in down:
        poly=[]
        for p,q in zip(tri,np.roll(tri,-1,axis=0)):
            if p[2]<=.8: poly.append(p[:2])
            if min(p[2],q[2])<.8<max(p[2],q[2]): poly.append((p+(q-p)*(.8-p[2])/(q[2]-p[2]))[:2])
        polys.append(sh.Polygon(poly))
    patch=sh.union_all(polys).intersection(bar)
    contact=patch.area
    # The panel has an inclusive ±1 base mm² tolerance. Apply the 1 mm²
    # contact deletion to the ruled full-contact AM17 tongue land.
    a0,b0,a1,b1=bar.bounds
    lo,hi=a0,a1
    for _ in range(55):
        x=(lo+hi)/2
        if patch.intersection(sh.box(a0,b0,x,b1)).area<1.: lo=x
        else: hi=x
    reduced=patch.difference(sh.box(a0,b0,hi,b1)).area
    assert abs(contact-reduced-1.)<1.e-8
    removed=sh.Polygon().intersection(bar).area
    check("W1' tongue "+name[:6],contact>=bar.area-1e-9,max(removed,reduced)>=bar.area-1e-9,
          f"projected at z .80 bar {contact:.8f}/{bar.area:.8f} mm²; stock removed {removed:.5f}, −1 mm² {reduced:.8f}")


def roll(new,prev,skin,hand):
    import math
    tabs=json.loads((new/"geometry.json").read_text())["canoe_tabs"]["Wing_"+hand][:2]
    s=-1 if hand=="L" else 1
    for tab in tabs:
        yc,te=tab["yc"],tab["te"]
        def lower(y):
            end=skin.row(y/S)[2]
            return (skin.root_skin(end,y/S,1.,"lower")+skin.phi(s*y/S,1.,"lower"))*S
        def measure(folder,trim=False):
            m=mesh(folder,5)
            p,n=m.triangles_center,m.face_normals
            flat=(p[:,0]>te*S+1.4)&(p[:,0]<te*S+6.7)&(abs(p[:,1]-s*yc*S)<2.4)&(abs(n[:,2])>.85)
            if trim:
                height=np.array([lower(abs(v)) for v in p[flat,1]])
                sel=(n[flat,2]<0)&(abs(p[flat,2]-height)<=.005)
                trimface=np.where(flat)[0][sel]
                assert len(trimface)
                flat[trimface]=False
            assert set(np.sign(n[flat,2]))=={-1.,1.}
            deg=np.degrees(np.arctan(-s*n[flat,1]/n[flat,2]))
            return deg.min(),deg.max(),flat.sum()
        def flush(folder):
            # Evaluate the whole underside in the specified swept chord
            # window, not only the rear flat faces used by the roll check.
            m=mesh(folder,5)
            half=.45*tab["W"]*S*math.cos(math.radians(7))
            ys=np.arange(yc*S-half,yc*S+half,.02)
            ys=np.unique(np.r_[ys,tab["trim_y_mm"],yc*S+half])
            worst=(0.,0.,0.)
            for y in ys:
                seg=trimesh.intersections.mesh_plane(m,[0,1,0],[0,s*y,0])
                lo,hi=(te-1.)*S,(te+3.)*S+.5
                seg=seg[(seg[:,:,0].max(1)>=lo)&(seg[:,:,0].min(1)<=hi)]
                if not len(seg): continue
                a,b=seg.transpose(1,0,2)
                dx=b[:,0]-a[:,0]
                t=np.divide(np.array([[lo],[hi]])-a[:,0],dx,where=dx!=0.,
                            out=np.zeros((2,len(dx))))
                t[1,dx==0]=1.
                pts=a+(b-a)*np.clip(t,0.,1.)[:,:,None]
                q=pts.reshape(-1,3)
                x,_,z=q[q[:,2].argmin()]
                worst=max(worst,(lower(y)-z,x,y))
            return worst
        a,b=measure(new,True),measure(prev)
        live,fault_lip=flush(new),flush(prev.parents[1]/"c33-f1b/installed")
        strip_lip=flush(prev.parents[1]/"c33-f1c/installed")
        m=mesh(new,5)
        p=m.vertices
        y=s*p[:,1]
        # Vertices of the actual tab bottom under the top face.
        strip=(abs(y-yc*S)<=.45*tab["W"]*S)&(p[:,0]<=S*(te+3.)+.5)
        strip&=(p[:,0]>=(te-1.)*S-.00005)
        tab0=np.asarray(tab["origin"])[2]*S+(y-yc*S)*math.tan(math.radians(7.))
        cut=strip&(abs(p[:,2]-tab0)<.5)
        depth=max(p[cut,2]-tab0[cut])
        check(f"G-CANOE-FLUSH {hand} {yc}",live[0]<=.005 and depth<=.30,
              min(fault_lip[0],strip_lip[0])<=.005 or depth+.31<=.30,
              f"X0 {(te-1.)*S:.6f} drop,X,Y {np.round(live,7)}; trim depth {depth:.6f}, F1b {np.round(fault_lip,7)}, "
              f"F1c {np.round(strip_lip,7)}, +.31 {depth+.31:.6f}")
        ok=lambda q:q[0]>=6. and q[1]<=8.
        args=(skin,te,yc,tab["W"],tab["origin"][2],math.radians(7))
        gap=tab_contact(*args,tab["skirt_mm"])[0]
        fault=tab_contact(*args)[0]
        check(f"G-CANOE-ROLL {hand} {yc}",ok(a) and gap<=.02 and tab["exterior_mm2"]==0.,
              ok(b) or fault<=.02,
              f"Y{s*yc*S:.5f} tab min/max ° and n {np.round(a,5)}, F1 {np.round(b,5)}, gap {gap:.6f}, no skirt {fault:.6f}")


if __name__=="__main__":
    new,build=map(Path,sys.argv[1:3])
    prev=build/"c33-f1/installed"
    lib=c.CDLL(str((prev.parent/"frozen_distance.dylib").resolve()))
    solver=lib.directed
    array=np.ctypeslib.ndpointer(dtype=np.float64,flags=("C_CONTIGUOUS",))
    solver.argtypes=[array,c.c_int,array,c.c_int,c.c_double,array]
    solver.restype=c.c_int
    skin=from_json(new.parent/"native/skin.json")
    for n in WINGS:
        roll(new,prev,skin,n[5])
        land(new,build,n)
    fore(new)
    for n in WINGS:
        panel(new,prev,n)
        seam(new,build/"c33-f1b/installed",n,skin)
    (new/"surface.txt").write_text("\n".join(lines)+"\n")
    assert all("PASS / NEGATIVE CONTROL OK" in row for row in lines)
