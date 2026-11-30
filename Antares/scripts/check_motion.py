"""Blender background check on the saved study. Checks inter-part surfaces, not printer tolerances."""
import json
import math
import os
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

root=Path(bpy.data.filepath).resolve().parent
geo=json.loads((root/"data"/"geometry.json").read_text())
bpy.context.scene.frame_set(1)
dep=bpy.context.evaluated_depsgraph_get()
groups={}
step=float(os.getenv("SAL_STEP","1"))
RAYS=[Vector(d).normalized() for d in ((.123,.987,.456),(-.7,.2,-.68),(.31,-.5,.81))]


class Surface:
    def __init__(self,name,verts,faces):
        self.name,self.verts,self.faces=name,verts,faces
        self.low=[min(v[i] for v in verts) for i in range(3)]
        self.high=[max(v[i] for v in verts) for i in range(3)]
        self._tree=None

    def intersects(self,other):
        if any(self.high[i]<other.low[i] or other.high[i]<self.low[i] for i in range(3)): return False
        for s in (self,other):
            if s._tree is None: s._tree=BVHTree.FromPolygons(s.verts,s.faces,all_triangles=True)
        return bool(self._tree.overlap(other._tree))

    def inside(self,other):
        # Ray parity, majority of three directions: a nearest-face normal misjudges thin or concave shells.
        if any(self.low[i]<other.low[i] or self.high[i]>other.high[i] for i in range(3)): return False
        if other._tree is None: other._tree=BVHTree.FromPolygons(other.verts,other.faces,all_triangles=True)
        odd=0
        for d in RAYS:
            o,hits=Vector(self.verts[0]),0
            for _ in range(10000):
                loc,_,_,_=other._tree.ray_cast(o,d)
                if loc is None: break
                hits+=1; o=loc+d*1e-4
            odd+=hits%2
        return odd>=2

    def moved(self,m):
        return Surface(self.name,[m@v for v in self.verts],self.faces)


for g in geo["mesh_counts"]:
    parts=[]
    for o in bpy.data.collections[g.replace("_"," ").title()].objects:
        if o.type!="MESH": continue
        ev=o.evaluated_get(dep); m=ev.to_mesh(); m.calc_loop_triangles()
        parts.append(Surface(o.name,[ev.matrix_world@v.co for v in m.vertices],[tuple(t.vertices) for t in m.loop_triangles]))
        ev.to_mesh_clear()
    groups[g]=parts


def connected(parts):
    remaining=set(range(len(parts))); clusters=[]
    while remaining:
        first=remaining.pop(); todo=[first]; found=[first]
        while todo:
            i=todo.pop(); a=parts[i]
            for j in list(remaining):
                b=parts[j]
                if a.intersects(b) or a.inside(b) or b.inside(a):
                    remaining.remove(j); todo.append(j); found.append(j)
        clusters.append([parts[j].name for j in found])
    return sorted(clusters,key=len,reverse=True)


components={g:connected(parts) for g,parts in groups.items()}
issues={}
closed_gaps={}
for i,(g,parts) in enumerate(groups.items()):
    for h,other in list(groups.items())[i+1:]:
        for a in parts:
            for b in other:
                # This samples both meshes' vertices against the opposite faces.
                # Near-parallel edges can get closer still; this is not a certified lower bound.
                # Lids rest .24 above their landings by design (print support with one interface gap).
                border=.20 if "landing" in a.name.lower() or "landing" in b.name.lower() else .32
                if any(a.high[k]+border<b.low[k] or b.high[k]+border<a.low[k] for k in range(3)): continue
                best=border
                for src,dst in [(a,b),(b,a)]:
                    if dst._tree is None: dst._tree=BVHTree.FromPolygons(dst.verts,dst.faces,all_triangles=True)
                    for v in src.verts:
                        if any(v[k]<dst.low[k]-best or v[k]>dst.high[k]+best for k in range(3)): continue
                        pos,_,_,dist=dst._tree.find_nearest(v,best)
                        if pos is not None: best=min(best,dist)
                if best<border:
                    closed_gaps[f"{g}: {a.name} | {h}: {b.name}"]=round(best,3)

def rotation(pt,axis,deg):
    p=Vector(pt)
    return Matrix.Translation(p)@Matrix.Rotation(math.radians(deg),4,"XYZ"[axis])@Matrix.Translation(-p)


def is_stop(a,b,deg,angle):
    return abs(abs(deg)-abs(angle))<.0001 and "stop" in a.name.lower() and "stop" in b.name.lower()


for g,(pt,axis,angle) in geo["pivot_and_preview_angles"].items():
    others=[(h,s) for h,parts in groups.items() if h!=g for s in parts]
    samples=math.ceil(abs(angle)/step)
    if "wheel" in g:
        # The tyre's small flat breaks rotational symmetry; check a whole revolution.
        samples=math.ceil(360/max(step,1))
    for i in range(samples+1):
        deg=angle*i/samples
        mat=rotation(pt,axis,deg)
        for orig in groups[g]:
            a=orig.moved(mat) if i else orig
            for h,b in others:
                key=" | ".join(sorted([g+": "+a.name,h+": "+b.name]))
                if not is_stop(a,b,deg,angle) and (a.intersects(b) or a.inside(b) or b.inside(a)):
                    if key not in issues: issues[key]={}
                    limits=issues[key].setdefault(g,[round(deg,2)]*2); limits[1]=round(deg,2)
    print("SWEPT",g,samples+1,flush=True)
