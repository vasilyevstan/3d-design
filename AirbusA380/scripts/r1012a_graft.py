"""Exact oriented-facet splice: preserve unrelated parent facets byte-for-byte.
make RUN6 ISSUE OUT
apply REGISTER PARENT_AIRFRAME NEW_DIR [--pre-relief PRE_AIRFRAME --cutter WORLD.stl ...]
The optional branch MUST recreate the supplied parent's relief first. No file
in the parent or the issue is overwritten, no other colour owner is emitted.
"""
import argparse, collections, hashlib, struct
from pathlib import Path
import numpy as np
from r1012a_radome import sha,read,save
from r1012_radome import solid,export

REC=np.dtype([("n","<f4",(3,)),("v","<f4",(3,3)),("attr","<u2")])
def recs(p):
    a=p.read_bytes()
    if len(a)!=84+50*struct.unpack_from("<I",a,80)[0]:raise ValueError(f"not binary STL: {p}")
    return np.frombuffer(a,dtype=REC,offset=84).copy()
def keys(a):
    c=a["v"].copy();c[c==0]=0 # same signed coordinate; cyclic starts only. Never reverse winding.
    i=np.lexsort((c[:,:,2],c[:,:,1],c[:,:,0]))[:,0]
    r=c[np.arange(len(c))[:,None],(i[:,None]+np.arange(3))%3]
    return [bytes(v) for v in np.ascontiguousarray(r.reshape(-1,9)).view("V36").ravel()]
def sig(keys):return hashlib.sha256(b"".join(sorted(keys))).hexdigest()
def take(a,k,remove):
    need=remove.copy();removed=np.zeros(len(a),bool)
    for i,val in enumerate(k):
        if need[val]:
            removed[i]=True;need[val]-=1
    missing=+need
    if missing:raise ValueError(f"{sum(missing.values())} required oriented source triangles missing; overlapping relief, wrong register or stale source")
    return removed
def splice(a,old,new):
    mask=take(a,keys(a),collections.Counter(keys(old)))
    return np.concatenate([a[~mask],new]),a[~mask]
def write(p,a):
    if p.exists():raise FileExistsError(p)
    p.write_bytes(b"R10.12a registered splice, mm".ljust(80,b"\0")+struct.pack("<I",len(a))+a.tobytes())
def bounds(q):return [q.min(axis=(0,1)),q.max(axis=(0,1))]
def plane(side,offset):
    s=-1 if side=="L" else 1;m=np.array([[1.,0,0],[0,0,-s],[0,s,0]])
    return np.vstack([np.c_[m,offset],[0,0,0,1]])

def make(B,D,O):
    O.mkdir(parents=True,exist_ok=False)
    reg=dict(frame="world mm: nose x=0, +x aft, y=0 centreplane; y<0 L; bed mm with same x axis",
             native_graft_plane_world_x_mm=2.,native_graft_plane_bed_x_mm=28.,owners={})
    layout=read(D/"airframe/layout.json")["groups"];P=next((D/"installation/layout-stls").glob("*Pressure*.stl")).relative_to(D)
    for name,p in [("pressure",P),*((s,Path(f"airframe/Fuselage-{s}-1.stl")) for s in "LR")]:
        a,b=recs(B/p),recs(D/p);ka,kb=keys(a),keys(b)
        ca,cb=collections.Counter(ka),collections.Counter(kb)
        old=a[take(a,ka,ca-cb)];new=b[take(b,kb,cb-ca)]
        back,ret=splice(a,old,new)
        assert collections.Counter(keys(back))==cb
        # Swapping this fault for a single source facet MUST prevent a graft.
        bad=old.copy();bad[0]["v"][:,0]+=.02
        try:splice(a,bad,new)
        except ValueError as exc:fault=str(exc)
        else:raise ValueError("unregistered donor patch was accepted")
        # Added/removed vertices, independent of changed incident FACE support.
        def coords(t):
            x=t["v"].reshape(-1,3).copy();x[x==0]=0.
            return np.unique(x.view("V12").ravel())
        o,n=coords(a),coords(b)
        mv=np.r_[np.setdiff1d(o,n),np.setdiff1d(n,o)].view("<f4").reshape(-1,3)
        W=plane(name,layout[f"Fuselage-{name}"]["offset"]) if name!="pressure" else np.eye(4)
        inv=np.linalg.inv(W);vv=mv@inv[:3,:3].T+inv[:3,3]
        assert vv[:,0].max()<2.00001
        z=O/(name+"-patch.npz");np.savez_compressed(z,old=old,new=new)
        reg["owners"][name]=dict(source_file=p.as_posix(),source_sha256=sha(B/p),issue_sha256=sha(D/p),
                source_oriented_geometry_sha=sig(ka),issue_oriented_geometry_sha=sig(kb),patch=z.name,patch_sha256=sha(z),
                removed=len(old),added=len(new),preserved=len(ret),source_faces=len(a),issued_faces=len(b),
                incident_face_file_bounds=bounds(np.r_[old["v"],new["v"]]),changed_vertex_world_bounds=[vv.min(0),vv.max(0)],
                world_to_file=W,file_to_world=inv,control_002mm=fault)
    save(O/"register.json",reg)
    print("GRAFT REGISTER",[(k,v["removed"],v["added"],v["changed_vertex_world_bounds"]) for k,v in reg["owners"].items()])
    print("NEGATIVE CONTROL OK displaced source triangle refused for pressure/L/R")

