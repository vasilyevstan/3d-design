"""C3 binding same-connectivity signed secant test. UV is obtained from
geometry, never copied from the build. No display normals or relaxed gates."""
import sys,math
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from c2r_crown import read,write,ref,bed2fs
from c3_tracks import surf,scope,classify

def unit(v):return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-30)
def edges(f):
    e=np.sort(np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1);face=np.tile(np.arange(len(f)),3);i=np.lexsort((e[:,1],e[:,0]));e=e[i];face=face[i]
    same=np.all(e[1:]==e[:-1],axis=1);k=np.flatnonzero(same&~np.r_[False,same[:-1]]&~np.r_[same[1:],False])
    return e[k],face[k],face[k+1],len(e)-2*len(k)
def turns(v,f,e,a,b):
    p=v[f];c=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);n=unit(c);d=unit(v[e[:,1]]-v[e[:,0]])
    dot=lambda a,b:np.einsum("ij,ij->i",a,b)
    return np.degrees(np.arctan2(dot(np.cross(n[a],n[b]),d),dot(n[a],n[b]))),np.linalg.norm(c,axis=1)/np.maximum(np.max(np.linalg.norm(p-np.roll(p,1,axis=1),axis=2),axis=1),1e-32)
def sample(s,u,a):return s.sample(u*u,a)
def project(s,V):
    out=[];station=[]
    for batch in range(0,len(V),18000):
        P=V[batch:batch+18000];X,y,z=P.T;x=np.clip(X,0,s.end);u=np.sqrt(x);t,b,w=s.params(x);cz=b+s.hc*(t-b)
        a=np.arctan2(y/np.maximum(w,1e-8),(z-cz)/np.maximum((t-b)*np.where(z>=cz,1-s.hc,s.hc),1e-8))
        A=1e-5;U=2e-6
        for it in range(12):
            p=sample(s,u,a);r=p-P;um=np.maximum(0,u-U);up=np.minimum(np.sqrt(s.end),u+U);du=np.maximum(up-um,1e-12)
            pu=sample(s,up,a);pd=sample(s,um,a);pp=sample(s,u,a+A);pm=sample(s,u,a-A)
            su=(pu-pd)/du[:,None];sa=(pp-pm)/(2*A);dot=lambda x,y:(x*y).sum(1)
            uu=dot(su,su);aa=dot(sa,sa);ua=dot(su,sa);gu=dot(su,r);ga=dot(sa,r)
            if it>=3:
                # Hessian of 1/2 |S-p|², not a radial intersection.
                inside=(up-u>.99*U)&(u-um>.99*U)
                uu+=np.where(inside,dot(r,pu-2*p+pd)/(U*U),0)
                aa+=dot(r,pp-2*p+pm)/(A*A)
                ua+=dot(r,sample(s,up,a+A)-sample(s,up,a-A)-sample(s,um,a+A)+sample(s,um,a-A))/(du*2*A)
            det=uu*aa-ua*ua;du0=np.divide(aa*gu-ua*ga,det,out=np.zeros_like(u),where=det>1e-14)
            da=np.divide(uu*ga-ua*gu,det,out=np.zeros_like(u),where=det>1e-14)
            u=np.clip(u-np.clip(du0,-.14,.14),0,np.sqrt(s.end));a-=np.clip(da,-.19,.19)
            if it>=3 and max(np.max(abs(du0)),np.max(abs(da)))<1e-9:break
        out.append(sample(s,u,a));station.append(np.c_[u,a])
    return np.vstack(out),np.vstack(station)
