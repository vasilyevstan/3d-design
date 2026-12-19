"""Replay signed radial witnesses on the actual peg and seated socket. Coordinates
are display/world mm; plate-to-display mappings are the issued rigid transforms.
Bounds use over/under polygonal strand envelopes. A sparse pass is not certification.
"""
import hashlib,io,json,sys,zipfile,math
from pathlib import Path
import numpy as np
import shapely as sh
import trimesh
from scipy.spatial.transform import Rotation
from coupon_paths import parse_gcode
from display_balance import run as balance

def sha(b):return hashlib.sha256(b).hexdigest()
def jd(p):return json.loads(p.read_bytes())
def native(x):
    if isinstance(x,np.generic):return x.item()
    if isinstance(x,np.ndarray):return x.tolist()
    raise TypeError(type(x))
def T(r=None,t=None):
    a=np.eye(4)
    if r is not None:a[:3,:3]=r
    if t is not None:a[:3,3]=t
    return a
class Stock:
    def __init__(self,a,b,w,e,zt,h,line,bed):
        # Restrict to the peg and its surrounding socket, including contacts
        # under an intentional XY offset. No fitting to measured path clouds.
        corners=np.array([[x,y,z,1] for x in (88.,103.) for y in (-7.,7.) for z in (29.,38.)])@bed.T
        low=corners[:,:3].min(axis=0);high=corners[:,:3].max(axis=0)
        mask=(np.minimum(a,b)-w[:,None]/2-e[:,None]<=high[:2]).all(axis=1)&(np.maximum(a,b)+w[:,None]/2+e[:,None]>=low[:2]).all(axis=1)&(zt>=low[2])&(zt-h<=high[2])
        self.bed=bed;self.line=line[mask];self.lo=zt[mask]-h[mask];self.hi=zt[mask]
        xy=sh.linestrings(np.stack((a[mask],b[mask]),axis=1));self.tree=[]
        for width in ((w[mask]/2-e[mask]).clip(0), (w[mask]/2+e[mask])/math.cos(math.pi/64)):
            shapes=sh.buffer(xy,width,quad_segs=16);self.tree.append((sh.STRtree(shapes),shapes))
    def hit(self,org,d,outer,l=0.,u=7.):
        orig=(self.bed@[*org,1])[:3];vec=self.bed[:3,:3]@d
        planar=np.linalg.norm(vec[:2])>1e-8
        path=sh.LineString([orig[:2]+l*vec[:2],orig[:2]+u*vec[:2]]) if planar else sh.Point(orig[:2])
        tree,shapes=self.tree[outer];ids=tree.query(path,predicate="intersects");ans=[]
        if not len(ids):return ans
        if abs(vec[2])<1e-8:
            ids=ids[(self.lo[ids]<orig[2]+1e-8)&(self.hi[ids]>orig[2]-1e-8)]
        for i in ids:
            lim=sorted(((self.lo[i]-orig[2])/vec[2],(self.hi[i]-orig[2])/vec[2])) if abs(vec[2])>1e-8 else (l,u)
            a,b=max(l,lim[0]),min(u,lim[1])
            if a>b:continue
            if planar:
                p=sh.get_coordinates(shapes[i].intersection(path))
                if not len(p):continue
                ts=(p-orig[:2])@vec[:2]/(vec[:2]@vec[:2])
                a=max(a,min(ts));b=min(b,max(ts))
            if b>=a:ans.append((a,b,int(self.line[i])))
        return ans
