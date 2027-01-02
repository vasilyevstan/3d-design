"""Width-true installed-frame layer inventory for the C37 gates."""
from pathlib import Path
import re
from copy import copy

import numpy as np
import shapely as sh

import c30paths as paths
from c37split import BASE, SRC, FORE, read, sha, stand
from c37gates import digest

EXTERIOR = ("Outer wall","Overhang wall","Bridge","Bottom surface","Gap infill","Gap fill","Top surface")
NONPART = set(paths.SKIP_TEST)
OLD = {"P1":FORE,"P2":"Fuselage_Aft","P4":"Stand"}
FAMILY = {"Outer wall":"WALL", "Overhang wall":"WALL", "Bridge":"BRIDGE",
          "Top surface":"SKIN", "Bottom surface":"SKIN", "Gap infill":"GAP", "Gap fill":"GAP"}
OLD_UPPER = "1d3e4128e8f85183c9aadd54af0012c875d8cc3c74bdc9ca9cbca1fbfc4421b9"


def groups(z,ids):
    ids = np.asarray(ids,dtype=int)
    ids = ids[np.argsort(z[ids],kind="stable")]
    return {z[s[0]]:s for s in np.split(ids,np.flatnonzero(np.diff(z[ids]))+1) if len(s)}


def cap(v,r):
    if len(v)==0:
        return sh.Polygon()
    return sh.union_all(sh.buffer(sh.linestrings(v),r,quad_segs=16))


class Replay:
    def __init__(self,out,k,trial="primary",pack=None,index=None):
        self.name = k
        if k in OLD:
            rec = read(BASE/"data/c36-ledger.json")["plates"][k]
            archive,i = SRC,rec["index"]
            self.layout = read(BASE/"data/slice_c31.json")["layout"][OLD[k]]
        elif k not in ("P1U","P1L"):
            # Report-only audit: multi-object plates stay in their bed frame.
            rec = read(BASE/"data/c36-ledger.json")["plates"][k]
            archive,i = SRC,rec["index"]
            self.layout = dict(rot=np.eye(3),offset=np.zeros(3))
        else:
            self.w = out/k/trial
            rec = read(self.w/"cost.json")
            archive,i = self.w/"sliced.3mf",1
            assert sha(archive)==rec["archive"]
            self.recipe = read(self.w/"recipe.json")
            assert sha(self.w/"input.3mf")==self.recipe["project"]
            self.layout = self.recipe["layout"]
        if pack is not None:
            archive,i = pack,index
        self.cost = rec
        self.R = np.asarray(self.layout["rot"])
        self.t = np.asarray(self.layout["offset"])
        if k=="P4":
            # q, not installed XY: the stand is laid flat on the base.
            self.t = self.t+self.R@read(out/"geometry.json")["stand31"]["pivot"]
            self.R = self.R@stand.RQ
        assert np.max(abs(self.R[2,:2]))<1.e-6
        self.lift = .74 if k in ("P1","P2","PJ-S31") else 0.
        self.r = r = paths.load(archive,i)
        self.text = r["gcode"]
        assert digest(self.text.encode())==rec["sha256"]
        self.index_moves()

    def index_moves(self):
        r = self.r
        self.role = np.array(r["feats"]+["none"])[r["feat"]]
        self.family = np.array([FAMILY.get(s,s) for s in r["feats"]]+["none"])[r["feat"]]
        a = np.stack([np.c_[r["x"+j],r["y"+j]] for j in "01"],axis=1)
        self.v = (a-self.t[:2])@self.R[:2,:2]
        self.rad = .5*r["w"]
        self.length = np.linalg.norm(a[:,1]-a[:,0],axis=1)
        self.z = r["ztop"]
        paid = (self.length>1.e-6)&(self.z>0)&(r["feat"]>=0)
        self.model = paid & ~paths.feat_mask(r,paths.SKIP_TEST)
        self.ext = self.model & np.isin(self.role,EXTERIOR)
        self.support = paid & paths.feat_mask(r,paths.SUPPORT_FEATS)
        self.sets = groups(self.z,np.flatnonzero(self.model))
        self.sup = groups(self.z,np.flatnonzero(self.support))
        self.levels = np.array(list(self.sets))
        self.bounds = np.c_[self.v.min(1)-self.rad[:,None],self.v.max(1)+self.rad[:,None]]
        self.h = {a:float(np.median(r["h"][j])) for a,j in self.sets.items()}
        self.slab = {a:sorted([self.inst(a),self.inst(a-self.h[a])]) for a in self.levels}

    def inst(self,z):
        return (z-self.lift-self.t[2])*self.R[2,2]

    def near(self,ids,bounds):
        b = self.bounds[ids]
        return ids[(b[:,:2]<=bounds[2:]).all(1)&(b[:,2:]>=bounds[:2]).all(1)]

    def caps(self,ids,extra=0):
        return cap(self.v[ids],self.rad[ids]+extra)

    def rounded(self,ids,lo,hi=None):
        """Maximum rounded-bead XY envelope on a closed installed Z interval."""
        if hi is None:
            hi = lo
        half = self.r["h"][ids]/2
        mid = self.inst(self.z[ids]-half)
        dz = abs(np.clip(mid,lo,hi)-mid)
        r = np.maximum(0.,self.rad[ids]-half)+np.sqrt(np.maximum(0.,half**2-dz**2))
        live = (dz<=half+1.e-8)&(r>0.)
        return cap(self.v[ids[live]],r[live])

    def independent(self):
        """Separate paid line-ID inventory; no use of C26's feature or chain masks."""
        role = None
        z = x = y = 0.
        out = {}
        for ln,line in enumerate(self.text.splitlines(),1):
            if line.startswith("; FEATURE:"):
                role = line.partition(":")[2].strip()
            elif line.startswith("; Z_HEIGHT:"):
                z = float(line.split()[-1])
            elif line.startswith(("G0 ","G1 ","G2 ","G3 ")):
                data = {k:float(a) for k,a in re.findall(r"([XYE])(-?[0-9.]+)",line.split(";")[0])}
                u,v = data.get("X",x),data.get("Y",y)
                if z>0 and (x!=u or y!=v) and data.get("E",0)>0 and role in EXTERIOR:
                    out[ln] = (role,z)
                x,y = u,v
        return out

    def chains(self,ids):
        if not len(ids):
            return []
        left,right = ids[:-1],ids[1:]
        breaks = ((np.diff(ids)!=1)|(self.family[right]!=self.family[left])|
                  (self.z[right]!=self.z[left])|
                  (np.linalg.norm(self.v[right,0]-self.v[left,1],axis=1)>.01))
        # Consecutive *paid* rows can hide a retraction or even a trip
        # away and back to the very same XY. Comments and G1 F... are inert.
        for j in np.flatnonzero((np.diff(self.r["line"][ids])>1)&~breaks):
            breaks[j] = not paths._continuous(self.r,int(left[j]),int(right[j]))
        return np.split(ids,np.flatnonzero(breaks)+1)


