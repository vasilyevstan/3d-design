"""C2 run 2: physical local upper graft on both signed print masters.

python c2r_crown.py BUILD FRESH_RUN2
python c2r_crown.py crown RUN2 FRESH_TRIAL [15|16]
python c2r_crown.py resplit SIGNED_RUN2 FRESH_SIBLING FRESH_GEOMETRY
FS is millimetres. Nothing is read from the Run 1 display mesh. A control
file is never a printable owner. Keep the unaltered signed masters outside.
"""
import bisect
import hashlib
import shutil
import struct
import sys
from pathlib import Path
import numpy as np
from c2_geometry import ISSUE,S,read,ref,write
from c2_exposure import Mesh
from r1012_issued import stl


def digest(v):
    return hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()


def freeze(D,R):
    r=read(D/"trials1/frozen.json")
    rules=D.parent/"A380-c2-reviews";R.mkdir(exist_ok=False);ct=R/"controls";ct.mkdir()
    ctl={}
    for name,p in [("A2-full-rejected.npz",D/"trials1/A2-trial-uncut.npz"),
                   ("parent-forward-uncut.npz",Path(r["uncut"][0]))]:
        h=ref(p,"36afe07e" if name.startswith("A2") else r["uncut"][1])[1]
        shutil.copyfile(p,ct/name);ctl[name]=ref(ct/name,h)
    ruleset=[ref(rules/"run2.md","9c479db9"),ref(rules/"run2-addendum1.md")]
    regs=dict(ruling=ruleset,control_A=ref(D/"MERIDIAN-380-C2-exterior-finish.blend","dd44b90f"),
        frozen=ref(D/"trials1/frozen.json"),parent=ref(*r["production"]),layout=ref(*r["layout"]),
        rings=ref(D/"trials1/A2-rings.npz","d4a7530d"),controls=ctl,
        run1=ref(D/"verified1/index.json"),rejected_A2=ref(D/"trials1/A2.json"),
        original_controls={k:ref(D/k) for k in ("closeout1/checks.json","C-stock1/stock.json","rejection-controls2/controls.json",
                   "registration-controls1/registered.json","T1-1/T1.json","trials1/A7.json")})
    write(R/"inputs.json",regs)
    print("R2 SOURCE LOCK",regs["ruling"],"A independently rehashed",regs["control_A"][1],flush=True)


def q(t):
    t=np.clip(t,0.,1.)
    return t**3*(10+t*(-15+6*t))


class Graft:
    def __init__(self,D,Z=15.):
        data=read(D/"trials1/A2-source.json");self.k=np.array([v[:4] for v in data["knots"]])
        a=np.load(D/"trials1/A2-rings.npz");self.x=a["x"];rings=a["rings"]
        self.tr=np.c_[rings[:,0,2],rings[:,48,2],rings[:,24,1]];self.floor=Z
    def param(self,x):
        K=self.k;t=np.stack([np.interp(x,self.x,v) for v in self.tr.T],axis=-1)
        p=np.stack([np.interp(x,K[:,0],v) for v in K[:,1:].T],axis=-1)
        return p,t
    def __call__(self,V,start=9.):
        out=V.copy();x,y,z=V.T
        w=q((x-start)/(12.-start))*(1-q((x-36.25)/7.5))*q((z-self.floor)/4.)
        sel=w>0
        if not sel.any():return out,w
        P,T=self.param(x[sel]);dh=T-P;scale=(z[sel]-.5*(P[:,0]+P[:,1]))/(.5*(P[:,0]-P[:,1]))
        out[sel,1]+=w[sel]*y[sel]/P[:,2]*dh[:,2]
        out[sel,2]+=.5*w[sel]*(dh[:,0]+dh[:,1]+scale*(dh[:,0]-dh[:,1]))
        return out,w


