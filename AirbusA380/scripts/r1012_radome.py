"""Local R10.12 graft on the ISSUED R3 installation, in world mm.

python r1012_radome.py SESSION_FILES OUT
No gear rebuild. The two real fixed lips are read-only FS datums. Split
original skin triangles on common station planes, then apply a displacement
on their native meridians. A zero displacement leaves the *old face plane*
alone, including at the internal diagonal of the old ruled surface.
"""
import hashlib, json, math, shutil, sys
from pathlib import Path
import numpy as np
import manifold3d as md
import trimesh
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree

HERE=Path(__file__).resolve().parent
BODY="Pressure body | AC34 side and AC35 plan"
LIPS=["1b59dc88601f530701373858561da9ae4e22d36da98d274cf93cd6e42bdd3483",
      "7eb860f1da8377ebd3054bb273f80903d24f4260d443a77d621b6a7ce3615870"]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def jread(p):return json.loads(p.read_bytes())
def jwrite(p,d):p.write_text(json.dumps(d,indent=2,allow_nan=False)+"\n")
def solid(p):
    a=trimesh.load(p)
    m=md.Manifold(md.Mesh64(a.vertices.copy(),a.faces.astype('uint64')))
    assert m.status()==md.Error.NoError and m.volume()>0,(p,m.status())
    return m
def export(m,p):
    assert m.status()==md.Error.NoError and m.volume()>0,(p,m.status())
    a=m.to_mesh64();trimesh.Trimesh(a.vert_properties,a.tri_verts,process=False).export(p)
def components(m):return sorted([q.volume() for q in m.decompose() if q.volume()>1e-8],reverse=True)
def smooth(t):
    t=np.clip(t,0.,1.);return t**3*(10+t*(-15+6*t))

