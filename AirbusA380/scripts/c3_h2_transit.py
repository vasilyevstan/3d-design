"""Registered motion stock vs a real cut, with an explicit uncut outer
wall. Never treat a hull between snapshots as an authorized subtractor."""
from pathlib import Path
import numpy as np
import shapely as sh
import manifold3d as md
from scipy.spatial.transform import Rotation
from c2_geometry import ref,read,write,array_mesh,save_mesh
from c2r_issue import unpack
from c2r_crown import bed2fs
from c3_detail import tree,arr,mm,union,align,box

def cover(host,roi):
    """Every included closed cube certifies ≥.60 stock to the ACTUAL
    door-cut skin, socket and spar holes by the 1-Lipschitz distance
    bound. Excluded marginal cubes confer no stock or clearance credit."""
    T=tree(host,"cut body including registered sockets");step=.50
    lo,hi=np.reshape(roi.bounding_box(),(2,3));X,Y,Z=[np.arange(l,u,step)+step/2 for l,u in zip(lo,hi)]
    xy=np.stack(np.meshgrid(X,Y,indexing="ij"),axis=-1).reshape(-1,2)
    bits=[];minstock=np.inf;covered=0;ends=np.arange(len(X))
    for z in Z:
        P=np.c_[xy,np.full(len(xy),z)];D=T.points(P)[0].reshape(len(X),len(Y))-step*np.sqrt(3)/2
        inside=D>=.601
        if not inside.any():continue
        minstock=min(minstock,D[inside].min());rect=[];covered+=int(inside.sum())
        for j,y in enumerate(Y):
            I=ends[inside[:,j]]
            for ind in np.split(I,np.flatnonzero(np.diff(I)!=1)+1):
                if len(ind):rect.append(sh.box(X[ind[0]]-step/2,y-step/2,X[ind[-1]]+step/2,y+step/2))
        polys=sh.get_parts(sh.union_all(rect));loops=[]
        for p in polys:
            p=sh.orient_polygons(p);loops.extend([np.asarray(p.exterior.coords)[:-1],*[np.asarray(i.coords)[:-1] for i in p.interiors]])
        cs=md.CrossSection(loops,md.FillRule.NonZero);bits.append(cs.extrude(step).translate((0,0,z-step/2)))
    return union(bits),dict(step=step,cubes=covered,proved_minimum_wall_mm=minstock,limit=.60)

def interior_witness(stock,gear,parent,outer):
    add=(stock^gear)-parent
    if add.volume()<.001:return None
    v,f=arr(add);tc=v[f].mean(1);N=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    un=N/np.maximum(np.linalg.norm(N,axis=1)[:,None],1e-20);T=tree(add,"newly occupied volume")
    # A ball entirely inside the actual positive difference; any inward
    # cut that reaches its centre leaves less than the measured stock.
    best=None
    for depth in (.005,.016,.03,.06):
        test=tc-depth*un;d=T.points(test)[0];near=outer.points(test)[0]
        ok=np.flatnonzero((d>depth*.85)&(near+d<.59))
        if not len(ok):continue
        for j in ok[np.argsort(-d[ok])[:30]]:
            r=min(d[j]*.35,.006);b=box(test[j]-r,test[j]+r);volume=b.volume();v0=(b^add).volume()
            if abs(v0-volume)>1e-10 or v0<=1e-9:continue
            row=dict(point=test[j],certified_cube_halfside=r,whole_cube_mm3=volume,inside_new_contact_mm3=v0,
                     nearest_actual_skin_mm=near[j],maximum_wall_if_centre_is_removed_mm=near[j],wall_limit=.60)
            if best is None or near[j]<best["nearest_actual_skin_mm"]:best=row
            break
    return best