def refine(V,F,planes,local=False,floor=15.):
    """Split real source triangles *in* their planes with shared edge IDs.
    No projection to a guessed ellipse and no connectivity-changing tolerance weld.
    """
    cs=np.asarray(planes);eps=2e-7;v=V.tolist();xf=V[:,0];table={};ff=[];parent=[];extra=[]
    T=xf[F];li=np.searchsorted(cs,T.min(1)+eps);ri=np.searchsorted(cs,T.max(1)-eps,side="right")
    active=(li<ri)
    if local:
        # A made-up grid across a flat centre-seam or deep bay floor pays
        # no new OML. Cut only surface triangles, then split incident edges
        # (in their own planes) on the opposite side to maintain conformity.
        active&=(V[:,2][F].max(1)>floor)&(abs(V[:,1])[F].max(1)>1.e-7)
    bulk=np.flatnonzero(~active);lines=list(map(float,cs))
    for j in np.flatnonzero(active):
        a,b,c=map(int,F[j]);group={k:[] for k in range(li[j]-1,ri[j])}
        for u,w in [(a,b),(b,c),(c,a)]:
            low,high=sorted([xf[u],xf[w]]);p0=bisect.bisect_left(lines,low+eps);p1=bisect.bisect_right(lines,high-eps)
            cuts=list(range(max(p0,li[j]),min(p1,ri[j])))
            if xf[u]>xf[w]:cuts.reverse()
            verts=[u]
            i,l=sorted([u,w])
            for h in cuts:
                key=(i,l,h);id_=table.get(key)
                if id_ is None:
                    x=lines[h];t=(x-xf[i])/(xf[l]-xf[i]);co=V[i]+t*(V[l]-V[i]);co[0]=x
                    id_=table[key]=len(v);v.append(co.tolist());extra.append([i,l,t])
                verts.append(id_)
            verts.append(w)
            for n,m in zip(verts,verts[1:]):
                t=.5*(v[n][0]+v[m][0]);k=max(li[j]-1,min(ri[j]-1,bisect.bisect_right(lines,t)-1))
                group[k].extend([n,m])
        for seq in group.values():
            idx=list(dict.fromkeys(seq))
            if len(idx)<3:continue
            for k in range(1,len(idx)-1):ff.append([idx[0],idx[k],idx[k+1]]);parent.append(int(j))
    split={}
    for (i,j,h),k in table.items():split.setdefault((i,j),[]).append(k)
    for a in split.values():a.sort(key=lambda i:v[i][0])
    for j in bulk:
        face=F[j];seq=[]
        for i,k in zip(face,(face[1],face[2],face[0])):
            seq.append(i);add=split.get((min(i,k),max(i,k)))
            if add:seq.extend(add if v[i][0]<v[k][0] else reversed(add))
        if len(seq)==3:
            ff.append(seq);parent.append(j)
        else:
            ix=len(v);v.append(np.mean(V[face],axis=0).tolist())
            for a,b in zip(seq,seq[1:]+seq[:1]):ff.append((a,b,ix));parent.append(j)
    v=np.asarray(v);f=np.asarray(ff,dtype="i4");par=np.asarray(parent,dtype="i4")
    A=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);B=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    orig=A[par];mask=np.linalg.norm(orig,axis=1)>1.e-16
    err=float((np.abs(np.einsum("ijk,ik->ij",v[f[mask]]-V[F[par[mask],0]][:,None,:],orig[mask]))/
               np.linalg.norm(orig[mask],axis=1)[:,None]).max())
    area=float(np.linalg.norm(np.stack([np.bincount(par,weights=q,minlength=len(F)) for q in B.T],axis=1)-A,axis=1).max())
    if err>.001 or area>.0001:raise ValueError(("nonconforming subdivision",err,area))
    return v,f,par,dict(plane_error=err,oriented_area_error=area,native_faces=len(F),refined_faces=len(f))


def small_faces(B,ff,fixed,active,original,trace=False):
    """Local conforming collapse only. No hole filling, remote cleanup or
    change to a fixed source coordinate. Preserve the signed parent ID at a
    tie. The *separate* audit still checks for remaining defects after weld.
    """
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    ix=np.unique(ff[active]);pairs=cKDTree(B[ix]).query_pairs(1.05e-5,output_type="ndarray")
    _,grp=connected_components(coo_matrix((np.ones(len(pairs)),pairs.T),shape=(len(ix),len(ix))),directed=False)
    ids=np.arange(len(B));keys,n=np.unique(grp,return_counts=True)
    for k in keys[n>1]:
        sel=ix[grp==k];p=sel[fixed[sel]];old=sel[sel<original]
        if len(p)>1 and not np.all(B[p]==B[p[0]]):continue
        ids[sel]=p[0] if len(p) else old[0] if len(old) else sel[0]
    changed_ids=ids!=np.arange(len(B));f2=ids[ff]
    p=B[f2].astype(float);A=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);drop=(active|np.any(changed_ids[ff],axis=1))&np.all(A==0,axis=1)
    result=(f2[~drop].astype("i4"),dict(locally_collapsed_vertices=int(changed_ids.sum()),locally_removed_zero_faces=int(drop.sum())))
    return (*result,~drop) if trace else result


