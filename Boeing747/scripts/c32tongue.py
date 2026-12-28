"""Measure AM17 on P3 model and sacrificial deposits in the registered frame."""
from pathlib import Path
import sys,json
import numpy as np
import shapely as sh
import manifold3d as mf
import c31p3brim as B
import c32seam as F
from c32wing import FIVE


def bars(S,log):
    masks={}
    for w,i in S["_wid"].items():
        if log["bar"][w].get("enforcer"):
            masks[w]=(S["obj"]==i)&B.P.feat_mask(S,B.P.SUPPORT_FEATS)
            continue
        if log["bar"][w].get("tower"):
            # The .92 stock and .92 tongue share a Z and a tool. Classify
            # by the exact transformed section, NOT the larger .20 base.
            mask=np.zeros(len(S["obj"]),bool)
            for z,wkt in log["bar"][w]["tower"].items():
                g=sh.from_wkt(wkt).buffer(.15)
                idx=np.flatnonzero((S["obj"]==i)&~B.P.feat_mask(S,B.P.SKIP_TEST)&np.isclose(S["ztop"],float(z)))
                for k in "01":
                    idx=idx[sh.contains_xy(g,S["x"+k][idx],S["y"+k][idx]+2.50)]
                mask[idx]=True
            masks[w]=mask
            continue
        bar=sh.from_wkt(log["bar"][w]["bar"])
        top=log["bar"][w].get("step_top",log["bar"][w]["top"])
        m=(S["obj"]==i)&~B.P.feat_mask(S,("Brim",))&(S["ztop"]<=top+.0001)
        for k in ("0","1"):
            m &= sh.contains_xy(bar.buffer(.15),S["x"+k],S["y"+k])
        masks[w]=m
    return masks


def prism(poly,z,h):
    loops=[]
    for g in sh.get_parts(sh.orient_polygons(poly)):
        if g.geom_type!="Polygon": continue
        for ring in (g.exterior,*g.interiors):
            loops.append(np.ascontiguousarray(ring.coords[:-1]))
    return mf.CrossSection(loops).extrude(h).translate((0,0,z-h))


def fit(S,w,layout,kit,sag=(.92,),quad=6):
    # Keep the full-depth lined F5, including the flared mouth. The
    # slicing window includes >1 mm beyond each side of the key.
    d=layout[w]
    R=np.asarray(d["rot"])
    off=np.array(d["offset"])
    sign=1 if w=="Wing_R" else -1
    host=F.handed(F.load(kit/"stl"/FIVE),sign)
    win=F.box([176.,54.,15.2],[198.,72.,21.6]).transform(np.c_[F.R,np.zeros(3)])
    host=host^win
    assert host.volume()>0
    near=sh.multipoints((F.handed(win,sign).to_mesh64().vert_properties@R.T+off)[:,:2]).convex_hull
    model=(S["obj"]==S["_wid"][w])&~B.P.feat_mask(S,B.P.SKIP_TEST)&(S["ztop"]>=.92)
    x0,y0,x1,y1=near.buffer(2.).bounds
    for a,lo,hi in (("x",x0,x1),("y",y0,y1)):
        model &= (np.minimum(S[a+"0"],S[a+"1"])<=hi)&(np.maximum(S[a+"0"],S[a+"1"])>=lo)
    vals={}
    for z in sorted(set(S["ztop"][model])):
        if z>7: break
        rows=B.subset(S,model&(S["ztop"]==z))
        # Split centre lines in the plane of the mouth *before* making
        # the round-ended capsules. Do not include the butt face roads
        # of the outer panel in the tongue test. Retain the entire bead
        # radius, including any protrusion beyond a wall of the slot.
        ends=[np.c_[rows["x"+k],rows["y"+k],z-rows["h"]/2] for k in ("0","1")]
        y=[sign*((p-off)@R)[:,1]-66 for p in ends]
        for j,k in enumerate(("0","1")):
            mask=(y[j]>0)&(y[1-j]<0)
            t=y[j][mask]/(y[j]-y[1-j])[mask]
            pts=ends[j][mask]+t[:,None]*(ends[1-j]-ends[j])[mask]
            for l,ax in enumerate("xy"): rows[ax+k][mask]=pts[:,l]
        keep=np.minimum(*y)<0
        if not keep.any(): continue
        layers=[]
        for h in np.unique(rows["h"][keep]):
            sel=keep&(rows["h"]==h)
            if quad==24:
                from c33p3 import capsules
                poly=sh.union_all(capsules(rows,sel))&near
            else:
                poly=B.P.capsule_union(rows,sel)&near
            if not poly.is_empty: layers.append((poly,h))
        if not layers: continue
        for droop in ((0.,.10,.25) if z in sag else (0.,)):
            # Extrusion thickness extends to the lower surface; the
            # upper surface does not move when the bottom sags.
            bed=mf.Manifold.batch_boolean([prism(poly,z,h+droop) for poly,h in layers],mf.OpType.Add)
            dep=F.handed(bed.transform(np.c_[R.T,-R.T@off]),sign)
            clash=dep^host
            assert clash.status()==mf.Error.NoError
            v=abs(clash.volume())
            vals[z,droop]=v
            if v>1e-8 or z in sag:
                print("FIT",w,z,droop,v,clash.bounding_box(),flush=True)
    other=sum(v for (z,d),v in vals.items() if z not in sag)
    return [sum(vals[z,d] for z in sag)+other for d in (0.,.10,.25)]


