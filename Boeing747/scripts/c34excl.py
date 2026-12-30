"""C34 support exclusion on live, E-width beads; measurements in mm."""
import json
from pathlib import Path
import sys

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import ConvexHull
import trimesh

import c34slice as S
import c30paths as P
import c31geo as C
import c31stand as D
import c33root as R


def supports(r):
    return (P.feat_mask(r, P.SUPPORT_FEATS) & (r["ztop"]>0)
            & (np.hypot(r["x1"]-r["x0"],r["y1"]-r["y0"])>1e-5))


def lines(r,idx):
    return np.stack([np.c_[r["x"+i][idx],r["y"+i][idx]] for i in "01"],axis=1)


def colour(r,k):
    expected = {1:0,3:2}[k]
    active = r["tool"][supports(r)]
    def correct(tools):
        return len(tools)>0 and np.all(tools==expected)
    assert len(active)
    wrong = active.copy()
    wrong[0] = (expected+1)%4
    assert not correct(wrong)
    ok = bool(correct(active))
    print(f'GATE P{k} support colour {"PASS" if ok else "FAIL"} {len(active)} roads T{expected}; '
          "NEGATIVE CONTROL OK wrong first road")
    return dict(ok=ok,count=len(active),expected=expected)


def fore_mesh():
    return trimesh.util.concatenate([trimesh.load(S.ROOT/"stl"/p["stl"], process=False)
                                     for p in S.GEO["parts"][S.FORE]])


def voids(fore):
    # Broad phase: the installation cutters start several mm OUTSIDE the
    # aircraft. Keep the sloping portion for a bead-by-bead test below.
    t,n = fore.triangles,fore.face_normals
    for name in S.G.UNITS:
        v = C.socket_cut(name)[0]
        b = np.array(v.bounding_box())
        side = np.all((t[:,:,:2]>=b[:2]-.001)&(t[:,:,:2]<=b[3:5]+.001),axis=(1,2))
        wall = side & (t[:,:,2].min(1)<b[5]+.001) & (abs(n[:,2])<1e-3)
        yield name,v.trim_by_plane((0.,0.,1.),float(t[wall,:,2].min()))
    stand = S.GEO["stand31"]
    a = (t-stand["pivot"])@D.RQ
    rim = ((abs(a[:,:,0])<4.5).all(1)&(abs(a[:,:,1])<4).all(1)
           &(a[:,:,2].max(1)<stand["socket_q"][2]+.001)
           &(a[:,:,2].min(1)<stand["socket_q"][1]+.001)&(abs((n@D.RQ)[:,2])<.5))
    v = D.T.post(D.socket(),stand["pivot"])
    yield "Stand",v.trim_by_plane((0.,0.,1.),float(t[rim,:,2].min()))
    for hand,sign in zip(("L","R"),(-1,1)):
        tr = np.c_[R.ROT,R.TRANS]
        tr[1,:] *= sign
        slot = S.G.union([S.G.box(*bounds).transform(tr) for bounds in (R.SLOT,R.MOUTH)])
        yield "Mortise_"+hand,slot.trim_by_plane((0.,-sign,0.),-66.)


def rim_clearance(name,fore,xy,rad,hi):
    """Prove a full capsule below the sloping belly, not just below one rim point.

    Project *every* STL triangle whose XY box overlaps the old or new shoulder.
    Each lower YZ hull edge supports the complete set. Its minimum over a
    capsule occurs at an endpoint +/- the radius. Only discard a witness
    when even this conservative lower bound is strictly above its top.
    """
    new,old,_ = C.socket_cut(name)
    b = np.array((new+old).bounding_box())
    t = fore.triangles
    near = np.all((t[:,:,:2].max(1)>=b[:2]-.002)&(t[:,:,:2].min(1)<=b[3:5]+.002),axis=1)
    points = t[near,:,1:].reshape(-1,2)
    edges = ConvexHull(points).equations
    a,c,d = edges[edges[:,1]<-1e-6].T
    slope,offset = -a/c,-d/c
    assert np.all(points[:,0,None]*slope+offset<=points[:,1,None]+1.e-7)
    lower = (xy[:,:,1,None]*slope+offset).min(1)-rad[:,None]*abs(slope)
    return lower.max(1)-hi