Roads = Replay


def under(a,z):
    idx = np.searchsorted(a.levels,z)
    model = a.sets[a.levels[idx-1]] if idx else np.array([],int)
    bottom = z-a.h[z]
    return np.concatenate([model]+[ii[a.role[ii]=="Support interface"] for u,ii in a.sup.items()
                                   if bottom-.25001<=u<=bottom+.00001])


def gaps(a,ids,prev,bite=0):
    """Return all unbacked *line* intervals, with per-pair stadium radii.
    STRtree rejects distant pairs only; intersect actual capsules on each
    move. Neither a nearby same-layer road nor a tower supplies support.
    """
    lines = sh.linestrings(a.v[ids])
    if not len(prev):
        return [[(0.,d)] for d in a.length[ids]]
    lower = sh.linestrings(a.v[prev])
    i,j = sh.STRtree(lower).query(lines,predicate="dwithin",
                                distance=a.rad[ids]+a.rad[prev].max())
    r = a.rad[ids[i]]+a.rad[prev[j]]-bite
    keep = sh.distance(lines[i],lower[j])<=r
    i,j,r = i[keep],j[keep],r[keep]
    # A capsule is convex. One lower segment covering both ends of
    # a move certifies the entire move, not just the sampled points.
    hit = np.ones(len(i),bool)
    for k in (0,1):
        hit &= sh.distance(sh.points(a.v[ids[i],k]),lower[j])<=r
    full = np.zeros(len(ids),bool)
    full[i[hit]] = True
    kept = ~full[i]
    i,j,r = i[kept],j[kept],r[kept]
    # Exact partial coverage: project each round end and clip the two
    # perpendicular slabs of the rectangular core in upper arclength.
    # Polygonal buffers change grazing contacts right at the radome.
    p,q = a.v[ids[i]].transpose(1,0,2)
    b,c = a.v[prev[j]].transpose(1,0,2)
    length = a.length[ids[i]]
    u = (q-p)/length[:,None]
    axis = (c-b)/a.length[prev[j],None]
    dot = lambda x,y: (x*y).sum(1)
    hits = {}
    def add(lo,hi):
        lo,hi = np.maximum(0.,lo),np.minimum(length,hi)
        keep = hi>lo+1.e-10
        for k,x,y in zip(i[keep],lo[keep],hi[keep]):
            hits.setdefault(k,[]).append((x,y))
    for end in (b,c):
        d = end-p
        t = dot(d,u)
        h2 = r*r-dot(d,d)+t*t
        h = np.sqrt(np.maximum(h2,0.))
        add(t-h,t+h)
    lo,hi = np.zeros(len(i)),length.copy()
    for normal,start,end in ((axis,0.,a.length[prev[j]]),(axis[:,::-1]*[-1,1],-r,r)):
        w,v = dot(p-b,normal),dot(u,normal)
        still = abs(v)<1.e-10
        hi[still&((w<start)|(w>end))] = -1.
        x,y = (start-w)/np.where(still,1,v),(end-w)/np.where(still,1,v)
        lo = np.maximum(lo,np.where(still,0.,np.minimum(x,y)))
        hi = np.minimum(hi,np.where(still,length,np.maximum(x,y)))
    add(lo,hi)
    free = [[] for _ in ids]
    for k in np.flatnonzero(~full):
        start = 0.
        for x,y in sorted(hits.get(k,())):
            if x>start+1.e-7:
                free[k].append((start,x))
            start = max(start,y)
        if a.length[ids[k]]>start+1.e-7:
            free[k].append((start,a.length[ids[k]]))
    return free