def prepare(o,G,host):
    L=read(o/"inputs.json");f=read(ref(*L["frozen"])[0]);p=Path(ref(*f["article"])[0]);art=read(p)
    roi=box([74,-15,-1],[122,15,24]);src={}
    def orig(n):
        if n not in src:
            path,sha=art["meshes"][n];src[n]=array_mesh(ref(p.parent/path,sha)[0])
        return src[n]
    lay=read(f["layout"][0])["groups"];origbed=unpack(ref(*L["slice"])[0],lay,{"Fuselage-L","Fuselage-R"})
    parent=[]
    for hand,sg in (("L",-1),("R",1)):
        gr="Fuselage-"+hand
        for sl in (1,2,3,4):
            k=gr+f" | AMS {sl}";v=bed2fs(origbed[k+"|v"].astype(float),np.asarray(lay[gr]["offset"]),sg)
            parent.append(mm(v,origbed[k+"|f"])^roi)
    parent=union(parent);candidate=host^roi;outer=tree(host,"uncut exposed wall")
    poses={};unique={};walls={}
    for pose,items in art["scenes"].items():
        for key in ("WL","WR","BL","BR"):
            actors=[]
            for z in items:
                if not z["owner"].startswith(key+"-"):continue
                k=(z["mesh"],np.asarray(z["T"]).tobytes())
                if k not in unique:unique[k]=align(orig(z["mesh"]),z["T"])^roi
                actors.append(unique[k])
            gear=union(actors);poses[pose+"/"+key]=gear
            if pose.startswith("03") or pose.startswith("01") and key.startswith("W"):
                walls[pose+"/"+key]=interior_witness(candidate,gear,parent,outer)
    safe,guard=cover(host,roi);inner=host^safe
    # Distinct signed commanded positives. Include the exact continuous
    # return of each jaw/key, which is not the convex hull of its bore.
    from n27_upper_return import swept
    grabs=[];trans=[]
    first=list(art["scenes"].values())[0];last=list(art["scenes"].values())[4]
    for h in "LR":
        for n in ("jaw0","jaw1","crosskey"):
            k="W"+h+"-"+n;aa=[next(z for z in li if z["owner"]==k) for li in (first,last)]
            m0,m1=[np.array(z["T"]) for z in aa];dr=m1[:3,3]-m0[:3,3]
            if aa[0]["mesh"]!=aa[1]["mesh"] or np.max(abs(m1[:3,:3]-m0[:3,:3]))>1e-12:raise ValueError("not a signed linear path")
            sm=swept(align(orig(aa[0]["mesh"]),m0),dr);grabs.append(sm^roi);trans.append([k,dr,sm.volume()])
    # The routed W report is itself pinned by R96. Test its 49 rigid
    # intervals per actor: linear t and SLERP give |error_chord| ≤
    # theta² * max_vertex_radius /8. Do not cut the enclosing empty AABB.
    pil=Path(ref(*art["variant_sources"]["unchanged_receiver"])[0]);P=read(pil);interval=[];pos=[]
    for h in "LR":
        for key,r in P["W"][h]["actors"].items():
            path,sha=P["assets"]["W"+h+"-"+key+"-routed-FS"];m=array_mesh(ref(pil.parent/path,sha)[0])
            v,_=arr(m);radius=np.linalg.norm(v,axis=1).max();seq=np.array(r["home_to_FS_matrices"])
            for i,(l,u) in enumerate(zip(seq,seq[1:])):
                angle=Rotation.from_matrix(l[:3,:3].T@u[:3,:3]).magnitude();err=angle**2*radius/8
                vl=v@l[:3,:3].T+l[:3,3];vu=v@u[:3,:3].T+u[:3,3]
                bounds=[np.minimum(vl.min(0),vu.min(0))-err,np.maximum(vl.max(0),vu.max(0))+err]
                interval.append(dict(actor="W"+h+"/"+key,segment=i,sagitta_bound_mm=err,xyz=bounds))
                # Positive material at an enrolled intermediate position
                # really is swept. R96 does not pin a single whole-gear
                # continuous Boolean. Never invent an interpolated B path.
                if i not in (0,24,49) and key!="fork-air":pos.append(align(m,l)^roi)
    # Merge per-actor material before trimming to the certified inner
    # volume. Includes inherited interior stock where removal is safe.
    s0=union(list(unique.values())+grabs);cut0=s0^inner
    # Additional real routed W samples are grouped to keep floating
    # arithmetic and memory bounded on the native Mac.
    chunks=[union(pos[i:i+15])^inner for i in range(0,len(pos),15)]
    cut=union([cut0,*chunks]);old=host.volume();changed=host-cut
    remaining={n:((m^changed)-parent).volume() for n,m in poses.items()}
    if cut.volume()<=0 or changed.status()!=md.Error.NoError:raise ValueError(("empty or invalid certified interior cut",cut.volume()))
    # Physically add .05 mm to a retained die wall within actual signed
    # gear. This contrast tests the subtraction predicate, not a CAD name.
    ctrl=None
    for k,m in poses.items():
        gain=(cut^m);v,f0=arr(gain)
        if len(f0)<2:continue
        lo,hi=np.reshape(gain.bounding_box(),(2,3));x=(lo[0]+hi[0])/2;patch=gain^box([x-.025,*lo[1:]],[x+.025,*hi[1:]])
        if patch.volume()<=.001:continue
        ctrl=dict(pose=k,thickness_mm=.05,before=(changed^patch).volume(),after=((changed+patch)^patch).volume())
        if ctrl["after"]<=ctrl["before"]+.001:raise ValueError("inert +.05 intrusion")
        break
    if ctrl is None:raise ValueError("no testable intrusion")
    write(G/"H5.json",dict(R96=ref(p),pilot=ref(pil),original_poses=len(art["scenes"]),stock=guard,outer_conflicts=walls,
        signed_linear_sweeps=trans,W_intervals=interval,individual_extra_W_positions=len(pos),signed_distinct_poses=len(unique),
        removed=save_mesh(G/"H5-signed-inner-cut.npz",cut),removed_mm3=cut.volume(),volume_balance_mm3=old-changed.volume()-cut.volume(),
        remaining_native_positive_mm3=remaining,control=ctrl,continuous_status="Signed W bounds + exact linear returns + real states. Combined B sweep not certified by the six-pose article. Positive wall conflict at a commanded state disproves zero occupation of any containing continuous reservation.",
        unconstrained_all_between_added_upper_bound_mm3=((changed^roi)-parent).volume(),scope="Inner cut only; exterior, registered mechanism meshes and transforms unchanged. No cut made from a loose swept bounding box."))
    print("H5 physically subtracted",cut.volume(),"mm3; wall bound",guard,"shared conflicts",walls,"NEGATIVE CONTROL OK",ctrl,flush=True)
    return cut