def intrusions(solid,xy,rad,lo,hi):
    """Distance to the projected cutter *within* each bead's Z slab."""
    b = np.array(solid.bounding_box())
    near = ((hi>b[2])&(lo<b[5])&np.all((xy.max(1)+rad[:,None]>=b[:2])&
                                        (xy.min(1)-rad[:,None]<=b[3:5]),axis=1))
    idx = np.flatnonzero(near)
    hits = []
    for z in np.unique(hi[idx]):
        top = idx[hi[idx]==z]
        for bottom in np.unique(lo[top]):
            j = top[lo[top]==bottom]
            slab = solid.trim_by_plane((0.,0.,1.),float(bottom)).trim_by_plane((0.,0.,-1.),float(-z))
            if slab.is_empty():
                continue
            v,f = S.G.mesh_arrays(slab)
            faces = sh.polygons(v[f,:2])
            area = sh.union_all(faces[sh.area(faces)>0])
            d = sh.distance(sh.linestrings(xy[j]),area)
            hits += j[d<rad[j]].tolist()
    return hits


def p1(r,inpart=True):
    rot,off = S.frame(S.FORE)
    q = supports(r)
    xy = (lines(r,q)-off[:2])@rot[:2,:2]
    hi,rad = r["ztop"][q]-.74-off[2], r["w"][q]/2
    lo = hi-r["h"][q]
    bad = {}
    fore = fore_mesh()
    for n,v in voids(fore):
        hits = intrusions(v,xy,rad,lo,hi)
        detail = dict(broad=len(hits))
        if inpart and n in S.B.MAINS:
            detail["highest_broad_z"] = float(hi[hits].max()) if hits else None
            v = S.B.wing_inpart(n,fore.vertices)
            detail["bottom"] = v.bounding_box()[2]
            hits = intrusions(v,xy,rad,lo,hi)
        if n.endswith("_Body") and hits:
            clear = rim_clearance(n,fore,xy[hits],rad[hits],hi[hits])
            detail["below_skin"] = [(int(r["line"][q][i]),float(c)) for i,c in zip(hits,clear) if c>0]
            hits = [i for i,c in zip(hits,clear) if c<=0]
        if n.endswith(("_Wing","_Body")):
            shelf = np.unique(S.G.mesh_arrays(C.socket_cut(n)[0])[0][:,2])[1]
            detail["entirely_above_shoulder_z"] = int((lo[hits]>=shelf).sum())
            b = np.array(v.bounding_box())
            x,y = (b[:2]+b[3:5])/2
            fake = np.array([[[x-.5,y],[x+.5,y]]])
            top = np.array([b[5]-.2])
            assert intrusions(v,fake,np.array([.21]),top-.24,top)==[0]
            assert rim_clearance(n,fore,fake,np.array([.21]),top)[0]<0
        bad[n] = dict(**detail,count=len(hits),lines=r["line"][q][hits][:10].tolist(),
                      z_bounds=[float(hi[hits].min()),float(hi[hits].max())] if hits else [])
        if n=="Mortise_L":
            neg = intrusions(v,np.concatenate([xy,[[[185.,-63.],[190.,-63.]]]]),
                             np.r_[rad,.21],np.r_[lo,28.76],np.r_[hi,29.])
            assert len(neg)==len(hits)+1 and len(xy) in neg
    ok = len(bad)==8 and not any(a["count"] for a in bad.values())
    print("GATE G-EXCL P1", "PASS" if ok else "FAIL", {n:a["count"] for n,a in bad.items()},
          "NEGATIVE CONTROL OK L mortise +1 road; buried road in each main socket")
    return dict(ok=ok,voids=bad,negative="one L mortise road")


