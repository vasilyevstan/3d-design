"""R96's physical output joint: prove a true exterior witness and size a
matched relocation, without making a bay cut or moving a wheel station.

python -B w99_output_register.py R96_FIVE NATIVE_AIRFRAME W_ISSUE5 FRESH_OUT
Unbonded proposals are not operating assemblies. All published positives
are intersections with the actual R96 owners, not retired source stock.
"""
import itertools
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation

from w98_hidden_frame import Bench,Field,at,box,bounds,check,frame,glass,hit,hull,load,mv,native,points,put,read,ref,sha,stl,T,tf,topo,volume,write_mesh


def all_sources(air):
    a=read(air/"layout.json");out={}
    for k,g in a["groups"].items():
        inv=np.linalg.inv(T(Rotation.from_euler("xyz",g["rotation"],degrees=True).as_matrix(),g["offset"]))
        for sl,hs in g["sha256"].items():
            path=check(air/(k+"-"+sl+".stl"),hs);out[k+"/"+sl]=tf(stl(path),inv)
    if len(out)!=27:raise ValueError("outside witness did not inspect whole source aircraft")
    return out


def open_probe(actor,N,owners):
    from gear_cg_inventory import properties

    # Positive *volume* in the real retained moving article; a finite swept
    # cube all the way above or below every complete, original airframe
    # owner. Absence from a colour solid or an internal cavity is not sky.
    lost=actor-N
    if volume(lost)<1e-8:return None
    pieces=sorted((q for q in lost.decompose() if volume(q)>1e-8),key=volume,reverse=True)
    zmin=min(bounds(q)[0,2] for q in owners.values())-3.;zmax=max(bounds(q)[1,2] for q in owners.values())+3.
    for q in pieces[:4]:
        g=q.to_mesh64();v=np.asarray(g.vert_properties)[:,:3][g.tri_verts]
        ns=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);sz=np.linalg.norm(ns,axis=1)
        pick=np.argsort(-sz)[:40];c0=properties(q)["centroid_fs_mm"]
        for width in (.16,.08,.04,.016,.006,.002,.0006):
            centres=[c0]+[v[i].mean(0)-ns[i]/sz[i]*width*1.1 for i in pick if sz[i]>1e-12]
            for C in centres:
                w=box(C,[width]*3)
                if volume(w-actor)>width**3*1e-6 or hit(w,N)>width**3*1e-6:continue
                sign=np.sign(C[1]) or 1.
                for dir0 in ([0,0,-1],[0,sign,-1],[0,2*sign,-1],[0,sign,1],[0,0,1],
                             [-1,sign,-1],[1,sign,-1],[-1,sign,1],[1,sign,1]):
                    u=np.array(dir0,float);end=C+u*((zmin if u[2]<0 else zmax)-C[2])/u[2]
                    if N.ray_cast(C,end):continue
                    col=hull(w,w.translate(end-C));x={k:hit(col,o) for k,o in owners.items()}
                    if max(x.values())>width**3*1e-6:continue
                    return dict(centre_FS=C,positive_cube_edge_mm=width,material_mm3=volume(w),clear_prism_end_FS=end,
                        escaped_from_native_mm3=volume(lost),miss_from_actual_actor_mm3=volume(w-actor),
                        all_27_sky_prism_hits_mm3=x)
    return None


class Law:
    def __init__(self,b,h,issue):
        z=read(issue/"issue.json");p=check(*z["law"])
        if sha(p)!="ad016922a25bd46bb9a0bb646749fddc515edb6cfb5e37cabec28bb8a6f24c1d":raise ValueError("unknown fork law")
        a=read(p);self.d=np.array(a["progress"]);self.u=u=np.array(a["axis"]);self.M=M=b.graph[h][:3,:3]
        e=np.array([1.,0,0])-u*u[0];e/=np.linalg.norm(e);f=np.cross(u,e)
        self.basis=np.array([e,f]);self.fn=PchipInterpolator(self.d,np.array(a["Q"])@self.basis.T,axis=0)
        self.r=b.routes["W"+h];self.err=0.
        for i in range(50):
            z=b.U[h,i];w=self.wrist(z["c"]);d=np.clip(w@M@u,self.d[0],self.d[-1])
            self.err=max(self.err,float(np.linalg.norm(self.fork(d)-np.array(z["shift"])[:3,3])))
        if self.err>1.e-6:raise ValueError(("fork curve diverges from actual article",h,self.err))
    def wrist(self,c):return frame(self.r,float(c),"wrist-link")[:3,3]
    def fork(self,d):return (d*self.u+self.fn(d)@self.basis)@self.M
    def ranges(self):
        # On each interval the native fork is a cubic in d. Each signed
        # XYZ derivative is quadratic: the endpoints and its stationary
        # point bound its absolute magnitude. Orthogonal sign mirror
        # preserves this Lipschitz bound in the opposite aircraft hand.
        for i,(l,r) in enumerate(zip(self.d,self.d[1:])):
            a,b,c,_=self.fn.c[:,i]@self.basis;c=c+self.u
            x=np.clip(np.divide(-b,3*a,out=np.zeros(3),where=abs(a)>1e-15),0,r-l)
            speed=np.linalg.norm(np.maximum.reduce([abs(c),abs((3*a*(r-l)+2*b)*(r-l)+c),abs((3*a*x+2*b)*x+c)]))
            yield float(l),float(r),float(speed)


