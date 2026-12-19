"""C2 B1. Installed read-only metrology on the saved A physical shell.

python c2_exposure.py BUILD NEW_B_DIR (libigl, scipy, coupon environment)
Six equal-area subtriangle centroids per original triangle plus all vertices.
Per-vertex/extreme samples are witnesses; they never add weight to area.
"""
import importlib.util
import sys
from pathlib import Path
import numpy as np
import igl
from c2_geometry import FIVE, ISSUE, array_mesh, md, read, ref, save_mesh, write

# Load only the audit's surface.py, without shadowing the gear installation's modules.
FT_AUDIT=ISSUE.parents[1]/"A380-R1012-12735012/run6/ft-audit"
sys.path.insert(0,str(FT_AUDIT))
try:
    _spec=importlib.util.spec_from_file_location("c2_ft_distance",FT_AUDIT/"surface.py")
    _ft=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(_ft)
finally:
    sys.path.remove(str(FT_AUDIT))
Mesh=_ft.Mesh

POSES={"01c":"05 Ground after return","02c":"06 Down airborne on stand","03c":"01 Flight"}


def asset(p):
    with np.load(p) as g:return g["v"].astype("d"),g["f"].astype("i8")


class Shell:
    def __init__(self,v,f,label):
        self.v=np.ascontiguousarray(v,"d");self.f=np.ascontiguousarray(f,"i8")
        self.bvh=Mesh(v[f],label)
    def winding(self,q):return igl.fast_winding_number(self.v,self.f,np.ascontiguousarray(q,"d"))
    def depth(self,q):
        d,faces,near=self.bvh.points(q);wind=self.winding(q)
        return np.where(wind>=.5,d,-d),wind,near


def make_shell(D,B):
    from w99_output_register import all_sources

    # Measured nonprinting carrier roundoff is NOT an offset to the
    # physical A OML; the reopened print-master hash controls its identity.
    r=read(D/"A-reopened.json");reg=read(D/"trials1/frozen.json")
    if r["unchanged_geometry_count"]!=27:raise ValueError("use the issued A owners, not R10 fallback")
    owners=all_sources(ISSUE/"airframe")
    cut=md.Manifold.batch_boolean([g for k,g in owners.items() if "spar" not in k],md.OpType.Add)
    if cut.status()!=md.Error.NoError or cut.volume()<50000:raise ValueError("incomplete exterior")
    blank=array_mesh(reg["uncut"][0])
    # Fill just the intended opening in the classification branch, not in
    # the actual hardware evidence. Elsewhere both branches use the same
    # physical shell. Pressure fills the open nose bay and the source socket.
    uncut=cut+blank
    refs={k:save_mesh(B/(k+".npz"),m) for k,m in [("A-cut-outer-union",cut),("A-uncut-envelope",uncut)]}
    return refs


def section_sample(v,f):
    tri=v[f];center=tri.mean(1);mids=(tri+np.roll(tri,-1,axis=1))/2
    # Six equal-area triangles radiating from barycentre to edge midpoints.
    pt=np.stack([(center[:,None,:]+tri+mids)/3,(center[:,None,:]+np.roll(tri,-1,axis=1)+mids)/3],axis=2)
    a=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2.
    return pt.reshape(-1,3),np.repeat(a/6,6)


def measure(v,f,skin,blank,owner,extra=(),class_path=None):
    p,weights=section_sample(v,f)
    q=np.vstack((p,v,*extra));n=len(p)
    wn=skin.winding(q);void=np.zeros(len(q),bool)
    outside=wn<.5
    # Classify open bays separately, never green-label a body simply because
    # no material above was intersected. The entire ambiguity set is tested.
    # Outside the bounding box of the added pressure envelope, void is false.
    lo,hi=blank.v.min(0),blank.v.max(0)
    ix=np.flatnonzero(outside&np.all((q>=lo)&(q<=hi),axis=1))
    if len(ix):void[ix]=blank.winding(q[ix])>=.5
    external=outside&~void
    labels=np.where(void,1,np.where(external,2,0)).astype("u1")
    if class_path is not None:
        with class_path.open("xb") as fh:np.savez_compressed(fh,classes=labels,area_samples=np.int64(n))
    areas=[float(weights[mask[:n]].sum()) for mask in [~outside,void,external]]
    out_idx=np.flatnonzero(external);result=dict(surface_mm2=float(weights.sum()),samples=len(q),
        class_area_mm2=dict(zip(("uncut_OML_inside","bay_void","truly_outside"),areas)),
        area_weighted_outside_share=areas[-1]/weights.sum(),counts=[int(a.sum()) for a in [~outside,void,external]],
        no_footprint=0,worst_nearest=None,vertical_high=None,vertical_low=None)
    if not len(out_idx):return result
    V=q[out_idx];dist,face,near=skin.bvh.points(V);k=int(dist.argmax())
    result["worst_nearest"]=dict(signed_outward_mm=dist[k],FS=V[k],closest_FS=near[k],surface_face=int(face[k]))
    dz=np.array([0.,0.,250.]);up,ui=skin.bvh.rays(V,V+dz);dn,di=skin.bvh.rays(V,V-dz)
    hu=ui>=0;hd=di>=0
    chosen=np.where(hd&(~hu|(dn<up)),250*dn,-250*up)
    valid=hu|hd;result["no_footprint"]=int((~valid).sum())
    for fn,mask,op in [("vertical_high",valid&(chosen>0),np.argmax),("vertical_low",valid&(chosen<0),np.argmin)]:
        ix=np.flatnonzero(mask)
        if len(ix):
            k=ix[op(chosen[ix])];result[fn]=dict(signed_vertical_mm=chosen[k],FS=V[k],local_skin_z=V[k,2]-chosen[k])
    return result


