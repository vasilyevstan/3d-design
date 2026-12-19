"""Reconstruct registered issued P2S beads including full bridge strand height.

All PCR/gap work is in the actual installed frame, not the bed footprints.
Axial slabs are exact for the side-laid parts. For an upright rotor the
projection of a whole axial interval is conservative; a single plane is
available separately for positive overlap witnesses.
"""
import io
import re
import zipfile
from functools import lru_cache
import numpy as np
import shapely as sh
from shapely import affinity as af
import coupon_positive as cp
import coupon_paths as paths
from wc_slice import read,sha,guard

EMPTY=sh.Polygon()


def union(gs):
    a=[g for g in gs if not g.is_empty]
    return sh.union_all(a) if a else EMPTY


def subpolys(g):return [p for p in sh.get_parts(g) if p.geom_type=="Polygon" and p.area>1e-8]


def face_ties(inputs,layers,bodies,gate):
    """Resolve only a uniquely owned bead on an actual horizontal mesh face.

    On a B1 .50 cheek, L4 midpoint == .5000000, where a half-open CAD
    cross-section drops the whole lower face. Bambu selected the other side.
    No nearest-part fallback: centreline and bead must both hit one owner
    and that owner must have a packed horizontal triangle at the tied Z.
    """
    failed=gate.missing.get("unregistered_model_move",{}).get("count",0)
    if not failed:return []
    bb=np.array([v.bounding_box() for v in inputs.values()])
    lo,hi=bb[:,:2].min(axis=0)-.6,bb[:,3:5].max(axis=0)+.6
    facez={}
    for n,v in inputs.items():
        mesh=v.to_mesh64();h=mesh.vert_properties[mesh.tri_verts,2]
        facez[n]=np.unique(h[np.ptp(h,axis=1)<1e-7,0])
    solved=[]
    for k,L in enumerate(layers):
        used={q.line for b in bodies.values() for q,_,_ in b.beads[k]}
        missing=[q for q in L.beads if not q.auxiliary and q.line not in used and
                 q.bbox[0]<=hi[0] and q.bbox[2]>=lo[0] and q.bbox[1]<=hi[1] and q.bbox[3]>=lo[1]]
        if not missing:continue
        z=L.z-L.h/2;delta=.00005
        cuts={n:(cp.section(v,z-delta),cp.section(v,z+delta)) for n,v in inputs.items()}
        changes=set()
        for q in missing:
            ins,outs=cp.edge_envelopes([q]);foot=outs[0]
            hits=[n for n,ss in cuts.items() if any(foot.intersects(v) for v in ss)]
            if len(hits)!=1:continue
            n=hits[0];ds=[v.distance(q.path) if not v.is_empty else 100. for v in cuts[n]]
            if not len(facez[n]) or min(abs(facez[n]-z))>delta or min(ds)>1e-6:continue
            if not min(ds)<q.radius<max(ds):continue
            bodies[n].beads[k].append((q,ins[0],foot));changes.add(n)
            solved.append(dict(line=q.line,layer=k+1,part=n,mid=z,delta=delta,
                               signed_cut_centreline_distances=ds))
        for n in changes:
            b=bodies[n];b.beads[k].sort(key=lambda r:r[0].line)
            b.inside[k]=union([r[1] for r in b.beads[k]]);b.outside[k]=union([r[2] for r in b.beads[k]])
    if len(solved)==failed:del gate.missing["unregistered_model_move"]
    return solved