def certify(m,shift,laws,outside,target):
    cells=[]
    def go(a,z,V,k):
        c=(a+z)/2;q=m.translate(shift(c));g=q.min_gap(outside,1.8);lb=max(0.,g-V*(z-a)/2-.00006)
        if lb>=target or g<target or k==11:
            cells.append([a,z,g,lb]);return
        go(a,c,V,k+1);go(c,z,V,k+1)
    for a,z,V in laws:go(a,z,V,0)
    return dict(cells=len(cells),lower_mm=min(r[3] for r in cells),worst=min(cells,key=lambda v:v[-1]))


def main(mix,air,issue,out):
    out.mkdir(exist_ok=False,parents=True);(out/"mesh").mkdir()
    b=Bench(mix,issue);N,src=native(air);orig=all_sources(air)
    outer=box([103.,0,20],[96,98,57])-N;fld=Field(N)
    results={};controls={};assets={}
    for h in "LR":
        law=Law(b,h,issue);r=law.r;axis=np.array(r["axis"]);axis/=np.linalg.norm(axis)
        V=np.deg2rad(abs(r["angle"]))*np.linalg.norm(np.cross(np.array(r["B1"])-r["A1"],axis))
        wl=[(l,z,V) for l,z in zip(np.arange(16)/16,np.arange(1,17)/16)];fl=list(law.ranges())
        wrist=b.homes[h,"wrist-link"];fork=b.homes[h,"fork-table"];fa=b.homes[h,"fork-air"]
        socket=glass(wrist^b.sockets[h]);head=glass(fork^b.tongue[h]);airhead=glass(fa^b.tongue[h])
        if abs(volume(head)-volume(airhead))>1.e-6:raise ValueError("different paid output head in airborne fork")
        Q={};S=[];C=[];sg=b.graph[h][1,1]
        for name,obj,cs,func in (("socket",socket,np.linspace(0,1,29),law.wrist),("head",head,np.linspace(fl[0][0],fl[-1][1],43),law.fork)):
            vs=points(obj);_,ix=np.unique(np.rint(vs/.30).astype(int),axis=0,return_index=True)
            vs=vs[ix];S.extend(vs+func(t) for t in cs)
        vv=np.concatenate(S);_,ii=np.unique(np.rint(vv/.31).astype(int),axis=0,return_index=True);vv=vv[ii]
        base=[]
        for i in range(50):
            d=b.U[h,i];c=d["c"];ws=law.wrist(c);fs=np.array(d["shift"])[:3,3]
            sc=socket.translate(ws);hd=head.translate(fs)
            base.append([c,volume(sc-N),volume(hd-N),hit(sc,fork.translate(fs)),hd.min_gap(sc,1.)])
        Q["baseline"]=base;Q["registered_fork_law_mm"]=law.err
        for n,j,o in (("socket",1,socket),("head",2,head)):
            row=max(enumerate(base),key=lambda p:p[1][j]);i,z=row;c=z[0];trans=law.wrist(c) if j==1 else np.array(b.U[h,i]["shift"])[:3,3]
            m=o.translate(trans);q=open_probe(m,N,orig)
            # A missing sky witness is an unresolved claim; never conflate
            # an internal fitting void with an exterior breach.
            Q[n+"_outside"]=dict(c=c,material_outside_nominal_mm3=z[j],sky=q)
        if Q["socket_outside"]["material_outside_nominal_mm3"]<1 or Q["head_outside"]["material_outside_nominal_mm3"]<.20:
            raise ValueError("no original output control")
        print("W"+h,"installed output control (c, escaped, sky cube mm)",
              [(q["c"],q["material_outside_nominal_mm3"],q["sky"] and q["sky"]["positive_cube_edge_mm"]) for q in (Q["socket_outside"],Q["head_outside"])],flush=True)
        # Minimise the common displacement of these two actual articles.
        # A directional search cannot establish a global lower bound. Keep
        # ungrounded or intersecting candidates named; no new bore assumed.
        # The narrow ±5 trial left no certified aperture. Add a second
        # internal search, including forward and aft of the old gearbox;
        # neither handed shift nor a crossed centre seam earns load credit.
        seed=np.array(list(itertools.product(np.arange(-8.,13.01,1.),-sg*np.arange(0.,10.01,.50),np.arange(-5.,8.01,1.))))
        def rank(v):
            rows=[]
            for slab in np.array_split(v,max(1,len(v)//32)):
                a=fld(vv+slab[:,None,:]).min(1)
                keep=a>.32
                for t,s in zip(slab[keep],a[keep]):
                    rows.append((np.linalg.norm(t)+12*max(0.,1.16-float(s)),s,t))
            return sorted(rows,key=lambda a:a[0])
        ranked=rank(seed)
        if not ranked:raise ValueError("no hidden matched joint searched")
        more=np.unique(np.round([p+t for _,_,p in ranked[:8] for t in itertools.product((-.20,0.,.20),repeat=3)],5),axis=0)
        ranked=rank(np.unique(np.vstack((more,seed)),axis=0));probes=[];win=None
        inside_probe=box([82.,sg*2.,18.],[.16]*3)
        if volume(inside_probe-N)>1e-10 or open_probe(inside_probe,N,orig) is not None:
            raise ValueError("internal solid wrongly identified as exposed")
        Q["visible_gate_control_inside_mm3"]=volume(inside_probe)
        print("NEGATIVE CONTROL OK W"+h,"externally visible test rejects enclosed",volume(inside_probe),"mm³ solid",flush=True)
        for _,f,t in ranked[:85]:
            shifted=[m.translate(t) for m in (socket,head)]
            ca=certify(shifted[0],law.wrist,wl,outer,.75)
            if ca["lower_mm"]<.75:
                probes.append([t,ca,None]);continue
            cb=certify(shifted[1],law.fork,fl,outer,.75);probes.append([t,ca,cb])
            if cb["lower_mm"]>=.75:win=(t,ca,cb);break
        Q["tested_offsets"]=probes
        if win is None:
            Q["matched_relocation"]=None;results[h]=Q;continue
        t,ca,cb=win;ss=glass(socket.translate(t));hh=glass(head.translate(t))
        # Do not keep both the old socket and the new one. Do not invent
        # a long arm to bridge open air. Try ONLY real retained purchases.
        wb=glass(wrist-socket);fb=glass(fork-head);ab=glass(fa-airhead)
        joins=[hit(ss,wb),hit(hh,fb),hit(hh,ab)]
        bodies=[glass(wb+ss),glass(fb+hh),glass(ab+hh)]
        # A detached union is not a printable owner. Keep its non-purchase
        # and component counts as failures, not an "unaccepted" mesh that
        # another stage could accidentally install. The two paid members
        # still have to pass the unmodified archive/reload gate.
        for n,m in (("retained-socket",ss),("retained-head",hh)):
            k=h+"-"+n;assets[k]=write_mesh(out,k,m)
        rows=[]
        for i,z in enumerate(base):
            c=z[0];ws=law.wrist(c);fs=np.array(b.U[h,i]["shift"])[:3,3]
            q=ss.translate(ws);hd=hh.translate(fs);fw=bodies[1].translate(fs)
            rows.append([c,hd.min_gap(q,1.),hit(q,fw),hit(hd,wb.translate(ws)),volume(bodies[0].translate(ws)-N)])
        if max(abs(x[1]-y[4]) for x,y in zip(rows,base))>1e-8:raise ValueError("lost actual head/socket match")
        ctr=ss.translate(law.wrist(base[int(np.argmax(np.array(base)[:,1]))][0])-t)
        if volume(ctr-N)<1:raise ValueError("reversing common relocation didn't restore the exterior breach")
        Q["matched_relocation"]=dict(FS_offset=t,length_mm=np.linalg.norm(t),socket_all_crank=ca,head_all_d=cb,
            actual_purchases_wrist_fork_airfork_mm3=joins,component_volumes=[topo(v) for v in bodies],rows=rows,
            purchase_status="NO attached output owner" if min(joins)<=1e-8 else "not qualified",
            reverse_move_control_mm3=volume(ctr-N),working_pair_gap_min=min(x[1] for x in rows))
        print("NEGATIVE CONTROL OK W"+h,"matched pickup relocation",t,"intact pair all travel",ca["lower_mm"],cb["lower_mm"],
              "undo returns exterior",volume(ctr-N),"purchases",joins,"remaining socket/fork overlap",max(z[2] for z in rows),flush=True)
        results[h]=Q
    put(out/"fit.json",dict(parent=ref(mix/"article.json"),native=src,geometry=assets,original_upper_registration=b.controls,hands=results,
        scope="HOLD. Real local pickup only. Finite prism proves external visibility when present. No skin or native "
        "host was cut. A hidden matched output pair does not make an unbonded or overlapping drive a mechanism; "
        "the old upper arms, joint grounding, all neighbours and pressure still need a ruling. No slice."))


if __name__=="__main__":main(*(Path(x).resolve() for x in sys.argv[1:]))