def intervals(a,ids,free):
    from c36intervals import merge
    start = 0.
    spans = []
    for i,q in zip(ids,free,strict=True):
        spans.extend((start+x,start+y) for x,y in q)
        start += a.length[i]
    return merge(spans)


def regions(a,ids):
    b = a.bounds[ids]
    def touches(x,y,X,Y):
        return (b[:,2]>=x)&(b[:,3]>=y)&(b[:,0]<=X)&(b[:,1]<=Y)
    return {"keel":touches(170,-12,218,12),"R":touches(159,24,177,27.2),
            "L":touches(159,-27.2,177,-24),"chin":touches(8.8,-20,20,20),
            "J1":touches(263.882,-8,282.7,8),"peg":touches(211,-3,216,3),
            "nose socket":touches(45,-3,52,3)}


def inventory(a):
    return {int(a.r["line"][i]):(str(a.role[i]),float(a.z[i])) for i in np.flatnonzero(a.ext)}


def witness(old):
    from c37gates import gate
    from c34slice import frame
    r,t = frame(FORE)
    records = old.independent()
    row = inventory(old)
    def evidence(data,rot=r):
        return data==records and np.allclose(rot,old.R,atol=1.e-7)
    select = (old.r["line"]>=38383)&(old.r["line"]<=38427)&old.ext
    k = np.flatnonzero(select)
    assert len(k)>0 and np.all(old.z[k]==1.04)
    axis = old.length[k].sum()
    underlay = under(old,1.04)
    spans = intervals(old,k,gaps(old,k,underlay))
    # A1's two end locations are the first/last .040-pitch sample
    # midpoints, not the physical extrusion endpoints (C36 V3 C03).
    end = old.length[k[[0,-1]]]
    lo,trim = end/(2*np.ceil(end/.040))
    longest = max((min(b,axis-trim)-max(a,lo) for a,b in spans),default=0.)
    missed = {n:v for n,v in row.items() if not 38383<=n<=38427}
    skip = {n:v for n,v in row.items() if v[1]!=1.04}
    wrong = dict(row)
    wrong[38383] = ("Sparse infill",1.04)
    gate("G6 L9 replay",evidence(row) and abs(longest-102.64)<.015 and
         abs(axis-102.681)<.002 and np.allclose(t,old.t),
         {"C36 Z1.04":longest<=5.,"delete course":evidence(skip),"delete chain":evidence(missed),
          "wrong role":evidence(wrong),"wrong frame":evidence(row,r.T)},
         f"90694a13 Z1.04 L38383–38427 {longest:.5f}/{axis:.5f} mm in air, "
         f"{len(row)}/{len(records)} commands, X{old.v[k,:,0].min():.3f}–{old.v[k,:,0].max():.3f}")
    return dict(axis=axis,spans=spans)


def cut_control(a):
    from c37gates import gate
    # An interior cut in a real paid solid course; the mat remains
    # connected. Measure the next straight road, not the cut itself.
    z = a.levels[1]
    candidates = a.sets[z]
    for i in candidates[np.argsort(-a.length[candidates])]:
        if a.length[i]<14:
            break
        p,q = a.v[i]
        e = (q-p)/a.length[i]
        n = np.array([-e[1],e[0]])
        c = (p+q)/2
        def rect(x,y):
            return sh.Polygon([c+s*x*e+t*y*n for s,t in ((1,1),(1,-1),(-1,-1),(-1,1))])
        guard = rect(5.5,1.6)
        plane = a.caps(a.near(a.sets[a.levels[0]],guard.bounds))&guard
        if not plane.covers(guard.buffer(-.005)):
            continue
        cut = plane-rect(4.,.8)
        road = sh.LineString([c-5*e,c+5*e])
        def air(mat):
            return (road-mat.buffer(a.rad[i])).length
        gate("G6 mat",air(plane)<=5 and cut.geom_type=="Polygon",{"8×1.6":air(cut)<=5},
             f"Z{z} L{a.r['line'][i]} {air(plane):.5f}→{air(cut):.5f} mm, mat {cut.geom_type}")
        return
    raise AssertionError("No intact backing witness")


