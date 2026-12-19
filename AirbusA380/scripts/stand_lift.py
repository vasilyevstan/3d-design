"""Actual issued solids: stand display silhouette upper bound and straight removal.
Display x points aft. Overlap of projections is deliberately an upper bound:
some of the stand is behind the airframe. No B1 clearance is inferred.
"""
import sys,math,json,hashlib
from pathlib import Path
import numpy as np
import manifold3d as md
import trimesh
from scipy.spatial.transform import Rotation
from stand_seated import T,jd,native

def load(p):
    a=trimesh.load(p)
    m=md.Manifold(md.Mesh64(a.vertices.copy(),a.faces.astype(np.uint64)))
    assert m.status()==md.Error.NoError and m.volume()>0,p
    return m
def audit(run,standroot,out):
    ar=run/"airframe";groups=jd(ar/"layout.json")["groups"];spec=jd(standroot/"installation/stand.json")
    tf=np.array(spec["display_matrix"]);st=load(standroot/"installation/stl/Stand.stl");parts=[];names=[]
    for n,r in groups.items():
        inv=np.linalg.inv(T(Rotation.from_euler("xyz",r["rotation"],degrees=True).as_matrix(),r["offset"]))
        for k,h in r["sha256"].items():
            p=ar/f"{n}-{k}.stl";assert hashlib.sha256(p.read_bytes()).hexdigest()==h
            parts.append(load(p).transform((tf@inv)[:3]));names.append(f"{n}/{k}")
    def proj(s):return s.rotate((0,90,0)).project()
    air=md.CrossSection.batch_boolean([proj(m) for m in parts],md.OpType.Add)
    su=proj(st)
    fraction=(air^su).area()/air.area()
    # For -Z extraction, the hull of two endpoint *stand pieces* can
    # overfill the curved neck or key chamfer. Swept test here uses planes
    # in the actual solids. Do not equate discrete clear positions to
    # a continuous path certification.
    tests=[]
    for dz in [0,.025,.05,.10,.25,.5,1,2,3,4,5,6,6.5,7,8,10]:
        p=st.translate((0,0,-dz))
        tests.append(dict(down_mm=dz,overlap_mm3=sum(max(0,(p^m).volume()) for m in parts)))
    shifted=st.translate((0,.55,0))
    control=sum(max(0,(shifted^m).volume()) for m in parts);assert control>.01
    seat={}
    for n,m in zip(names,parts):
        hits=[q for q in (st^m).decompose() if q.volume()>1e-8]
        if hits:seat[n]=[dict(volume=q.volume(),xyz=q.bounding_box()) for q in hits]
    r=dict(seat_interferences=seat,projected_airframe_mm2=air.area(),common_projected_mm2=(air^su).area(),occlusion_upper_percent=100*fraction,
        sampled_axial_removal=tests,misaligned_055_mm3=control,
        scope="Entire issued airframe, excluding absent gear. Stand-projection overlap can overestimate head-on occlusion; axial removal sampled only; not a seat load qualification.")
    out.write_text(json.dumps(r,indent=2,default=native)+"\n")
    print("OCCLUSION upper %",100*fraction,"REMOVAL max mm3",max(v["overlap_mm3"] for v in tests),"NEGATIVE CONTROL OK",control)
if __name__=="__main__":audit(*(Path(v) for v in sys.argv[1:]))
