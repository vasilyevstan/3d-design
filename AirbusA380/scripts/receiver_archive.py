"""Verify exact mesh archives across Mesh64's diagonal flips on the joined A380 halves.

The old A − A Boolean can give a negative signed volume on these joined inputs.
No Boolean is needed to bound a diagonal exchange: old/new oriented triangles
span at most the single tetrahedron of their four actual vertices.
"""
from collections import Counter, defaultdict
from fractions import Fraction

import numpy as np

from n27_lock_skin import digest, load, oriented_mesh, volume


def quad_bound(vertices, old, new):
    p = tuple(sorted(set(old[0]) | set(old[1])))
    if len(p) != 4 or set(new[0]) | set(new[1]) != set(p):
        raise ValueError("archive difference is not a two-diagonal quadrilateral")

    def boundary(rows):
        edges = Counter()
        for tri in rows:
            for a, b in zip(tri, tri[1:] + tri[:1]):
                edges[min(a,b), max(a,b)] += 1 if a < b else -1
        return {k:v for k,v in edges.items() if v}

    edges = boundary(old)
    if len(edges) != 4 or set(map(abs,edges.values())) != {1} or edges != boundary(new):
        raise ValueError("reversed or missing oriented quadrilateral boundary")
    # All four projected triangles must be nonempty and face the same way;
    # neither pair can double-cover a concave or folded patch.
    tri = vertices[np.asarray(old + new)]
    normals = np.cross(tri[:,1] - tri[:,0], tri[:,2] - tri[:,0])
    axis = np.argmax(abs(normals.sum(axis=0)))
    if not (np.all(normals[:,axis] > 0) or np.all(normals[:,axis] < 0)):
        raise ValueError("inconsistent signed area on projected quadrilateral")

    # Exact on the archived binary64 numbers, even on tiny skin slivers.
    a,b,c,d = [[Fraction(float(x)) for x in v] for v in vertices[list(p)]]
    cross = lambda x,y: [x[1]*y[2]-x[2]*y[1],x[2]*y[0]-x[0]*y[2],x[0]*y[1]-x[1]*y[0]]
    sub = lambda a,b: [x-y for x,y in zip(a,b)]
    return abs(sum(x*y for x,y in zip(cross(sub(b,a),sub(c,a)),sub(d,a)))) / 6


def equivalent(source, other):
    P,A = oriented_mesh(source)
    Q,B = oriented_mesh(other)
    if not np.array_equal(P,Q) or A.shape != B.shape:
        raise ValueError("archive changed coordinates or number of triangles")
    if np.array_equal(A,B):
        return 0,0.
    table,ids = np.unique(np.concatenate([A,B]), axis=0, return_inverse=True)
    i,j = np.split(ids.reshape(-1), [len(A)])
    diff = np.bincount(i,minlength=len(table)) - np.bincount(j,minlength=len(table))
    changed = np.flatnonzero(diff)
    if abs(diff[changed]).max() != 1:
        raise ValueError("changed multiplicity on receiver surface")
    edges = defaultdict(list)
    for k in changed:
        a,b,c = map(int,table[k])
        for x,y in ((a,b),(b,c),(c,a)): edges[min(x,y),max(x,y)].append(k)
    todo = set(changed); flips = 0; bound = Fraction(0)
    while todo:
        k = todo.pop(); queue = [k]; cluster = {k}
        while queue:
            a,b,c = table[queue.pop()]
            for x,y in ((a,b),(b,c),(c,a)):
                for n in edges[min(x,y),max(x,y)]:
                    if n not in cluster:
                        cluster.add(n); queue.append(n); todo.discard(n)
        old,new = ([tuple(table[k]) for k in cluster if diff[k] == s] for s in (1,-1))
        if len(old) != 2 or len(new) != 2:
            raise ValueError(("not isolated diagonal flips",len(old),len(new)))
        bound += quad_bound(P,old,new); flips += 1
    if bound > Fraction(1,10_000_000):
        raise ValueError(("archive changed more than 1e-7 mm3",float(bound)))
    return flips,float(bound)


def controls():
    from types import SimpleNamespace
    def mesh(v,t):return SimpleNamespace(vert_properties=np.asarray(v,float),tri_verts=np.asarray(t,int))
    A=[(0,1,2),(0,2,3)];B=[(0,1,3),(1,2,3)]
    v=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0]],float)
    if equivalent(mesh(v,A),mesh(v,B)) != (1,0.):raise AssertionError("flat diagonal identity")
    w=v.copy();w[0,2]=.02
    for name,l,r in [("noncoplanar diagonal",mesh(w,A),mesh(w,B)),
                     ("reversed face",mesh(v,A),mesh(v,[B[0][::-1],B[1]])),
                     ("shifted vertex",mesh(v,A),mesh(w,A))]:
        try:equivalent(l,r)
        except ValueError as exc:print("NEGATIVE CONTROL OK",name,exc,flush=True)
        else:raise ValueError(("accepted changed geometry",name))


def write_mesh(out,name,m):
    p=out/"mesh"/(name+".npz")
    if volume(m)<=1e-10:raise ValueError(("empty output",name))
    b=m.to_mesh64()
    with p.open("xb") as f:np.savez_compressed(f,v=b.vert_properties[:,:3],f=b.tri_verts)
    row=[str(p.relative_to(out)),digest(p)];re=load([p,row[1]])
    with np.load(p,allow_pickle=False) as g:
        if not (np.array_equal(g["v"],b.vert_properties[:,:3]) and np.array_equal(g["f"],b.tri_verts)):
            raise ValueError(("archive changed original indexed surface",name))
    flips,bound=equivalent(b,re.to_mesh64())
    dv=abs(volume(re)-volume(m))
    if dv>1e-7:raise ValueError(("signed volume not preserved",name,dv))
    if flips:print("ARCHIVE",name,flips,"diagonal flips; two-sided material bound mm³",bound,"signed ΔV",dv,flush=True)
    return row