def span_info(a,seq,x,y):
    from shapely.ops import substring
    d = np.r_[0.,np.cumsum(a.length[seq])]
    first = max(0,np.searchsorted(d,x+1.e-8,side="right")-1)
    last = min(len(seq)-1,np.searchsorted(d,y-1.e-8,side="left")-1)
    span = seq[first:last+1]
    path = sh.LineString(np.vstack([a.v[seq,0],a.v[seq[-1],1]]))
    z = a.z[seq[0]]
    return dict(z=a.inst(z-.5*a.r["h"][seq[0]]),bed=z,
                lines=a.r["line"][seq[[0,-1]]],gap_lines=a.r["line"][span[[0,-1]]],
                role=str(a.role[seq[0]]),family=str(a.family[seq[0]]),
                moves=list(dict.fromkeys(zip(a.r["line"][span].tolist(),a.role[span].tolist()))),
                coords=np.array(substring(path,x,y).coords),run=y-x)


def screen(a,compare=False,audit=False):
    from c37gates import gate
    source = a.independent()
    query = {}
    ledger = {}
    faults = []
    worst = 0.
    long = 0
    zones = {}
    bridges = 0
    candidates = []
    peak = None
    for z,j in a.sets.items():
        ids = j[a.ext[j]]
        if not len(ids):
            continue
        for k in ids:
            query[int(a.r["line"][k])] = (str(a.role[k]),float(z))
        prev = under(a,z)
        chains = a.chains(ids)
        row = dict(moves=len(ids),length=a.length[ids].sum(),chains=len(chains),regions={})
        ledger[str(z)] = row
        for name,m in regions(a,ids).items():
            if m.any():
                row["regions"][name] = a.length[ids[m]].sum()
                zones[name] = zones.get(name,0.)+row["regions"][name]
        if z==a.levels[0] and abs(z-a.h[z])<.001:
            assert audit or not a.lift
            continue
        gaps0 = gaps(a,ids,prev)
        start = 0
        for seq in chains:
            free = gaps0[start:start+len(seq)]
            start += len(seq)
            if not any(free):
                continue
            bare = intervals(a,seq,free)
            if not bare:
                continue
            run = max(y-x for x,y in bare)
            worst = max(run,worst)
            if a.family[seq[0]]!="BRIDGE" and (peak is None or run>peak["run"]):
                peak = span_info(a,seq,*max(bare,key=lambda pair:pair[1]-pair[0]))
            if (compare or audit) and run>=4.80:
                for x,y in bare:
                    if y-x>=4.80:
                        candidates.append(span_info(a,seq,x,y))
            if audit or run<=5.:
                continue
            long += 1
            # Bridge credit requires model at BOTH landings with ≥.03
            # bite. Dense near support alone never supplies that bond.
            grounded = prev[a.model[prev]]
            anchored = intervals(a,seq,gaps(a,seq,grounded,.03))
            length = a.length[seq].sum()
            ok = all(x>1.e-6 and y<length-1.e-6 for x,y in anchored if y-x>5)
            if a.role[seq[0]]=="Bridge" and ok:
                bridges += 1
                continue
            faults.append(dict(z=z,lines=a.r["line"][seq[[0,-1]]],role=a.role[seq[0]],
                               run=run,anchored=ok,xy=a.v[seq[0],0]))
        assert start==len(ids)
    if audit:
        assert source==query
        return dict(roles=len(query),levels=len(ledger),intervals=candidates)
    expected = {"keel","peg"}
    if a.name!="P1U":
        expected |= {"R","L"}
    if a.name!="PB-C37":
        expected |= {"chin","J1"}
    if a.name=="P1L":
        expected.add("nose socket")
    total = a.length[a.ext].sum()
    def complete(actual):
        return actual==source and expected<=zones.keys() and len(ledger)==len(a.sets)
    loss = dict(query)
    loss.pop(next(iter(loss)))
    n = sum(v["length"] for v in ledger.values())
    if compare:
        gate("G6 inventory "+a.name,complete(query) and n/total>=.995,
             {"one missing move":complete(loss)},
             f"{len(ledger)}/{len(a.sets)} courses, {len(query)}/{len(source)} commands, "
             f"{n:.3f}/{total:.3f} mm; {len(candidates)} intervals ≥4.80")
        return dict(ledger=ledger,coverage=n/total,worst=worst,zones=zones,intervals=candidates)
    gate("G6 "+a.name,complete(query) and n/total>=.995 and not faults and peak["run"]<=5.,
         {"one missing move":complete(loss)},
         f"{len(ledger)}/{len(a.sets)} courses, {len(query)}/{len(source)} commands, "
         f"{n:.3f}/{total:.3f} mm, {len(zones)} regions, {bridges}/{long} long bridges anchored; "
         f"{len(faults)} failures, longest nonbridge {peak['run']:.5f} at Z{peak['bed']} L{peak['gap_lines']}")
    return dict(ledger=ledger,coverage=n/total,worst=worst,zones=zones,faults=faults,peak=peak)


