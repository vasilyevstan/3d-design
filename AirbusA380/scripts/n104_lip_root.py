"""Pay the fixed-lip pinch with native stock, not an STL weld or an OML cut.

python -B n104_lip_root.py ISSUE1 R85_P1 R92_NOSE R96_FIVE OUT
The stock is added on the *inner* side of the actual upper wedge triangles.
Report local repair and unrelated pre-existing STL defects separately.
"""
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation

from gear_registered_five import check, put, read, sha
from n66_registered_drawer import allof, box, bounds, geom, glass, hit, load, tf, volume
from receiver_archive import write_mesh
from stand_lift import T, load as stl
from w98_hidden_frame import at, ref


def meshdata(m):
    a=m.to_mesh64()
    return np.asarray(a.vert_properties)[:,:3],np.asarray(a.tri_verts)


def stats(v,f,coords=lambda a:a):
    u,inv,counts=np.unique(v,axis=0,return_inverse=True,return_counts=True)
    tr=inv.reshape(-1)[f];p=coords(u)
    e=np.vstack((tr[:,[0,1]],tr[:,[1,2]],tr[:,[2,0]]))
    edges,ct=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    bad=edges[ct!=2];dup=counts>1
    cross=np.cross(u[tr[:,1]].astype(float)-u[tr[:,0]],u[tr[:,2]].astype(float)-u[tr[:,0]])
    zero=~np.any(cross!=0,axis=1)
    def region(p):
        return (p[...,0]>1.65)&(p[...,0]<2.27)&(abs(p[...,1])<2.96)&(p[...,2]<13.5)
    return dict(other_and_local_bad_edges=len(bad),other_and_local_flat_triangles=int(zero.sum()),
                root_bad_edges=int(region(p[bad]).any(axis=1).sum()),
                root_flat_triangles=int((zero&region(p[tr]).any(axis=1)).sum()),
                root_exact_duplicate_vertices=int((counts[region(p)&dup]-1).sum()))


def wedge(H,lip,N):
    """Source front is not necessarily at exactly the nominal decimal 1.89.
    Take the *actual* inner front fan, reuse its vertices, and lap into
    the pressure-body back face. Every new piece is clipped to uncut stock.
    No material is ever taken off the original airframe or the lip.
    """
    v,f=meshdata(H);lv,_=meshdata(lip)
    q=lv[lv[:,0]==lv[:,0].min()];q=q[np.argsort(q[:,1])]
    lim=np.abs(v[:,2]-np.interp(v[:,1],q[:,1],q[:,2]))<.015
    a=v[(abs(v[:,0]-1.89)<.00003)&lim,0]
    x,cnt=np.unique(a,return_counts=True);x0=x[cnt.argmax()]
    rim=(v[:,0]==x0)&lim&(abs(v[:,1])<=2.951)
    p=v[f];normal=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    ids=np.flatnonzero(rim[f].any(1)&(p[:,:,0].min(1)>=x0)&(p[:,:,0].max(1)>x0+1e-6)&
                       (normal[:,2]>0)&(p[:,:,2].max(1)<13.6))
    if len(ids)<24:raise ValueError(("missing actual upper lip fan",x0,len(ids)))
    polys=[]
    for i in ids:
        b=p[i].copy();t=b.copy()
        t[rim[f[i]]]+=np.array([-.110,0.,.78])
        # A paid overlap into the old lip, proportional to its actual
        # longitudinal wedge. Do not translate its exterior skin outward.
        b[:,2]-=np.minimum(.055,.20*np.maximum(0.,b[:,0]-x0))
        polys.append(geom().Manifold.hull_points(np.vstack([b,t])))
    raw=glass(allof(polys).trim_by_plane([-1,0,0],-2.170))
    # Ignore the tiny pre-existing external delta of the old STL. Never
    # accept it as new stock: the tool only puts back the uncut material.
    gain=glass((raw-H)^N)
    direct=glass(H+(raw^N))
    return direct,gain,dict(x0=x0,upper_source_triangles=len(ids),stock_mm3=volume(gain),
                            tool_outside_uncut_mm3=volume(raw-N),actual_new_outside_mm3=volume(gain-N))