class Stack:
    def __init__(self,n,body,T):
        self.n=n;self.b=body;self.T=T
        self.inv=np.linalg.inv(T);self.s=int(round(T[2,1]))
        self.tx,self.ty,self.tz=T[:3,3]
        self.rows=[[],[]]
        self.ys=set()
        for k,L in enumerate(body.layers):
            if not body.beads[k]:continue
            for h in sorted({round(b.height,7) for b,_,_ in body.beads[k]}):
                group=[item for item in body.beads[k] if abs(item[0].height-h)<1e-7]
                for i in (0,1):
                    g=union([q[i+1] for q in group])
                    low=L.z-h; hi=L.z
                    if self.s:
                        low,hi=sorted((self.s*(low-self.tz),self.s*(hi-self.tz)))
                        g=af.affine_transform(g,[1,0,0,-self.s,-self.tx,self.s*self.ty])
                        self.ys.update((round(low,8),round(hi,8)))
                    else:
                        low-=self.tz;hi-=self.tz
                        g=af.translate(g,-self.tx,-self.ty)
                    self.rows[i].append((low,hi,g,k+1))

    @lru_cache(maxsize=384)
    def radial(self,l,u,i=1):
        """Union projection over actual Y interval, XZ output. l==u: section."""
        if self.s:
            return union([g for a,b,g,_ in self.rows[i]
                          if (a<l<b if l==u else min(b,u)-max(a,l)>1e-7)])
        if not np.allclose(self.T[1,:3], [0.,1.,0.], rtol=0., atol=1e-10):
            raise ValueError(("Unsupported axial section orientation",self.n,self.T))
        out=[]
        line=sh.LineString([(-50,l),(50,l)]) if l==u else sh.box(-50,l,50,u)
        for z,Z,g,_ in self.rows[i]:
            clip=g.intersection(line)
            for p in sh.get_parts(clip):
                if not p.is_empty and p.bounds[2]-p.bounds[0]>1e-8:
                    out.append(sh.box(p.bounds[0],z,p.bounds[2],Z))
        # A stop printed face-up can have bed Z along installed X. The
        # rows already subtract bed translation, not this rotation.
        section=union(out)
        xz=self.inv[np.ix_([0,2],[0,2])]
        if np.array_equal(xz,np.eye(2)):return section
        return sh.transform(section,lambda v:v@xz.T)

    def extents(self,side,x,H,exclude,i):
        """Closest tyre Y outside the shaft gauge, with per-layer witnesses."""
        if self.s:
            zone=sh.Point(x,H).buffer(exclude,quad_segs=96)
            return [(side*(l if side==1 else u),k) for l,u,g,k in self.rows[i]
                    if side*(u+l)>0 and g.difference(zone).area>1e-6]
        out=[]
        for z,Z,g,k in self.rows[i]:
            dz=max(abs(z-H),abs(Z-H))
            c=(max(0.,exclude**2-dz**2))**.5
            mat=g.intersection(sh.box(x-2.5,0 if side>0 else -6,x+2.5,6 if side>0 else 0))
            if c>0:mat=mat.difference(sh.box(x-c,-7,x+c,7))
            if not mat.is_empty:out.append((side*(mat.bounds[1] if side==1 else mat.bounds[3]),k))
        return out

    def cad(self):return self.b.solid.transform(self.inv[:3,:])
    def deposit(self,i):return self.b.deposited(bool(i)).transform(self.inv[:3,:])


def cost(raw):
    head=raw[:4500].decode()
    t=re.search(r"total estimated time: ([^\r\n;]+)",head)[1]
    ts=re.findall(rb"(?m)^T([0-3])\s*$",raw)
    return dict(time=t,seconds=sum(int(n)*{"h":3600,"m":60,"s":1}[u] for n,u in re.findall(r"(\d+)\s*([hms])",t)),
                grams=float(re.search(r"total filament weight \[g\]\s*:\s*([\d.]+)",head)[1]),
                transitions=sum(a!=b for a,b in zip(ts,ts[1:])),gcode_sha256=sha(raw))


class Plate:
    def __init__(self,d,i):
        guard(d);self.d=d
        s,=read(d/"manifest.json").values();self.spec=s;self.m=m=s["wc"]
        solids,hashes=cp.load_parts(d,s["parts"])
        self.T={};self.model=[];labels={};inputs={}
        for n,v in solids.items():
            T=np.array(m["print_transforms"][n]);T[:2,3]+=s["center"];self.T[n]=T
            if n not in m["wheels"]:
                inputs[n]=v;self.model.append(n);continue
            self.model.append(n)
            w=m["wheels"][n];c=(T@np.array([w["x"],0.,m["axle_z"],1]))[:2]
            body=[]
            for q in v.decompose():
                x,y,z,X,Y,Z=q.bounding_box()
                if (X-x>3.32 if m["pose"]=="C-O2" else Z>m["axle_z"]+.5):
                    body.append(q);continue
                if m["pose"]=="C-O1":tag="post"
                elif x<c[0]<X:tag="ring"
                else:tag="plus" if x>c[0] else "minus"
                key=n+"_"+tag;assert key not in inputs
                inputs[key]=q;self.T[key]=T;labels[key]=n
            assert body;inputs[n]=cp.combined(body)
        with zipfile.ZipFile(d/f"slice{i}.3mf") as f:self.raw=f.read("Metadata/plate_1.gcode")
        self.layers,stats=paths.parse_gcode(io.StringIO(self.raw.decode()))
        cp.link_issued_moves(self.raw,self.layers)
        gate=cp.Gate();self.b,self.support,count=cp.register(inputs,self.layers,gate)
        import copy
        original=copy.deepcopy(gate.result())
        resolved=face_ties(inputs,self.layers,self.b,gate)
        self.st={n:Stack(n,b,self.T[n]) for n,b in self.b.items()}
        self.labels=labels;self.cost=cost(self.raw)
        self.source=dict(repeat=i,sha256=sha(self.raw),STL_sha256=hashes,raw_stats=stats,
                         registered_moves=count+len(resolved),registration=gate.result(),
                         initial_half_open_registration=original,one_sided_packed_face_ties=resolved,
                         slicer_support_layers=[k+1 for k,v in enumerate(self.support) if not v.is_empty])

    def lc(self,n):
        b=self.b[n]
        return [cp.common_components(shapes) for shapes in (b.inside,b.outside)]

    def metal(self,n,i=1):return self.st[n].deposit(i)