def classify(m,rows):
    # V1 side visibility: reverse the nine outward rays from free space.
    # A nearer skin hides a colour partition, irrespective of its role.
    for row in rows:
        line = sh.LineString(row["coords"])
        pts = sh.get_coordinates(sh.line_interpolate_point(line,np.linspace(0.,line.length,9)))
        hand = np.where(pts[:,1]>=0.,1.,-1.)
        origins = np.c_[pts[:,0],55.*hand,np.full(9,row["z"])]
        hits,i,_ = m.ray.intersects_location(origins,np.c_[np.zeros(9),-hand,np.zeros(9)],multiple_hits=False)
        row["rays"] = int(np.sum(abs(hits[:,1]-pts[i,1])<.45))


def inherited(out):
    """One report-only scan of the nine frozen jobs; no C37 approval depends on these."""
    from c37gates import stream_pins
    from c37split import dump,body,mesh,source
    prior = read(BASE/"data/c36-gates.json")["P2"]
    result = {}
    for name,pin in stream_pins().items():
        a = Replay(out,name)
        assert pin["sha256"]==digest(a.text.encode())
        d = screen(a,audit=True)
        spans = [p for p in d.pop("intervals") if p["family"] in ("WALL","SKIN") and p["run"]>5.]
        if name=="P2":
            assert prior["stream"]==pin["sha256"]
            classify(mesh(body(BASE/"stl",source()["parts"][OLD[name]])),spans)
        for p in spans:
            p["previous"] = name=="P2" and any(
                abs(t["z"]-p["bed"])<.00001 and t["lines"][0]<=p["gap_lines"][1]
                and t["lines"][1]>=p["gap_lines"][0] and abs(t["length"]-p["run"])<=.05
                for t in prior["inspection"]["intervals"])
        # For plates without a common installed frame, report all candidates,
        # even colour partitions, rather than assuming that none is exterior.
        d.update(sha256=pin["sha256"],frame="installed" if name=="P2" else "bed",
                 spans=spans,unmatched=sum(not p["previous"] for p in spans))
        result[name] = d
        dump(out/"c37-inherited.json",result)
        print("REPORT",name,d["roles"],"moves",len(spans),"WALL/SKIN >5,",
              d["unmatched"],"not matched to P2 inspection",flush=True)
    return attribute(out)


