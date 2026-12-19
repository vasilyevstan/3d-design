"""R10.12a forward skin, on the sealed run6 source chart; units: world mm.
Writes only to a new external trial. The native faces/diagonals, stations,
lip protection, held endpoint jets and the seam at x=2 are not regenerated.
"""
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
from scipy.interpolate import PchipInterpolator


def sha(p):
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(p): return json.loads(p.read_bytes())


def save(p, data):
    p.write_text(json.dumps(data, indent=2, allow_nan=False, default=lambda v:v.tolist())+"\n")


def q5(u):
    u=np.clip(u,0.,1.)
    return u**3*(10+u*(-15+6*u))


def csvrows(p, rows):
    with p.open("w", newline="") as s:
        wr=csv.DictWriter(s,fieldnames=rows[0]);wr.writeheader();wr.writerows(rows)


class Chart:
    def __init__(self, base):
        self.base=base
        assert sha(base/"SHA256SUMS")=="981a3662c72c06a36e35deeccb26f5a3f1fa57fe277f8f6f24a01e2799b554d8"
        o=np.load(base/"source-correspondence.npz")
        n=np.load(base/"installation/uncut-pressure-body.npz")
        self.old=o["v"];self.ph=o["meridian"];self.faces=n["f"];self.r6=n["v"]
        assert np.array_equal(self.faces,o["f"])
        self.ff=self.faces[:int(o["front_faces"])]
        self.fixed=np.unique(self.ff[np.load(base/"protected-face-ids.npz")["held"].any(axis=1)])
        self.xx=o["grid"];self.x=self.old[:,0]
        self.ids=np.stack([[np.flatnonzero((self.x==x)&(abs((self.ph-i+48)%96-48)<1e-7))[0]
                             for i in range(96)] for x in self.xx])
        self.O=self.old[self.ids,1:];self.pos=self.xx[:,None]
        self.j=np.arange(96);self.ca=np.cos(self.j*np.pi/48);self.sa=np.sin(self.j*np.pi/48)
        tr=read(base/"AC-vector-regenerated.json")
        self.curve=PchipInterpolator(*self._xy(np.array([[0,.025,-.025,.025],*tr['radome_trace'][:5],
                    [2,3.49,-3.09,3.18],[4,5.07,-4.11,4.42],[8,8.49,-5.23,6]])),axis=0)
        self.T=self.trace(self.pos,self.j)
        self.guard=read(base/"lip-guard.json")
        g=self.guard["meridians"]
        self.b=np.array([v["corridor_end"] for v in g]);self.direct=np.array([v["direct_held_face_node"] for v in g])
        self.ow=np.array([v["girth_weight"] for v in g])
        self.rf=np.array([v["release_from"] for v in g]);self.rt=np.array([v["release_to"] for v in g])
        self.start=.4;L=self.b-self.start;ix=np.searchsorted(self.xx,self.b)
        assert np.array_equal(self.xx[ix],self.b)
        e=self.O[ix,self.j]-self.trace(self.b,self.j)
        s=(self.O[ix+1,self.j]-self.O[ix,self.j])/(self.xx[ix+1]-self.xx[ix])[:,None]-self.trace(self.b,self.j,1)
        a=-self.trace(self.b,self.j,2)
        self.coeff=np.linalg.solve([[1,1,1],[3,4,5],[6,12,20]],
                  np.stack([e,L[:,None]*s,L[:,None]**2*a]).reshape(3,-1)).reshape(3,96,2)
        self.u=np.clip((self.pos-self.start)/L,0,1)
        u=self.u[:,:,None];C=self.coeff
        self.R=u**3*(C[0]+u*(C[1]+u*C[2]))
        aft=self.pos>=self.b
        self.R[aft]=(self.O-self.T)[aft]
        self.station_nodes=[np.flatnonzero(self.x==x) for x in self.xx]
        # Material arc is measured on the resulting ring incl. native-diagonal
        # intersections; this is not normalized phase or an index lookup.
        self.sort=[ii[np.argsort(self.ph[ii])] for ii in self.station_nodes]
        self.index=np.minimum(np.searchsorted(self.xx,self.x),len(self.xx)-1)
        self.jj=np.floor(self.ph).astype(int)%96;self.h=(self.ph%1)[:,None]
        self.k=(self.jj+1)%96
        self.front=self.x<2
        self.raw=self.interp(self.O)
        assert np.array_equal(np.where(self.direct)[0],np.arange(26,71))
        self.edges=self.edge_index()

    @staticmethod
    def _xy(q): return q[:,0],q[:,1:]
    def trace(self,x,j,d=0):
        t,b,w=np.moveaxis(self.curve(x,d),-1,0)
        return np.stack([w*self.sa[j],(4.74*200/72.73 if d==0 else 0)+(t+b+(t-b)*self.ca[j])*.5],-1)
    def interp(self,vals):
        return (1-self.h)*vals[self.index,self.jj]+self.h*vals[self.index,self.k]
    def release(self,legacy):
        l=self.rf.copy();r=self.rt.copy()
        if not legacy:
            # The prior unsupported outer sectors ended at an index-derived
            # 1-mm exclusion. Extend the nearest held side's post-contact C2
            # release, not that obsolete angular cutoff. No held jet changes.
            for j in np.flatnonzero(~self.direct):
                k=26 if j<26 else 70;l[j],r[j]=l[k],r[k]
        return 1-q5((self.pos-l)/np.maximum(r-l,1e-10))

    def vertices(self,wt,cor=None):
        val=self.T+wt[:,:,None]*self.R
        if cor is not None:val=val+cor
        delta=val-self.O
        eta=(wt*q5(self.u))[:,:,None]
        v=self.old.copy()
        v[:,1:]+=self.interp(delta)-(1-self.interp(eta))*(self.old[:,1:]-self.raw)
        v[~self.front]=self.old[~self.front]
        err=np.linalg.norm(v[self.fixed]-self.old[self.fixed],axis=1).max()
        if err>1e-9:raise ValueError(("would move held vertices",err))
        v[self.fixed]=self.old[self.fixed]
        small=np.linalg.norm(v-self.r6,axis=1)<1e-11
        v[small]=self.r6[small]
        return v
    def metric(self,v):
        a=np.zeros((len(self.xx),97))
        for i,k in enumerate(self.sort):
            c=np.r_[k,k[0]]
            s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(v[c,1:],axis=0),axis=1))]
            a[i]=np.interp(np.arange(97),np.r_[self.ph[k],96.],s)
        return a
    def distances(self,a):
        m=self.j; aj=a[:,:-1]
        # Shorter path to the INTERVAL of directly held meridians, measured
        # separately at each x. No forced symmetry of the two arc metrics.
        ds=np.maximum(np.maximum(a[:,26,None]-aj,aj-a[:,70,None]),0.)
        return np.minimum(ds,a[:,-1,None]-np.maximum(abs(aj-a[:,26,None]),abs(aj-a[:,70,None])))
    def edge_index(self):
        f=self.ff
        e=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]));e.sort(axis=1)
        ids=np.tile(np.arange(len(f)),3);p=np.lexsort(e.T);e=e[p];ids=ids[p]
        z=np.flatnonzero((e[:-1]==e[1:]).all(axis=1))
        mid=self.old[e[z],0].mean(axis=1)
        z=z[(mid>=.4-1e-7)&(mid<2-1e-7)]
        return e[z],ids[z],ids[z+1]
    def angles(self,v):
        e,i,j=self.edges;t=v[self.ff];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        n/=np.linalg.norm(n,axis=1)[:,None]
        a=np.rad2deg(np.arctan2(np.linalg.norm(np.cross(n[i],n[j]),axis=1),(n[i]*n[j]).sum(axis=1)))
        def worst(mask):
            ks=np.flatnonzero(mask);k=ks[np.argmax(a[ks])]
            return dict(deg=a[k],edges=len(ks),xyz=v[e[k]],indices=e[k],faces=[i[k],j[k]],ph=self.ph[e[k]])
        return dict(all=worst(np.ones(len(a),bool)),upper=worst(v[e,2].mean(axis=1)>13.3717536926))
    def stats(self,v):
        ix=np.flatnonzero(self.front);p=self.ph[ix]*np.pi/48
        t,b,w=self.curve(self.x[ix]).T
        q=np.c_[w*np.sin(p),4.74*200/72.73+(t+b+(t-b)*np.cos(p))/2]
        up=(np.maximum(v[ix,2],q[:,1])>=13.3717536926)|(self.x[ix]<=.400001)
        er=np.linalg.norm(v[ix,1:]-q,axis=1);k=np.flatnonzero(up)[er[up].argmax()]
        return dict(angles=self.angles(v),upper_max_mm=er[k],upper_xyz=v[ix[k]],upper_phase=self.ph[ix[k]])
    def solve_metric(self,width,correct=None):
        v=self.r6;release=self.release(False)
        for it in range(60):
            arc=self.metric(v);ds=self.distances(arc)
            w=1-q5(ds/width)
            nv=self.vertices(w*release,correct)
            err=np.linalg.norm(nv-v,axis=1).max()
            if err<2e-12:break
            v=nv
        else:raise ValueError(("physical metric did not converge",err))
        return nv,arc,ds,w,it+1