def bed2fs(v,off,sg):
    x,y,z=(v-off).T;return np.c_[x,sg*z,-sg*y]


def fs2bed(v,off,sg):
    x,y,z=v.T;return np.c_[x,-sg*z,sg*y]+off


def decode(p):
    t=stl(Path(p));v,k=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    return v,k.reshape(-1,3).astype("i4")


def encode(p,v,f):
    # One deterministic native/Blender read-back writer. Hash equality
    # covers coordinates, winding, triangle order AND the normal/attribute.
    from r1012a_graft import REC
    t=np.asarray(v,"<f4")[f];A=np.cross(t[:,1].astype(float)-t[:,0],t[:,2].astype(float)-t[:,0])
    rec=np.zeros(len(t),dtype=REC);rec["n"]=A/np.maximum(np.linalg.norm(A,axis=1)[:,None],1e-30);rec["v"]=t
    with p.open("xb") as h:
        h.write(b"A380 C2-R2 native print triangles (mm)".ljust(80,b"\0"));h.write(struct.pack("<I",len(t)));h.write(rec.tobytes())
    return ref(p)


def stored(dst,v,f,**kwargs):
    with dst.open("xb") as z:np.savez_compressed(z,v=v,f=f,**kwargs)
    return ref(dst)


def hits_y(mesh,V,z,sg):
    a=np.stack([V[:,0],np.full(len(V),30.*sg),z],axis=1);b=a.copy();b[:,1]*=-1
    fr,i=mesh.rays(a,b);return sg*(a[:,1]+fr*(b[:,1]-a[:,1])),i


def outlines(reg):
    import shapely as sh
    w=read(reg["windows_doors"][0]);trace=read(S/"r10_sections.json");pp=[]
    for sg,deck,loop in w["windows"]:
        if sg>0 and min(p[0] for p in loop)<45:pp.append((deck,sh.Polygon(loop)))
    for a in w["doors"]:
        if a["side"]>0 and min(p[0] for p in a["outer"])<45:pp.append((a["id"],sh.Polygon(a["outer"])))
    for j in (2,3):
        p=np.array(trace[f"pane{j}_xz"])
        if j==2:p[:,0]+=[.17 if i in (0,1,7) else -.05 if i in (3,4,5) else .07 for i in range(len(p))]
        else:p[:,0]+=[.04 if i in (0,1,7,8) else 0 for i in range(len(p))]
        pp.append((f"cockpit-{j}",sh.Polygon(p)))
    return pp


def recast(v,new,w,sg,reg,oldmesh,newmesh):
    """Fix the drawn XZ edges of actual inlays and annular cutter surfaces.
    The cap is obtained from the rebuilt *triangle* envelope. Preserve each
    source's signed normal recess from the cap, not its obsolete Y coordinate.
    """
    import shapely as sh
    ids=np.flatnonzero((w>0)&(sg*v[:,1]>3.7))
    out=new.copy();regions=outlines(reg);pts=sh.points(v[ids][:,[0,2]])
    ds=np.full(len(ids),np.inf)
    for _,poly in regions:ds=np.minimum(ds,sh.distance(pts,poly))
    use=ds<.60;idx=ids[use];alpha=1-q((ds[use]-.02)/.58)
    if not len(idx):return out,0
    z1=v[idx,2]+(1-alpha)*(new[idx,2]-v[idx,2]);oldy,i=hits_y(oldmesh,v[idx],v[idx,2],sg)
    ny,j=hits_y(newmesh,v[idx],z1,sg)
    if min(i.min(),j.min())<0:raise ValueError("unregistered outline ray")
    dep=sg*v[idx,1]-oldy
    # Deep interior centre-seam stocks aren't an exterior boundary; this
    # reparameterisation is only for the actual exposed cells and recess.
    valid=dep>-.90;k=idx[valid];a=alpha[valid];newy=ny[valid]+dep[valid]*(
        abs(oldmesh.n[i[valid],1])/np.maximum(.05,abs(newmesh.n[j[valid],1])))
    out[k,1]=sg*((1-a)*(sg*new[k,1])+a*newy);out[k,2]=z1[valid]
    return out,len(k)