def measure(out):
    log=json.loads((out/"air/slice_c31.json").read_text())
    job=out/"air/p3.gcode.3mf"
    S=B.wing_set(B._shift_y(B.P.load(job,3),2.50))
    report=[]
    def gate(name,ok,bad,ev):
        msg=f'GATE AM17 {name} {"PASS" if ok else "FAIL"} / {"CONTROL BROKEN" if bad else "NEGATIVE CONTROL OK"}: {ev}'
        print(msg,flush=True)
        report.append(msg)
        (out/"bar.txt").write_text("\n".join(report)+"\n")
    for w,m in bars(S,log).items():
        tag=log["bar"][w]
        levels=sorted(set(S["ztop"][m]))
        if not levels:
            gate(w+" release",False,False,"no support deposited; no connected bed bar")
            continue
        stock=[B.P.capsule_union(S,m&(S["ztop"]==z)) for z in levels]
        top=levels[-1]
        rest=(S["obj"]==S["_wid"][w])&~B.P.feat_mask(S,B.P.SKIP_TEST)&~m
        a=rest&(S["ztop"]==.92)
        tongue=B.P.capsule_union(S,a)
        area=stock[-1].intersection(tongue).area
        gap=.92-S["h"][a].max()-top
        bound=B.P.capsule_union(S,rest&(S["ztop"]<=top))
        pull=min(g.distance(bound) for g in stock)
        def release(z):
            return (.92-S["h"][a].max()-z>=.24-1e-6 and pull>=.17 and
                    all(g.geom_type=="Polygon" for g in stock) and
                    all((a&b).area>0 for a,b in zip(stock,stock[1:])))
        gate(w+" release",release(top) and tag["clearance"]>=.35 and
             levels[0]==.2 and abs(top-tag["top"])<1e-6 and S["_tool"]==2 and area>0,
             release(.92) or release(.68),
             f'T{S["_tool"]} {np.round(levels,4)}, bars {[g.geom_type for g in stock]}, XY {tag["clearance"]:.5f}, '
             f'pull {pull:.6f}, air {gap:.6f}, projected area {area:.6f}; top .92/.68')
        nominal,low,bad=fit(S,w,log["layout"],Path(log["kit"]))
        gate(w+" fit",low<.0000005,bad<.0000005,
             f'F5 vs bead union, droop 0/.10/.25 → {nominal:.9f}/{low:.9f}/{bad:.9f} mm³')
    assert all("PASS / NEGATIVE CONTROL OK" in s for s in report)


if __name__=="__main__": measure(Path(sys.argv[1]))
