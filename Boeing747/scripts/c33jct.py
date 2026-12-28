"""AM4: independent live F1d qualification. Arguments: BUILD OUT."""
from pathlib import Path
import ctypes as ct
import hashlib,json,shutil,subprocess,sys
import numpy as np
import trimesh
from c32b import check,lines
from c32fair import rings
from c33root import S
from c32base import BASE

def digest(data):
    return hashlib.sha256(data).hexdigest()

def load(p):
    return json.loads(p.read_text())

def freeze(orig,dest,build):
    baseline=BASE
    native=load(orig/"native-shas.json")
    ins=load(orig/"installed/identity.json")["native"]
    full=load(baseline/"data/sha256.json")["installed"]
    ins.update({k:v for k,v in full.items() if k.startswith("mod/")})
    def inventory(d,mutation=None):
        result={}
        for p in sorted((d/"stl").rglob("*.stl")):
            k=p.relative_to(d/"stl").as_posix()
            data=p.read_bytes()
            if k==mutation: data=data[:-1]+bytes([data[-1]^1])
            result[k]=digest(data)
        return result
    for group,expected in (("native",native),("installed",ins)):
        src=orig/group
        dst=dest/group
        assert inventory(src)==expected
        shutil.copytree(src/"stl",dst/"stl")
        for name in ("geometry.json","fairing.json","skin.json","reuse.json"):
            if (src/name).exists(): shutil.copyfile(src/name,dst/name)
        check("G-F1D-SHA "+group,inventory(dst)==expected,inventory(dst,sorted(expected)[0])==expected,
              f"{len(expected)} SHA-256; one byte flipped on {sorted(expected)[0]}")
    f=dest/"native/fairing.json"
    prior=build/"c33-f1c/native/fairing.json"
    r=np.array(load(f))*S
    fault=r.copy()
    fault[13,47,2]-=.01
    def err(q): return np.max(abs(q-rings()))
    check("G-FAIR-IDENT",err(r)<=1.e-9 and f.read_bytes()==prior.read_bytes(),err(fault)<=1.e-9,
          f"73×48 Δ {err(r):.4g}, F1c SHA {digest(f.read_bytes())}; side −.01 Δ {err(fault):.6f}")
    carried=[l for p in [orig/"native/root-gates.txt",*sorted((orig/"installed").glob("*.txt"))]
             for l in p.read_text().splitlines() if l.startswith("GATE ") and "PASS / NEGATIVE CONTROL OK" in l]
    assert len(carried)==98
    (dest/"carry.txt").write_text("\n".join(carried)+"\n")
    (dest/"frozen.json").write_text(json.dumps(dict(native=native,installed=ins),indent=1))
    assert all("PASS / NEGATIVE CONTROL OK" in l for l in lines)
    return baseline

def raster(scan,d,hand):
    stl=d/"stl"
    parts=sorted([*stl.glob("Fuselage_Fore_*.stl"),*stl.glob("Wing_*_1_*.stl")])
    assert len(parts)==26
    tri=[trimesh.load(p).triangles*[1.,hand,1.] for p in parts]
    ids=np.repeat(np.arange(len(parts),dtype=np.int32),[len(t) for t in tri])
    t=np.ascontiguousarray(np.concatenate(tri),dtype=np.float64)
    z=np.full((2201,721),np.nan)
    g,h=np.zeros_like(z),np.zeros_like(z)
    scan(t,ids,len(t),z,g,h)
    return z,g,h

def bend(z,axis):
    angle=np.rad2deg(np.arctan(20*np.diff(z if not axis else z.T,axis=0)))
    return angle[:-8]-angle[8:]

def measures(z):
    regions=[]
    for x0,x1,y0,y1 in [(136,146,14,22),(146,152,18,24),(152,176,20,30)]:
        sub=z[(x0-136)*20:(x1-136)*20+1,(y0-14)*20:(y1-14)*20+1]
        regions.append([np.nanmax(bend(sub,i)) for i in (0,1)])
    return np.array(regions),sum(np.count_nonzero(bend(z,i)>20) for i in (0,1))

def compare(old,live):
    def step(z,i): return abs(np.diff(z,axis=i))
    ledge=max(np.nanmax(np.where(step(live,i)>step(old,i)+.005,step(live,i),0.)) for i in (0,1))
    moved=abs(live-old)>.005
    ex=np.array([np.nanmax(np.where((moved if not i else moved.T)[:-9],
                                    abs(bend(live,i))-abs(bend(old,i)),0.)) for i in (0,1)])
    return ledge,ex

def run(build,out):
    orig=build/"c33-f1d"
    base=freeze(orig,out,build)
    lib=out/"rays.dylib"
    subprocess.run(["clang++","-O3","-std=c++17","-shared","-fPIC",Path(__file__).with_name("c33rays.cpp"),"-o",lib],check=True)
    scan=ct.CDLL(str(lib)).scan
    dbl=np.ctypeslib.ndpointer(dtype=np.float64,flags="C_CONTIGUOUS")
    scan.argtypes=[dbl,np.ctypeslib.ndpointer(dtype=np.int32),ct.c_int,dbl,dbl,dbl]
    scan.restype=None
    for hand in (1,-1):
        def field(d):
            return [a[200:1001,280:601].copy() for a in raster(scan,d,hand)]
        ref,air0,wet0=field(base)
        live,air,wet=field(out/"installed")
        b=field(build/"c33-f1b/installed")[0]
        c=field(build/"c33-f1c/installed")[0]
        assert not np.any(np.isfinite(ref)&~np.isfinite(live))
        lip=live.copy()
        patch=lip[280:481,150:171]
        patch[:]=np.nanmin(patch)-.10
        gap=lambda g: np.max(np.where(air0>.005,0.,g))
        bad=air.copy()
        bad[280,150]=.10
        check(f"G-JCT (i) {hand}",gap(air)<=.005,gap(bad)<=.005,
              f"new air {gap(air):.6f} mm; injected gap {gap(bad):.6f}; (v) pocket excess {np.max(wet-wet0):.6f} report only")
        step,ex=compare(ref,live)
        step0=compare(ref,lip)[0]
        check(f"G-JCT (ii) {hand}",step<=.05,step0<=.05,f"new step {step:.6f}/.05; flange {step0:.6f}")
        (limit,n0),(v,n),(vc,nc),(vl,nl)=map(measures,(ref,live,c,lip))
        check(f"G-JCT (iii) {hand}",np.all(v<=limit) and n<=n0,
              np.any(vc[1:,1]<=limit[1:,1]) or vl[1,1]<=limit[1,1],
              f"C32 {limit.round(3).tolist()} → F1d {v.round(3).tolist()}; >20° {n0}→{n}; "
              f"F1c Y {vc[1:,1].round(3)}, flange {vl[1,1]:.3f}")
        bx=compare(ref,b)[1]
        check(f"G-JCT (iv) {hand}",max(ex)<=35.,max(bx)<=35.,
              f"changed-cell bend excess ° {ex.round(4)}, F1b {bx.round(4)}")
        np.savez_compressed(out/f"junction{hand}.npz",live=live,ref=ref,gap=air,pocket=wet,prior=wet0)
    (out/"junction.txt").write_text("\n".join(lines)+"\n")
    assert all("PASS / NEGATIVE CONTROL OK" in l for l in lines)

if __name__=="__main__":
    run(*[Path(a).resolve() for a in sys.argv[1:]])
