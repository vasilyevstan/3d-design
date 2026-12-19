"""Repackage the *installed* R96 W upper linkage before cutting any bay.

python -B w98_hidden_frame.py R96_FIVE P1_NATIVE_DIR W_ISSUE5 OUT
No subtraction from the airframe. No slicer. Repositioning the four-bar
by one translation preserves every relative journal and its output stroke;
it does NOT, by itself, ground the mount or attach the stationary-location
output tongue. Explicitly check the unchanged hardware and both hands.
"""
import copy
import itertools
import shutil
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from shapely.geometry import Polygon

from gear_registered_five import I,NAMES,AIR_SCENE,Store,check,put,read,sha
from n66_registered_drawer import allof,box,bounds,geom,glass,hit,hull,load,mv,tf,topo,volume
from option_a_pair import frame
from receiver_archive import write_mesh
from stand_lift import T,load as stl

NAMES3=("drive","slave","wrist-link")
SAP="b3114abfbe36bda86aee7d69171c9fe5b2b87b361c7b2114dbc98b26eec02e96"
LAY="c4d4f5f7fc7d4b60ff56b6048ae534ab19a1cea56b9c6a2422779d6521ea77e1"
INDEX="f9e2c237e70345036a7e8a99da805a6a9cbe82136256557330736680caca1f00"


def points(m):return np.asarray(m.to_mesh64().vert_properties)[:,:3]
def at(P,M):return P@M[:3,:3].T+M[:3,3]
def ref(p):return [str(p),sha(p)]


def native(src):
    p=check(src/"layout.json",LAY);a=read(p)["groups"];parts={};ledger={}
    region=box([103,0,20],[96,98,57])
    for k,g in a.items():
        inv=np.linalg.inv(T(Rotation.from_euler("xyz",g["rotation"],degrees=True).as_matrix(),g["offset"]))
        for sl,h in g["sha256"].items():
            path=check(src/(k+"-"+sl+".stl"),h);m=tf(stl(path),inv);n=k+"/"+sl;ledger[n]=ref(path)
            if hit(region,m)>1e-8:parts[n]=glass(m^region)
    if len(ledger)!=27 or not all(k+"/3" in parts for k in ("Wing-L","Wing-R","Forward-spar","Aft-spar")):
        raise ValueError(("not the full current colour/wing/spar reference",list(parts),len(ledger)))
    return glass(allof(parts.values())),ledger


class Bench:
    def __init__(self,mix,issue):
        self.mix=mix;self.article=a=read(check(mix/"article.json",SAP));self.U={};self.homes={};self.graph={}
        f=check(*a["variant_sources"]["pilot"]);self.pilot=p=read(f);self.P=f.parent
        self.fp=check(*p["parent_raised_pilot"]);pr=read(self.fp);self.C=pr
        ir=read(issue/"issue.json");ind=check(*ir["registration"])
        if sha(ind)!=INDEX:raise ValueError("unrecognised W trunnions")
        self.routes=read(ind)["groups"];self.issue=issue
        self.controls={};self.forms={};self.sockets={};self.tongue={};self.routed={}
        for h in "LR":
            hand="W"+h;path=check(*ir["forms"][h]);self.forms[h]=read(path)
            M=np.diag([1.,1 if h=="R" else -1,1.,1.]);self.graph[h]=M
            ri=self.routes[hand]
            forms=self.forms[h]["assets"]
            self.sockets[h]=tf(load(forms["drive-socket"]),M);self.tongue[h]=tf(load(forms["drive-head"]),M)
            for n in NAMES3+("fixed-mount","fork-table","fork-air"):
                name=hand+"-"+n+"-routed-FS";loc,hs=p["assets"][name];self.homes[h,n]=load([self.P/loc,hs])
            # Test the manufacturing-chart handedness of the preserved,
            # physically mating head and gallery; never accept an empty datum.
            self.routed[h]=dict(socket_in_wrist=hit(self.sockets[h],self.homes[h,"wrist-link"]),
                head_in_fork=hit(self.tongue[h],self.homes[h,"fork-table"]))
            # Some source bundles already store signed FS (not the +|WS|
            # manufacturing chart). Resolve by ACTUAL material membership.
            if min(self.routed[h].values())<.2:
                self.sockets[h]=load(forms["drive-socket"]);self.tongue[h]=load(forms["drive-head"])
                self.routed[h]=dict(socket_in_wrist=hit(self.sockets[h],self.homes[h,"wrist-link"]),
                    head_in_fork=hit(self.tongue[h],self.homes[h,"fork-table"]))
            if min(self.routed[h].values())<.2:raise ValueError(("missing real output joint datum",h,self.routed[h]))
            e=0.
            rig=read(check(*pr["W"][h]["inputs"]["rig"]))
            for i,z in enumerate(rig["states"]):
                for n in NAMES3:
                    A=frame(ri,z["c"],n);B=np.array(z["mats"][n]);err=np.linalg.norm(at(points(self.homes[h,n]),A)-at(points(self.homes[h,n]),B),axis=1).max()
                    e=max(e,err)
                self.U[h,i]=z
            # Independent registration of each actual R96 article (both
            # endpoints, middle, real airborne stock), not historic fits.
            near=0.
            for sc,i in zip(NAMES+[AIR_SCENE],(49,49,24,0,0,0)):
                for n in NAMES3:
                    q=next(r for r in a["scenes"][sc] if r["owner"]==hand+"-"+n)
                    v=at(self.vertex(q["mesh"]),np.array(q["T"]));P=at(points(self.homes[h,n]),frame(ri,self.U[h,i]["c"],n))
                    near=max(near,max(cKDTree(v).query(P)[0]),max(cKDTree(P).query(v)[0]))
            if max(e,near)>5e-5:raise ValueError(("wrong upper linkage law or geometry",h,e,near))
            self.controls[h]=dict(all_50_analytic_mm=e,six_R96_poses_mm=near)

    @lru_cache(None)
    def vertex(self,k):
        p,h=self.article["meshes"][k]
        with np.load(check(self.mix/p,h),allow_pickle=False) as g:return g["v"]

    def posed(self,h,n,c):return tf(self.homes[h,n],frame(self.routes["W"+h],float(c),n))


