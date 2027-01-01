"""L8a: V1 first/apron screen, V2 paid-move envelope and arclength.

The A1 reader derives width separately for each paid move from E,
distance and its own height (reported width for sub-.020 mm moves).
Do not apply another command's radius to either end of a long road.
"""
import numpy as np
import shapely as sh
from scipy import ndimage as nd
from shapely.ops import substring


def merge(spans):
    joined = []
    for lo,hi in sorted(spans):
        if not joined or joined[-1][1]<lo-1.e-6:
            joined.append([lo,hi])
        else:
            joined[-1][1] = max(hi,joined[-1][1])
    return joined


def longest(spans):
    return max((hi-lo for lo,hi in merge(spans)),default=0.)


def nearby(s,ids,box):
    a = s.bounds[ids]
    return ids[(a[:,2:]>=box[0]).all(1)&(a[:,:2]<=box[1]).all(1)]


def width(s,ids,flow=1.):
    v = s.v[ids]
    dist = np.linalg.norm(v[:,1]-v[:,0],axis=1)
    height = s.r["h"][ids]
    assert np.all(height>0.) and np.all(dist>0.)
    r = np.pi*.875**2*s.r["e"][ids]*flow/(dist*height)+height*(1-np.pi/4)
    w = np.clip(np.where(dist>.020,r,s.r["shop_width"][ids]),.05,2.)
    if flow==1.:
        np.testing.assert_allclose(w,s.r["width"][ids],rtol=1.e-8)
    return w/2


def segments(s,ids):
    vv = s.v[ids]
    axis = sh.LineString(np.r_[vv[:1,0],vv[:,1]])
    length = np.linalg.norm(vv[:,1]-vv[:,0],axis=1)
    arc = np.r_[0.,np.cumsum(length)]
    assert abs(arc[-1]-axis.length)<.003
    return axis,arc


