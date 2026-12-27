"""AM42: compare the right post and every frozen part to the first split pack."""
from collections import Counter, defaultdict
import hashlib
import json
import zipfile

import numpy as np
import shapely as sh
import trimesh
from scipy.optimize import linear_sum_assignment

from c32installed import hashes
import upright_paths as P


def digest(b):
    return hashlib.sha256(b).hexdigest()


def freeze(old,new,target,label,gate):
    before,after=hashes(old),hashes(new)
    def valid(m):
        return m.keys()==before.keys() and {n for n in m if before[n]!=m[n]}=={target}
    def altered(name):
        raw=(new/name).read_bytes()
        return {**after,name:digest(raw[:-1]+bytes([raw[-1]^1]))}
    gate("AM42 "+label,valid(after),any(valid(altered(n)) for n in before if n!=target),
         f"{len(after)-1} frozen incl one-byte faults; {target} {before[target]} → {after[target]}")


def silhouette(old,new,offset,label,gate):
    # Face-order correspondence bounds every point of every projected
    # triangle by convexity, including interior edges and the post itself.
    v,w=[trimesh.load(f/"body_3_truck.stl",process=False).vertices for f in (old,new)]
    assert v.shape==w.shape
    moving=np.any(v!=w,axis=1)
    a=np.unique(v[moving],axis=0)
    b=np.unique(w[moving],axis=0)
    assert len(a)==len(b)==8
    assert np.max(abs(b-a-[.006,0.,0.]))<.00002
    lo,hi=(a-offset).min(0),(b-offset).max(0)
    assert np.allclose(lo,[1.94,-.4,2.30625],atol=.00002,rtol=0)
    assert np.allclose(hi,[2.738,.4,4.73625],atol=.00002,rtol=0)
    body=w[~moving]
    # A4: post must not extend beyond the truck's plan outline.
    def inside(post):
        return np.all(post[:,:2]>=body[:,:2].min(0)) and np.all(post[:,:2]<=body[:,:2].max(0))
    def deviation(axis,verts):
        return np.max(np.linalg.norm((verts-v)[:,axis],axis=1))
    front,side=[deviation(axis,w) for axis in ((1,2),(0,2))]
    gate("AM42 "+label+" silhouette",max(front,side)<=.02 and inside(b),
         deviation((1,2),w+[0.,.03,0.])<=.02 or deviation((0,2),w+[.03,0.,0.])<=.02 or inside(b+[0.,10.,0.]),
         f"front ≤ {front:.8f}, side ≤ {side:.8f} mm; only eight post corners moved; +.03 each / outside truck")


def groups(r):
    result=defaultdict(list)
    keep=r["extr"]&~P.P.feat_mask(r,("Prime tower","Wipe"))
    for i in np.flatnonzero(keep):
        name=r["names"].get(r["obj"][i])
        if not name or name=="body_3": continue
        result[name,float(r["zr"][i]),int(r["tool"][i])].append(i)
    return {k:np.asarray(i) for k,i in result.items()}


def segments(r,idx):
    return [(r["x0"][i],r["y0"][i],r["x1"][i],r["y1"][i],r["E"][i],
             r["h"][i],r["w"][i],r["feats"][r["feat"][i]]) for i in idx]


def strokes(r,i):
    """E is per continuous deposited road, NOT a whole layer's sum.
    Studio can split one straight run into two G1s at the new seam.
    Split at every discontinuity. Pair roads spatially, never by E.
    """
    breaks=(r["x1"][i[:-1]]!=r["x0"][i[1:]])|(r["y1"][i[:-1]]!=r["y0"][i[1:]])|(np.diff(i)!=1)
    bounds=[]
    for path in np.split(i,np.flatnonzero(breaks)+1):
        x=np.r_[r["x0"][path],r["x1"][path[-1]]]
        y=np.r_[r["y0"][path],r["y1"][path[-1]]]
        bounds.append([min(x),min(y),max(x),max(y),sum(r["E"][path])])
    return np.asarray(bounds)