def rebuilt(H,lip,N):
    """Split at the measured front aperture face *before* thickening its
    inward lip surface. Do not feed the old four-valent coincidence to a
    vertex weld, or lay a second almost coincident exterior over it.
    """
    V,_=meshdata(H);lv,_=meshdata(lip);line=lv[lv[:,0]==lv[:,0].min()]
    line=line[np.argsort(line[:,1])]
    def near(v):
        return (abs(v[:,1])<=2.951)&(abs(v[:,2]-np.interp(v[:,1],line[:,1],line[:,2]))<.016)
    xx,nn=np.unique(V[(abs(V[:,0]-1.89)<.00003)&near(V),0],return_counts=True);x=xx[nn.argmax()]
    aft,fore=H.split_by_plane([1.,0.,0.],x)
    # Stage only the physical band ending before upper gear contact. Do
    # not reconstruct the aft aircraft or reward its existing topology.
    remainder,section=aft.split_by_plane([1.,0.,0.],2.17)
    v,f=meshdata(section);p=v[f];norm=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
    ridge=(v[:,0]==x)&near(v)
    top=(norm[:,2]>0)&(p[:,:,0].max(axis=1)>x+1e-8)&(p[:,:,2].max(axis=1)<13.6)
    use=ridge[f]&top[:,None]
    ia=np.unique(f[use]);Map=np.arange(len(v));Map[ia]=len(v)+np.arange(len(ia))
    w=v[ia].copy();w[:,2]+=.68*np.clip((2.95-abs(w[:,1]))/.15,0,1)
    g=np.where(use,Map[f],f);extra=[]
    # Complete each opened oriented edge exactly; includes the y=0 split
    # face as well as both ends of the physical inward roof.
    edges={}
    for row,newrow in zip(f,g):
        for i,j in ((0,1),(1,2),(2,0)):
            a,b=int(row[i]),int(row[j]);a1,b1=int(newrow[i]),int(newrow[j])
            if a!=a1 or b!=b1:edges[a,b]=(a1,b1)
    for (a,b),(a1,b1) in edges.items():
        if (b,a) in edges:continue
        if a!=a1:extra.append([a,b1,a1])
        if b!=b1:extra.append([a,b,b1])
    if len(ia)<20:raise ValueError(("empty front lip repair",x,len(ia)))
    sr=glass(geom().Manifold(geom().Mesh64(np.vstack((v,w)),np.asarray(np.vstack((g,extra)),dtype="u8"))))
    changed=glass(sr-section);outside=volume(changed-N)
    fresh=glass(allof([fore,sr,remainder]))
    return fresh,changed,dict(x0=x,raised_ridge=len(ia),new_face_strip=len(extra),
                              stock_mm3=volume(changed),actual_new_outside_mm3=outside)


def fore_law(f):
    # The archived F is a sequenced plunge then yaw about FS(2.90,0).
    ang=np.deg2rad(175*np.clip((f-.38)/.62,0.,1.));c,s=np.cos(ang),np.sin(ang)
    M=np.eye(4);M[:2,:2]=[[c,-s],[s,c]]
    M[:3,3]=[2.9*(1-c),-2.9*s,-2.33*min(1.,f/.38)]
    return M


def clear_fore(g,F,r):
    cmds=read(check(*r["source"]["commands"]));tab=check(*r["source"]["table"])
    with np.load(tab,allow_pickle=False) as t:
        j=list(t["owner_names"]).index("F");ms=t["active_local_to_FS_mm"][:,j]
        err=max(np.max(abs(fore_law(float(c["command"]["Ffraction"]))-M)) for c,M in zip(cmds,ms,strict=True))
    if err>1e-7:raise ValueError(("unregistered continuous fore law",err))
    v,_=meshdata(F);rad=np.linalg.norm(v[:,:2]-[2.9,0.],axis=1).max()
    gaps=[];exc=[]
    for lo,hi,length in ((0.,.38,2.33),(.38,1.,np.deg2rad(175.)*rad)):
        num=int(np.ceil(length/.045));dx=length/num/2
        for i in range(num):
            x=lo+(hi-lo)*(i+.5)/num
            gaps.append(tf(F,fore_law(x)).min_gap(g,2.));exc.append(dx)
    best=np.argmin(np.array(gaps)-exc)
    return dict(rows_checked=len(ms),transform_residual=err,intervals=len(exc),max_step_mm=2*max(exc),
                continuous_lower_gap_mm=gaps[best]-exc[best],midpoint_gap_mm=gaps[best])


