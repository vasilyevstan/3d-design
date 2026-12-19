"""Rebuild degenerate cutter fans before owner emission. The skin uses
P--K--B; never span it with a single P--B cutter edge. Both contacting
slots use the actual K index. No short-edge weld or shifted outline."""
from pathlib import Path
import sys,zipfile,copy
from xml.etree import ElementTree as E
import numpy as np
import shapely as sh
from c2_geometry import ref,read,write
from c3_h2_partition import alt
from c3_audit import topo,weld
from c3_slice import MAIN,CFG,MD,PR,groups,tx,xml
from c2r_crown import bed2fs
def imprint(v,f,on):
    f=f.copy();p=v[f];thin=(alt(v,f)<3.e-7)&~on
    I=np.flatnonzero(thin);lf=np.roll(f[I],-1,axis=1);len2=((v[f[I]]-v[lf])**2).sum(2);k=len2.argmax(1);j=np.arange(len(I))
    a=f[I,k];b=lf[j,k];c=f[I,(k+2)%3];e=v[b]-v[a];t=np.sum((v[c]-v[a])*e,axis=1)/np.maximum(len2[j,k],1e-30)
    use=(len2[j,k]>.03**2)&(t>1.e-7)&(t<1-1.e-7)
    idx=I[use];A=a[use];B=b[use];K=c[use]
    key=lambda a,b:np.minimum(a,b).astype("i8")*len(v)+np.maximum(a,b)
    target=key(A,B);adj={}
    for r in range(3):
        x,y=f[:,r],f[:,(r+1)%3];kk=key(x,y);ii=np.flatnonzero(np.isin(kk,target))
        for i in ii:adj.setdefault(int(kk[i]),[]).append((i,f[i,(r+2)%3]))
    done=set();pairs=[];Dmax=0.
    for i,a,b,k,h in zip(idx,A,B,K,target):
        other=[(j,c) for j,c in adj[int(h)] if j!=i]
        if len(other)!=1:continue
        j,c=other[0]
        if i in done or j in done or on[j] or len({a,b,k,c})!=4:continue
        # A true .540 cutter wall (or another planar common support),
        # not two closely separated surfaces of an intentional relief.
        n=np.cross(v[f[j,1]]-v[f[j,0]],v[f[j,2]]-v[f[j,0]]);sz=np.linalg.norm(n)
        if sz<1e-8:continue
        n/=sz;d=abs((v[k]-v[c])@n)
        if d>2e-7:continue
        z=np.array([[k,a,c],[k,c,b]]);norms=np.cross(v[z[:,1]]-v[z[:,0]],v[z[:,2]]-v[z[:,0]])
        if min(norms@n)<1e-10:continue
        f[i],f[j]=z;done|={i,j};pairs.append((int(i),int(j)));Dmax=max(Dmax,d)
    return f,dict(common_cut_fans=len(pairs),pairs=pairs,max_plane_departure_mm=Dmax)

