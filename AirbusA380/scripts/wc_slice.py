"""Local only: python -B wc_slice.py FILES/aircraft-run8/WC-fresh W1 C-O2.

Use the ordinary P2S packer in memory. All source meshes, both slice archives
and raw payloads are confined to the new WC directory. No WM2 code is run.
"""
import argparse
import hashlib
import json
import sys
import zipfile
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET
import numpy as np
import trimesh
import coupon_main_pitch
import coupon_slice
from wc_geometry import bedspec


def sha(b):return hashlib.sha256(b).hexdigest()


def save(p,v):
    def scalar(a):
        if isinstance(a,np.generic):return a.item()
        if isinstance(a,np.ndarray):return a.tolist()
        raise TypeError(type(a))
    p.write_text(json.dumps(v,indent=2,default=scalar,allow_nan=False)+"\n")


def read(p):return json.loads(p.read_bytes())


def guard(out):
    if out.parent.name!="aircraft-run8" or not out.name.startswith("WC-"):raise ValueError(out)


def pack_check(out,arc,s):
    from scipy.spatial import cKDTree
    root=ET.fromstring(arc.read("3D/3dmodel.model"));item,=root.findall("{*}build/{*}item")
    group=root.find("{*}resources/{*}object[@id='%s']"%item.get("objectid"))
    opt=ET.fromstring(arc.read("Metadata/model_settings.config"))
    names=[q.find("metadata[@key='source_file']").get("value") for q in opt.findall("./object/part")]
    actual={}
    for fname,c in zip(names,group.findall("{*}components/{*}component"),strict=True):
        p=out/"stl"/fname
        path=next(v.lstrip("/") for k,v in c.attrib.items() if k.endswith("}path"))
        me=ET.fromstring(arc.read(path)).find("{*}resources/{*}object[@id='%s']/{*}mesh"%c.get("objectid"))
        v=np.asarray([[float(e.get(k)) for k in "xyz"] for e in me.findall("{*}vertices/{*}vertex")])
        t=np.asarray([[int(e.get(k)) for k in ("v1","v2","v3")] for e in me.findall("{*}triangles/{*}triangle")])
        for el in (c,item):
            rt=np.fromstring(el.get("transform","1 0 0 0 1 0 0 0 1 0 0 0"),sep=" ")
            v=v@rt[:9].reshape(3,3)+rt[9:]
        # Vertex match, then an exact facet multiset using the matched IDs.
        src=trimesh.load_mesh(p,process=False).triangles
        verts,ids=np.unique(src.reshape(-1,3),axis=0,return_inverse=True)
        dist,vi=cKDTree(verts).query(v)
        def facets(a):
            a=np.sort(a,axis=1);return a[np.lexsort(a.T)]
        assert dist.max()<.001 and len(t)==len(src),fname
        err=float(dist.max())
        if not np.array_equal(facets(vi[t]),facets(ids.reshape(-1,3))):
            # Float serialization can make two almost-coincident source
            # vertices share a nearest neighbour. Match whole triangles,
            # all three vertices, one-to-one (not just centroid proximity).
            from scipy.sparse import csr_matrix
            from scipy.sparse.csgraph import maximum_bipartite_matching
            from itertools import permutations
            got=v[t]; groups=cKDTree(src.mean(axis=1)).query_ball_point(got.mean(axis=1),.001)
            ii=np.repeat(np.arange(len(groups)),list(map(len,groups))); jj=np.concatenate(groups).astype(int)
            error=np.min([np.linalg.norm(got[ii]-src[jj][:,pp,:],axis=2).max(axis=1)
                          for pp in permutations(range(3))],axis=0)
            ok=error<.001; g=csr_matrix((error[ok]+1e-12,(ii[ok],jj[ok])),shape=(len(t),len(t)))
            match=maximum_bipartite_matching(g,perm_type="column")
            assert min(match)>=0 and len(set(match))==len(t),fname
            err=float(np.asarray(g[np.arange(len(t)),match]).max()-1e-12)
        actual[fname]=dict(triangles=len(t),max_vertex_error_mm=err,STL_sha256=sha(p.read_bytes()))
    assert set(actual)=={Path(v).name for v in s["parts"].values()}
    return actual


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("out",type=Path);a.add_argument("unit",choices=("W1","B1"));a.add_argument("pose",choices=("C-O2","C-O1"))
    a.add_argument("--defect",default="nominal",choices=("nominal","closedring","zero","noret","nostops","keyed","thinsection","nopost","cutaxle","flat",
        "corrected","overrotated","corrected-nostops","cheek-inner","eye-boss"))
    a.add_argument("--planar",choices=("broad","lever"))
    a.add_argument("--control",choices=("master","thin","late","late-mate","removed","lane1300","cutloop","thinpin","starved","no-datum","old-lug","thin-cheek","weak-lug","starve-short"),default="master")
    a.add_argument("--lane-fit",choices=("band","narrow","cantilever","ruled","centre67","phase68","phase68-x"),default="band")
    a.add_argument("--fix",choices=("depth","short","plus06","twowall"),help="§18.6 opt-in on lever masters only")
    a.add_argument("--web",action="store_true");o=a.parse_args();d=o.out.resolve();guard(d)
    if d.exists():raise FileExistsError(d)
    b,s=bedspec(o.unit,o.pose,o.defect,o.web,o.planar,o.control,o.lane_fit,o.fix)
    with patch.object(coupon_main_pitch,"specimens",lambda _: [("wc_"+o.unit,"J",b,s)]), \
            patch.object(sys,"argv",["coupon_slice.py",str(d),"J","--fixed-order"]):
        coupon_slice.main()
    spec,=read(d/"manifest.json").values(); rows=[]
    for i in (1,2):
        with zipfile.ZipFile(d/f"slice{i}.3mf") as f:
            raw=f.read("Metadata/plate_1.gcode")
            profile=json.loads(f.read("Metadata/project_settings.config"))
            assert profile["printer_settings_id"]=="Bambu Lab P2S 0.4 nozzle"
            rows.append(dict(raw_sha256=sha(raw),bytes=len(raw),packed=pack_check(d,f,spec),
                header=raw.decode().split("; HEADER_BLOCK_END")[0].splitlines()[:30]))
    sdir=Path(__file__).parent
    sources=[*map(lambda n:sdir/n,("wc_geometry.py","wc_slice.py","coupon_wheels.py","coupon_slice.py")),
             sdir.parent/"data/reference.json",coupon_slice.PATCH]
    if o.planar:sources.append(sdir/"wc_planar.py")
    if o.fix:sources.append(sdir/"wc186_geometry.py")
    rec=dict(G9=rows[0]["raw_sha256"]==rows[1]["raw_sha256"],repeats=rows,
             inputs={str(p):sha(p.read_bytes()) for p in sources},
             profile_hashes={p.name:sha(p.read_bytes()) for p in (d/"machine.json",d/"filament.json",d/"process.json")})
    save(d/"wc_slice.json",rec)
    print("G9",rec["G9"],*(r["raw_sha256"] for r in rows),flush=True)


if __name__=="__main__":main()