def score(V,F,R):
    E,a,b,other=edges(F);t,alt=turns(V,F,E,a,b);target,refalt=turns(R,F,E,a,b)
    # Principal signed difference also handles the atan2 branch cut.
    dg=abs((t-target+180)%360-180);g=np.argsort(dg)[-10:][::-1];pos=np.linalg.norm(V-R,axis=1)
    return dict(edges=len(E),incidences_on_boundary_or_nonmanifold=other,triangles=len(F),coverage=1.0,
        max_deg=float(dg.max()),p999_deg=float(np.percentile(dg,99.9)),failed=int((dg>.1).sum()),
        max_pos_mm=float(pos.max()),position_failures=int((pos>.002).sum()),minimum_altitude_mm=float(alt.min()),thin=int((alt<.02).sum()),
        worst10=[dict(edge=E[j],mid=V[E[j]].mean(0),tri=[a[j],b[j]],signed=t[j],reference=target[j],residual=dg[j]) for j in g])
def controls(s,L):
    res={}
    for d in (.15,1.):
        for ji in (0.,.3):
            n=192;xx,aa=np.meshgrid(np.arange(6)*d,np.arange(n)*np.pi*2/n);x=xx.copy()
            x+=np.random.default_rng(1).uniform(-ji,ji,x.shape)*d;x[:,0]=0
            ref=np.stack([x+150,9.817*np.cos(aa),9.817*np.sin(aa)],axis=-1).reshape(-1,3)
            v=ref.astype("f4").astype(float);i,j=np.meshgrid(np.arange(n),np.arange(5),indexing="ij")
            l=(i*6+j).ravel();h=(((i+1)%n)*6+j).ravel();alt=((i+j)%2==0).ravel()
            ff=np.vstack([np.c_[l,h,np.where(alt,l+1,h+1)],np.c_[np.where(alt,h,l),h+1,l+1]])
            def sxy(p):t=p.copy();t[:,1:]=9.817*unit(t[:,1:]);return t
            p=score(v,ff,sxy(v))["max_deg"];u=v.copy();idx=n//3*6+3;u[idx,1:]+=.002*unit(u[idx:idx+1,1:])[0]
            b=score(u,ff,sxy(u))["max_deg"];u=v.copy();u[:,1:]+=.04*np.cos(2*np.pi*(x.ravel())/3)[:,None]*unit(u[:,1:]);c=score(u,ff,sxy(u))["max_deg"]
            res[f"{d}/{ji}"]=[p,b,c]
            if p>.1 or min(b,c)<=.1:raise ValueError(("cylinder control failed",d,ji,p,b,c))
    # Axially bent radius-5 patch, meshed at .0135R, projected analytically.
    a,z=np.meshgrid(np.arange(21)*.0135,[0.,.25,.5]);v=np.c_[5*np.sin(a.ravel()),z.ravel(),5*np.cos(a.ravel())];i,j=np.meshgrid(np.arange(2),np.arange(20),indexing="ij");k=(i*21+j).ravel()
    f=np.vstack([np.c_[k,k+1,k+22],np.c_[k,k+22,k+21]]);v=v.astype("f4").astype(float);r=v.copy();r[:,[0,2]]=5*unit(r[:,[0,2]])
    res["R5_arc"]=score(v,f,r)["max_deg"];assert res["R5_arc"]<=.10
    old=read(Path(L["blend"][0]).parent/"native-D8/facets-D8.json")["actual_axial"]
    for n,g in old.items():
        if g["max_deg"]<9:continue
        v,ind=np.unique(np.array(g["pair_vertices"]).reshape(-1,3),axis=0,return_inverse=True);f=ind.reshape(-1,3)
        r,_=project(s,v);res[n]=score(v,f,r)["max_deg"]
        if res[n]<=.10:raise ValueError(("wrong old pair",n))
    return res
def correspondence(a,b):
    """Map placed triangles to lineage. Match all three corners both ways,
    not just nearest-centroid distance (slivers may share centroids)."""
    t=cKDTree(a.mean(1));d,i=t.query(b.mean(1),k=5);ans=np.empty(len(b),"i4");errors=np.empty(len(b))
    for off in range(0,len(b),16000):
        x=b[off:off+16000];ix=i[off:off+16000];y=a[ix];delta=np.linalg.norm(x[:,None,:,None,:]-y[:,:,None,:,:],axis=-1)
        dist=np.maximum(delta.min(2).max(2),delta.min(3).max(2));j=np.argmin(dist,axis=1);ind=np.arange(len(j));ans[off:off+len(j)]=ix[ind,j];errors[off:off+len(j)]=dist[ind,j]
    return ans,errors