def cap(v,f,on):
    # One terminal centre-plane material patch. All rim IDs stay fixed.
    # Refuse a non-simple rim instead of bridging across a socket or void.
    choose=(abs(v[f,1]).max(1)<2e-10)&(v[f,0].min(1)>=185.-1e-9)&~on
    I=np.flatnonzero(choose)
    if not len(I):return f,on,dict(changed=False,reason="no planar terminal patch")
    triangles=f[I];edges=np.sort(np.vstack([triangles[:,[0,1]],triangles[:,[1,2]],triangles[:,[2,0]]]),axis=1)
    e,n=np.unique(edges,axis=0,return_counts=True);rim=e[n==1];ij=np.unique(rim);xy=v[:,[0,2]]
    ids={tuple(xy[i]):i for i in ij};r=dict(original_faces=len(I),rim_edges=len(rim),unchanged_rim_ids=len(ij),before_min=alt(v,triangles).min())
    if len(ij)!=len(ids) or (n>2).any():return f,on,{**r,"changed":False,"reason":"coincident held rim IDs or >2 faces"}
    poly=sh.union_all(sh.polygons(xy[triangles]));cdt=sh.get_parts(sh.constrained_delaunay_triangles(poly))
    try:T=np.array([[ids[tuple(q)] for q in np.asarray(z.exterior.coords)[:3]] for z in cdt])
    except KeyError:return f,on,{**r,"changed":False,"reason":"non-conforming rim intersection"}
    ee,nn=np.unique(np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1),axis=0,return_counts=True)
    same=np.array_equal(rim,ee[nn==1]);al=alt(v,T)
    if not same:return f,on,{**r,"changed":False,"reason":"CDT omitted a fixed rim segment","proposed_min":al.min()}
    # Match the actual outward direction in each connected face chart.
    from scipy.spatial import cKDTree
    kd=cKDTree(xy[triangles].mean(1));old=triangles[kd.query(xy[T].mean(1))[1]]
    norm=lambda tri:np.cross(v[tri[:,1]]-v[tri[:,0]],v[tri[:,2]]-v[tri[:,0]])[:,1]
    flip=norm(old)*norm(T)<0;T[flip]=T[flip,::-1]
    nold=int((alt(v,triangles)<.020).sum());after=int((al<.020).sum());good=al.min()+1e-12>=r["before_min"] and after<=nold
    return (np.vstack([f[~choose],T]),np.r_[on[~choose],np.zeros(len(T),bool)],{**r,"changed":True,"new_faces":len(T),"after_min":al.min(),"thin":[nold,after]}) if good else (f,on,{**r,"changed":False,"reason":"held-rim CDT regressed min altitude","proposed_min":al.min(),"thin":[nold,after]})

def apply(v0,f0,q0):
    out=[];Q=[];logs=[]
    for j,(v,f,on) in enumerate(zip(v0,f0,q0)):
        g,w=imprint(v,f,on);h,o,c=cap(v,g,on) if j==0 else (g,on,dict(changed=False))
        from c3_detail import mm
        try:mm(v,h)
        except ValueError:
            # A cap cannot be inserted if its exact oriented rim does not
            # form a manifold with the surrounding physical body.
            h,o=g,on;c["rejected_nonmanifold"]=True;c["changed"]=False;mm(v,h)
        out.append(h);Q.append(o);logs.append(dict(imprints=w["common_cut_fans"],max_departure=w["max_plane_departure_mm"],terminal=c))
    return out,Q,logs

