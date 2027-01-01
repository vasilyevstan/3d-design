"""L8a. Use the challenger's V1 readers, V2 per-command clipping and down-rays.

Run `c36backing.py OUT controls`, `... original`, `... scan P2`, then
`c36paths.py OUT P2`. The detailed road inventories are not region maxima.
All replay files are local to OUT. No slicer or G-code edits here.
"""
import contextlib
from functools import lru_cache
import hashlib
import importlib
import io
from pathlib import Path
import sys
import zipfile
from xml.etree import ElementTree as ET

import numpy as np
import shapely as sh
from c35pack import read, sha
from c36paths import audit
import c36intervals as local


def replay(out, mode):
    q, exact = audit(out)
    mod = importlib.import_module
    P = mod("v1-pack")
    D = mod("v1-diff")
    A = mod("v1-attribute")
    W = mod("v1-witness")
    P.SRC = out
    P.OUT = out/"l8a"/mode
    P.OUT.mkdir(parents=True,exist_ok=True)
    prior = out.parent/"run2"
    P.JOB = prior/"Boeing747.gcode.3mf"
    P.LED = read(prior/"c36-ledger.json")
    assert sha(P.JOB)==read(prior/"pack_manifest.json")["pack_sha256"]
    assert sha(P.BASE)==read(Path(__file__).resolve().parents[1]/"data/c35-manifest.json")["pack_sha256"]
    if mode=="original":
        P.cleaned = P.REFLOAD
    if mode=="scan":
        def folder(key):
            return out/key/("corrected" if key in ("PB-C36","PC-T") else "primary")
        def data(key):
            if key=="P1":
                return dict(read(out.parents[1]/"evidence/build/run4/P1/primary/recipe.json"),strips=[])
            return read(folder(key)/"recipe.json")["layout"]

        @lru_cache(maxsize=3)
        def single(key):
            if key=="P1":
                return P.REFLOAD(key)
            w = folder(key)
            src = w/"sliced.3mf"
            row = read(w/"cost.json")
            assert sha(src)==row["archive"]
            with zipfile.ZipFile(src) as z:
                b = z.read(P.member(1))
                assert hashlib.md5(b).hexdigest()==z.read(P.member(1)+".md5").decode().strip().lower()
                assert P.digest(b)==row["sha256"]
                xml = ET.fromstring(z.read("Metadata/slice_info.config"))
                ob = [(int(o.get("identify_id")),o.get("name")) for o in xml.findall("plate/object")]
            text = b.decode()
            fields,roles,_,err = P.q.A.parse(text)
            assert all(float(k.split(":")[-1])==0 for k in err)
            info = dict(roles=roles,sha=row["sha256"],objects=ob,parser_Z_errors=err,
                        ledger=P.q.A.ledger(text))
            P.q.dump(P.OUT/f"{key}-stream.json",info)
            return fields,info,text

        stock = P.stock_mask

        def mask(key,r,meta):
            # Apply the V1 footprint classifier to nested sections, not
            # the bounding polygon: skin occupies the lower steps long
            # before the last S1 stock course.
            layout = data(key)
            strips = [t for d in layout["strips"] for t in d.get("terraces",[d])]
            P.data = lambda k: dict(layout,strips=strips)
            try:
                return stock(key,r,meta)
            finally:
                P.data = data
        P.raw,P.data,P.stock_mask = single,data,mask
    return P,D,A,W


def visible(d):
    return not any(u in d["region"] for u in ("Hidden","Excluded"))


def suspect(d):
    if not visible(d):
        return False
    # Never use the largest air interval at a different course to
    # dismiss a new same-XY interval (notably run 2 at Z10.64).
    return any(c["now_new"]>5. or c["unmatched"]>5.
               for c in (d["first"],d["near"],d["same"]))


def identity(d):
    return d["z"],tuple(d["lines"]),round(d["length"],7)


