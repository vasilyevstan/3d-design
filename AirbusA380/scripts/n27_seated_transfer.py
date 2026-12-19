"""Transfer the two CROWN36 cocked-contact banks to the installed nose leg.

python -B n27_seated_transfer.py COUPLED INSTALLED_CARTRIDGE FRESH_DIR
Unlike a fixed-cap solve the two caps, key-root and fork have separate free
bodies. Only the positively fitted upper leg is used as the terminal here.
"""
import itertools
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from n27_cartridge_install import checked, registered, registered_install
from n27_crown import hertz
from n27_free_spin import bank, common, contacts, d, put, read, sha, source_mesh, tf, vol, vv


def patches(a,b,C):
    q,area,p,pt=contacts(a,b,C,True)
    keep=np.zeros(len(area),bool)
    for *plane,surface in p:
        n=np.array(plane[:3])
        if surface>=.50:
            keep|=(np.linalg.norm(q[:3].T-n,axis=1)<2e-5)&(abs(pt@n-plane[3])<2e-4)
    return q[:,keep],area[keep]


def installed(g,root,C):
    E=[];A=[];spec=[];owners=["minus","plus","root","fork","keeper"]
    a,b=(read(root/n/"result.json") for n in ("drycap1","drycap2"))
    for i,k in ((0,2),(1,2),(0,3),(0,4),(1,3),(1,4),(3,4)):
        li,ri=owners[i],owners[k];left=g[li]
        if ri=="root":
            left-=source_mesh(*b["assets"][li])-source_mesh(*a["assets"][li])
        if common(left,g[ri])>1.e-7:raise ValueError((li,ri,"unseated interface"))
        q,z=patches(left,g[ri],C)
        eq=np.zeros((24,len(z)));eq[6*i:6*i+6]=q
        if k<4:eq[6*k:6*k+6]=-q
        E.append(eq);A.append(z);spec.append([li,ri,float(z.sum()),len(z)])
    return np.hstack(E),np.concatenate(A),spec


def demands(root):
    s=read(root/"crown36-roll/result.json");base=[str(root/"crown36/result.json"),sha(root/"crown36/result.json")]
    C,L=np.array(s["C"]),np.array(s["L"]);fi=s["F_in_global"];recs=[];poses=[];sources=[]
    recover=read(root/"crown36-reconciled/result.json");alternate=[]
    for group in ("crown36-skewradial","crown36-mixed-full2"):
        path=root/group/"result.json";r=read(path);sources.append([str(path),sha(path)])
        if r["source"]!=base:raise ValueError("crown geometry changed")
        ff,ss=r["field"]
        if sha(ff)!=ss or s["fields"]!=[ff,ss]:raise ValueError("unregistered F7 demands")
        with np.load(ff) as z:W=z["wrench_about_axle_FS"];index=z["case_vertex"]
        recovery=set(recover["recovered_scaled"]) if group.endswith("full2") else set()
        if recovery and (recover["source"]!=sources[-1] or recover["open_rows"]):raise ValueError("unreconciled bank")
        selected=set(r["passing"])|recovery
        others=set(map(int,r["rows"]))-selected
        if group.endswith("full2") and others:raise ValueError("omitted mixed seated source rows")
        alternate.extend(others)
        for i in sorted(selected):
            cand=None
            for row in r["rows"][str(i)]:
                info=row["contacts"];O=np.asarray(row["offset"]);p=row["unknown"]
                v=np.r_[p[2],0,p[3]];R=Rotation.from_rotvec(v).as_matrix()
                if (row["residual"]>=1e-8 or len(row["approach_X"])!=13 or
                      max([*row["X"],*row["approach_X"]])>1e-6):continue
                E=np.array([np.r_[c["inward"],(R.T@np.cross(c["station"]-O,c["inward"]))[[0,2]]] for c in info]).T
                V=np.r_[W[i,:3],(R.T@W[i,3:])[[0,2]]]
                f,_,rk,_=np.linalg.lstsq(E,V,rcond=None)
                if rk!=len(info) or np.max(abs(E@f-V))>1.e-8 or min(f)<-1e-10:continue
                f=np.maximum(0.,f)
                peaks=[hertz(v,c["rho"],c.get("other_radius",1.61)) if v else 0. for c,v in zip(info,f)]
                bend=max(f[k]*(2.37033-abs(info[k]["station"][1]))/(np.pi*1.2**3/32) for k in (0,1))
                if max(peaks)>50. or bend>10.:continue
                # Since E has full column rank, the equality solution is unique.
                # The scaled recovery is allowed only on these registered rows.
                if i not in recovery and not np.allclose(f,row["LP_max"],atol=1.e-7,rtol=0.):continue
                loads=np.zeros((2,6));Tmax=np.zeros(2)
                for k,(c,force) in enumerate(zip(info,f)):
                    normal=np.array(c["inward"]);P=np.array(c["station"]);side=int(P[1]>0.)
                    loads[side]+=np.r_[force*normal,np.cross(P,force*normal)]
                    if k<2:Tmax[side]+=.35*.955*force
                extras=[]
                for ang,spin,which in itertools.product(np.arange(8)*np.pi/4,(-1,1),(0,1)):
                    u=R@np.r_[np.cos(ang),0,np.sin(ang)]*fi/np.cos(np.pi/8)
                    val=loads.copy();val[:,3:]+=(spin*Tmax)[:,None]*R[:,1]
                    val[which]+=np.r_[u,np.cross(O,u)]
                    extras.append(val)
                cand=(i,extras,O,v)
                break
            if cand is None:raise ValueError(("no physically seated unique solution",group,i))
            recs.append((i,cand[1]));poses.append(np.r_[cand[2],cand[3]])
    ids=np.array([i for i,_ in recs])
    if len(set(ids))!=len(ids):raise ValueError("overlapping source subsets")
    # Twenty failed radial trials are not radial seats. Account for each
    # at its actual alternative branch rather than importing a failed trial.
    flat=root/"crown36-flatbank";incl=root/"crown36-axial"
    if sha(flat/"states.npz")!=read(flat/"result.json")["states_digest"] or sha(incl/"states.npz")!=read(incl/"result.json")["states"]:
        raise ValueError("wrong alternative seat register")
    with np.load(flat/"states.npz") as f:st=f["state"]
    with np.load(incl/"states.npz") as f:si=f["metrics"]
    for i in alternate:
        if not (i in ids or st[i,0]==0 or (st[i,0]==1 and max(st[i,1:3])<=10.) or
                (max(si[i,2:4])<=50. and max(si[i,4:])<=10.)):
            raise ValueError(("unaccounted radial trial",i))
    return C,L,ids,np.stack([a for _,a in recs]),np.stack(poses),sources,int(np.isin(index,ids).sum())