def footprint(r,i):
    return sh.union_all([sh.LineString(((r["x0"][k],r["y0"][k]),(r["x1"][k],r["y1"][k])))
                        .buffer(r["w"][k]/2,quad_segs=64) for k in i])


def difference(r,i,s,j):
    a,b=strokes(r,i),strokes(s,j)
    if len(a)!=len(b):
        raise ValueError("unpaired roads")
    x,y=linear_sum_assignment(np.linalg.norm(a[:,None,:4]-b[None,:,:4],axis=2))
    de=float(max(abs(a[x,4]-b[y,4])))
    left,right=footprint(r,i),footprint(s,j)
    return dict(hausdorff=left.hausdorff_distance(right),xor_mm2=left.symmetric_difference(right).area,
                delta_e=de,roads=len(a))


def within(row):
    return row["hausdorff"]<=.050 and row["delta_e"]<=.002


def drift(old,new,job,gate):
    a,b=groups(old),groups(new)
    assert a.keys()==b.keys()
    names={k[0] for k in a}
    assert names=={"wing_2","wing_4","body_1"}|({"nose_Gear_Nose"} if job=="p5" else set())
    changed=[]
    nose=True
    resequenced=0
    control=None
    for k,i in a.items():
        n,z,t=k
        j=b[k]
        left,right=segments(old,i),segments(new,j)
        identical=Counter(left)==Counter(right)
        if n=="nose_Gear_Nose":
            # Exact directed moves, multiplicity, E, width, h, feature,
            # tool and Z. AM44 permits Studio's change of print order.
            nose &= identical
            resequenced+=int(identical and left!=right)
        if not identical:
            changed.append(dict(name=n,z=z,tool=t,**difference(old,i,new,j)))
        elif control is None and n=="wing_2" and z==.2:
            # Real decoded stream copy, both endpoints of every deposit in
            # this object/course, including its modelled stock.
            shifted=dict(new)
            for axis in ("x0","x1"):
                shifted[axis]=new[axis].copy()
                shifted[axis][j]+=.10
            control=difference(old,i,shifted,j)
            excess=dict(new,E=new["E"].copy())
            excess["E"][j[0]]+=.01
            extra=difference(old,i,excess,j)
    assert control and abs(control["hausdorff"]-.10)<1e-8 and extra["delta_e"]>.009
    h=max((x["hausdorff"] for x in changed),default=0)
    e=max((x["delta_e"] for x in changed),default=0)
    gate("AM42 "+job+" roads",nose and all(map(within,changed)),within(control) or within(extra),
         f"AM44 ΔU {len(changed)}/{len(a)} groups changed, H {h:.9f} mm, per-road |ΔE| {e:.8f}, "
         f"nose roads {'identical' if job=='p5' else 'absent'} ({resequenced} groups reordered); "
         f"wing +.10 X H {control['hausdorff']:.8f}, +.01 E")
    return changed


def qualify(kit,gear,prior,gate):
    original=prior/"pack1/Boeing747.gcode.3mf"
    assert digest(original.read_bytes())=="e30eed55959d10e1b1179d8e6b7a350e0f94dfd0154e5927b4b027f2ac61c592"
    freeze(prior/"installed2/stl",kit/"stl","Gear_R_Body_2_Porcelain.stl","installed",gate)
    deltas={}
    for plate,job in ((5,"p5"),(6,"pjt")):
        old,new=prior/job,gear/job
        _,r=P.read(old)
        m,s=P.read(new)
        with zipfile.ZipFile(original) as archive,zipfile.ZipFile(old/"upright.gcode.3mf") as source:
            assert archive.read(f"Metadata/plate_{plate}.gcode")==source.read("Metadata/plate_1.gcode")
        freeze(old,new,"body_3_truck.stl",job+" mesh",gate)
        silhouette(old,new,m["objects"]["body_3"]["offset"],job,gate)
        deltas[job]=drift(r,s,job,gate)
    (kit/"drift.json").write_text(json.dumps(deltas,indent=2))