def attribute(out):
    """Annotate the single frozen scan, not a second acceptance screen.

    Check nine points per span from the sides and below, on the registered
    C36 solids. Keep even occluded candidates in the report. P2's *raw*
    L13 inventory includes removable S1/S2; separately recover the C36
    near-support convention so a backed shelf is not called a new void.
    """
    import trimesh
    from c37split import dump, source
    from c37gates import stream_pins
    report = read(out/"c37-inherited.json")
    geo = source()
    layout = read(BASE/"data/slice_c31.json")["layout"]
    c35 = read(BASE/"data/c35-ledger.json")["plates"]
    refs = read(BASE/"data/c36-gates.json")["P2"]["inspection"]["intervals"]
    # C36's staged caps are additional near backing at 0–.25 mm air,
    # not C37 model surfaces or proof of physical fusion.
    a = Replay(out,"P2")
    stock = np.zeros(len(a.z),bool)
    for strip in a.cost["recipe"]["layout"]["strips"]:
        for step in strip.get("terraces",[strip]):
            shape = sh.from_wkt(step["polygon"])
            ids = np.flatnonzero(a.model & (a.z<=step["top"]+.00001))
            x,y = a.v[ids].mean(axis=1).T
            stock[ids] |= sh.contains_xy(shape,x,y)|((a.z[ids]<=1.24)&sh.contains_xy(shape.buffer(.6),x,y))
    index = {int(a.r["line"][i]):i for i in np.flatnonzero(a.ext)}
    def aft(row):
        lo,hi = row["gap_lines"]
        ids = np.array([index[n] for n,_ in row["moves"]])
        z = row["bed"]
        bottom = z-a.h[z]
        extra = np.flatnonzero((stock|a.support)&(a.z>=bottom-.25001)&(a.z<=bottom+.00001))
        prev = np.union1d(under(a,z),extra)
        free = intervals(a,ids,gaps(a,ids,prev))
        # Restrict this measurement to the original gap, even if the
        # first and last moves each contain other, unrelated gaps.
        start = np.linalg.norm(a.v[ids[0],0]-row["coords"][0])
        end = start+row["run"]
        rest = max([0.]+[min(y,end)-max(x,start) for x,y in free])
        row.update(c36_air=rest,stock=bool(stock[ids].all()),
                   prior_mm=[r["length"] for r in refs if r["z"]==z and
                             r["lines"][0]<=hi and lo<=r["lines"][1]])

    def triangles(name):
        def part(key,rot=np.eye(3),offset=np.zeros(3),leg=0):
            for i,r in enumerate(geo["parts"][key]):
                t = trimesh.load_mesh(BASE/"stl"/r["stl"],process=False).triangles
                yield t@np.asarray(rot).T+offset+[0,0,leg if i==0 else 0.]
        if name=="P2":
            yield from part(OLD[name])
        elif name.startswith("PW-"):
            d = c35[name]["recipe"]
            yield from part("Wing_"+name[-1],d["rot"],d["offset"])
        elif name=="PE":
            for k,(rot,t) in c35[name]["recipe"]["placements"].items():
                yield from part(k,rot,t)
        elif name in ("P5","PJ-T32"):
            for key,item in geo["c32_gear"].items():
                d = item["datum"]
                rot = np.diag([-1.,-1.,1.])
                anchor = np.asarray(item["pivot"])-[0,0,d["pz"]]
                yield from part(key,rot,d["offset"]-rot@anchor,d["leg_shift"])
        elif name=="PJ-S31":
            # XY in bed coordinates; Replay.inst has already removed the raft.
            for tag,k in (("PJS_aft","P2"),("PJS_fore","P1")):
                d = layout[tag]
                yield from part(OLD[k],d["rot"],d["offset"])
    for name,rec in report.items():
        assert rec["sha256"]==stream_pins()[name]["sha256"]
        rows = rec["spans"]
        for r in rows:
            if name=="P2":
                aft(r)
            r["mixed"] = len({s for _,s in r["moves"]})>1
        if rows:
            vertices = np.concatenate(list(triangles(name))).reshape(-1,3)
            m = trimesh.Trimesh(vertices,np.arange(len(vertices)).reshape(-1,3),process=False)
            axes = [sh.LineString(r["coords"]) for r in rows]
            xyz = np.vstack([np.c_[sh.get_coordinates(sh.line_interpolate_point(line,
                       np.linspace(0,line.length,9))),np.full(9,r["z"])] for line,r in zip(axes,rows)])
            counts = []
            for v in ([0,0,-1],[0,-1,0],[0,1,0],[1,0,0],[-1,0,0],[0,0,1]):
                hits,i,_ = m.ray.intersects_location(xyz+600*np.array(v),
                                                     -np.broadcast_to(v,xyz.shape),multiple_hits=False)
                ok = np.zeros(len(xyz),bool)
                ok[i] = np.linalg.norm(hits-xyz[i],axis=1)<.45
                counts.append(ok.reshape(-1,9).sum(1))
            for r,h in zip(rows,np.array(counts).T):
                r["open9"] = h
                r["follow_up"] = bool(max(h)>=5 and not r["previous"] and
                                      not r.get("stock") and r.get("c36_air",r["run"])>5.)
        todo = [p for p in rows if p["follow_up"]]
        rec["C38_review"] = [p["gap_lines"] for p in todo]
        print(name,len(rows),"raw;",len(todo),"for review;",sum(r["mixed"] for r in todo),"mixed")
    dump(out/"c37-inherited.json",report)
    return report