class Field:
    """Approximate search only. Never substitute this grid for a CAD gate."""
    def __init__(self,native):
        self.o=np.array([57.,-34.,0.]);self.step=.28
        ax=[np.arange(l,r,self.step) for l,r in zip(self.o,(138,34,34))]
        x,y=np.meshgrid(ax[0],ax[1],indexing="ij")
        a=np.zeros((len(ax[0]),len(ax[1]),len(ax[2])),bool)
        for k,z in enumerate(ax[2]):
            for loop in native.slice(float(z)).to_polygons():
                if len(loop)<3:continue
                p=Polygon(loop);l,b,r,t=p.bounds
                xi=np.flatnonzero((ax[0]>=l)&(ax[0]<=r));yi=np.flatnonzero((ax[1]>=b)&(ax[1]<=t))
                if len(xi) and len(yi):
                    u=np.ix_(xi,yi);a[:,:,k][u]^=shapely.contains_xy(p,x[u],y[u])
        self.d=np.asarray((ndi.distance_transform_edt(a)-ndi.distance_transform_edt(~a))*self.step,dtype="f")
    def __call__(self,p):
        shape=p.shape[:-1];cc=(p.reshape(-1,3)-self.o).T/self.step
        return ndi.map_coordinates(self.d,cc,order=1,mode="constant",cval=-9.,prefilter=False).reshape(shape)


