"""Condition the N5 body slots for float32 packing (old scale, 2^-16 grid): bounded 40 nm simplify per slot, then the
kit-11 shared-graph edge contraction (c3_h2_partition.make: an edge is contracted for all material sheets or none,
travel cap, non-flip checked). Used by n5_body.finish; standalone: n5_condition.py STAGE_OLD_DIR"""
import sys, time
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent)]
sys.path.append(str(Path(__file__).resolve().parents[1]))  # repo AirbusA380/scripts helpers
import numpy as np, manifold3d as md
import c3_detail as D
from c3_h2_partition import make


def condition(slots, simplify=.00004, cap=.0016, passes=4):
    """simplify once, then repeat the shared-graph contraction until no edge contracts (<= passes x 10 rounds)"""
    res, rep = condition1(slots, simplify, cap)
    for k in range(1, passes):
        if not rep["contract"]["rounds"] or not rep["contract"]["rounds"][-1].get("contracted"):
            break
        res, r2 = condition1(res, 0, cap)
        rep[f"pass{k+1}"] = [(r.get("contracted"), r.get("candidates")) for r in r2["contract"]["rounds"]]
        rep["contract"] = r2["contract"]
    for sl in range(1, len(res)+1):
        rep[f"slot{sl}"] = dict(tris=res[sl-1].num_tri(), dvol_old=res[sl-1].volume()-slots[sl-1].volume())
    return res, rep


def condition1(slots, simplify=.00004, cap=.0016):
    rep = {}
    S = []
    for i, m in enumerate(slots, 1):
        r = m.simplify(simplify) if simplify else m
        rep[f"simplify{i}"] = dict(before=m.num_tri(), after=r.num_tri(), dvol_old=r.volume()-m.volume())
        S.append(r)
    v0, f0 = zip(*[D.arr(m) for m in S])
    f0 = [np.asarray(f, np.int64) for f in f0]
    q0 = [np.zeros(len(f), bool) for f in f0]
    out, indexed, log = make(list(v0), f0, q0, np.zeros(3), 1, cap=cap)
    rep["contract"] = dict(rounds=log["rounds"], travel=log["largest_travel_mm"])
    res = []
    for sl in range(1, len(S)+1):
        for v, f, _ in (out[sl], indexed[sl]):
            m = md.Manifold(md.Mesh64(np.ascontiguousarray(v, float), np.ascontiguousarray(f, "u8")))
            if m.status() == md.Error.NoError:
                break
        if m.status() != md.Error.NoError:
            raise ValueError(("conditioned slot not manifold", sl, m.status()))
        rep[f"slot{sl}"] = dict(tris=m.num_tri(), dvol_old=m.volume()-slots[sl-1].volume())
        res.append(m)
    return res, rep


if __name__ == "__main__":
    from c2_geometry import array_mesh
    d = Path(sys.argv[1]); t = time.time()
    sl = [array_mesh(d/f"slot{k}.npz") for k in "1234"]
    res, rep = condition(sl, simplify=float(sys.argv[2]) if len(sys.argv) > 2 else .00004)
    print({k: v for k, v in rep.items() if k != "contract" and not k.startswith("simpl")}, "rounds", [(r.get("contracted"), r.get("candidates")) for r in rep["contract"]["rounds"]], round(time.time()-t, 1), flush=True)
    meshes = [(lambda a: (a[0], a[1].astype("u8")))(D.arr(m)) for m in res]
    bad = []; D.shared_float32(meshes, grid=2.**-16, bad=bad)
    print("last rejects", rep["contract"]["rounds"][-1].get("rejected"), flush=True)
    b = np.array(bad).reshape(-1, 3)*1.4546
    print("bad points after conditioning", len(bad), "X hist new", np.histogram(b[:, 0], bins=[0, 10, 20, 30, 60, 100, 140, 170, 200, 300])[0].tolist(), flush=True)
    np.save(d/"../bad-after-condition.npy", b)
    meshes, repair = D.n2_pack_repair(meshes, lambda V: np.ones(len(V), bool), rounds=6, cap=.02)
    print("repair", [(r.get("flipped_or_crossing_points"), r.get("crossing_pairs")) for r in repair], flush=True)
    packed, rounding = D.shared_float32(meshes, grid=2.**-16)
    print("PACK OK", flush=True)