def nose(a):
    """Whole WALL gaps crossing X12 or ahead, not lengths clipped at X12.

    Find landings on both sides of each .03-weak interval on that same
    uninterrupted road. A cut through a turn must not create two starts.
    """
    courses,spans = [],[]
    for z in a.levels[a.levels<=1.]:
        ids = a.sets[z]
        ids = ids[a.family[ids]=="WALL"]
        seqs = [k for k in a.chains(ids) if a.v[k,:,0].min()<=12.]
        courses.append(dict(bed=z,roads=len(seqs),moves=sum(len(k) for k in seqs)))
        if z==.20:
            continue
        prev = under(a,z)
        for seq in seqs:
            total = a.length[seq].sum()
            bare = intervals(a,seq,gaps(a,seq,prev))
            weak = intervals(a,seq,gaps(a,seq,prev,.03))
            for x,y in bare:
                row = span_info(a,seq,x,y)
                if row["coords"][:,0].min()>12.:
                    continue
                lo,hi = next((lo,hi) for lo,hi in weak if lo<=x+1.e-6 and hi>=y-1.e-6)
                row.update(weak=hi-lo,landings=[bool(lo>1.e-6),bool(hi<total-1.e-6)])
                spans.append(row)
    peak = max(spans,key=lambda q:q["run"],default=None)
    return dict(courses=courses,spans=spans,peak=peak,maximum=peak["run"] if peak else 0.,
                anchored=all(all(s["landings"]) for s in spans))


def nose_ok(d):
    return d["maximum"]<=5. and d["anchored"] and all(k["roads"] for k in d["courses"])


def comments(a,strip):
    # Change the actual text. For a course with *all* FEATURE tags stripped,
    # carry the frozen move-family inventory alongside the unlabelled
    # commands; otherwise the parser would call the entire course a tower.
    baseline = a.independent()
    lines,course = [],False
    section = set(a.r["line"][a.sets[.44]])
    i = 0
    for ln,text in enumerate(a.text.splitlines(),1):
        if text.startswith("; Z_HEIGHT:"):
            course = float(text.split()[-1])==.44
        if course and strip and text.startswith("; FEATURE:"):
            i += 1
            continue
        if not strip and ln in section and 4044<=ln<=4297 and ln in baseline:
            i += 1
            if i%3==0:
                lines.append("; FEATURE: Overhang wall")
        lines.append(text)
    assert i>3
    changed = copy(a)
    changed.text = "\n".join(lines)
    r,labels,_ = paths.roads_c26.parse(changed.text,{})
    for key in ("x0","x1","y0","y1","E","ztop","h","w"):
        assert np.array_equal(r[key],a.r[key])
    if strip:
        labels = a.r["feats"]
        r["feat"] = a.r["feat"].copy()
    r.update(feats=labels,gcode=changed.text)
    changed.r = r
    changed.index_moves()
    assert np.array_equal(a.family[a.z==.44],changed.family[a.z==.44])
    return changed


def stitch_controls(out):
    from c37gates import gate
    src = out.parent/"run3"
    a = Replay(src,"P1U","primary",src/SRC.name,2)
    assert a.cost["sha256"]==OLD_UPPER
    original = a.independent()
    outcomes = {}
    for name,b in (("1d3e4128",a),("+FEATURE",comments(a,False)),("-FEATURE",comments(a,True))):
        d = nose(b)
        assert abs(d["maximum"]-7.99735)<.001 and d["peak"]["bed"]==.44
        outcomes[name] = d
    p = outcomes["1d3e4128"]["peak"]
    assert np.array_equal(p["gap_lines"],[4156,4172])
    assert [n for n,_ in p["moves"]]==[n for n in original if 4156<=n<=4172]
    assert {s for _,s in p["moves"]}=={"Outer wall","Overhang wall"}
    q = inventory(a)
    neg = {name:nose_ok(d) for name,d in outcomes.items()}
    neg["deleted move"] = {k:v for k,v in q.items() if k!=4163}==original
    gate("G6 L13 stitching",q==original and len(q)==50162,neg,
         f"Z0.44 L4156–4172, {len(q)}/{len(original)} commands; failures "
         +"/".join(f"{s['maximum']:.5f}" for s in outcomes.values()))
    return outcomes


def g6_nose(out,a):
    from c37gates import gate
    before = stitch_controls(out)
    current = nose(a)
    # Collapsing the fine steps onto .44 recovers exactly the original
    # profile. Use the real paid .24 course (not an interpolated surrogate).
    # The primary project retained its profile but its *paid* fine
    # courses were discarded. For F-N1 this gives an independent .24
    # negative, rather than testing the original pin twice.
    trial = Replay(out if a.recipe["trial"]=="fallback" else out.parent/"run3","P1U")
    if a.recipe["trial"]=="fallback":
        assert trial.cost["sha256"]=="05833db325f649b6a3d11b9782069bd8a1e23c8585e70561c62e53724cdc4e5e"
    assert np.array_equal(a.levels[(a.levels<=.20)|(a.levels>=.44)],trial.levels)
    restored = nose(trial)
    assert abs(restored["maximum"]-7.99735)<.001 and restored["peak"]["bed"]==.44
    gate("G6-NOSE",nose_ok(current),{
        "1d3e4128":nose_ok(before["1d3e4128"]),"remove fine courses":nose_ok(restored)},
        f"{a.cost['sha256'][:8]} X≤12 Z≤1, {len(current['courses'])} courses, "
        f"{len(current['spans'])} gaps, max {current['maximum']:.5f}, "
        f"both .03 landings {current['anchored']}; reverted {trial.cost['sha256'][:8]} {restored['maximum']:.5f}")
    return dict(current=current,control=before["1d3e4128"]["peak"])