def matched(rows,old):
    """Compare each open interval with its C35 interval, NOT a regional
    maximum. A common radius in row_metrics tests changed backing, but
    would suppress growth from a changed emitted width. For signed
    growth retain the native radii in each V1 scan (V1 C07, Z15.14).
    """
    lookup = {}
    for p in old:
        if visible(p):
            lookup.setdefault(p["z"],[]).append((p,sh.LineString(p["coords"]).buffer(.21)))
    for row in rows:
        if not visible(row):
            continue
        axis = sh.LineString(row["coords"])
        hits = [(axis.intersection(poly).length,p) for p,poly in lookup.get(row["z"],[])]
        score,p = max(hits,key=lambda h:h[0],default=(0.,None))
        if not score:
            yield row,None,0.
        else:
            yield row,p,score


def fail(length,prior):
    return length>5. if prior is None else length-prior>.05


def controls(out):
    path = out/"l8a/controls"
    values = []
    for key,pin,target in (("P1","88a73acd",[(.84,174.828)]),
                           ("P2","f67933a2",[(9.92,12.194),(10.64,23.123)])):
        src = out.parent/"run2/Boeing747.gcode.3mf"
        with zipfile.ZipFile(src) as z:
            b = z.read(f"Metadata/plate_{key[-1]}.gcode")
            digest = hashlib.sha256(b).hexdigest()
        assert digest.startswith(pin) and digest==read(path/f"{key}-stream.json")["sha"]
        att = {identity(q):q for q in read(path/f"{key}-new-attribution.json")}
        raw = read(path/f"{key}-all-long.json")
        for top,expected in target:
            row, = [s for s in raw["roads"] if s["z"]==top and abs(s["length"]-expected)<.1]
            assert att[identity(row)]["exterior"]==9 and visible(row)
            assert row["first"]["now_new"]>5.
            values.append(row["length"])
    change = read(path/"P1-first-skin-NEG.json")
    assert abs(change["lost_area"]-12.80)<1.e-6 and change["before"]==0.
    assert abs(change["curve_removed"]-7.56521)<.01
    values.insert(0,change["curve_removed"])
    return values