class Patch:
    def __init__(self,F,D):
        self.F=F;self.D=D
        self.old=F/'aircraft-run8/partial-kit3/installation'
        bl=F/'aircraft-run8/R10-work/run6/fs-baselines.json'
        self.lips=[]
        for i,k in enumerate(jread(bl)['lips']):
            p=Path(k['source']);assert sha(p)==k['source_sha256']==LIPS[i]
            self.lips.append(solid(p))
        sn=np.load(self.old/'uncut-pressure-body.npz')
        self.v=sn['v'];self.f=sn['f'];v=self.v
        self.x=np.unique(v[v[:,0]<=2,0])
        self.c=np.arange(96)*math.tau/96
        self.datum=4.74*200/72.73
        tr=jread(HERE/'r10_sections.json')
        self.ref=np.array([[0,.025,-.025,.025],*tr['radome_trace'][:5],
                           [2,3.49,-3.09,3.18],[4,5.07,-4.11,4.42],[8,8.49,-5.23,6]])
        self.p=PchipInterpolator(self.ref[:,0],self.ref[:,1:],axis=0)
        # Obtain native meridian IDs from the actual old mesh, not from a new
        # projection of the nose. Only the x=2 ring has extra subdivision verts.
        from radome_corridor import yz
        rad=tr['nose_rings'];O=[]
        for x in self.x:
            row=v[v[:,0]==x,1:]
            pred=np.array([yz(rad,round(float(x),6),a,self.datum) for a in self.c])
            err,i=cKDTree(row).query(pred);assert err.max()<.000015,(x,err.max())
            O.append(row[i])
        self.O=np.array(O);self.bounds=self.guard()
        self.cache={};self.native_fraction={}

    def native(self,x,deriv=0):
        i=np.clip(np.searchsorted(self.x,x,side='right')-1,0,len(self.x)-2)
        s=(self.O[i+1]-self.O[i])/(self.x[i+1]-self.x[i])
        return s if deriv else self.O[i]+(x-self.x[i])*s

    def trace(self,x,order=0):
        t,b,w=self.p(x,order);c=self.c
        return np.c_[w*np.sin(c),(self.datum if order==0 else 0)+(t+b+(t-b)*np.cos(c))/2]

    def guard(self):
        """Signed normal segment, BOTH directions on native triangle planes.
        A distance to a bbox, or an unrestricted nearest-vertex search, is
        not a normal test. Include a point fully contained in a solid.
        """
        def segment(x,j):
            O=self.native(x);yz=O[j];p=np.r_[x,yz]
            tang=np.r_[1,self.native(x,1)[j]]
            cs=[np.r_[0,O[(j+1)%96]-yz],np.r_[0,yz-O[(j-1)%96]]]
            nn=[np.cross(tang,c) for c in cs]
            flags=[]
            for m in self.lips:
                # All lip stock lies below z=13, so this is a complete inside
                # test even when BOTH ends of the .20 segment are in stock.
                inside=(len(m.ray_cast(p,p+np.array([0.,0.,30.])))%2)==1
                flags.append(inside or any(m.ray_cast(p-.10*n/np.linalg.norm(n),
                                      p+.10*n/np.linalg.norm(n)) for n in nn))
            return any(flags)
        intervals=[]
        for j in range(49):
            # Only x<2 can change. Min lip x minus the entire physical guard
            # is a conservative reject, independent of surface normals.
            grid=np.unique(np.r_[np.arange(1.788,2,.002),self.x[self.x>1.788],2.])
            vals=[segment(x,j) for x in grid];cross=[]
            for i,(l,r) in enumerate(zip(vals,vals[1:])):
                if l==r:continue
                a,b=grid[i:i+2]
                for _ in range(29):
                    mid=(a+b)/2
                    if segment(mid,j)==l:a=mid
                    else:b=mid
                cross.append((a+b)/2)
            if vals[-1]:cross.append(2.)
            assert len(cross)%2==0,(j,cross)
            intervals.append(list(zip(cross[::2],cross[1::2])))
        self.ints=intervals+intervals[47:0:-1];assert len(self.ints)==96
        first=np.array([r[0][0] if r else np.inf for r in self.ints])
        # Angular influence uses actual polygonal girth at the *corresponding*
        # boundary. The corridor extends forward in x; it isn't a Euclidean
        # dilation of the old padded volume.
        def dist(x,j,k):
            row=self.native(x);s=np.r_[0,np.cumsum(np.linalg.norm(np.roll(row,-1,axis=0)-row,axis=1))]
            h=abs(s[j]-s[k]);return min(h,s[-1]-h)
        good=np.where(np.isfinite(first))[0]
        self.nei=[];self.weight=[]
        for j in range(96):
            k=min(good,key=lambda k:dist(first[k],j,k))
            self.nei.append(k);self.weight.append(float(1-smooth(dist(first[k],j,k))))
        self.weight=np.array(self.weight)
        b=first[self.nei]
        length=float(b[48]-.4)
        self.guard_record=dict(test="two-sided .10 native normal segments and inside test, dz0 UNION dz+.30",
             lips=LIPS,fs_baseline_sha256=sha(self.F/'aircraft-run8/R10-work/run6/fs-baselines.json'),
             keel_length_mm=length,keel_length_min_mm=1.49,keel_length_pass=length>=1.49,
             ruled_x0=.4,meridians=[dict(j=j,held_intervals=self.ints[j],corridor_end=float(b[j]),
             girth_weight=float(self.weight[j]),nearest_held=int(self.nei[j])) for j in range(96)])
        print("actual lip guard",[(i,self.ints[i],round(self.weight[i],4)) for i in range(21,49)],flush=True)
        return b

    def active_arc(self,x,O):
        """Contact intervals on the current girth, not membership of a
        discretized list of meridians. A binary jump of one whole meridian
        at the *trailing* lip boundary made a 35.70-degree edge in run3."""
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.roll(O,-1,axis=0)-O,axis=1))]
        deriv=self.native(x,1)
        def contact(j):
            i=int(j)%96;h=j-math.floor(j);p=np.r_[x,(1-h)*O[i]+h*O[(i+1)%96]]
            t=np.r_[1,(1-h)*deriv[i]+h*deriv[(i+1)%96]]
            g=np.r_[0,O[(i+1)%96]-O[i]];n=np.cross(t,g);n*=.1/np.linalg.norm(n)
            return any(m.ray_cast(p-n,p+n) or len(m.ray_cast(p,p+np.array([0,0,30.])))%2
                       for m in self.lips)
        # Faces on both sides are mirror-related point-for-point on the native
        # mesh. The seam is at 0/96, where no guarded point can occur.
        grid=np.linspace(0,48,193);c=[contact(k) for k in grid]
        crossings=[]
        for i,(l,r) in enumerate(zip(c,c[1:])):
            if bool(l)==bool(r):continue
            a,b=grid[i:i+2]
            for _ in range(25):
                mid=.5*(a+b)
                if bool(contact(mid))==bool(l):a=mid
                else:b=mid
            crossings.append((a+b)/2)
        if c[-1]:crossings.append(48.)
        assert len(crossings)%2==0
        s=np.minimum(np.arange(96),96-np.arange(96))
        best=np.full(96,np.inf)
        for a,b in zip(crossings[::2],crossings[1::2]):
            qa,qb=np.interp([a,b],np.arange(97),arc)
            best=np.minimum(best,np.maximum(0,np.maximum(qa-arc[s],arc[s]-qb)))
        return best

    def delta(self,x):
        key=float(x)
        if key in self.cache:return self.cache[key]
        O=self.native(x);T=self.trace(x);d=T-O
        eta=np.zeros(96)
        if x>=2-1e-8:d=np.zeros_like(d);eta[:]=1.
        elif x>.4:
            if not hasattr(self,'coef'):
                coef=[]
                for j,b in enumerate(self.bounds):
                    L=b-.4
                    v=(self.native(b)-self.trace(b))[j]
                    s=(self.native(b,1)-self.trace(b,1))[j]*L
                    a=-self.trace(b,2)[j]*L**2
                    # Hermite quintic with value, slope and curvature at both ends.
                    coef.append([10*v-4*s+.5*a,-15*v+7*s-a,6*v-3*s+.5*a])
                self.coef=np.array(coef)
            u=np.clip((x-.4)/(self.bounds-.4),0,1)[:,None]
            res=u**3*(self.coef[:,0]+u*(self.coef[:,1]+u*self.coef[:,2]))
            aft=x>=self.bounds
            res[aft]=(O-T)[aft]
            wt=self.weight.copy()
            if hasattr(self,"release_from"):
                l=self.release_from;z=self.release_to;span=np.maximum(z-l,1e-10)
                wt*=1-smooth((x-l)/span)
            elif np.any(aft):
                arc=self.active_arc(x,O)
                if hasattr(self,"face_arcs"):
                    arc=np.minimum(arc,self.face_arcs.get(float(x),np.inf))
                wt[aft]=np.minimum(wt[aft],1-smooth(arc[aft]))
            eta=wt*smooth(u.ravel())
            d+=wt[:,None]*res
            # Subtracting O above then adding O-T makes this mathematically zero.
            d[aft & (wt>=1-1e-14)]=0
        d[abs(d)<2e-12]=0
        self.cache[key]=d
        self.native_fraction[key]=eta
        return d

    def geometry(self):
        # Retain exact aft mesh, triangulation, section registration and original
        # normal-guard planes. Add x cuts on EVERY meridian, never only in the
        # corridor. Transverse diagonal intersections are subdivision points,
        # not new shape meridians. They inherit linearly interpolated offsets.
        V=self.v.copy();F=self.f;O=V.copy()
        # A common FS station just forward of the measured contact at the
        # keel avoids charging a whole 0.01 layer of axial guard to the lip.
        close=math.floor(1000*min(self.ints[i][0][0] for i in range(44,49)))/1000
        cuts=np.unique(np.r_[np.array([close],dtype='f4').astype(float),
                      np.round(np.arange(0,2.001,.01),8).astype('f4').astype(float),self.x])
        cuts=cuts[(cuts>0)&(cuts<2)]
        phase=np.zeros(len(V),dtype=float)
        for x in self.x:
            ids=np.where(V[:,0]==x)[0];row=self.native(x)
            line=np.roll(row,-1,axis=0)-row
            p=V[ids,1:][:,None,:]-row;u=np.clip((p*line).sum(axis=2)/(line*line).sum(axis=1),0,1)
            dist=np.linalg.norm(p-u[:,:,None]*line,axis=2);k=dist.argmin(axis=1)
            assert np.max(dist[np.arange(len(k)),k])<.000015
            phase[ids]=(k+u[np.arange(len(k)),k])%96
            delt=self.delta(x);V[ids,1:]+=(1-u[np.arange(len(k)),k,None])*delt[k]+u[np.arange(len(k)),k,None]*delt[(k+1)%96]
        vv=list(V);old=list(O);ph=list(phase);edges={}
        def interp(i,j,x):
            if x==O[i,0]:return i
            if x==O[j,0]:return j
            k=(min(i,j),max(i,j),float(x))
            if k not in edges:
                u=(x-O[i,0])/(O[j,0]-O[i,0]);p=O[i]+u*(O[j]-O[i]);p[0]=x
                s=(phase[i]+u*((phase[j]-phase[i]+48)%96-48))%96
                a=int(math.floor(s))%96;h=s-math.floor(s);d=self.delta(x)
                # In trace-only sectors intersect the NEW polygonal ring,
                # not the sloping internal diagonal of the old cone. Fade
                # this chart correction smoothly to zero on held face planes.
                r=self.native(x);raw=(1-h)*r[a]+h*r[(a+1)%96]
                eta=self.native_fraction[float(x)];keep=(1-h)*eta[a]+h*eta[(a+1)%96]
                q=p.copy();q[1:]+=(1-h)*d[a]+h*d[(a+1)%96]-(1-keep)*(p[1:]-raw)
                edges[k]=len(vv);vv.append(q);old.append(p);ph.append(s)
            return edges[k]
        out=[];front=np.max(O[F,0],axis=1)<=2.00000001
        for tri in F[front]:
            xs=O[tri,0];lo=xs.min();hi=xs.max()
            cs=cuts[(cuts>lo+1e-9)&(cuts<hi-1e-9)]
            if not len(cs):out.append(tri);continue
            # Sutherland-Hodgman in each slab on the ORIGINAL triangle edges:
            # visit edge crossings in winding order, weld by native edge ID.
            for l,r in zip(np.r_[lo,cs],np.r_[cs,hi]):
                pg=[]
                for i,j in zip(tri,np.roll(tri,-1)):
                    x,y=O[i,0],O[j,0]
                    if l<=x<=r:pg.append(i)
                    for cut in ((l,r) if x<=y else (r,l)):
                        if min(x,y)<cut<max(x,y):pg.append(interp(i,j,cut))
                for t in range(1,len(pg)-1):out.append([pg[0],pg[t],pg[t+1]])
        f=np.vstack([np.asarray(out,dtype=np.int32),F[~front]])
        v=np.asarray(vv);old=np.asarray(old);ph=np.asarray(ph)
        # A meridian-normal test alone misses a protecting lip corner that
        # crosses the *middle* of a triangle. Face prisms are the actual
        # ruled datum. Refit the C2 endpoints to incident fixed vertices.
        from r1012_faceguard import scan
        ff=f[:len(out)];faces=ff[np.any(scan(self.F,old,ff),axis=1)]
        fixed=np.unique(faces);xv=old[:,0]
        anterior=self.weight.copy();first=np.full(96,np.inf);last=np.full(96,-np.inf)
        for j in range(96):
            # A fractional old-face-diagonal corner is driven by the two
            # enclosing meridians. Both must be stationary at that x.
            ids=fixed[np.abs((ph[fixed]-j+48)%96-48)<1-1e-8]
            if len(ids):first[j]=xv[ids].min();last[j]=xv[ids].max()
        good=np.where(np.isfinite(first))[0]
        def distance(x,j,k):
            row=self.native(x);s=np.r_[0,np.cumsum(np.linalg.norm(np.roll(row,-1,axis=0)-row,axis=1))]
            h=abs(s[j]-s[k]);return min(h,s[-1]-h)
        self.nei=[min(good,key=lambda k:distance(first[k],j,k)) for j in range(96)]
        self.bounds=first[self.nei]
        self.weight=np.where(np.isfinite(first),1.,anterior)
        self.cache.clear();self.native_fraction.clear();del self.coef
        self.face_arcs={}
        for x in np.unique(xv[fixed]):
            row=self.native(x);s=np.r_[0,np.cumsum(np.linalg.norm(np.roll(row,-1,axis=0)-row,axis=1))]
            ds=np.full(96,np.inf)
            for facet in faces[np.any(xv[faces]==x,axis=1)]:
                # All triangles lie in individual x slabs. Their intersection
                # with a ring is a point or an edge, not the whole parent cell.
                ss=ph[facet[xv[facet]==x]]
                assert np.ptp(ss)<2  # no protected stock at the angular seam
                l,h=np.interp([ss.min(),ss.max()],np.arange(97),s)
                ds=np.minimum(ds,np.maximum(0,np.maximum(l-s[:-1],s[:-1]-h)))
            self.face_arcs[float(x)]=ds
        # When a meridian leaves the lip it must not step one whole cell
        # at a time as the last contact walks around the girth. Use a second
        # C2 release to zero, ending by the first 1-mm girth exclusion. End
        # stock at x=2 is immutable; only shape residuals are interpolated.
        self.release_from=np.where(np.isfinite(last),last,self.bounds)
        self.release_to=np.full(96,2.)
        for j in range(96):
            xx=sorted(x for x,ds in self.face_arcs.items() if x>self.release_from[j] and ds[j]>=1.)
            if xx:
                # Last preceding full-ring station, so no weight can extend
                # into the first unsupported girth cell.
                self.release_to[j]=max(self.release_from[j],max(x for x in cuts if x<xx[0]))
        for x in np.unique(xv[xv<2+1e-8]):
            ids=np.where(xv==x)[0];r=self.native(x);d=self.delta(x);eta=self.native_fraction[float(x)]
            j=ph[ids].astype(int)%96;h=(ph[ids]-np.floor(ph[ids]))[:,None];k=(j+1)%96
            raw=(1-h)*r[j]+h*r[k]
            keep=(1-h)*eta[j,None]+h*eta[k,None]
            v[ids,1:]=old[ids,1:]+(1-h)*d[j]+h*d[k]-(1-keep)*(old[ids,1:]-raw)
        proposed=float(np.linalg.norm(v[fixed]-old[fixed],axis=1).max())
        v[fixed]=old[fixed]  # exact original subtriangle and winding, not merely a hash of the lip
        self.guard_record.update(test="Full native triangular prisms ±.10 normal vs both actual lip solids; all vertices of each touched face fixed",
                    face_union=len(faces),fixed_nodes=len(fixed),max_final_boundary_pin_mm=proposed,
                    keel_length_mm=float(self.bounds[48]-.4),keel_length_pass=bool(self.bounds[48]-.4>=1.49))
        for j,row in enumerate(self.guard_record['meridians']):
            row.update(point_normal_first=row['corridor_end'],corridor_end=float(self.bounds[j]),
                       direct_held_face_node=bool(np.isfinite(first[j])),nearest_held=int(self.nei[j]),
                       girth_weight=float(self.weight[j]),release_from=float(self.release_from[j]),
                       release_to=float(self.release_to[j]))
        np.savez_compressed(self.D/'installation/uncut-pressure-body.npz',v=v,f=f)
        np.savez_compressed(self.D/'source-correspondence.npz',v=old,f=f,meridian=ph,original_vertices=len(V),
                            front_faces=len(out),grid=np.unique(np.r_[0,cuts,2]))
        m=md.Manifold(md.Mesh64(v,f.astype('uint64')));assert m.status()==md.Error.NoError,m.status()
        jwrite(self.D/'lip-guard.json',self.guard_record)
        return m