def bank_cover(E,A,rows):
    # One side at a time; allocate at most HALF of each contact cell, even
    # on shared interfaces. Superposition then preserves nonnegative forces
    # and the full 10 MPa limit. A failed box is never a failed demand.
    flags=[];result=[];corner=np.array(list(itertools.product((0,1),repeat=6)))
    eqrows=np.arange(24)
    for side in range(2):
        B=rows[:,:,side].reshape(-1,6)
        singles,inv=np.unique(B,axis=0,return_inverse=True)
        bits=np.zeros(len(singles),bool);counts=[0,0]
        def verify(w):
            v=np.zeros((len(w),24));v[:,6*side:6*side+6]=w
            return bank(E,A/2,v,eqrows)
        def tree(ix):
            m=singles[ix];lo=m.min(0);hi=m.max(0)
            if len(ix)>90:
                box=np.unique(np.where(corner,hi,lo),axis=0)
                if verify(box).all():
                    bits[ix]=True;counts[0]+=1;return
                a=int(np.argmax(hi-lo));s=ix[np.argsort(m[:,a])];n=len(s)//2
                tree(s[:n]);tree(s[n:]);return
            bits[ix]=verify(m);counts[1]+=len(m)
        tree(np.arange(len(singles)));flags.append(bits[inv]);result.append(dict(
            distinct=len(singles),box_certificates=counts[0],exact_side_runs=counts[1],
            half_capacity_supported=int(sum(bits[inv]))))
    ok=flags[0]&flags[1];failed=np.flatnonzero(~ok)
    if len(failed):
        pairs=rows.reshape(-1,12)[failed];u,inv=np.unique(pairs,axis=0,return_inverse=True)
        ok[failed]=bank(E,A,np.pad(u,((0,0),(0,12))),eqrows)[inv]
    return ok.reshape(rows.shape[:2]),result,len(failed)