def write_coupon(ar,template,objectid,vid,vertices,ff):
    # Preserve the TWO actual item/component transforms verbatim. Existing
    # rim coordinates come straight from the archive XML (no new rounding).
    root=E.Element("{"+MD+"}model",{"unit":"millimeter"});res=E.SubElement(root,"{"+MD+"}resources")
    ob=E.SubElement(res,"{"+MD+"}object",id="1",type="model");mesh=E.SubElement(ob,"{"+MD+"}mesh")
    vs=E.SubElement(mesh,"{"+MD+"}vertices")
    for a in vertices:E.SubElement(vs,"{"+MD+"}vertex",a)
    tr=E.SubElement(mesh,"{"+MD+"}triangles")
    for a in ff:E.SubElement(tr,"{"+MD+"}triangle",dict(zip(("v1","v2","v3"),map(str,a))))
    ob=E.SubElement(res,"{"+MD+"}object",id="2",type="model");co=E.SubElement(ob,"{"+MD+"}components")
    top=E.fromstring(template.read(MAIN));W=top.find(f".//{{*}}build/{{*}}item[@objectid='{objectid}']").get("transform")
    M=top.find(f".//{{*}}object[@id='{objectid}']/{{*}}components/{{*}}component[@objectid='{vid}']").get("transform")
    E.SubElement(co,"{"+MD+"}component",objectid="1",transform=M);build=E.SubElement(root,"{"+MD+"}build");E.SubElement(build,"{"+MD+"}item",objectid="2",transform=W)
    with zipfile.ZipFile(ar,"x",zipfile.ZIP_DEFLATED) as z:
        z.writestr(MAIN,xml(root));z.writestr("[Content_Types].xml",template.read("[Content_Types].xml"));z.writestr("_rels/.rels",b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rel0" Target="/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(ar) as z:
        r=E.fromstring(z.read(MAIN));X=np.array([[float(a.get(t)) for t in "xyz"] for a in r.findall(".//{*}vertex")]);F=np.array([[int(a.get(t)) for t in ("v1","v2","v3")] for a in r.findall(".//{*}triangle")])
        m=tx(r.find(".//{*}component").get("transform"));w=tx(r.find(".//{*}item").get("transform"));X=(X@m[:3,:3].T+m[:3,3])@w[:3,:3].T+w[:3,3]
        return X.astype("f4").astype(float),F
def measures(v,f):
    a=topo(v,f);b,c=weld(v,f);w=topo(b,c);h=alt(v,f)
    return dict(triangles=len(f),zero=a["zero"],crossings=a["crossings"],four_after_weld=w["four"],min_alt=h.min(),below=int((h<.020).sum()),control_section_open_edges=a["open"])
def main(o,D):
    D.mkdir(exist_ok=False);P=o/"handoff2/MERIDIAN-380-C3-body-RD.3mf";G=read(o/"body8e/geometry.json");pk=np.load(o/"body8e/slice/placed-bed.npz");rows={}
    with zipfile.ZipFile(P) as z:
        _,_,gr=groups(z)
        for h,ids in (("L",[52867,417048]),("R",[147162,427287])):
            n="Fuselage-"+h;k=n+" | AMS 1";v0=np.load(ref(*G["owners"][n+"-1.stl"]["native64"])[0]);v,f,on=v0["v"],v0["f"],v0["on"]
            g,m=imprint(v,f,on);r=gr[n][-1][n+"-1.stl"];O=gr[n][0].get("id");model=E.fromstring(z.read(r["path"]));vs=model.find(f".//{{*}}object[@id='{r['id']}']/{{*}}mesh/{{*}}vertices")
            jobs=[(h,np.flatnonzero(np.isin(f,np.unique(f[ids])).any(1)),False)]
            if h=="L":
                sel=(abs(v[f,1]).max(1)<2e-10)&(v[f,0].min(1)>=185-1e-9);J=np.flatnonzero(np.isin(f,np.unique(f[sel])).any(1));jobs.append(("terminal",J,True))
            for label,J,iscap in jobs:
                # Include both sides of any retriangulated quadrilateral
                # even if the second triangle is outside the first fan.
                for a,b in m["pairs"]:
                    if a in set(J) or b in set(J):J=np.union1d(J,[a,b])
                ff=f[J];ids0,ix=np.unique(ff,return_inverse=True);V=v[ids0];F=ix.reshape(-1,3)
                if iscap:new,_,ct=cap(V,F,on[J]);extra=ct
                else:
                    new=np.searchsorted(ids0,g[J]);extra=dict(original_pair=ids,rewritten_graph_pairs=[pair for pair in m["pairs"] if any(i in pair for i in ids)])
                    if not extra["rewritten_graph_pairs"]:raise ValueError(("named seam was not imprinted",h))
                rec={}
                attr=[dict(vs[i].attrib) for i in ids0]
                for name,tri in (("control",F),("imprinted",new)):
                    file=D/f"{label}-{name}.3mf";W,fi=write_coupon(file,z,O,r["id"],attr,tri)
                    if not np.array_equal(W,pk[k+"|v"][ids0]) or not np.array_equal(tri,fi):raise ValueError("not actual archive placement")
                    rec[name]=dict(native=measures(V,tri),placed=measures(W,fi),archive=ref(file))
                if not iscap and rec["control"]["placed"]["crossings"]<=rec["imprinted"]["placed"]["crossings"]:raise ValueError(("actual named defect not improved",label,rec))
                rows[label]=dict(**rec,construction=extra,vertex_displacement=0.,face_ids_source=J,scope="Open registered local coupon; perimeter intentionally unclosed, not a component/colour-union pass.")
    write(D/"HE.json",dict(parent=ref(P,"3597b5ec"),rows=rows,rule="no centroid quantisation; actual parent archive coordinates/transform and source face order checked after export"))
    print("H-E named, actual packed",[(k,v["control"]["placed"],v["imprinted"]["placed"]) for k,v in rows.items()],"NEGATIVE CONTROL OK old sheets intersect",flush=True)
if __name__=="__main__":
    o=Path(sys.argv[1]).resolve();main(o,o/sys.argv[2])
