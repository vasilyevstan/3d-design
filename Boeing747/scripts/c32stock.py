"""AM17: project only the tongue's first course. No change to the kit STL."""
import json,os,subprocess,sys
from pathlib import Path
import numpy as np
import shapely as sh
import trimesh
import c31p3brim as B
import c30slice_lib as L
from c32wing import BASE


def stock(w,v,f,top):
    d=json.loads((BASE/"data/slice_c31.json").read_text())["layout"][w]
    raw=(v-d["offset"])@d["rot"]
    key=np.abs(raw[f,1]).mean(1)<65.999
    m=trimesh.Trimesh(v,f,process=False)
    down=m.triangles[key&(m.face_normals[:,2]<-.9)]
    assert len(down)==2
    # First tongue course is at .92, sampled at midcourse .80.
    polys=[]
    for tri in down:
        q=[]
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            if a[2]<=.8: q.append(a[:2])
            if min(a[2],b[2])<.8<max(a[2],b[2]):
                q.append((a+(b-a)*(.8-a[2])/(b[2]-a[2]))[:2])
        polys.append(sh.Polygon(q))
    base=sh.union_all(polys,grid_size=1e-7).convex_hull
    bar=base.buffer(-.20,join_style="mitre")
    assert bar.geom_type=="Polygon"
    body=sh.multipoints(v[np.abs(raw[:,1])>=65.999,:2]).convex_hull
    clearance=bar.distance(body)
    print("AM17",w,bar.wkt,"area",bar.area,"clearance vs panel convex hull",clearance,flush=True)
    assert clearance>=.35
    a,b=B._prism(bar,0.,top)
    return a,b,dict(base=base.wkt,bar=bar.wkt,clearance=clearance,top=top,low=down[:,:,2].min(),high=down[:,:,2].max())


def build(out,source,kit,ref,gear,top,*options):
    out.mkdir(exist_ok=True)  # c31p3brim also creates argv[1] at import
    assert not any(out.iterdir())
    env=dict(os.environ,C31_BASE_GEO=str(kit/"geometry.json"),C31_K="1.25",
             C31B_REF_PACK=str(BASE/"Boeing747.gcode.3mf"))
    subprocess.run([sys.executable,"-B",Path(__file__).with_name("slice_c31.py"),kit,out/"air","--slice=",
                   "--am7=seam",f"--am17={top}",*options,f"--p3={source/'p3.3mf'}",f"--p3place={ref/'placement.json'}",
                   f"--p5={gear/'p5'}",f"--pjt={gear/'pjt'}"],env=env,check=True)
    B.PRJ_BRIM=out/"air/work/named.3mf"
    B._write_dy(out/"p3dy.3mf",2.50,2.50)
    job=out/"air/p3.gcode.3mf"
    L.run(out,"p3",[L.BS,"--slice","3","--export-3mf",str(job),str(out/"p3dy.3mf")])
    print("AM17 P3",L.plate_costs(job)[3])


if __name__=="__main__":
    build(*(Path(a).resolve() for a in sys.argv[1:6]),*sys.argv[6:])