def main(D,O,width=2.005,variant="quintic"):
    O.mkdir(parents=True,exist_ok=False)
    p=Chart(D)
    legacy=p.vertices(p.ow*p.release(True))
    legacy_err=np.linalg.norm(legacy-p.r6,axis=1).max()
    assert legacy_err<1e-9,legacy_err
    cor=None
    v,arc,ds,w,n=p.solve_metric(width)
    base_stats=p.stats(v)
    if variant=="thinplate":
        from r1012a_plate import fair
        v,arc,ds,w,n,cor=fair(p,width,O)
    st=p.stats(v)
    # Literal C0 across the lateral boundary, not the C0-in-x test.
    step=p.vertices((ds<width*.5)*p.release(False))
    ctrl=dict(run6=p.stats(legacy),C0_girth=p.stats(step),run6_reconstruction_mm=legacy_err)
    assert ctrl['run6']['angles']['all']['deg']>23.19 and ctrl['C0_girth']['angles']['all']['deg']>18.83
    rows=[]
    for i,x in enumerate(p.xx):
        active=.4<=x<2 and np.any(np.abs(p.R[i])>1e-12) and p.release(False)[i].max()>0
        for k,sign in ((26,-1),(70,1)):
            js=(k+sign*np.arange(49))%96
            span=(sign*(arc[i,js]-arc[i,k]))%arc[i,-1]
            where=np.flatnonzero(span>=width)
            target=arc[i,k]+sign*width
            measure=active and len(where) and (0<=target<=arc[i,-1])
            row=dict(x_mm=x,side="R" if k==26 else "L",active=bool(active),width_parameter_mm=width,
                    hold_meridian=k,full_ring_mm=arc[i,-1],held_arc_mm=arc[i,k],trace_arc_mm=None,
                    trace_phase=None,continuous_width_mm=None,whole_cell_span_mm=None,through_cells=None)
            if measure:
                ph=np.interp(target,arc[i],np.arange(97))
                endpoint=np.interp(ph,np.arange(97),arc[i])
                row.update(trace_phase=ph,trace_arc_mm=endpoint,continuous_width_mm=abs(endpoint-arc[i,k]),
                          whole_cell_span_mm=span[where[0]],through_cells=int(where[0]))
                assert row['continuous_width_mm']>=2 and w[i,js[where[0]]]<1e-10
            elif active:raise ValueError(("active ring too small",row))
            rows.append(row)
    csvrows(O/"girth-by-station.csv",rows)
    np.savez_compressed(O/"field.npz",v=v,weight=w,release=p.release(False),arc=arc,ds=ds,stations=p.xx,
                        C=p.coeff,b=p.b,width=width,cor=np.zeros_like(p.R) if cor is None else cor)
    np.savez_compressed(O/"uncut-pressure-body.npz",v=v,f=p.faces)
    s=dict(variant=variant,width_mm=width,iterations=n,all_stations=len(p.xx),active_station_sides=sum(r["active"] for r in rows),
            primary=base_stats,result=st,controls=ctrl,limit_deg=18.83,
            passed=bool(st['angles']['all']['deg']<=18.83 and st['upper_max_mm']<=.15))
    save(O/"trial.json",s)
    print(variant,"native collar",st["angles"]["all"],"upper",st["upper_max_mm"],st["upper_xyz"],"pass",s["passed"])
    print("NEGATIVE CONTROL OK index-run6",ctrl['run6']['angles']['all']['deg'],"C0 girth",ctrl['C0_girth']['angles']['all']['deg'])


if __name__=="__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]),*([float(sys.argv[3])] if len(sys.argv)>3 else []),*sys.argv[4:])