def main(D,B):
    B.mkdir(parents=True,exist_ok=False)
    refs=make_shell(D,B)
    write(B/"OML.json",dict(A=ref(D/"MERIDIAN-380-C2-exterior-finish.blend"),
        frozen=ref(D/"trials1/frozen.json"),posed_meshes=refs,sampling="six barycentric equal-area subcells/face plus native vertices; zero vertex weight",
        frame="same FS for all three registered installs; no independent camera refit"))
    s=Shell(*asset(refs["A-cut-outer-union"][0]),"cut");u=Shell(*asset(refs["A-uncut-envelope"][0]),"envelope")
    r=read(FIVE/"article.json");cabin=np.array([[100,0,20],[100,0,80.]])
    assert tuple(s.winding(cabin)>=.5)==(True,False)
    poses={};cache={}
    for tag,scene in POSES.items():
        rows={};actors={q["owner"]:q for q in r["scenes"][scene]}
        if len(actors)!=56 or len({q for q in actors if q.endswith("-drive")})<2:raise ValueError("missing installed object")
        for owner,act in actors.items():
            if owner.startswith(("Stand","shared")):continue
            key=(act["mesh"],tuple(np.array(act["T"]).ravel()))
            if key in cache:rows[owner]=cache[key];continue
            path,dig=r["meshes"][act["mesh"]];v,f=asset(ref(FIVE/path,dig)[0]);T=np.array(act["T"]);v=v@T[:3,:3].T+T[:3,3]
            extra=[]
            if owner=="WR-slave" and tag in ("01c","02c"):
                h=Mesh(v[f],owner);pt=np.array([[86.9714,10.9647,16.9060]])
                ds,_,foot=h.points(pt)
                if ds[0]<.00015:extra.append(foot)
            rows[owner]=cache[key]=measure(v,f,s,u,owner,extra)
        poses[tag]=rows
        write(B/("exposure-"+tag+".json"),rows)
        print("B1",tag,"area-weighted original WR-slave / jaw1",[(n,rows[n]["area_weighted_outside_share"],
              None if not rows[n]["worst_nearest"] else rows[n]["worst_nearest"]["signed_outward_mm"]) for n in ("WR-slave","WR-jaw1")],flush=True)
    controls(D,B,poses,s,u,r)