def path_bound(w,ob,C,L,poses,goal=.15):
    """Conservatively cover every line-to-seat trajectory in every cluster.
    In millimetres: Euclidean translation + circumradius × rotation-vector
    displacement bounds surface displacement (the SO(3) exp is 1-Lipschitz).
    This test is for the registered rotor phase, not for untested free spin.
    """
    Rmax=np.linalg.norm(vv(w)-L,axis=1).max();calls=0;bad=[];best=float("inf")
    def search(ii,a,b):
        nonlocal calls,best
        q=poses[ii];mid=(a+b)/2;Q=(q.max(0)+q.min(0))/2;v=mid*Q
        D=np.linalg.norm(Q[:3])+Rmax*np.linalg.norm(Q[3:])
        spread=np.linalg.norm(q[:,:3]-Q[:3],axis=1)+Rmax*np.linalg.norm(q[:,3:]-Q[3:],axis=1)
        rad=(b-a)*D/2+b*spread.max()
        T=np.eye(4);T[:3,:3]=Rotation.from_rotvec(v[3:]).as_matrix();T[:3,3]=C+v[:3]-T[:3,:3]@L
        m=tf(w,T);gap=m.min_gap(ob,rad+goal+.08);calls+=1
        if gap-rad>=goal:
            best=min(best,gap-rad);return
        if len(ii)>1 and b*spread.max()>=(b-a)*D/2:
            s=ii[np.argsort(q[:,np.argmax(np.ptp(q,axis=0)*[1,1,1,Rmax,Rmax,Rmax])])]
            k=len(ii)//2;search(s[:k],a,b);search(s[k:],a,b)
        elif b-a>1/256:
            search(ii,a,mid);search(ii,mid,b)
        else:
            # Report an ACTUAL member rather than a fictitious box centre.
            i=int(ii[0]);Q=mid*poses[i];T[:3,:3]=Rotation.from_rotvec(Q[3:]).as_matrix()
            T[:3,3]=C+Q[:3]-T[:3,:3]@L;live=tf(w,T)
            bad.append(dict(index=i,t=mid,actual_gap=live.min_gap(ob,goal+.05),X_mm3=common(live,ob)))
            raise ArithmeticError
    try:search(np.arange(len(poses)),0.,1.)
    except ArithmeticError:pass
    return dict(pass_bound=not bad,minimum_lower_mm=None if bad else best,calls=calls,first_unclosed=bad)


def run(root,child,out):
    p=child/"result.json";r=read(p);ins=read(child/"installation.json")
    if not ins["passes_tested_strokes"]:raise ValueError("no installed cartridge")
    g={k:source_mesh(*f) for k,f in r["assets"].items()}
    C,L,ids,rows,pose,sources,occ=demands(root)
    E,A,roles=installed(g,root,C)
    ok,cv,n=bank_cover(E,A,rows)
    without=E[18:24].any(0) | E[12:18].any(0)
    # Actually remove all terminal contacts. Internal cap/return columns
    # remain in the LP, rather than deleting the external rotor demand.
    first=0;end=0
    for i,k,area,size in roles:
        if k=="keeper":without[first:first+size]=False
        else:without[first:first+size]=True
        first+=size;end+=int(k=="keeper")*size
    ctl=np.pad(rows[0].reshape(-1,12),((0,0),(0,12)))
    bad=bank(E[:,without],A[without],ctl,np.arange(24))
    if np.any(bad) or end==0:raise ValueError("missing terminal suppression")
    print(f"N installed cocked transfer {ok.sum()}/{ok.size}, {occ} source occurrences;"
          f" NEGATIVE CONTROL OK upper disconnected {bad.sum()}/{len(bad)}",flush=True)
    old={k:source_mesh(*f) for k,f in read(root/"crown36/result.json")["assets"].items()}
    if vol(old["wheel"]-g["wheel"])+vol(g["wheel"]-old["wheel"])>1e-9:raise ValueError("rotor changed")
    # Old cap/root contact faces are valid only if all changed material is
    # outside the admitted paths. The original signed solver checked its own
    # approach against the named bearing; this is its installed delta proof.
    neighbours=registered_install(r)
    ob={"fork":g["fork"],"upper":g["keeper"],"caps/root changed material":
        d.union([v for k in ("plus","minus","root") for q in (g[k]-old[k],old[k]-g[k])
                    for v in d.bits(q)])}
    ob.update({k:v for k,v in neighbours.items() if k not in
               ("fork","keeper","host","rotor0","O1-moving","stand")})
    clearance={}
    for name,obj in ob.items():
        clearance[name]=path_bound(g["wheel"],obj,C,L,pose)
        print("N cocked reach",name,clearance[name],flush=True)
    out.mkdir(exist_ok=False,parents=True)
    put(out/"load.json",dict(source=[str(p),sha(p)],installation=[str(child/"installation.json"),sha(child/"installation.json")],
        basis=sources,source_rows=len(ids),source_occurrences=occ,installed_equations=24,patches=roles,
        half_capacity=cv,joint_fallbacks=n,solved=int(ok.sum()),size=int(ok.size),
        failing_source_ids=ids[~ok.all(1)],missing_upper_witnesses=int(sum(bad)),max_cock_deg=np.rad2deg(np.linalg.norm(pose[:,3:],axis=1)).max(),
        registered_phase_approaches=clearance,scope="Radial-skew and mixed branches only; transfers to real upper leg. "
            "Not the pure-thrust or parallel bank, upper-lock strength, table settling, spin/deposited result, or five-unit pass."))
    return ok.all() and all(v["pass_bound"] for v in clearance.values())


if __name__=="__main__":
    sys.exit(0 if run(*(Path(x).resolve() for x in sys.argv[1:])) else 1)