def crown(R,O,floor=15.):
    O.mkdir(exist_ok=False);Q=O/"owners";Q.mkdir();D=R.parent;frozen=read(R/"inputs.json");reg=read(ref(*frozen["frozen"])[0])
    G=Graft(D,floor);lay=read(ref(*frozen["layout"])[0])["groups"];cuts=np.arange(9.,43.75+.001,.125)
    g=np.load(ref(*reg["uncut"])[0]);v0=np.array(g["v"]);f0=g["f"]
    v,f,parents,stat=refine(v0,f0,cuts,True,floor);v1,w=G(v)
    uv=stored(O/"new-uncut.npz",v1,f);oldMesh=Mesh(v0[f0],"original host");newMesh=Mesh(v1[f],"fair host")
    A=G.k[:,0];P,T=G.param(A);delta=float(abs(P-T).max())
    if delta>1e-12 or not np.array_equal(v1[w==0],v[w==0]):raise ValueError(("knot or mask changed",delta))
    # Controls exercise the same *active stock* mask which is enforced below.
    badx,_=G(v,start=8.);b=(v[:,0]>8)&(v[:,0]<9)&(abs(v[:,1])<3.7)&(v[:,2]>=17.5)
    bd=float(np.linalg.norm(badx[b]-v[b],axis=1).max());mask=w==0;fault=v1.copy();fault[np.flatnonzero(mask)[0],2]+=.01
    if bd<=0 or np.array_equal(v[mask],fault[mask]):raise ValueError("inert protected controls")
    rows={};geo={}
    nr=read(R/"signed-native.json");native=np.load(ref(*nr["native"])[0])
    for tag,sg in (("L",-1),("R",1)):
        base="Fuselage-"+tag;off=np.array(lay[base]["offset"])
        for slot in (1,2):
            name=base+f"-{slot}.stl";k=base+f" | AMS {slot}";ref(*reg["bed"][name])
            bed=native[k+"|v"].astype(float);faces=native[k+"|f"];fs=bed2fs(bed,off,sg)
            vv,ff,par,rs=refine(fs,faces,cuts,True,floor)
            proposed,we=G(vv);target,nrc=recast(vv,proposed,we,sg,reg,oldMesh,newMesh)
            # The signed internal bay cutter extends to Z15.34; absolutely
            # freeze it and its adjoining internal walls, not just its AABB's centre.
            inner=(vv[:,0]<=24.01)&(abs(vv[:,1])<=4.68)&(vv[:,2]<=15.38)
            target[inner]=vv[inner]
            fixed=(we==0)|inner
            if not np.array_equal(target[fixed],vv[fixed]):raise ValueError("moved protected material")
            B=fs2bed(target,off,sg).astype("f4")
            if not np.array_equal(B[:len(bed)][fixed[:len(bed)]],bed[fixed[:len(bed)]].astype("f4")):raise ValueError("source bed quantisation changed")
            hot=np.any(~fixed[ff],axis=1)
            ff,clean=small_faces(B,ff,fixed,hot,len(bed));rs.update(clean)
            meshpath=O/(base+f"-{slot}.npz");art=stored(meshpath,B,ff)
            geom=encode(Q/name,B,ff);geo[name]=dict(mesh=art,stl=geom)
            rows[name]=dict(**rs,source=reg["bed"][name],signed_native=nr["owners"][k]["source"],changed_vertices=int((np.linalg.norm(target-vv,axis=1)>0).sum()),
                        maximum_delta=np.linalg.norm(target-vv,axis=1).max(),fixed_original=int(fixed[:len(bed)].sum()),
                        fixed_original_moved=0,cap_or_groove_vertices_recast=nrc,internal_cutter_guard_vertices=int(inner.sum()))
            print("R2 PHYSICAL",name,rows[name]["maximum_delta"],"mm;",len(ff),"facets",geom[1],flush=True)
    kn=[[float(x),float(np.max(abs(a-b)))] for x,a,b in zip(A,P,T)]
    write(O/"crown.json",dict(status="R&D: physical graft, unadopted pending all local gates",ruling=frozen["ruling"],floor=floor,
        owners=geo,source_G=uv,refinement=stat,measurements=rows,ring_pitch=.125,knot_delta=kn,
        controls=dict(x8_brow_mm=bd,point01_protected_mm=float(np.linalg.norm(fault-v1,axis=1).max())),
        cuts_and_masks=reg["masks"],bay_cutter=ref(*reg["registered_cut_separate_from_legitimate_masks"])))


if __name__=="__main__":
    args=sys.argv[1:]
    if args[0]=="resplit":
        from c2r_resplit import repair
        repair(*(Path(p).resolve() for p in args[1:]))
    elif args[0]=="crown":crown(Path(args[1]),Path(args[2]),float(args[3]) if len(args)>3 else 15.)
    else:freeze(*[Path(p) for p in args])