def intervals(D,s,ids,start=0.,end=np.inf,flow=1.,missing=False,cut=None):
    """Only join adjacent unbacked portions, in travel order. The
    previous solid and eligible near supports are themselves unions
    of unequal, local-radius capsules. Never bridge a gap in backing
    with a scalar maximum, or use the current model layer as backing.
    """
    axis,arc = segments(s,ids)
    top = s.z[ids[0]]
    assert np.all(s.z[ids]==top)
    radius = width(s,ids,flow)
    index = np.searchsorted(s.levels,top)
    prior = s.sets[s.levels[index-1]] if index else np.array([],int)
    box = np.array(axis.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
    prev = nearby(s,prior,box)
    support = {}
    runs = []
    for i,u in enumerate(ids):
        a,b = max(start,arc[i]),min(end,arc[i+1])
        if b-a<1.e-8:
            continue
        ln = sh.LineString(s.v[u])
        bottom = round(float(top-s.r["h"][u]),5)
        if bottom not in support:
            support[bottom] = nearby(s,s.support_ids(bottom),box)
        bb = np.array(ln.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
        under = np.r_[prev,support[bottom]]
        if missing:
            cover = sh.Polygon()
        elif cut is not None:
            # Remove the physical mat BEFORE expanding by the test
            # road's radius. Nothing is removed from the printed road.
            mat = under[s.z[under]==.50]
            rest = under[s.z[under]!=.50]
            plane = s.cap(mat,bb).difference(cut)
            cover = plane.buffer(radius[i],quad_segs=24).union(s.cap(rest,bb,radius[i]))
        else:
            cover = s.cap(under,bb,radius[i])
        for free in D.components(ln.difference(cover)):
            x,y = sorted(ln.project(sh.Point(p))+arc[i] for p in (free.coords[0],free.coords[-1]))
            if min(y,b)>max(x,a):
                runs.append((max(x,a),min(y,b)))
    return merge(runs)


def local_change(D,old,s,ids,lo,hi):
    """Independent same-course backing/missing test on each piece.
    Same-XY *first* occupation is checked as well, for changed grids.
    No part of a later road is used to fill an earlier gap.
    """
    axis,arc = segments(s,ids)
    z = s.z[ids[0]]
    bb = np.array(axis.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
    idx = np.flatnonzero((old.bounds[:,2:]>=bb[0]).all(1)&(old.bounds[:,:2]<=bb[1]).all(1)
                         &old.m&(old.z<=z+.48))
    tag = old.z[idx]
    lookup = {}
    levels = dict(first=np.unique(tag),near=np.unique(tag[tag>=max(.75,z-.55)]),same=[z])
    added,unseen = ({k:[] for k in levels} for _ in range(2))
    for j,u in enumerate(ids):
        if arc[j+1]<=lo or arc[j]>=hi:
            continue
        ln = sh.LineString(s.v[u])
        window = np.array(ln.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
        under = {}
        def record(dest,portion):
            for g in D.components(portion):
                dest.append(sorted(ln.project(sh.Point(p))+arc[j] for p in (g.coords[0],g.coords[-1])))
        for name,grid in levels.items():
            left = substring(ln,max(0.,lo-arc[j]),min(ln.length,hi-arc[j]))
            for level in grid:
                if left.length<1.e-7:
                    break
                if level not in lookup:
                    lookup[level] = old.cap(idx[tag==level],bb)
                footprint = lookup[level]
                part = left.intersection(footprint)
                if part.length<1.e-7:
                    continue
                if level not in under:
                    under[level] = old.backing(level,window,s.rad[u])
                record(added[name],part.intersection(under[level]))
                left = left.difference(footprint)
            record(unseen[name],left)
    return {k:dict(now_new=longest(added[k]),unmatched=longest(unseen[k])) for k in levels}


def screen(D,key,original=False):
    """V1-diff raster selection: .090 cells, <=.040 axis sampling.
    The raster only selects candidates. All spans use exact clipping.
    """
    P,q = D.P,D.q
    s = D.Stream(key)
    old = D.Stream(key,True)
    k = P.data(key)
    R,T = np.array(k["rot"])[:2,:2],np.array(k["offset"][:2])
    r = s.r
    step = .09
    extent = s.v[s.m].reshape(-1,2)
    lo = step*np.floor((extent.min(0)-1.3)/step)
    shape = tuple(np.ceil((extent.max(0)+1.3-lo)/step).astype(int)[::-1])
    seen = np.zeros(shape,bool)
    outside = np.ones(shape,bool)
    last = np.zeros(shape,bool)
    supz = np.full(shape,-1000,np.int32)
    raw = s.v.reshape(-1,4)
    axes = q.axes(s.t)
    tag = {"P1":"Fore","P2":"Aft","PB-C36":"Coupon36","PC-T":"TailconeCoupon"}[key]
    full = []
    count = 0
    for z in sorted(set(s.sets)|set(s.sup)):
        if z in s.sets:
            ii = s.sets[z]
            paid = q.stamp(raw,ii,s.rad,shape,step,lo)
            vis = np.isin(s.role[ii],q.VIS)
            face = q.stamp(raw,ii[vis],s.rad,shape,step,lo)
            wall = np.isin(s.role[ii[vis]],("Outer wall","Overhang wall"))
            g0 = ii[vis]
            xy = s.v[g0]
            lens = np.linalg.norm(xy[:,1]-xy[:,0],axis=1)
            ns = np.maximum(1,np.ceil(lens/.04).astype(int))
            ends = np.cumsum(ns)
            start = ends-ns
            ix = np.repeat(np.arange(len(g0)),ns)
            f = (np.arange(len(ix))-start[ix]+.5)/ns[ix]
            pts = xy[ix,0]+(xy[ix,1]-xy[ix,0])*f[:,None]
            ir,ic = q.cells(pts,shape,step,lo)
            bottom = z-r["h"][g0[ix]]
            first = ~seen[ir,ic]
            prior = supz[ir,ic]
            good = first|((face[ir,ic]&outside[ir,ic]|wall[ix])&~last[ir,ic])
            good &= (bottom>.001)&((prior<np.rint((bottom-.2501)*1000))|(prior>np.rint(bottom*1000)))
            starts = np.r_[True,(np.linalg.norm(xy[1:,0]-xy[:-1,1],axis=1)>.00201)|
                           (axes[r["line"][g0[1:]]]!=axes[r["line"][g0[:-1]]])|
                           (np.diff(g0)!=1)|(s.role[g0[1:]]!=s.role[g0[:-1]])]
            marks = np.r_[start[starts],ends[-1]] if len(ends) else [0]
            ac = np.r_[0.,np.cumsum(lens[ix]/ns[ix])]
            for a,b in zip(marks[:-1],marks[1:]):
                if ac[b]-ac[a]<4.8 or not good[a:b].any():
                    continue
                gu = good[a:b]
                for run in D.chunks(gu|nd.binary_closing(gu,structure=np.ones(7,bool))):
                    u,t = a+run[0],a+run[-1]+1
                    if ac[t]-ac[u]<4.75:
                        continue
                    ids = g0[ix[u]:ix[t-1]+1]
                    axis,arc = segments(s,ids)
                    a0 = ac[u]-ac[start[ix[u]]]
                    left = max(0.,a0-.12)
                    right = min(axis.length,a0+ac[t]-ac[u]+.12)
                    if right-left<4.80:
                        continue
                    count += 1
                    for x,y in intervals(D,s,ids,left,right):
                        if y-x<4.80:
                            continue
                        line = substring(axis,x,y)
                        mid = np.array(line.interpolate(.5,normalized=True).coords[0])
                        tx,ty = (mid-T)@R if key in ("P1","P2") else mid
                        ns0,tab = P.zones(tag,key,np.array([[tx]]),np.array([[ty]]),z,True)
                        region = tab[int(ns0[0,0])]
                        labels = [int(r["line"][ids[j]]) for j in (0,-1)]
                        delta = {}
                        if not original and "Hidden" not in region and "Excluded" not in region:
                            delta = local_change(D,old,s,ids,x,y)
                        full.append(dict(z=z,role=s.role[ids[0]],region=region,length=line.length,
                                         coords=(np.array(line.coords)-T)@R,lines=labels,
                                         first_frac=float(first[u:t].mean()),**delta))
            seen |= paid
            last = q.stamp(raw,ii,s.rad+.45,shape,step,lo)
            v = xy.reshape(-1,2) if vis.all() else s.v[ii].reshape(-1,2)
            mn = np.maximum(0,np.floor((v.min(0)-lo)/step).astype(int)-8)
            mx = np.minimum(shape[::-1],np.ceil((v.max(0)-lo)/step).astype(int)+9)
            sl = np.s_[mn[1]:mx[1],mn[0]:mx[0]]
            outside.fill(True)
            outside[sl] = ~nd.binary_fill_holes(nd.binary_closing(paid[sl],iterations=1)|paid[sl])
        if z in s.sup:
            mark = q.stamp(raw,s.sup[z],s.rad+.075,shape,step,lo)
            supz[mark] = round(z*1000)
    full.sort(key=lambda d:-d["length"])
    P.q.dump(P.OUT/f"{key}-all-long.json",dict(sha=s.a["sha"],stat=dict(exact_queries=count),roads=full))