def check_inscribed(o,G,host,die,cert,original,certpath):
    p=Path(ref(*original["R96"])[0]);a=read(p);check=None
    for z in a["scenes"]["03 Shared transit"]:
        if not z["owner"].startswith(("BL-","BR-","WL-","WR-")):continue
        k,sha=a["meshes"][z["mesh"]];m=align(array_mesh(ref(p.parent/k,sha)[0]),z["T"])
        part=(m^die);v=part.volume()
        if v<.05:continue
        lo,hi=np.reshape(part.bounding_box(),(2,3));x=(lo[0]+hi[0])/2;patch=part^box([x-.025,*lo[1:]],[x+.025,*hi[1:]])
        if patch.volume()<.001:continue
        new=host-die;res=(new^patch).volume();fault=((new+patch)^patch).volume()
        if res>1e-6 or fault<.001:continue
        check=dict(actor=z["owner"],pose="03 Shared transit",thickness_mm=.05,before=res,after=fault);break
    if not check:raise ValueError("inscribed +.05 actual stock control inactive")
    r=box([70,-20,-5],[125,20,30]);stock=die.min_gap(r-host,1.)
    if stock<.60:raise ValueError(("unsafe actual wall",stock))
    write(G/"H5.json",dict(R96=original["R96"],signed_exact_trial=cert["source"],inscribed=ref(certpath),
        removed=cert["constructed"],removed_mm3=die.volume(),stock=dict(proved_minimum_wall_mm=stock,limit=.60),
        outer_conflicts=original["outer_conflicts"],W_intervals_count=len(original["W_intervals"]),signed_linear_sweeps=original["signed_linear_sweeps"],
        continuous_status=original["continuous_status"],control=check,scope="Physical cut is a certified subset of the true positive swept material. Native and deposited residuals remain under test; no AABB is used as a die."))
    print("H5 actual inscribed negative",die.volume(),"mm3 minimum wall",stock,"NEGATIVE CONTROL OK",check,flush=True)