def connectivity(lines_,radii,z,h):
    # Exact XY segment distances (no buffer polygon chord error), including
    # layer-to-layer connectivity, not just a collapsed plan union.
    i,j = sh.STRtree(lines_).query(lines_,predicate="dwithin",distance=2*radii.max())
    hit = ((z[i]>=z[j]-h[j]-1e-7)&(z[j]>=z[i]-h[i]-1e-7)&
           (sh.distance(lines_[i],lines_[j])<radii[i]+radii[j]))
    graph = coo_matrix((np.ones(hit.sum()),(i[hit],j[hit])),shape=(len(z),len(z)))
    return connected_components(graph,directed=False)[0]


def gap(a,rad,b,r):
    return sh.distance(a[:,None],b[None,:])-rad[:,None]-r[None,:]


def wall_fault(walls,radius,seed,target=.25):
    # Put a new 0.40 road at a ruled edge-to-edge gap to a deposited wall.
    d = sh.distance(seed,walls)-radius
    assert d.max()>.75
    spot = int(np.argmin(d))
    path = sh.shortest_line(walls[spot],seed)
    p,t = np.array(path.coords)
    assert d.min()>.75
    u = (t-p)/np.linalg.norm(t-p)
    fault = sh.LineString([p+u*(radius[spot]+d0) for d0 in (target+.2,target+.5)])
    dist = gap(np.array([fault]),np.array([.2]),walls,radius).min()
    assert abs(dist-target)<1e-6
    return fault,float(dist)