def gridrank(b,nat,h,field):
    # Rank translations of ALL upper owners together. B1/B2 thus move by
    # the same vector; never rank three unrelated "best" floating links.
    # Include any unchanged output socket as a mandatory independent gate.
    A=[];rng=np.random.default_rng(98)
    dirs=rng.normal(size=(42,3))
    for n in NAMES3:
        v=points(b.homes[h,n])
        # All witnesses are real material. Thin extremal arms are not lost
        # in a random sample. Do NOT take a convex hull for final validation.
        ids=np.unique(np.r_[np.argmax(v@dirs.T,axis=0),rng.choice(len(v),min(36,len(v)),False)])
        P=v[ids]
        for c in np.linspace(0,1,13):A.extend(at(P,frame(b.routes["W"+h],c,n)))
    A=np.asarray(A);_,ii=np.unique(np.rint(A/.65).astype(int),axis=0,return_index=True);A=A[ii]
    sign=b.graph[h][1,1]
    def score(V):
        rows=[]
        for q in np.array_split(V,max(1,len(V)//80)):
            depth=field(q[:,None,:]+A);outside=depth.min(1);weak=np.maximum(0,.71-depth)
            # Grade W/W or host collisions separately. Do not rank down
            # an external intrusion merely because the translation is short.
            rank=100*np.maximum(0,.71-outside)+12*weak.mean(1)+np.linalg.norm(q,axis=1)
            rows.extend(zip(rank.tolist(),outside.tolist(),q.tolist()))
        return sorted(rows,key=lambda a:a[0])
    V=np.array(list(itertools.product(np.arange(-10.,16.1,2.),-sign*np.arange(-1.,10.1,1.),
                                     np.arange(-7.,6.1,1.))))
    coarse=score(V);fine0=[np.asarray(z[2]) for z in coarse[:12]]
    V=np.unique(np.round([p+t for p in fine0 for t in itertools.product((-.65,0.,.65),repeat=3)],5),axis=0)
    results=score(V)+coarse;results.sort(key=lambda a:a[0]);out=[];seen=set()
    for rank,outside,q in results:
        key=tuple(np.rint(np.asarray(q)/.60).astype(int))
        if key in seen:continue
        seen.add(key);out.append((rank,outside,q))
        if len(out)==22:break
    print("W"+h,"installed upper frame search",len(A),"real probes; best",out[:4],flush=True)
    return out


def proof(b,h,delta,N,callback=None):
    # Ground/flight/door snapshots alone can miss an exterior cut. At
    # mid-command, min solid distance to the true native complement minus
    # maximum lever arc excursion bounds *every* c in that interval.
    # For the translating wrist the W B1 point follows that same arc.
    route=b.routes["W"+h];outside=box([104.,0,20.],[94,87,56])-N
    results={}
    nmin=.15000
    for n in NAMES3:
        v=points(b.homes[h,n]);p=np.array(route["A2" if n=="slave" else "A1"]);axis=np.array(route["axis"]);axis/=np.linalg.norm(axis)
        rad=np.linalg.norm(np.cross((v if n!="wrist-link" else np.array([route["B1"]]))-p,axis),axis=1).max()
        speed=rad*np.deg2rad(abs(route["angle"]));cells=[];bad=[]
        def part(c):return b.posed(h,n,c).translate(delta)
        def cell(l,r,k):
            c=(l+r)/2;q=part(c);s=q.min_gap(outside,1.75);lb=max(0.,s-speed*(r-l)/2-.00006)
            if lb>=nmin or k==9 or s<nmin:
                cells.append([l,r,s,lb])
                if s<nmin:
                    x=volume(q-N);bad.append([c,s,x])
                return
            cell(l,c,k+1);cell(c,r,k+1)
        for l,r in zip(np.arange(16)/16,np.arange(1,17)/16):cell(l,r,0)
        ends={str(c):[volume((q:=part(c))-N),q.min_gap(outside,2.)] for c in (0.,1.)}
        low=min(r[3] for r in cells)
        results[n]=dict(cells=cells,n=len(cells),gap_lower_mm=low,max_speed_mm_per_crank=speed,
                        stationary_end_outside_mm3_gap=ends,failed_midpoints=bad,
                        buried=low>=nmin and max(r[0] for r in ends.values())<=1.e-7)
        if callback:callback(n,results[n])
    return results


def main(mix,air,issue,out):
    out.mkdir(exist_ok=False,parents=True);(out/"mesh").mkdir()
    b=Bench(mix,issue);N,parts=native(air)
    wrong={}
    for h in "LR":
        wrong[h]={n:[volume(b.posed(h,n,float(c))-N) for c in (0,1)] for n in NAMES3}
        if wrong[h]["slave"][0]<40 or wrong[h]["wrist-link"][0]<13 or wrong[h]["drive"][1]<.002:
            raise ValueError(("R96 restored exterior control did not fail",h,wrong[h]))
    print("NEGATIVE CONTROL OK installed R96 upper linkage outside complete native in DOWN/FLIGHT",wrong,flush=True)
    f=Field(N);seeds={h:gridrank(b,N,h,f) for h in "LR"}
    prot={};chosen={};beg={}
    for h in "LR":
        # Gate actual registered solids, not just favourable grid points.
        q=np.array(seeds[h][0][2]);chosen[h]=q;prot[h]=proof(b,h,q,N)
        beg[h]={n:(z["gap_lower_mm"],len(z["failed_midpoints"]),z["stationary_end_outside_mm3_gap"])
                for n,z in prot[h].items()}
        print("W"+h,"offset in FS",q,"continuous actual OML",beg[h],flush=True)
    # Independently selectable gears: also measure opposing owners, not
    # only synchronous snapshots. A common-translation OML success cannot
    # authorise moving through the other gear.
    transforms={};assets={}
    for h in "LR":
        for n in NAMES3:
            tag="W"+h+"-"+n;assets[tag]=write_mesh(out,tag,b.homes[h,n].translate(chosen[h]))
            # Conjugation keeps the *relative* orbit across both new axes.
            transforms[tag]=[mv(chosen[h])@np.array(b.U[h,i]["mats"][n])@mv(-chosen[h]) for i in range(50)]
    pairs=[];bothers={};socket={};mount={}
    for h in "LR":
        # Exact separation of the two REAL materials, before any possible
        # fork web. This is a joint check, not a witness at a pivot point.
        sc=b.sockets[h];hd=b.tongue[h];fork=b.homes[h,"fork-table"];dst=b.homes[h,"wrist-link"].translate(chosen[h])
        socket[h]=dict(down_socket_vs_correct_wrist=hit(sc,b.homes[h,"wrist-link"]),
            down_socket_vs_new_wrist=hit(sc,dst),head_to_shifted_socket_mm=hd.min_gap(sc.translate(chosen[h]),20.),
            old_head_to_original_socket_mm=hd.min_gap(sc,20.),old_socket_outside_down_mm3=volume(sc-N),
            nominal_output_bridge_span_mm=float(np.linalg.norm(chosen[h])))
        mount[h]={n:[hit(b.posed(h,n,c).translate(chosen[h]),b.homes[h,"fixed-mount"]) for c in (0.,.5,1.)] for n in NAMES3}
        bothers[h]={}
        for scn,rows in b.article["scenes"].items():
            ix=dict(zip(NAMES+[AIR_SCENE],(49,49,24,0,0,0)))[scn];c=b.U[h,ix]["c"]
            parts0={n:b.posed(h,n,c).translate(chosen[h]) for n in NAMES3}
            groups={}
            for row in rows:
                n=row["owner"]
                if n.startswith(("BL-","BR-")) or n.startswith("W") and (n[3:] in ("fork","crosskey","jaw0","jaw1")) or n.startswith("Stand"):
                    p,hs=b.article["meshes"][row["mesh"]];m=tf(load([mix/p,hs]),np.array(row["T"]))
                    p0={n0:hit(t,m) for n0,t in parts0.items()};groups[n]=p0
            bothers[h][scn]=groups
    for cl,cr in itertools.product((0.,.25,.5,.75,1.),repeat=2):
        for nl,nr in itertools.product(NAMES3,repeat=2):
            l=b.posed("L",nl,cl).translate(chosen["L"]);r=b.posed("R",nr,cr).translate(chosen["R"])
            x=hit(l,r)
            if x>1e-7:pairs.append([cl,cr,nl,nr,x])
    out5=out/"five";S=Store(out5);S.scenes=copy.deepcopy(b.article["scenes"])
    for scn,rows in S.scenes.items():
        ix=dict(zip(NAMES+[AIR_SCENE],(49,49,24,0,0,0)))[scn]
        for q in rows:
            n=q["owner"];k=q["mesh"]
            if n in assets:
                nk=n+"-upper-frame";path,hm=assets[n];src=out/path
                q.update(mesh=nk,T=np.array(transforms[n][ix]).tolist())
            else:
                nk=k;path,hm=b.article["meshes"][k];src=mix/path
            if nk not in S.assets:
                dst=out5/"meshes"/(nk+".npz");shutil.copyfile(check(src,hm),dst);check(dst,hm)
                S.assets[nk]=[str(dst.relative_to(out5)),hm]
    put(out5/"article.json",dict(meshes=S.assets,scenes=S.scenes,joins=b.article["joins"],sources=b.article["sources"],
        variant_sources=b.article["variant_sources"],parent=ref(mix/"article.json"),
        scope="PLACEMENT TRIAL ONLY: physically ungrounded relocated upper W. No stock/OML or bay cut. "
              "Unchanged output and mount do not follow the shifted joints. No movement, load or print credit."))
    put(out/"fit.json",dict(parent=ref(mix/"article.json"),native=parts,registration=b.controls,predecessor_actual_mm3=wrong,
        candidates=seeds,chosen_fs=chosen,upper_OML=prot,original_head_and_socket=b.routed,
        unremapped_output=socket,unremapped_fixed_mount_hits=mount,installed_neighbours=bothers,
        opposing_hands_attained_hits=pairs,assets=assets,home_mats_FS=transforms,scenes=ref(out5/"article.json"),
        engineering_status="HOLD. No host subtraction until actual upper linkage, physical output, rooted returns and "
        "both hands are packaged. A translated linkage alone is not a functional option."))
    print("Independent W intersections",sorted(pairs,key=lambda q:-q[-1])[:3],"output mismatch",socket,flush=True)


if __name__=="__main__":main(*(Path(x).resolve() for x in sys.argv[1:]))