def flip_caps(meshes,grid=2.**-16,rounds=4):
    """Cap slivers (apex on the long edge, ~1e-5 mm high) invert under grid rounding and cannot be fixed by
    short-edge collapse. Flip their longest edge (geometry moves <= the sliver height). Same edge in every slot."""
    import c3_detail as D
    log=[]
    for r in range(rounds):
        bad=[];D.shared_float32(meshes,grid=grid,bad=bad)
        if not bad:break
        B=np.round(np.array(bad).reshape(-1,3,3),11);keys={tuple(map(tuple,np.sort(t,axis=0))) for t in B}
        bad_tris=[{tuple(p) for p in t} for t in B];flips=0;out=[]
        for v,f in meshes:
            f=f.astype(np.int64).copy();vr=np.round(v,11)
            sets=[{tuple(p) for p in t} for t in B]
            # locate bad faces in this mesh
            tri=vr[f];cand=[]
            lookup={}
            for i,t in enumerate(tri):
                pass
            key=np.round(tri,11)
            S=set(frozenset(map(tuple,t)) for t in B)
            idx=[i for i in range(len(f)) if frozenset(map(tuple,key[i])) in S] if len(S) else []
            if idx:
                emap={}
                for i,(a,b,c) in enumerate(f):
                    for u,w in ((a,b),(b,c),(c,a)):emap[(u,w)]=i
                for i in idx:
                    a,b,c=f[i];P=v[[a,b,c]]
                    L=[np.linalg.norm(P[1]-P[0]),np.linalg.norm(P[2]-P[1]),np.linalg.norm(P[0]-P[2])]
                    e=int(np.argmax(L));u,w,x=[(a,b,c),(b,c,a),(c,a,b)][e]   # long edge u->w, apex x
                    j=emap.get((w,u))
                    if j is None:continue
                    y=[k for k in f[j] if k not in (u,w)][0]
                    n0=np.cross(v[w]-v[u],v[x]-v[u])+np.cross(v[u]-v[w],v[y]-v[w])
                    t1=(x,y,w);t2=(y,x,u)
                    ok=all(np.dot(np.cross(v[q[1]]-v[q[0]],v[q[2]]-v[q[0]]),n0)>0 for q in (t1,t2))
                    if not ok or (x,y) in emap or (y,x) in emap:continue
                    f[i]=t1;f[j]=t2;flips+=1
                    for q in (t1,t2):
                        for uu,ww in ((q[0],q[1]),(q[1],q[2]),(q[2],q[0])):emap[(uu,ww)]=None
            out.append((v,f.astype("u8")))
        meshes=out;log.append(dict(bad_faces=len(B),flips=flips))
        if flips==0:break
    return meshes,log


def weld_micro(meshes,tol=2e-5):
    """Merge edge-connected vertex clusters shorter than tol (below the 2^-16 = 1.5e-5 mm pack grid they collapse
    anyway) consistently in every slot (by coordinate), drop the faces that degenerate and opposite face pairs."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    raw=np.vstack([v for v,_ in meshes]);_,first,inv=np.unique(np.round(raw,11),axis=0,return_index=True,return_inverse=True)
    inv=inv.ravel();nat=raw[first];off=np.cumsum([0]+[len(v) for v,_ in meshes])
    E=[]
    for (v,f),o in zip(meshes,off):
        g=inv[o:o+len(v)][f.astype(np.int64)]
        for a,b in ((0,1),(1,2),(2,0)):E.append(np.stack([g[:,a],g[:,b]],1))
    E=np.unique(np.sort(np.vstack(E),1),axis=0);E=E[np.linalg.norm(nat[E[:,0]]-nat[E[:,1]],axis=1)<tol]
    n=len(nat);_,lab=connected_components(coo_matrix((np.ones(len(E)),(E[:,0],E[:,1])),shape=(n,n)),directed=False)
    sizes=np.bincount(lab);multi=sizes[lab]>1
    rep=np.zeros((lab.max()+1,3));np.add.at(rep,lab,nat);rep/=sizes[:,None]
    newnat=np.where(multi[:,None],rep[lab],nat)
    out=[];info=dict(short_edges=len(E),clusters=int((sizes>1).sum()),max_move=float(np.linalg.norm(newnat-nat,axis=1).max()))
    dropped=0
    for (v,f),o in zip(meshes,off):
        g=inv[o:o+len(v)];key=lab[g]           # cluster id per local vertex
        _,keep_first,loc=np.unique(key,return_index=True,return_inverse=True)
        V=newnat[g[keep_first]];F=loc.ravel()[f.astype(np.int64)]
        ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,2]!=F[:,0]);F=F[ok];dropped+=int((~ok).sum())
        s=np.sort(F,1);_,ix,cnt=np.unique(s,axis=0,return_inverse=True,return_counts=True)
        F=F[cnt[ix.ravel()]==1];dropped+=int((cnt[ix.ravel()]>1).sum())
        used=np.unique(F);m=np.full(len(V),-1);m[used]=np.arange(len(used))
        out.append((V[used],m[F].astype("u8")))
    info["dropped_faces"]=dropped
    return out,info
