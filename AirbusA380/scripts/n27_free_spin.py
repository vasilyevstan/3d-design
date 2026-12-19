"""§18.13k: wheel, carrier-input and mesh receipts. Lengths in FS mm.
Run: python n27_free_spin.py SOURCE18 INSTALLED2 FRESH_OUT
"""
import sys,math
from pathlib import Path
import numpy as np
from scipy.sparse import csr_matrix
from scipy.optimize._highspy import _core as highs
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from n27_rotor_installed import source_mesh,tf,read,sha,put,bounds,common,rot,d,archive,vol,vv,block


def bank(Q,A,W,keep):
    """Five/six rows, finite-area cells, 10 MPa; no fictitious support."""
    E=Q[keep]; sp=csr_matrix(E); k=len(keep)
    if not len(A):return abs(W[:,keep]).max(axis=1)<1e-10
    lp=highs._Highs();lp.setOptionValue("output_flag",False);lp.setOptionValue("threads",1)
    lp.setOptionValue("primal_feasibility_tolerance",1e-8)
    lp.addVars(len(A),np.zeros(len(A)),10*A)
    lp.addRows(k,np.zeros(k),np.zeros(k),sp.nnz,sp.indptr,sp.indices,sp.data)
    ok=[]
    for w in W[:,keep]:
        if abs(w).max()<1e-11:ok.append(True);continue
        for i,v in enumerate(w):lp.changeRowBounds(i,v,v)
        lp.run();s=lp.getModelStatus()
        if s==highs.HighsModelStatus.kInfeasible:ok.append(False);continue
        assert s==highs.HighsModelStatus.kOptimal,s
        f=np.asarray(lp.getSolution().col_value)
        assert abs(E@f-w).max()<3e-7 and max(f-10*A)<2e-7 and min(f)>-2e-7
        ok.append(True)
    return np.array(ok)


def planes(m,j,side,precision=5):
    mesh=m.to_mesh64();tri=(vv(m)-j)[mesh.tri_verts]
    V=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);sz=np.linalg.norm(V,axis=1)
    dic={}
    for t,v,s in zip(tri,V,sz):
        if s<1e-10:continue
        n=v*(side/s);k=t[0]@n
        key=tuple(np.round(np.r_[n,k],precision))
        dic.setdefault(key,[]).append(t)
    return dic


def contacts(w,c,j,with_centres=False,precision=5):
    a,b=planes(w,j,1,precision),planes(c,j,-1,precision);cells=[];patch=[];centres=[]
    for key in sorted(a.keys()&b.keys()):
        n=np.array(key[:3]);n/=np.linalg.norm(n);k=key[3]
        u=np.cross(np.eye(3)[np.argmin(abs(n))],n);u/=np.linalg.norm(u);v=np.cross(n,u)
        def surface(tr):
            return unary_union([Polygon(np.c_[t@u,t@v]) for t in tr if max(abs(t@n-k))<10.**(-precision)])
        p=surface(a[key])&surface(b[key])
        if p.area<=1e-8:continue
        patch.append([*key,p.area])
        x,y,X,Y=p.bounds
        for i in range(8):
            for h in range(8):
                q=p&box(x+(X-x)*i/8,y+(Y-y)*h/8,x+(X-x)*(i+1)/8,y+(Y-y)*(h+1)/8)
                if q.area<1e-9:continue
                pt=k*n+u*q.centroid.x+v*q.centroid.y
                cells.append((np.r_[n,np.cross(pt,n)],q.area))
                if with_centres:centres.append(pt)
    result=(np.array([q for q,a in cells]).reshape(-1,6).T,np.array([a for q,a in cells]),patch)
    return (*result,np.asarray(centres).reshape(-1,3)) if with_centres else result


def run(src,support,out):
    out.mkdir(exist_ok=False,parents=True)
    t=read(src/"result.json");s=read(support/"receipt.json");j=np.array(s["rotor_axle_FS"])
    w,c=(source_mesh(*t["assets"][k]) for k in ("rotor","core"))
    assert sha(s["fields"][0])==s["fields"][1]
    with np.load(s["fields"][0]) as z: W=z["wrench_about_axle_FS"];ix=z["case_vertex"]
    raw=s["F7_source"];assert sha(raw["path"])==raw["sha256"]
    with np.load(raw["path"]) as z:
        assert np.array_equal(ix,z["case_mode_vertex"][:,2]) and np.array_equal(W[:,:3],z["world_F_M"][:,:3])
    assert len(ix)==3978326
    five=[0,1,2,3,5];Q,A,patch=contacts(w,c,j)
    passed=bank(Q,A,W,five)
    zeroX=(abs(W[:,2])<1e-10)&(abs(W[:,0])>.16)&(abs(W[:,1])<1e-10)
    spin=bank(Q,A,W[zeroX],list(range(6)))
    counts=np.bincount(ix,minlength=len(W));assert counts[zeroX].sum()==34628 and not spin.any()
    bore=.95;radial=np.linalg.norm(W[:,[0,2]],axis=1);torque=.35*bore*radial
    transmitted=np.repeat(W[:,None,:],2,axis=1);transmitted[:,:,4]=torque[:,None]*[-1,1]
    def equal_fx(data):return np.array_equal(data[:,:,0],np.repeat(W[:,:1],2,axis=1))
    assert equal_fx(transmitted)
    bad=transmitted.copy();bad[:,:,0]=0.;assert not equal_fx(bad)
    def cylinder(r,lo,hi):return d.md.Manifold.cylinder(hi-lo,r,r,192).rotate([90,0,0]).translate(j+[0,hi,0])
    rows=[];gauge=cylinder((bore+.15)/math.cos(math.pi/192),-.30-.15,.30+.15)
    for deg in range(360):
        m=tf(w,rot(j,[0,1,0],deg))
        rows.append((deg,common(m,c),m.min_gap(c,1.),-bounds(m)[0,2]))
    rows=np.array(rows)
    fp=out/"signed.npz";np.savez_compressed(fp,pass5=passed,carrier_axle=transmitted,W=W,case_vertex=ix,Q=Q,A=A,roll=rows)
    status=dict(occurrences=len(ix),pass5=int(passed[ix].sum()),zero_force_only=int(counts[abs(W).max(axis=1)<1e-10].sum()),
        contacts=patch,zeroX_six_infeasible=int(counts[zeroX][~spin].sum()),zeroX_five_pass=int(counts[zeroX][passed[zeroX]].sum()),
        friction_arm=.35*bore,skid_arm=.30*j[2],friction_cap_Nmm=float(max(torque)),carrier_Fx_max=float(max(abs(W[:,0]))),
        carrier_dropped_Fx_audit="rejected",raw_spin_X=max(rows[:,1]),min_running_gap=min(rows[:,2]),
        central_padded_gauge_X=common(gauge,c),tread_rise_spread=np.ptp(rows[:,3]),assets=t["assets"],source=[str(fp),sha(fp)],
        scope="Measured coplanar contact cells at registered pose only. No credit for radial load across a clearance, alternate settled poses or carrier structure.")
    put(out/"result.json",status);print("NOSE18",status,flush=True)


if __name__=="__main__":run(*(Path(x).resolve() for x in sys.argv[1:]))