combined=[]
for i in range(1,101):
    moving={}
    for g,(pt,axis,angle) in geo["pivot_and_preview_angles"].items():
        m=rotation(pt,axis,angle*i/100)
        moving[g]=[s.moved(m) for s in groups[g]]
    for j,(g,parts) in enumerate(moving.items()):
        for h,other in list(moving.items())[j+1:]:
            for a in parts:
                for b in other:
                    if a.intersects(b) or a.inside(b) or b.inside(a):
                        combined.append([i,g,a.name,h,b.name])
# Independent angles: equal fractions miss poses such as "bonnet shut, door fully open".
pair_step=max(step,1); fine=10; pose={}; degs={}; reach={}
for g,(pt,axis,angle) in geo["pivot_and_preview_angles"].items():
    if "wheel" in g: continue
    n=math.ceil(abs(angle)/pair_step); degs[g]=[round(angle*i/n,2) for i in range(n+1)]
    pose[g]=[[s.moved(rotation(pt,axis,d)) if d else s for s in groups[g]] for d in degs[g]]
    o=[k for k in range(3) if k!=axis]
    # A point r from the hinge axis moves at most r*dθ between neighbouring grid angles.
    reach[g]=[max(math.hypot(v[o[0]]-pt[o[0]],v[o[1]]-pt[o[1]]) for v in s.verts)*math.radians(abs(angle)/n) for s in groups[g]]
def span(parts): return [min(p.low[i] for p in parts) for i in range(3)],[max(p.high[i] for p in parts) for i in range(3)]
def hull(boxes): return [min(b[0][i] for b in boxes) for i in range(3)],[max(b[1][i] for b in boxes) for i in range(3)]
def meets(A,B,m=0): return all(A[1][i]+m>=B[0][i] and B[1][i]+m>=A[0][i] for i in range(3))
def touches(a,b): return a.intersects(b) or a.inside(b) or b.inside(a)
pair_contacts={}; names=list(pose); close_nodes={}; refined_cells={}
def hit(key,deg_g,deg_h):
    c=pair_contacts.setdefault(key,{"poses":0,"first":[deg_g,deg_h]}); c["poses"]+=1
for j,g in enumerate(names):
    for h in names[j+1:]:
        bg=[span(P) for P in pose[g]]; bh=[span(P) for P in pose[h]]
        M=max(reach[g])+max(reach[h])
        if not meets(hull(bg),hull(bh),M): continue
        cells={}; label=f"{g} | {h}"; close_nodes[label]=0
        for i,P in enumerate(pose[g]):
            for k,Q in enumerate(pose[h]):
                if not meets(bg[i],bh[k],M): continue
                for ia,a in enumerate(P):
                    for ib,b in enumerate(Q):
                        if touches(a,b): hit(f"{g}: {a.name} | {h}: {b.name}",degs[g][i],degs[h][k])
                        elif meets((a.low,a.high),(b.low,b.high),reach[g][ia]+reach[h][ib]):
                            # Within one grid step every face point stays inside its node box grown by its reach
                            # (a face point is never further from the axis than its farthest vertex), so pairs
                            # whose grown boxes stay apart cannot touch in the surrounding cells.
                            # Between nodes this pair could close its gap: re-sample every cell around the node.
                            close_nodes[label]+=1
                            for ci in (i-1,i):
                                for ck in (k-1,k):
                                    if 0<=ci<len(degs[g])-1 and 0<=ck<len(degs[h])-1: cells.setdefault((ci,ck),set()).add((ia,ib))
        (pg,ag,_),(ph,ah,_)=geo["pivot_and_preview_angles"][g],geo["pivot_and_preview_angles"][h]
        def sub(d,c,u): return d[c]+(d[c+1]-d[c])*u/fine
        row=None
        for (ci,ck),pairs in sorted(cells.items()):
            if ci!=row: row,A=ci,{}
            B={}
            for ia,ib in sorted(pairs):
                for u in range(fine+1):
                    if (ia,u) not in A: A[ia,u]=groups[g][ia].moved(rotation(pg,ag,sub(degs[g],ci,u)))
                    for w in range(fine+1):
                        if (ib,w) not in B: B[ib,w]=groups[h][ib].moved(rotation(ph,ah,sub(degs[h],ck,w)))
                        if touches(A[ia,u],B[ib,w]):
                            hit(f"{g}: {groups[g][ia].name} | {h}: {groups[h][ib].name}",round(sub(degs[g],ci,u),3),round(sub(degs[h],ck,w),3))
        refined_cells[label]=sum(len(p) for p in cells.values())
        print("PAIRS",g,h,len(bg)*len(bh),"close part-nodes",close_nodes[label],"refined part-cells",refined_cells[label],flush=True)
out={"step_deg":step,"wheel_step_deg":max(step,1),"simultaneous_samples":100,"pair_step_deg":pair_step,
     "pair_refinement":{"factor":fine,"rule":"cells around a node where a part pair's bounding boxes, each grown by "
                        "r*dθ for its farthest vertex r from its hinge axis, overlap; conservative for faces and edges",
                        "close_part_nodes":close_nodes,"refined_part_cells":refined_cells},
     "components":components,
     "intersections":issues,"combined_contacts":combined,"independent_pair_contacts":pair_contacts,
     "sampled_closed_gaps_below_0.32_mm":closed_gaps}
(root/"data"/"motion.json").write_text(json.dumps(out,indent=2))
print("COMPONENTS",{g:[len(v) for v in c] for g,c in components.items()})
print("INTERSECTIONS",len(issues))
print("COMBINED",len(combined),"PAIR CONTACTS",len(pair_contacts),"CLOSED GAPS <0.32",len(closed_gaps))
for key,val in issues.items(): print(key,val)
for key,val in pair_contacts.items(): print("PAIR",key,val)
if issues or combined or pair_contacts or closed_gaps or any(len(c)!=1 for c in components.values()):
    raise RuntimeError("Connectivity, motion or closed-gap check did not pass")