def main(o,sn,gname):
    G=o/gname;L=read(o/"inputs.json");f=read(L["frozen"][0]);lay=read(f["layout"][0])["groups"];s=surf(o/sn/"spline.json");g=read(G/"geometry.json")
    out=G/"secants";out.mkdir(exist_ok=False);cs=controls(s,L);write(out/"controls.json",cs);print("NEGATIVE CONTROL OK signed bumps/cosine, 2G edge; cylinders and R5 PASS",cs,flush=True)
    packed=np.load(G/"slice/placed-bed.npz");reg=scope(f);rows={}
    for sg,h in ((-1,"L"),(1,"R")):
        group="Fuselage-"+h;off=np.array(lay[group]["offset"])
        for sl in (1,2):
            name=group+f"-{sl}.stl";rec=g["owners"][name];z=np.load(rec["native64"][0]);V=z["v"];F=z["f"];on=z["on"]
            if not on.any():raise ValueError("unscored outer owner")
            k=group+f" | AMS {sl}";pv=bed2fs(packed[k+"|v"].astype(float),off,sg);pf=packed[k+"|f"]
            j,err=correspondence(V[F],pv[pf]);lost=int(np.sum(err>4e-5))
            for mode,v,ff,mask in (("native64",V,F,on),("placed",pv,pf,on[j])):
                tri=v[ff];p=tri.mean(1);m=classify(p,sg,np.full(len(p),sl),np.ones(len(p),bool),np.ones(len(p)),reg)
                region=mask&(m==0)
                # The actual flat APU terminal is a *separate* source sheet
                # at constant X. Score it too, against its own analytic
                # plane, rather than wrapping its interior around the loft.
                cap=region&(abs(tri[:,:,0]-s.end).max(1)<2e-5)&(np.ptp(tri[:,:,0],axis=1)<1e-8)
                capstat=None
                if cap.any():
                    i0,j0=np.unique(ff[cap],return_inverse=True);vc=v[i0];rc=vc.copy();rc[:,0]=s.end
                    if len(edges(j0.reshape(-1,3))[0]):capstat=score(vc,j0.reshape(-1,3),rc)
                vv,reindex=np.unique(ff[region&~cap],return_inverse=True);used=v[vv];ff0=reindex.reshape(-1,3)
                rr,uv=project(s,used);row=score(used,ff0,rr);row.update(masked_feature_faces=int(np.sum(mask&(m!=0))),non_source_faces=int((~mask).sum()),
                    unassigned_packed=lost if mode=="placed" else 0,max_packed_correspondence_mm=float(err.max()) if mode=="placed" else None,
                    terminal_planar_sheet=capstat,terminal_planar_faces=int(cap.sum()),
                    coverage_qualification="all retained source-provenance triangles; C1 holds and any unmatched packed faces prevent qualification")
                if "h3_source" in s.p:
                    # In addition to the complete (cross-boundary inclusive)
                    # sheet audit, isolate the authorised 384-sector band.
                    sel=(used[ff0,0].min(1)>=147.55)&(used[ff0,0].max(1)<=164.35)
                    ix,inv=np.unique(ff0[sel],return_inverse=True)
                    row["H2_384_interior"]=score(used[ix],inv.reshape(-1,3),rr[ix]) if len(ix) and len(edges(inv.reshape(-1,3))[0]) else None
                rows[name+"/"+mode]=row;print("C2 signed",name,mode,row["edges"],row["max_deg"],row["failed"],"thin",row["thin"],flush=True)
    write(out/"secants.json",dict(source=ref(o/sn/"C1.json"),addendum=ref(Path(L["files"])/"A380-c3/dihedral.md"),rows=rows,controls=cs))
if __name__=="__main__":main(Path(sys.argv[1]).resolve(),*sys.argv[2:])