def diff(m,n):return max(0,(m-n).volume())+max(0,(n-m).volume())
def apply(reg,P,O,pre=None,cut=None):
    assert bool(pre)==bool(cut),"overlapping bay requires pre-relief parent AND exact closed world cutter(s)"
    O.mkdir(parents=True,exist_ok=False);claims={}
    registry=read(reg)
    lay=read(P/"layout.json")["groups"];lay0=read((pre or P)/"layout.json")["groups"]
    for s in "LR":
        n=f"Fuselage-{s}";fn=n+"-1.stl";r=registry["owners"][s];pp=P/fn;src=(pre or P)/fn
        assert sha(pp)==lay[n]["sha256"]["1"] and sha(src)==lay0[n]["sha256"]["1"]
        for g in (lay[n],lay0[n]):
            assert g["rotation"]==([-90,0,0] if s=="L" else [90,0,0])
            assert np.array_equal(plane(s,g["offset"]),r["world_to_file"])
        z=reg.parent/r["patch"];assert sha(z)==r["patch_sha256"]
        with np.load(z) as ar:merged,keep=splice(recs(src),ar["old"],ar["new"])
        out=O/fn;wr=O/(n+"-before-cutter.stl") if cut else out;write(wr,merged)
        if cut:
            baseline=solid(src);new=solid(wr);delta=[]
            for path in cut:
                # All supplied cutters must be the current parent's, in world mm.
                tool=solid(path).rotate(lay[n]["rotation"]).translate(lay[n]["offset"])
                baseline-=tool;new-=tool;delta.append(dict(path=str(path),sha256=sha(path)))
            err=diff(baseline,solid(pp))
            if err>=.0001:raise ValueError(("pre-relief parent minus cutter(s) does not reproduce CURRENT parent",s,err))
            export(new,out);written=solid(out)
            for path in cut:
                tool=solid(path).rotate(lay[n]["rotation"]).translate(lay[n]["offset"])
                assert (written^tool).volume()<.0001,("bay refilled",s)
        else:delta=[];err=0.
        solid(out) # actual exported STL must reopen as a closed positive solid
        claims[s]=dict(current_parent=str(pp),current_sha256=sha(pp),output=str(out),output_sha256=sha(out),
               unchanged_parent_face_records=len(keep),unchanged_parent_face_bytes_sha256=hashlib.sha256(keep.tobytes()).hexdigest(),
               mode="splice then recut; face byte preservation applies pre-cutter" if cut else "exact local oriented triangle splice",
               reconstructed_parent_difference_mm3=err,cutters=delta)
    save(O/"graft-receipt.json",claims);print("GRAFT RECEIPT",claims)

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);cmd=a.add_subparsers(dest="action",required=True)
    p=cmd.add_parser("make");p.add_argument("run6",type=Path);p.add_argument("issue",type=Path);p.add_argument("out",type=Path)
    p=cmd.add_parser("apply");p.add_argument("register",type=Path);p.add_argument("parent_airframe",type=Path)
    p.add_argument("out",type=Path);p.add_argument("--pre-relief",type=Path);p.add_argument("--cutter",type=Path,action="append")
    args=a.parse_args()
    if args.action=="make":make(args.run6,args.issue,args.out)
    else:apply(args.register,args.parent_airframe,args.out,args.pre_relief,args.cutter)