def differential(out,a):
    from c37gates import gate
    from c37split import UP,mesh,body,source
    old = Roads(out,"P1")
    data = {}
    for s,m in ((a,body(out/"stl",read(out/"geometry.json")["parts"][UP])),
                (old,body(BASE/"stl",source()["parts"][FORE]))):
        data[s.name] = screen(s,True)
        classify(mesh(m),data[s.name]["intervals"])
    walls = ("Outer wall","Overhang wall")
    def family(p):
        return p["family"]
    ref = [r for r in data["P1"]["intervals"] if r["rays"]>=5]
    current = [r for r in data["P1U"]["intervals"] if r["rays"]>=5]
    def compare(rows):
        results = []
        for r in rows:
            axis = sh.LineString(r["coords"])
            near = [(axis.hausdorff_distance(sh.LineString(q["coords"])),q) for q in ref
                    if abs(q["z"]-r["z"])<=.30 and family(q)==family(r)]
            xy,q = min(near,key=lambda v:v[0],default=(2.,None))
            if xy<=1.:
                growth = r["run"]-q["run"]
                results.append(dict(lines=r["lines"],before=q["run"],after=r["run"],growth=growth,
                                    xy=xy,dz=r["z"]-q["z"],fail=growth>.05))
            else:
                results.append(dict(lines=r["lines"],after=r["run"],fail=r["run"]>5.))
        return results
    checks = compare(current)
    passes = lambda result:not any(q["fail"] for q in result)
    selftest = compare(ref)
    door = next(r for r in ref if 31.<r["z"]<31.2 and family(r)=="WALL" and r["run"]>5.)
    xy = door["coords"].copy()
    v = xy[-1]-xy[-2]
    xy[-1] += .1*v/np.linalg.norm(v)
    longer = dict(door,coords=xy,run=door["run"]+.10)
    new = dict(door,coords=np.array([[145.,19.8],[150.5,19.8]]),run=5.5)
    classify(mesh(body(out/"stl",read(out/"geometry.json")["parts"][UP])),[new])
    assert new["rays"]>=5
    # A connected first-course mat with a physical hole, independent of
    # whether the omitted support was on a wall or a solid top.
    cut_control(a)
    hidden = [q for q in data[a.name]["intervals"] if q["bed"]==23.96 and q["run"]>5.]
    peaks = [q["growth"] for q in checks if "growth" in q]
    # L11's four-window probe measures single-move centreline beyond
    # the previous wall; it is not the merged wholly-air chain metric.
    def door_probe(s):
        x,y = s.v.mean(1).T
        near = (abs(y)>=17)&np.logical_or.reduce([(lo<=x)&(x<=hi) for lo,hi in
                  [(56.7,62.1),(114.7,120.2),(188.4,194.),(251.8,257.4)]])
        last = None
        result = {}
        for z,j in s.sets.items():
            level = s.inst(z-.5*s.h[z])
            ids = j[near[j]&np.isin(s.role[j],walls)]
            if not (29.5<level<33.5 and len(ids)):
                continue
            if last is not None:
                peak = sh.length(sh.difference(sh.linestrings(s.v[ids]),last)).max()
                if peak>2:
                    result[round(level,2)] = peak
            wall = j[near[j]&np.isin(s.role[j],(*walls,"Inner wall"))]
            last = sh.union_all(sh.buffer(sh.linestrings(s.v[wall]),s.rad[wall],quad_segs=8))
        return result
    orig,now = door_probe(old),door_probe(a)
    growth = [now[k]-orig[h] for k,h in [(30.60,30.63),(31.08,31.11)]]
    data["probe"] = dict(before=orig,after=now,growth=growth)
    gate("G6 L11 doors",passes(checks) and passes(selftest) and len({tuple(q["lines"]) for q in hidden})==5 and
         max(growth)<=.05 and
         all(q["rays"]==0 for q in hidden) and len(peaks)>=8,{
         "door +.10":passes(compare([longer])),"new 5.5":passes(compare([new]))},
         f"C36 self {sum(c['fail'] for c in selftest)} new; {len(peaks)} matched, "
         f"peak growth {max(peaks):+.6f}, 5 partitions ({len(hidden)} spans) 0/9, "
         f"probe Δ{np.round(growth,4)}, {sum(c['fail'] for c in checks)} failures")
    data["comparison"] = checks
    return data