def mat_cut(P,D):
    old = D.Stream("P1",True)
    cur = D.Stream("P1")
    v = P.data("P1")
    raw = read(P.OUT/"P1-all-long.json")
    r, = [a for a in raw["roads"] if a["lines"]==[14811,14830]]
    j = cur.sets[.84]
    j = j[(cur.r["line"][j]>=14811)&(cur.r["line"][j]<=14830)]
    ln = sh.LineString(np.array(r["coords"])@np.array(v["rot"])[:2,:2].T+v["offset"][:2])
    a = np.array(ln.interpolate(.5,normalized=True).coords[0])
    b = np.array(ln.interpolate(.5001,normalized=True).coords[0])-a
    b /= np.linalg.norm(b)
    n = np.array([-b[1],b[0]])
    cut = sh.Polygon([a+i*b+k*n for i,k in [(-4,-.8),(4,-.8),(4,.8),(-4,.8)]])
    bb = np.array(cut.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
    lost = old.cap(old.sup[.50],bb).intersection(cut).area
    # Probe the identical run-2 road against the actual C35 mat.
    def check(hole):
        spans = []
        axis,arc = local.segments(cur,j)
        for i,u in enumerate(j):
            piece = sh.LineString(cur.v[u])
            box = np.array(piece.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
            mat = old.cap(old.sup[.50],box).difference(hole)
            rest = old.cap(old.sup[.74],box)
            backing = mat.union(rest).buffer(cur.rad[u],quad_segs=24)
            for g in D.components(piece.difference(backing)):
                spans.append(sorted(arc[i]+piece.project(sh.Point(p)) for p in (g.coords[0],g.coords[-1])))
        return local.longest(spans)
    data = dict(before=check(sh.Polygon()),lost_area=lost,curve_removed=check(cut))
    P.q.dump(P.OUT/"P1-first-skin-NEG.json",data)
    print("mat",data)


def width_gate(D,gate):
    def measure(old,start,flow=1.,missing=False):
        stream = original if old else current
        ids = stream.sets[13.46]
        ids = ids[(stream.r["line"][ids]>=start)&(stream.r["line"][ids]<=start+9)]
        assert len(ids)==9 and np.allclose(stream.r["h"][ids],.24)
        return local.longest(local.intervals(D,stream,ids,flow=flow,missing=missing))
    original,current = D.Stream("P2",True),D.Stream("P2")
    a,b = measure(True,124439),measure(False,202371)
    thin = measure(False,202371,.99)
    empty = measure(False,202371,missing=True)
    gate("G3 L8a move width",abs(a-9.469458094)<1.e-6 and abs(b-9.469457885)<1.e-6 and not fail(b,a),
         [not fail(thin,a),not fail(empty,a),not fail(8.951422,8.54205)],
         f"Z13.46 {a:.9f}→{b:.9f}, Δ {b-a:+.9f}; −1% E {thin:.6f}, "
         f"backing deleted {empty:.6f}, chain maximum Δ +.409372")
    return dict(old=a,current=b,thin=thin,deleted=empty)


def differential(out,P,A,key,gate):
    root = P.OUT
    ref = {"PB-C36":"P1","PC-T":"P2"}.get(key,key)
    base = read(out/f"l8a/original/{ref}-all-long.json")
    raw = read(root/f"{key}-all-long.json")
    assert raw["stat"]["exact_queries"]>0
    pairs = list(matched(raw["roads"],base["roads"]))
    flagged = {identity(d) for d,p,_ in pairs if suspect(d)
               or fail(d["length"],p["length"] if p else None)}
    rays = {identity(d):d for d in read(root/f"{key}-new-attribution.json")}
    if flagged-rays.keys():
        other = root/"signed"
        other.mkdir(exist_ok=True)
        P.q.dump(other/f"{key}-all-long.json",raw)
        P.OUT = other
        try:
            A.picks(key,lambda q:identity(q) in flagged-rays.keys())
            rays.update({identity(d):d for d in read(other/f"{key}-new-attribution.json")})
        finally:
            P.OUT = root
    assert flagged.issubset(rays)
    diffs = []
    for d,p,score in pairs:
        current = d["length"]
        prior = p["length"] if p else None
        hit = rays.get(identity(d))
        # Reject a new interval even if it is adjacent to an old, open
        # one. On unchanged layers an intramural return may share XY
        # with a lower course; require a real exterior down-ray there.
        exterior = hit is None or hit["exterior"]>0
        new = not p or suspect(d)
        exposed = new and fail(current,None)
        grew = p is not None and fail(current,prior)
        diffs.append(dict(z=d["z"],lines=d["lines"],region=d["region"],length=current,
                          old=prior,old_lines=p["lines"] if p else None,overlap=score,
                          delta=current-prior if p else None,open_rays=hit and hit["exterior"],
                          new=exposed and exterior,grew=grew and exterior))
    negatives = controls(out)
    faults = [v for v in diffs if v["new"]]
    increases = [v for v in diffs if v["grew"]]
    detail = dict(queries=raw["stat"]["exact_queries"],rows=diffs,negative=negatives,
                  new=faults,growth=increases)
    P.q.dump(root/f"{key}-differential.json",detail)
    gate("G3 L8 new",not faults,[not fail(v,None) for v in negatives],
         f"{detail['queries']} exact queries, {len(diffs)} intervals outside exclusions; "
         f"new >5 {len(faults)}; mat cut, run2 P1/P2 {np.round(negatives,5)} mm")
    maximum = max((v for v in diffs if v["delta"] is not None and v["open_rays"]!=0),
                  key=lambda v:v["delta"],default=None)
    summary = "no matches" if not maximum else (
        f"Z{maximum['z']} {maximum['old']:.6f}→{maximum['length']:.6f} "
        f"({maximum['delta']:+.6f}), {maximum['old_lines']}→{maximum['lines']}")
    gate("G3 L8 matched",not increases,[not fail(8.20,8.),not fail(28.70,28.62)],
         f"growth >+.05: {len(increases)}; max {summary}; +.20, +.08 mm")
    return dict(queries=detail["queries"],intervals=len(diffs),new=faults,growth=increases,
                maximum=maximum,negative=negatives)


def witnesses(out,P,D,W,key,gate):
    cur = D.Stream(key)
    old = D.Stream(key,True)
    layout = P.data(key)
    raw,info,_ = P.raw(key)
    stock = P.stock_mask(key,raw,info)
    assert set(cur.r["tool"][stock])=={0}
    results = {}
    for d in layout["strips"]:
        name = d["key"]
        level,zone,limit = {"S1":(9.38,"Aft belly",1.5),"S2":(23.06,"Tailcone belly",0.)}[name]
        axis = W.bed(sh.LineString(d["path"]),layout)
        poly = W.bed(sh.from_wkt(d["polygon"]),layout)
        rr = read(out/"a1/P2-exact.json")["Aft"][zone]["longest_run"]["radius"]
        prev = W.exact_at(old,axis,level,radius=rr)
        skin = W.exact_at(cur,axis,level,radius=rr)
        below = W.exact_at(cur,axis,skin["bottom"],radius=rr)
        j = stock & sh.contains_xy(poly.buffer(.61),*cur.v.mean(axis=1).T)
        top = float(cur.z[j].max())
        cap = j&(cur.z==top)
        footprint = D.union(cur.v[cap],cur.rad[cap])
        base = j&(cur.z==cur.z[j].min())
        shoe = D.union(cur.v[base],cur.rad[base])
        bb = np.array(shoe.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
        contact = shoe.intersection(cur.cap(cur.sup[.50],bb)).area
        gap = skin["bottom"]-top
        def correct(hit,air,opening):
            return abs(hit-axis.length)<1.e-5 and .0<air<=.25 and opening<=limit
        gate("G3 L8 "+name,correct(skin["skin_hit"],gap,skin["whole_air"]) and
             below["skin_hit"]<1.e-6 and contact>0 and axis.difference(footprint.buffer(rr)).length<=limit,
             [correct(skin["skin_hit"],gap,prev["whole_air"]),correct(below["skin_hit"],gap,0),
              correct(skin["skin_hit"],0.,0.),correct(skin["skin_hit"],gap,axis.length)],
             f"Z{level} {prev['whole_air']:.6f}→{skin['whole_air']:.6f}, "
             f"axis {axis.length:.6f}, CAD {d['top']}, paid {top}, air {gap:.2f}, "
             f"foundation {contact:.4f} mm²; C35, prior skin, zero gap, stock removed")
        results[name] = dict(before=prev,skin=skin,prior=below,top=top,air=gap,
                             foundation=contact,direct=axis.intersection(footprint).length)
    return results


def coupon(out,w,P,D,W,key,gate):
    from c36slice import retained_profile
    from c36stock import register
    parent = "P1" if key=="PB-C36" else "P2"
    lay = P.data(key)
    ref = P.data(parent)
    top = lay["crop"][-1]
    cur,old = D.Stream(key),D.Stream(parent)
    r,a,_ = P.raw(key)
    stock = P.stock_mask(key,r,a)
    actual = np.unique(cur.z[cur.m|cur.s])
    expected = np.unique(old.z[(old.m|old.s)&(old.z<=top+.00001)])
    def matches(cfg,grid):
        return cfg==ref["settings"] and np.array_equal(grid,expected)
    cfg = lay["settings"]
    profile = read(w/"recipe.json")["profile"]
    overlap = len(np.intersect1d(actual,expected))
    assert set(r["tool"][cur.m|cur.s])=={0}
    assert abs(expected[-1]-top)<1.e-6
    retained = retained_profile(w,profile)
    primary = w.parent/"primary"
    oldprofile = read(primary/"recipe.json")["profile"]
    assert len(oldprofile)==4 and len(profile)==8
    gate("G3 "+key+" retained profile",retained,
         [retained_profile(w,profile+[top,.28]),retained_profile(primary,oldprofile)],
         f"retained={retained}, {len(profile)//2} knots; wrong endpoint, discarded two-knot slice")
    ok = gate("G3 "+key+" grid",matches(cfg,actual),
              [matches(cfg,expected[1:]),matches(dict(cfg,support_interface_spacing=".50"),expected),
               matches(cfg,expected-.04)],
              f"{overlap}/{len(expected)} matching, {len(actual)} paid; first after raft "
              f"{actual[2]:.2f}/{expected[2]:.2f}, top {actual[-1]:.2f}/{top:.2f}; "
              "deleted course, changed spacing, −.04")
    result = dict(grid=dict(expected=expected,actual=actual,common=overlap,retained=retained))
    if parent=="P1":
        assert not np.any(stock) and not lay["strips"] and "pad" not in lay
        _,k = register(out,"K")
        axis = sh.LineString(k["path"]).intersection(sh.box(178,-40,216,40))
        axis = W.bed(axis,lay)
        def recorded(level):
            if level not in cur.sets:
                return 0.
            bbox = np.array(axis.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
            return cur.cap(cur.sets[level],bbox).intersection(axis).length
        gate("G3 PB-C36 keel",recorded(1.04)>=81.50,
             [recorded(.74)>=81.50,recorded(1.04)/2>=81.50],
             f"Z1.04 paid skin {recorded(1.04):.6f}/{axis.length:.6f}, no cap; raft, half road")
        result["axis"] = axis.length
        if ok:
            result["keel"] = W.exact_at(cur,axis,1.04,radius=.2063)
    else:
        assert lay["effective_support"]==ref["effective_support"]
        axis = W.bed(sh.LineString(lay["strips"][0]["path"]),lay)
        fp = D.union(cur.v[cur.m],cur.rad[cur.m])
        cut = W.bed(sh.box(360,-11,370,11),lay)
        def contains(f):
            return f.area>=300. and axis.difference(f).length<1.e-5
        gate("G3 PC-T projection",contains(fp),
             [contains(fp.intersection(cut)),contains(fp.difference(axis.buffer(.5)))],
             f"{fp.area:.5f} mm², S2 axis {axis.length:.6f}; X370 crop {fp.intersection(cut).area:.4f}, S2 cut")
        height = float(cur.z[stock].max())
        j = stock&(cur.z==height)
        pitch = float(np.nanmedian(P.q.nearest_pitch(cur.v[j].reshape(-1,4),cur.rad[j])))
        gate("G3 PC-T pitch",0.<pitch<=.42,[read(out/"controls.json")["values"]["pitch"]<=.42],
             f"{pitch:.6f}; C35 .868")
        def correct(h,level):
            return abs(h-22.58)<1.e-6 and level==23.06 and level in cur.sets
        gate("G3 PC-T S2 grid",correct(height,23.06),
             [correct(22.82,23.06),correct(22.58,22.82)],
             f"stock top {height:.2f}/22.58, Z23.06 present={23.06 in cur.sets}; "
             "zero-air stock, substituted earlier skin")
        result.update(projection=fp.area,stock_pitch=pitch,cap_top=height)
        if ok:
            result["strips"] = witnesses(out,P,D,W,key,gate)
            def at_bottom(s):
                bb = np.array(axis.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
                native = s.cap(s.sup.get(22.82,np.array([],int)),bb)
                return axis.intersection(native).length
            result.update(contact=at_bottom(cur),parent_contact=at_bottom(old))
    return result


def screen(out,w,tools,load,gate):
    key = w.parent.name
    P,D,A,W = replay(out,"scan")
    raw,info,_ = P.raw(key)
    assert info["sha"]==read(P.OUT/f"{key}-stream.json")["sha"]
    result = dict(ledger=info["ledger"])
    if key=="P2":
        result["strips"] = witnesses(out,P,D,W,key,gate)
        result["width"] = width_gate(D,gate)
        regions = read(P.OUT/"P2-0.075.json")["Aft"]["regions"]
        result["regions"] = {}
        def dense(p):
            return p is not None and 0.<p[2]<=.42
        for label in ("Aft belly","Tailcone belly"):
            r = regions[label]
            gate("G3 pitch "+label,dense(r["interface_pitch"]),
                 [dense(None),dense([.868]*5)],
                 f"median {r['interface_pitch'][2]:.5f} n={r['pitch_n']}, "
                 f"I={r['interface_pct']:.3f}%; absent, C35 .868")
            result["regions"][label] = r
        result["comparison"] = differential(out,P,A,key,gate)
    elif key in ("PB-C36","PC-T"):
        result.update(coupon(out,w,P,D,W,key,gate))
    else:
        raise ValueError(key)
    return result


def inspection(out):
    """C08: distinguish the two registered axes from off-axis removal risk.

    Areas are nominal capsule intersections at each course bottom, clipped
    to the stock plan. Summing courses does not estimate a scar's area.
    """
    P,D,_,W = replay(out,"scan")
    s = D.Stream("P2")
    layout = P.data("P2")
    raw,meta,_ = P.raw("P2")
    stock = P.stock_mask("P2",raw,meta)
    pins = read(out/"pack_manifest.json")["plates"]
    assert pins["2"]["sha256"]==s.a["sha"]==meta["sha"]
    assert pins["1"]["sha256"]==read(out/"a1/P1-stream.json")["sha"]
    rows = read(P.OUT/"P2-differential.json")["rows"]
    rear = read(out/"a1/P1-exact.json")["Fore"]["Rear keel fine"]["longest_run"]
    full = read(out/"l8a/original/P1-all-long.json")["roads"]
    keel, = [v for v in full if v["lines"]==[38383,38427]]
    details = {}
    for d,z in zip(layout["strips"],(9.38,23.06),strict=True):
        axis = W.bed(sh.LineString(d["path"]),layout)
        po = W.bed(sh.from_wkt(d["polygon"]),layout)
        bb = np.array(po.bounds).reshape(2,2)+[[-2.,-2.],[2.,2.]]
        courses = {}
        start = min(t["road"] for t in d["terraces"]) if "terraces" in d else z
        for u in s.levels[(s.levels>=start)&(s.levels<=z)]:
            j = s.sup.get(s.bottom[u],np.array([],int))
            obj = s.cap(s.sets[u],bb).intersection(po)
            cap = s.cap(j[stock[j]],bb)
            native = s.cap(j[~stock[j]],bb)
            courses[str(u)] = dict(stock=obj.intersection(cap).area,native=obj.intersection(native).area)
        details[d["key"]] = dict(courses=courses,zero_air_native_mm=axis.intersection(native).length,
                                zero_air_stock_mm=axis.intersection(cap).length)
    return dict(contact=details,keel_length=keel["length"],rear=rear,intervals=rows)


def scan(out,mode,plates):
    P,D,A,W = replay(out,mode)
    for key in plates:
        log = io.StringIO()
        try:
            with contextlib.redirect_stdout(log):
                if mode!="original":
                    r,a,_ = P.raw(key)
                    if mode=="controls":
                        assert a["sha"]==P.LED["plates"][key]["sha256"]
                local.screen(D,key,original=mode=="original")
                if mode=="scan":
                    P.scan(key)
                if mode!="original":
                    A.picks(key,suspect)
                if mode=="controls" and key=="P1":
                    mat_cut(P,D)
        finally:
            (P.OUT/f"{key}-{mode}.txt").write_text(log.getvalue())
        g = read(P.OUT/f"{key}-all-long.json")
        print(key,mode,g["stat"],len(g["roads"]),flush=True)
        if mode!="original":
            print([(a["z"],round(a["length"],5),a["exterior"],a["lines"])
                   for a in read(P.OUT/f"{key}-new-attribution.json")],flush=True)
        if mode=="scan" and key=="P2":
            for k,d in read(P.OUT/"P2-0.075.json")["Aft"]["regions"].items():
                if k in ("Aft belly","Tailcone belly"):
                    print(k,d["interface_pitch"],d["interface_pct"],flush=True)


if __name__=="__main__":
    directory,mode,*plates = sys.argv[1:]
    scan(Path(directory).resolve(),mode,plates or ("P1","P2"))