def run(issue,p1,nose,five,out):
    from n105_root_surface import formed
    out.mkdir(parents=True,exist_ok=False);(out/"mesh").mkdir()
    I=issue/"installation";p=check(I/"uncut-pressure-body.npz","0ac03b0a4e52942e6c1fdfb93a5ffe6b064f9036b6ca29be2a1b34305e2aacf9")
    N=load(ref(p));z=read(I/"registration.json")["FTS_fixed_lip"];lp=check(I/z["file"],z["STL_sha256"]);lip=stl(lp)
    pr=check(p1/"layout.json","dec9f41f8445e6a6871568ae4ff9cf65e37bdff62543c8d27882bc8f4252a6d9")
    n=read(check(nose/"fit.json","95677f883b2eea25c358f6e1fcbb7c97ddc002f2416bae6e9831a652845409cd"))
    art=read(check(five/"article.json","b3114abfbe36bda86aee7d69171c9fe5b2b87b361c7b2114dbc98b26eec02e96"))
    f,hs=n["assets"]["F"];F=load([nose/f,hs]);rows={};assets={}
    for h in "LR":
        g=read(pr)["groups"]["Fuselage-"+h]
        D=T(Rotation.from_euler("xyz",g["rotation"],degrees=True).as_matrix(),g["offset"]);Di=np.linalg.inv(D)
        path,k=n["assets"]["hard"+h]
        sources={"R85":g["white_npz"],"R92":[nose/path,k]}
        for mode in ("locked","released"):
            path,hs=art["meshes"][f"registered-{h}-{mode}"];sources["R96-"+mode]=[five/path,hs]
        for source,bundle in sources.items():
            label=source+"-"+h;H=load(bundle)
            v,f=meshdata(H);VV=at(v,D).astype("f")
            before=stats(VV,f,lambda a:at(a,Di))
            new,gain,proof=formed(H,lip,N)
            v1,f1=meshdata(new);vbed=at(v1,D).astype("f");after=stats(vbed,f1,lambda a:at(a,Di))
            local=stats(v1,f1)
            fields=dict(source=[str(bundle[0]),bundle[1]],old=before,new_bed=after,new_native=local,geometry=proof)
            print(label,"source/root bed bad edges",before["root_bad_edges"],"->",after["root_bad_edges"],
                  "flat faces",before["root_flat_triangles"],"->",after["root_flat_triangles"],
                  "native",local["root_bad_edges"],"gain",proof,flush=True)
            if volume(gain)>.001:
                travel=fields["fore"]=clear_fore(gain,F,n)
                print(label,"complete registered fore sweep to new stock",travel,flush=True)
            eligible=(not any(after[k] for k in ("root_bad_edges","root_flat_triangles","root_exact_duplicate_vertices"))
                      and proof["actual_new_outside_mm3"]<1e-8 and abs(proof["signed_volume_residual_mm3"])<1e-8
                      and fields.get("fore",{}).get("continuous_lower_gap_mm",0)>=.15)
            fields["local_repair_eligible"]=bool(eligible);rows[label]=fields
            if not eligible:continue
            # Only a qualified local change is archived; full topology of
            # the other gear fits, deposited support and load are not certified.
            dest=out/(label+"-rooted.stl")
            trimesh.Trimesh(vbed,f1,process=False).export(dest)
            with dest.open("rb") as stream:
                st=trimesh.load(stream,file_type="stl",process=False)
            expected=np.asarray(vbed)[f1];actual=np.asarray(st.triangles,dtype="f")
            if not np.array_equal(expected,actual):raise ValueError("STL changed triangles in export")
            assets[label]=dict(stl=ref(dest),FS=write_mesh(out,label,new),gain=write_mesh(out,label+"-gain",gain))
            if before["root_bad_edges"] or before["root_exact_duplicate_vertices"]:
                print("NEGATIVE CONTROL OK",label,"old taper restores root faults",before,flush=True)
    put(out/"fit.json",dict(native=ref(p),lip=ref(lp),p1=ref(pr),nose=ref(nose/"fit.json"),five=ref(five/"article.json"),
                            rows=rows,assets=assets,scope="Only the fixed lip/root; any pre-existing defects outside it remain. No production slicing."))
    return int(len(assets)!=len(rows))


if __name__=="__main__":sys.exit(run(*(Path(s).resolve() for s in sys.argv[1:])))