def controls(D,B,poses,s,u,r):
    # Translate the WHOLE drive, not an unattached marker. Report separately
    # (a) the published material witness on a single local skin patch, and
    # (b) the change in the global extremum, which can switch closest skins.
    a=next(x for x in r["scenes"][POSES["01c"]] if x["owner"]=="WR-drive")
    v,f=asset(FIVE/r["meshes"][a["mesh"]][0]);T=np.array(a["T"]);v=v@T[:3,:3].T+T[:3,3]
    base=poses["01c"]["WR-drive"];sample=np.vstack((section_sample(v,f)[0],v))
    after={};ds,_,n=s.depth(sample)
    for label,row in [("global_nearest_witness",base["worst_nearest"]),("vertical_high_witness",base["vertical_high"])]:
        p=np.array(row["FS"]);i=int(np.linalg.norm(sample-p,axis=1).argmin())
        assert np.linalg.norm(sample[i]-p)<1e-10
        axis=(p-n[i])/np.linalg.norm(p-n[i])
        shifted=measure(v+.2*axis,f,s,u,"WR-drive moved outward");d,m,near=s.bvh.points([p+.2*axis])
        after[label]=dict(direction_FS=axis,material_before=p,material_after=p+.2*axis,
            own_point_nearest_delta_mm=d[0]+ds[i],global_nearest_delta_mm=
            shifted["worst_nearest"]["signed_outward_mm"]-base["worst_nearest"]["signed_outward_mm"],shifted=shifted)
    # The original G-X global metric is NOT silently replaced with a
    # single-point normal translation test if a closest-feature switch occurs.
    witness_delta=after["vertical_high_witness"]["own_point_nearest_delta_mm"]
    global_delta=after["global_nearest_witness"]["global_nearest_delta_mm"]
    if witness_delta<.19:raise ValueError(("material witness missed physical .20 displacement",after))
    look=np.array([[90.,6.,40.]])
    fr,idx=u.bvh.rays(look,look-[0,0,50.]);face=idx[0]
    pp=look[0]-np.array([0,0,50.])*fr[0];nn=u.bvh.n[face]
    if nn[2]<0:nn=-nn
    aa=np.eye(3)[np.argmin(abs(nn))];aa-=nn*(aa@nn);aa/=np.linalg.norm(aa);bb=np.cross(nn,aa)
    def pad(d0,d1):
        return md.Manifold.cube((.1,.1,d1-d0)).translate((-.05,-.05,-d1)).transform(np.column_stack((aa,bb,nn,pp)))
    pad0=pad(.75,1.05);stub=pad(.55,.78);joined=pad0+stub
    if len(joined.decompose())!=1 or (pad0^stub).volume()<.00029:raise ValueError("unattached stub control")
    vals=np.array([u.depth(m.to_mesh64().vert_properties[:,:3])[0].min() for m in (pad0,joined)])
    if not (vals[0]>=.65>vals[1]):raise ValueError(("missed .20 stub",vals))
    b=poses["03c"]["WR-jaw1"];a=poses["01c"]["WR-slave"]
    if not(a["vertical_high"]["signed_vertical_mm"]>5.6 and b["vertical_low"]["signed_vertical_mm"]<-5.6
           and a["worst_nearest"]["signed_outward_mm"]>3.4 and b["worst_nearest"]["signed_outward_mm"]>5.2):
        raise ValueError(("original exposure controls not recovered",a,b))
    if not any(v["class_area_mm2"]["bay_void"]>0 for n,v in poses["03c"].items() if n.startswith("N-")):raise ValueError("open nose incorrectly inside")
    reported=np.array([[86.9714,10.9647,16.9060]])
    fr,ids=s.bvh.rays(reported,reported-[0,0,100]);old_z=fr[0]*100
    if ids[0]<0 or abs(old_z-5.7123)>.00015:raise ValueError(("fixed vertical control not reproduced",old_z))
    before={x["owner"] for x in r["scenes"][POSES["01c"]]};partial=before-{"WR-drive"}
    if not (len(before)==56 and before-partial=={"WR-drive"}):raise ValueError("missing-object control ineffective")
    write(B/"exposure.json",dict(OML=ref(B/"OML.json"),poses=poses,original_registration=ref(FIVE/"article.json"),
         sampled_KD_old_upper_bounds=[3.578,5.391],controls=dict(drive_outward=after,stub_depths=vals,
         stub_bond_mm3=(pad0^stub).volume(),old_fixed_vertical_mm=old_z,missing_owner=list(before-partial),
         open_bay_separate=True),status="MEASURED; HOLD global drive self-control" if global_delta<.19 else "MEASURED"))
    print("NEGATIVE CONTROL OK R96 original vertical/nearest independently; +.20 local witness",witness_delta,
          "stub depths",vals,"fixed slave",old_z,flush=True)
    print("GLOBAL drive self-control .20 outward: actual",global_delta,"required >=.19; not substituted by the local reading",flush=True)


def resume(D,B):
    manifest=read(B/"OML.json")
    ref(*manifest["A"]);ref(*manifest["frozen"])
    get=lambda name:Shell(*asset(ref(*manifest["posed_meshes"][name])[0]),name)
    controls(D,B,{k:read(B/("exposure-"+k+".json")) for k in POSES},get("A-cut-outer-union"),
             get("A-uncut-envelope"),read(FIVE/"article.json"))


def labels(D,B):
    z=read(B/"OML.json");get=lambda k:Shell(*asset(ref(*z["posed_meshes"][k])[0]),k)
    s=get("A-cut-outer-union");u=get("A-uncut-envelope");r=read(FIVE/"article.json");cache={};out=B/"point-classes"
    out.mkdir(exist_ok=False);poses={}
    for k,sc in POSES.items():
        rows=read(B/("exposure-"+k+".json"));poses[k]={}
        for a in r["scenes"][sc]:
            n=a["owner"]
            if n not in rows:continue
            sig=(a["mesh"],tuple(np.array(a["T"]).ravel()))
            if sig not in cache:
                v,f=asset(ref(FIVE/r["meshes"][a["mesh"]][0],r["meshes"][a["mesh"]][1])[0])
                T=np.array(a["T"]);v=v@T[:3,:3].T+T[:3,3];extra=[]
                if n=="WR-slave" and k!="03c":
                    dd,_,q=Mesh(v[f],n).points([[86.9714,10.9647,16.9060]])
                    if dd[0]<.00015:extra=[q]
                dst=out/(k+"-"+n+".npz");rec=measure(v,f,s,u,n,extra,dst)
                if rec["counts"]!=rows[n]["counts"]:raise ValueError(("sample replay changed",k,n))
                cache[sig]=ref(dst)
            poses[k][n]=cache[sig]
    write(out/"index.json",dict(poses=poses,labels=["inside cut OML","bay/internal void","truly outside"],
          sample_order="six equal-area triangle subcells, vertices, then fixed WR witness; no fitting"))


if __name__=="__main__":
    args=sys.argv[1:];job=main
    if args[0] in ("controls","labels"):job={"controls":resume,"labels":labels}[args.pop(0)]
    job(*(Path(p).resolve() for p in args))