def stand_data(run,cache):
    meta=jd(cache.with_suffix(".json"));assert sha(cache.read_bytes())==meta["cache_sha256"]
    with zipfile.ZipFile(run/"airframe/Exterior-trial.3mf") as f:assert sha(f.read(meta["gcode_member"]))==meta["gcode_sha256"]
    g=dict(np.load(cache));lay=jd(run/"airframe/layout.json")["groups"];spec=jd(run/"installation/stand.json")
    tf=np.array(spec["display_matrix"]);hs=[]
    for i,n in enumerate(g["owner_names"]):
        m=g["owner"]==i;r=lay[str(n)];hs.append(Stock(*(g[k][m] for k in ("a","b","width","arcerr","z","h","line")),T(Rotation.from_euler("xyz",r["rotation"],degrees=True).as_matrix(),r["offset"])@np.linalg.inv(tf)))
    stand=run/"stand";f=stand/"Stand-1.3mf"
    with zipfile.ZipFile(f) as z:raw=z.read("Metadata/plate_1.gcode")
    chk=jd(stand/"paths.json");assert sha(raw)==chk["rows"][0]["gcode_sha256"]==chk["rows"][1]["gcode_sha256"]
    layers,_=parse_gcode(io.StringIO(raw.decode()));rows=[];islands=[];prev=None;support=0
    for ly in layers:
        bs=[b for b in ly.beads if not b.auxiliary and b.path.geom_type=="LineString"]
        support+=sum("support" in b.feature.lower() for b in ly.beads)
        if not bs:continue
        polys=sh.buffer(np.array([b.path for b in bs],dtype=object),np.array([max(.000001,b.radius-b.error) for b in bs]),quad_segs=8)
        stock=sh.union_all(polys)
        if prev is not None:
            for p in sh.get_parts(stock):
                if p.area>.001 and not p.intersects(prev):islands.append((ly.z,p.area))
        prev=stock
        if ly.z<28:continue
        for b in bs:
            xy=np.asarray(b.path.coords)
            rows.extend([(*a,*p,2*b.radius,b.error,ly.z,b.height,b.line) for a,p in zip(xy,xy[1:])])
    a=np.array(rows)
    sp=trimesh.load(run/"installation/stl/Stand.stl");off=128-sp.bounds.mean(axis=0)[:2]
    peg=Stock(a[:,:2],a[:,2:4],*(a[:,k] for k in range(4,9)),T(t=[*off,0]))
    return hs,peg,dict(floating_disconnected_layer_islands=islands,support_tagged_moves=support,scope="successive component support, not all overhang/bridge anchors")
def radial_gaps(hs,peg):
    rows=[]
    for z in np.arange(30.65,36.281,.12):
        for xx,yy,dx,dy in [(0,y,s,0) for y in (-.7,.3,.7) for s in (-1,1)]+[(x,0,0,s) for x in (-1.9,-1.,.5,1.9) for s in (-1,1)]+[(1.9,-.6,2**-.5,-2**-.5)]:
            c=np.array([95.5+xx,yy,z]);v=np.array([dx,dy,0]);bounds=[]
            for outer in (False,True):
                ph=peg.hit(c,v,outer);hh=[q for host in hs for q in host.hit(c,v,outer)]
                if not ph or not hh:break
                p=max(ph,key=lambda t:t[1]);h=min(hh,key=lambda t:t[0])
                bounds.append(dict(gap=h[0]-p[1],peg_line=p[2],skin_line=h[2],peg_t=p[1],skin_t=h[0]))
            rows.append(dict(origin=c,direction=v,inner_outer=bounds))
    complete=[r for r in rows if len(r["inner_outer"])==2]
    assert complete
    # Expanding both strands shrinks the gap, so the outer stock gives
    # the lower clearance bound and inner stock gives the upper bound.
    worst=min(complete,key=lambda r:r["inner_outer"][1]["gap"])
    largest=max(complete,key=lambda r:r["inner_outer"][0]["gap"])
    # Misalign peg only, along the limiting side, relative to the same host;
    # exact translation along the ray subtracts .30 from both bounds.
    ctrl=worst["inner_outer"][0]["gap"]-.30
    rec=dict(complete=len(complete),requested=len(rows),min_upper_witness=worst,max_lower_witness=largest,
             too_tight=sum(r["inner_outer"][1]["gap"]<.15 for r in complete),
             too_loose=sum(r["inner_outer"][0]["gap"]>.25 for r in complete),
             offset_control=.30,control_upper_gap=ctrl,rows=rows)
    assert ctrl<.15
    return rec

def run(run,cache,out):
    hs,peg,supp=stand_data(run,cache)
    rec=dict(support=supp,**radial_gaps(hs,peg))
    out.mkdir(exist_ok=False,parents=True)
    (out/"socket.json").write_text(json.dumps(rec,indent=1,default=native)+"\n")
    balance(run/"airframe",run/"installation",run/"stand",out/"balance.json")
    print("socket",rec["complete"],rec["requested"],rec["min_upper_witness"],rec["max_lower_witness"],"too tight/loose",rec["too_tight"],rec["too_loose"],"offset control",rec["control_upper_gap"],"support",supp)
if __name__=="__main__":run(*(Path(x) for x in sys.argv[1:]))