def build(F,D):
    base=F/'aircraft-run8/partial-kit3'
    assert not (D/'installation').exists()
    D.mkdir(parents=True,exist_ok=True)
    I=D/'installation';I.mkdir();src=base/'installation';lay=I/'layout-stls'
    shutil.copytree(src/'layout-stls',lay)
    shutil.copytree(src/'registered',I/'registered')
    for k in ('stl','stand.json','roi-sources.json','registration.json'):
        p=src/k
        if p.is_dir():shutil.copytree(p,I/k)
        else:shutil.copy2(p,I/k)
    P=Patch(F,D);envelope=P.geometry()
    L=jread(lay/'layout.json');body=lay/L['parts'][BODY]['file'];original=solid(body)
    cut=solid(I/jread(I/'registration.json')['CUT_FTS_bay']['file'])
    # No other Boolean feature exists forward of x=2. Keep the actual cutter;
    # do not confuse the pressure body with the fixed lip or the moving leaf.
    cap=envelope.trim_by_plane((-1,0,0),-2)-cut
    rebuilt=original.trim_by_plane((1,0,0),2)+cap
    cc=components(rebuilt);assert len(cc)==1,cc
    export(rebuilt,body)
    m=solid(body);r=L['parts'][BODY];r.update(sha256=sha(body),triangles=len(trimesh.load(body).faces),
                  signed_volume=m.volume(),nonmanifold_edges=0)
    jwrite(lay/'layout.json',L)
    print("WORLD PRESSURE",r,"components",cc,flush=True)
    # Reuse the exact ruled partition recipe. Preserve unidentified and
    # unrelated owner bytes rather than re-tessellating them for packaging.
    from airframe_joins import partition
    air=D/'airframe';air.mkdir()
    for q in (base/'airframe').glob('*.stl'):shutil.copy2(q,air/q.name)
    layP=jread(base/'airframe/layout.json')
    def get(n):return solid(lay/L['parts'][n]['file'])
    def save_group(n,p,solids,rot,cx,cy):
        if n not in ('Fuselage-L','Fuselage-R'):return
        full=md.Manifold.batch_boolean(list(solids.values()),md.OpType.Add)
        assert len(components(full))==1 and abs(sum(q.volume() for q in solids.values())-full.volume())<.0001,n
        rec=layP['groups'][n];off=rec['offset'];assert list(rot)==rec['rotation']
        path=air/(n+'-1.stl');export(solids[1].rotate(rot).translate(off),path)
        rec['sha256']['1']=sha(path)
    partition(get,L['parts'],save_group,air)
    jwrite(air/'layout.json',layP)
    shutil.copy2(base/'airframe/objects.json',air/'objects.json')
    pl=jread(base/'airframe/plates.json')
    for plate in pl['plates']:
        for el in plate['objects']:el['path']=str(air/Path(el['path']).name)
    jwrite(air/'plates.json',pl)
    shutil.copytree(base/'stand',D/'stand')
    W=HERE.parent/'diagnostics/selected-W1-r4';(D/'W1').mkdir()
    for n in ('W1-depth-single.3mf','selected.json','handoff.json'):
        shutil.copy2(W/n,D/'W1'/n)
    jwrite(D/'ownership.json',dict(world={q.name:dict(before=sha(src/'layout-stls'/q.name),after=sha(q))
              for q in lay.glob('*.stl')},
              bed={q.name:dict(before=sha(base/'airframe'/q.name),after=sha(q)) for q in air.glob('*.stl')},
              stand={n:sha(D/'stand'/n) for n in ('Stand.stl','Stand-1.3mf','Stand-2.3mf')},
              W1={q.name:sha(q) for q in (D/'W1').iterdir()},lip_sha256=LIPS))
    print("ACTUAL SPLIT READY",air,flush=True)
if __name__=='__main__':build(*(Path(p).resolve() for p in sys.argv[1:]))