def seat(r,name,l2=False,fallback=False):
    rot,off = S.frame(name)
    own = r["obj"]==next(i for i,n in r["names"].items() if n==name)
    q = own&supports(r)
    m = own&~P.feat_mask(r,P.SKIP_TEST)
    assert q.any()
    xy,rad = lines(r,q),r["w"][q]/2
    z,h = r["ztop"][q],r["h"][q]
    line = sh.linestrings(xy)
    n = connectivity(line,rad,z,h)
    yl,yr = (-78.4,-72.8) if name=="Wing_L" else (72.8,78.4)
    def limits(xy,z,h,rad):
        hi = (np.concatenate([xy,np.broadcast_to(z[:,None,None],(*xy.shape[:2],1))],axis=2)-off)@rot
        lo = hi-h[:,None,None]*rot[2,:]
        reach = rad[:,None]*np.linalg.norm(rot[:2],axis=0)
        lower = np.minimum(lo.min(1),hi.min(1))-reach
        upper = np.maximum(lo.max(1),hi.max(1))+reach
        beyond = np.maximum([180.,yl]-lower[:,:2],upper[:,:2]-[193.,yr]).max(1)
        return lower,upper,beyond
    lower,upper,beyond = limits(xy,z,h,rad)
    out = beyond>0
    air = 29.14-upper[:,2]
    ztable = []
    for zz in np.unique(z):
        a = z==zz
        near = np.flatnonzero(m&(r["ztop"]==zz))
        ab = lines(r,near)
        # Broad phase outside the pad plus 3 mm cannot control this gap.
        sel = np.all((ab.max(1)>xy[a].min((0,1))-3)&(ab.min(1)<xy[a].max((0,1))+3),axis=1)
        j = near[sel]
        walls = sh.linestrings(ab[sel])
        radius = r["w"][j]/2
        d = gap(line[a],rad[a],walls,radius)
        u,v = np.unravel_index(d.argmin(),d.shape)
        ztable.append(dict(z=float(zz),wall=float(d[u,v]),air=float(air[a].min()),
                           out=int(out[a].sum()),lines=[int(r["line"][q][a][u]),int(r["line"][j[v]])]))
        if zz==.2:
            seed = sh.Point(xy[a].mean((0,1)))
            fault,neg = wall_fault(walls,radius,seed,.05 if l2 else .25)
            edited = gap(np.r_[line[a],np.array([fault])],np.r_[rad[a],.2],walls,radius)
            assert edited[-1].min()<(.10 if l2 else .30)
    wall = min(row["wall"] for row in ztable)
    if l2:
        # Test entire escaped capsules, not just their centres or the portion
        # beyond the box. Include every object in the two following courses.
        sub = np.flatnonzero(~P.feat_mask(r,P.SKIP_TEST)&np.isin(r["ztop"],(.44,.68)))
        cover = sh.linestrings(lines(r,sub))
        def beneath(paths,radii):
            if not len(paths):
                return np.zeros(0,dtype=bool)
            return (gap(paths,radii,cover,r["w"][sub]/2)<0).any(1)
        first = z==.20
        escaped = first&out
        hits = beneath(line[escaped],rad[escaped])
        near = np.argsort(sh.distance(cover,sh.Point(xy[first].mean((0,1)))))
        ids = sub[near[r["ztop"][sub[near]]==.44]]
        fake = lines(r,ids)
        fault_out = limits(fake,np.full(len(ids),.2),np.full(len(ids),.2),np.full(len(ids),.20))[2]
        j = np.flatnonzero((fault_out>0)&(fault_out<=2.))[0]
        assert beneath(sh.linestrings(fake[[j]]),np.array([.20]))[0]
        k = int(air.argmin())
        fake_z = z[[k]]+(air[k]-.14)/rot[2,2]
        wrong_air = 29.14-limits(xy[[k]],fake_z,h[[k]],rad[[k]])[1][0,2]
        assert abs(wrong_air-.14)<1.e-7 and wrong_air<.18
        assert connectivity(np.r_[line,np.array([sh.LineString([(-2.,0.),(-1.,0.)])])],
                            np.r_[rad,.20],np.r_[z,.20],np.r_[h,.20])>1
        high = (beyond>.20)&(~first|fallback)
        tests = dict(a=n==1 and set(r["tool"][q])=={2},b=not high.any(),
                     c=bool(beyond[first].max()<=2 and not hits.any()),d=wall>=.10,e=bool(air.min()>=.18))
        print(f"GATE G-EXCL-P3' {name} {tests} above out {high.sum()} first out {escaped.sum()} "
              f"max {beyond[first].max():.6f} under skin {hits.sum()} wall {wall:.6f} air {air.min():.6f}; "
              f"NEGATIVE CONTROL OK loose pad, Z.20 under L{r['line'][ids[j]]}, wall {neg:.3f}, roof {wrong_air:.3f}")
        return dict(ok=all(tests.values()),tests=tests,wall=wall,air=float(air.min()),bodies=int(n),
                    high=int(high.sum()),outside=int(escaped.sum()),max_escape=float(beyond[first].max()),
                    overlap=int(hits.sum()),lines=r["line"][q][escaped][hits].tolist(),layers=ztable)
    ok = (not out.any() and wall>=.30 and air.min()>=.20 and n==1 and set(r["tool"][q])=={2})
    print(f'GATE G-EXCL P3 {name} {"PASS" if ok else "FAIL"} footprint outside {out.sum()}/{q.sum()} '
          f'XY {wall:.6f} air {air.min():.6f} pads {n} / NEGATIVE CONTROL OK wall {neg:.6f}')
    return dict(ok=bool(ok),wall=wall,air=float(air.min()),bodies=int(n),outside=int(out.sum()),
                bounds=[lower.min(0).tolist(),upper.max(0).tolist()],layers=ztable,neg=neg)


def p3(r,l2=False,fallback=False):
    ids = [i for i,n in r["names"].items() if n in S.WINGS]
    active = r["obj"][supports(r)]
    extra = int((~np.isin(active,ids)).sum())
    assert not np.isin(np.r_[active,-1000000],ids).all()
    print(f"GATE P3 non-wing support roads {extra}; NEGATIVE CONTROL OK unassigned support")
    cases = {w:seat(r,w,l2,fallback) for w in S.WINGS}
    return dict(ok=not extra and all(q["ok"] for q in cases.values()),other=extra,**cases)


if __name__ == "__main__":
    passed = True
    for d in map(Path,sys.argv[1:]):
        k = int(d.name[1])
        r = P.load(d/f"p{k}.gcode.3mf",k)
        report = p1(r) if k==1 else p3(r,True,True)
        report["colour"] = colour(r,k)
        report["sha256"] = S.sha(r["gcode"].encode())
        assert report["sha256"]==json.loads((d/"cost.json").read_text())["sha256"]
        passed &= report["ok"] and report["colour"]["ok"]
        (d/"excl.json").write_text(json.dumps(report,indent=1))
    sys.exit(not passed)
